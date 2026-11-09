"""Scalar calibration of four-class logits under the registered fit rules."""

from dataclasses import dataclass
from math import exp, isfinite, log
from typing import Any

import numpy as np
from scipy.optimize import minimize_scalar  # type: ignore[import-untyped]
from scipy.special import logsumexp  # type: ignore[import-untyped]

from reviewtrust.evaluation.metrics import _labels

_BOUNDS = (log(0.05), log(20))


@dataclass(frozen=True)
class TemperatureFit:
    """Temperature and NLL of the accepted calibration or T=1 fallback."""

    T: float
    applied: bool
    nll_before: float
    nll_after: float


def fit_temperature(logits: Any, labels: Any) -> TemperatureFit:
    """Fit in log space and return T=1 if any ML_SPEC §8 validity rule fails.

    Inputs must be a nonempty finite N×4 matrix and integer labels 0–3. NLL
    uses log-sum-exp on centered logits, with no probability clipping. This
    function does not load data or grant permission to use a held-out split.
    """
    y = _labels(labels)
    values = np.asarray(logits, dtype=np.float64)
    if values.shape != (len(y), 4) or not np.isfinite(values).all():
        raise ValueError("Expected one finite four-class logit vector per label.")
    # Removing the common row offset avoids subtracting two large log values.
    with np.errstate(over="ignore"):
        centered = values - values.max(axis=1, keepdims=True)

    def objective(t: float) -> float:
        with np.errstate(over="ignore"):
            scaled = centered / exp(t)
            losses = logsumexp(scaled, axis=1) - scaled[np.arange(len(y)), y]
        return float(np.mean(losses))

    before = objective(0.0)
    result = minimize_scalar(objective, bounds=_BOUNDS, method="bounded", options={"xatol": 1e-7})
    t = float(result.x)
    if bool(result.success) and isfinite(t) and _BOUNDS[0] + 1e-4 < t < _BOUNDS[1] - 1e-4:
        after = objective(t)
        if isfinite(after) and after <= before:
            return TemperatureFit(exp(t), True, before, after)
    return TemperatureFit(1.0, False, before, before)
