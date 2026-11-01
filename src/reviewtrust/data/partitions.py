"""Enforce the design freeze before loading held-out labels."""

import subprocess
from collections.abc import Callable
from pathlib import Path

from reviewtrust.data.errors import SchemaError

SPLITS = ("train", "dev", "test")


def require_label_access(
    split: str,
    *,
    insight: bool = False,
    has_gate: Callable[[str], bool] | None = None,
) -> None:
    """Require Git or the runner's verified freeze evidence for held-out labels.

    Wheel runners must verify their frozen run/configuration record before
    returning True. They must not supply a constant True callback.
    """
    if split not in SPLITS:
        raise SchemaError("Unknown corpus split.")
    if split == "train" or (insight and split == "dev"):
        return
    if has_gate is not None:
        allowed = has_gate("design-freeze") is True
    else:
        root = Path(__file__).resolve().parents[3]
        try:
            result = subprocess.run(
                ["git", "merge-base", "--is-ancestor", "refs/tags/design-freeze", "HEAD"],
                cwd=root,
                capture_output=True,
                check=False,
            )
            allowed = result.returncode == 0
        except OSError:
            allowed = False
    if not allowed:
        raise SchemaError("Held-out labels require the design-freeze gate.")
