"""Saved-artifact checks must detect corruption without opening corpus labels."""

import hashlib
import json

import numpy as np
import pytest
import yaml

from reviewtrust.constants import PAIRS
from reviewtrust.data.errors import DataIntegrityError
from reviewtrust.data.fingerprints import UIT_FILES
from reviewtrust.insight import audit


@pytest.fixture
def saved_run(tmp_path):
    resource = {
        "version": "synthetic_v1",
        "status": "reviewed",
        "reviewed_by": "synthetic_project_review",
        "source": "UIT-ViSD4SA/train",
        "source_sha256": UIT_FILES["data/train.jsonl"],
        "preprocess_version": "project_light_v2",
        "review_status": "complete",
        "aspects": {"BATTERY": ["pin"]},
        "polarities": {"tốt": 1},
    }
    path = tmp_path / "lexicon.yaml"
    path.write_text(yaml.safe_dump(resource), encoding="utf-8")
    fingerprint = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    sidecar = path.with_suffix(".yaml.sha256")
    sidecar.write_text(fingerprint(path), encoding="ascii")
    config = tmp_path / "config.yaml"
    config.write_text("synthetic: true\n", encoding="utf-8")
    code = tmp_path / "code/scripts/run_insight_baselines.py"
    code.parent.mkdir(parents=True)
    code.write_text("# synthetic code snapshot\n", encoding="utf-8")
    probabilities = tmp_path / "dev_probabilities_C1.npy"
    np.save(probabilities, np.full((1, 30), 0.7), allow_pickle=False)
    clauses = tmp_path / "clauses_dev.json"
    clauses.write_text("{}\n", encoding="utf-8")
    report = {
        "labels": list(PAIRS),
        "config": {"lexicon": "lexicon.yaml"},
        "config_sha256": fingerprint(config),
        "snapshot_sha256": {p.name: fingerprint(p) for p in (path, sidecar)},
        "lexicon_sha256": fingerprint(path),
        "source_code_hashes": {},
        "runner_sha256": fingerprint(code),
        "prediction_sha256_by_C": {"1": fingerprint(probabilities)},
        "clause_cache": {"sha256": fingerprint(clauses)},
        "run_id": "synthetic-only",
    }
    (tmp_path / "report.json").write_text(json.dumps(report), encoding="utf-8")
    return tmp_path


def test_artifact_task_does_not_load_labels_and_preserves_scope(saved_run, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Artifact verification must not parse any corpus split.")

    monkeypatch.setattr(audit, "load_visd4sa", forbidden)
    result = audit.check_goal1(saved_run, saved_run / "missing-data", task="artifacts")
    assert result["checks"]["artifacts"]["status"] == "passed"
    assert result["completion_scope"] == "Goal 1 local verification"


@pytest.mark.parametrize("name", ["dev_probabilities_C1.npy", "lexicon.yaml", "lexicon.yaml.sha256"])
def test_artifact_task_rejects_corruption_before_corpus_access(saved_run, name, monkeypatch):
    monkeypatch.setattr(audit, "load_visd4sa", lambda *a, **kw: pytest.fail("Unexpected corpus access"))
    path = saved_run / name
    path.write_bytes(path.read_bytes() + b"synthetic corruption marker")
    with pytest.raises(DataIntegrityError) as error:
        audit.check_goal1(saved_run, saved_run / "missing-data", task="artifacts")
    assert "corruption marker" not in str(error.value)
