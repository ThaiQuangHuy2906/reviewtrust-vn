"""Run the frozen M4 and I2 inference paths on bundle-local resources."""

import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import cast

import numpy as np
import torch
from numpy.typing import NDArray
from safetensors.torch import load_file
from torch import nn

from reviewtrust.aggregation.decision import check_probability_invariants, decision_state
from reviewtrust.constants import LABELS, PAIRS
from reviewtrust.explain.occlusion import (
    OCCLUSION_BATCH_SIZE,
    PreparedReview,
    build_prepared_review,
    explain_word_occlusion,
)
from reviewtrust.insight.evidence import scored_evidence
from reviewtrust.insight.i2 import i2_logits
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.models.backbones import EncodedInput, TokenizerAdapter
from reviewtrust.models.neural import InsightModel, M4Model
from reviewtrust.serving.errors import ReviewInputError
from reviewtrust.serving.inference import LABELS_VI, SegmenterProtocol
from reviewtrust.serving.release_bundle import I2_WEIGHTS, M4_WEIGHTS, NeuralBundle, read_json
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.units import word_units
from reviewtrust.training.calibration_run import _softmax_f64, predict_logits_fp32
from reviewtrust.training.neural import NeuralExample

_CPU = torch.device("cpu")


def _example(encoded: EncodedInput) -> NeuralExample:
    return NeuralExample("serving", encoded.input_ids, encoded.special_tokens_mask, None)


def load_fp32_weights(model: nn.Module, weights: Path) -> None:
    """Require the exact state dict and finite CPU fp32 tensors."""
    state = load_file(str(weights), device="cpu")
    expected = model.state_dict()
    if set(state) != set(expected):
        raise ValueError("Checkpoint tensor names differ from the architecture.")
    for key, tensor in state.items():
        if (
            tensor.shape != expected[key].shape or tensor.dtype != expected[key].dtype
            or tensor.is_floating_point() and (
                tensor.dtype != torch.float32 or not torch.isfinite(tensor).all().item()
            )
        ):
            raise ValueError("Invalid tensor shape, dtype or value.")
    model.load_state_dict(state, strict=True, assign=True)
    model.eval()


