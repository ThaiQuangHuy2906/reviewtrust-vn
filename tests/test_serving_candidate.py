"""Check C_none recipe parity, selection and failures without private artifacts."""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

import reviewtrust.models.m1_candidate as candidate
import reviewtrust.serving.app as app_module
import reviewtrust.serving.bundle as bundle_module
from reviewtrust.models.classical import make_classical
from reviewtrust.serving.bundle import load_bundle
from reviewtrust.serving.inference import prepare_m1_review
from reviewtrust.text.segment import load_segmenter_config, resource_metadata


class RecordingSegmenter:
    """Expose order-sensitive tone and segmentation calls."""

    def __init__(self):
        self.config = load_segmenter_config()
        self.calls = []

    def normalize_tone(self, text):
        self.calls.append(("tone", text))
        return text.replace("hoà", "hòa")

    def segment(self, text):
        self.calls.append(("segment", text))
        return text.replace("sản phẩm", "sản_phẩm")


@pytest.fixture
def candidate_bundle(tmp_path, monkeypatch):
    """Pin a synthetic artifact in tests only; the shipping digest stays fixed."""
    texts = [f"lop{k} pin tốt" for k in range(4)] * 3
    frame = pd.DataFrame({"light_text": texts, "segmented_text": texts})
    fitted = make_classical("M1", C=2).set_params(
        features__branches__word__lowercase=True,
        features__branches__char__lowercase=True,
    ).fit(frame, list(range(4)) * 3)
    path = tmp_path / "candidate"
    path.mkdir()
    branches = fitted.named_steps["features"].named_steps["branches"].named_transformers_
    for name in ("word", "char"):
        (path / name).mkdir()
        vector = branches[name]
        (path / name / "vocabulary.json").write_text(
            json.dumps({key: int(value) for key, value in vector.vocabulary_.items()}), encoding="utf-8",
        )
        np.save(path / name / "idf.npy", vector.idf_, allow_pickle=False)
    classifier = fitted.named_steps["classifier"]
    np.save(path / "coefficients.npy", classifier.coef_, allow_pickle=False)
    np.save(path / "intercepts.npy", classifier.intercept_, allow_pickle=False)
    card = {
        "model_id": "M1_experimental", "stage": "experiment_only_not_promoted",
        "resources": resource_metadata(load_segmenter_config()),
    }
    (path / "card.json").write_text(json.dumps(card), encoding="utf-8")
    manifest = {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in path.rglob("*") if p.is_file()}
    payload = json.dumps(manifest).encode()
    (path / "manifest.json").write_bytes(payload)
    monkeypatch.setattr(candidate, "C_NONE_MANIFEST_SHA256", hashlib.sha256(payload).hexdigest())
    return path, fitted


def test_candidate_arrays_match_fitted_lowercase_pipeline(candidate_bundle):
    path, fitted = candidate_bundle
    loaded = load_bundle(path)
    frame = pd.DataFrame({"light_text": ["LOP2 PIN tốt", "lop1 pin tốt"],
                          "segmented_text": ["LOP2 PIN tốt", "lop1 pin tốt"]})
    assert loaded.case_policy == "C"
    assert loaded.model.word.lowercase and loaded.model.char.lowercase
    np.testing.assert_allclose(loaded.model.predict_proba(frame), fitted.predict_proba(frame), atol=1e-12, rtol=0)


def test_c_lowercases_after_light_before_tone_and_preserves_char_view():
    segmenter = RecordingSegmenter()
    result = prepare_m1_review("  HOÀ sản phẩm &amp;lt; 😊  ", segmenter, case_policy="C")
    assert result.light_text == "HOÀ sản phẩm &lt; 😊"
    assert segmenter.calls == [("tone", "hoà sản phẩm &lt; 😊"), ("segment", "hòa sản phẩm &lt; 😊")]
    assert result.segmented_text == "hòa sản_phẩm &lt; 😊"
    legacy = RecordingSegmenter()
    prepare_m1_review("HOÀ", legacy)
    assert legacy.calls == [("tone", "HOÀ"), ("segment", "HOÀ")]


def test_candidate_rejects_rehashed_unapproved_manifest(candidate_bundle):
    path, _ = candidate_bundle
    card = json.loads((path / "card.json").read_text())
    card["stage"] = "G1 smoke only"
    (path / "card.json").write_text(json.dumps(card))
    manifest = json.loads((path / "manifest.json").read_text())
    manifest["card.json"] = hashlib.sha256((path / "card.json").read_bytes()).hexdigest()
    (path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Unapproved"):
        load_bundle(path)


def test_candidate_rejects_resource_drift(candidate_bundle, monkeypatch):
    path, _ = candidate_bundle
    config = load_segmenter_config()
    config["tone"]["sha256"] = "0" * 64
    monkeypatch.setattr(candidate, "load_segmenter_config", lambda: config)
    with pytest.raises(ValueError, match="resource identity"):
        load_bundle(path)


def test_default_candidate_api_identity_case_and_override(candidate_bundle, monkeypatch, tmp_path):
    path, _ = candidate_bundle
    monkeypatch.delenv("VIETTRUST_BUNDLE", raising=False)
    monkeypatch.setattr(app_module, "default_bundle_path", lambda: path)
    monkeypatch.setattr(app_module, "Segmenter", RecordingSegmenter)
    with TestClient(app_module.create_app(bundle_mode="legacy")) as client:
        assert client.get("/readyz").status_code == 200
        info = client.get("/api/v1/model").json()
        assert info["model_id"] == "M1_experimental"
        assert info["stage"] == "experiment_only_not_promoted"
        assert info["case_policy"] == "C" and info["tfidf_lowercase"] is True
        assert info["production_release"] is False and info["test_evaluated"] is False
        outputs = [client.post("/api/v1/analyze", json={"review_text": t}).json()
                   for t in ["lop1 pin tốt", "LOP1 PIN TỐT"]]
        assert outputs[0]["prediction"] == outputs[1]["prediction"]
        assert outputs[0]["model_id"] == info["model_id"]
        assert outputs[0]["bundle_id"] == info["bundle_id"]
    # A broken explicit selection must not fall back to the healthy default.
    monkeypatch.setenv("VIETTRUST_BUNDLE", str(tmp_path / "missing"))
    with TestClient(app_module.create_app(bundle_mode="legacy")) as client:
        assert client.get("/readyz").status_code == 503
    with TestClient(app_module.create_app(path, bundle_mode="legacy")) as client:
        assert client.get("/readyz").status_code == 200


def test_versioned_default_path_is_independent_of_cwd(tmp_path, monkeypatch):
    expected = bundle_module.default_bundle_path()
    assert expected.name == "m1_c_none_d82"
    monkeypatch.chdir(tmp_path)
    assert bundle_module.default_bundle_path() == expected
    config = tmp_path / "invalid.yaml"
    config.write_text("version: wrong\nbundle_path: models/unused\n")
    monkeypatch.setattr(bundle_module, "DEFAULT_MODEL_CONFIG", config)
    with pytest.raises(ValueError, match="configuration"):
        bundle_module.default_bundle_path()
