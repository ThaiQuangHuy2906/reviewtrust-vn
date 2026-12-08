"""Select raw ReviewInsight evidence and measure span overlap."""

from collections.abc import Callable, Sequence

import numpy as np
from numpy.typing import NDArray

from reviewtrust.constants import PAIRS
from reviewtrust.data.visd4sa import AspectComment
from reviewtrust.evaluation.metrics import evidence_hit
from reviewtrust.insight.i1 import threshold_pairs
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.text.clauses import clauses_v1

ClauseScorer = Callable[[Sequence[str]], NDArray[np.float64]]


class UnresolvedEvidenceTie(ValueError):
    """The specification does not select between distinct tied clauses."""


def scored_evidence(
    text: str, review_scores: NDArray[np.float64], threshold: float, score_clauses: ClauseScorer
) -> list[InsightPair]:
    """Keep review scores and choose the highest-scoring clause for each predicted tag."""
    selected = threshold_pairs(review_scores[None, :], threshold)[0]
    clauses = clauses_v1(text)
    if not selected or not clauses:
        return []
    if len(clauses) == 1:
        return [
            InsightPair(pair, float(review_scores[i]), clauses[0].raw_start, clauses[0].raw_end)
            for i, pair in enumerate(PAIRS) if pair in selected
        ]
    scores = score_clauses([clause.text for clause in clauses])
    if scores.shape != (len(clauses), len(PAIRS)):
        raise ValueError("Unexpected clause score shape.")
    threshold_pairs(scores, threshold)
    result = []
    for i, pair in enumerate(PAIRS):
        if pair in selected:
            best = np.flatnonzero(scores[:, i] == scores[:, i].max())
            if len(best) != 1:
                raise UnresolvedEvidenceTie("Equal scores at different raw offsets require a tie rule.")
            clause = clauses[int(best[0])]
            result.append(InsightPair(pair, float(review_scores[i]), clause.raw_start, clause.raw_end))
    return result


def evidence_report(
    comments: Sequence[AspectComment], predictions: Sequence[Sequence[InsightPair]],
) -> dict[str, dict[str, int | float | None]]:
    """Report correctly predicted pair hits by clause count on a supplied split."""
    groups: dict[str, list[bool | None]] = {"1": [], "2-3": [], "4+": []}
    for comment, pairs in zip(comments, predictions, strict=True):
        count = len(clauses_v1(comment.text))
        if not count:
            continue
        group = "1" if count == 1 else "2-3" if count <= 3 else "4+"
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
