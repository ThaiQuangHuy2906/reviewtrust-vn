import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.evaluation.test_event import EVENT_PATH, EventError, record_phase, run_production_phase
from reviewtrust.evaluation.test_event_preflight import FREEZE_TAGS, _frozen_files

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = {"classical": {"classical.jsonl"}, "neural": {"neural.jsonl"}, "replay": {"policies.json"}}
IDENTITY = {"mode": "synthetic", "version": "test_event_v1"}


def record(directory: Path, phase: str, outputs: dict[str, bytes]) -> dict:
    return record_phase(directory, IDENTITY, phase, RECEIPTS, lambda: outputs)


def test_neural_requires_saved_classical_predictions(tmp_path: Path) -> None:
    directory = tmp_path / "event"
    with pytest.raises(EventError, match="classical"):
        record(directory, "neural", {"neural.jsonl": b"{}\n"})
    assert not directory.exists()


def test_missing_prediction_marks_attempt_and_prevents_retry(tmp_path: Path) -> None:
    with pytest.raises(EventError, match="registry"):
        record(tmp_path, "classical", {})
    assert (tmp_path / "classical.started.json").is_file()
    assert not (tmp_path / "classical.complete.json").exists()
    with pytest.raises(FrozenArtifactError):
        record(tmp_path, "classical", {"classical.jsonl": b"{}\n"})


def test_bad_corpus_checksum_precedes_start_and_can_be_repaired(tmp_path: Path) -> None:
    directory = tmp_path / "event"

    def mismatch() -> None:
        raise EventError("Corpus checksum mismatch.")

    with pytest.raises(EventError, match="checksum"):
        record_phase(
            directory,
            IDENTITY,
            "classical",
            RECEIPTS,
            lambda: pytest.fail("Predictions must wait for valid input hashes."),
            verify_inputs=mismatch,
        )
    assert not directory.exists()
    assert record(directory, "classical", {"classical.jsonl": b"{}\n"})["phase"] == "classical"


def test_tampered_classical_file_blocks_replay(tmp_path: Path) -> None:
    record(tmp_path, "classical", {"classical.jsonl": b"{}\n"})
    record(tmp_path, "neural", {"neural.jsonl": b"{}\n"})
    (tmp_path / "classical.jsonl").write_bytes(b"{\"changed\": true}\n")
    with pytest.raises(EventError, match="checksum"):
        record(tmp_path, "replay", {"policies.json": b"{}\n"})
    assert not (tmp_path / "replay.started.json").exists()


def test_wrong_event_identity_blocks_next_phase(tmp_path: Path) -> None:
    record(tmp_path, "classical", {"classical.jsonl": b"{}\n"})
    with pytest.raises(EventError, match="identity"):
        record_phase(tmp_path, {"mode": "test"}, "neural", RECEIPTS, lambda: {"neural.jsonl": b"{}\n"})
    assert not (tmp_path / "neural.started.json").exists()


def test_freeze_counts_duplicate_rows_with_identical_checksums(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    digest = "a" * 64
    rows = [f"| `code-{index}.py` | `{digest}` |" for index in range(59)]
    rows.extend(rows[:2])

    def git(_root: Path, command: str, *args: str) -> str:
        if command == "rev-parse":
            return FREEZE_TAGS[args[0].split("/")[-1]]
        return "\n".join(rows) if command == "show" else ""

    monkeypatch.setattr("reviewtrust.evaluation.test_event_preflight._git", git)
    files, total = _frozen_files(tmp_path)
    assert total == 61
    assert len(files) == 59
    rows[-1] = rows[-1].replace(digest, "b" * 64)
    with pytest.raises(EventError, match="disagree"):
        _frozen_files(tmp_path)


def test_blocked_preflight_does_not_verify_or_open_corpus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing(_root: Path, *, check_prerequisites: bool) -> dict:
        assert check_prerequisites
        raise EventError("Missing registered weights.")

    def corpus_read(_data: Path) -> None:
        pytest.fail("The held-out files must not be opened on a blocked preflight.")

    monkeypatch.setattr("reviewtrust.evaluation.test_event_preflight.production_identity", missing)
    monkeypatch.setattr("reviewtrust.evaluation.test_event._production_directory", lambda root: root / EVENT_PATH)
    monkeypatch.setattr("reviewtrust.data.fingerprints.verify_corpora", corpus_read)
    with pytest.raises(EventError, match="Missing registered weights"):
        run_production_phase(tmp_path, "classical")
    assert not (tmp_path / EVENT_PATH).exists()


def test_cli_default_does_not_create_output(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_test_event.py"), "--root", str(tmp_path)],
        capture_output=True,
        check=True,
        text=True,
        encoding="utf-8",
    )
    assert json.loads(result.stdout)["status"] == "plan"
    assert not list(tmp_path.iterdir())


def test_cli_notebook_and_replay_share_one_synthetic_event(tmp_path: Path) -> None:
    script = ROOT / "scripts/run_test_event.py"
    subprocess.run(
        [sys.executable, str(script), "--synthetic", str(tmp_path)], capture_output=True, check=True
    )
    notebook = json.loads((ROOT / "notebooks/kaggle_test_event.ipynb").read_bytes())
    code = "\n\n".join("".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code")
    env = {**os.environ, "VIETTRUST_ROOT": str(ROOT), "VIETTRUST_SYNTHETIC_EVENT": str(tmp_path)}
    subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, check=True)
    result = subprocess.run(
        [sys.executable, str(script), "--synthetic-finalize", str(tmp_path)], capture_output=True, check=True
    )
    phases = json.loads(result.stdout)["phases"]
    assert set(phases) == {"classical", "neural", "replay"}
    assert all(files for files in phases.values())
    assert json.loads((tmp_path / "event.json").read_bytes())["mode"] == "synthetic"
