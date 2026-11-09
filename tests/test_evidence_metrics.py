"""Evidence overlap uses raw half-open offsets and excludes invalid gold spans."""

import pytest

from reviewtrust.evaluation.metrics import evidence_hit
from reviewtrust.text.clauses import clauses_v1

PAIR = "BATTERY#POSITIVE"


def test_evidence_hit_accepts_exactly_half_of_the_shorter_item():
    assert evidence_hit((2, 10), [(0, 4, PAIR)], PAIR, 10) is True
    assert evidence_hit((3, 10), [(0, 4, PAIR)], PAIR, 10) is False
    assert evidence_hit((4, 8), [(0, 6, PAIR)], PAIR, 10) is True
    assert evidence_hit((4, 8), [(0, 4, PAIR)], PAIR, 10) is False


def test_evidence_hit_requires_same_tag_and_checks_each_valid_span():
    spans = [(0, 4, PAIR), (5, 9, "PRICE#NEGATIVE"), (8, 10, PAIR)]
    assert evidence_hit((5, 8), spans, PAIR, 10) is False
    assert evidence_hit((8, 10), spans, PAIR, 10) is True
    assert evidence_hit((0, 10), spans, PAIR, 10) is True


def test_only_invalid_same_tag_spans_are_unscorable_rather_than_a_miss():
    spans = [(-1, 2, PAIR), (4, 4, PAIR), (8, 11, PAIR), (0, 5, "PRICE#POSITIVE")]
    assert evidence_hit((0, 5), spans, PAIR, 10) is None
    assert evidence_hit((0, 5), spans + [(1, 3, PAIR)], PAIR, 10) is True
    assert evidence_hit((0, 5), [], PAIR, 10) is None


def test_clause_offsets_must_be_raw_codepoints_after_entity_decoding():
    raw_text = "😀 a&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;X nhưng pin tốt"
    clause = clauses_v1(raw_text)[0]
    start = raw_text.index("X")
    gold = [(start, start + 1, PAIR)]
    assert evidence_hit((clause.raw_start, clause.raw_end), gold, PAIR, len(raw_text)) is True
    assert evidence_hit((clause.start, clause.end), gold, PAIR, len(raw_text)) is False


@pytest.mark.parametrize("clause", [(-1, 2), (1, 1), (2, 11), (True, 2)])
def test_evidence_hit_rejects_invalid_predicted_clause_offsets(clause):
    with pytest.raises(ValueError):
        evidence_hit(clause, [(0, 2, PAIR)], PAIR, 10)


def test_evidence_hit_rejects_unknown_pair_instead_of_silently_missing():
    with pytest.raises(ValueError):
        evidence_hit((0, 2), [(0, 2, PAIR)], "UNKNOWN#POSITIVE", 10)
