"""Synthetic CPU tests for E02 one-time fp32 Dev calibration and validity rules."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from torch import nn

from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.evaluation.metrics import ece15_q, ece15_top
from reviewtrust.models.neural import M4Model
from reviewtrust.training.calibration_run import (
    calibration_plan,
    evaluate_dev_calibration,
    load_calibration_config,
    predict_logits_fp32,
    reliability_bins,
    run_calibration,
)
from reviewtrust.training.neural import NeuralExample

REPO = Path(__file__).resolve().parents[1]


class _TinyEncoder(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.config = SimpleNamespace(hidden_size=768)
        self.embed = nn.Embedding(32, 16, padding_idx=1)
        self.up = nn.Linear(16, 768)

    def forward(self, input_ids: torch.Tensor, attention_mask: torch.Tensor, return_dict: bool = True):
        return SimpleNamespace(last_hidden_state=self.up(self.embed(input_ids)))


def test_calibration_config_and_data_free_plan():
    cfg_path = REPO / "configs/calibration_v1.yaml"
    cfg = load_calibration_config(cfg_path)
    assert cfg["models"] == ["M4", "M5"]
    assert cfg["seed"] == 42
    assert cfg["expected_dev_rows"] == 1589
    assert cfg["license_fallback_required"] is False
    plan = calibration_plan(cfg_path)
    assert plan["test_used"] is False
    assert plan["runs_started"] == 0
    assert "fp32" in plan["precision"]


def test_reliability_bins_exactly_reproduce_ece15():
    rng = np.random.default_rng(123)
    raw = rng.standard_normal((250, 4))
    probs = np.exp(raw - raw.max(axis=1, keepdims=True))
    probs /= probs.sum(axis=1, keepdims=True)
    labels = rng.integers(0, 4, size=250, dtype=np.int64)

    top_bins = reliability_bins(probs.max(axis=1), probs.argmax(axis=1) == labels, num_bins=15)
    assert len(top_bins) == 15
    assert sum(item["count"] for item in top_bins) == 250
    reconstructed_top = sum(item["weight"] * item["abs_gap"] for item in top_bins if item["count"] > 0)
    assert np.isclose(reconstructed_top, ece15_top(labels, probs), rtol=0, atol=1e-15)

    q_bins = reliability_bins(1.0 - probs[:, 0], labels > 0, num_bins=15)
    reconstructed_q = sum(item["weight"] * item["abs_gap"] for item in q_bins if item["count"] > 0)
    assert np.isclose(reconstructed_q, ece15_q(labels, probs), rtol=0, atol=1e-15)


def test_evaluate_dev_calibration_overconfident_logits_applies_temperature():
    rng = np.random.default_rng(42)
    labels = rng.integers(0, 4, size=300, dtype=np.int64)
    # Create overconfident logits (high temperature > 1 should strictly reduce NLL).
    logits = rng.standard_normal((300, 4)) * 2.0
    logits[np.arange(300), labels] += 3.5
    # Introduce some errors so optimal T is strictly interior rather than hitting a bound.
    wrong = np.arange(0, 300, 5)
    logits[wrong, (labels[wrong] + 1) % 4] += 6.0

    report = evaluate_dev_calibration(logits.astype(np.float32), labels)
    cal = report["calibration"]
    assert cal["applied"] is True
    assert cal["T"] > 1.0
    assert cal["nll_after"] < cal["nll_before"]
    assert cal["validity_checks"]["interior_to_bounds"] is True
    assert cal["validity_checks"]["nll_non_increasing"] is True
    assert cal["validity_checks"]["argmax_identical"] is True
    assert report["raw"]["macro_f1"] == report["calibrated"]["macro_f1"]
    assert report["raw"]["reliability_diagram"]["in_sample_after_dev_fit"] is False
    assert report["calibrated"]["reliability_diagram"]["in_sample_after_dev_fit"] is True
    assert sum(report["state_transitions"].values()) == 300


def test_evaluate_dev_calibration_boundary_solution_falls_back_to_t1():
    # Perfectly separable logits push optimal T -> 0.05 (lower bound) => must fall back to T=1, applied=False.
    labels = np.array([0, 1, 2, 3] * 25, dtype=np.int64)
    logits = np.full((100, 4), -2.0, dtype=np.float32)
    logits[np.arange(100), labels] = 2.0
    report = evaluate_dev_calibration(logits, labels)
    cal = report["calibration"]
    assert cal["applied"] is False
    assert cal["T"] == 1.0
    assert cal["nll_after"] == cal["nll_before"]
    assert report["changed_state_rows"] == 0


def test_evaluate_dev_calibration_tracks_mixed_evidence_state_shift():
    # Build logits where class 0 is argmax (NO-SPAM) with 3 rival spam classes close behind:
    # at T=1 p_NO > 0.5 (NO_SPAM_TOP), at higher T p_NO drops below 0.5 (MIXED_EVIDENCE).
    logits = np.array(
        [[1.4, 0.2, 0.2, 0.2]] * 10
        + [[5.0, -5.0, -5.0, -5.0]] * 40
        + [[-5.0, 5.0, -5.0, -5.0]] * 40
        + [[5.0, 0.0, 0.0, 0.0]] * 15,
        dtype=np.float32,
    )
    labels = np.array([0] * 10 + [0] * 40 + [1] * 40 + [2] * 15, dtype=np.int64)
    report = evaluate_dev_calibration(logits, labels)
    assert report["calibration"]["applied"] is True
    assert report["calibration"]["T"] > 1.5
    assert report["raw"]["decision_states"]["NO_SPAM_TOP"] > report["calibrated"]["decision_states"]["NO_SPAM_TOP"]
    assert report["calibrated"]["decision_states"]["MIXED_EVIDENCE"] >= 10
    assert report["state_transitions"].get("NO_SPAM_TOP->MIXED_EVIDENCE", 0) >= 10


def test_predict_logits_fp32_preserves_order_and_ignores_labels():
    torch.manual_seed(0)
    model = M4Model(_TinyEncoder())
    examples = [
        NeuralExample(f"dev:{i}", (0, 3 + i, 5 + i, 2), (1, 0, 0, 1), label=i % 4)
        for i in range(10)
    ]
    a = predict_logits_fp32(model, examples, batch_size=3, pad_token_id=1, device=torch.device("cpu"))
    flipped = [
        NeuralExample(item.row_id, item.input_ids, item.special_tokens_mask, label=3 - int(item.label or 0))
        for item in examples
    ]
    b = predict_logits_fp32(model, flipped, batch_size=7, pad_token_id=1, device=torch.device("cpu"))
    assert a.dtype == np.float32 and a.shape == (10, 4)
    np.testing.assert_allclose(a, b, rtol=0, atol=1e-6)


def test_run_calibration_enforces_gate_and_write_once_lock(tmp_path: Path):
    cfg_path = REPO / "configs/calibration_v1.yaml"
    with pytest.raises(SchemaError, match="design-freeze"):
        run_calibration(cfg_path, tmp_path / "data", tmp_path / "e02", has_gate=lambda _: False)

    existing_out = tmp_path / "e02_done"
    (existing_out / "predictions").mkdir(parents=True)
    with pytest.raises(FrozenArtifactError, match="only once"):
        run_calibration(
            cfg_path,
            tmp_path / "data",
            existing_out,
            has_gate=lambda tag: tag == "design-freeze",
        )

    existing_pub = tmp_path / "calibration.json"
    existing_pub.write_text("{}", encoding="utf-8")
    with pytest.raises(FrozenArtifactError, match="already exists"):
        run_calibration(
            cfg_path,
            tmp_path / "data",
            tmp_path / "e02_fresh",
            public_output=existing_pub,
            has_gate=lambda tag: tag == "design-freeze",
        )


def test_cli_plan_and_locked_execute(capsys, tmp_path: Path):
    spec = importlib.util.spec_from_file_location("run_calibration", REPO / "scripts/run_calibration.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.main(["--config", str(REPO / "configs/calibration_v1.yaml")]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["models"] == ["M4", "M5"] and plan["test_used"] is False

    rc = module.main(
        ["--config", str(REPO / "configs/calibration_v1.yaml"), "--data", str(tmp_path), "--execute"],
        has_gate=lambda _: False,
    )
    assert rc == 1
    assert "SchemaError" in capsys.readouterr().err
