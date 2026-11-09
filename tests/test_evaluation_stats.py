"""Independent numerical examples for registered uncertainty summaries."""

import pytest

from reviewtrust.evaluation import stats


def test_wilson_interval_keeps_nonzero_uncertainty_at_zero_and_full_success():
    assert stats.wilson_interval(0, 10) == pytest.approx((0, 0.2775327998628892))
    assert stats.wilson_interval(10, 10) == pytest.approx((0.7224672001371108, 1))
    assert stats.wilson_interval(5, 10) == pytest.approx((0.236593090512564, 0.763406909487436))


@pytest.mark.parametrize(("k", "n"), [(0, 0), (-1, 10), (11, 10), (1.5, 10), (1, True)])
def test_wilson_rejects_invalid_counts_instead_of_reporting_an_interval(k, n):
    with pytest.raises(ValueError):
        stats.wilson_interval(k, n)


def test_holm_adjustment_is_monotone_in_rank_and_restores_hypothesis_order():
    # Ordered raw p: .001, .01, .04, .2, multiplied by 4, 3, 2, 1.
    assert stats.holm([0.04, 0.001, 0.01, 0.2]) == pytest.approx([0.08, 0.004, 0.03, 0.2])
    assert stats.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert stats.holm([0.5, 0.5, 0.9]) == [1, 1, 1]
    assert stats.holm([]) == []


@pytest.mark.parametrize("pvalues", [[-0.1], [1.1], [float("nan")], [float("inf")]])
def test_holm_rejects_non_probability_values(pvalues):
    with pytest.raises(ValueError):
        stats.holm(pvalues)
