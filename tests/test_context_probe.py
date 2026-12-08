"""N16 (M5 context-sensitivity probe and 3 remaining controls) unit tests."""

import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from reviewtrust.data.storage import json_bytes
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.training import context_controls, screen
from reviewtrust.training.registry import save_predictions

CONFIG = Path("configs/context_probe_v1.yaml")
ROWS = 18
REVIEW = "Pin sạc tốt"


def _probe_frame() -> pd.DataFrame:
    rows = []
    for index in range(ROWS):
        group = index // 3
        category = ["phone", "laptop", "watch"][group % 3]
        description = f"{REVIEW} mô tả nhóm {group}" if group == 0 else f"Thông số sản phẩm {group}"
        rows.append({
            "row_id": f"train:{index}",
            "split": "train",
            "label": index % 4,
            "light_text": REVIEW,
            "segmented_text": REVIEW,
            "product_key": f"https://tiki.vn/p{group}",
            "product_description": description,
            "description_light": description,
            "product_category": category,
            "product_group": f"group-{group}",
            "copy_containment": copy_containment(REVIEW, description),
        })
    return pd.DataFrame(rows)


def _write_summary(directory: Path, document: dict) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    payload = json_bytes(document)
    (directory / "summary.json").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    (directory / "summary.sha256").write_text(digest + "\n", encoding="utf-8")
    return digest


def _fake_logits(ids: list[str], *, boost_s3: float = 0.0) -> np.ndarray:
    values = np.zeros((len(ids), 4), dtype=np.float32)
    for idx, row_id in enumerate(ids):
        label = int(row_id.split(":")[1]) % 4
        values[idx, label] = 3.0
        values[idx, 3] += boost_s3
    return values


