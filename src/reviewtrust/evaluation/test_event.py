"""Coordinate the single Test event and record each phase exactly once."""

import importlib.metadata
import json
import math
import re
from collections.abc import Callable, Collection, Mapping
from datetime import UTC, datetime
from hashlib import file_digest
from pathlib import Path
from typing import Any

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.data.storage import json_bytes, write_once

EVENT_PATH = Path("artifacts/predictions/test_event")
VERSION = "test_event_v1"
PHASES = ("classical", "neural", "replay")
METRIC_FILES = ("e03_guard_metrics.json", "e07_insight_metrics.json")
OUTPUT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.jsonl?")
IDENTITY_FILE = "event.json"
SUMMARY_FILE = "event_receipt.json"
RESERVED_FILES = {
    IDENTITY_FILE,
    SUMMARY_FILE,
    *(f"{phase}.{status}.json" for phase in PHASES for status in ("started", "complete", "failed")),
}


class EventError(RuntimeError):
    """A Test event contract failed. Messages contain no private records."""


def fingerprint(path: Path) -> str:
    """Return the SHA-256 of a file without decoding its contents."""
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def utc_now() -> str:
    """Give a timezone-aware timestamp for an event receipt."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def phase_registry() -> dict[str, frozenset[str]]:
    """Derive output coverage from the frozen adapters used by both entry points."""
    from reviewtrust.evaluation.test_event_guard import GUARD_CLASSICAL_FILES, GUARD_NEURAL_FILES
    from reviewtrust.evaluation.test_event_insight import INSIGHT_CLASSICAL_FILES, INSIGHT_NEURAL_FILES
    from reviewtrust.evaluation.test_event_policies import POLICY_FILES

    return {
        "classical": frozenset(GUARD_CLASSICAL_FILES) | frozenset(INSIGHT_CLASSICAL_FILES),
        "neural": frozenset(GUARD_NEURAL_FILES) | frozenset(INSIGHT_NEURAL_FILES),
        "replay": frozenset((*POLICY_FILES, *METRIC_FILES)),
    }


def _validate_registry(registry: Mapping[str, Collection[str]]) -> None:
    if set(registry) != set(PHASES) or any(not files for files in registry.values()):
        raise EventError("The Test event registry is incomplete.")
    names = [name for files in registry.values() for name in files]
    if len({name.casefold() for name in names}) != len(names) or any(
        OUTPUT_NAME.fullmatch(name) is None or name.casefold() in RESERVED_FILES for name in names
    ):
        raise EventError("The Test event registry contains invalid or duplicate artifact names.")


def read_completed(
    directory: Path, phase: str, expected_files: Collection[str]
) -> dict[str, Any]:
    """Read a phase receipt only after rechecking the saved output checksums."""
    path = directory / f"{phase}.complete.json"
    if not path.is_file():
        raise EventError(f"The {phase} phase has no completion receipt.")
    receipt: dict[str, Any] = json.loads(path.read_bytes())
    checksums = receipt["files_sha256"]
    if (
        receipt["phase"] != phase
        or receipt["version"] != VERSION
        or set(checksums) != set(expected_files)
        or not (directory / f"{phase}.started.json").is_file()
        or (directory / f"{phase}.failed.json").exists()
    ):
        raise EventError(f"The {phase} phase receipt does not match the registry.")
    if any(
        not (directory / name).is_file() or fingerprint(directory / name) != checksums[name]
        for name in expected_files
    ):
        raise EventError(f"A saved {phase} artifact failed its checksum check.")
    return receipt


def record_phase(
    directory: Path,
    identity: Mapping[str, object],
    phase: str,
    registry: Mapping[str, Collection[str]],
    predict: Callable[[], Mapping[str, bytes]],
    *,
    execution: Mapping[str, object] | None = None,
    verify_inputs: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Reserve a phase before calling its adapter. Keep failed attempts for audit."""
    _validate_registry(registry)
    if phase not in PHASES:
        raise EventError("Unknown Test event phase.")
    identity_path = directory / IDENTITY_FILE
    begins_event = phase == "classical" and not identity_path.exists()
    if begins_event:
        if directory.exists() and any(directory.iterdir()):
            raise EventError("The event directory has no identity and contains existing files.")
    elif not identity_path.is_file():
        raise EventError("The classical phase must initialize the event first.")
    elif json.loads(identity_path.read_bytes()) != dict(identity):
        raise EventError("The event identity differs from the saved event identity.")
    for prerequisite in PHASES[: PHASES.index(phase)]:
        read_completed(directory, prerequisite, registry[prerequisite])
    start_path = directory / f"{phase}.started.json"
    existing_names = (*registry[phase], f"{phase}.complete.json", f"{phase}.failed.json")
    if start_path.exists():
        raise FrozenArtifactError(f"The {phase} phase was already attempted.")
    if any((directory / name).exists() for name in existing_names):
        raise EventError("An unregistered attempt left output files in this phase.")

    if verify_inputs is not None:
        verify_inputs()
    if begins_event:
        write_once(identity_path, json_bytes(dict(identity)))
    started = utc_now()
    write_once(
        start_path,
        json_bytes({"phase": phase, "started_utc": started, "execution": dict(execution or {})}),
    )
    try:
        outputs = predict()
        if set(outputs) != set(registry[phase]) or any(
            not isinstance(value, bytes) or not value.strip() for value in outputs.values()
        ):
            raise EventError("The phase outputs do not cover the Test event registry.")
        for name in sorted(outputs):
            write_once(directory / name, outputs[name])
        receipt = {
            "phase": phase,
            "version": VERSION,
            "started_utc": started,
            "completed_utc": utc_now(),
            "files_sha256": {name: fingerprint(directory / name) for name in sorted(outputs)},
        }
        write_once(directory / f"{phase}.complete.json", json_bytes(receipt))
        return receipt
    except Exception as exc:
        write_once(
            directory / f"{phase}.failed.json",
            json_bytes({"phase": phase, "failed_utc": utc_now(), "error_type": type(exc).__name__}),
        )
        raise


