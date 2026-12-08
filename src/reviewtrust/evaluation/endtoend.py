"""End-to-end policies and product-level scoring on supplied evaluation inputs."""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Literal, TypeVar, get_args

import numpy as np

from reviewtrust.aggregation.aggregate import Report, RoutedReview, aggregate_v1
from reviewtrust.aggregation.relevance import Match
from reviewtrust.aggregation.routing import Bucket, route_v1
from reviewtrust.constants import LABELS
from reviewtrust.insight.lexicon import InsightPair

Policy = Literal["P0", "P_rand", "P1", "P*", "P1+R", "P1+R*", "P0-gold", "P1-gold", "P*-gold"]
_POLICIES = frozenset(get_args(Policy))
RANDOM_SEEDS = tuple(range(2026, 2046))
C4_METRICS = ("contamination", "precision", "recall", "f1")
_ORACLE: dict[str, Bucket] = {"NO-SPAM": "product", "SPAM-2": "service", "SPAM-1": "flagged", "SPAM-3": "flagged"}


@dataclass(frozen=True)
class EvaluationReview:
    """One supplied evaluation item with its guard output and adjudicated gold."""

    review_id: str
    text: str
    probabilities: tuple[float, ...]
    predictions: tuple[InsightPair, ...]
    guard_gold: str
    gold_pairs: tuple[InsightPair, ...]
    match_gold: str
    match: Match | None = None
    injected: bool = False
    target_seen_in_fit: bool = False


def apply_policy(
    reviews: Sequence[EvaluationReview], policy: Policy, *,
    random_seed: int | None = None, m_min: int = 2, random_generator: np.random.Generator | None = None,
) -> Report:
    """Apply one policy to one product using the runtime aggregation function."""
    if not isinstance(policy, str) or policy not in _POLICIES:
        raise ValueError("Unknown end-to-end policy.")
    initial = [route_v1(review.probabilities) for review in reviews]
    removed: set[int] = set()
    if policy == "P_rand":
        if random_seed not in RANDOM_SEEDS:
            raise ValueError("P_rand requires one registered seed.")
        size = sum(route.bucket != "product" for route in initial)
        rng = random_generator if random_generator is not None else np.random.default_rng(random_seed)
        removed = set(rng.choice(len(reviews), size=size, replace=False))
    rows = []
    for index, (review, route) in enumerate(zip(reviews, initial, strict=True)):
        match = None
        pairs = review.gold_pairs if policy.endswith("-gold") else review.predictions
        if policy in ("P0", "P0-gold", "P_rand"):
            route = replace(route, bucket="flagged" if index in removed else "product")
        elif policy in ("P*", "P*-gold"):
            route = replace(route, bucket=_ORACLE[review.guard_gold])
        elif route.bucket == "product" and policy in ("P1+R", "P1+R*"):
            if policy == "P1+R":
                if review.match is None:
                    raise ValueError("P1+R requires an independent MatchGate result.")
                match = review.match
            elif review.match_gold == "MISMATCH":
                match = Match("MISMATCH", "GOLD_MATCH_LABEL")
            route = route_v1(review.probabilities, match.status if match else None, mode="active")
        if policy.endswith("-gold"):
            pairs = tuple(replace(pair, score=1.0) for pair in pairs)
        rows.append(RoutedReview(review.review_id, review.text, route, pairs, match))
    return aggregate_v1(rows, m_min=m_min)


@dataclass(frozen=True)
class Reference:
    """Reference product and service claims from one product."""

    product: frozenset[str]
    service: frozenset[str]
    product_id: str = field(kw_only=True, repr=False)


def reference_claims(
    reviews: Sequence[EvaluationReview], *, product_id: str, by_match: bool = False, m_min: int = 2
) -> Reference:
    """Build gold product and service references for one product."""
    _require_product_id(product_id)
    if by_match:
        matched = [review for review in reviews if review.match_gold == "MATCH"]
        report = apply_policy(matched, "P0-gold", m_min=m_min)
    else:
        report = apply_policy(reviews, "P*-gold", m_min=m_min)
    return Reference(
        frozenset(claim.pair for claim in (*report.strengths, *report.weaknesses)),
        frozenset(claim.pair for claim in report.service_claims),
        product_id=product_id,
    )


@dataclass(frozen=True)
class ProductScore:
    """Sufficient statistics for one product and one claim section."""

    displayed: frozenset[str]
    reference: frozenset[str]
    evidence: int
    supported: int
    contaminated: int
    injected: int
    retained: int
    valid: int
    product_id: str = field(kw_only=True, repr=False)


