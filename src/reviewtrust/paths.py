"""Location of the private data area (IMPLEMENTATION_PLAN §4.1); never hard-code Windows paths."""

from __future__ import annotations

import os
from pathlib import Path


def data_root() -> Path:
    """Return ``$VIETTRUST_DATA`` if set, else ``data/`` relative to the working directory."""
    return Path(os.environ.get("VIETTRUST_DATA", "data"))


def manifests_dir() -> Path:
    """Directory of the private manifests (fold, sample and swap manifests)."""
    return data_root() / "manifests"
