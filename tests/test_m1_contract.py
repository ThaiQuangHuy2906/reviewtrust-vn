"""Consumer-level export rejection and exact probability round trips on authored text."""

import numpy as np
import pandas as pd
import pytest

from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1, load_m1


def authored_frame():
    texts = ["pin pin pin tot", "vo vo dep", "giao nhanh nhanh", "abc xyz abc"] * 4
    return pd.DataFrame({"light_text": texts, "segmented_text": texts})


def test_sublinear_mismatch_is_rejected_before_output(tmp_path):
    frame = authored_frame()
    model = make_classical("M1", C=2).set_params(
        features__branches__word__sublinear_tf=False,
        features__branches__char__sublinear_tf=False,
    ).fit(frame, [0, 1, 2, 3] * 4)
    destination = tmp_path / "unsupported"
    with pytest.raises(ValueError, match="recipe"):
        export_m1(model, destination, {"C": 2})
    assert not destination.exists()


@pytest.mark.parametrize("parameter,value", [
    ("features__branches__word__norm", "l1"),
    ("features__branches__char__binary", True),
    ("features__branches__word__smooth_idf", False),
    ("features__branches__word__token_pattern", r"(?u)\b\w\w+\b"),
    ("features__branches__char__analyzer", "char"),
    ("features__branches__word__ngram_range", (1, 1)),
    ("features__branches__word__min_df", 1),
    ("features__branches__word__strip_accents", "unicode"),
    ("features__branches__transformer_weights", {"word": 2, "char": 1}),
    ("features__normalize__norm", "l1"),
    ("classifier__class_weight", "balanced"),
    ("classifier__fit_intercept", False),
    ("classifier__random_state", 13),
    ("classifier__tol", 0.01),
])
def test_unsupported_fitted_recipe_never_creates_output(tmp_path, parameter, value):
    model = make_classical("M1", C=2).set_params(**{parameter: value})
    model.fit(authored_frame(), [0, 1, 2, 3] * 4)
    with pytest.raises(ValueError):
        export_m1(model, tmp_path / "bundle", {})
    assert not (tmp_path / "bundle").exists()


@pytest.mark.parametrize("defect", ["branch_order", "columns", "class_order", "missing_class", "svc", "fitted_only"])
def test_export_checks_structure_and_fitted_state(tmp_path, defect):
    model = make_classical("M2" if defect == "svc" else "M1", C=2)
    branches = model.named_steps["features"].named_steps["branches"]
    if defect == "branch_order":
        branches.transformers.reverse()
    elif defect == "columns":
        branches.transformers = [(n, t, "light_text") for n, t, _ in branches.transformers]
    y = [0, 1, 2, 3] * 4 if defect != "missing_class" else [0, 1] * 8
    model.fit(authored_frame(), y)
    if defect == "class_order":
        model.named_steps["classifier"].classes_ = np.array([1, 0, 2, 3])
    if defect == "fitted_only":
        branches.named_transformers_["word"].sublinear_tf = False
    with pytest.raises(ValueError):
        export_m1(model, tmp_path / "bundle", {})
    assert not (tmp_path / "bundle").exists()


def test_canonical_export_retains_probabilities(tmp_path):
    frame = authored_frame()
    model = make_classical("M1", C=2).fit(frame, [0, 1, 2, 3] * 4)
    export_m1(model, tmp_path / "bundle", {"C": 2})
    np.testing.assert_allclose(load_m1(tmp_path / "bundle").predict_proba(frame),
                               model.predict_proba(frame), rtol=0, atol=1e-12)
