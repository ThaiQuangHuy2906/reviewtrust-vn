"""Check E08 and E09 replay plumbing with authored inputs only."""

from dataclasses import replace

import pytest

from reviewtrust.aggregation.relevance import Match
from reviewtrust.evaluation.endtoend import EvaluationReview
from reviewtrust.evaluation.test_event_policies import (
    MatchTask,
    load_i2_replay,
    replay_policies,
)
from reviewtrust.insight.lexicon import InsightPair


def test_replay_keeps_swap_guard_and_natural_references():
    evidence = (InsightPair("BATTERY#POSITIVE", 0.8, 0, 3),)
    phone = EvaluationReview("synthetic-a", "Pin tốt.", (0.9, 0.04, 0.03, 0.03), evidence, "NO-SPAM", evidence, "")
    phone_two = replace(phone, review_id="synthetic-b")
    laptop = replace(phone, review_id="synthetic-c", probabilities=(0.05, 0.9, 0.03, 0.02), guard_gold="SPAM-1")
    reviews = {row.review_id: (index, row) for index, row in ((10, phone), (10, phone_two), (11, laptop))}
    tasks = [
        MatchTask(phone.review_id, 10, False, "MATCH"),
        MatchTask(phone_two.review_id, 10, False, "MATCH"),
        MatchTask(laptop.review_id, 11, False, "MATCH"),
        MatchTask(phone.review_id, 11, True, "MISMATCH"),
        MatchTask(phone_two.review_id, 11, True, "MISMATCH"),
        MatchTask(laptop.review_id, 10, True, "MISMATCH"),
    ]
    types = {10: "điện thoại", 11: "laptop, máy tính để bàn"}

    def predict(review: EvaluationReview, target: int) -> Match:
        return Match("MATCH" if target == reviews[review.review_id][0] else "MISMATCH", "SYNTHETIC")

    natural, gate, recorded = replay_policies(reviews, tasks, types, types, predict, replicates=5)
    assert natural["references"]["spam"]["product"]["P1"]["precision"] == 1.0
    assert natural["references"]["spam"]["product"]["P1"]["reference"] == 1
    interval = natural["policy_intervals"]["spam"]["product"]["P1"]["precision"]
    assert interval["lower"] == interval["upper"] == 1.0
    assert 0 < interval["valid_replicates"] <= 5
    assert natural["support_sensitivity_spam_reference"]["3"]["P1"]["displayed"] == 0
    assert "P*-gold" not in natural["references"]["spam"]["product"]
    assert len(natural["random_seeds"]) == 20
    assert gate["detection"]["swap"]["p1_outside_product"] == pytest.approx(1 / 3)
    assert gate["detection"]["swap"]["p1r_outside_product"] == 1
    assert gate["detection"]["swap"]["different_type_recall"] == 1
    assert gate["insertion"]["P1"]["wrong_product_evidence_share"] > 0
    assert gate["insertion"]["P1+R"]["wrong_product_evidence_share"] == 0
    assert gate["insertion"]["P0"]["reference"] == natural["references"]["spam"]["product"]["P1"]["reference"]
    assert set(recorded[0]) == {"item_id", "match", "reason", "target_type", "guard_route"}


def test_replay_rejects_missing_or_same_product_swaps():
    review = EvaluationReview("synthetic-a", "Pin tốt.", (0.9, 0.04, 0.03, 0.03), (), "NO-SPAM", (), "")
    types = {10: "điện thoại"}
    with pytest.raises(ValueError, match="swap"):
        replay_policies(
            {review.review_id: (10, review)},
            [MatchTask(review.review_id, 10, False, "MATCH"), MatchTask(review.review_id, 10, True, "MISMATCH")],
            types, types, lambda *_: Match("MATCH", "SYNTHETIC"), replicates=1,
        )


def test_i2_replay_uses_recorded_pairs_and_rejects_duplicate_rows(tmp_path):
    path = tmp_path / "i2.jsonl"
    line = (
        b'{"row_id":"synthetic-a","predictions":[{"pair":"BATTERY#POSITIVE",'
        b'"score":0.8,"raw_start":0,"raw_end":3}]}\n'
    )
    path.write_bytes(line)
    assert load_i2_replay(path, {"synthetic-a": "Pin tốt."}) == {
        "synthetic-a": (InsightPair("BATTERY#POSITIVE", 0.8, 0, 3),)
    }
    path.write_bytes(line * 2)
    with pytest.raises(ValueError, match="cover"):
        load_i2_replay(path, {"synthetic-a": "Pin tốt."})
