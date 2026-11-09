"""Synthetic checks for the registered scalar-temperature validity rules."""

from types import SimpleNamespace

import numpy as np
import pytest

from reviewtrust.evaluation import calibration


def test_temperature_finds_known_interior_optimum_with_large_logit_offset():
    # The identical logits give p0=3/4 at T=1; gold p0=3/5.
    # The optimum has exp(log(9)/T)=9/2, independently of other labels' mix.
    logits = np.tile([np.log(9), 0, 0, 0], (10, 1)) + 10_000
    labels = [0, 0, 0, 0, 0, 0, 1, 1, 2, 3]
    fit = calibration.fit_temperature(logits, labels)
    assert fit.applied
    assert fit.T == pytest.approx(np.log(9) / np.log(4.5), abs=2e-6)
    assert fit.nll_before == pytest.approx(-0.6 * np.log(0.75) - 0.4 * np.log(1 / 12))
    assert fit.nll_after == pytest.approx(-0.6 * np.log(0.6) - 0.4 * np.log(2 / 15))
    assert fit.nll_after < fit.nll_before


@pytest.mark.parametrize("label", [0, 1])
def test_temperature_boundary_optima_fall_back_to_unscaled_logits(label):
    fit = calibration.fit_temperature([[20, 0, 0, 0]] * 4, [label] * 4)
    assert fit.T == 1
    assert not fit.applied
    assert fit.nll_after == fit.nll_before


@pytest.mark.parametrize(
    ("t", "success"),
    [(np.log(0.05) + 0.00005, True), (np.log(20) - 0.00005, True), (0.1, False), (np.nan, True)],
)
def test_invalid_optimizer_result_falls_back_without_changing_reported_nll(monkeypatch, t, success):
    # Replace only the optimizer boundary to exercise failure and near-bound fits.
    monkeypatch.setattr(
        calibration, "minimize_scalar", lambda *args, **kwargs: SimpleNamespace(x=t, success=success)
    )
    fit = calibration.fit_temperature([[2, 0, 0, 0]], [0])
    assert fit.T == 1
    assert not fit.applied
    assert fit.nll_after == fit.nll_before


def test_successful_optimizer_result_with_worse_nll_is_rejected(monkeypatch):
    monkeypatch.setattr(
        calibration, "minimize_scalar", lambda *args, **kwargs: SimpleNamespace(x=np.log(10), success=True)
    )
    fit = calibration.fit_temperature([[5, 0, 0, 0]], [0])
    assert fit.T == 1
    assert not fit.applied
    assert fit.nll_after == fit.nll_before


@pytest.mark.parametrize(
    ("logits", "labels"),
    [
        ([], []),
        ([[1, 0, 0]], [0]),
        ([[1, 0, 0, 0]], [0, 1]),
        ([[1, 0, np.nan, 0]], [0]),
        ([[1, 0, 0, np.inf]], [0]),
        ([[1, 0, 0, 0]], [4]),
        ([[1, 0, 0, 0]], [0.0]),
    ],
)
def test_temperature_rejects_invalid_four_class_inputs(logits, labels):
    with pytest.raises(ValueError):
        calibration.fit_temperature(logits, labels)
