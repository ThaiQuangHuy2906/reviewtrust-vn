"""B01 begins with independently calculated classification and pair metrics."""

import importlib

import numpy as np
import pytest


def metrics():
    return importlib.import_module("reviewtrust.evaluation.metrics")


def test_macro_f1_is_mean_of_four_class_f1_and_not_harmonic_macro_pr():
    module = metrics()
    y = [0, 0, 1, 2, 3]
    prediction = [0, 1, 1, 1, 3]
    # Per-class F1: 2/3, 1/2, 0, 1. Macro-P = 7/12, macro-R = 5/8.
    assert module.macro_f1(y, prediction) == pytest.approx(13 / 24)
    assert module.macro_f1(y, prediction) != pytest.approx(35 / 58)
    report = module.per_class_report(y, prediction)
    assert report["per_class"]["SPAM-2"]["support"] == 1
    assert report["per_class"]["SPAM-2"]["f1"] == 0
    assert module.confusion(y, prediction).tolist() == [
        [1, 1, 0, 0],
        [0, 1, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
    ]
    assert module.macro_f1([0], [0]) == 0.25


def test_nll_brier_and_binary_spam_metrics_have_literal_values():
    module = metrics()
    y = [0, 1]
    probabilities = [[0.5, 0.5, 0, 0], [0, 1, 0, 0]]
    assert module.nll(y, probabilities) == pytest.approx(np.log(2) / 2)
    assert module.brier(y, probabilities) == pytest.approx(0.25)
    assert module.binary_brier_any_spam(y, probabilities) == pytest.approx(0.125)
    assert module.binary_log_loss_any_spam(y, probabilities) == pytest.approx(np.log(2) / 2, abs=1e-10)
    assert module.average_precision_any_spam(y, probabilities) == 1
    assert module.roc_auc_any_spam(y, probabilities) == 1


def test_ece_closes_final_bin_and_uses_half_open_internal_bins():
    module = metrics()
    # q=0.5 lies in bin 7, q=1 lies in bin 14; gaps average to 0.75.
    y = [0, 0]
    probabilities = [[0.5, 0.5, 0, 0], [0, 1, 0, 0]]
    assert module.ece15_q(y, probabilities) == pytest.approx(0.75)
    assert module.ece15_top(y, probabilities) == pytest.approx(0.75)
    y = [0, 1]
    probabilities = [[0.8, 0.2, 0, 0], [1 - 4 / 15, 4 / 15, 0, 0]]
    assert module.ece15_q(y, probabilities) == pytest.approx((0.2 + 11 / 15) / 2)


def test_pair_and_aspect_metrics_keep_all_thirty_labels_and_multiple_polarities():
    module = metrics()
    gold = [frozenset({"BATTERY#POSITIVE", "BATTERY#NEGATIVE"}), frozenset()]
    prediction = [frozenset({"BATTERY#POSITIVE", "PRICE#NEGATIVE"}), frozenset()]
    assert module.pair_micro_f1(gold, prediction) == pytest.approx(0.5)
    assert module.pair_macro_f1(gold, prediction) == pytest.approx(1 / 30)
    assert module.aspect_f1(gold, prediction) == {"micro": pytest.approx(2 / 3), "macro": pytest.approx(0.1)}


@pytest.mark.parametrize(
    "probabilities",
    [
        [[0.4, 0.4, 0.4, 0]],
        [[float("nan"), 0, 0, 1]],
        [[1.1, -0.1, 0, 0]],
        [[1, 0, 0]],
    ],
)
def test_probability_metrics_reject_non_distributions(probabilities):
    with pytest.raises(ValueError):
        metrics().nll([0], probabilities)


def test_metrics_reject_unknown_labels_empty_data_and_unknown_pairs():
    module = metrics()
    with pytest.raises(ValueError):
        module.macro_f1([0, 4], [0, 1])
    with pytest.raises(ValueError):
        module.macro_f1([], [])
    with pytest.raises(ValueError):
        module.pair_micro_f1([{"UNKNOWN#POSITIVE"}], [set()])
