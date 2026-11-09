"""Paired product resampling on synthetic clusters with known metric values."""

import numpy as np
import pytest

from reviewtrust.evaluation import bootstrap
from reviewtrust.evaluation.metrics import macro_f1


def accuracy(y, predicted):
    return float(np.mean(np.asarray(y) == np.asarray(predicted)))


def test_bootstrap_preserves_whole_unequal_clusters_and_pairing_with_seed():
    # Product a: 4 rows, A beats B by 1. Product b: 12 rows, tied.
    # Sampling two entire products yields only deltas 1 (aa), 1/4 (ab), 0 (bb).
    y = np.tile([0, 1, 2, 3], 4)
    prediction_a = y.copy()
    prediction_b = y.copy()
    prediction_b[:4] = (prediction_b[:4] + 1) % 4
    clusters = ["a"] * 4 + ["b"] * 12
    first = bootstrap.paired_cluster_bootstrap(y, prediction_a, prediction_b, clusters, accuracy)
    second = bootstrap.paired_cluster_bootstrap(y, prediction_a, prediction_b, clusters, accuracy)
    assert first == second
    assert first.estimate == 0.25
    assert first.status == "ok"
    assert first.valid_replicates == 2000
    assert set(first.replicates) == {0, 0.25, 1}
    assert (first.ci_lower, first.ci_upper) == (0, 1)
    explicit_seed = bootstrap.paired_cluster_bootstrap(
        y, prediction_a, prediction_b, clusters, accuracy, seed=2026
    )
    other_seed = bootstrap.paired_cluster_bootstrap(y, prediction_a, prediction_b, clusters, accuracy, seed=2027)
    assert first == explicit_seed
    assert first.replicates != other_seed.replicates
    swapped = bootstrap.paired_cluster_bootstrap(y, prediction_b, prediction_a, clusters, accuracy)
    assert swapped.estimate == -0.25
    assert swapped.replicates == tuple(-value for value in first.replicates)
    assert (swapped.ci_lower, swapped.ci_upper) == (-1, 0)
    assert swapped.p_value == first.p_value


def test_missing_gold_class_marks_replicates_and_prevents_inference():
    result = bootstrap.paired_cluster_bootstrap(
        [0, 1, 2, 3], [0, 1, 2, 3], [1, 2, 3, 0], ["a", "b", "c", "d"], accuracy
    )
    assert result.status == "not_estimable"
    assert result.estimate == 1
    assert 0 < result.valid_replicates < 1900
    assert result.valid_replicates == sum(value is not None for value in result.replicates)
    assert None in result.replicates
    assert (result.ci_lower, result.ci_upper, result.p_value) == (None, None, None)


def test_inference_requires_at_least_1900_valid_replicates_even_for_short_custom_run():
    arguments = ([0, 1, 2, 3], [0, 1, 2, 3], [1, 2, 3, 0], ["a"] * 4, accuracy)
    insufficient = bootstrap.paired_cluster_bootstrap(*arguments, n=1899)
    assert insufficient.status == "not_estimable"
    assert insufficient.valid_replicates == 1899
    enough = bootstrap.paired_cluster_bootstrap(*arguments, n=1900)
    assert enough.status == "ok"
    assert (enough.ci_lower, enough.ci_upper, enough.p_value) == (1, 1, 0)


def test_identical_predictions_have_zero_interval_and_p_value_one():
    result = bootstrap.paired_cluster_bootstrap(
        [0, 1, 2, 3], [0, 1, 2, 3], [0, 1, 2, 3], [1] * 4, accuracy
    )
    assert (result.estimate, result.ci_lower, result.ci_upper, result.p_value) == (0, 0, 0, 1)


def test_bootstrap_uses_gold_class_presence_and_actual_fixed_macro_f1():
    result = bootstrap.paired_cluster_bootstrap(
        [0, 1, 2, 3], [0, 0, 0, 0], [0, 1, 2, 3], ["a"] * 4, macro_f1
    )
    # Always-zero F1 = (2/5)/4 = 1/10; the comparator is perfect.
    assert result.status == "ok"
    assert result.valid_replicates == 2000
    assert (result.estimate, result.ci_lower, result.ci_upper) == pytest.approx((-0.9, -0.9, -0.9))
    assert result.p_value == 0


def test_bootstrap_p_value_counts_opposite_side_including_zero_and_skips_marked_replicates():
    replicates = [-0.2, -0.1, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, None]
    assert bootstrap.bootstrap_p_value(replicates, observed=0.3) == pytest.approx(0.4)
    assert bootstrap.bootstrap_p_value([0, 0.1, 0.2, 0.3], observed=0.1) == 0.5
    assert bootstrap.bootstrap_p_value([-0.1, 0, -0.2, -0.3], observed=-0.1) == 0.5
    assert bootstrap.bootstrap_p_value(replicates, observed=0) == 1


@pytest.mark.parametrize(
    ("y", "a", "b", "clusters", "n"),
    [
        ([], [], [], [], 2000),
        ([0], [0, 1], [0], ["a"], 2000),
        ([0], [0], [0], [], 2000),
        ([0], [0], [0], [None], 2000),
        ([0], [0], [0], ["a"], 0),
        ([4], [0], [0], ["a"], 2000),
    ],
)
def test_bootstrap_rejects_invalid_boundaries(y, a, b, clusters, n):
    with pytest.raises(ValueError):
        bootstrap.paired_cluster_bootstrap(y, a, b, clusters, accuracy, n=n)


def test_bootstrap_rejects_nonfinite_metric_output():
    with pytest.raises(ValueError):
        bootstrap.paired_cluster_bootstrap(
            [0, 1, 2, 3], [0] * 4, [0] * 4, ["a"] * 4, lambda y, p: float("nan")
        )
