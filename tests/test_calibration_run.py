"""Synthetic CPU tests for E02 one-time fp32 Dev calibration and validity rules."""

import importlib.util
import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import numpy as np
import pytest
import torch
from torch import nn

from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.evaluation.metrics import ece15_q, ece15_top
from reviewtrust.models.neural import M4Model
from reviewtrust.training import calibration_run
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
    repo_root = tmp_path / "checkout"
    with pytest.raises(SchemaError, match="design-freeze"):
        run_calibration(cfg_path, tmp_path / "data", tmp_path / "e02", repo_root=repo_root, has_gate=lambda _: False)

    existing_out = tmp_path / "e02_done"
    (existing_out / "predictions").mkdir(parents=True)
    with pytest.raises(FrozenArtifactError, match="only once"):
        run_calibration(
            cfg_path,
            tmp_path / "data",
            existing_out,
            repo_root=repo_root,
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
            repo_root=repo_root,
            has_gate=lambda tag: tag == "design-freeze",
        )


def test_existing_canonical_calibration_blocks_alternate_outputs(tmp_path, monkeypatch):
    root = tmp_path / "checkout"
    canonical = root / "reproducibility/metrics/calibration.json"
    canonical.parent.mkdir(parents=True)
    canonical.write_bytes(b"{}\n")

    def stop_before_input_access(_path):
        pytest.fail("Existing calibration was ignored before input access.")

    monkeypatch.setattr(calibration_run, "load_calibration_config", stop_before_input_access)
    with pytest.raises(FrozenArtifactError, match="already exists"):
        run_calibration(
            root / "configs/calibration_v1.yaml", root / "data", root / "artifacts/new-output",
            public_output=root / "new-calibration.json", repo_root=root, has_gate=lambda _: True,
        )
    assert canonical.read_bytes() == b"{}\n"


def test_calibration_reserves_one_attempt_before_loading_dev_labels(tmp_path, monkeypatch):
    cfg_path = REPO / "configs/calibration_v1.yaml"
    cfg = load_calibration_config(cfg_path)
    root = tmp_path / "checkout"
    root.mkdir()
    for key in ("backbones_config", "segmenter_config"):
        cfg[key] = str(REPO / cfg[key])
    cfg["device"] = "cpu"
    heldout_cache = root / "synthetic-cache.parquet"
    heldout_cache.touch()
    heldout_evidence = root / "heldout.json"
    heldout_evidence.write_text(json.dumps({"cache_sha256": "a" * 64}), encoding="utf-8")
    cfg["heldout_cache_path"] = str(heldout_cache)
    cfg["heldout_evidence_path"] = str(heldout_evidence)
    e01 = root / cfg["e01_artifacts_dir"]
    e01.mkdir(parents=True)
    checkpoint = b"synthetic checkpoint bytes"
    vocabulary = b'{"categories": {}}'
    (e01 / "weights.safetensors").write_bytes(checkpoint)
    (e01 / "categories.json").write_bytes(vocabulary)
    vocabulary_hash = sha256(vocabulary).hexdigest()
    summary = {
        "status": "complete",
        "held_out_used": False,
        "m5_category_vocabulary": {"path": "categories.json", "sha256": vocabulary_hash},
        "neural": {name: {
            "model_id": name,
            "seed": 42,
            "final_checkpoint_relative_path": "weights.safetensors",
            "final_checkpoint_sha256": sha256(checkpoint).hexdigest(),
            "category_vocabulary_sha256": vocabulary_hash,
        } for name in ("M4", "M5")},
    }
    summary_bytes = json.dumps(summary).encode("utf-8")
    (e01 / "summary.json").write_bytes(summary_bytes)
    (e01 / "summary.sha256").write_text(sha256(summary_bytes).hexdigest(), encoding="utf-8")

    first_access = Event()
    release_first = Event()

    def interrupt_before_data(*_args, **_kwargs):
        if not first_access.is_set():
            first_access.set()
            assert release_first.wait(timeout=10)
        raise RuntimeError("Synthetic interruption before any Dev data.")

    monkeypatch.setattr(calibration_run, "load_calibration_config", lambda _path: cfg)
    monkeypatch.setattr(calibration_run, "CachedSegmenter", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(calibration_run, "verify_corpora", lambda _path: None)
    monkeypatch.setattr(calibration_run, "load_benchmark", interrupt_before_data)

    def attempt(name):
        return run_calibration(
            cfg_path, root / "data", root / "artifacts" / name,
            public_output=root / f"{name}.json", repo_root=root, has_gate=lambda _: True,
        )

    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(attempt, "first")
        try:
            assert first_access.wait(timeout=10)
            with pytest.raises(FrozenArtifactError, match="only once"):
                attempt("second")
        finally:
            release_first.set()
        with pytest.raises(RuntimeError, match="Synthetic interruption"):
            first.result(timeout=10)

    with pytest.raises(FrozenArtifactError, match="only once"):
        attempt("retry-after-failure")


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
