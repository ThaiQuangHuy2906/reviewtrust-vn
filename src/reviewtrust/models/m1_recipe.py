"""Closed recipe validation for pickle-free M1 serialization."""

from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfTransformer

from reviewtrust.models.classical import make_classical


def recipe(value: Any) -> Any:
    """Describe all constructor parameters, retaining estimator and callable identity."""
    if value is None or type(value) in (str, bool, int, float):
        return value
    if isinstance(value, (list, tuple)):
        return [recipe(item) for item in value]
    if isinstance(value, dict):
        return {key: recipe(item) for key, item in value.items()}
    if hasattr(value, "get_params"):
        return {"type": f"{type(value).__module__}.{type(value).__qualname__}",
                "params": recipe(value.get_params(deep=False))}
    if callable(value):
        return {"callable": f"{value.__module__}.{value.__qualname__}"}
    raise ValueError("Unsupported M1 recipe parameter type.")


def validate_m1_recipe(model: Any, *, lowercase: bool = False, balanced: bool = False) -> None:
    """Reject incompatible configured or fitted transformations before any output write."""
    try:
        classifier = model.named_steps["classifier"]
        expected = make_classical("M1", C=classifier.C, lowercase=lowercase)
        expected.set_params(classifier__class_weight="balanced" if balanced else None)
        if recipe(model) != recipe(expected):
            raise ValueError("Unsupported M1 recipe (including lowercase policy).")
        if classifier.classes_.tolist() != [0, 1, 2, 3]:
            raise ValueError("M1 requires four fixed classes in canonical order.")
        branches = model.named_steps["features"].named_steps["branches"]
        expected_branches = expected.named_steps["features"].named_steps["branches"]
        fitted = branches.transformers_
        if len(fitted) not in (2, 3) or (len(fitted) == 3 and fitted[2][:2] != ("remainder", "drop")):
            raise ValueError("Unsupported fitted M1 recipe branches.")
        width = 0
        for actual, reference in zip(fitted[:2], expected_branches.transformers, strict=True):
            if recipe(actual) != recipe(reference):
                raise ValueError("Unsupported fitted M1 recipe.")
            vector = actual[1]
            if recipe(vector._tfidf) != recipe(TfidfTransformer(sublinear_tf=True)):
                raise ValueError("Unsupported fitted M1 IDF recipe.")
            vocab = vector.vocabulary_
            if (not vocab or any(type(k) is not str or type(v) not in (int, np.int64, np.int32)
                                 for k, v in vocab.items())
                    or sorted(vocab.values()) != list(range(len(vocab)))):
                raise ValueError("Invalid M1 vocabulary.")
            if (vector.idf_.shape != (len(vocab),) or not np.isfinite(vector.idf_).all()
                    or np.any(vector.idf_ < 1)):
                raise ValueError("Invalid M1 IDF array.")
            width += len(vocab)
        if (classifier.coef_.shape != (4, width) or classifier.intercept_.shape != (4,)
                or not np.isfinite(classifier.coef_).all() or not np.isfinite(classifier.intercept_).all()):
            raise ValueError("Invalid M1 classifier arrays.")
    except (AttributeError, KeyError, TypeError, IndexError) as exc:
        raise ValueError("Unsupported or unfitted M1 recipe.") from exc
