"""N04 loss choice follows ML_SPEC 7.3 step 4 and the D-102 L1/L2 rule exactly."""

from decimal import Decimal

import numpy as np
import pytest

from reviewtrust.training.selection import LossDecision, LossScores, choose_loss

L0 = LossScores(macro_f1=0.70, spam1_f1=0.50, spam2_f1=0.60)
SD = 0.011  # m = max(0.005, SD) = 0.011


def scores(macro: float, spam1: float = 0.50, spam2: float = 0.60) -> LossScores:
    return LossScores(macro_f1=macro, spam1_f1=spam1, spam2_f1=spam2)


def test_no_candidate_above_margin_keeps_l0():
    decision = choose_loss(L0, {"L1": scores(0.705), "L2": scores(0.69)}, SD)
    assert decision == LossDecision(
        selected="L0", margin=0.011, eligible=("L1", "L2"), qualified=(),
        reasons={"L1": ("BELOW_MARGIN",), "L2": ("BELOW_MARGIN",)},
    )


def test_gain_exactly_equal_to_margin_keeps_l0():
    # 0.711 - 0.700 == 0.011 in decimal arithmetic; the rule requires "more than".
    assert choose_loss(L0, {"L1": scores(0.711), "L2": scores(0.70)}, SD).selected == "L0"


def test_gain_above_margin_replaces_l0():
    decision = choose_loss(L0, {"L1": scores(0.712), "L2": scores(0.70)}, SD)
    assert decision.selected == "L1"
    assert decision.qualified == ("L1",)
    assert decision.reasons == {"L1": ("SELECTED",), "L2": ("BELOW_MARGIN",)}


def test_spam_f1_drop_of_exactly_005_stays_eligible():
    decision = choose_loss(L0, {"L1": scores(0.72, spam1=0.45, spam2=0.55), "L2": scores(0.70)}, SD)
    assert decision.eligible == ("L1", "L2")
    assert decision.selected == "L1"


@pytest.mark.parametrize("spam1,spam2,reasons", [
    (0.4499, 0.60, ("INELIGIBLE_SPAM1",)),
    (0.50, 0.5499, ("INELIGIBLE_SPAM2",)),
    (0.40, 0.40, ("INELIGIBLE_SPAM1", "INELIGIBLE_SPAM2")),
])
def test_spam_f1_drop_above_005_is_ineligible_even_with_high_macro(spam1, spam2, reasons):
    decision = choose_loss(L0, {"L1": scores(0.80, spam1, spam2), "L2": scores(0.715)}, SD)
    assert "L1" not in decision.eligible
    assert decision.reasons["L1"] == reasons
    assert decision.selected == "L2"


@pytest.mark.parametrize("l1,l2,expected", [
    (0.720, 0.731, "L1"),  # L2 ahead by exactly m: not more than m
    (0.720, 0.725, "L1"),  # L2 ahead within m
    (0.725, 0.720, "L1"),  # L1 ahead
    (0.720, 0.732, "L2"),  # L2 ahead by more than m
])
def test_two_qualified_candidates_follow_d102(l1, l2, expected):
    decision = choose_loss(L0, {"L1": scores(l1), "L2": scores(l2)}, SD)
    assert decision.qualified == ("L1", "L2")
    assert decision.selected == expected
    other = "L2" if expected == "L1" else "L1"
    assert decision.reasons == {expected: ("SELECTED",), other: ("QUALIFIED_NOT_SELECTED",)}


def test_only_l2_qualified_selects_l2():
    assert choose_loss(L0, {"L1": scores(0.705), "L2": scores(0.72)}, SD).selected == "L2"


@pytest.mark.parametrize("sd_l0", [0.0, 0.002])
def test_margin_has_a_floor_of_0005(sd_l0):
    assert choose_loss(L0, {"L1": scores(0.705), "L2": scores(0.70)}, sd_l0).selected == "L0"
    decision = choose_loss(L0, {"L1": scores(0.706), "L2": scores(0.70)}, sd_l0)
    assert decision.margin == 0.005
    assert decision.selected == "L1"