class NeuralInference:
    """Share a pinned tokenizer and keep the two fine-tuned encoders separate."""

    def __init__(
        self, adapter: TokenizerAdapter, segmenter: SegmenterProtocol, guard: nn.Module, insight: nn.Module,
        *, temperature: float, threshold: float,
    ) -> None:
        self.adapter = adapter
        self.segmenter = segmenter
        self.guard = guard
        self.insight = insight
        self.temperature = temperature
        self.threshold = threshold

    @classmethod
    def load(cls, bundle: NeuralBundle, segmenter: SegmenterProtocol) -> "NeuralInference":
        """Construct local architectures without loading pretrained backbone weights."""
        from transformers import AutoConfig, AutoModel, AutoTokenizer

        torch.set_num_threads(2)
        directory = bundle.root / "tokenizer"
        tokenizer = AutoTokenizer.from_pretrained(
            directory, local_files_only=True, trust_remote_code=False, use_fast=False,
        )
        config = AutoConfig.from_pretrained(directory, local_files_only=True, trust_remote_code=False)
        # Preserve architecture-generated, non-persistent buffers such as position IDs.
        with torch.device("cpu"):
            guard = M4Model(AutoModel.from_config(config, trust_remote_code=False))  # type: ignore[no-untyped-call]
            load_fp32_weights(guard, bundle.root / M4_WEIGHTS)
            insight = InsightModel(AutoModel.from_config(config, trust_remote_code=False))  # type: ignore[no-untyped-call]
            load_fp32_weights(insight, bundle.root / I2_WEIGHTS)
        insight_meta = read_json(bundle.root / "insight/insight.json")
        return cls(
            TokenizerAdapter(tokenizer, "phobert"), segmenter, guard, insight,
            temperature=float(bundle.card["calibration"]["M4"]["T"]),
            threshold=float(insight_meta["threshold"]),
        )

    def context_warning(self, description: str | None) -> str:
        """Classify description availability using the model's actual token policy."""
        if description is None:
            return "CONTEXT_MISSING"
        light = project_light_v2(description)
        if not light:
            return "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"
        # Only eligibility matters when M5 is not deployed. Check bounded word
        # chunks on step-3 text so a 20,000-code-point description exits early
        # without decoding HTML entities a second time.
        words = light.split()
        for start in range(0, len(words), 64):
            chunk = " ".join(words[start : start + 64])
            prepared = self.segmenter.segment(self.segmenter.normalize_tone(chunk))
            if prepared and self.adapter.tokenizer.encode(prepared, add_special_tokens=False, truncation=False):
                return "CONTEXT_MODEL_NOT_DEPLOYED"
        return "CONTEXT_UNUSABLE_AFTER_PREPROCESSING"

    def prepare_review(self, text: str) -> PreparedReview:
        """Normalize, segment, and encode one review once for /analyze, /explain, and /batch."""
        light = project_light_v2(text)
        if not light:
            raise ReviewInputError("EMPTY_REVIEW")
        if len(light) > 3_000:
            raise ReviewInputError("TEXT_TOO_LONG")
        prepared = self.segmenter.segment(self.segmenter.normalize_tone(light))
        units = word_units(prepared, "phobert")
        if not units:
            raise ReviewInputError("EMPTY_REVIEW")
        try:
            encoded = self.adapter.encode_units(units)
        except ValueError as exc:
            if str(exc) == "A review must contain at least one usable content token.":
                raise ReviewInputError("EMPTY_REVIEW") from None
            raise
        return build_prepared_review(units, encoded)

    def _score_guard_examples(
        self, examples: Sequence[NeuralExample], *, batch_size: int = 16,
    ) -> NDArray[np.float32]:
        logits = predict_logits_fp32(
            self.guard, examples, batch_size=batch_size, pad_token_id=self.adapter.pad_token_id, device=_CPU,
        )
        if logits.shape != (len(examples), len(LABELS)) or not np.isfinite(logits).all():
            raise ValueError("Invalid M4 logits.")
        return logits

    def _prediction_from_logits(
        self, prepared: PreparedReview, logits_row: NDArray[np.float32], started: float,
    ) -> tuple[dict[str, object], NDArray[np.float64]]:
        probabilities = _softmax_f64(logits_row[None, :].astype(np.float64), self.temperature)[0]
        check_probability_invariants(probabilities)
        label = LABELS[int(probabilities.argmax())]
        state = decision_state(probabilities)
        result: dict[str, object] = {
            "label": label, "label_vi": LABELS_VI[label], "decision_state": state,
            "probabilities": dict(zip(LABELS, probabilities.tolist(), strict=True)),
            "spam_probability": 1.0 - float(probabilities[0]),
            "review_tokens": len(prepared.encoded.input_ids), "review_truncated": prepared.encoded.truncated,
            "warnings": ["REVIEW_TRUNCATED"] if prepared.encoded.truncated else [],
            "timing_ms": round((time.perf_counter() - started) * 1000),
        }
        return result, probabilities

    def predict_prepared(self, prepared: PreparedReview) -> tuple[dict[str, object], NDArray[np.float64]]:
        """Score one prepared review with the E01/E02 reference path and calibration."""
        started = time.perf_counter()
        logits = self._score_guard_examples([_example(prepared.encoded)], batch_size=1)
        return self._prediction_from_logits(prepared, logits[0], started)

    def predict(self, text: str) -> dict[str, object]:
        """Score one review with the E01/E02 reference encoding and calibration."""
        started = time.perf_counter()
        prepared = self.prepare_review(text)
        logits = self._score_guard_examples([_example(prepared.encoded)], batch_size=1)
        result, _ = self._prediction_from_logits(prepared, logits[0], started)
        return result

    def predict_batch_prepared(
        self, items: Sequence[PreparedReview], *, batch_size: int = 16,
    ) -> list[dict[str, object]]:
        """Score prepared reviews in bounded CPU fp32 chunks for /batch."""
        if not items:
            return []
        started = time.perf_counter()
        logits = self._score_guard_examples([_example(item.encoded) for item in items], batch_size=batch_size)
        return [
            self._prediction_from_logits(item, logits[idx], started)[0]
            for idx, item in enumerate(items)
        ]

    def explain(
        self,
        text: str,
        *,
        product_description: str | None = None,
        deadline: float | None = None,
        batch_size: int = OCCLUSION_BATCH_SIZE,
        on_baseline: Callable[[dict[str, object], PreparedReview, NDArray[np.float64]], None] | None = None,
    ) -> tuple[dict[str, object], dict[str, object]]:
        """Compute baseline prediction once, then run whole-word mask occlusion."""
        started = time.perf_counter()
        prepared = self.prepare_review(text)
        baseline, probabilities = self.predict_prepared(prepared)
        context_warning = self.context_warning(product_description)
        baseline["warnings"] = [context_warning, *cast(list[str], baseline["warnings"])]
        if on_baseline is not None:
            on_baseline(baseline, prepared, probabilities)
        mask_token_id = getattr(self.adapter.tokenizer, "mask_token_id", None)
        if type(mask_token_id) is not int or mask_token_id < 0:
            raise ValueError("Backbone tokenizer has no valid mask_token_id.")
        explanation = explain_word_occlusion(
            prepared,
            probabilities,
            str(baseline["label"]),
            str(baseline["decision_state"]),
            mask_token_id=mask_token_id,
            score_batch=lambda examples: self._score_guard_examples(examples, batch_size=batch_size),
            temperature=self.temperature,
            deadline=deadline,
            batch_size=batch_size,
        )
        baseline["timing_ms"] = round((time.perf_counter() - started) * 1000)
        return baseline, explanation

    def _insight_logits(self, inputs: list[EncodedInput]) -> NDArray[np.float32]:
        scores = i2_logits(
            self.insight, [_example(item) for item in inputs], pad_id=self.adapter.pad_token_id, device=_CPU,
        )
        if scores.shape != (len(inputs), len(PAIRS)) or not np.isfinite(scores).all():
            raise ValueError("Invalid I2 logits.")
        return scores

    def evidence(self, text: str) -> list[InsightPair]:
        """Use the review sigmoid for pairs and D-113 raw logits for clause selection."""
        whole = self.adapter.encode_raw(text, self.segmenter)
        scores = torch.from_numpy(self._insight_logits([whole])).sigmoid().numpy().astype(np.float64)[0]

        def score_clauses(clauses: Sequence[str]) -> NDArray[np.float32]:
            return self._insight_logits([
                self.adapter.encode_prepared(self.segmenter.segment(self.segmenter.normalize_tone(clause)))
                for clause in clauses
            ])

        return scored_evidence(text, scores, self.threshold, score_clauses)
