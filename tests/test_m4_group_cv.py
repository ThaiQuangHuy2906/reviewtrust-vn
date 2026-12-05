"""N05 runs M4 on gcv3_product after verifying the N03 row reference and the N04 loss decision."""

import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml

from reviewtrust.data.storage import json_bytes
from reviewtrust.training import group_cv, screen

CONFIG = Path("configs/neural_group_v1.yaml")
ROWS = 18


def gold() -> np.ndarray:
    return np.arange(ROWS) % 4


def logits_for(row_ids, seed: int) -> np.ndarray:
    """Seed 42 predicts every label; other seeds miss each SPAM-1 row."""
    values = np.zeros((len(row_ids), 4), dtype=np.float32)
    for index, row_id in enumerate(row_ids):
        label = int(row_id.split(":")[1]) % 4
        values[index, 0 if seed != 42 and label == 1 else label] = 3
    return values


def write_summary(directory: Path, summary: dict) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    payload = json_bytes(summary)
    (directory / "summary.json").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    (directory / "summary.sha256").write_text(digest + "\n")
    return digest


def write_references(root: Path, *, selected_loss: str = "L0") -> tuple[Path, str, Path, str]:
    ids = [f"train:{index}" for index in range(ROWS)]
    seeds = {str(seed): {"pooled": screen._report(gold(), logits_for(ids, seed))} for seed in (13, 42, 2026)}
    n03 = {
        "version": "backbone_screen_v1", "status": "complete", "manifest": "cv3_row", "B_star": "phobert",
        "learning_rate": 2e-05, "loss": "L0", "selection_performed": True, "held_out_used": False,
        "finalist_seeds": seeds,
    }
    n04 = {
        "version": "loss_study_v1", "status": "complete", "backbone": "phobert", "learning_rate": 2e-05,
        "selected_loss": selected_loss, "selection_performed": True, "held_out_used": False,
    }
    return root / "n03", write_summary(root / "n03", n03), root / "n04", write_summary(root / "n04", n04)


