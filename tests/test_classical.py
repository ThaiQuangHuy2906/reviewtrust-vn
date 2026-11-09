"""Classical selection, feature boundaries and OOF coverage on synthetic text."""

import importlib

import numpy as np
import pandas as pd
import pytest


def test_handcrafted_columns_have_literal_values_and_reject_empty_text():
    module = importlib.import_module("reviewtrust.features.handcrafted")
    values = module.handcrafted_features("AA!!11", "AA ! ! 11")
    assert len(values) == 12
    assert values == pytest.approx([6, 4, 1, 0, 2, 0, 1, 2, 1, 1 / 3, 0, 0])
    assert module.handcrafted_features("Pin 👩‍💻 tốt", "Pin 👩‍💻 tốt")[3] == 1
    with pytest.raises(ValueError):
        module.handcrafted_features("", "")


def test_tfidf_fits_only_training_vocabulary_and_keeps_case_and_single_tokens():
    module = importlib.import_module("reviewtrust.features.tfidf")
    fit = pd.DataFrame({"light_text": ["Pin A", "Pin A"], "segmented_text": ["Pin A", "Pin A"]})
    score = pd.DataFrame({"light_text": ["ScoringOnly Ω"], "segmented_text": ["ScoringOnly Ω"]})
    transformer = module.make_tfidf(named_columns=True)
    matrix = transformer.fit_transform(fit)
    word = transformer.named_steps["branches"].named_transformers_["word"]
    assert set(word.vocabulary_) == {"Pin", "A", "Pin A"}
    assert "ScoringOnly" not in word.vocabulary_
    assert np.linalg.norm(matrix.toarray(), axis=1) == pytest.approx([1, 1])
    assert transformer.transform(score).shape[1] == matrix.shape[1]


def test_tfidf_array_and_named_dataframe_share_the_registered_representation():
    module = importlib.import_module("reviewtrust.features.tfidf")
    segmented = ["Pin_tot A", "Pin_tot A", "Man_hinh B", "Man_hinh B"]
    light = ["Pin tot A", "Pin tot A", "Man hinh B", "Man hinh B"]
    frame = pd.DataFrame({"unrelated": [10, 20, 30, 40], "light_text": light, "segmented_text": segmented})
    array_model = module.make_tfidf()
    frame_model = module.make_tfidf(named_columns=True)
    array_values = array_model.fit_transform(np.column_stack([segmented, light]))
    frame_values = frame_model.fit_transform(frame)
    np.testing.assert_allclose(frame_values.toarray(), array_values.toarray())
    assert frame_values.format == "csr"
    for name in ("word", "char"):
        array_branch = array_model.named_steps["branches"].named_transformers_[name]
        frame_branch = frame_model.named_steps["branches"].named_transformers_[name]
        assert array_branch.vocabulary_ == frame_branch.vocabulary_
        np.testing.assert_array_equal(array_branch.idf_, frame_branch.idf_)
    score = pd.DataFrame({"light_text": ["Unknown Pin tot"], "segmented_text": ["Unknown Pin_tot"]})
    np.testing.assert_allclose(
        frame_model.transform(score).toarray(),
        array_model.transform(score[["segmented_text", "light_text"]].to_numpy()).toarray(),
    )


def test_classical_selection_uses_pooled_scores_and_fixed_ties():
    selection = importlib.import_module("reviewtrust.training.selection")
    assert selection.choose_C({0.5: 0.7, 1.0: 0.7, 2.0: 0.6}) == 0.5
    assert selection.best_classical({"M2": 0.7, "M1w": 0.7, "M1": 0.6}) == "M1w"
    with pytest.raises(ValueError):
        selection.choose_C({0.5: float("nan")})


def test_oof_has_one_prediction_per_official_row_and_svc_has_no_probabilities(monkeypatch):
    module = importlib.import_module("reviewtrust.training.cv")
    frame = pd.DataFrame(
        {
            "row_id": [f"train:{i}" for i in range(20)],
            "split": ["train"] * 20,
            "label": list(range(4)) * 5,
            "light_text": [f"class{label} common text" for label in list(range(4)) * 5],
            "segmented_text": [f"class{label} common text" for label in list(range(4)) * 5],
            "product_category": ["synthetic"] * 20,
            "copy_containment": [0.0] * 20,
        }
    )
    manifest = {f"train:{i}": i // 4 for i in range(20)}
    monkeypatch.setattr(module, "load_manifest", lambda *args, **kwargs: manifest)
    result = module.run_classical_cv("M2", 1.0, "cv5_row", frame)
    assert result.row_ids == tuple(frame["row_id"])
    assert result.oof_labels.shape == (20,)
    assert result.oof_probabilities is None
    assert len(result.fold_scores) == 5
    assert result.pooled["macro_f1"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        module.run_classical_cv("M2", 1.0, "cv5_row", frame.iloc[:-1])


def test_unknown_category_does_not_expand_context_vocabulary():
    module = importlib.import_module("reviewtrust.models.classical")
    fit = pd.DataFrame(
        {
            "light_text": ["Pin tốt"] * 8,
            "segmented_text": ["Pin tốt"] * 8,
            "copy_containment": [0.2] * 8,
            "product_category": ["phone"] * 8,
        }
    )
    model = module.make_classical("M1c", C=1.0)
    model.fit(fit, [0, 1, 2, 3] * 2)
    score = fit.iloc[:1].assign(product_category="unknown")
    assert model.predict_proba(score).shape == (1, 4)
    context = model.named_steps["features"].transformer_list[1][1]
    assert context.named_transformers_["category"].categories_[0].tolist() == ["phone"]


def test_unique_word_ratio_uses_text_before_segmentation():
    module = importlib.import_module("reviewtrust.features.handcrafted")
    result = module.handcrafted_features("điện thoại điện", "điện_thoại điện")
    assert result[1] == 2
    assert result[2] == pytest.approx(2 / 3)
