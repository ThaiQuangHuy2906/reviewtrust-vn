"""Run the frozen M4 and I2 inference paths on bundle-local resources."""

import time
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import torch
from numpy.typing import NDArray
from safetensors.torch import load_file
from torch import nn

from reviewtrust.aggregation.decision import check_probability_invariants, decision_state
from reviewtrust.constants import LABELS, PAIRS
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

    def predict(self, text: str) -> dict[str, object]:
        """Score one review with the E01/E02 reference encoding and calibration."""
        started = time.perf_counter()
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
        logits = predict_logits_fp32(
            self.guard, [_example(encoded)], batch_size=1, pad_token_id=self.adapter.pad_token_id, device=_CPU,
        )
        if logits.shape != (1, len(LABELS)) or not np.isfinite(logits).all():
            raise ValueError("Invalid M4 logits.")
        probabilities = _softmax_f64(logits.astype(np.float64), self.temperature)[0]
        check_probability_invariants(probabilities)
        label = LABELS[int(probabilities.argmax())]
        return {
            "label": label, "label_vi": LABELS_VI[label], "decision_state": decision_state(probabilities),
            "probabilities": dict(zip(LABELS, probabilities.tolist(), strict=True)),
            "spam_probability": 1.0 - float(probabilities[0]),
            "review_tokens": len(encoded.input_ids), "review_truncated": encoded.truncated,
            "warnings": ["REVIEW_TRUNCATED"] if encoded.truncated else [],
            "timing_ms": round((time.perf_counter() - started) * 1000),
        }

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
