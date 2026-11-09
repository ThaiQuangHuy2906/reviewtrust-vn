"""Fixed-label metrics for ReviewGuard and the thirty ReviewInsight pairs.

Probability metrics consume the four-class distribution directly. A missing
positive or negative population returns None for undefined ranking metrics.
"""

from collections.abc import Sequence
from numbers import Integral
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    roc_auc_score,
)

from reviewtrust.constants import ASPECTS, LABELS, PAIRS


def _labels(values: Any) -> NDArray[np.int64]:
    array = np.asarray(values)
    if (
        array.ndim != 1
        or array.size == 0
        or array.dtype.kind not in "iu"
        or not np.isin(array, range(4)).all()
    ):
        raise ValueError("Expected a nonempty vector of four-class integer labels.")
    return array.astype(np.int64)


def _predictions(labels: Any, predicted: Any) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    y, p = _labels(labels), _labels(predicted)
    if y.shape != p.shape:
        raise ValueError("Label and prediction shapes disagree.")
    return y, p


def _probabilities(labels: Any, probabilities: Any) -> tuple[NDArray[np.int64], NDArray[np.float64]]:
    y = _labels(labels)
    p = np.asarray(probabilities, dtype=np.float64)
    if (
        p.shape != (len(y), 4)
        or not np.isfinite(p).all()
        or np.any(p < 0)
        or np.any(p > 1)
        or not np.allclose(p.sum(axis=1), 1, rtol=0, atol=1e-8)
    ):
        raise ValueError("Expected one finite four-class probability distribution per label.")
    return y, p


def macro_f1(labels: Any, predicted: Any) -> float:
    """Return the unweighted mean of all four per-class F1 values."""
    y, p = _predictions(labels, predicted)
    return float(f1_score(y, p, labels=[0, 1, 2, 3], average="macro", zero_division=0))


def per_class_report(labels: Any, predicted: Any) -> dict[str, Any]:
    """Report all four supports and the required hard-classification summaries."""
    y, p = _predictions(labels, predicted)
    precision, recall, f1, support = precision_recall_fscore_support(y, p, labels=range(4), zero_division=0)
    return {
        "per_class": {
            name: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i, name in enumerate(LABELS)
        },
        "macro_precision": float(np.mean(precision)),
        "macro_recall": float(np.mean(recall)),
        "macro_f1": float(np.mean(f1)),
        "accuracy": float(accuracy_score(y, p)),
        "weighted_f1": float(f1_score(y, p, labels=range(4), average="weighted", zero_division=0)),
    }


def confusion(labels: Any, predicted: Any, *, normalize: bool = False) -> NDArray[Any]:
    """Return the fixed 4x4 matrix, optionally normalized by gold-class row."""
    y, p = _predictions(labels, predicted)
    return np.asarray(confusion_matrix(y, p, labels=range(4), normalize="true" if normalize else None))


def nll(labels: Any, probabilities: Any) -> float:
    """Calculate multiclass negative log likelihood with the specified clipping."""
    y, p = _probabilities(labels, probabilities)
    return float(-np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).mean())


def brier(labels: Any, probabilities: Any) -> float:
    """Mean sum of the four squared probability errors, without class averaging."""
    y, p = _probabilities(labels, probabilities)
    return float(np.square(p - np.eye(4)[y]).sum(axis=1).mean())


def _ece(confidence: NDArray[np.float64], observed: NDArray[Any]) -> float:
    boundaries = np.arange(16, dtype=np.float64) / 15
    bins = np.minimum(np.searchsorted(boundaries, confidence, side="right") - 1, 14)
    result = 0.0
    for index in range(15):
        selected = bins == index
        if selected.any():
            result += float(selected.mean() * abs(confidence[selected].mean() - observed[selected].mean()))
    return result


def ece15_top(labels: Any, probabilities: Any) -> float:
    """Use top-class confidence, half-open bins and a closed final bin."""
    y, p = _probabilities(labels, probabilities)
    return _ece(p.max(axis=1), p.argmax(axis=1) == y)


def ece15_q(labels: Any, probabilities: Any) -> float:
    """Calibrate q = 1 - p_NO against the collapsed any-spam outcome."""
    y, p = _probabilities(labels, probabilities)
    return _ece(1 - p[:, 0], y > 0)


def binary_brier_any_spam(labels: Any, probabilities: Any) -> float:
    """Calculate binary Brier from the one four-class distribution."""
    y, p = _probabilities(labels, probabilities)
    return float(np.square(1 - p[:, 0] - (y > 0)).mean())