def test_d101_values_reproduce_the_d102_threshold():
    l0 = LossScores(macro_f1=0.7483505920681568, spam1_f1=0.5354330708661418, spam2_f1=0.6402978129362494)
    sd = 0.011028473256988577
    keep = choose_loss(l0, {"L1": scores(0.7593, 0.4855, 0.5904), "L2": scores(0.70, 0.60, 0.70)}, sd)
    assert keep.selected == "L0"
    assert keep.eligible == ("L1", "L2")
    replace = choose_loss(l0, {"L1": scores(0.7594, 0.4855, 0.5904), "L2": scores(0.70, 0.60, 0.70)}, sd)
    assert replace.selected == "L1"
    ineligible = choose_loss(l0, {"L1": scores(0.80, 0.4854, 0.70), "L2": scores(0.70, 0.60, 0.70)}, sd)
    assert ineligible.reasons["L1"] == ("INELIGIBLE_SPAM1",)


def test_keep_or_replace_matches_the_literal_best_eligible_rule():
    """D-102 changes only which qualifying loss wins, never whether L0 is replaced."""
    rng = np.random.default_rng(2026)
    for _ in range(3000):
        l0 = scores(*np.round(rng.uniform([0.68, 0.45, 0.55], [0.72, 0.55, 0.65]), 3))
        sd = float(np.round(rng.uniform(0, 0.02), 3))
        candidates = {
            name: scores(*np.round(rng.uniform([0.68, 0.38, 0.48], [0.76, 0.58, 0.68]), 3))
            for name in ("L1", "L2")
        }
        m = max(Decimal("0.005"), Decimal(str(sd)))
        eligible = [
            item for item in candidates.values()
            if Decimal(str(item.spam1_f1)) >= Decimal(str(l0.spam1_f1)) - Decimal("0.05")
            and Decimal(str(item.spam2_f1)) >= Decimal(str(l0.spam2_f1)) - Decimal("0.05")
        ]
        literal_replaces = bool(eligible) and (
            max(Decimal(str(item.macro_f1)) for item in eligible) - Decimal(str(l0.macro_f1)) > m
        )
        assert (choose_loss(l0, candidates, sd).selected != "L0") == literal_replaces


def test_from_report_reads_pooled_macro_and_spam_f1():
    report = {
        "macro_f1": 0.74,
        "per_class": {
            "NO-SPAM": {"f1": 0.9}, "SPAM-1": {"f1": 0.53}, "SPAM-2": {"f1": 0.64}, "SPAM-3": {"f1": 0.88},
        },
    }
    assert LossScores.from_report(report) == LossScores(macro_f1=0.74, spam1_f1=0.53, spam2_f1=0.64)


@pytest.mark.parametrize("candidates", [
    {"L1": scores(0.72)},
    {"L1": scores(0.72), "L2": scores(0.72), "L3": scores(0.72)},
    {"L1": scores(0.72), "L4": scores(0.72)},
])
def test_requires_exactly_the_registered_target_candidates(candidates):
    with pytest.raises(ValueError):
        choose_loss(L0, candidates, SD)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -0.1, 1.1, True, "0.7"])
def test_rejects_invalid_scores(bad):
    with pytest.raises(ValueError):
        choose_loss(L0, {"L1": scores(bad), "L2": scores(0.70)}, SD)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        choose_loss(scores(bad), {"L1": scores(0.72), "L2": scores(0.70)}, SD)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_sd", [float("nan"), float("inf"), -0.001, True, None])
def test_rejects_invalid_sd(bad_sd):
    with pytest.raises(ValueError):
        choose_loss(L0, {"L1": scores(0.72), "L2": scores(0.70)}, bad_sd)  # type: ignore[arg-type]
