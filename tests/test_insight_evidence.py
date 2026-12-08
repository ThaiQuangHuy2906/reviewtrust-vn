"""Keep clause evidence offsets and review-level scores distinct."""

import numpy as np
import pytest

from reviewtrust.constants import PAIRS
from reviewtrust.data.visd4sa import AspectComment, Span
from reviewtrust.insight.evidence import UnresolvedEvidenceTie, evidence_report, scored_evidence
from reviewtrust.insight.lexicon import InsightPair, apply_ib


def test_rank_clauses_with_raw_offsets_and_the_original_review_score():
    raw = "Pin tốt &amp; bền.\nNhưng màn hình mờ."
    battery = PAIRS.index("BATTERY#POSITIVE")
    screen = PAIRS.index("SCREEN#NEGATIVE")
    review = np.zeros(len(PAIRS))
    review[[battery, screen]] = [0.71, 0.72]
    clause = np.zeros((2, len(PAIRS)))
    clause[0, battery] = clause[1, screen] = 0.85
    result = scored_evidence(raw, review, 0.5, lambda _: clause)
    assert {pair.pair: (raw[pair.raw_start:pair.raw_end], pair.score) for pair in result} == {
        "BATTERY#POSITIVE": ("Pin tốt &amp; bền.", 0.71),
        "SCREEN#NEGATIVE": ("Nhưng màn hình mờ.", 0.72),
    }


def test_excludes_invalid_same_tag_spans_and_accepts_half_overlap():
    raw = "Pin tốt."
    pair = "BATTERY#POSITIVE"
    gold = AspectComment(raw, frozenset({pair}), [Span(2, 6, pair, True)], 0)
    invalid = AspectComment(raw, frozenset({pair}), [Span(-1, 2, pair, False)], 1)
    predictions = [[InsightPair(pair, 0.9, 0, 4)]] * 2
    result = evidence_report([gold, invalid], predictions)
    assert result["1"] == {"hits": 1, "support": 1, "excluded": 1, "hit_rate": 1}
    assert apply_ib(raw)[0].raw_end == len(raw)


def test_distinct_tied_clauses_require_a_rule():
    scores = np.zeros(len(PAIRS))
    scores[0] = 0.9
    with pytest.raises(UnresolvedEvidenceTie):
        scored_evidence("Một. Hai.", scores, 0.5, lambda _: np.zeros((2, len(PAIRS))))


def test_empty_predictions_skip_clause_inference():
    assert scored_evidence("Một. Hai.", np.zeros(len(PAIRS)), 0.5, lambda _: pytest.fail("unexpected scoring")) == []
