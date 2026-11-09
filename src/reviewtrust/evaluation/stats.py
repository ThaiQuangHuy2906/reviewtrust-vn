"""Wilson recall intervals and Holm adjustment of registered hypotheses."""

from collections.abc import Sequence
from math import isfinite, sqrt
from numbers import Integral
from statistics import NormalDist


def wilson_interval(k: int, n: int) -> tuple[float, float]:
    """Return a Wilson 95% interval; an absent support has no interval.

    Both counts must be integers, with n > 0 and 0 <= k <= n. In particular,
    zero or full successes retain uncertainty rather than a zero-width range.
    """
    if (
        isinstance(k, bool)
        or isinstance(n, bool)
        or not isinstance(k, Integral)
        or not isinstance(n, Integral)
        or not 0 <= k <= n
        or n <= 0
    ):
        raise ValueError("Expected integer successes and positive support with 0 <= k <= n.")
    z = NormalDist().inv_cdf(0.975)
    p = k / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    radius = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return (
        0.0 if k == 0 else max(0.0, center - radius),
        1.0 if k == n else min(1.0, center + radius),
    )


def holm(pvalues: Sequence[float]) -> list[float]:
    """Return Holm–Bonferroni adjusted p-values in the original input order.

    Supply the complete registered hypothesis family together (C1 and C2 in
    ML_SPEC §12.1). Compare each returned adjusted value with alpha = 0.05.
    """
    values = [float(value) for value in pvalues]
    if any(not isfinite(value) or not 0 <= value <= 1 for value in values):
        raise ValueError("Expected finite p-values between zero and one.")
    adjusted = [0.0] * len(values)
    previous = 0.0
    for rank, index in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        previous = max(previous, min(1.0, (len(values) - rank) * values[index]))
        adjusted[index] = previous
    return adjusted
