"""Build claims and validate report accounting under aggregate_v1."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

from reviewtrust.aggregation.relevance import Match
from reviewtrust.aggregation.routing import BUCKETS, Bucket, Route
from reviewtrust.constants import ASPECTS, LABELS, PAIRS, POLARITIES
from reviewtrust.insight.lexicon import InsightPair

SERVICE = "SER&ACC"
VALIDATED_CATEGORY = "Điện Thoai - Máy Tính"
MIN_SUPPORT = 2


@dataclass(frozen=True)
class RoutedReview:
    """A review, its final route and the available review-level predictions."""

    review_id: str
    text: str
    route: Route
    pairs: tuple[InsightPair, ...] = ()
    match: Match | None = None

    def clause(self, pair: InsightPair) -> str:
        """Extract the evidence directly from the submitted review."""
        return self.text[pair.raw_start:pair.raw_end]


@dataclass(frozen=True)
class Evidence:
    """One review-level score with its evidence excerpt."""

    review_id: str
    clause: str
    score: float


@dataclass(frozen=True)
class AspectCounts:
    """Unique review support and individual polarity counts."""

    aspect: str
    positive: int
    neutral: int
    negative: int
    support: int


@dataclass(frozen=True)
class Claim:
    """A positive or negative claim with ranked evidence."""

    aspect: str
    polarity: str
    count: int
    support: int
    mixed: bool
    warnings: tuple[str, ...]
    evidence: tuple[Evidence, ...]

    @property
    def pair(self) -> str:
        """Return the canonical aspect-polarity tag."""
        return f"{self.aspect}#{self.polarity}"

    @property
    def percentage(self) -> float | None:
        """Make percentages available only at the registered support cutoff."""
        return 100 * self.count / self.support if self.support >= 10 else None


@dataclass(frozen=True)
class Report:
    """Internal report shared by serving and evaluation."""

    submitted: int
    buckets: dict[Bucket, int]
    guard_classes: dict[str, int]
    reviews: tuple[RoutedReview, ...]
    no_aspect_evidence: int
    aspects: tuple[AspectCounts, ...]
    service: AspectCounts
    strengths: tuple[Claim, ...]
    weaknesses: tuple[Claim, ...]
    service_claims: tuple[Claim, ...]
    warnings: tuple[str, ...]
    m_min: int


def aggregate_v1(
    reviews: Sequence[RoutedReview], *, category: str | None = None,
    context_checked: bool = True, errors: Sequence[str] = (), m_min: int = MIN_SUPPORT,
) -> Report:
    """Count distinct reviews, build claims and check the report before use."""
    if m_min not in (1, 2, 3):
        raise ValueError("Unsupported claim threshold.")
    by_pair: dict[str, list[Evidence]] = {pair: [] for pair in PAIRS}
    support: Counter[str] = Counter()
    buckets = {bucket: sum(review.route.bucket == bucket for review in reviews) for bucket in BUCKETS}
    classes = {label: sum(review.route.label == label for review in reviews) for label in LABELS}
    for review in reviews:
        seen = set()
        for pair in review.pairs:
            if (
                pair.pair not in by_pair or pair.pair in seen
                or not 0 <= pair.raw_start < pair.raw_end <= len(review.text)
                or not isfinite(pair.score) or not 0 <= pair.score <= 1
            ):
                raise ValueError("Invalid ReviewInsight evidence.")
            seen.add(pair.pair)
            aspect = pair.pair.split("#")[0]
            if review.route.bucket == "product" or (review.route.bucket == "service" and aspect == SERVICE):
                by_pair[pair.pair].append(Evidence(review.review_id, review.clause(pair), pair.score))
        support.update({
            pair.split("#")[0] for pair in seen
            if review.route.bucket == "product" or (review.route.bucket == "service" and pair.startswith(SERVICE + "#"))
        })
    aspects = []
    claims = []
    for aspect in ASPECTS:
        positive, neutral, negative = (by_pair[f"{aspect}#{p}"] for p in POLARITIES)
        aspects.append(AspectCounts(aspect, len(positive), len(neutral), len(negative), support[aspect]))
        mixed = min(len(positive), len(negative)) >= m_min
        for polarity, evidence in (("POSITIVE", positive), ("NEGATIVE", negative)):
            if len(evidence) >= m_min:
                claims.append(Claim(
                    aspect, polarity, len(evidence), support[aspect], mixed,
                    ("LOW_SUPPORT",) if support[aspect] < 5 else (),
                    tuple(sorted(evidence, key=lambda item: -item.score)[:3]),
                ))
    claims.sort(key=lambda claim: -claim.count)
    strengths = tuple(c for c in claims if c.aspect != SERVICE and c.polarity == "POSITIVE")
    weaknesses = tuple(c for c in claims if c.aspect != SERVICE and c.polarity == "NEGATIVE")
    warnings = []
    if buckets["product"] < 5:
        warnings.append("FEW_USABLE_REVIEWS")
    if 2 * sum(buckets[key] for key in ("flagged", "uncertain", "context_mismatch")) > len(reviews):
        warnings.append("HIGH_FILTER_SHARE")
    if not context_checked:
        warnings.append("CONTEXT_NOT_CHECKED")
    if not strengths and not weaknesses:
        warnings.append("NO_CLAIMS")
    if category != VALIDATED_CATEGORY:
        warnings.append("ASPECT_MODEL_UNVALIDATED_CATEGORY")
    report = Report(
        len(reviews) + len(errors), buckets, classes, tuple(reviews),
        sum(r.route.bucket == "product" and not r.pairs for r in reviews),
        tuple(row for row in aspects[:-1] if row.support), aspects[-1],
        strengths, weaknesses, tuple(c for c in claims if c.aspect == SERVICE), tuple(warnings), m_min,
    )
    check_report_invariants(report, errors)
    return report


def check_report_invariants(report: Report, errors: Sequence[str]) -> None:
    """Reject inconsistent counts, invalid mismatches and ineligible evidence."""
    by_id = {review.review_id: review for review in report.reviews}
    valid = len(report.reviews)
    if (
        len(by_id) != valid or len(set(errors)) != len(errors) or set(by_id).intersection(errors)
        or valid + len(errors) != report.submitted
        or sum(report.buckets.values()) != valid
        or dict(Counter(r.route.bucket for r in report.reviews))
        != {key: count for key, count in report.buckets.items() if count}
        or sum(report.guard_classes.values()) != valid
    ):
        raise ValueError("Invalid report accounting.")
    for review in report.reviews:
        if review.route.bucket == "context_mismatch" and (
            review.route.decision_state != "NO_SPAM_TOP" or not review.match or review.match.status != "MISMATCH"
        ):
            raise ValueError("Invalid context mismatch route.")
    for claim in (*report.strengths, *report.weaknesses, *report.service_claims):
        if (
            not report.m_min <= claim.count <= claim.support
            or len(claim.evidence) != min(claim.count, 3)
            or len({item.review_id for item in claim.evidence}) != len(claim.evidence)
        ):
            raise ValueError("Invalid claim counts.")
        allowed = {"product", "service"} if claim.aspect == SERVICE else {"product"}
        for item in claim.evidence:
            source = by_id.get(item.review_id)
            if source is None or source.route.bucket not in allowed or not any(
                pair.pair == claim.pair and item.clause == source.clause(pair) and item.score == pair.score
                for pair in source.pairs
            ):
                raise ValueError("Invalid claim evidence.")
