"""Explainability utilities for VietTrust ReviewGuard."""

from reviewtrust.explain.occlusion import (
    EXPLANATION_METHOD,
    MAX_EVALUATED_WORDS,
    OCCLUSION_BATCH_SIZE,
    TOP_K,
    PreparedReview,
    build_masked_examples,
    build_prepared_review,
    explain_word_occlusion,
    explanation_target,
    unavailable_explanation,
)

__all__ = [
    "EXPLANATION_METHOD",
    "MAX_EVALUATED_WORDS",
    "OCCLUSION_BATCH_SIZE",
    "TOP_K",
    "PreparedReview",
    "build_masked_examples",
    "build_prepared_review",
    "explain_word_occlusion",
    "explanation_target",
    "unavailable_explanation",
]
