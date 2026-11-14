"""Fail-closed checks for the temporary B04 M1 handoff."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1
from reviewtrust.serving.bundle import load_bundle

_ROOT = Path(__file__).resolve().parents[1]
_D05_FILES = (
    "configs/text/segmenter.yaml",
    "configs/text/tone_v1.yaml",
    "src/reviewtrust/text/normalize.py",
    "src/reviewtrust/text/segment.py",
)


def runtime_metadata() -> dict[str, object]:
    """Return the production card fields required by the B04 loader."""
    return {
        "C": 2.0,
        "seed": 42,
        "train_rows": 14_284,
        "training_partition": "synthetic",
        "execution_identity": {
            "source_files": {
                relative: hashlib.sha256((_ROOT / relative).read_bytes()).hexdigest()
                for relative in _D05_FILES
            }
        },
    }


def make_bundle(path: Path) -> Path:
    frame = pd.DataFrame(
        {
            "light_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
            "segmented_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
        }
    )
    model = make_classical("M1", C=2.0).fit(frame, list(range(4)) * 3)
    export_m1(model, path, runtime_metadata())
    return path


def refresh_hash(path: Path, relative: str) -> None:
    manifest_path = path / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest[relative] = hashlib.sha256((path / relative).read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")


def test_load_bundle_verifies_card_and_computes_manifest_identity(tmp_path):
    path = make_bundle(tmp_path / "bundle")
    loaded = load_bundle(path)
    expected = hashlib.sha256((path / "manifest.json").read_bytes()).hexdigest()[:12]
    assert loaded.bundle_id == expected
    assert loaded.card["labels"] == ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]


def test_load_bundle_rejects_missing_and_hash_mismatch(tmp_path):
    with pytest.raises((FileNotFoundError, ValueError)):
        load_bundle(tmp_path / "missing")
    path = make_bundle(tmp_path / "bundle")
    (path / "coefficients.npy").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="fingerprint"):
        load_bundle(path)


def test_load_bundle_rejects_wrong_labels_after_valid_hash(tmp_path):
    path = make_bundle(tmp_path / "bundle")
    card = json.loads((path / "card.json").read_text(encoding="utf-8"))
    card["labels"] = ["SPAM-1", "NO-SPAM", "SPAM-2", "SPAM-3"]
    (path / "card.json").write_text(json.dumps(card), encoding="utf-8")
    refresh_hash(path, "card.json")
    with pytest.raises(ValueError, match="incompatible"):
        load_bundle(path)


@pytest.mark.parametrize("field,value", [("seed", 7), ("train_rows", 12), ("C", 0.5)])
def test_load_bundle_rejects_wrong_training_identity_after_valid_hash(
    tmp_path: Path, field: str, value: object
):
    path = make_bundle(tmp_path / "bundle")
    card = json.loads((path / "card.json").read_text(encoding="utf-8"))
    card[field] = value
    (path / "card.json").write_text(json.dumps(card), encoding="utf-8")
    refresh_hash(path, "card.json")
    with pytest.raises(ValueError, match="incompatible"):
        load_bundle(path)


def test_load_bundle_rejects_wrong_d05_identity_after_valid_hash(tmp_path: Path):
    path = make_bundle(tmp_path / "bundle")
    card = json.loads((path / "card.json").read_text(encoding="utf-8"))
    card["execution_identity"]["source_files"]["configs/text/segmenter.yaml"] = "0" * 64
    (path / "card.json").write_text(json.dumps(card), encoding="utf-8")
    refresh_hash(path, "card.json")
    with pytest.raises(ValueError, match="incompatible"):
        load_bundle(path)


def test_load_bundle_rejects_nonfinite_arrays_after_valid_hash(tmp_path):
    path = make_bundle(tmp_path / "bundle")
    coefficients = np.load(path / "coefficients.npy", allow_pickle=False)
    coefficients[0, 0] = np.nan
    np.save(path / "coefficients.npy", coefficients, allow_pickle=False)
    refresh_hash(path, "coefficients.npy")
    with pytest.raises(ValueError, match="coefficient"):
        load_bundle(path)


def test_load_bundle_rejects_unexpected_manifest_metadata(tmp_path):
    path = make_bundle(tmp_path / "bundle")
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    manifest["run.json"] = "0" * 64
    (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Unexpected"):
        load_bundle(path)
