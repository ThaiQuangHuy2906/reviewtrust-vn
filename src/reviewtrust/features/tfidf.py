"""The two fixed TF-IDF branches of ML_SPEC section 4.1."""

from typing import Any

from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import Normalizer


def make_tfidf() -> Any:
    """Consume columns [segmented, light] and fit vocabularies only in fit()."""
    branches = ColumnTransformer(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=2,
                    sublinear_tf=True,
                    lowercase=False,
                    token_pattern=r"(?u)\b\w+\b",
                ),
                0,
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True, lowercase=False
                ),
                1,
            ),
        ],
        sparse_threshold=1.0,
    )
    return Pipeline([("branches", branches), ("l2", Normalizer(norm="l2"))])
