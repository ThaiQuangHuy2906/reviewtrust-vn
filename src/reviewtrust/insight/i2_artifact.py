"""Load only the verified seed-42 I2 selected by the complete UIT Dev screen."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import torch
from numpy.typing import NDArray
from safetensors.torch import load_file

from reviewtrust.insight.evidence import scored_evidence
from reviewtrust.insight.i1 import threshold_pairs
from reviewtrust.insight.i2 import (
    BACKBONE_ORDER,
    RATES,
    THRESHOLDS,
    I2Trial,
    i2_logits,
    i2_probabilities,
    select_i2,
)
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.models.backbones import (
    BackboneSpec,
    EncodedInput,
    TokenizerAdapter,
    load_backbone_specs,
    load_tokenizer,
)
from reviewtrust.models.neural import InsightModel
from reviewtrust.text.segment import Segmenter, sha256_file
from reviewtrust.training.neural import NeuralExample


def i2_run_id(backbone: str, rate: float, seed: int) -> str:
    """Return the job name for a registered I2 fit."""
    if backbone not in BACKBONE_ORDER or rate not in RATES or type(seed) is not int or seed not in (42, 13, 2026):
        raise ValueError("Unregistered I2 job.")
    return f"i2-{backbone}-{RATES.index(rate)}-s{seed}"


def validate_i2_report(report: Mapping[str, Any]) -> I2Trial:
    """Verify the complete screen and both fixed-threshold replication jobs."""
    selected = I2Trial(**report["selected"])
    grid = {i2_run_id(backbone, rate, 42) for backbone in BACKBONE_ORDER for rate in RATES}
    replicas = {i2_run_id(selected.backbone, selected.rate, seed) for seed in (13, 2026)}
    seen = set()
    trials: list[I2Trial] = []
    for item in report["runs"]:
        record = item["record"]
        seed = record["seed"]
        backbone, rate = record["config"]["backbone"], record["config"]["learning_rate"]
        run_id = i2_run_id(backbone, rate, seed)
        allowed = grid if seed == 42 else replicas
        thresholds = THRESHOLDS if seed == 42 else (selected.threshold,)
        if run_id in seen or run_id not in allowed or record["run_id"] != run_id:
            raise ValueError("Invalid or duplicate fit in the I2 screen.")
        metrics = record["metrics"]
        if set(metrics) != {str(t) for t in thresholds}:
            raise ValueError("I2 job thresholds differ from the registered protocol.")
        if seed == 42:
            trials.extend(I2Trial(backbone, rate, t, metrics[str(t)]["pair_micro_f1"]) for t in thresholds)
        seen.add(run_id)
    if seen != (grid | replicas) or selected != select_i2(trials):
        raise ValueError("I2 requires the full registered screen and the same selection.")
    return selected


def load_i2_checkpoint(spec: BackboneSpec, path: Path, device: torch.device) -> InsightModel:
    """Build the pinned architecture locally and load all weights from the checkpoint."""
    from transformers import AutoConfig, AutoModel

    config = AutoConfig.from_pretrained(spec.hf_id, revision=spec.revision, local_files_only=True,
                                       trust_remote_code=False)
    encoder = AutoModel.from_config(config, trust_remote_code=False)  # type: ignore[no-untyped-call]
    model = InsightModel(encoder).to(device=device, dtype=torch.float32)
    model.load_state_dict(load_file(str(path), device=str(device)))
    return model


class I2Artifact:
    """Score texts with one full-screen selection and its seed-42 weights."""

    def __init__(self, run: Path, device: str = "cpu") -> None:
        report = json.loads((run / "report.json").read_text(encoding="utf-8"))
        selected = validate_i2_report(report)
        run_id = i2_run_id(selected.backbone, selected.rate, 42)
        result = next(item for item in report["runs"] if item["record"]["run_id"] == run_id)
        weights = run / "jobs" / run_id / "checkpoints/best.safetensors"
        self.weights_sha256 = sha256_file(weights)
        spec = load_backbone_specs()[selected.backbone]
        self.backbone_revision = spec.revision
        if self.weights_sha256 != result["weights_sha256"] or spec.revision != result["record"]["backbone_revision"]:
            raise ValueError("I2 weights or backbone differ from the recorded seed-42 candidate.")
        self.selection = selected
        self.device = torch.device(device)
        self.adapter = TokenizerAdapter(load_tokenizer(spec, local_files_only=True), spec.name)
        self.model = load_i2_checkpoint(spec, weights, self.device)

    def probabilities(self, prepared: Sequence[str]) -> NDArray[np.float64]:
        """Score prepared texts with the same tokenizer and limit as training."""
        return i2_probabilities(
            self.model, self._examples([self.adapter.encode_prepared(text) for text in prepared]),
            pad_id=self.adapter.pad_token_id, device=self.device,
        )

    def logits(self, prepared: Sequence[str]) -> NDArray[np.float32]:
        """Score prepared clauses as raw FP32 logits."""
        return i2_logits(
            self.model, self._examples([self.adapter.encode_prepared(text) for text in prepared]),
            pad_id=self.adapter.pad_token_id, device=self.device,
        )

    def evidence(self, raw: str, segmenter: Segmenter) -> list[InsightPair]:
        """Score a raw review and return evidence with original offsets."""
        encoded = self.adapter.encode_raw(raw, segmenter)
        probabilities = i2_probabilities(
            self.model, self._examples([encoded]), pad_id=self.adapter.pad_token_id, device=self.device,
        )
        return scored_evidence(
            raw, probabilities[0], self.selection.threshold,
            lambda clauses: self.logits([
                segmenter.segment(segmenter.normalize_tone(clause)) if self.selection.backbone == "phobert" else clause
                for clause in clauses
            ]),
        )

    def labels(self, texts: Sequence[str], segmenter: Segmenter) -> list[frozenset[str]]:
        """Predict one set per raw text at the selected global threshold."""
        encoded = [self.adapter.encode_raw(text, segmenter) for text in texts]
        probabilities = i2_probabilities(
            self.model, self._examples(encoded),
            pad_id=self.adapter.pad_token_id, device=self.device,
        )
        return threshold_pairs(probabilities, self.selection.threshold)

    @staticmethod
    def _examples(encoded: Sequence[EncodedInput]) -> list[NeuralExample]:
        return [NeuralExample(str(i), item.input_ids, item.special_tokens_mask, None)
                for i, item in enumerate(encoded)]