def _write_refs(root: Path, frame: pd.DataFrame) -> dict[str, tuple[Path, str]]:
    gold = frame["label"].to_numpy(dtype=np.int64)
    n03_folds = []
    n07_cv3_folds = []
    n07_gcv3_folds = []
    kept: dict[str, dict[str, str]] = {}
    for fold in range(3):
        ids = [f"train:{i}" for i in range(ROWS) if i // 6 == fold]
        labels = gold[fold * 6:(fold + 1) * 6]
        n03_id = f"N03.M4.phobert.lr2e-05.seed42.fold{fold}"
        n03_hashes = save_predictions(
            n03_id, directory=root / "n03/predictions", row_ids=np.asarray(ids),
            logits=_fake_logits(ids), labels=labels,
        )
        n03_folds.append({"fold": fold, "run_id": n03_id, "prediction_hashes": n03_hashes})

        n07_cv3_id = f"N07.M5.phobert.cv3_row.lr2e-05.seed42.fold{fold}"
        n07_cv3_hashes = save_predictions(
            n07_cv3_id, directory=root / "n07/predictions", row_ids=np.asarray(ids),
            logits=_fake_logits(ids), labels=labels,
        )
        n07_cv3_folds.append({"fold": fold, "run_id": n07_cv3_id, "prediction_hashes": n07_cv3_hashes})

        n07_gcv_id = f"N07.M5.phobert.gcv3_product.lr2e-05.seed42.fold{fold}"
        n07_gcv_hashes = save_predictions(
            n07_gcv_id, directory=root / "n07/predictions", row_ids=np.asarray(ids),
            logits=_fake_logits(ids), labels=labels,
        )
        ckpt = root / "n07/jobs" / n07_gcv_id / "checkpoints/best.safetensors"
        ckpt.parent.mkdir(parents=True, exist_ok=True)
        ckpt_bytes = f"fake-ckpt-{fold}".encode()
        ckpt.write_bytes(ckpt_bytes)
        kept[n07_gcv_id] = {
            "path": f"jobs/{n07_gcv_id}/checkpoints/best.safetensors",
            "sha256": sha256(ckpt_bytes).hexdigest(),
        }
        # In the synthetic inner split below, 2 groups fit -> 2 categories.
        n07_gcv3_folds.append({
            "fold": fold, "run_id": n07_gcv_id, "prediction_hashes": n07_gcv_hashes,
            "category_vocabulary_size": 2,
        })

    n03 = {
        "version": "backbone_screen_v1", "status": "complete", "B_star": "phobert",
        "learning_rate": 2e-5, "loss": "L0",
        "finalist_seeds": {"42": {"folds": n03_folds}},
    }
    cache_manifest = root / "n06" / context_controls.CACHE_MANIFEST
    cache_manifest.parent.mkdir(parents=True)
    cache_manifest.write_text(json.dumps({"embeddings.npy": "0" * 64}), encoding="utf-8")
    n06 = {
        "version": "description_cache_v1", "status": "complete", "task": "N06", "backbone": "phobert",
        "train_rows": ROWS, "context_eligible_rows": ROWS, "m4_e_required": False,
        "cache_manifest_sha256": sha256(cache_manifest.read_bytes()).hexdigest(),
    }
    n07 = {
        "version": "context_cv_v1", "status": "complete", "backbone": "phobert", "loss": "L0",
        "selected_learning_rate": 2e-5,
        "cv3_row": {"42": {"folds": n07_cv3_folds}},
        "gcv3_product": {"42": {"folds": n07_gcv3_folds}},
        "kept_fold_models": kept,
    }
    return {
        "n03": (root / "n03", _write_summary(root / "n03", n03)),
        "n06": (root / "n06", _write_summary(root / "n06", n06)),
        "n07": (root / "n07", _write_summary(root / "n07", n07)),
    }


def _write_config(tmp_path: Path, refs: dict[str, tuple[Path, str]], **changes) -> Path:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for name, prefix in (("n03", "row_reference"), ("n06", "description_cache"), ("n07", "context_cv")):
        directory, digest = refs[name]
        document[f"{prefix}_dir"] = str(directory)
        document[f"{prefix}_summary_sha256"] = digest
    document.update(
        backbones_config=str(Path("configs/backbones.yaml").resolve()),
        segmenter_config=str(Path("configs/text/segmenter.yaml").resolve()),
    )
    document.update(changes)
    path = tmp_path / "configs/probe.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def test_probe_plan_never_loads_data_or_model(monkeypatch):
    monkeypatch.setattr(context_controls, "prepared_train", lambda *a, **k: pytest.fail("No data in plan"))
    monkeypatch.setattr(context_controls, "load_backbone", lambda *a, **k: pytest.fail("No model in plan"))
    plan = context_controls.probe_plan(CONFIG)
    assert plan["task"] == "N16" and plan["control_fits"] == 9
    assert plan["controls"] == ["category_only", "description_only", "no_copy_signal"]
    assert plan["fits_started"] == 0 and plan["held_out_used"] is False


@pytest.mark.parametrize("change", [
    {"backbone": "visobert"}, {"loss": "L1"}, {"learning_rate": 1e-5},
    {"controls": ["category_only"]}, {"probe_swap_seed": 7}, {"control_seed": 13},
    {"device": "cpu"}, {"batch_size": 32}, {"context_cv_summary_sha256": "abc"},
])
def test_probe_config_rejects_changed_recipe(tmp_path, change):
    fake_refs = {name: (tmp_path, "0" * 64) for name in ("n03", "n06", "n07")}
    with pytest.raises(ValueError):
        context_controls.load_probe_config(_write_config(tmp_path, fake_refs, **change))


def test_probe_swap_sources_always_picks_different_category_and_group():
    frame = _probe_frame()
    mapping, meta = context_controls.probe_swap_sources(frame, seed=42)
    by_row = frame.set_index("row_id")
    assert len(mapping) == int((frame["label"] == 0).sum())
    assert meta["different_category_guaranteed"] and meta["different_product_group_guaranteed"]
    for row_id, replacement in mapping.items():
        orig = by_row.loc[row_id]
        chosen = by_row.loc[replacement["source_row_id"]]
        assert replacement["product_category"] != orig["product_category"]
        assert chosen["product_group"] != orig["product_group"]


def test_summarize_probe_tracks_deltas_and_state_transitions():
    orig = np.array([[4.0, 0.0, 0.0, 0.0], [4.0, 0.0, 0.0, 0.0]], dtype=np.float32)
    swap = np.array([[4.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 4.0]], dtype=np.float32)
    summary = context_controls.summarize_probe(
        orig, swap, np.array([0, 1], dtype=np.int64),
        np.array([0.5, 0.5], dtype=np.float32), np.array([0.0, 0.0], dtype=np.float32),
        unseen_replacement_category_rows=1, max_abs_diff_vs_saved_n07_logits=0.0,
        swap_meta={"nospam_rows": 2},
    )
    assert summary["decision_state_changed_count"] == 1
    assert summary["decision_state_changed_rate"] == pytest.approx(0.5)
    assert summary["decision_state_transitions"]["NO_SPAM_TOP"]["SPAM_TOP"] == 1
    assert summary["predicted_class_transitions"]["NO-SPAM"]["SPAM-3"] == 1
    assert summary["p_S3"]["delta"]["mean"] > 0.4
    assert summary["q"]["delta"]["mean"] > 0.4
    assert summary["calibration_applied"] is False and summary["held_out_used"] is False


def test_run_context_probe_runs_probe_and_all_three_controls(tmp_path, monkeypatch):
    import torch
    from test_neural import FakeTokenizer

    from reviewtrust.training import neural_runner

    frame = _probe_frame()
    refs = _write_refs(tmp_path, frame)
    config = _write_config(tmp_path, refs)
    manifest = {f"train:{i}": i // 6 for i in range(ROWS)}

    def inner(ids, labels, groups, fold, grouped):
        first = list(dict.fromkeys(groups))[:2]
        return (
            [row for row, group in zip(ids, groups) if group in first],
            [row for row, group in zip(ids, groups) if group not in first],
        )

    caches = {f"train:{i}": np.full((1, 768), float(i), dtype=np.float32) for i in range(ROWS)}
    monkeypatch.setattr(context_controls, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda device: "synthetic CPU fixture")
    monkeypatch.setattr(context_controls, "prepared_train", lambda *a, **k: frame.copy())
    monkeypatch.setattr(context_controls, "load_manifest", lambda *a, **k: manifest)
    monkeypatch.setattr(neural_runner, "inner_split", inner)
    monkeypatch.setattr(context_controls, "pinned_tokenizer", lambda *a, **k: (FakeTokenizer(), {"synthetic": "x"}))
    monkeypatch.setattr(context_controls, "load_backbone", lambda *a, **k: SimpleNamespace(config=SimpleNamespace(hidden_size=768)))
    monkeypatch.setattr(context_controls, "_description_cache", lambda *a, **k: (caches, {
        "unique_descriptions": 6, "setup_seconds": 0.1, "temporary_for_timing": True,
    }))
    monkeypatch.setattr(context_controls, "load_file", lambda *a, **k: {})

    class _DummyM5:
        def __init__(self, encoder, count, *, context_mode="full"):
            self.context_mode = context_mode

        def load_state_dict(self, state):
            return None

        def to(self, device):
            return self

    monkeypatch.setattr(context_controls, "M5Model", _DummyM5)

    score_calls = []

    def fake_score_fp32(model, examples, pad_id, batch_size, device):
        call_index = len(score_calls)
        score_calls.append((call_index, len(examples)))
        # Even calls are original, odd calls are swapped.
        ids = [item.row_id for item in examples]
        return _fake_logits(ids, boost_s3=4.0 if call_index % 2 == 1 else 0.0)

    monkeypatch.setattr(context_controls, "_score_fp32", fake_score_fp32)
    monkeypatch.setattr(
        context_controls,
        "paired_cluster_bootstrap",
        lambda y, a, b, clusters, metric, n, seed: paired_cluster_bootstrap(y, a, b, clusters, metric, n=20, seed=seed),
    )

    fit_calls = []

    def fake_train_fold(cfg, fit, stop, score):
        run_id = cfg.checkpoint_dir.parent.name
        model = cfg.model_factory()
        fit_calls.append((run_id, model.context_mode))
        cfg.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        (cfg.checkpoint_dir / "best.safetensors").write_bytes(f"weights-{run_id}".encode())
        ids = tuple(item.row_id for item in score)
        return SimpleNamespace(
            score_row_ids=ids, score_logits=_fake_logits(list(ids)),
            best_epoch=2, epochs_run=4, best_stop_nll=0.4, history=[], runtime_seconds=0.5,
        )

    monkeypatch.setattr(context_controls, "train_fold", fake_train_fold)

    data = tmp_path / "data"
    (data / "interim").mkdir(parents=True)
    (data / "interim/segmented_v2.parquet").write_bytes(b"synthetic cache")

    out = tmp_path / "out"
    result = context_controls.run_context_probe(config, data, out)
    assert result["status"] == "complete" and result["total_control_fits"] == 9
    assert result["held_out_used"] is False and result["selection_performed"] is False
    assert len(score_calls) == 6  # 3 folds x (original, swapped)
    assert result["probe"]["metrics"]["decision_state_changed_rate"] == pytest.approx(1.0)
    assert result["probe"]["metrics"]["max_abs_diff_vs_saved_n07_logits"] == pytest.approx(0.0)
    assert [mode for _, mode in fit_calls] == (
        ["category_only"] * 3 + ["description_only"] * 3 + ["no_copy_signal"] * 3
    )
    assert set(result["controls"]) == {"category_only", "description_only", "no_copy_signal"}
    assert set(result["control_bootstrap"]["comparisons"]) == {"category_only", "description_only", "no_copy_signal"}

    # Idempotent re-run performs zero new fits or probe calls.
    rerun = context_controls.run_context_probe(config, data, out)
    assert len(fit_calls) == 9 and len(score_calls) == 6
    assert rerun["total_control_fits"] == 9
    assert isinstance(screen._read_verified(out / "summary.json"), dict)
