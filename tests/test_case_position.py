"""Position of lowercasing, mixed-case stress and validation-only fitting."""

import copy
import importlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from reviewtrust.text.normalize import tone_normalize
from reviewtrust.training.case_position import evaluate_position, mixed_case, prepare_views, validate_control


class FakeSegmenter:
    def normalize_tone(self, text):
        return tone_normalize(text)

    def segment(self, text):
        return text.replace("sản phẩm", "sản_phẩm")


def test_mixed_case_preserves_words_punctuation_and_whitespace():
    text = "sản phẩm  rất\ttốt!"
    result = mixed_case(text)
    assert result == "SẢN phẩm  RẤT\ttốt!"
    assert result.lower() == text.lower()


def test_c_lowers_word_path_before_tone_and_segmentation_without_changing_char_or_raw():
    texts = ["SẢN PHẨM HÒA &amp;amp; ỦY QUYỀN"]
    original = texts.copy()
    b = prepare_views(texts, FakeSegmenter())
    c = prepare_views(texts, FakeSegmenter(), lower_before_segment=True)
    assert texts == original
    for key in b:
        assert c[key].light_text.equals(b[key].light_text)
    assert b["original"].iloc[0].segmented_text == "SẢN PHẨM HÒA &amp; ỦY QUYỀN"
    assert c["original"].iloc[0].segmented_text == "sản_phẩm hoà &amp; uỷ quyền"
    assert c["original"].iloc[0].segmented_text == c["lower"].iloc[0].segmented_text
    assert c["original"].iloc[0].segmented_text == c["upper"].iloc[0].segmented_text
    assert c["original"].iloc[0].segmented_text == c["mixed"].iloc[0].segmented_text


def fixture():
    texts = [f"Class{k} Fold{f} sản phẩm HÒA" for f in range(5) for k in range(4)]
    normal = prepare_views(texts, FakeSegmenter())
    lower = prepare_views(texts, FakeSegmenter(), lower_before_segment=True)
    frame = pd.DataFrame({"row_id": [f"train:{i}" for i in range(20)], "split": "train",
                          "label": list(range(4)) * 5, "review_text": texts,
                          "product_group": [str(i // 4) for i in range(20)]})
    frame[["light_text", "segmented_text"]] = normal["original"]
    return frame, {"A": normal, "B": normal, "C": lower}, {f"train:{i}": i // 4 for i in range(20)}


def test_c_fold_local_fitting_keeps_all_case_views_out_of_training(monkeypatch):
    module = importlib.import_module("reviewtrust.training.case_position")
    frame, views, mapping = fixture()
    calls = []
    factory = module.make_classical

    def make(model_id, C, *, lowercase):
        model = factory(model_id, C, lowercase=lowercase)
        original = model.fit

        def fit(x, y):
            result = original(x, y)
            vocab = result.named_steps["features"].named_steps["branches"].named_transformers_["word"].vocabulary_
            calls.append((x.copy(), set(vocab)))
            return result

        model.fit = fit
        return model

    monkeypatch.setattr(module, "make_classical", make)
    report, arrays = evaluate_position(frame, views, mapping, "gcv5_product")
    assert len(calls) == 15
    for fold in range(5):
        for index, arm in enumerate(("A", "B", "C")):
            fitting, vocabulary = calls[fold * 3 + index]
            expected = set(range(20)) - set(range(fold * 4, fold * 4 + 4))
            assert set(fitting.index) == expected
            pd.testing.assert_frame_equal(fitting, views[arm]["original"].iloc[sorted(expected)])
            assert f"fold{fold}" not in vocabulary and f"Fold{fold}" not in vocabulary
    for arm in ("A", "B", "C"):
        assert arrays[arm].shape == (20, 4, 4)
        np.testing.assert_allclose(arrays[arm].sum(axis=2), 1)
    for metrics in report["models"]["C"]["stability"].values():
        assert metrics["label_flips"] == 0
        assert metrics["max_linf"] == 0


def test_cv_refuses_group_leakage_and_held_out_rows():
    frame, views, mapping = fixture()
    with pytest.raises(ValueError, match="disjoint"):
        evaluate_position(frame.assign(product_group="same"), views, mapping, "gcv5_product")
    with pytest.raises(ValueError, match="aligned Train"):
        evaluate_position(frame.assign(split="test"), views, mapping, "cv5_row")


def test_replay_control_accepts_new_runtime_but_rejects_changed_scientific_results():
    reference = json.loads(Path("reproducibility/metrics/m1_lowercase_v1.json").read_text(encoding="utf-8"))
    replay = copy.deepcopy(reference)
    replay["runtime_seconds"] += 1
    replay["identity"]["code_commit"] = "another-commit"
    validate_control(replay, reference)
    replay["results"][0]["models"]["A"]["original"]["macro_f1"] += 0.01
    with pytest.raises(ValueError, match="metrics differ"):
        validate_control(replay, reference)
