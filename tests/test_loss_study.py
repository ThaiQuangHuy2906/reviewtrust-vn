"""N04 compares L1/L2 with the verified N03 L0 baseline on the same frozen rows."""

import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from reviewtrust.data.storage import json_bytes
from reviewtrust.training import loss_study, screen
from reviewtrust.training.registry import save_predictions

CONFIG = Path("configs/neural_loss_v1.yaml")
ROWS = 18


def gold() -> np.ndarray:
    return np.arange(ROWS) % 4


def logits_for(row_ids, mode: str) -> np.ndarray:
    """``correct`` predicts every gold label; ``baseline`` misses each SPAM-1 row."""
    values = np.zeros((len(row_ids), 4), dtype=np.float32)
    for index, row_id in enumerate(row_ids):
        label = int(row_id.split(":")[1]) % 4
        values[index, 0 if mode == "baseline" and label == 1 else label] = 3
    return values


def write_baseline(directory: Path, *, sd_l0: float = 0.0) -> str:
    """Write an N03-shaped private summary and seed-42 fold predictions."""
    folds, pooled = [], np.empty((ROWS, 4), dtype=np.float32)
    for fold in range(3):
        run_id = f"N03.M4.phobert.lr2e-05.seed42.fold{fold}"
        ids = [f"train:{index}" for index in range(6 * fold, 6 * fold + 6)]
        logits = logits_for(ids, "baseline")
        hashes = save_predictions(run_id, directory=directory / "predictions", row_ids=np.asarray(ids),
                                  logits=logits, labels=gold()[6 * fold:6 * fold + 6])
        pooled[6 * fold:6 * fold + 6] = logits
        folds.append({"run_id": run_id, "fold": fold, "prediction_hashes": hashes})
    summary = {
        "version": "backbone_screen_v1", "status": "complete", "manifest": "cv3_row", "B_star": "phobert",
        "learning_rate": 2e-05, "loss": "L0", "SD_L0": sd_l0, "selection_performed": True,
        "held_out_used": False, "finalist_seeds": {"42": {"pooled": screen._report(gold(), pooled), "folds": folds}},
    }
    payload = json_bytes(summary)
    (directory / "summary.json").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    (directory / "summary.sha256").write_text(digest + "\n")
    return digest


def write_config(tmp_path: Path, baseline: Path, digest: str, **changes) -> Path:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document.update(
        baseline_dir=str(baseline), baseline_summary_sha256=digest,
        backbones_config=str(Path("configs/backbones.yaml").resolve()),
        segmenter_config=str(Path("configs/text/segmenter.yaml").resolve()),
    )
    document.update(changes)
    path = tmp_path / "configs" / "loss.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def install(tmp_path, monkeypatch, modes):
    import torch
    from test_neural import FakeTokenizer
    from test_neural_runner import synthetic_frame

    from reviewtrust.training import neural_runner

    frame = synthetic_frame()
    manifest = {f"train:{index}": index // 6 for index in range(ROWS)}
    monkeypatch.setattr(loss_study, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda device: "synthetic CPU fixture")
    monkeypatch.setattr(loss_study, "prepared_train", lambda *a, **k: frame.copy())
    monkeypatch.setattr(loss_study, "load_manifest", lambda *a, **k: manifest)
    monkeypatch.setattr(neural_runner, "inner_split", lambda ids, *a, **k: (ids[:8], ids[8:]))
    monkeypatch.setattr(loss_study, "pinned_tokenizer", lambda *a, **k: (FakeTokenizer(), {"synthetic": "fixture"}))
    monkeypatch.setattr(loss_study, "load_backbone", lambda *a, **k: pytest.fail("Synthetic orchestration only"))
    data = tmp_path / "data"
    (data / "interim").mkdir(parents=True)
    (data / "interim/segmented_v2.parquet").write_bytes(b"synthetic verified cache")
    baseline = tmp_path / "n03"
    config = write_config(tmp_path, baseline, write_baseline(baseline))
    calls = []

    def fit(cfg, fitting, stopping, scoring):
        assert all(item.label is None for item in scoring)
        assert not {item.row_id for item in scoring} & {item.row_id for item in [*fitting, *stopping]}
        assert cfg.learning_rate == 2e-5 and cfg.loss_id in {"L1", "L2"}
        assert cfg.checkpoint_retention == "latest_best"
        calls.append((cfg.loss_id, cfg.seed))
        cfg.checkpoint_dir.mkdir(parents=True)
        (cfg.checkpoint_dir / "best.safetensors").write_bytes(b"synthetic weights")
        ids = tuple(item.row_id for item in scoring)
        return SimpleNamespace(score_row_ids=ids, score_logits=logits_for(ids, modes[cfg.loss_id]),
                               best_epoch=2, epochs_run=4, best_stop_nll=.5, history=[], runtime_seconds=1.)

    monkeypatch.setattr(loss_study, "train_fold", fit)
    return config, data, baseline, calls


def test_plan_never_loads_data_or_model(monkeypatch):
    monkeypatch.setattr(loss_study, "prepared_train", lambda *a, **k: pytest.fail("No data in plan"))
    monkeypatch.setattr(loss_study, "load_backbone", lambda *a, **k: pytest.fail("No encoder in plan"))
    plan = loss_study.loss_plan(CONFIG)
    assert plan["candidate_fits"] == 6 and plan["maximum_total_fits"] == 12
    assert plan["fits_started"] == 0 and plan["held_out_used"] is False


@pytest.mark.parametrize("change", [
    {"backbone": "visobert"}, {"learning_rate": 3e-5}, {"seed": 13}, {"candidates": ["L1"]},
    {"candidates": ["L1", "L3"]}, {"contingent_seeds": [13]}, {"manifest": "gcv3_product"},
    {"batch_size": 32}, {"max_epochs": 5}, {"baseline_summary_sha256": "abc"}, {"local_files_only": "no"},
])
def test_config_rejects_a_changed_recipe(tmp_path, change):
    with pytest.raises(ValueError):
        loss_study.load_loss_config(write_config(tmp_path, tmp_path, "0" * 64, **change))


def test_baseline_hash_mismatch_stops_before_corpus_access(tmp_path, monkeypatch):
    config, data, baseline, _ = install(tmp_path, monkeypatch, {"L1": "correct", "L2": "baseline"})
    monkeypatch.setattr(loss_study, "prepared_train", lambda *a, **k: pytest.fail("No corpus before baseline"))
    config = write_config(tmp_path, baseline, "f" * 64)
    with pytest.raises(ValueError, match="baseline"):
        loss_study.run_loss_study(config, data, tmp_path / "run")


def test_tampered_baseline_prediction_is_rejected(tmp_path, monkeypatch):
    config, data, baseline, _ = install(tmp_path, monkeypatch, {"L1": "correct", "L2": "baseline"})
    next((baseline / "predictions").rglob("logits.npy")).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="fingerprint"):
        loss_study.run_loss_study(config, data, tmp_path / "run")


