"""Distinguish paired score evidence from missing measurements."""

from reviewtrust.insight.runtime import choose_runtime, runtime_difference


def test_threshold_and_budget():
    assert choose_runtime(0.5, 0.5, 0.5199, i2_budget_passed=True).selected == "I1"
    assert choose_runtime(0.5, 0.3, 0.52, i2_budget_passed=True).selected == "I2"
    assert choose_runtime(0.5, 0.3, 0.52, i2_budget_passed=False).selected == "I0"
    assert choose_runtime(0.5, 0.3, 0.52, i2_budget_passed=None).selected is None


def test_paired_estimate_and_empty_clusters():
    gold = [frozenset({"BATTERY#POSITIVE"}), frozenset()]
    actual = runtime_difference(gold, [frozenset(), frozenset()], gold, ["a", "b"])
    assert actual["difference"] == actual["lower"] == actual["upper"] == 1
    assert 0 < actual["valid_replicates"] < 2000
