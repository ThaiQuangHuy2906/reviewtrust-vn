"""Probability validation and user-facing ReviewGuard decision states."""

from collections.abc import Sequence

import numpy as np

from reviewtrust.constants import LABELS

PROBABILITY_TOLERANCE = 1e-6


def check_probability_invariants(probabilities: Sequence[float] | np.ndarray) -> None:
    """Reject an invalid four-class distribution without repairing it."""
    values = np.asarray(probabilities, dtype=np.float64)
    if values.shape != (len(LABELS),):
        raise ValueError("A four-class probability distribution is required.")
    if not np.isfinite(values).all() or np.any(values < 0.0) or np.any(values > 1.0):
        raise ValueError("Probabilities must be finite and in the closed unit interval.")
    if abs(float(values.sum()) - 1.0) > PROBABILITY_TOLERANCE:
        raise ValueError("Probabilities must sum to one.")


def decision_state(probabilities: Sequence[float] | np.ndarray) -> str:
    """Return the PROJECT_SPEC section 6.1 state for unrounded probabilities."""
    check_probability_invariants(probabilities)
    values = np.asarray(probabilities, dtype=np.float64)
    predicted_index = int(np.argmax(values))
    if predicted_index != 0:
        return "SPAM_TOP"
    return "NO_SPAM_TOP" if 1.0 - float(values[0]) <= 0.5 else "MIXED_EVIDENCE"