def test_baseline_rows_must_match_the_frozen_folds(tmp_path, monkeypatch):
    config, data, _, _ = install(tmp_path, monkeypatch, {"L1": "correct", "L2": "baseline"})
    shifted = {f"train:{index}": (index + 1) % 18 // 6 for index in range(ROWS)}
    monkeypatch.setattr(loss_study, "load_manifest", lambda *a, **k: shifted)
    with pytest.raises(ValueError, match="rows"):
        loss_study.run_loss_study(config, data, tmp_path / "run")


def test_replacement_runs_contingent_seeds_and_resumes(tmp_path, monkeypatch):
    config, data, _, calls = install(tmp_path, monkeypatch, {"L1": "correct", "L2": "baseline"})
    output = tmp_path / "run"
    result = loss_study.run_loss_study(config, data, output)
    assert result["status"] == "complete" and result["selected_loss"] == "L1"
    assert result["decision"]["qualified"] == ["L1"]
    assert result["decision"]["reasons"]["L2"] == ["BELOW_MARGIN"]
    assert sorted(calls) == sorted([("L1", 42)] * 3 + [("L2", 42)] * 3 + [("L1", 13)] * 3 + [("L1", 2026)] * 3)
    assert result["total_fits"] == 12 and set(result["selected_recipe_seeds"]) == {"13", "42", "2026"}
    assert result["SD_selected"] == 0 and len(result["selected_recipe_best_epochs"]) == 9
    assert result["baseline"]["L0_seed42"]["macro_f1"] < result["candidates"]["L1"]["pooled"]["macro_f1"]
    assert not list(output.rglob("*.safetensors"))
    text = json.dumps(result, ensure_ascii=False)
    assert "train:0" not in text and "Pin sạc tốt" not in text
    monkeypatch.setattr(loss_study, "train_fold", lambda *a: pytest.fail("Completed fits must not run again"))
    monkeypatch.setattr(loss_study, "pinned_tokenizer", lambda *a, **k: pytest.fail("No tokenizer on resume"))
    assert loss_study.run_loss_study(config, data, output) == result


def test_keeping_l0_runs_only_the_six_candidate_fits(tmp_path, monkeypatch):
    config, data, _, calls = install(tmp_path, monkeypatch, {"L1": "baseline", "L2": "baseline"})
    result = loss_study.run_loss_study(config, data, tmp_path / "run")
    assert result["selected_loss"] == "L0" and len(calls) == 6
    assert result["selected_recipe_seeds"] == {} and result["SD_selected"] is None
    assert result["decision"]["reasons"] == {"L1": ["BELOW_MARGIN"], "L2": ["BELOW_MARGIN"]}


def test_session_limit_stops_between_fits_without_a_decision(tmp_path, monkeypatch):
    config, data, _, calls = install(tmp_path, monkeypatch, {"L1": "correct", "L2": "baseline"})
    output = tmp_path / "run"
    partial = loss_study.run_loss_study(config, data, output, max_new_fits=2)
    assert partial["status"] == "pending" and partial["selection_performed"] is False and len(calls) == 2
    assert not (output / "summary.json").exists()
    result = loss_study.run_loss_study(config, data, output)
    assert len(calls) == 12 and result["total_fits"] == 12


def test_unrelated_output_directory_is_refused(tmp_path, monkeypatch):
    config, data, _, _ = install(tmp_path, monkeypatch, {"L1": "correct", "L2": "baseline"})
    output = tmp_path / "busy"
    output.mkdir()
    (output / "keep.txt").write_text("unrelated")
    with pytest.raises(ValueError, match="output"):
        loss_study.run_loss_study(config, data, output)
    assert (output / "keep.txt").read_text() == "unrelated"
