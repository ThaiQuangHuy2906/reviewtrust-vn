"""N03 decisions and resume use frozen folds, pooled scores and actual evidence."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from reviewtrust.training import screen


def readiness():
    return {
        "version": "screen_readiness_v1",
        "g1": {"accepted": True, "accepted_by": "synthetic team", "accepted_at": "2026-11-13",
               "public_review_url": "https://fixture.example/review.html", "evidence": "synthetic fixture"},
        "gpu_budget": {"checked_at": datetime.now(UTC).isoformat(), "available_hours": 15,
                       "required_hours": 12, "account": "fixture", "estimate_evidence": "measured fixture"},
    }


@pytest.mark.parametrize("scores,expected", [
    ({"phobert": .700, "visobert": .704, "bamibert": .699}, "phobert"),
    ({"phobert": .700, "visobert": .705, "bamibert": .699}, "phobert"),
    ({"phobert": .700, "visobert": .706, "bamibert": .699}, "visobert"),
    ({"phobert": .700, "visobert": .710, "bamibert": .712}, "visobert"),
    ({"phobert": .700, "visobert": .710, "bamibert": .715}, "visobert"),
    ({"phobert": .700, "visobert": .710, "bamibert": .716}, "bamibert"),
])
def test_backbone_margins(scores, expected):
    assert screen.choose_backbone(scores) == expected


def test_learning_rate_exact_tie_and_bad_scores():
    assert screen.choose_learning_rate({1e-5: .5, 2e-5: .5, 3e-5: .4}) == 1e-5
    with pytest.raises(ValueError):
        screen.choose_learning_rate({1e-5: float("nan")})
    with pytest.raises(ValueError):
        screen.choose_backbone({"phobert": .7})


def test_plan_never_loads_data_or_model(monkeypatch):
    monkeypatch.setattr(screen, "prepared_train", lambda *a, **k: pytest.fail("No data in plan"))
    monkeypatch.setattr(screen, "load_backbone", lambda *a, **k: pytest.fail("No encoder in plan"))
    plan = screen.screen_plan(Path("configs/neural_screen_v1.yaml"))
    assert plan["maximum_total_fits"] == 42 and plan["fits_started"] == 0


@pytest.mark.parametrize("change", ["gate", "url", "budget", "old", "future", "missing"])
def test_readiness_rejects_unproven_or_insufficient_evidence(change):
    doc = readiness()
    if change == "gate":
        doc["g1"]["accepted"] = False
    elif change == "url":
        doc["g1"]["public_review_url"] = "http://localhost:8000"
    elif change == "budget":
        doc["gpu_budget"]["available_hours"] = 11
    elif change in ("old", "future"):
        hours = -25 if change == "old" else 1
        doc["gpu_budget"]["checked_at"] = (datetime.now(UTC) + timedelta(hours=hours)).isoformat()
    else:
        doc["gpu_budget"]["checked_at"] = None
    with pytest.raises(screen.ScreenPending):
        screen.require_readiness(doc)


def test_pending_gate_stops_before_corpus_access(tmp_path, monkeypatch):
    monkeypatch.setattr(screen, "prepared_train", lambda *a, **k: pytest.fail("No corpus before G1"))
    with pytest.raises(screen.ScreenPending):
        screen.run_screen(Path("configs/neural_screen_v1.yaml"), tmp_path / "absent", tmp_path / "out",
                          Path("reproducibility/week7/readiness.json"))
    assert not (tmp_path / "out").exists()


def install_synthetic(tmp_path, monkeypatch):
    import torch
    from test_neural import FakeTokenizer
    from test_neural_runner import synthetic_frame

    frame = synthetic_frame()
    manifest = {f"train:{index}": index // 6 for index in range(18)}
    monkeypatch.setattr(screen, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda device: "synthetic CPU fixture")
    monkeypatch.setattr(screen, "prepared_train", lambda *a, **k: frame.copy())
    monkeypatch.setattr(screen, "load_manifest", lambda *a, **k: manifest)
    from reviewtrust.training import neural_runner

    monkeypatch.setattr(neural_runner, "inner_split", lambda ids, *a, **k: (ids[:8], ids[8:]))
    monkeypatch.setattr(screen, "pinned_tokenizer", lambda *a, **k: (FakeTokenizer(), {"synthetic": "fixture"}))
    monkeypatch.setattr(screen, "load_backbone", lambda *a, **k: pytest.fail("Synthetic orchestration only"))
    data = tmp_path / "data"
    (data / "interim").mkdir(parents=True)
    (data / "interim/segmented_v2.parquet").write_bytes(b"synthetic verified cache")
    receipt = tmp_path / "ready.json"
    receipt.write_text(json.dumps(readiness()), encoding="utf-8")
    calls = []

    def fit(cfg, fitting, stopping, scoring):
        assert all(item.label is None for item in scoring)
        assert not {item.row_id for item in scoring} & {item.row_id for item in [*fitting, *stopping]}
        assert cfg.checkpoint_retention == "latest_best"
        calls.append((cfg.learning_rate, cfg.seed, tuple(item.row_id for item in scoring)))
        cfg.checkpoint_dir.mkdir(parents=True)
        (cfg.checkpoint_dir / "best.safetensors").write_bytes(b"synthetic weights")
        logits = np.zeros((len(scoring), 4), dtype=np.float32)
        for index, item in enumerate(scoring):
            gold = int(item.row_id.split(":")[1]) % 4
            # Every backbone chooses middle rate: 27 screen fits + six seed fits.
            label = gold if cfg.learning_rate == 2e-5 else (gold + 1) % 4
            logits[index, label] = 3
        return SimpleNamespace(score_row_ids=tuple(item.row_id for item in scoring), score_logits=logits,
                               best_epoch=1, epochs_run=1, best_stop_nll=.5, history=[], runtime_seconds=1.)

    monkeypatch.setattr(screen, "train_fold", fit)
    return data, receipt, calls


def test_complete_screen_resume_and_tamper_detection(tmp_path, monkeypatch):
    data, receipt, calls = install_synthetic(tmp_path, monkeypatch)
    config, output = Path("configs/neural_screen_v1.yaml"), tmp_path / "run"
    partial = screen.run_screen(config, data, output, receipt, max_new_fits=2)
    assert partial["selection_performed"] is False and len(calls) == 2
    assert not (output / "summary.json").exists()
    result = screen.run_screen(config, data, output, receipt)
    assert len(calls) == result["total_fits"] == 33
    assert result["B_star"] == "phobert" and result["learning_rate"] == 2e-5
    assert result["SD_L0"] == 0 and result["seed_sd_ddof"] == 1
    assert set(result["finalist_seeds"]) == {"13", "42", "2026"}
    assert not list(output.rglob("*.safetensors"))
    assert "train:0" not in json.dumps(result) and "Pin sạc tốt" not in json.dumps(result)
    monkeypatch.setattr(screen, "train_fold", lambda *a: pytest.fail("Completed fits must not run again"))
    monkeypatch.setattr(screen, "pinned_tokenizer", lambda *a, **k: pytest.fail("Completed fits need no tokenizer"))
    assert screen.run_screen(config, data, output, receipt) == result
    logits = next((output / "predictions").rglob("logits.npy"))
    logits.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="fingerprint"):
        screen.run_screen(config, data, output, receipt)


def test_edge_rule_is_one_expansion_per_backbone(tmp_path, monkeypatch):
    data, receipt, calls = install_synthetic(tmp_path, monkeypatch)
    base_fit = screen.train_fold

    def tie(cfg, fitting, stopping, scoring):
        result = base_fit(cfg, fitting, stopping, scoring)
        result.score_logits[:] = 0  # Lowest original rate wins; edge adds 5e-6 once.
        return result

    monkeypatch.setattr(screen, "train_fold", tie)
    result = screen.run_screen(Path("configs/neural_screen_v1.yaml"), data, tmp_path / "edge", receipt)
    assert result["total_fits"] == len(calls) == 42
    assert result["learning_rate"] == 5e-6
    assert {rate for rate, _, _ in calls} == {5e-6, 1e-5, 2e-5, 3e-5}


def test_interrupted_result_commit_recovers_without_refitting(tmp_path, monkeypatch):
    data, receipt, calls = install_synthetic(tmp_path, monkeypatch)
    config, output = Path("configs/neural_screen_v1.yaml"), tmp_path / "run"
    original = screen.write_matching

    def interrupted(path, payload):
        if path.name == "result.json":
            raise OSError("Synthetic interruption after checksum commit")
        original(path, payload)

    monkeypatch.setattr(screen, "write_matching", interrupted)
    with pytest.raises(OSError, match="Synthetic interruption"):
        screen.run_screen(config, data, output, receipt)
    assert len(calls) == 1 and len(list(output.rglob("result.pending.json"))) == 1
    monkeypatch.setattr(screen, "write_matching", original)
    result = screen.run_screen(config, data, output, receipt)
    assert result["total_fits"] == len(calls) == 33
    assert not list(output.rglob("*.pending.json"))


def test_unrelated_output_is_preserved(tmp_path, monkeypatch):
    data, receipt, _ = install_synthetic(tmp_path, monkeypatch)
    output = tmp_path / "existing"
    output.mkdir()
    (output / "user.txt").write_text("keep", encoding="utf-8")
    monkeypatch.setattr(screen, "prepared_train", lambda *a, **k: pytest.fail("No data before preflight"))
    with pytest.raises(ValueError, match="existing screen identity"):
        screen.run_screen(Path("configs/neural_screen_v1.yaml"), data, output, receipt)
    assert [path.name for path in output.iterdir()] == ["user.txt"]


@pytest.mark.parametrize("unsafe", ["../outside.txt", "/absolute.txt", "C:/outside.txt", "..\\outside.txt"])
def test_resume_archive_rejects_unsafe_paths_before_writing(tmp_path, unsafe):
    from zipfile import ZipFile

    from reviewtrust.training.kaggle import restore_screen_output

    archive, output = tmp_path / "resume.zip", tmp_path / "output"
    with ZipFile(archive, "w") as zipped:
        zipped.writestr("identity.json", "{}")
        zipped.writestr(unsafe, "private")
    with pytest.raises(ValueError, match="Unsafe"):
        restore_screen_output(archive, output)
    assert not output.exists()


def test_resume_archive_restores_bytes_and_preserves_existing_output(tmp_path):
    from zipfile import ZipFile

    from reviewtrust.training.kaggle import restore_screen_output

    archive, output = tmp_path / "resume.zip", tmp_path / "output"
    with ZipFile(archive, "w") as zipped:
        zipped.writestr("identity.json", "{}")
        zipped.writestr("predictions/fixture/logits.npy", b"private fixture bytes")
    restore_screen_output(archive, output)
    assert (output / "predictions/fixture/logits.npy").read_bytes() == b"private fixture bytes"
    with pytest.raises(FileExistsError):
        restore_screen_output(archive, output)


def test_notebook_plan_and_pending_gate_never_load_corpus(tmp_path, monkeypatch, capsys):
    notebook = json.loads(Path("notebooks/kaggle_backbone_screen.ipynb").read_text(encoding="utf-8"))
    cell = compile("".join(notebook["cells"][5]["source"]), "n03-run-cell", "exec")
    with pytest.raises(RuntimeError, match="Run all notebook cells"):
        exec(cell, {})  # noqa: S102 -- repository-owned notebook guard.
    monkeypatch.setattr(screen, "run_screen", lambda *a, **k: pytest.fail("No screen before G1"))
    namespace = {"SETUP_OK": True, "EXECUTE": False, "result": {"status": "complete"}}
    exec(cell, namespace)  # noqa: S102 -- plan must need no input paths.
    assert namespace["result"] is None and "PLAN_ONLY" in capsys.readouterr().out
    namespace.update({"EXECUTE": True, "json": json,
                      "READINESS": Path("reproducibility/week7/readiness.json")})
    exec(cell, namespace)  # noqa: S102 -- gate must stop before CUDA/data access.
    assert namespace["result"] is None and "pending" in capsys.readouterr().out


def test_screen_uses_pooled_oof_not_fold_mean(tmp_path, monkeypatch):
    from sklearn.metrics import f1_score

    data, receipt, _ = install_synthetic(tmp_path, monkeypatch)
    base_fit = screen.train_fold

    def uneven(cfg, fitting, stopping, scoring):
        result = base_fit(cfg, fitting, stopping, scoring)
        if cfg.learning_rate == 2e-5 and scoring[0].row_id != "train:0":
            result.score_logits[:] = 0
            result.score_logits[:, 0] = 3
        return result

    monkeypatch.setattr(screen, "train_fold", uneven)
    result = screen.run_screen(Path("configs/neural_screen_v1.yaml"), data, tmp_path / "pooled", receipt)
    selected = result["screen"][result["B_star"]]["selected"]
    gold = np.arange(18) % 4
    predicted = gold.copy()
    predicted[6:] = 0
    expected = f1_score(gold, predicted, labels=[0, 1, 2, 3], average="macro", zero_division=0)
    assert selected["pooled"]["macro_f1"] == pytest.approx(expected)
    assert expected != pytest.approx(np.mean([fold["metrics"]["macro_f1"] for fold in selected["folds"]]))
