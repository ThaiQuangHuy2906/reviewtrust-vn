"""Resolve private data paths without machine-specific defaults."""

import os
from pathlib import Path


def data_root() -> Path:
    """Return the private data directory configured for this process."""
    return Path(os.environ.get("VIETTRUST_DATA", "data")).expanduser().resolve()
