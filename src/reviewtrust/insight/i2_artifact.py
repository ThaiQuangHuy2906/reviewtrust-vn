"""Load only the verified seed-42 I2 selected by the complete UIT Dev screen."""

import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import torch
from numpy.typing import NDArray
from safetensors.torch import load_file

from reviewtrust.insight.i1 import threshold_pairs
from reviewtrust.insight.i2 import BACKBONE_ORDER, RATES, I2Trial, i2_probabilities, select_i2
from reviewtrust.models.backbones import TokenizerAdapter, load_backbone, load_backbone_specs, load_tokenizer
from reviewtrust.models.neural import InsightModel
from reviewtrust.text.segment import Segmenter, sha256_file
from reviewtrust.training.neural import NeuralExample


class I2Artifact:
    """Score texts with one full-screen selection and its seed-42 weights."""

    def __init__(self, run: Path, device: str = "cpu") -> None:
        report = json.loads((run / "report.json").read_text(encoding="utf-8"))
        selected = I2Trial(**report["selected"])
        observed_grid = set()
        trials = []
        for item in report["runs"]:
            record = item["record"]
            if record["seed"] == 42:
                backbone, rate = record["config"]["backbone"], record["config"]["learning_rate"]
                observed_grid.add((backbone, rate))
                for threshold, metrics in record["metrics"].items():
                    trials.append(I2Trial(backbone, rate, float(threshold), metrics["pair_micro_f1"]))
        if (
            len(report["runs"]) != 11 or len(trials) != 27
            or observed_grid != {(b, r) for b in BACKBONE_ORDER for r in RATES}
            or selected != select_i2(trials)
        ):
            raise ValueError("I2 requires the full registered screen and the same selection.")
        run_id = f"i2-{selected.backbone}-{RATES.index(selected.rate)}-s42"
        result = next(item for item in report["runs"] if item["record"]["run_id"] == run_id)
        weights = run / "jobs" / run_id / "checkpoints/best.safetensors"
        self.weights_sha256 = sha256_file(weights)
        spec = load_backbone_specs()[selected.backbone]
        if self.weights_sha256 != result["weights_sha256"] or spec.revision != result["record"]["backbone_revision"]:
            raise ValueError("I2 weights or backbone differ from the recorded seed-42 candidate.")
        self.selection = selected
        self.device = torch.device(device)
        self.adapter = TokenizerAdapter(load_tokenizer(spec, local_files_only=True), spec.name)
        self.model = InsightModel(load_backbone(spec, local_files_only=True)).to(self.device)
        self.model.load_state_dict(load_file(str(weights), device=str(self.device)))

    def probabilities(self, prepared: Sequence[str]) -> NDArray[np.float64]:
        """Score prepared texts with the same tokenizer and limit as training."""
        encoded = [self.adapter.encode_prepared(text) for text in prepared]
        return i2_probabilities(
            self.model, [NeuralExample(str(i), item.input_ids, item.special_tokens_mask, None)
                         for i, item in enumerate(encoded)],
            pad_id=self.adapter.pad_token_id, device=self.device,
        )

    def labels(self, texts: Sequence[str], segmenter: Segmenter) -> list[frozenset[str]]:
        """Predict one set per raw text at the selected global threshold."""
        encoded = [self.adapter.encode_raw(text, segmenter) for text in texts]
        probabilities = i2_probabilities(
            self.model, [NeuralExample(str(i), item.input_ids, item.special_tokens_mask, None)
                         for i, item in enumerate(encoded)],
            pad_id=self.adapter.pad_token_id, device=self.device,
        )
        return threshold_pairs(probabilities, self.selection.threshold)
