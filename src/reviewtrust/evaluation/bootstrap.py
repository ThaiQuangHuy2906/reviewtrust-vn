"""Registered paired product-cluster bootstrap for four-class comparisons."""

from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass
from math import isfinite
from numbers import Integral, Real
from typing import Any, Literal

import numpy as np

from reviewtrust.evaluation.metrics import _labels

_MIN_VALID = 1900


@dataclass(frozen=True)
class BootstrapResult:
    """A-minus-B estimate; None marks replicates missing a gold class."""

    estimate: float
    ci_lower: float | None
    ci_upper: float | None
    p_value: float | None
    replicates: tuple[float | None, ...]
    valid_replicates: int
    status: Literal["ok", "not_estimable"]


def bootstrap_p_value(replicates: Sequence[float | None], observed: float) -> float:
    """Return a two-sided opposite-tail bootstrap p-value, capped at one.

    None entries mark missing-class replicates and do not enter the denominator.
    Zero differences count in either tail, conservatively; observed zero gives
    p=1. This helper does not apply the minimum-valid-replicate reporting gate.
    """
    values = np.asarray([value for value in replicates if value is not None], dtype=np.float64)
    if not isfinite(observed) or values.size == 0 or not np.isfinite(values).all():
        raise ValueError("Expected a finite observed difference and finite valid replicates.")
    if observed == 0:
        return 1.0
    opposite = values <= 0 if observed > 0 else values >= 0
    return min(1.0, 2 * float(opposite.mean()))


def paired_cluster_bootstrap(
    y: Any,
    pred_a: Any,
    pred_b: Any,
    clusters: Any,
    metric: Callable[[Any, Any], float],
    n: int = 2000,
    seed: int = 2026,
) -> BootstrapResult:
    """Resample products with replacement for both models and estimate A−B.

    Each draw includes every row of every sampled cluster, including repeated
    clusters. Input order determines the stable cluster order. The metric sees
    gold labels 0–3 and the corresponding prediction rows (a vector or matrix).
    Missing-class draws are retained as None. Fewer than 1,900 valid draws
    produce ``not_estimable`` with no interval or p-value, also for custom n.
    Otherwise the result uses a percentile 95% interval and the registered
    two-sided p-value. All fields are compatible with dataclasses.asdict/JSON.
    """
    labels = _labels(y)
    a, b = np.asarray(pred_a), np.asarray(pred_b)
    cluster_values = np.asarray(clusters, dtype=object)
    if (
        a.ndim not in (1, 2)
        or b.ndim not in (1, 2)
        or a.shape[0] != len(labels)
        or b.shape[0] != len(labels)
        or cluster_values.shape != labels.shape
    ):
        raise ValueError("Labels, predictions and product clusters must align row for row.")
    if (
        isinstance(n, bool)
        or not isinstance(n, Integral)
        or n <= 0
        or isinstance(seed, bool)
        or not isinstance(seed, Integral)
        or seed < 0
    ):
        raise ValueError("Expected a positive integer replicate count and nonnegative integer seed.")
    members: dict[Hashable, list[int]] = {}
    for index, cluster in enumerate(cluster_values):
        if (
            cluster is None
            or not isinstance(cluster, Hashable)
            or isinstance(cluster, Real) and not isfinite(float(cluster))
        ):
            raise ValueError("Expected nonmissing hashable product clusters.")
        members.setdefault(cluster, []).append(index)
    groups = [np.asarray(indices, dtype=np.int64) for indices in members.values()]

    def difference(indices: Any) -> float:
        score_a = float(metric(labels[indices], a[indices]))
        score_b = float(metric(labels[indices], b[indices]))
        delta = score_a - score_b
        if not isfinite(score_a) or not isfinite(score_b) or not isfinite(delta):
            raise ValueError("Bootstrap metric must return finite scalar scores.")
        return delta

    estimate = difference(np.arange(len(labels)))
    generator = np.random.default_rng(int(seed))
    replicates: list[float | None] = []
    for _ in range(int(n)):
        draw = generator.integers(0, len(groups), size=len(groups))
        indices = np.concatenate([groups[int(index)] for index in draw])
        replicates.append(difference(indices) if np.unique(labels[indices]).size == 4 else None)
    valid = [value for value in replicates if value is not None]
    if len(valid) < _MIN_VALID:
        return BootstrapResult(estimate, None, None, None, tuple(replicates), len(valid), "not_estimable")
    lower, upper = np.quantile(valid, [0.025, 0.975], method="linear")
    return BootstrapResult(
        estimate,
        float(lower),
        float(upper),
        bootstrap_p_value(valid, estimate),
        tuple(replicates),
        len(valid),
        "ok",
    )
