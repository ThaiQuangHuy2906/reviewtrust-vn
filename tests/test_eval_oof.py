"""N17 extracts private seed-42 gcv3_product OOF logits for VietTrust-Eval and VietTrust-Anchor rows."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from reviewtrust.data.storage import json_bytes
from reviewtrust.training import eval_oof
from reviewtrust.training.registry import save_predictions

ROWS = 18
EVAL = [{"row_id": "train:1", "subset": "dev"}, {"row_id": "train:8", "subset": "test"},
        {"row_id": "train:15", "subset": "test"}]
ANCHOR = [{"row_id": "train:3"}, {"row_id": "train:12"}]


def write_summary(directory: Path, summary: dict) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    payload = json_bytes(summary)
    (directory / "summary.json").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    (directory / "summary.sha256").write_text(digest + "\n")
    return digest


def fold_records(directory: Path, prefix: str, offset: float) -> list[dict]:
    records = []
    for fold in range(3):
        ids = [f"train:{index}" for index in range(ROWS) if index // 6 == fold]
        logits = np.asarray([[offset + int(row.split(":")[1]), 0, 0, 0] for row in ids], dtype=np.float32)
        run_id = f"{prefix}.seed42.fold{fold}"
        hashes = save_predictions(run_id, directory=directory / "predictions", row_ids=np.asarray(ids),
                                  logits=logits, labels=np.zeros(len(ids), dtype=np.int64))
        records.append({"run_id": run_id, "fold": fold, "prediction_hashes": hashes})
    return records


def install(tmp_path, monkeypatch, *, groups=None):
    n05 = {"status": "complete", "task": "N05", "manifest": "gcv3_product",
           "seeds": {"42": {"folds": fold_records(tmp_path / "n05", "N05.M4.phobert.lr2e-05.L0", 0.)}}}
    n07 = {"status": "complete", "tasks": ["N07", "N08"],
           "gcv3_product": {"42": {"folds": fold_records(tmp_path / "n07", "N07.M5.phobert.gcv3_product.lr2e-05",
                                                         100.)}}}
    document = {"version": "eval_oof_v1", "seed": 42,
                "m4_dir": str(tmp_path / "n05"), "m4_summary_sha256": write_summary(tmp_path / "n05", n05),
                "m5_dir": str(tmp_path / "n07"), "m5_summary_sha256": write_summary(tmp_path / "n07", n07)}
    config = tmp_path / "configs" / "eval_oof.yaml"
    config.parent.mkdir(parents=True)
    config.write_text(yaml.safe_dump(document), encoding="utf-8")
    frame = pd.DataFrame({"row_id": [f"train:{index}" for index in range(ROWS)]})
    labels = groups or [f"group-{index // 3}" for index in range(ROWS)]
    monkeypatch.setattr(eval_oof, "_TRAIN_ROWS", ROWS)
    monkeypatch.setattr(eval_oof, "verify_corpora", lambda data: None)
    monkeypatch.setattr(eval_oof, "load_benchmark", lambda *a, **k: frame.copy())
    monkeypatch.setattr(eval_oof, "product_groups", lambda rows: pd.Series(labels))
    monkeypatch.setattr(eval_oof, "load_manifest", lambda *a, **k: {f"train:{i}": i // 6 for i in range(ROWS)})
    monkeypatch.setattr(eval_oof, "load_eval_manifest", lambda data: EVAL)
    monkeypatch.setattr(eval_oof, "load_anchor_manifest", lambda data: ANCHOR)
    return config


def test_extracts_both_models_for_both_sets_in_manifest_order(tmp_path, monkeypatch):
    config = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    summary = eval_oof.extract_eval_oof(config, tmp_path / "data", output)
    assert summary["sets"]["eval"] == {"rows": 3, "rows_per_fold": [1, 1, 1], "subsets": {"dev": 1, "test": 2}}
    assert summary["sets"]["anchor"] == {"rows": 2, "rows_per_fold": [1, 0, 1]}
    assert summary["temperature_applied"] is False and summary["labels_used"] is False
    for model, offset in (("M4", 0.), ("M5", 100.)):
        arrays = output / "predictions" / f"N17.{model}.gcv3_product.seed42.eval"
        assert np.load(arrays / "row_ids.npy", allow_pickle=False).tolist() == ["train:1", "train:8", "train:15"]
        assert np.load(arrays / "logits.npy", allow_pickle=False)[:, 0].tolist() == [offset + 1, offset + 8,
                                                                                    offset + 15]
        assert np.load(arrays / "folds.npy", allow_pickle=False).tolist() == [0, 1, 2]
    assert "train:" not in json.dumps(summary)
    monkeypatch.setattr(eval_oof, "load_benchmark", lambda *a, **k: pytest.fail("No data on resume"))
    assert eval_oof.extract_eval_oof(config, tmp_path / "data", output) == summary


def test_a_product_group_across_folds_stops_the_extraction(tmp_path, monkeypatch):
    groups = [f"group-{index // 3}" for index in range(ROWS)]
    groups[6] = "group-0"  # row 6 is in fold 1, group-0 is in fold 0
    config = install(tmp_path, monkeypatch, groups=groups)
    with pytest.raises(ValueError, match="spans"):
        eval_oof.extract_eval_oof(config, tmp_path / "data", tmp_path / "run")


def test_changed_source_predictions_stop_before_writing(tmp_path, monkeypatch):
    config = install(tmp_path, monkeypatch)
    target = tmp_path / "n07/predictions/N07.M5.phobert.gcv3_product.lr2e-05.seed42.fold1/logits.npy"
    np.save(target, np.ones((6, 4), dtype=np.float32), allow_pickle=False)
    with pytest.raises(ValueError, match="fingerprint"):
        eval_oof.extract_eval_oof(config, tmp_path / "data", tmp_path / "run")
    assert not (tmp_path / "run/summary.json").exists()
    assert not (tmp_path / "run/predictions").exists()


def test_summary_hash_mismatch_stops_before_data_access(tmp_path, monkeypatch):
    config = install(tmp_path, monkeypatch)
    document = yaml.safe_load(config.read_text(encoding="utf-8"))
    document["m4_summary_sha256"] = "f" * 64
    config.write_text(yaml.safe_dump(document), encoding="utf-8")
    monkeypatch.setattr(eval_oof, "load_benchmark", lambda *a, **k: pytest.fail("No data before references"))
    with pytest.raises(ValueError, match="N05"):
        eval_oof.extract_eval_oof(config, tmp_path / "data", tmp_path / "run")


@pytest.mark.parametrize("change", [{"seed": 13}, {"version": "eval_oof_v2"}, {"m5_summary_sha256": "abc"},
                                    {"m4_dir": ""}])
def test_config_rejects_changes(tmp_path, monkeypatch, change):
    config = install(tmp_path, monkeypatch)
    document = yaml.safe_load(config.read_text(encoding="utf-8"))
    document.update(change)
    config.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError):
        eval_oof.load_oof_config(config)