def score_product(
    report: Report, gold: Mapping[str, EvaluationReview], reference: Reference, *,
    product_id: str, service: bool = False,
) -> ProductScore:
    """Score one report against one supplied reference and gold item mapping."""
    _require_product_id(product_id)
    if reference.product_id != product_id:
        raise ValueError("The reference belongs to a different product.")
    claims = report.service_claims if service else (*report.strengths, *report.weaknesses)
    evidence = [(gold[item.review_id], claim.pair) for claim in claims for item in claim.evidence]
    supporting_labels = ("NO-SPAM", "SPAM-2") if service else ("NO-SPAM",)
    return ProductScore(
        frozenset(claim.pair for claim in claims), reference.service if service else reference.product,
        len(evidence), sum(
            review.guard_gold in supporting_labels and any(pair.pair == tag for pair in review.gold_pairs)
            for review, tag in evidence
        ),
        sum(review.guard_gold in LABELS[1:] for review, _ in evidence) if not service else 0,
        sum(review.injected for review, _ in evidence),
        report.buckets["product"], len(report.reviews),
        product_id=product_id,
    )


_T = TypeVar("_T")


def _require_product_id(product_id: str) -> None:
    if not isinstance(product_id, str) or not product_id.strip():
        raise ValueError("A product ID is missing or invalid.")


def _index_products(entries: Iterable[tuple[str, _T]]) -> dict[str, _T]:
    indexed = {}
    for product_id, entry in entries:
        _require_product_id(product_id)
        if product_id in indexed:
            raise ValueError("Duplicate product ID.")
        indexed[product_id] = entry
    return indexed


def _align_products(indexed: Mapping[str, _T], product_ids: Sequence[str]) -> list[_T]:
    if indexed.keys() != set(product_ids):
        raise ValueError("Product ID sets differ.")
    return [indexed[product_id] for product_id in product_ids]


def _rate(value: int, support: int) -> float | None:
    return value / support if support else None


def claim_metrics(products: Sequence[ProductScore], *, service: bool = False) -> dict[str, float | int | None]:
    """Pool product counts and evidence with explicit undefined denominators."""
    indexed = _index_products((item.product_id, item) for item in products)
    return _claim_metrics([indexed[key] for key in sorted(indexed)], service=service)


def _claim_metrics(products: Sequence[ProductScore], *, service: bool) -> dict[str, float | int | None]:
    displayed = sum(len(p.displayed) for p in products)
    reference = sum(len(p.reference) for p in products)
    true = sum(len(p.displayed & p.reference) for p in products)
    evidence = sum(p.evidence for p in products)
    per_product = [len(p.displayed & p.reference) / len(p.displayed) for p in products if p.displayed]
    metrics = {
        "precision": _rate(true, displayed), "recall": _rate(true, reference),
        "product_mean_precision": float(np.mean(per_product)) if per_product else None,
        "f1": _rate(2 * true, displayed + reference) if displayed and reference else None,
        "abstention": _rate(sum(not p.displayed for p in products), len(products)),
        "coverage": _rate(sum(p.retained for p in products), sum(p.valid for p in products)),
        "evidence_support": _rate(sum(p.supported for p in products), evidence),
        "wrong_product_evidence_share": _rate(sum(p.injected for p in products), evidence),
        "displayed": displayed, "reference": reference, "evidence": evidence,
    }
    if not service:
        metrics["contamination"] = _rate(sum(p.contaminated for p in products), evidence)
    for polarity in ("POSITIVE", "NEGATIVE"):
        counts: Counter[str] = Counter()
        for product in products:
            predicted = {tag for tag in product.displayed if tag.endswith("#" + polarity)}
            targets = {tag for tag in product.reference if tag.endswith("#" + polarity)}
            counts.update(displayed=len(predicted), reference=len(targets), true=len(predicted & targets))
        for denominator, metric in (("displayed", "precision"), ("reference", "recall")):
            metrics[f"{polarity}_{denominator}"] = counts[denominator]
            metrics[f"{polarity}_{metric}"] = _rate(counts["true"], counts[denominator]) if counts[denominator] >= 10 else None
    return metrics


