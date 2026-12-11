"""Aggregate run records and separate, write-once private NumPy artifacts."""

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from reviewtrust.data.storage import json_bytes


def code_identity() -> dict[str, Any]:
    """Record the actual commit and dirty-tree status without reading file contents."""
    try:
        commit = (
            subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
        )
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], stderr=subprocess.DEVNULL))
        return {"code_commit": commit, "code_dirty": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {"code_commit": None, "code_dirty": None}


@dataclass(frozen=True)
class RunRecord:
    """ML_SPEC §15 metadata; configuration must never contain row-level inputs."""

    run_id: str
    model_id: str
    manifest: str
    manifest_sha256: str
    fold: int | None
    seed: int
    dataset_hashes: dict[str, str]
    config: dict[str, Any]
    metrics: dict[str, Any]
    runtime_seconds: float
    preprocess_version: str = "project_light_v2"
    segmenter_version: str = "segmenter_v2"
    backbone_revision: str | None = None
    device: str = "cpu"
    library_versions: dict[str, str] = field(default_factory=dict)
    code_commit: str | None = None
    code_dirty: bool | None = None


def _run_id(value: str) -> None:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}", value) is None:
        raise ValueError("Run ID must be a safe artifact identifier.")


def write_matching(path: Path, payload: bytes) -> None:
    """Publish complete immutable bytes atomically, accepting an identical retry."""
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError("An immutable run artifact differs from the requested content.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=".run-", suffix=".pending", delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.read_bytes() != payload:
                raise ValueError("An immutable run artifact differs from the requested content.") from None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


@contextmanager
def _registry_lock(path: Path) -> Iterator[None]:
    # Keep this file in place across transactions. Replacing or deleting it
    # would let a writer lock a different file while another writer holds it.
    with path.open("a+b") as lock:
        if sys.platform == "win32":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)


def append_run(record: RunRecord, path: Path = Path("reproducibility/runs.json")) -> None:
    """Append atomically; an identical retry is safe, a conflicting identity fails."""
    _run_id(record.run_id)
    item = asdict(record)
    forbidden = {
        "review_text",
        "product_description",
        "row_id",
        "row_ids",
        "product_key",
        "predictions",
        "logits",
    }
    if forbidden & set(record.config):
        raise ValueError("Run configuration contains private input fields.")
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _registry_lock(path.with_name(f".{path.name}.lock")):
        _append_locked(record.run_id, item, path)


def _append_locked(run_id: str, item: dict[str, Any], path: Path) -> None:
    document = (
        json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"version": "runs_v1", "runs": []}
    )
    if not isinstance(document, dict) or not isinstance(document.get("runs"), list):
        raise TypeError("Invalid run registry.")
    matches = [existing for existing in document["runs"] if existing.get("run_id") == run_id]
    if matches:
        if len(matches) != 1 or matches[0] != item:
            raise ValueError("Run identity conflicts with its recorded metadata.")
        return
    document["runs"].append(item)
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=".registry-", suffix=".pending", delete=False
    ) as stream:
        temporary = Path(stream.name)
        stream.write(json_bytes(document))
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def verify_predictions(run_id: str, *, directory: Path = Path("artifacts/predictions")) -> dict[str, str]:
    """Verify every immutable private array against its manifest without pickle."""
    _run_id(run_id)
    target = directory / run_id
    hashes = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError("Invalid prediction artifact manifest.")
    if {path.name for path in target.glob("*.npy")} != set(hashes):
        raise ValueError("Prediction array files do not match their manifest.")
    for name, digest in hashes.items():
        if not isinstance(name, str) or not name.endswith(".npy"):
            raise ValueError("Invalid prediction array filename.")
        _run_id(name[:-4])
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("Invalid prediction array fingerprint.")
        payload = (target / name).read_bytes()
        if hashlib.sha256(payload).hexdigest() != digest:
            raise ValueError("Prediction array fingerprint mismatch.")
        array = np.load(io.BytesIO(payload), allow_pickle=False)
        if not isinstance(array, np.ndarray) or array.dtype.hasobject:
            raise ValueError("Prediction artifact is not a safe NumPy array.")
    return dict(hashes)


def save_predictions(
    run_id: str, *, directory: Path = Path("artifacts/predictions"), **arrays: Any
) -> dict[str, str]:
    """Store complete arrays immutably, recovering identical interrupted writes."""
    _run_id(run_id)
    target = directory / run_id
    prepared: dict[str, bytes] = {}
    for name, value in arrays.items():
        _run_id(name)
        array = np.asarray(value)
        if array.dtype.hasobject:
            raise ValueError("Object arrays cannot be saved as model artifacts.")
        buffer = io.BytesIO()
        np.save(buffer, array, allow_pickle=False)
        prepared[f"{name}.npy"] = buffer.getvalue()
    if not prepared:
        raise ValueError("At least one prediction array is required.")
    hashes = {name: hashlib.sha256(payload).hexdigest() for name, payload in prepared.items()}
    if target.exists():
        if {path.name for path in target.glob("*.npy")} - set(prepared):
            raise ValueError("Unexpected prediction array files already exist.")
        if (target / "manifest.json").exists() and verify_predictions(run_id, directory=directory) != hashes:
            raise ValueError("Prediction arrays differ from their recorded identity.")
        # Validate all existing bytes before publishing any missing file.
        if any(
            (target / name).exists() and (target / name).read_bytes() != payload
            for name, payload in prepared.items()
        ):
            raise ValueError("Existing prediction array differs from the requested content.")
    for name, payload in prepared.items():
        write_matching(target / name, payload)
    write_matching(target / "manifest.json", json_bytes(hashes))
    verify_predictions(run_id, directory=directory)
    return hashes
