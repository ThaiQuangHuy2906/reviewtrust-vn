"""Select raw ReviewInsight evidence and measure span overlap."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from reviewtrust.constants import PAIRS
from reviewtrust.data.visd4sa import AspectComment
from reviewtrust.evaluation.metrics import evidence_hit
from reviewtrust.insight.i1 import threshold_pairs
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.text.clauses import clauses_v1

ClauseScorer = Callable[[Sequence[str]], ArrayLike]


@dataclass
class EvidenceTies:
    """Aggregate exact maximum ties across predicted review-label pairs."""

    reviews: int = 0
    pairs: int = 0


def scored_evidence(
    text: str, review_scores: NDArray[np.float64], threshold: float, score_clauses: ClauseScorer,
    *, ties: EvidenceTies | None = None,
) -> list[InsightPair]:
    """Choose the first maximum raw clause score and retain the review probability."""
    selected = threshold_pairs(review_scores[None, :], threshold)[0]
    if not selected or not text:
        return []
    clauses = clauses_v1(text)
    if len(clauses) <= 1:
        start, end = (clauses[0].raw_start, clauses[0].raw_end) if clauses else (0, len(text))
        return [
            InsightPair(pair, float(review_scores[i]), start, end)
            for i, pair in enumerate(PAIRS) if pair in selected
        ]
    positions = {content: i for i, content in enumerate(dict.fromkeys(clause.text for clause in clauses))}
    unique_scores = np.asarray(score_clauses(list(positions)))
    if unique_scores.shape != (len(positions), len(PAIRS)) or not np.isfinite(unique_scores).all():
        raise ValueError("Invalid raw clause scores.")
    scores = unique_scores[[positions[clause.text] for clause in clauses]]
    result = []
    tied = 0
    for i, pair in enumerate(PAIRS):
        if pair in selected:
            best = np.flatnonzero(scores[:, i] == scores[:, i].max())
            tied += len(best) > 1
            clause = clauses[int(best[0])]
            result.append(InsightPair(pair, float(review_scores[i]), clause.raw_start, clause.raw_end))
    if ties is not None:
        ties.reviews += tied > 0
        ties.pairs += tied
    return result


def evidence_report(
    comments: Sequence[AspectComment], predictions: Sequence[Sequence[InsightPair]],
) -> dict[str, dict[str, int | float | None]]:
    """Report correctly predicted pair hits by clause count on a supplied split."""
    groups: dict[str, list[bool | None]] = {"0": [], "1": [], "2-3": [], "4+": []}
    for comment, pairs in zip(comments, predictions, strict=True):
        count = len(clauses_v1(comment.text))
        group = str(count) if count <= 1 else "2-3" if count <= 3 else "4+"
        spans = [(span.start, span.end, span.tag) for span in comment.spans if span.valid]
        for pair in pairs:
            if pair.pair in comment.pairs:
                groups[group].append(
                    evidence_hit((pair.raw_start, pair.raw_end), spans, pair.pair, len(comment.text))
                )
    result: dict[str, dict[str, int | float | None]] = {}
    for group, outcomes in groups.items():
        hits = outcomes.count(True)
        excluded = outcomes.count(None)
        support = len(outcomes) - excluded
        result[group] = {
            "hits": hits, "support": support, "excluded": excluded,
            "hit_rate": hits / support if support else None,
        }
    return result
