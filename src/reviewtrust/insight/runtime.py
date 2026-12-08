"""ReviewInsight runtime selection on supplied, adjudicated Dev predictions."""

from collections import defaultdict
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from math import isfinite
from typing import Literal

import numpy as np

Candidate = Literal["I0", "I1", "I2"]


@dataclass(frozen=True)
class RuntimeDecision:
    """Record the simple reference and the effect of the budget evidence."""

    simple: Candidate
    selected: Candidate | None
    improvement: float
    reason: str


def choose_runtime(i0: float, i1: float, i2: float, *, i2_budget_passed: bool | None) -> RuntimeDecision:
    """Apply the fixed 0.02 improvement rule with an explicit pending budget."""
    if any(not isfinite(value) or not 0 <= value <= 1 for value in (i0, i1, i2)):
        raise ValueError("F1 values must be finite and in [0, 1].")
    simple: Candidate = "I1" if i1 >= i0 else "I0"
    improvement = i2 - max(i0, i1)
    if improvement < 0.02 - 1e-12:
        return RuntimeDecision(simple, simple, improvement, "BELOW_MARGIN")
    if i2_budget_passed is None:
        return RuntimeDecision(simple, None, improvement, "BUDGET_PENDING")
    if i2_budget_passed:
        return RuntimeDecision(simple, "I2", improvement, "ELIGIBLE")
    return RuntimeDecision(simple, simple, improvement, "BUDGET_FAILED")


def runtime_difference(
    gold: Sequence[frozenset[str]], simple: Sequence[frozenset[str]], i2: Sequence[frozenset[str]],
    clusters: Sequence[Hashable],
) -> dict[str, int | float | None]:
    """Calculate paired percentile intervals using 2,000 product draws."""
    counts: dict[Hashable, np.ndarray] = defaultdict(lambda: np.zeros((2, 2), dtype=np.int64))
    for truth, baseline, neural, cluster in zip(gold, simple, i2, clusters, strict=True):
        for index, prediction in enumerate((baseline, neural)):
            counts[cluster][index] += (2 * len(truth & prediction), len(truth) + len(prediction))
    if not counts:
        raise ValueError("Runtime selection requires adjudicated products.")
    values = np.stack(list(counts.values()))
    rng = np.random.default_rng(2026)
    draws = values[rng.integers(len(values), size=(2000, len(values)))].sum(axis=1)
    valid = draws[(draws[:, :, 1] > 0).all(axis=1)]
    differences = valid[:, 1, 0] / valid[:, 1, 1] - valid[:, 0, 0] / valid[:, 0, 1]
    pooled = values.sum(axis=0)
    return {
        "difference": float(pooled[1, 0] / pooled[1, 1] - pooled[0, 0] / pooled[0, 1])
        if np.all(pooled[:, 1] > 0) else None,
        "lower": float(np.quantile(differences, 0.025)) if len(valid) else None,
        "upper": float(np.quantile(differences, 0.975)) if len(valid) else None,
        "valid_replicates": len(valid), "products": len(values), "reviews": len(gold),
    }
