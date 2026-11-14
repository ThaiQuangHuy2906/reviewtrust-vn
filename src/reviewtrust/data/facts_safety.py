"""Fail closed before historical facts reconstruction reads any corpus records."""

from collections.abc import Iterable
from pathlib import Path

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.data.fingerprints import verify_digest
from reviewtrust.data.visd4sa import verify_visd4sa
from reviewtrust.data.vispam import verify_fingerprints

VISFD_SHA256 = "d3c068814d23b11473c6bf774a81ffe1916b304501ac10e0c99fcd15f11a16a8"


def preflight_facts(
    outputs: Iterable[Path], *, vispam: Path | None = None,
    uit: Path | None = None, visfd: Path | None = None,
) -> None:
    """Reject unsafe destinations and verify all requested sources before parsing.

    Writers must still use exclusive creation to reject paths created after this check.
    No directory or file is created here.
    """
    resolved: list[Path] = []
    for path in outputs:
        if path.exists() or path.is_symlink():
            raise FrozenArtifactError("Output already exists; use a new destination.")
        target = path.resolve()
        if any(target == other or target in other.parents or other in target.parents for other in resolved):
            raise FrozenArtifactError("Output destinations must be distinct and non-overlapping.")
        if any(parent.exists() and not parent.is_dir() for parent in target.parents):
            raise FrozenArtifactError("Output parent is not a directory.")
        resolved.append(target)
    if vispam is not None:
        verify_fingerprints(vispam)
    if uit is not None:
        verify_visd4sa(uit)
    if visfd is not None:
        verify_digest(visfd.read_bytes(), VISFD_SHA256)
