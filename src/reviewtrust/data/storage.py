"""Write private artifacts without replacing an earlier annotation."""

import json
import os
from pathlib import Path

from reviewtrust.data.errors import FrozenArtifactError


def json_bytes(obj: object) -> bytes:
    """Encode public or private JSON deterministically with LF endings."""
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write_once(path: Path, content: bytes) -> None:
    """Create an artifact exclusively and flush it before returning."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        raise FrozenArtifactError("Artifact already exists; select a new output path.") from None
