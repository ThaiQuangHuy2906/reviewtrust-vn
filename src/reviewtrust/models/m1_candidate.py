"""Load only Huy's approved D-82 C_none artifact, without changing its bytes."""

import hashlib
from pathlib import Path

from reviewtrust.models.classical_bundle import M1Arrays, _json_object, _load_arrays
from reviewtrust.text.segment import load_segmenter_config, resource_metadata

C_NONE_MANIFEST_SHA256 = "e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175"


def load_c_none(directory: Path) -> M1Arrays:
    """Verify the published artifact identity, recipe and resources before loading."""
    directory = directory.resolve(strict=True)
    manifest_path = directory / "manifest.json"
    if hashlib.sha256(manifest_path.read_bytes()).hexdigest() != C_NONE_MANIFEST_SHA256:
        raise ValueError("Unapproved C_none manifest.")
    # The pinned manifest also pins the complete recipe and preprocessing card.
    for name, digest in _json_object(manifest_path).items():
        target = (directory / name).resolve(strict=True)
        if not target.is_relative_to(directory) or not target.is_file():
            raise ValueError("Invalid C_none artifact path.")
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError("C_none artifact fingerprint mismatch.")
    card = _json_object(directory / "card.json")
    if card["resources"] != resource_metadata(load_segmenter_config()):
        raise ValueError("C_none preprocessing resource identity differs.")
    return _load_arrays(directory, lowercase=True)
