import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import torch
from torch import nn

from reviewtrust.evaluation.test_event_guard import (
    GUARD_CLASSICAL_FILES,
    GUARD_NEURAL_FILES,
    _score_refit,
    prediction_rows,
    run_guard_classical,
    run_guard_neural,
)
from reviewtrust.models.backbones import TokenizerAdapter
from reviewtrust.models.neural import M5Model


class _Tokenizer:
    pad_token_id = 0

    @staticmethod
    def num_special_tokens_to_add(pair: bool = False) -> int:
        return 2

    @staticmethod
    def encode(text: str, *, add_special_tokens: bool, truncation: bool) -> list[int]:
        return [5] * len(text.split())

    def __call__(self, text: str, **options: object) -> dict[str, list[int]]:
        content = self.encode(text, add_special_tokens=False, truncation=False)
        return {"input_ids": [1, *content, 2], "special_tokens_mask": [1, *([0] * len(content)), 1]}


class _SyntheticEncoder(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.config = SimpleNamespace(hidden_size=768)
        self.hidden = nn.Embedding(8, 768)

    def forward(
        self, input_ids: torch.Tensor, attention_mask: torch.Tensor, return_dict: bool,
    ) -> SimpleNamespace:
        assert input_ids.is_cpu and self.hidden.weight.dtype == torch.float32
        return SimpleNamespace(last_hidden_state=self.hidden(input_ids))


def test_test_artifact_registry_covers_frozen_models_once() -> None:
    files = GUARD_CLASSICAL_FILES + GUARD_NEURAL_FILES
    assert len(set(files)) == len(files)
    benchmark = {name for name in files if name.startswith("guard-benchmark.")}
    assert len(benchmark) == 18
    assert {"guard-benchmark.R1.seed13.jsonl", "guard-benchmark.M5.seed42.jsonl"} <= benchmark
    assert sum(name.startswith("guard-raw-only.") for name in files) == 15
    assert sum(name.startswith("guard-robustness-") for name in files) == 20
    assert {"guard-live.M4.seed42.jsonl", "guard-anchor.M4.seed42.jsonl"} <= set(files)


def test_guard_phase_denied_before_private_input(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="active verified Test event"):
        run_guard_classical(tmp_path, has_gate=lambda _: False)
    with pytest.raises(ValueError, match="active verified Test event"):
        run_guard_neural(tmp_path, device="cpu", has_gate=lambda _: False)
    assert list(tmp_path.iterdir()) == []


def test_private_predictions_have_calibrated_and_raw_probabilities_without_text() -> None:
    frame = pd.DataFrame(
        {
            "row_id": ["fake:0", "fake:2"],
            "label": [0, 1],
            "review_text": ["private payload", "private payload"],
            "cluster": ["group-1", "group-1"],
        }
    )
    logits = np.array([[4, 2, 1, 0]], dtype=np.float32)
    payload = prediction_rows(frame, logits=logits, eligible=[True, False], temperature=2.0)
    first, second = map(json.loads, payload.splitlines())
    assert first["predicted"] == 0 and first["calibrated_probabilities"][0] < first["probabilities"][0]
    assert first["cluster"] == "group-1" and first["gold"] == 0
    assert second["row_id"] == "fake:2" and second["gold"] == 1
    assert second["predicted"] is None and second["probabilities"] is None
    assert b"private payload" not in payload


def test_margin_predictions_keep_scores_without_probabilities() -> None:
    frame = pd.DataFrame({"row_id": ["fake:0"], "label": [1]})
    payload = prediction_rows(frame, margins=np.array([[-1.0, 3.0, 1.0, 2.0]]))
    record = json.loads(payload)
    assert record["predicted"] == 1
    assert record["probabilities"] is None
    assert record["margins"] == [-1.0, 3.0, 1.0, 2.0]


def test_actual_context_model_scores_only_eligible_synthetic_rows() -> None:
    frame = pd.DataFrame({
        "row_id": ["fake:1", "fake:3"], "label": [0, 2], "product_category": ["device", "device"],
        "segmented_text": ["pin tốt", "thiếu mô_tả"], "copy_containment": [0.2, 0.0],
    })
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(42)
        model = M5Model(_SyntheticEncoder(), 1)
    payload = _score_refit(
        model, frame, TokenizerAdapter(_Tokenizer(), "phobert"), torch.device("cpu"),
        segmented=True, temperature=1.25,
        descriptions={"fake:1": np.ones((2, 768), dtype=np.float32)}, vocabulary={"device": 1},
    )
    scored, skipped = map(json.loads, payload.splitlines())
    assert scored["context_eligible"] is True and sum(scored["probabilities"]) == pytest.approx(1)
    assert scored["calibrated_probabilities"] != scored["probabilities"]
    assert skipped["context_eligible"] is False and skipped["predicted"] is None
