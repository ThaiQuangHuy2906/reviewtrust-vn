"""Aggregate baseline reporting using the shared B01 metrics."""

from typing import Any

import numpy as np
from sklearn.metrics import precision_recall_fscore_support

from reviewtrust.constants import ASPECTS, PAIRS
from reviewtrust.evaluation.metrics import aspect_f1, pair_macro_f1, pair_micro_f1
from reviewtrust.insight.i1 import pair_matrix


def insight_report(gold: list[frozenset[str]], predicted: list[frozenset[str]]) -> dict[str, Any]:
    """Report fixed pair/aspect supports and polarity-set match on detected aspects."""
    y, p = pair_matrix(gold), pair_matrix(predicted)
    if y.shape != p.shape:
        raise ValueError("Comment counts disagree.")
    aspect_gold, aspect_pred = y.reshape(-1, 10, 3).any(2), p.reshape(-1, 10, 3).any(2)
    precision, recall, f1, supports = precision_recall_fscore_support(
        aspect_gold, aspect_pred, average=None, zero_division=0
    )
    correct_aspects = aspect_gold & aspect_pred
    exact = (y.reshape(-1, 10, 3) == p.reshape(-1, 10, 3)).all(2)
    denominator = int(correct_aspects.sum())
    return {
        "comments": len(gold),
        "pair_micro_f1": pair_micro_f1(gold, predicted),
        "pair_macro_f1": pair_macro_f1(gold, predicted),
        "aspect_f1": aspect_f1(gold, predicted),
        "pair_support": dict(zip(PAIRS, y.sum(0).astype(int).tolist(), strict=True)),
        "per_aspect": {
            name: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(supports[i]),
            }
            for i, name in enumerate(ASPECTS)
        },
        "polarity_set_exact_match": float(exact[correct_aspects].mean()) if denominator else None,
        "correctly_detected_aspects": denominator,
        "pair_micro_f1_without_general": _without_general(y, p),
        "evidence_hit": {"status": "outside_goal1", "reason": "N14 and held-out evidence evaluation"},
        "bootstrap_intervals": {"status": "outside_goal1", "reason": "Test-event uncertainty analysis"},
    }


def _without_general(y: Any, p: Any) -> float:
    from sklearn.metrics import f1_score

    keep = [i for i, pair in enumerate(PAIRS) if not pair.startswith("GENERAL#")]
    return float(f1_score(np.asarray(y)[:, keep], np.asarray(p)[:, keep], average="micro", zero_division=0))
