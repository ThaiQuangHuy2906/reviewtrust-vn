"""Synthetic interrupted jobs bind immutable predictions to their actual recipe."""

import json

import numpy as np
import pytest

from reviewtrust.training import classical as module
from reviewtrust.training.cv import CVResult


def result_fixture():
    folds = [
        {"fold": i, "macro_f1": 1.0, "runtime_seconds": 0.1, "scoring_rows": 4, "fitting_rows": 16}
        for i in range(5)
    ]
    return CVResult(
        "M2",
        1.0,
        "cv5_row",
        tuple(f"train:{i}" for i in range(20)),
        np.tile(np.arange(4, dtype=np.int64), 5),
        None,
        folds,
        {"macro_f1": 1.0},
        0.5,
    )


def config_fixture():
    return {
        "model_id": "M2",
        "C": 1.0,
        "manifest": "cv5_row",
        "population_rows": 20,
        "execution_identity": {"source_sha256": "a" * 64, "versions": {"numpy": "synthetic"}},
    }


def test_interrupted_registry_write_resumes_original_records_and_publishes_summary_last(
    tmp_path, monkeypatch
):
    directory = tmp_path / "jobs" / "M2.C1.0.cv5_row"
    registry = tmp_path / "runs.json"
    config = config_fixture()
    real_append = module.append_run
    calls = 0

    def interrupt(record, path):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("synthetic interrupted registry")
        real_append(record, path)

    monkeypatch.setattr(module, "append_run", interrupt)
    with pytest.raises(OSError):
        module._persist_result(result_fixture(), directory, config, registry_path=registry)
    assert not (directory / "summary.json").exists()
    assert len(json.loads(registry.read_text())["runs"]) == 1
    monkeypatch.setattr(module, "append_run", real_append)
    summary = module._resume_result(directory, config, registry_path=registry)
    assert summary["pooled"]["macro_f1"] == 1
    assert len(json.loads(registry.read_text())["runs"]) == 5
    assert (directory / "summary.json").exists()
    assert module._resume_result(directory, config, registry_path=registry) == summary
    assert len(json.loads(registry.read_text())["runs"]) == 5


@pytest.mark.parametrize("change", ["source_sha256", "versions"])
def test_resume_refuses_changed_source_or_installed_environment(tmp_path, change):
    directory = tmp_path / "jobs" / "M2.C1.0.cv5_row"
    registry = tmp_path / "runs.json"
    config = config_fixture()
    module._persist_result(result_fixture(), directory, config, registry_path=registry)
    changed = json.loads(json.dumps(config))
    changed["execution_identity"][change] = "changed"
    with pytest.raises(ValueError):
        module._resume_result(directory, changed, registry_path=registry)
    assert len(json.loads(registry.read_text())["runs"]) == 5


def test_resume_refuses_corrupted_prediction_bytes_even_with_completed_summary(tmp_path):
    directory = tmp_path / "jobs" / "M2.C1.0.cv5_row"
    registry = tmp_path / "runs.json"
    config = config_fixture()
    module._persist_result(result_fixture(), directory, config, registry_path=registry)
    prediction = directory.parent / "predictions" / directory.name / "predicted_labels.npy"
    prediction.write_bytes(b"corrupt synthetic array")
    with pytest.raises(ValueError):
        module._resume_result(directory, config, registry_path=registry)
    assert prediction.read_bytes() == b"corrupt synthetic array"


def test_source_fingerprint_tracks_only_the_scoped_files_and_lock(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "_SOURCE_FILES", ("feature.py",))
    monkeypatch.setattr(module, "_RESOURCE_CONFIGS", ())
    (tmp_path / "feature.py").write_text("recipe = 1\n")
    (tmp_path / "requirements.lock").write_text("numpy==synthetic\n")
    first = module._execution_identity(tmp_path)
    (tmp_path / "unrelated.py").write_text("unrelated = 2\n")
    assert module._execution_identity(tmp_path) == first
    (tmp_path / "feature.py").write_text("recipe = 2\n")
    assert module._execution_identity(tmp_path) != first


def test_actual_unfitted_project_parameters_are_json_safe_and_include_classifier_and_features():
    parameters = module._project_parameters("M1", 0.5)
    encoded = json.dumps(parameters, sort_keys=True)
    assert "TfidfVectorizer" in encoded
    assert "LogisticRegression" in encoded
    assert "0x" not in encoded
    assert "vocabulary_" not in encoded
    assert parameters["parameters"]["steps"][-1][1]["parameters"]["C"] == 0.5
