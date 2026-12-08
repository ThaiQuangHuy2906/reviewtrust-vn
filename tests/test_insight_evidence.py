"""Keep clause evidence offsets and review-level scores distinct."""

import numpy as np
import pytest

from reviewtrust.constants import PAIRS
from reviewtrust.data.visd4sa import AspectComment, Span
from reviewtrust.insight.evidence import EvidenceTies, evidence_report, scored_evidence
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


def test_exact_tie_uses_first_clause_and_counts_each_tied_pair():
    scores = np.zeros(len(PAIRS))
    scores[:2] = [0.9, 0.7]
    ties = EvidenceTies()
    raw = "  Một. Hai. Ba."
    result = scored_evidence(raw, scores, 0.5, lambda _: np.full((3, len(PAIRS)), -2.0), ties=ties)
    assert [raw[item.raw_start:item.raw_end] for item in result] == ["Một.", "Một."]
    assert [item.score for item in result] == [0.9, 0.7]
    assert ties == EvidenceTies(reviews=1, pairs=2)


def test_duplicate_clauses_are_scored_once_and_keep_first_raw_occurrence():
    scores = np.zeros(len(PAIRS))
    scores[0] = 0.9
    ties = EvidenceTies()

    def score(clauses):
        assert clauses == ["Pin tốt.", "Pin yếu."]
        return np.tile([[30.0], [29.0]], (1, len(PAIRS)))

    raw = "Pin tốt. Pin yếu. Pin tốt."
    result, = scored_evidence(raw, scores, 0.5, score, ties=ties)
    assert raw[result.raw_start:result.raw_end] == "Pin tốt."
    assert ties == EvidenceTies(reviews=1, pairs=1)


@pytest.mark.parametrize(("left", "right"), [(1.0, np.nextafter(1.0, 2.0)), (29.0, 30.0)])
def test_raw_argmax_distinguishes_close_or_saturated_scores(left, right):
    scores = np.zeros(len(PAIRS))
    scores[0] = 0.9
    ties = EvidenceTies()
    raw = "Một. Hai."
    result, = scored_evidence(
        raw, scores, 0.5, lambda _: np.tile([[left], [right]], (1, len(PAIRS))), ties=ties,
    )
    assert raw[result.raw_start:result.raw_end] == "Hai."
    assert ties == EvidenceTies()


def test_zero_and_one_clause_skip_inference_and_evaluate_separately():
    scores = np.zeros(len(PAIRS))
    scores[0] = 0.9
    raws = [" 123 😊! ", "  Pin bền. "]
    predictions = [scored_evidence(raw, scores, 0.5, lambda _: pytest.fail("unexpected scoring")) for raw in raws]
    assert [(pair.raw_start, pair.raw_end) for [pair] in predictions] == [(0, len(raws[0])), (2, 10)]
    comments = [
        AspectComment(raw, frozenset({PAIRS[0]}), [Span(2, 5, PAIRS[0], True)], 0) for raw in raws
    ]
    evidence = evidence_report(comments, predictions)
    assert evidence["0"]["hits"] == evidence["1"]["hits"] == 1


def test_empty_predictions_skip_clause_inference():
    assert scored_evidence("Một. Hai.", np.zeros(len(PAIRS)), 0.5, lambda _: pytest.fail("unexpected scoring")) == []
