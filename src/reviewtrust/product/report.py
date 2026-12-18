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

    def build(
        self,
        payload: ProductRequest,
        request_id: str,
        *,
        deadline: float | None = None,
        include_trace: bool = False,
    ) -> dict[str, Any]:
        """Return a spec-shaped report or raise a safe API error."""
        started = perf_counter()
        t_val_start = perf_counter()
        _check_deadline(deadline)
        if len(payload.reviews) > 100:
            raise ApiError("TOO_MANY_REVIEWS")
        if sum(len(row.text) for row in payload.reviews if isinstance(row.text, str)) > 100_000:
            raise ApiError("PAYLOAD_TOO_LARGE")
        ids = _ids(payload)
        product = payload.product
        t_val_ms = (perf_counter() - t_val_start) * 1000.0

        t_target_start = perf_counter()
        target = target_type(product.name, product.description, self.types)
        t_target_ms = (perf_counter() - t_target_start) * 1000.0

        reviews = []
        errors = []
        truncated = False
        timings: dict[str, float] = {
            "preprocess_ms": 0.0,
            "guard_ms": 0.0,
            "route_ms": 0.0,
            "insight_ms": 0.0,
            "matchgate_ms": 0.0,
        }
        stats: dict[str, Any] = {
            "preprocess_checked": 0,
            "preprocess_rejected": 0,
            "truncated_reviews": 0,
            "initial_buckets": {
                "product": 0,
                "service": 0,
                "flagged": 0,
                "uncertain": 0,
                "context_mismatch": 0,
            },
            "insight_executed": 0,
            "pairs_extracted_raw": 0,
            "pairs_retained": 0,
            "matchgate_executed": 0,
            "match_statuses": {},
            "reassigned_to_context_mismatch": 0,
        }
        for review_id, row in zip(ids, payload.reviews, strict=True):
            _check_deadline(deadline)
            if not isinstance(row.text, str):
                errors.append({"review_id": review_id, "code": "INVALID_TYPE"})
                continue
            try:
                review, review_truncated = self._review(
                    review_id, row.text, target, deadline=deadline, timings=timings, stats=stats,
                )
                reviews.append(review)
                truncated |= review_truncated
                if review_truncated:
                    stats["truncated_reviews"] += 1
            except ReviewInputError as exc:
                errors.append({"review_id": review_id, "code": exc.code})
        _check_deadline(deadline)
        if not reviews:
            raise ApiError("NO_VALID_REVIEW")
        t_agg_start = perf_counter()
        report = aggregate_v1(
            reviews, category=product.category, context_checked=target is not None,
            errors=[error["review_id"] for error in errors],
        )
        t_agg_ms = (perf_counter() - t_agg_start) * 1000.0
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
        total_elapsed_ms = (perf_counter() - started) * 1000.0
        output: dict[str, Any] = {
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
            "timing_ms": round(total_elapsed_ms),
        }
        if include_trace:
            insight_exec = int(stats["insight_executed"])
            mg_exec = int(stats["matchgate_executed"])
            init_b = dict(stats["initial_buckets"])
            final_b = dict(report.buckets)
            reassigned = int(stats["reassigned_to_context_mismatch"])
            pairs_raw = int(stats["pairs_extracted_raw"])
            pairs_retained = int(stats["pairs_retained"])
            svc_strengths = sum(1 for c in report.service_claims if c.polarity == "POSITIVE")
            svc_weaknesses = sum(1 for c in report.service_claims if c.polarity == "NEGATIVE")
            output["trace"] = {
                "source": "ACTUAL_EXECUTION",
                "endpoint": "/api/v1/product/analyze",
                "execution_model": "per_review_aggregated",
                "timing_note": (
                    "Pipeline chạy vòng lặp xử lý từng đánh giá một. Các mốc tiền xử lý kiểm tra độ dài, "
                    "ReviewGuard, định tuyến, ReviewInsight và MatchGate hiển thị tổng thời gian cộng dồn theo loại công việc, "
                    "không phải timeline chạy hàng loạt tuần tự từng tầng."
                ),
                "total_ms": round(total_elapsed_ms, 2),
                "stages": [
                    {
                        "id": "validation",
                        "label": "Kiểm tra hợp lệ & giới hạn tải",
                        "status": "completed",
                        "duration_ms": round(t_val_ms, 2),
                        "timing_scope": "measured",
                        "component": "reviewtrust.product.report.ProductReportService.build",
                        "summary": f"{report.submitted} review gửi vào, {len(report.reviews)} hợp lệ, {len(errors)} lỗi.",
                        "details": {
                            "submitted": report.submitted,
                            "valid": len(report.reviews),
                            "invalid": len(errors),
                            "category": product.category if product.category in CATEGORIES else "UNK",
                        },
                    },
                    {
                        "id": "target_detection",
                        "label": "Nhận diện loại sản phẩm mục tiêu",
                        "status": "completed" if target is not None else "conditional",
                        "duration_ms": round(t_target_ms, 2),
                        "timing_scope": "measured",
                        "component": "reviewtrust.aggregation.relevance.target_type",
                        "summary": (
                            f"Chạy một lần trước vòng lặp review: loại sản phẩm mục tiêu = {target}."
                            if target is not None
                            else "Chạy một lần trước vòng lặp review: chưa nhận diện được loại sản phẩm mục tiêu từ tên/mô tả."
                        ),
                        "details": {
                            "target_type": target,
                            "runs_once_before_review_loop": True,
                        },
                    },
                    {
                        "id": "preprocessing",
                        "label": "Kiểm tra độ dài sau chuẩn hóa (cộng dồn)",
                        "status": "completed",
                        "duration_ms": round(timings["preprocess_ms"], 2),
                        "timing_scope": "aggregated_per_review",
                        "component": "reviewtrust.text.normalize.project_light_v2",
                        "summary": (
                            f"Kiểm tra project_light_v2 trên {stats['preprocess_checked']} đánh giá dạng chuỗi "
                            f"({len(report.reviews)} hợp lệ, {stats['preprocess_rejected']} loại do rỗng/quá dài). "
                            "Bước tách từ và mã hóa bên trong mô hình nằm trong tổng thời gian ReviewGuard."
                        ),
                        "details": {
                            "reviews_checked": int(stats["preprocess_checked"]),
                            "valid_reviews": len(report.reviews),
                            "rejected_after_normalization": int(stats["preprocess_rejected"]),
                            "separate_from_guard_internal_preprocessing": True,
                        },
                    },
                    {
                        "id": "guard_inference",
                        "label": f"Phân loại ReviewGuard ({self.model_id}, cộng dồn)",
                        "status": "completed",
                        "duration_ms": round(timings["guard_ms"], 2),
                        "timing_scope": "aggregated_per_review",
                        "component": f"ReviewGuard:{self.model_id}",
                        "summary": (
                            f"Chấm xác suất 4 lớp (bao gồm tách từ, mã hóa và hiệu chỉnh nhiệt độ tích hợp) cho "
                            f"{len(report.reviews)} review ở chế độ review_only; NO-SPAM={report.guard_classes.get('NO-SPAM', 0)}, "
                            f"cắt độ dài={stats['truncated_reviews']}."
                        ),
                        "details": {
                            "model_id": self.model_id,
                            "inference_mode": "review_only",
                            "reviews_scored": len(report.reviews),
                            "truncated_reviews": int(stats["truncated_reviews"]),
                            "guard_classes": dict(report.guard_classes),
                            "includes_internal_preprocessing_and_calibration": True,
                        },
                    },
                    {
                        "id": "routing",
                        "label": "Định tuyến ban đầu routing_v1 (cộng dồn)",
                        "status": "completed",
                        "duration_ms": round(timings["route_ms"], 2),
                        "timing_scope": "aggregated_per_review",
                        "component": "reviewtrust.aggregation.routing.route_v1",
                        "summary": (
                            f"Nhóm ban đầu (trước MatchGate): product={init_b['product']}, service={init_b['service']}, "
                            f"flagged={init_b['flagged']}, uncertain={init_b['uncertain']}."
                        ),
                        "details": {
                            "initial_buckets": init_b,
                            "before_matchgate": True,
                        },
                    },
                    {
                        "id": "insight",
                        "label": f"Trích xuất khía cạnh ReviewInsight ({self.insight_model_id}, cộng dồn)",
                        "status": "completed" if insight_exec > 0 else "skipped",
                        "duration_ms": round(timings["insight_ms"], 2),
                        "timing_scope": "aggregated_per_review" if insight_exec > 0 else "skipped",
                        "component": f"ReviewInsight:{self.insight_model_id}",
                        "summary": (
                            f"Chạy trên {insight_exec}/{len(report.reviews)} review (nhánh product + service), "
                            f"bỏ qua {len(report.reviews) - insight_exec} review flagged/uncertain; "
                            f"trích {pairs_raw} cặp thô, giữ {pairs_retained} cặp sau lọc SER&ACC nhánh dịch vụ."
                        ),
                        "details": {
                            "model_id": self.insight_model_id,
                            "reviews_executed": insight_exec,
                            "reviews_skipped": len(report.reviews) - insight_exec,
                            "pairs_extracted_raw": pairs_raw,
                            "pairs_retained": pairs_retained,
                            "pairs_filtered_non_service": pairs_raw - pairs_retained,
                        },
                    },
                    {
                        "id": "matchgate",
                        "label": f"Kiểm tra khớp sản phẩm MatchGate ({self.mode}, cộng dồn)",
                        "status": (
                            "completed" if (mg_exec > 0 and target is not None)
                            else "conditional" if mg_exec > 0
                            else "skipped"
                        ),
                        "duration_ms": round(timings["matchgate_ms"], 2),
                        "timing_scope": "aggregated_per_review" if mg_exec > 0 else "skipped",
                        "component": "reviewtrust.aggregation.relevance.relevance_v1",
                        "summary": (
                            f"Kiểm tra {mg_exec} review nhánh product với loại SP mục tiêu '{target or 'chưa rõ'}' "
                            f"(chế độ {self.mode}, không đổi nhãn spam; chuyển sang context_mismatch: {reassigned})."
                            if mg_exec > 0
                            else "Bỏ qua: không có review nào vào nhánh product nên MatchGate không thực thi."
                        ),
                        "details": {
                            "mode": self.mode,
                            "target_type": target,
                            "reviews_checked": mg_exec,
                            "reviews_skipped": len(report.reviews) - mg_exec,
                            "status_counts": dict(stats["match_statuses"]),
                            "reassigned_to_context_mismatch": reassigned,
                            "final_buckets": final_b,
                        },
                    },
                    {
                        "id": "aggregation",
                        "label": f"Tổng hợp bằng chứng aggregate_v1 (m_min={report.m_min})",
                        "status": "completed",
                        "duration_ms": round(t_agg_ms, 2),
                        "timing_scope": "measured",
                        "component": "reviewtrust.aggregation.aggregate.aggregate_v1",
                        "summary": (
                            f"Tổng hợp cuối cùng trên {final_b['product']} review product và {final_b['service']} review service: "
                            f"{len(report.strengths)} điểm mạnh, {len(report.weaknesses)} điểm yếu, "
                            f"{svc_strengths + svc_weaknesses} nhận định dịch vụ tách riêng."
                        ),
                        "details": {
                            "m_min": report.m_min,
                            "final_buckets": final_b,
                            "strengths": len(report.strengths),
                            "weaknesses": len(report.weaknesses),
                            "service_strengths": svc_strengths,
                            "service_weaknesses": svc_weaknesses,
                            "no_aspect_evidence": report.no_aspect_evidence,
                        },
                    },
                ],
            }
        return output

    def _review(
        self,
        review_id: str,
        text: str,
        target: str | None,
        *,
        deadline: float | None,
        timings: dict[str, float] | None = None,
        stats: dict[str, Any] | None = None,
    ) -> tuple[RoutedReview, bool]:
        if stats is not None:
            stats["preprocess_checked"] += 1
        t0 = perf_counter()
        light = project_light_v2(text)
        if timings is not None:
            timings["preprocess_ms"] += (perf_counter() - t0) * 1000.0
        if not light:
            if stats is not None:
                stats["preprocess_rejected"] += 1
            raise ReviewInputError("EMPTY_REVIEW")
        if len(light) > 3_000:
            if stats is not None:
                stats["preprocess_rejected"] += 1
            raise ReviewInputError("TEXT_TOO_LONG")
        t1 = perf_counter()
        prediction = self.guard(text)
        if timings is not None:
            timings["guard_ms"] += (perf_counter() - t1) * 1000.0
        _check_deadline(deadline)
        probabilities = prediction["probabilities"]
        if not isinstance(probabilities, Mapping) or set(probabilities) != set(LABELS):
            raise ValueError("Invalid guard labels.")
        values: Sequence[float] = [probabilities[label] for label in LABELS]
        if any(type(value) not in (float, int) for value in values):
            raise ValueError("Invalid guard probabilities.")
        t2 = perf_counter()
        route = route_v1(values)
        if timings is not None:
            timings["route_ms"] += (perf_counter() - t2) * 1000.0
        if (
            prediction["label"] != route.label or prediction["decision_state"] != route.decision_state
            or prediction["spam_probability"] != route.spam_probability
        ):
            raise ValueError("Inconsistent guard output.")
        if stats is not None:
            stats["initial_buckets"][route.bucket] += 1
        pairs = []
        match = None
        if route.bucket in ("product", "service"):
            t3 = perf_counter()
            pairs = list(self.insight(text)) if self.insight else apply_i0(
                self.lexicon, text, segment_clause=self.segment,
            )
            if timings is not None:
                timings["insight_ms"] += (perf_counter() - t3) * 1000.0
            if stats is not None:
                stats["insight_executed"] += 1
                stats["pairs_extracted_raw"] += len(pairs)
        _check_deadline(deadline)
        if route.bucket == "service":
            pairs = [pair for pair in pairs if pair.pair.startswith(SERVICE + "#")]
        if route.bucket in ("product", "service") and stats is not None:
            stats["pairs_retained"] += len(pairs)
        if route.bucket == "product":
            t4 = perf_counter()
            signals = aspect_signals(text, pairs, self.lexicon, self.segment) if target is not None else []
            match = relevance_v1(target, text, signals, self.types)
            initial_bucket = route.bucket
            route = route_v1(values, match.status, mode=self.mode)
            if timings is not None:
                timings["matchgate_ms"] += (perf_counter() - t4) * 1000.0
            if stats is not None:
                stats["matchgate_executed"] += 1
                counts = stats["match_statuses"]
                counts[match.status] = counts.get(match.status, 0) + 1
                if initial_bucket != route.bucket and route.bucket == "context_mismatch":
                    stats["reassigned_to_context_mismatch"] += 1
        return RoutedReview(review_id, text, route, tuple(pairs), match), prediction.get("review_truncated") is True
