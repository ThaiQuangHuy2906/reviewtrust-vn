"""Exercise the end-to-end policies and statistics with authored items."""

from dataclasses import replace
from typing import cast

import pytest

from reviewtrust.aggregation.relevance import Match
from reviewtrust.evaluation.endtoend import (
    RANDOM_SEEDS,
    EvaluationReview,
    MatchItem,
    Policy,
    apply_policy,
    claim_metrics,
    clustered_claim_interval,
    insertion_scores,
    matchgate_dev_mode,
    matchgate_metrics,
    random_control,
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
    assert reference_claims(reviews, product_id="phone").product == {"BATTERY#POSITIVE"}
    assert not reference_claims(reviews, product_id="phone", by_match=True).product
    diagnostic = apply_policy(reviews, "P*-gold")
    assert {item.pair for item in diagnostic.strengths} == reference_claims(reviews, product_id="phone").product
    assert apply_policy(reviews, "P1").service_claims[0].count == 2
    for policy in ("P1+R", "P1+R*"):
        report = apply_policy(reviews, policy)
        assert report.buckets["context_mismatch"] == 1
        assert not report.strengths


@pytest.mark.parametrize("second_label", ["SPAM-2", "NO-SPAM"])
def test_service_gold_reference_and_evidence_support(second_label):
    product_review, _, service_review = _samples()
    first = replace(service_review, gold_pairs=(SERVICE, POSITIVE))
    second_pairs = (SERVICE, POSITIVE) if second_label == "SPAM-2" else (SERVICE,)
    second = replace(first, review_id="d", guard_gold=second_label, gold_pairs=second_pairs)
    reviews = [product_review, first, second]
    reference = reference_claims(reviews, product_id="phone")
    score = score_product(
        apply_policy(reviews, "P*-gold"), {row.review_id: row for row in reviews},
        reference, product_id="phone", service=True,
    )
    assert not reference.product
    assert reference.service == score.displayed == {"SER&ACC#POSITIVE"}
    assert (score.supported, score.evidence) == (2, 2)
    metrics = claim_metrics([score], service=True)
    assert metrics["precision"] == 1.0
    assert metrics["evidence_support"] == 1.0
    assert "contamination" not in metrics


@pytest.mark.parametrize("ineligible_label", ["SPAM-1", "SPAM-3"])
def test_service_support_rejects_wrong_polarity_and_ineligible_gold(ineligible_label):
    product_review, _, service_review = _samples()
    correct = replace(service_review, gold_pairs=(SERVICE,))
    wrong_polarity = replace(
        product_review, predictions=(SERVICE,), gold_pairs=(replace(SERVICE, pair="SER&ACC#NEGATIVE"),),
    )
    ineligible = replace(correct, review_id="d", guard_gold=ineligible_label)
    rows = [correct, wrong_polarity, ineligible]
    reference = reference_claims(rows, product_id="phone")
    score = score_product(
        apply_policy(rows, "P0"), {row.review_id: row for row in rows},
        reference, product_id="phone", service=True,
    )
    assert score.displayed == {"SER&ACC#POSITIVE"}
    assert (score.supported, score.evidence) == (1, 3)


def test_match_reference_selects_reviews_independently_of_guard_gold():
    first, second, service_review = _samples()
    rows = [first, second, replace(service_review, gold_pairs=(SERVICE, POSITIVE))]
    assert reference_claims(rows, product_id="phone", by_match=True).product == {"BATTERY#POSITIVE"}
    assert not reference_claims(rows, product_id="phone", by_match=True).service
    rows.append(replace(rows[-1], review_id="d"))
    reference = reference_claims(rows, product_id="phone", by_match=True)
    assert reference.product == {"BATTERY#POSITIVE"}
    assert reference.service == {"SER&ACC#POSITIVE"}


def test_random_keeps_p1_product_count_and_is_deterministic():
    reviews = _samples()
    for seed in RANDOM_SEEDS:
        first = apply_policy(reviews, "P_rand", random_seed=seed)
        assert first.buckets["product"] == apply_policy(reviews, "P1").buckets["product"]
        assert first == apply_policy(reviews, "P_rand", random_seed=seed)


@pytest.mark.parametrize("reviews", [[], _samples()])
def test_policy_typo_is_rejected(reviews):
    with pytest.raises(ValueError, match="Unknown end-to-end policy"):
        apply_policy(reviews, cast(Policy, "P_typo"))


def test_gold_and_predicted_policies_keep_their_registered_routing():
    rows = _samples()
    expected = {
        "P0": (3, 0, 0), "P0-gold": (3, 0, 0),
        "P1": (2, 1, 0), "P1-gold": (2, 1, 0),
        "P*": (2, 1, 0), "P*-gold": (2, 1, 0),
        "P1+R": (1, 1, 1), "P1+R*": (1, 1, 1),
    }
    for name, counts in expected.items():
        report = apply_policy(rows, cast(Policy, name))
        assert tuple(report.buckets[bucket] for bucket in ("product", "service", "context_mismatch")) == counts


def _scored_product(rows, product_id, policy="P1", *, by_match=False):
    return score_product(
        apply_policy(rows, policy), {row.review_id: row for row in rows},
        reference_claims(rows, product_id=product_id, by_match=by_match), product_id=product_id,
    )


def test_pooled_and_paired_precision():
    rows = _samples()
    found = _scored_product(rows, "phone")
    empty = _scored_product(rows, "tablet", "P1+R")
    another = replace(found, product_id="tablet", displayed=frozenset({"PRICE#POSITIVE", "DESIGN#POSITIVE"}))
    assert claim_metrics([found, another])["precision"] == 1 / 3
    assert claim_metrics([empty])["precision"] is None
    assert clustered_claim_interval(
        [found, another], "precision", compare=[empty, found], replicates=20,
    ) == {
        "estimate": 0.0, "lower": 0.0, "upper": 0.0, "valid_replicates": 20, "products": 1,
        "left_abstention": 0.0, "right_abstention": 0.5,
    }


@pytest.mark.parametrize("random", [False, True])
def test_paired_precision_and_bootstrap_are_independent_of_product_order(random):
    rows = _samples()
    left = [_scored_product(rows, name) for name in ("phone", "tablet", "laptop")]
    right = [
        _scored_product(rows, "phone"),
        _scored_product(rows, "tablet", "P1+R"),
        replace(_scored_product(rows, "laptop"), displayed=frozenset({"PRICE#POSITIVE"})),
    ]

    def interval(products, comparison):
        kwargs = {"compare_random": [comparison] * len(RANDOM_SEEDS)} if random else {"compare": comparison}
        return clustered_claim_interval(products, "precision", replicates=20, **kwargs)

    ordered = interval(left, right)
    assert ordered["estimate"] == 0.5
    assert ordered["lower"] < ordered["upper"]
    assert ordered["right_abstention"] == pytest.approx(1 / 3)
    assert interval(left, right[::-1]) == interval(left[::-1], right) == ordered


@pytest.mark.parametrize("random", [False, True])
@pytest.mark.parametrize(("bad_id", "error"), [
    (None, "missing or invalid"), ("phone", "Duplicate"), ("laptop", "sets differ"),
])
def test_bootstrap_rejects_misaligned_product_ids(random, bad_id, error):
    rows = _samples()
    left = [_scored_product(rows, name) for name in ("phone", "tablet")]
    bad_draw = [left[0], replace(left[1], product_id=bad_id)]
    if random:
        kwargs = {"compare_random": [left] * (len(RANDOM_SEEDS) - 1) + [bad_draw]}
    else:
        kwargs = {"compare": bad_draw}
    with pytest.raises(ValueError, match=error):
        clustered_claim_interval(left, "precision", replicates=20, **kwargs)


@pytest.mark.parametrize("by_match", [False, True])
def test_product_score_rejects_reference_from_another_product(by_match):
    rows = _samples()
    reference = reference_claims(rows, product_id="tablet", by_match=by_match)
    with pytest.raises(ValueError, match="different product"):
        score_product(apply_policy(rows, "P1"), {row.review_id: row for row in rows}, reference, product_id="phone")


@pytest.mark.parametrize("by_match", [False, True])
def test_random_control_joins_references_by_product_id_for_all_seeds(by_match):
    rows = _samples()
    other = [replace(row, match_gold="MATCH", gold_pairs=(SERVICE,)) for row in rows]
    products = [("phone", rows), ("tablet", other)]
    refs = [
        reference_claims(reviews, product_id=product_id, by_match=by_match)
        for product_id, reviews in products
    ]
    assert refs[0].product | refs[0].service != refs[1].product | refs[1].service
    scores = random_control(products, refs)
    assert scores == random_control(products[::-1], refs) == random_control(products, refs[::-1])
    assert len(scores) == len(RANDOM_SEEDS)
    for draw in scores:
        assert [score.product_id for score in draw] == ["phone", "tablet"]
        assert [score.reference for score in draw] == [ref.product for ref in refs]
        assert [score.retained for score in draw] == [2, 2]
    with pytest.raises(ValueError, match="sets differ"):
        random_control(products, refs[:1])
    with pytest.raises(ValueError, match="Duplicate"):
        random_control(products, [refs[0]] * 2)
    with pytest.raises(ValueError, match="sets differ"):
        random_control(products, [refs[0], replace(refs[1], product_id="laptop")])
    with pytest.raises(ValueError, match="missing or invalid"):
        random_control([products[0], (" ", other)], refs)


def test_bootstrap_requires_all_20_random_draws():
    scored = [_scored_product(_samples(), "phone")]
    with pytest.raises(ValueError, match="all 20"):
        clustered_claim_interval(scored, "precision", compare_random=[scored] * 19)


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


def test_product_bucket_coverage_is_shared_with_service_scores():
    rows = [replace(r, predictions=(SERVICE,), gold_pairs=(SERVICE,)) for r in _samples()[:2]]
    gold = {row.review_id: row for row in rows}
    report = apply_policy(rows, "P1")
    assert report.buckets["service"] == 0
    assert len(report.service_claims) == 1
    for service in (False, True):
        reference = reference_claims(rows, product_id="phone")
        score = score_product(report, gold, reference, product_id="phone", service=service)
        assert (score.retained, score.valid) == (2, 2)
        assert claim_metrics([score], service=service)["coverage"] == 1


def test_matchgate_reports_none_separately_and_keeps_existing_denominators():
    samples = (
        [MatchItem("NONE", NO, False), MatchItem("NONE", Match("NOT_CHECKED", "UNKNOWN"), False)]
        + [MatchItem("MISMATCH", NO, False)] * 10
        + [MatchItem("MATCH", NO, False), MatchItem("MISMATCH", NO, True), MatchItem("NONE", YES, True)]
    )
    natural, swap = matchgate_metrics(samples).values()
    assert natural["gold_none"] == 2 and natural["gold_none_share"] == 2 / 13
    assert natural["gold_none_MISMATCH_count"] == 1 and natural["gold_none_NOT_CHECKED_share"] == 0.5
    assert natural["precision"] == 10 / 12 and natural["recall"] == natural["false_rejection"] == 1
    assert swap["gold_none"] == 1 and swap["gold_none_MATCH_share"] == 1
    assert swap["precision"] == swap["recall"] == 1
    for stats in matchgate_metrics([]).values():
        assert stats["gold_none"] == stats["gold_none_MATCH_count"] == 0
        assert stats["gold_none_share"] is None and stats["gold_none_MATCH_share"] is None


def test_insertion_keeps_reference_and_can_drop_seen_target():
    rows = _samples()
    injected = replace(rows[0], review_id="swap", injected=True, match_gold="MISMATCH",
                       match=NO, target_seen_in_fit=True)
    actual = insertion_scores(rows, [injected], product_id="phone")
    assert actual["P1"].reference == actual["P1+R"].reference == reference_claims(rows, product_id="phone").product
    assert actual["P1"].injected > actual["P1+R"].injected
    assert insertion_scores(rows, [injected], product_id="phone", exclude_seen_target=True)["P1"].injected == 0
