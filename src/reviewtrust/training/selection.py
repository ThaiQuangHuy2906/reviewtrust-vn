"""Pure deterministic selectors, using pooled OOF scores only."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from math import isfinite
from typing import Any

CLASSICAL_TIE_ORDER = ("M1", "M1w", "M2", "M2w", "M3")
LOSS_CANDIDATES = ("L1", "L2")
SPAM_F1_TOLERANCE = Decimal("0.05")
MIN_LOSS_MARGIN = Decimal("0.005")


def choose_C(scores: Mapping[float, float]) -> float:
    """Select the highest pooled score, resolving ties toward the smaller C."""
    if not scores or any(key not in (0.5, 1, 2) or not isfinite(value) for key, value in scores.items()):
        raise ValueError("Expected registered C values and finite pooled scores.")
    return float(min(scores, key=lambda key: (-scores[key], key)))


def best_classical(scores: Mapping[str, float]) -> str:
    """Select among the five registered candidates in the fixed tie order."""
    if not scores or any(key not in CLASSICAL_TIE_ORDER or not isfinite(value) for key, value in scores.items()):
        raise ValueError("Expected classical candidate pooled scores.")
    return min(scores, key=lambda key: (-scores[key], CLASSICAL_TIE_ORDER.index(key)))


@dataclass(frozen=True)
class LossScores:
    """Seed-42 pooled OOF scores that ML_SPEC 7.3 step 4 compares."""

    macro_f1: float
    spam1_f1: float
    spam2_f1: float

    @classmethod
    def from_report(cls, report: Mapping[str, Any]) -> "LossScores":
        """Read macro-F1 and the SPAM-1/SPAM-2 F1 of one pooled per-class report."""
        per_class = report["per_class"]
        return cls(
            macro_f1=report["macro_f1"],
            spam1_f1=per_class["SPAM-1"]["f1"],
            spam2_f1=per_class["SPAM-2"]["f1"],
        )


@dataclass(frozen=True)
class LossDecision:
    """The N04 outcome with a machine-readable reason for each candidate."""

    selected: str
    margin: float
    eligible: tuple[str, ...]
    qualified: tuple[str, ...]
    reasons: dict[str, tuple[str, ...]]


def _exact(value: object, *, unit_interval: bool) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError("Loss selection requires finite numeric scores.")
    if value < 0 or (unit_interval and value > 1):
        raise ValueError("Loss selection scores must be in [0, 1] and SD_L0 must be nonnegative.")
    # Decimal(str()) keeps the stated boundaries exact, as choose_backbone does.
    return Decimal(str(value))


def _scores(item: LossScores) -> tuple[Decimal, Decimal, Decimal]:
    return (
        _exact(item.macro_f1, unit_interval=True),
        _exact(item.spam1_f1, unit_interval=True),
        _exact(item.spam2_f1, unit_interval=True),
    )


def choose_loss(l0: LossScores, candidates: Mapping[str, LossScores], sd_l0: float) -> LossDecision:
    """Apply ML_SPEC 7.3 step 4 with the D-102 rule for two qualifying losses.

    A candidate is eligible if its SPAM-1 and SPAM-2 F1 are each at most 0.05
    below L0. It qualifies if its macro-F1 exceeds L0 by more than
    ``m = max(0.005, SD_L0)``. With two qualifying candidates, L2 wins only if
    it exceeds L1 by more than ``m``; otherwise L1 wins.
    """
    if set(candidates) != set(LOSS_CANDIDATES):
        raise ValueError("The N04 loss study requires exactly the registered L1 and L2 candidates.")
    margin = max(MIN_LOSS_MARGIN, _exact(sd_l0, unit_interval=False))
    base_macro, base_spam1, base_spam2 = _scores(l0)
    values = {name: _scores(candidates[name]) for name in LOSS_CANDIDATES}
    reasons: dict[str, tuple[str, ...]] = {}
    eligible: list[str] = []
    qualified: list[str] = []
    for name in LOSS_CANDIDATES:
        macro, spam1, spam2 = values[name]
        failures = tuple(
            code for code, value, base in (
                ("INELIGIBLE_SPAM1", spam1, base_spam1), ("INELIGIBLE_SPAM2", spam2, base_spam2),
            ) if value < base - SPAM_F1_TOLERANCE
        )
        if failures:
            reasons[name] = failures
            continue
        eligible.append(name)
        if macro - base_macro > margin:
            qualified.append(name)
        else:
            reasons[name] = ("BELOW_MARGIN",)
    if not qualified:
        selected = "L0"
    elif len(qualified) == 1:
        selected = qualified[0]
    else:
        selected = "L2" if values["L2"][0] - values["L1"][0] > margin else "L1"
    for name in qualified:
        reasons[name] = ("SELECTED",) if name == selected else ("QUALIFIED_NOT_SELECTED",)
    return LossDecision(
        selected=selected,
        margin=float(margin),
        eligible=tuple(eligible),
        qualified=tuple(qualified),
        reasons={name: reasons[name] for name in LOSS_CANDIDATES},
    )
