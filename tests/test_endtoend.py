"""Exercise the end-to-end policies and statistics with authored items."""

from dataclasses import replace

from reviewtrust.aggregation.relevance import Match
from reviewtrust.evaluation.endtoend import (
    RANDOM_SEEDS,
    EvaluationReview,
    MatchItem,
    apply_policy,
    claim_metrics,
    clustered_claim_interval,
    insertion_scores,
    matchgate_dev_mode,
    matchgate_metrics,
    reference_claims,
    score_product,
)
from reviewtrust.insight.lexicon import InsightPair

POSITIVE = InsightPair("BATTERY#POSITIVE", 0.8, 0, 7)
SERVICE = InsightPair("SER&ACC#POSITIVE", 0.8, 0, 7)
YES = Match("MATCH", "TYPE_MENTIONED")
NO = Match("MISMATCH", "OTHER_PRODUCT_TYPE")


def _samples():
    no_spam = (0.7, 0.1, 0.1, 0.1)
    rows = [
        EvaluationReview("a", "Pin tốt.", no_spam, (POSITIVE, SERVICE), "NO-SPAM", (POSITIVE,), "MATCH", YES),
        EvaluationReview("b", "Pin tốt.", no_spam, (POSITIVE,), "NO-SPAM", (POSITIVE,), "MISMATCH", NO),
        EvaluationReview("c", "Pin tốt.", (0.1, 0.1, 0.7, 0.1), (SERVICE,), "SPAM-2", (), "MATCH", YES),
    ]
    return rows


def test_gold_reference_service_and_active_oracle():
    reviews = _samples()
    assert reference_claims(reviews).product == {"BATTERY#POSITIVE"}
    assert not reference_claims(reviews, by_match=True).product
    diagnostic = apply_policy(reviews, "P*-gold")
    assert {item.pair for item in diagnostic.strengths} == reference_claims(reviews).product
    assert apply_policy(reviews, "P1").service_claims[0].count == 2
    for policy in ("P1+R", "P1+R*"):
        report = apply_policy(reviews, policy)
        assert report.buckets["context_mismatch"] == 1
        assert not report.strengths


def test_random_keeps_p1_product_count_and_is_deterministic():
    reviews = _samples()
    for seed in RANDOM_SEEDS:
        first = apply_policy(reviews, "P_rand", random_seed=seed)
        assert first.buckets["product"] == apply_policy(reviews, "P1").buckets["product"]
        assert first == apply_policy(reviews, "P_rand", random_seed=seed)


def test_pooled_and_paired_precision():
    rows = _samples()
    gold = {row.review_id: row for row in rows}
    reference = reference_claims(rows)
    found = score_product(apply_policy(rows, "P1"), gold, reference)
    empty = score_product(apply_policy(rows, "P1+R"), gold, reference)
    another = replace(found, displayed=frozenset({"PRICE#POSITIVE", "DESIGN#POSITIVE"}))
    assert claim_metrics([found, another])["precision"] == 1 / 3
    assert claim_metrics([empty])["precision"] is None
    assert clustered_claim_interval([found, found], "precision", compare=[found, empty], replicates=20) == {
        "estimate": 0.0, "lower": 0.0, "upper": 0.0, "valid_replicates": 20, "products": 1,
        "left_abstention": 0.0, "right_abstention": 0.5,
    }


def test_match_sets_and_dev_rule():
    missed = MatchItem("MISMATCH", YES, True, same_type=True)
    hit = MatchItem("MISMATCH", NO, True, same_type=False)
    accepted = MatchItem("MATCH", YES, False)
    rejected = MatchItem("MATCH", NO, False)
    sample = [accepted] * 19 + [rejected] + [hit] * 3 + [missed] * 7
    assert matchgate_dev_mode(sample) == "active"
    assert matchgate_dev_mode(sample[1:]) == "display_only"
    assert matchgate_dev_mode([hit] * 10) == "display_only"
    metrics = matchgate_metrics(sample)
    assert metrics["swap"]["recall"] == 0.3
    assert metrics["swap"]["same_type_recall"] == 0
    assert metrics["swap"]["different_type_recall"] == 1
    assert metrics["natural"]["precision"] is None


def test_insertion_keeps_reference_and_can_drop_seen_target():
    rows = _samples()
    injected = replace(rows[0], review_id="swap", injected=True, match_gold="MISMATCH",
                       match=NO, target_seen_in_fit=True)
    actual = insertion_scores(rows, [injected])
    assert actual["P1"].reference == actual["P1+R"].reference == reference_claims(rows).product
    assert actual["P1"].injected > actual["P1+R"].injected
    assert insertion_scores(rows, [injected], exclude_seen_target=True)["P1"].injected == 0