def binary_log_loss_any_spam(labels: Any, probabilities: Any) -> float:
    """Calculate binary log loss after collapsing the four-class distribution."""
    y, p = _probabilities(labels, probabilities)
    q = np.clip(1 - p[:, 0], 1e-12, 1 - 1e-12)
    positive = y > 0
    return float(-(positive * np.log(q) + ~positive * np.log1p(-q)).mean())


def average_precision_any_spam(labels: Any, probabilities: Any) -> float | None:
    """Return AP for any-spam, or None if the population has no positive row."""
    y, p = _probabilities(labels, probabilities)
    return float(average_precision_score(y > 0, 1 - p[:, 0])) if np.any(y > 0) else None


def roc_auc_any_spam(labels: Any, probabilities: Any) -> float | None:
    """Return collapsed ROC-AUC, or None when one binary class is absent."""
    y, p = _probabilities(labels, probabilities)
    return float(roc_auc_score(y > 0, 1 - p[:, 0])) if len(np.unique(y > 0)) == 2 else None


def _pair_matrix(rows: Sequence[set[str] | frozenset[str]]) -> NDArray[np.int64]:
    if not rows:
        raise ValueError("Expected at least one comment's pair set.")
    if any(not isinstance(row, (set, frozenset)) or not row <= set(PAIRS) for row in rows):
        raise ValueError("Unknown aspect-polarity pair or invalid pair set.")
    return np.asarray([[int(pair in row) for pair in PAIRS] for row in rows], dtype=np.int64)


def _pair_scores(gold: Any, predicted: Any, *, aspects: bool = False) -> dict[str, float]:
    y, p = _pair_matrix(gold), _pair_matrix(predicted)
    if y.shape != p.shape:
        raise ValueError("Gold and predicted comment counts disagree.")
    if aspects:
        y = np.asarray(y.reshape(len(y), len(ASPECTS), 3).any(axis=2), dtype=np.int64)
        p = np.asarray(p.reshape(len(p), len(ASPECTS), 3).any(axis=2), dtype=np.int64)
    return {
        average: float(f1_score(y, p, average=average, zero_division=0)) for average in ("micro", "macro")
    }


def pair_micro_f1(gold: Any, predicted: Any) -> float:
    """Score every comment on the thirty fixed aspect-polarity labels."""
    return _pair_scores(gold, predicted)["micro"]


def pair_macro_f1(gold: Any, predicted: Any) -> float:
    """Average F1 over all thirty pairs, including unsupported pairs as zero."""
    return _pair_scores(gold, predicted)["macro"]


def aspect_f1(gold: Any, predicted: Any) -> dict[str, float]:
    """Collapse each aspect's polarities and return ten-aspect micro/macro F1."""
    return _pair_scores(gold, predicted, aspects=True)


def evidence_hit(
    predicted_clause: tuple[int, int],
    gold_spans: Sequence[tuple[int, int, str]],
    pair: str,
    text_length: int,
) -> bool | None:
    """Check ML_SPEC §16.4 overlap for one correctly predicted pair.

    Offsets are half-open raw-text Python code points. For a ``Clause``, pass
    ``(clause.raw_start, clause.raw_end)``. A hit needs overlap at least half
    the shorter item's length, with any valid same-tag gold span. Invalid
    gold offsets are ignored. None excludes a pair without a valid same-tag
    span from evidence-hit support; False is a scored miss. Average non-None
    outcomes over correctly predicted pairs, grouped by clause count (1, 2–3,
    >=4), and report the full-review IB baseline alongside them (§16.5).
    """
    if pair not in PAIRS:
        raise ValueError("Unknown aspect-polarity pair.")
    if isinstance(text_length, bool) or not isinstance(text_length, Integral) or text_length < 0:
        raise ValueError("Expected a nonnegative raw text length in code points.")

    def valid(start: int, end: int) -> bool:
        return (
            not isinstance(start, bool)
            and not isinstance(end, bool)
            and isinstance(start, Integral)
            and isinstance(end, Integral)
            and 0 <= start < end <= text_length
        )

    left, right = predicted_clause
    if not valid(left, right):
        raise ValueError("Predicted clause offsets are outside the raw text.")
    same_tag = []
    for start, end, tag in gold_spans:
        if tag not in PAIRS:
            raise ValueError("Unknown gold aspect-polarity pair.")
        if tag == pair and valid(start, end):
            same_tag.append((start, end))
    if not same_tag:
        return None
    return any(
        2 * max(0, min(right, end) - max(left, start)) >= min(right - left, end - start)
        for start, end in same_tag
    )
