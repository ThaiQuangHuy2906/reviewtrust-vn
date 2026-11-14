"""Fail-closed loading for the temporary M1 B04 handoff."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

from reviewtrust.constants import LABELS
from reviewtrust.models.classical_bundle import M1Arrays, load_m1
from reviewtrust.models.m1_candidate import load_c_none
from reviewtrust.text.normalize import PREPROCESS_VERSION

_EXPECTED_FILES = {
    "word/vocabulary.json",
    "word/idf.npy",
    "char/vocabulary.json",
    "char/idf.npy",
    "coefficients.npy",
    "intercepts.npy",
    "card.json",
}
_DIGEST = re.compile(r"[0-9a-f]{64}")
_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_MODEL_CONFIG = _ROOT / "configs/serving/model_v1.yaml"
_D05_IDENTITY_FILES = (
    "configs/text/segmenter.yaml",
    "configs/text/tone_v1.yaml",
    "src/reviewtrust/text/normalize.py",
    "src/reviewtrust/text/segment.py",
)


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate bundle metadata key.")
        result[key] = value
    return result


def _json_object(payload: bytes) -> dict[str, Any]:
    try:
        value = json.loads(payload.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid bundle metadata.") from exc
    if not isinstance(value, dict):
        raise TypeError("Bundle metadata must be an object.")
    return value


@dataclass(frozen=True)
class LoadedBundle:
    """Verified M1 arrays and the minimal metadata used at runtime."""

    model: M1Arrays
    bundle_id: str
    card: dict[str, Any]

    @property
    def case_policy(self) -> Literal["A", "C"]:
        """Select the word preprocessing path from verified model identity."""
        return "C" if self.card["model_id"] == "M1_experimental" else "A"


def default_bundle_path() -> Path:
    """Resolve the versioned default independently of the process working directory."""
    config = yaml.safe_load(DEFAULT_MODEL_CONFIG.read_text(encoding="utf-8"))
    if (
        not isinstance(config, dict)
        or set(config) != {"version", "bundle_path"}
        or config["version"] != "b04_model_v1"
        or not isinstance(config["bundle_path"], str)
        or not config["bundle_path"]
    ):
        raise ValueError("Invalid B04 model configuration.")
    return (_ROOT / config["bundle_path"]).resolve()


def _validate_card(card: dict[str, Any]) -> None:
    calibration = card.get("calibration")
    execution_identity = card.get("execution_identity")
    source_files = (
        execution_identity.get("source_files") if isinstance(execution_identity, dict) else None
    )
    identity_matches = isinstance(source_files, dict) and all(
        isinstance(source_files.get(relative), str)
        and _DIGEST.fullmatch(source_files[relative]) is not None
        and hashlib.sha256((_ROOT / relative).read_bytes()).hexdigest() == source_files[relative]
        for relative in _D05_IDENTITY_FILES
    )
    if (
        card.get("model_id") != "M1"
        or card.get("stage") != "G1 smoke only"
        or card.get("preprocess_version") != PREPROCESS_VERSION
        or card.get("labels") != list(LABELS)
        or type(card.get("seed")) is not int
        or card.get("seed") != 42
        or type(card.get("train_rows")) is not int
        or card.get("train_rows") != 14_284
        or type(card.get("C")) not in {int, float}
        or float(card["C"]) != 2.0
        or card.get("test_evaluated") is not False
        or not identity_matches
        or not isinstance(calibration, dict)
        or set(calibration) != {"T", "applied"}
        or calibration.get("applied") is not False
        or type(calibration.get("T")) not in {int, float}
        or float(calibration["T"]) != 1.0
    ):
        raise ValueError("The M1 card is incompatible with B04.")


def load_bundle(path: Path | str) -> LoadedBundle:
    """Verify all manifest bytes and metadata before loading M1 arrays."""
    directory = Path(path).resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("The configured bundle is not a directory.")
    manifest_bytes = (directory / "manifest.json").read_bytes()
    manifest = _json_object(manifest_bytes)
    if set(manifest) != _EXPECTED_FILES:
        raise ValueError("Unexpected M1 manifest entries.")
    for relative, expected in manifest.items():
        if not isinstance(expected, str) or _DIGEST.fullmatch(expected) is None:
            raise ValueError("Invalid M1 manifest digest.")
        target = (directory / relative).resolve(strict=True)
        if not target.is_relative_to(directory) or not target.is_file():
            raise ValueError("Invalid M1 manifest path.")
        if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError("M1 manifest fingerprint mismatch.")
    card = _json_object((directory / "card.json").read_bytes())
    if card.get("model_id") == "M1_experimental":
        model = load_c_none(directory)
    else:
        _validate_card(card)
        model = load_m1(directory)
    bundle_id = hashlib.sha256(manifest_bytes).hexdigest()[:12]
    return LoadedBundle(model=model, bundle_id=bundle_id, card=card)