def summarize_event(
    directory: Path, registry: Mapping[str, Collection[str]]
) -> dict[str, Any]:
    """Keep an aggregate metadata receipt and check all saved phase records."""
    identity = json.loads((directory / IDENTITY_FILE).read_bytes())
    phases = {phase: read_completed(directory, phase, registry[phase]) for phase in PHASES}
    summary = {
        "status": "recorded",
        "identity": identity,
        "started_utc": phases["classical"]["started_utc"],
        "completed_utc": phases["replay"]["completed_utc"],
        "phases": {name: receipt["files_sha256"] for name, receipt in phases.items()},
    }
    path = directory / SUMMARY_FILE
    content = json_bytes(summary)
    if path.is_file():
        if path.read_bytes() != content:
            raise EventError("The existing event receipt differs from the recorded phases.")
    else:
        write_once(path, content)
    return summary


def _synthetic_outputs(
    directory: Path, phase: str, registry: Mapping[str, Collection[str]]
) -> dict[str, bytes]:
    """Use invented observations to exercise the same coverage and write path."""
    if phase == "replay":
        recorded = [
            json.loads((directory / name).read_text(encoding="utf-8").splitlines()[0])
            for source in ("classical", "neural")
            for name in sorted(registry[source])
        ]
        count = sum(row["prediction"] == row["expected"] for row in recorded)
        report = {"mode": "synthetic", "examples": len(recorded), "correct": count}
        jsonl = (json.dumps(report, sort_keys=True) + "\n").encode("utf-8")
        return {name: jsonl if name.endswith(".jsonl") else json_bytes(report) for name in registry[phase]}
    outputs = {}
    for index, name in enumerate(sorted(registry[phase])):
        expected = index % 2
        logits = (2.0, 0.0) if expected == 0 else (0.0, 2.0)
        weights = tuple(math.exp(value) for value in logits)
        probabilities = [value / sum(weights) for value in weights]
        prediction = max(range(len(probabilities)), key=probabilities.__getitem__)
        row = {"mode": "synthetic", "expected": expected, "prediction": prediction, "values": probabilities}
        outputs[name] = (json.dumps(row, sort_keys=True) + "\n").encode("utf-8")
    return outputs


def run_synthetic_phase(root: Path, directory: Path, phase: str) -> dict[str, Any]:
    """Exercise the coordinator with invented predictions in a separate directory."""
    real = (root / EVENT_PATH).resolve()
    directory = directory.resolve()
    if directory.is_relative_to(real) or real.is_relative_to(directory):
        raise EventError("Synthetic runs require a directory separate from the real Test event.")
    registry = phase_registry()
    identity = {"mode": "synthetic", "version": VERSION}
    if phase != "replay" or not (directory / "replay.complete.json").exists():
        receipt = record_phase(
            directory, identity, phase, registry, lambda: _synthetic_outputs(directory, phase, registry)
        )
        if phase != "replay":
            return receipt
    return summarize_event(directory, registry)


def _production_directory(root: Path) -> Path:
    if root != Path(__file__).resolve().parents[3]:
        raise EventError("Real Test operations must use the checkout that supplied the runner code.")
    directory = root / EVENT_PATH
    if directory.resolve() != directory:
        raise EventError("The private Test event directory must not redirect to another location.")
    return directory


