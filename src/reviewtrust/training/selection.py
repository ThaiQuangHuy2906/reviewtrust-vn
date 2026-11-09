"""Pure deterministic classical selectors, using pooled OOF macro-F1 only."""

from collections.abc import Mapping
from math import isfinite

CLASSICAL_TIE_ORDER = ("M1", "M1w", "M2", "M2w", "M3")


def choose_C(scores: Mapping[float, float]) -> float:
    """Select the highest pooled score, resolving ties toward the smaller C."""
    if not scores or any(key not in (0.5, 1, 2) or not isfinite(value) for key, value in scores.items()):
        raise ValueError("Expected registered C values and finite pooled scores.")
    return float(min(scores, key=lambda key: (-scores[key], key)))


def best_classical(scores: Mapping[str, float]) -> str:
    """Select among the five registered candidates in the fixed tie order."""
    if not scores or any(key not in CLASSICAL_TIE_ORDER or not isfinite(value) for key, value in scores.items()):
        raise ValueError("Expected classical candidate pooled scores.")
    return min(scores, key=lambda key: (-scores[key], CLASSICAL_TIE_ORDER.index(key)))
