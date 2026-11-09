"""Immutable synthetic arrays and idempotent aggregate run transactions."""

import json

import numpy as np
import pytest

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
