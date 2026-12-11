"""Immutable synthetic arrays and idempotent aggregate run transactions."""

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import numpy as np
import pytest

from reviewtrust.training import registry
from reviewtrust.training.registry import RunRecord, append_run, save_predictions


def test_registry_retry_accepts_identical_record_and_refuses_conflicting_metrics(tmp_path):
    path = tmp_path / "runs.json"
    record = RunRecord("synthetic.fold0", "M2", "cv5_row", "a" * 64, 0, 42, {}, {}, {"f1": 0.5}, 1.0)
    append_run(record, path)
    append_run(record, path)
    assert len(json.loads(path.read_text())["runs"]) == 1
    changed = RunRecord("synthetic.fold0", "M2", "cv5_row", "a" * 64, 0, 42, {}, {}, {"f1": 0.6}, 1.0)
    with pytest.raises(ValueError):
        append_run(changed, path)
    assert json.loads(path.read_text())["runs"][0]["metrics"] == {"f1": 0.5}


def test_concurrent_registry_appends_preserve_both_records(tmp_path, monkeypatch):
    path = tmp_path / "runs.json"
    first = RunRecord("synthetic.fold0", "M2", "cv5_row", "a" * 64, 0, 42, {}, {}, {}, 1.0)
    second = RunRecord("synthetic.fold1", "M2", "cv5_row", "a" * 64, 1, 42, {}, {}, {}, 1.0)
    first_at_publish = Event()
    second_published = Event()
    original_replace = registry.os.replace

    def interleave_publications(source, destination):
        if destination != path:
            original_replace(source, destination)
            return
        if first_at_publish.is_set():
            original_replace(source, destination)
            second_published.set()
            return
        first_at_publish.set()
        second_published.wait(timeout=2)
        original_replace(source, destination)

    monkeypatch.setattr(registry.os, "replace", interleave_publications)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first_result = pool.submit(append_run, first, path)
        assert first_at_publish.wait(timeout=10)
        second_result = pool.submit(append_run, second, path)
        first_result.result(timeout=15)
        second_result.result(timeout=15)

    saved = json.loads(path.read_text(encoding="utf-8"))["runs"]
    assert {item["run_id"] for item in saved} == {first.run_id, second.run_id}


def test_private_array_retry_fills_missing_files_without_replacing_existing_bytes(tmp_path):
    target = tmp_path / "synthetic"
    target.mkdir()
    np.save(target / "labels.npy", np.asarray([0, 1, 2, 3]), allow_pickle=False)
    original = (target / "labels.npy").read_bytes()
    first = save_predictions("synthetic", directory=tmp_path, labels=[0, 1, 2, 3], probabilities=[[0.25] * 4])
    second = save_predictions(
        "synthetic", directory=tmp_path, labels=[0, 1, 2, 3], probabilities=[[0.25] * 4]
    )
    assert first == second
    assert (target / "labels.npy").read_bytes() == original
    with pytest.raises(ValueError):
        save_predictions("synthetic", directory=tmp_path, labels=[1, 1, 2, 3], probabilities=[[0.25] * 4])
    assert (target / "labels.npy").read_bytes() == original


def test_invalid_arrays_do_not_create_an_artifact_directory(tmp_path):
    with pytest.raises(ValueError):
        save_predictions("synthetic", directory=tmp_path, bad=np.asarray([object()], dtype=object))
    assert not (tmp_path / "synthetic").exists()
