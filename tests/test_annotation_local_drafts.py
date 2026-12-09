"""Check local annotation orchestration with mocked inference and synthetic tasks."""

import json
from pathlib import Path
from runpy import run_path

import pytest

from reviewtrust.data.annotation_io import AnnotationItem, to_tasks
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.manifests import canonical_sha256
from reviewtrust.data.storage import json_bytes, write_once

ROOT = Path(__file__).resolve().parents[1]


def _runner():
    return run_path(str(ROOT / "scripts/annotation_local_drafts.py"))


def test_draft_reconciliation_and_resume_keep_human_verification_separate(tmp_path, monkeypatch):
    run_task = _runner()["run_task"]
    tasks = to_tasks([AnnotationItem("Một câu tổng hợp."), AnnotationItem("Ví dụ thứ hai.")])
    by_phase = {
        1: ["MATCH", "NONE"],
        2: ["MATCH", "MISMATCH"],
        3: ["NONE"],
    }
    calls = []

    def fake_infer(task, batch, phase, guidance, alternatives):
        ids = [item["data"]["item_id"] for item in batch]
        calls.append((phase, ids))
        assert alternatives is None or phase == 3
        return [{"item_id": item_id, "label": label, "uncertain": False}
                for item_id, label in zip(ids, by_phase[phase], strict=True)]

    monkeypatch.setitem(run_task.__globals__, "infer", fake_infer)
    provenance = {"label_studio_model_version": "synthetic"}
    run_task("match", tasks, tmp_path, "guidance", provenance, 2)
    results = json.loads((tmp_path / "predictions.json").read_bytes())
    assert [row["predictions"][0]["result"][0]["value"]["choices"] for row in results] == [["MATCH"], ["NONE"]]
    assert all(set(row) == {"data", "predictions"} for row in results)
    status = json.loads((tmp_path / "completed.json").read_bytes())
    assert (status["validated"], status["high_priority"], status["human_verified"]) == (2, 1, 0)
    assert calls == [(1, [1, 2]), (2, [1, 2]), (3, [2])]
    run_task("match", tasks, tmp_path, "guidance", provenance, 2)
    assert len(calls) == 3
    with pytest.raises(SchemaError, match="different input"):
        run_task("match", tasks[::-1], tmp_path, "guidance", provenance, 2)


def test_rejected_batch_splits_without_overwriting_valid_checkpoint(tmp_path, monkeypatch):
    checkpoint = _runner()["checkpoint"]
    tasks = to_tasks([AnnotationItem("Một câu tổng hợp."), AnnotationItem("Ví dụ thứ hai.")])
    calls = []

    def fake_infer(task, batch, phase, guidance, alternatives):
        calls.append(len(batch))
        if len(batch) != 1:
            raise SchemaError("Synthetic rejected batch.")
        return [{"item_id": batch[0]["data"]["item_id"], "label": "NONE", "uncertain": True}]

    monkeypatch.setitem(checkpoint.__globals__, "infer", fake_infer)
    path = tmp_path / "batch.json"
    records = checkpoint(path, "match", tasks, 1, "")
    assert [row["item_id"] for row in records] == [1, 2]
    assert checkpoint(path, "match", tasks, 1, "") == records
    assert calls == [2, 1, 1]


def test_numbered_evidence_uses_raw_code_points_and_keeps_occurrence():
    runner = _runner()
    tasks = to_tasks([AnnotationItem("😍 Pin tốt, rồi Pin tốt.")])
    rows = [
        {"item_id": 1, "uncertain": True, "pairs": [
            {"pair": "BATTERY#POSITIVE", "evidence": [{"first": 5, "last": 6}]},
            {"pair": "BATTERY#POSITIVE", "evidence": [{"first": 5, "last": 6}]},
        ]},
    ]
    runner["numbered_evidence"](tasks, rows)
    runner["combine_pairs"](rows)
    assert rows[0]["pairs"] == [{"pair": "BATTERY#POSITIVE", "evidence": [{"text": "Pin tốt", "occurrence": 2}]}]
    runner["validate"]("aspect", tasks, rows)


def test_reuse_retains_only_complete_checked_batches(tmp_path):
    runner = _runner()
    task = "match"
    tasks = to_tasks([AnnotationItem("Một câu."), AnnotationItem("Câu khác.")])
    source = tmp_path / "old"
    destination = tmp_path / "new"
    manifest = {
        "task": task, "tasks_sha256": canonical_sha256(tasks),
        "model_digest": "synthetic", "guideline_sha256": "synthetic",
        "runner_sha256": "synthetic", "batch_size": 1,
    }
    write_once(source / "run.json", json_bytes(manifest))
    first = [{"item_id": 1, "label": "MATCH", "uncertain": False}]
    pending = [{"item_id": 2, "label": "NONE", "uncertain": False}]
    write_once(source / "pass-1/0000.json", json_bytes(first))
    write_once(source / "pass-2/0000.json", json_bytes(first))
    write_once(source / "pass-1/0001.json", json_bytes(pending))
    result = runner["reuse_batches"](task, tasks, source, destination, manifest, 1)
    assert set(result["batches"]) == {"0000.json"}
    assert (destination / "pass-1/0000.json").read_bytes() == json_bytes(first)
    assert not (destination / "pass-1/0001.json").exists()


def test_ready_predictions_waits_for_reconciliation(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    ready_predictions = run_path(str(ROOT / "scripts/annotation_ready_drafts.py"))["ready_predictions"]
    tasks = to_tasks([AnnotationItem("Một câu."), AnnotationItem("Câu khác.")])
    agreed = {"item_id": 1, "label": "MATCH", "uncertain": False}
    disputed = {"item_id": 2, "label": "NONE", "uncertain": False}
    write_once(tmp_path / "pass-1/0000.json", json_bytes([agreed]))
    write_once(tmp_path / "pass-2/0000.json", json_bytes([agreed]))
    write_once(tmp_path / "pass-1/0001.json", json_bytes([disputed]))
    write_once(tmp_path / "pass-2/0001.json", json_bytes([{**disputed, "label": "MISMATCH"}]))
    provenance = {"batch_size": 1, "label_studio_model_version": "synthetic"}
    assert len(ready_predictions("match", tasks, tmp_path, provenance)) == 1
    write_once(tmp_path / "reconcile/0001.json", json_bytes([disputed]))
    result = ready_predictions("match", tasks, tmp_path, provenance)
    assert [row["data"]["item_id"] for row in result] == [1, 2]
    assert result[1]["predictions"][0]["result"][0]["value"]["choices"] == ["NONE"]


def test_retry_keeps_valid_records_from_a_partly_rejected_response(tmp_path, monkeypatch):
    checkpoint = _runner()["checkpoint"]
    tasks = to_tasks([AnnotationItem("Một câu."), AnnotationItem("Câu khác.")])
    calls = []

    def fake_infer(task, batch, phase, guidance, alternatives):
        ids = [row["data"]["item_id"] for row in batch]
        calls.append(ids)
        return [{"item_id": ids[0], "label": "NONE", "uncertain": True}]

    monkeypatch.setitem(checkpoint.__globals__, "infer", fake_infer)
    records = checkpoint(tmp_path / "batch.json", "match", tasks, 1, "")
    assert [row["item_id"] for row in records] == [1, 2]
    assert calls == [[1, 2], [2]]
