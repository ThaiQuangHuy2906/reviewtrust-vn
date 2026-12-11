"""Build the trial product report with the shared guard and I0."""

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict
from time import monotonic, perf_counter
from typing import Any

from reviewtrust.aggregation.aggregate import SERVICE, Claim, RoutedReview, aggregate_v1
from reviewtrust.aggregation.relevance import ProductType, aspect_signals, relevance_v1, target_type
from reviewtrust.aggregation.routing import MatchMode, route_v1
from reviewtrust.constants import ASPECTS, CATEGORIES, LABELS
from reviewtrust.insight.lexicon import InsightPair, Lexicon, apply_i0
from reviewtrust.serving.errors import ApiError, ReviewInputError
from reviewtrust.serving.schemas import ProductRequest
from reviewtrust.text.normalize import project_light_v2

ASPECT_NAMES = dict(zip(ASPECTS, (
    "Màn hình", "Camera", "Tính năng", "Pin", "Hiệu năng", "Bộ nhớ",
    "Thiết kế", "Giá", "Đánh giá chung", "Dịch vụ & phụ kiện",
), strict=True))
_REVIEW_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


def _ids(payload: ProductRequest) -> list[str]:
    if not any("review_id" in row.model_fields_set for row in payload.reviews):
        return [f"r{i}" for i in range(1, len(payload.reviews) + 1)]
    ids = []
    for row in payload.reviews:
        if not isinstance(row.review_id, str) or not _REVIEW_ID.fullmatch(row.review_id):
            raise ApiError("BAD_REVIEW_ID")
        ids.append(row.review_id)
    if len(set(ids)) != len(ids):
        raise ApiError("DUPLICATE_REVIEW_ID")
    return ids


def _claim(claim: Claim) -> dict[str, Any]:
    return {**asdict(claim), "aspect_vi": ASPECT_NAMES[claim.aspect]}


def _check_deadline(deadline: float | None) -> None:
    if deadline is not None and monotonic() >= deadline:
        raise ApiError("TIMEOUT", retryable=True)


