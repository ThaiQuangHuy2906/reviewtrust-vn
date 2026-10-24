"""Safe writes for private artifacts: atomic replacement and write-once protection of frozen files."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from reviewtrust.data.errors import FrozenArtifactError


def json_bytes(obj: object, indent: int | None = 1) -> bytes:
    """UTF-8 JSON with LF endings and a final newline, identical on every OS."""
    return (json.dumps(obj, ensure_ascii=False, indent=indent) + "\n").encode("utf-8")


def atomic_write(path: Path, data: bytes) -> None:
    """Write ``data`` to a temporary file next to ``path`` and rename it, so a crash never leaves half a
    file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_once(path: Path, data: bytes) -> bool:
    """Create ``path`` with ``data``; if it exists with the same bytes do nothing, otherwise refuse.

    Returns True when the file was written, False when an identical file already existed. Frozen artifacts
    (fold manifests, collected datasets) are only ever created through this function.
    """
    path = Path(path)
    if path.exists():
        if path.read_bytes() == data:
            return False
        raise FrozenArtifactError(
            f"{path} already exists with different content; frozen artifacts are never overwritten. "
            "Create a new version instead and record it in reproducibility/decisions.md."
        )
    atomic_write(path, data)
    return True
