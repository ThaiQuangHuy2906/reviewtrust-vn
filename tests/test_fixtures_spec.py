"""Execute the canonical SYSTEM_SPEC product-report fixtures."""

import json
import re
from pathlib import Path

import pytest

from reviewtrust.aggregation.aggregate import VALIDATED_CATEGORY, RoutedReview, aggregate_v1
from reviewtrust.aggregation.relevance import AspectSignal, Match, ProductType, relevance_v1, target_type
from reviewtrust.aggregation.routing import Route, route_v1
from reviewtrust.insight.lexicon import InsightPair

DOCUMENT = (Path(__file__).parents[1] / "docs/SYSTEM_SPEC.md").read_text(encoding="utf-8")
FIXTURES = {
    key: json.loads(block)[key]
    for block in re.findall(r"```json\s+(.*?)```", DOCUMENT, re.DOTALL)
    for key in ("aggregation_fixtures", "relevance_fixtures") if f'"{key}"' in block
}
AGGREGATION = FIXTURES["aggregation_fixtures"]
RELEVANCE = FIXTURES["relevance_fixtures"]
TYPES = {
    key: ProductType(tuple(value["terms"]), frozenset(value["aspects"]), frozenset(value["may_name"]))
    for key, value in RELEVANCE["types"].items()
}


@pytest.mark.parametrize("case", AGGREGATION, ids=[case["id"] for case in AGGREGATION])
def test_aggregate_fixture(case):
    reviews = []
    for i, row in enumerate(case["reviews"]):
        bucket = row["bucket"]
        route = {
            "product": Route("product", "NO-SPAM", "NO_SPAM_TOP", 0.1),
            "flagged": Route("flagged", "SPAM-1", "SPAM_TOP", 0.9),
            "service": Route("service", "SPAM-2", "SPAM_TOP", 0.9),
            "uncertain": Route("uncertain", "NO-SPAM", "MIXED_EVIDENCE", 0.6),
            "context_mismatch": Route("context_mismatch", "NO-SPAM", "NO_SPAM_TOP", 0.1),
        }[bucket]
        reviews.append(RoutedReview(
            str(i), "Ý kiến mẫu", route, tuple(InsightPair(pair, 1, 0, 7) for pair in row["pairs"]),
            Match("MISMATCH", "OTHER_PRODUCT_TYPE") if bucket == "context_mismatch" else None,
        ))
    report = aggregate_v1(reviews, category=VALIDATED_CATEGORY)
    claims = (*report.strengths, *report.weaknesses, *report.service_claims)
    assert {
        "strengths": [claim.aspect for claim in report.strengths],
        "weaknesses": [claim.aspect for claim in report.weaknesses],
        "mixed": list(dict.fromkeys(claim.aspect for claim in claims if claim.mixed)),
        "service": [claim.pair for claim in report.service_claims],
        "low_support": [claim.pair for claim in claims if claim.warnings],
        "warnings": list(report.warnings),
    } == case["expected"]


@pytest.mark.parametrize("case", RELEVANCE["cases"], ids=[case["id"] for case in RELEVANCE["cases"]])
def test_relevance_fixture(case):
    target = target_type(case["product_name"], case.get("description"), TYPES)
    signals = [AspectSignal(item["aspect"], case["review"], item["lexicon_term"]) for item in case["aspects"]]
    match = relevance_v1(target, case["review"], signals, TYPES)
    assert [match.status, match.reason] == case["expected"]


def test_active_mode_changes_bucket_only():
    probabilities = [0.5, 0.2, 0.1, 0.2]
    display = route_v1(probabilities, "MISMATCH")
    active = route_v1(probabilities, "MISMATCH", mode="active")
    assert display.bucket == "product"
    assert active.bucket == "context_mismatch"
    assert (display.label, display.decision_state, display.spam_probability) == (
        active.label, active.decision_state, active.spam_probability,
    )
    assert route_v1([0.4, 0.2, 0.2, 0.2], "MISMATCH", mode="active").bucket == "uncertain"
    assert route_v1([0.2, 0.1, 0.6, 0.1], "MISMATCH", mode="active").bucket == "service"


def test_review_support_and_ranking():
    route = route_v1([0.7, 0.1, 0.1, 0.1])
    rows = [
        RoutedReview(str(i), "Mẫu", route, (InsightPair("BATTERY#POSITIVE", score, 0, 3),))
        for i, score in enumerate((0.5, 0.9, 0.9, 0.8, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1))
    ]
    assert not aggregate_v1(rows[:1]).strengths
    assert aggregate_v1(rows[:1], m_min=1).strengths[0].count == 1
    assert aggregate_v1(rows[:9]).strengths[0].percentage is None
    report = aggregate_v1(rows)
    assert report.strengths[0].percentage == 100
    assert [item.review_id for item in report.strengths[0].evidence] == ["1", "2", "3"]
    assert "ASPECT_MODEL_UNVALIDATED_CATEGORY" in report.warnings
    with pytest.raises(ValueError, match="accounting"):
        aggregate_v1([rows[0], rows[0]])
