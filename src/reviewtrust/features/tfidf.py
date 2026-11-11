"""Fold-fitted, case-preserving word and character TF-IDF branches."""

from typing import Any

import numpy as np
from scipy.sparse import csr_matrix  # type: ignore[import-untyped]
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, Normalizer, OneHotEncoder


def make_tfidf(*, named_columns: bool = False, lowercase: bool = False) -> Any:
    """Fit registered features, or opt in to the D-78 lowercase experiment."""
    if type(lowercase) is not bool:
        raise ValueError("lowercase must be a boolean.")
    branches = ColumnTransformer(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=2,
                    sublinear_tf=True,
                    lowercase=lowercase,
                    token_pattern=r"(?u)\b\w+\b",
                ),
                "segmented_text" if named_columns else 0,
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    min_df=2,
                    sublinear_tf=True,
                    lowercase=lowercase,
                ),
                "light_text" if named_columns else 1,
            ),
        ],
        sparse_threshold=1.0,
    )
    if not named_columns:
        return Pipeline([("branches", branches), ("l2", Normalizer(norm="l2"))])
    return Pipeline(
        [
            ("branches", branches),
            ("sparse", FunctionTransformer(csr_matrix, accept_sparse=True)),
            ("normalize", Normalizer(norm="l2")),
        ]
    )


def make_context() -> Any:
    """Append deterministic containment and a fitting-partition category vocabulary."""
    return ColumnTransformer(
        [
            ("copy", "passthrough", ["copy_containment"]),
            ("category", OneHotEncoder(handle_unknown="ignore", dtype=np.float64), ["product_category"]),
        ],
        sparse_threshold=1.0,
    )