def clustered_claim_interval(
    products: Sequence[ProductScore], metric: str, *,
    compare: Sequence[ProductScore] | None = None, service: bool = False,
    compare_random: Sequence[Sequence[ProductScore]] | None = None,
    replicates: int = 2000, seed: int = 2026,
) -> dict[str, float | int | None]:
    """Join by product ID and resample whole products in stable order."""
    if compare is not None and compare_random is not None:
        raise ValueError("Supply one comparison policy.")
    indexed = _index_products((item.product_id, item) for item in products)
    product_ids = sorted(indexed)
    products = [indexed[key] for key in product_ids]
    if compare is not None:
        compare = _align_products(_index_products((item.product_id, item) for item in compare), product_ids)
    if compare_random is not None:
        if len(compare_random) != len(RANDOM_SEEDS):
            raise ValueError("Supply products from all 20 random policies.")
        compare_random = [
            _align_products(_index_products((item.product_id, item) for item in draw), product_ids)
            for draw in compare_random
        ]
    left_abstention = _claim_metrics(products, service=service)["abstention"]
    right_abstention = _claim_metrics(compare, service=service)["abstention"] if compare is not None else None
    if compare is not None and metric == "precision":
        common = [(a, b) for a, b in zip(products, compare, strict=True) if a.displayed and b.displayed]
        products = [a for a, _ in common]
        compare = [b for _, b in common]

    def statistic(indices: Sequence[int]) -> float | None:
        if compare_random is not None:
            differences = []
            for samples in compare_random:
                eligible = [
                    i for i in indices if metric != "precision" or (products[i].displayed and samples[i].displayed)
                ]
                left = _claim_metrics([products[i] for i in eligible], service=service)[metric]
                right = _claim_metrics([samples[i] for i in eligible], service=service)[metric]
                if left is not None and right is not None:
                    differences.append(left - right)
            return float(np.mean(differences)) if differences else None
        left = _claim_metrics([products[i] for i in indices], service=service)[metric]
        if compare is None:
            return float(left) if left is not None else None
        right = _claim_metrics([compare[i] for i in indices], service=service)[metric]
        return float(left - right) if left is not None and right is not None else None

    rng = np.random.default_rng(seed)
    values = []
    if products:
        for _ in range(replicates):
            value = statistic(rng.integers(len(products), size=len(products)).tolist())
            if value is not None:
                values.append(value)
    if compare_random is not None and products:
        right_abstention = float(np.mean([
            sum(not p.displayed for p in draw) / len(draw) for draw in compare_random
        ]))
    return {
        "estimate": statistic(range(len(products))),
        "lower": float(np.quantile(values, 0.025)) if values else None,
        "upper": float(np.quantile(values, 0.975)) if values else None,
        "valid_replicates": len(values), "products": len(products),
        "left_abstention": left_abstention, "right_abstention": right_abstention,
    }


def random_control(
    products: Sequence[tuple[str, Sequence[EvaluationReview]]], references: Sequence[Reference], *,
    m_min: int = 2, service: bool = False,
) -> list[list[ProductScore]]:
    """Join references by ID and use one RNG stream per seed in stable product order."""
    indexed = _index_products(products)
    product_ids = sorted(indexed)
    aligned = _align_products(_index_products((ref.product_id, ref) for ref in references), product_ids)
    results = []
    for seed in RANDOM_SEEDS:
        rng = np.random.default_rng(seed)
        results.append([
            score_product(
                apply_policy(rows, "P_rand", random_seed=seed, m_min=m_min, random_generator=rng),
                {row.review_id: row for row in rows}, reference, product_id=product_id, service=service,
            )
            for product_id, rows, reference in zip(
                product_ids, (indexed[key] for key in product_ids), aligned, strict=True,
            )
        ])
    return results


def c4_intervals(
    p1: Sequence[ProductScore], p0: Sequence[ProductScore], random: Sequence[Sequence[ProductScore]],
) -> dict[str, dict[str, dict[str, float | int | None]]]:
    """Report only the pre-registered C4 product comparisons."""
    return {
        "P1-P0": {metric: clustered_claim_interval(p1, metric, compare=p0) for metric in C4_METRICS},
        "P1-P_rand": {metric: clustered_claim_interval(p1, metric, compare_random=random) for metric in C4_METRICS},
    }


