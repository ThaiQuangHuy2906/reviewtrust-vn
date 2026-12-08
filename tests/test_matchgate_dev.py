"""Check the N19 review data boundary before fixing the resource hash."""

import json

from reviewtrust.aggregation.relevance import Match
from reviewtrust.data.adjudicated_dev import DevReview
from reviewtrust.data.annotations import GUIDELINE_VERSION
from reviewtrust.evaluation.matchgate_dev import evaluate_matchgate_dev


def test_review_retains_cross_group_swap_without_using_source_type():
    def rows(records):
        return b"\n".join(json.dumps({
            "guideline_version": GUIDELINE_VERSION, "annotator": "adjudicated", "note": "", **record,
        }).encode() for record in records)

    reviews = {
        "own": DevReview("own", "Mẫu A", 0, "", "", 0, frozenset()),
        "swap": DevReview("swap", "Mẫu B", 5, "", "", 0, frozenset()),
    }
    tasks = [("own", 0, False), ("swap", 0, True), ("swap", 5, False)]
    match = rows([
        {"item_id": 1, "row_id": "own", "pairing": "own", "match": "MATCH"},
        {"item_id": 2, "row_id": "swap", "pairing": "swap", "match": "MISMATCH"},
        {"item_id": 3, "row_id": "swap", "pairing": "own", "match": "MATCH"},
    ])
    detected_types = dict.fromkeys(range(5), "điện thoại")

    def evaluate(source_type):
        gold = rows([{"product_index": i, "type": "điện thoại" if i < 5 else source_type} for i in range(10)])
        calls = []

        def predict(review, target):
            calls.append(review.row_id)
            return Match("MISMATCH", "OTHER_PRODUCT_TYPE")

        result = evaluate_matchgate_dev(reviews, tasks, match, gold, detected_types, predict, policy=False)
        assert calls == ["own", "swap"]
        return result

    report = evaluate("điện thoại")
    assert report == evaluate("tai nghe, loa")
    assert report["items"] == 2 and report["detection"]["swap"]["items"] == 1
    assert report["rule_counts"]["swap_gold_mismatch_detected"] == 1
    assert "same_type_recall" not in report["detection"]["swap"]
