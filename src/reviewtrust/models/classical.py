"""Registered M0--M3 and M1c estimators; no held-out fitting or calibration."""

from typing import Any

from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import LinearSVC

from reviewtrust.features.handcrafted import transform_handcrafted
from reviewtrust.features.tfidf import make_context, make_tfidf

CLASSICAL_MODELS = ("M0", "M1", "M1w", "M2", "M2w", "M3", "M1c")


def make_classical(model_id: str, C: float | None = None, *, lowercase: bool = False) -> Any:
    """Build a fresh sklearn pipeline with the registered hyperparameters."""
    if model_id not in CLASSICAL_MODELS:
        raise ValueError("Unknown classical model.")
    if type(lowercase) is not bool or (lowercase and model_id != "M1"):
        raise ValueError("The lowercase experiment is available only for M1.")
    if model_id in ("M0", "M3") and C is not None:
        raise ValueError("This model has no C hyperparameter.")
    if model_id == "M0":
        return Pipeline([("classifier", DummyClassifier(strategy="prior"))])
    if model_id == "M3":
        from lightgbm import LGBMClassifier

        return Pipeline(
            [
                ("features", FunctionTransformer(transform_handcrafted, validate=False)),
                (
                    "classifier",
                    LGBMClassifier(
                        objective="multiclass",
                        n_estimators=300,
                        learning_rate=0.05,
                        num_leaves=31,
                        min_child_samples=20,
                        reg_lambda=1.0,
                        random_state=42,
                        n_jobs=2,
                        verbosity=-1,
                    ),
                ),
            ]
        )
    value = 1.0 if C is None else C
    if type(value) not in (float, int) or value not in (0.5, 1, 2):
        raise ValueError("C must be one of the registered values.")
    features = (
        FeatureUnion([("text", make_tfidf(named_columns=True)), ("context", make_context())])
        if model_id == "M1c"
        else make_tfidf(named_columns=True, lowercase=lowercase)
    )
    balanced = "balanced" if model_id.endswith("w") else None
    classifier = (
        LinearSVC(C=value, max_iter=5000, class_weight=balanced, random_state=42)
        if model_id.startswith("M2")
        else LogisticRegression(
            C=value, solver="lbfgs", max_iter=2000, class_weight=balanced, random_state=42
        )
    )
    return Pipeline([("features", features), ("classifier", classifier)])