def insertion_scores(
    natural: Sequence[EvaluationReview], injected: Sequence[EvaluationReview], *,
    product_id: str, exclude_seen_target: bool = False,
) -> dict[str, ProductScore]:
    """Score stress policies with a reference computed only on natural reviews."""
    if any(row.injected for row in natural) or any(not row.injected or row.match_gold != "MISMATCH" for row in injected):
        raise ValueError("The insertion test requires natural reviews and gold MISMATCH injections.")
    reference = reference_claims(natural, product_id=product_id)
    rows = [*natural, *(row for row in injected if not (exclude_seen_target and row.target_seen_in_fit))]
    gold = {row.review_id: row for row in rows}
    return {
        policy: score_product(apply_policy(rows, policy), gold, reference, product_id=product_id)
        for policy in ("P0", "P1", "P1+R", "P1+R*")
    }


def target_type_metrics(gold: Sequence[str], predictions: Sequence[str | None]) -> dict[str, int | float | None]:
    """Score product type accuracy and type coverage once per product."""
    expected = list(zip(gold, predictions, strict=True))
    known = sum(prediction is not None for _, prediction in expected)
    correct = sum(truth == prediction for truth, prediction in expected)
    return {"products": len(expected), "checked": known, "correct": correct,
            "accuracy": _rate(correct, len(expected)), "coverage": _rate(known, len(expected))}


@dataclass(frozen=True)
class MatchItem:
    """Independent gate output and annotation for a natural review or swap."""

    gold: str
    match: Match
    swap: bool
    same_type: bool | None = None
    guard_product: bool | None = None
    target_seen_in_fit: bool = False


def matchgate_metrics(
    items: Sequence[MatchItem], *, exclude_seen_target: bool = False, include_type_breakdown: bool = True,
) -> dict[str, dict[str, float | int | None]]:
    """Compute separate natural and induced mismatch detection statistics."""
    result = {}
    for key, swap in (("natural", False), ("swap", True)):
        rows = [item for item in items if item.swap == swap and not (exclude_seen_target and item.target_seen_in_fit)]
        mismatch = [item for item in rows if item.gold == "MISMATCH"]
        matched = [item for item in rows if item.gold == "MATCH"]
        no_gold = Counter(item.match.status for item in rows if item.gold == "NONE")
        no_gold_count = sum(no_gold.values())
        detected = [item for item in rows if item.match.status == "MISMATCH"]
        true = sum(item.gold == "MISMATCH" for item in detected)
        metrics = {
            "items": len(rows), "gold_mismatch": len(mismatch), "gold_match": len(matched),
            "gold_mismatch_share": _rate(len(mismatch), len(rows)),
            "gold_none": no_gold_count, "gold_none_share": _rate(no_gold_count, len(rows)),
            "precision": _rate(true, len(detected)) if swap or len(mismatch) >= 10 else None,
            "recall": _rate(true, len(mismatch)) if swap or len(mismatch) >= 10 else None,
            "false_rejection": _rate(sum(item.match.status == "MISMATCH" for item in matched), len(matched)),
            "coverage": _rate(sum(item.match.status != "NOT_CHECKED" for item in rows), len(rows)),
        }
        for status in ("MATCH", "MISMATCH", "UNCERTAIN", "NOT_CHECKED"):
            metrics[f"gold_none_{status}_count"] = no_gold[status]
            metrics[f"gold_none_{status}_share"] = _rate(no_gold[status], no_gold_count)
        if swap and include_type_breakdown:
            for group, same in (("same_type", True), ("different_type", False)):
                pool = [item for item in mismatch if item.same_type is same]
                metrics[f"{group}_recall"] = _rate(sum(item.match.status == "MISMATCH" for item in pool), len(pool))
        if swap and mismatch and all(item.guard_product is not None for item in mismatch):
            metrics["p1_outside_product"] = _rate(
                sum(item.guard_product is False for item in mismatch), len(mismatch),
            )
            metrics["p1r_outside_product"] = _rate(
                sum(item.guard_product is False or item.match.status == "MISMATCH" for item in mismatch),
                len(mismatch),
            )
        result[key] = metrics
    return result


def matchgate_dev_mode(items: Sequence[MatchItem]) -> Literal["active", "display_only"]:
    """Apply the last-five Dev product rule to independently scored items."""
    matched = [item for item in items if item.gold == "MATCH"]
    swaps = [item for item in items if item.swap and item.gold == "MISMATCH"]
    false_rejections = sum(item.match.status == "MISMATCH" for item in matched)
    hits = sum(item.match.status == "MISMATCH" for item in swaps)
    return "active" if matched and 20 * false_rejections <= len(matched) and len(swaps) >= 10 and 10 * hits >= 3 * len(swaps) else "display_only"