def write_config(tmp_path: Path, refs, **changes) -> Path:
    n03, d03, n04, d04 = refs
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document.update(
        row_reference_dir=str(n03), row_reference_summary_sha256=d03,
        loss_study_dir=str(n04), loss_study_summary_sha256=d04,
        backbones_config=str(Path("configs/backbones.yaml").resolve()),
        segmenter_config=str(Path("configs/text/segmenter.yaml").resolve()),
    )
    document.update(changes)
    path = tmp_path / "configs" / "group.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def install(tmp_path, monkeypatch, *, selected_loss: str = "L0"):
    import torch
    from test_neural import FakeTokenizer
    from test_neural_runner import synthetic_frame

    from reviewtrust.training import neural_runner

    frame = synthetic_frame()
    manifest = {f"train:{index}": index // 6 for index in range(ROWS)}
    monkeypatch.setattr(group_cv, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda device: "synthetic CPU fixture")
    monkeypatch.setattr(group_cv, "prepared_train", lambda *a, **k: frame.copy())
    monkeypatch.setattr(group_cv, "load_manifest", lambda *a, **k: manifest)
    monkeypatch.setattr(neural_runner, "inner_split", lambda ids, *a, **k: (ids[:8], ids[8:]))
    monkeypatch.setattr(group_cv, "pinned_tokenizer", lambda *a, **k: (FakeTokenizer(), {"synthetic": "fixture"}))
    monkeypatch.setattr(group_cv, "load_backbone", lambda *a, **k: pytest.fail("Synthetic orchestration only"))
    data = tmp_path / "data"
    (data / "interim").mkdir(parents=True)
    (data / "interim/segmented_v2.parquet").write_bytes(b"synthetic verified cache")
    refs = write_references(tmp_path, selected_loss=selected_loss)
    config = write_config(tmp_path, refs)
    calls = []

    def fit(cfg, fitting, stopping, scoring):
        assert all(item.label is None for item in scoring)
        assert not {item.row_id for item in scoring} & {item.row_id for item in [*fitting, *stopping]}
        assert cfg.learning_rate == 2e-5 and cfg.loss_id == "L0"
        assert cfg.checkpoint_retention == "latest_best"
        calls.append(cfg.seed)
        cfg.checkpoint_dir.mkdir(parents=True)
        (cfg.checkpoint_dir / "best.safetensors").write_bytes(f"weights {cfg.checkpoint_dir.parent.name}".encode())
        (cfg.checkpoint_dir / "epoch-01.safetensors").write_bytes(b"transient")
        ids = tuple(item.row_id for item in scoring)
        return SimpleNamespace(score_row_ids=ids, score_logits=logits_for(ids, cfg.seed),
                               best_epoch=1, epochs_run=3, best_stop_nll=.5, history=[], runtime_seconds=1.)

    monkeypatch.setattr(group_cv, "train_fold", fit)
    return config, data, refs, calls


def test_plan_never_loads_data_or_model(monkeypatch):
    monkeypatch.setattr(group_cv, "prepared_train", lambda *a, **k: pytest.fail("No data in plan"))
    monkeypatch.setattr(group_cv, "load_backbone", lambda *a, **k: pytest.fail("No encoder in plan"))
    plan = group_cv.group_plan(CONFIG)
    assert plan["total_fits"] == 9 and plan["manifest"] == "gcv3_product"
    assert plan["fits_started"] == 0 and plan["held_out_used"] is False and plan["selection_performed"] is False


@pytest.mark.parametrize("change", [
    {"manifest": "cv3_row"}, {"backbone": "visobert"}, {"learning_rate": 3e-5}, {"loss": "L1"},
    {"seeds": [42, 13]}, {"seeds": [13, 42, 2026]}, {"kept_weights_seed": 13}, {"batch_size": 32},
    {"max_epochs": 5}, {"row_reference_summary_sha256": "abc"}, {"local_files_only": "no"}, {"device": "cpu"},
])
def test_config_rejects_a_changed_recipe(tmp_path, change):
    refs = (tmp_path, "0" * 64, tmp_path, "0" * 64)
    with pytest.raises(ValueError):
        group_cv.load_group_config(write_config(tmp_path, refs, **change))


def test_reference_hash_mismatch_stops_before_corpus_access(tmp_path, monkeypatch):
    _, data, refs, _ = install(tmp_path, monkeypatch)
    monkeypatch.setattr(group_cv, "prepared_train", lambda *a, **k: pytest.fail("No corpus before references"))
    config = write_config(tmp_path, (refs[0], "f" * 64, refs[2], refs[3]))
    with pytest.raises(ValueError, match="N03"):
        group_cv.run_group_cv(config, data, tmp_path / "run")


def test_a_loss_other_than_l0_stops_before_corpus_access(tmp_path, monkeypatch):
    config, data, _, calls = install(tmp_path, monkeypatch, selected_loss="L1")
    monkeypatch.setattr(group_cv, "prepared_train", lambda *a, **k: pytest.fail("No corpus before references"))
    with pytest.raises(ValueError, match="N04"):
        group_cv.run_group_cv(config, data, tmp_path / "run")
    assert calls == []


def test_nine_fits_keep_only_seed42_models_and_resume(tmp_path, monkeypatch):
    config, data, _, calls = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    result = group_cv.run_group_cv(config, data, output)
    assert result["status"] == "complete" and result["total_fits"] == 9
    assert calls == [42] * 3 + [13] * 3 + [2026] * 3
    assert result["selection_performed"] is False and result["held_out_used"] is False
    kept = sorted(output.rglob("*.safetensors"))
    assert [path.parent.parent.name for path in kept] == [
        f"N05.M4.phobert.lr2e-05.L0.seed42.fold{fold}" for fold in range(3)
    ]
    assert all(path.name == "best.safetensors" for path in kept)
    for run_id, item in result["kept_fold_models"].items():
        assert sha256((output / item["path"]).read_bytes()).hexdigest() == item["sha256"]
        assert item["path"] == f"jobs/{run_id}/checkpoints/best.safetensors"
    for seed in ("13", "2026"):
        for fold in range(3):
            assert not (output / f"jobs/N05.M4.phobert.lr2e-05.L0.seed{seed}.fold{fold}/checkpoints").exists()
    comparison = result["comparison"]
    assert set(comparison["gcv3_product"]["seeds"]) == {"13", "42", "2026"}
    assert comparison["gcv3_product"]["macro_f1_sd"] > 0
    assert comparison["row_minus_group"]["macro_f1"] == pytest.approx(0)
    text = json.dumps(result, ensure_ascii=False)
    assert "train:0" not in text and "Pin sạc tốt" not in text
    monkeypatch.setattr(group_cv, "train_fold", lambda *a: pytest.fail("Completed fits must not run again"))
    monkeypatch.setattr(group_cv, "pinned_tokenizer", lambda *a, **k: pytest.fail("No tokenizer on resume"))
    assert group_cv.run_group_cv(config, data, output) == result


def test_every_train_row_is_scored_once_per_seed(tmp_path, monkeypatch):
    config, data, _, _ = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    group_cv.run_group_cv(config, data, output)
    for seed in (13, 42, 2026):
        ids: list[str] = []
        for fold in range(3):
            arrays = output / "predictions" / f"N05.M4.phobert.lr2e-05.L0.seed{seed}.fold{fold}"
            ids += np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
        assert sorted(ids) == sorted(f"train:{index}" for index in range(ROWS))


def test_tampered_kept_model_is_rejected_on_resume(tmp_path, monkeypatch):
    config, data, _, _ = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    group_cv.run_group_cv(config, data, output)
    next(output.rglob("best.safetensors")).write_bytes(b"tampered")
    with pytest.raises(ValueError, match="differs"):
        group_cv.run_group_cv(config, data, output)


def test_missing_kept_model_is_rejected_on_resume(tmp_path, monkeypatch):
    config, data, _, _ = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    group_cv.run_group_cv(config, data, output)
    next(output.rglob("best.safetensors")).unlink()
    with pytest.raises(ValueError, match="kept fold model"):
        group_cv.run_group_cv(config, data, output)


def test_session_limit_stops_between_fits_without_a_table(tmp_path, monkeypatch):
    config, data, _, calls = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    partial = group_cv.run_group_cv(config, data, output, max_new_fits=2)
    assert partial["status"] == "pending" and len(calls) == 2
    assert not (output / "summary.json").exists()
    result = group_cv.run_group_cv(config, data, output)
    assert len(calls) == 9 and result["total_fits"] == 9


def test_unrelated_output_directory_is_refused(tmp_path, monkeypatch):
    config, data, _, _ = install(tmp_path, monkeypatch)
    output = tmp_path / "busy"
    output.mkdir()
    (output / "keep.txt").write_text("unrelated")
    with pytest.raises(ValueError, match="output"):
        group_cv.run_group_cv(config, data, output)
    assert (output / "keep.txt").read_text() == "unrelated"