def _verify_production_corpora(root: Path) -> None:
    from reviewtrust.data.fingerprints import verify_corpora

    verify_corpora(root / "data")
    for facts, dataset in (
        ("LIVE_FACTS.json", "data/live/viettrust_live.json"),
        ("LIVE_V3_FACTS.json", "data/live/v3/viettrust_live_v3.json"),
    ):
        expected = json.loads((root / "reproducibility" / facts).read_bytes())["dataset_sha256"]
        if fingerprint(root / dataset) != expected:
            raise EventError(f"Live corpus checksum mismatch: {dataset}")


def run_production_phase(root: Path, phase: str, *, device: str = "cpu") -> dict[str, Any]:
    """Run an explicitly requested phase under the single local event ledger."""
    from reviewtrust.evaluation.test_event_guard import run_guard_classical, run_guard_neural
    from reviewtrust.evaluation.test_event_insight import run_insight_classical, run_insight_neural
    from reviewtrust.evaluation.test_event_policies import run_policies
    from reviewtrust.evaluation.test_event_preflight import FREEZE_TAGS, production_identity

    root = root.resolve()
    directory = _production_directory(root)
    registry = phase_registry()
    if phase == "replay" and (directory / "replay.complete.json").is_file():
        _read_production_identity(directory)
        return summarize_event(directory, registry)
    identity = production_identity(root, check_prerequisites=phase != "replay")

    versions = {
        package: importlib.metadata.version(package)
        for package in ("numpy", "scikit-learn", "torch", "transformers")
    }
    execution = {"device": device, "versions": versions}
    if phase == "neural":
        import torch

        target = torch.device(device)
        if target.type not in {"cpu", "cuda"}:
            raise EventError("The neural Test phase supports CPU or CUDA.")
        if target.type == "cuda":
            if not torch.cuda.is_available():
                raise EventError("The selected CUDA device is unavailable.")
            execution["gpu_name"] = torch.cuda.get_device_name(target)

    def has_gate(tag: str) -> bool:
        return tag in FREEZE_TAGS and (directory / f"{phase}.started.json").is_file()

    def predict() -> dict[str, bytes]:
        if phase == "classical":
            insight = run_insight_classical(root, has_gate=has_gate)
            return insight | run_guard_classical(root, has_gate=has_gate)
        if phase == "neural":
            guard = run_guard_neural(root, device=device, has_gate=has_gate)
            return guard | run_insight_neural(root, device=device, has_gate=has_gate)
        reports = run_policies(root, directory)
        reports.update(scores_from_saved_predictions(directory))
        return reports

    receipt = record_phase(
        directory,
        identity,
        phase,
        registry,
        predict,
        execution=execution,
        verify_inputs=None if phase == "replay" else lambda: _verify_production_corpora(root),
    )
    if phase == "replay":
        return summarize_event(directory, registry)
    return receipt


def scores_from_saved_predictions(directory: Path) -> dict[str, bytes]:
    """Calculate E03/E07 metrics from inference files that passed the receipt check."""
    from reviewtrust.evaluation.test_event_guard_metrics import guard_saved_report
    from reviewtrust.evaluation.test_event_insight import (
        INSIGHT_CLASSICAL_FILES,
        INSIGHT_NEURAL_FILES,
        insight_saved_metrics,
    )

    insight_report = {}
    for name in sorted(INSIGHT_CLASSICAL_FILES | INSIGHT_NEURAL_FILES):
        dataset = "viettrust_eval" if name.endswith("_viettrust_eval.jsonl") else "uit"
        rows = [json.loads(line) for line in (directory / name).read_bytes().splitlines()]
        insight_report[name] = insight_saved_metrics(rows, dataset=dataset)
    return {
        "e03_guard_metrics.json": json_bytes(guard_saved_report(directory)),
        "e07_insight_metrics.json": json_bytes(insight_report),
    }


def _read_production_identity(directory: Path) -> None:
    path = directory / IDENTITY_FILE
    if not path.is_file():
        raise EventError("The Test event has no saved identity.")
    identity = json.loads(path.read_bytes())
    if identity.get("mode") != "test" or identity.get("version") != VERSION:
        raise EventError("The saved event is not a registered real Test event.")


def rescore_saved_predictions(root: Path) -> dict[str, str]:
    """Write E03/E07 recalculations separately, without a checkpoint or Test corpus."""
    directory = _production_directory(root.resolve())
    _read_production_identity(directory)
    registry = phase_registry()
    for phase in ("classical", "neural"):
        read_completed(directory, phase, registry[phase])
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output = directory / "rescored" / timestamp
    if output.resolve() != output:
        raise EventError("The private metric directory must not redirect to another location.")
    for name, report in scores_from_saved_predictions(directory).items():
        write_once(output / name, report)
    return {"status": "rescored", "output": output.relative_to(root.resolve()).as_posix()}
