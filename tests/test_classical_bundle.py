"""The temporary M1 handoff preserves probabilities without pickle."""

import importlib

import pandas as pd
import pytest

from reviewtrust.models.classical import make_classical


def test_m1_arrays_roundtrip_preserves_probabilities_and_rejects_corruption(tmp_path):
    bundle = importlib.import_module("reviewtrust.models.classical_bundle")
    frame = pd.DataFrame(
        {
            "light_text": [f"class{k} Pin tốt" for k in range(4)] * 3,
            "segmented_text": [f"class{k} Pin tốt" for k in range(4)] * 3,
        }
    )
    model = make_classical("M1", C=2.0).fit(frame, list(range(4)) * 3)
    bundle.export_m1(model, tmp_path / "bundle", {"C": 2.0, "training_partition": "synthetic"})
    restored = bundle.load_m1(tmp_path / "bundle")
    assert restored.predict_proba(frame) == pytest.approx(model.predict_proba(frame), abs=1e-12)
    (tmp_path / "bundle/coefficients.npy").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="fingerprint"):
        bundle.load_m1(tmp_path / "bundle")


def test_export_m1_does_not_overwrite_existing_directory(tmp_path):
    module = importlib.import_module("reviewtrust.models.classical_bundle")
    with pytest.raises(FileExistsError):
        module.export_m1(None, tmp_path, {})
