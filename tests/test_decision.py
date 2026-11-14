"""Decision fixtures from SYSTEM_SPEC section 4."""

import numpy as np
import pytest

from reviewtrust.aggregation.decision import check_probability_invariants, decision_state


@pytest.mark.parametrize(
    ("probabilities", "state"),
    [
        ([0.60, 0.10, 0.15, 0.15], "NO_SPAM_TOP"),
        ([0.50, 0.20, 0.20, 0.10], "NO_SPAM_TOP"),
        ([0.40, 0.25, 0.20, 0.15], "MIXED_EVIDENCE"),
        ([0.25, 0.25, 0.25, 0.25], "MIXED_EVIDENCE"),
        ([0.18, 0.08, 0.61, 0.13], "SPAM_TOP"),
        ([0.30, 0.30, 0.20, 0.20], "MIXED_EVIDENCE"),
    ],
)
def test_decision_state_acceptance_fixtures(probabilities, state):
    assert decision_state(probabilities) == state


@pytest.mark.parametrize(
    "probabilities",
    [
        [0.5, 0.5, 0.0],
        [0.5, 0.5, 0.0, 0.0, 0.0],
        [np.nan, 0.5, 0.25, 0.25],
        [np.inf, 0.0, 0.0, 0.0],
        [-0.1, 0.4, 0.4, 0.3],
        [1.1, 0.0, 0.0, -0.1],
        [0.4, 0.2, 0.2, 0.199],
    ],
)
def test_probability_invariants_reject_invalid_distributions(probabilities):
    with pytest.raises(ValueError):
        check_probability_invariants(probabilities)


def test_probability_sum_tolerance_boundary():
    check_probability_invariants([0.4, 0.2, 0.2, 0.2000009])
    with pytest.raises(ValueError):
        check_probability_invariants([0.4, 0.2, 0.2, 0.200002])
