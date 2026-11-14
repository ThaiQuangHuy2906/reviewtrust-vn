"""Controlled case perturbations, fold boundaries and legacy export safety."""

import importlib

import numpy as np
import pandas as pd
import pytest

from reviewtrust.features.tfidf import make_tfidf
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1
from reviewtrust.text.normalize import project_light_v2, tone_normalize
from reviewtrust.training.lowercase import case_stability, evaluate_manifest, prepare_cases


class FakeSegmenter:
    """Model a case-dependent word boundary without needing Java in CI."""

    def normalize_tone(self, text):
        return tone_normalize(text)

    def segment(self, text):
        return text.replace("sản phẩm", "sản_phẩm")


@pytest.mark.parametrize("named", [False, True])
def test_opt_in_lowercase_merges_case_only_features_without_changing_defaults(named):
    raw = ["sản phẩm tốt", "SẢN PHẨM TỐT"] * 3
    frame = pd.DataFrame({"light_text": raw, "segmented_text": raw})
    inputs = frame if named else frame[["segmented_text", "light_text"]].to_numpy()
    a = make_tfidf(named_columns=named).fit_transform(inputs)
    b = make_tfidf(named_columns=named, lowercase=True).fit_transform(inputs)
    a = a.toarray() if hasattr(a, "toarray") else np.asarray(a)
    b = b.toarray() if hasattr(b, "toarray") else np.asarray(b)
    assert not np.allclose(a[0], a[1])
    np.testing.assert_array_equal(b[0], b[1])


def test_defaults_and_non_m1_models_retain_the_registered_recipe():
    for model_id in ("M1", "M1w", "M2", "M2w"):
        model = make_classical(model_id, C=2.0)
        branches = model.named_steps["features"].named_steps["branches"].transformers
        assert all(vector.lowercase is False for _, vector, _ in branches)
    for model_id in ("M0", "M1w", "M2", "M2w", "M3", "M1c"):
        with pytest.raises(ValueError, match="only for M1"):
            make_classical(model_id, lowercase=True)
    with pytest.raises(ValueError, match="boolean"):
        make_tfidf(lowercase="False")


def test_raw_preprocessing_keeps_case_and_tone_is_not_case_equivariant():
    assert project_light_v2(" SẢN  PHẨM ") == "SẢN PHẨM"
    assert tone_normalize("hòa").lower() != tone_normalize("HÒA").lower()
    cases, counts = prepare_cases(["sản phẩm tốt", "hòa"], FakeSegmenter())
    assert cases["lower"].iloc[0].segmented_text == "sản_phẩm tốt"
    assert cases["upper"].iloc[0].segmented_text == "SẢN PHẨM TỐT"
    assert counts["light_lower_equal"] == 2
    assert counts["tone_lower_equal"] == 1
    assert counts["segmented_lower_equal"] == 0


def test_tfidf_lowercase_cannot_undo_upstream_segmentation_boundaries():
    cases, _ = prepare_cases(["sản phẩm tốt"] * 4, FakeSegmenter())
    model = make_tfidf(named_columns=True, lowercase=True).fit(cases["original"])
    low = model.transform(cases["lower"]).toarray()
    up = model.transform(cases["upper"]).toarray()
    assert not np.allclose(low, up)
    branches = model.named_steps["branches"].named_transformers_
    np.testing.assert_array_equal(
        branches["char"].transform(cases["lower"].light_text).toarray(),
        branches["char"].transform(cases["upper"].light_text).toarray(),
    )


def test_probability_differences_and_changed_input_denominator():
    a = np.array([[.6, .2, .1, .1], [.1, .7, .1, .1]])
    b = np.array([[.2, .6, .1, .1], [.1, .7, .1, .1]])
    report = case_stability(a, b, [True, False])
    assert report["label_flips"] == 1
    assert report["label_flip_rate"] == .5
    assert report["changed_raw_label_flip_rate"] == 1
    assert report["mean_linf"] == pytest.approx(.2)
    assert report["mean_total_variation"] == pytest.approx(.2)
    with pytest.raises(ValueError):
        case_stability(a, b[:, :3], [True, False])


def test_legacy_export_rejects_experimental_representation_before_writing(tmp_path):
    frame = pd.DataFrame({"light_text": ["Sản phẩm tốt"] * 12, "segmented_text": ["Sản_phẩm tốt"] * 12})
    b = make_classical("M1", 2.0, lowercase=True).fit(frame, [0, 1, 2, 3] * 3)
    with pytest.raises(ValueError, match="legacy"):
        export_m1(b, tmp_path / "experimental", {})
    assert not (tmp_path / "experimental").exists()


def _train_fixture():
    frame = pd.DataFrame({
        "row_id": [f"train:{i}" for i in range(20)], "split": ["train"] * 20,
        "label": list(range(4)) * 5, "review_text": [f"Class{k} Word{f}" for f in range(5) for k in range(4)],
        "product_group": [f"group{f}" for f in range(5) for _ in range(4)],
    })
    cases, _ = prepare_cases(frame.review_text.tolist(), FakeSegmenter())
    frame["light_text"] = cases["original"].light_text
    frame["segmented_text"] = cases["original"].segmented_text
    mapping = {f"train:{i}": i // 4 for i in range(20)}
    return frame, cases, mapping


def test_paired_cv_fits_original_partition_only_and_covers_validation_once(monkeypatch):
    module = importlib.import_module("reviewtrust.training.lowercase")
    frame, cases, mapping = _train_fixture()
    calls = []
    factory = module.make_classical

    def tracked_factory(model_id, C, *, lowercase):
        model = factory(model_id, C, lowercase=lowercase)
        original_fit = model.fit

        def fit(x, y):
            fitted = original_fit(x, y)
            branches = fitted.named_steps["features"].named_steps["branches"].named_transformers_
            calls.append((set(x.index), lowercase, set(branches["word"].vocabulary_)))
            return fitted

        model.fit = fit
        return model

    monkeypatch.setattr(module, "make_classical", tracked_factory)
    report, arrays = evaluate_manifest(frame, cases, mapping, "gcv5_product")
    assert len(calls) == 10
    for fold in range(5):
        a, b = calls[2 * fold:2 * fold + 2]
        assert a[0] == b[0] == set(range(20)) - set(range(4 * fold, 4 * fold + 4))
        assert a[1] is False and b[1] is True
        assert f"Word{fold}" not in a[2] and f"word{fold}" not in b[2]
    for name in ("A", "B"):
        assert arrays[name].shape == (20, 3, 4)
        np.testing.assert_allclose(arrays[name].sum(axis=2), 1)
        assert sum(f["scoring_rows"] for f in report["models"][name]["folds"]) == 20
    assert report["models"]["B"]["stability"]["lower_vs_upper"]["label_flips"] == 0


def test_cv_rejects_held_out_rows_cache_misalignment_and_group_leakage():
    frame, cases, mapping = _train_fixture()
    with pytest.raises(ValueError, match="aligned Train"):
        evaluate_manifest(frame.assign(split="dev"), cases, mapping, "cv5_row")
    corrupted = {**cases, "original": cases["original"].assign(segmented_text="wrong")}
    with pytest.raises(ValueError, match="aligned Train"):
        evaluate_manifest(frame, corrupted, mapping, "cv5_row")
    with pytest.raises(ValueError, match="disjoint"):
        evaluate_manifest(frame.assign(product_group="same"), cases, mapping, "gcv5_product")