class ProductReportService:
    """Run a single review-only guard, then I0 and the configured MatchGate."""

    def __init__(
        self, guard: Callable[[str], Mapping[str, object]], segment: Callable[[str], str],
        lexicon: Lexicon, *, bundle_id: str, model_id: str,
        types: Mapping[str, ProductType], mode: MatchMode,
        insight: Callable[[str], Sequence[InsightPair]] | None = None,
        insight_model_id: str = "I0",
        context_warning: Callable[[str | None], str] | None = None,
    ) -> None:
        self.guard = guard
        self.segment = segment
        self.lexicon = lexicon
        self.bundle_id = bundle_id
        self.model_id = model_id
        self.types = types
        self.mode = mode
        self.insight = insight
        self.insight_model_id = insight_model_id
        self.context_warning = context_warning

    def build(self, payload: ProductRequest, request_id: str, *, deadline: float | None = None) -> dict[str, Any]:
        """Return a spec-shaped report or raise a safe API error."""
        started = perf_counter()
        _check_deadline(deadline)
        if len(payload.reviews) > 100:
            raise ApiError("TOO_MANY_REVIEWS")
        if sum(len(row.text) for row in payload.reviews if isinstance(row.text, str)) > 100_000:
            raise ApiError("PAYLOAD_TOO_LARGE")
        ids = _ids(payload)
        product = payload.product
        target = target_type(product.name, product.description, self.types)
        reviews = []
        errors = []
        truncated = False
        for review_id, row in zip(ids, payload.reviews, strict=True):
            _check_deadline(deadline)
            if not isinstance(row.text, str):
                errors.append({"review_id": review_id, "code": "INVALID_TYPE"})
                continue
            try:
                review, review_truncated = self._review(review_id, row.text, target, deadline=deadline)
                reviews.append(review)
                truncated |= review_truncated
            except ReviewInputError as exc:
                errors.append({"review_id": review_id, "code": exc.code})
        _check_deadline(deadline)
        if not reviews:
            raise ApiError("NO_VALID_REVIEW")
        report = aggregate_v1(
            reviews, category=product.category, context_checked=target is not None,
            errors=[error["review_id"] for error in errors],
        )
        guard_warnings = []
        if self.model_id in ("M1", "M1_experimental"):
            guard_warnings.append("M1_UNCALIBRATED_SMOKE")
            if product.description is not None or product.category is not None:
                guard_warnings.append("CONTEXT_NOT_USED_M1")
        elif self.context_warning is not None:
            guard_warnings.append(self.context_warning(product.description))
        elif self.model_id == "M4":
            if product.description is None:
                guard_warnings.append("CONTEXT_MISSING")
            elif not project_light_v2(product.description).strip():
                guard_warnings.append("CONTEXT_UNUSABLE_AFTER_PREPROCESSING")
            else:
                guard_warnings.append("CONTEXT_MODEL_NOT_DEPLOYED")
        if truncated:
            guard_warnings.append("REVIEW_TRUNCATED")
        _check_deadline(deadline)
        return {
            "request_id": request_id,
            "bundle_id": self.bundle_id,
            "versions": {
                "guard_model_id": self.model_id, "inference_mode": "review_only",
                "insight_model_id": self.insight_model_id, "routing": "routing_v1", "relevance": "relevance_v1",
                "relevance_mode": self.mode, "aggregation": "aggregate_v1", "m_min": report.m_min,
            },
            "product": {"name": product.name, "category": product.category if product.category in CATEGORIES else "UNK"},
            "counts": {
                "submitted": report.submitted, "valid": len(report.reviews), **report.buckets,
                "no_aspect_evidence": report.no_aspect_evidence,
            },
            "guard_classes": report.guard_classes,
            "strengths": [_claim(c) for c in report.strengths],
            "weaknesses": [_claim(c) for c in report.weaknesses],
            "aspects": [{**asdict(a), "aspect_vi": ASPECT_NAMES[a.aspect]} for a in report.aspects],
            "service": {
                "reviews": report.buckets["service"], "ser_acc_positive": report.service.positive,
                "ser_acc_negative": report.service.negative,
                "strengths": [_claim(c) for c in report.service_claims if c.polarity == "POSITIVE"],
                "weaknesses": [_claim(c) for c in report.service_claims if c.polarity == "NEGATIVE"],
            },
            "reviews": [
                {
                    "review_id": review.review_id, **asdict(review.route),
                    "match": asdict(review.match) if review.match else None,
                    "pairs": [
                        {"pair": pair.pair, "score": pair.score, "clause": review.clause(pair)}
                        for pair in review.pairs
                    ],
                } for review in report.reviews
            ],
            "errors": errors,
            "warnings": [*guard_warnings, *report.warnings],
            "timing_ms": round((perf_counter() - started) * 1000),
        }

    def _review(
        self, review_id: str, text: str, target: str | None, *, deadline: float | None,
    ) -> tuple[RoutedReview, bool]:
        light = project_light_v2(text)
        if not light:
            raise ReviewInputError("EMPTY_REVIEW")
        if len(light) > 3_000:
            raise ReviewInputError("TEXT_TOO_LONG")
        prediction = self.guard(text)
        _check_deadline(deadline)
        probabilities = prediction["probabilities"]
        if not isinstance(probabilities, Mapping) or set(probabilities) != set(LABELS):
            raise ValueError("Invalid guard labels.")
        values: Sequence[float] = [probabilities[label] for label in LABELS]
        if any(type(value) not in (float, int) for value in values):
            raise ValueError("Invalid guard probabilities.")
        route = route_v1(values)
        if (
            prediction["label"] != route.label or prediction["decision_state"] != route.decision_state
            or prediction["spam_probability"] != route.spam_probability
        ):
            raise ValueError("Inconsistent guard output.")
        pairs = []
        match = None
        if route.bucket in ("product", "service"):
            pairs = list(self.insight(text)) if self.insight else apply_i0(
                self.lexicon, text, segment_clause=self.segment,
            )
        _check_deadline(deadline)
        if route.bucket == "service":
            pairs = [pair for pair in pairs if pair.pair.startswith(SERVICE + "#")]
        if route.bucket == "product":
            signals = aspect_signals(text, pairs, self.lexicon, self.segment) if target is not None else []
            match = relevance_v1(target, text, signals, self.types)
            route = route_v1(values, match.status, mode=self.mode)
        return RoutedReview(review_id, text, route, tuple(pairs), match), prediction.get("review_truncated") is True
