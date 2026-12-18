"""Strict Pydantic schemas for the B04 single-review API."""

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, StrictStr, field_validator

from reviewtrust.aggregation.routing import Bucket, MatchMode
from reviewtrust.constants import LABELS


class StrictModel(BaseModel):
    """Forbid undeclared input and output fields."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class AnalyzeRequest(StrictModel):
    """One review and optional product context; M1 ignores the context."""

    review_text: StrictStr
    product_description: StrictStr | None = None
    product_category: StrictStr | None = None

    @field_validator("product_description")
    @classmethod
    def description_limit(cls, value: str | None) -> str | None:
        """Apply the 20,000-code-point description limit."""
        if value is not None and len(value) > 20_000:
            raise ValueError("text_too_long")
        return value

    @field_validator("product_category")
    @classmethod
    def category_limit(cls, value: str | None) -> str | None:
        """Apply the 100-code-point category limit."""
        if value is not None and len(value) > 100:
            raise ValueError("text_too_long")
        return value


class ProductContext(StrictModel):
    """Optional product fields with code-point limits."""

    name: StrictStr | None = Field(default=None, max_length=300)
    category: StrictStr | None = Field(default=None, max_length=100)
    description: StrictStr | None = Field(default=None, max_length=20_000)


class ProductReview(StrictModel):
    """Retain invalid text for per-item errors and validate IDs as a group."""

    text: JsonValue = None
    review_id: JsonValue = None


class ProductRequest(StrictModel):
    """One product with a nonempty review list."""

    product: ProductContext
    reviews: list[ProductReview] = Field(min_length=1)


class ProductImportRequest(StrictModel):
    """Single marketplace URL submitted to the feature-flagged importer."""

    product_url: StrictStr = Field(min_length=1, max_length=2048)


class ImportedProductContext(StrictModel):
    """Sanitized product metadata returned by POST /api/v1/product/import."""

    name: str | None = Field(default=None, max_length=300)
    category: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=20_000)


class ImportedReviewItem(StrictModel):
    """One sanitized review ready for POST /api/v1/product/analyze."""

    review_id: str
    text: str


class ProductImportResponse(StrictModel):
    """Product and up to 50 newest text reviews in §3.8 request shape plus source notice."""

    product: ImportedProductContext
    reviews: list[ImportedReviewItem]
    source: Literal["tiki"]
    notice: str


class ProductVersions(StrictModel):
    """Published identity of the guard, insight and rule components."""

    guard_model_id: str
    inference_mode: str
    insight_model_id: str
    routing: str
    relevance: str
    relevance_mode: MatchMode
    aggregation: str
    m_min: int


class ProductIdentity(StrictModel):
    """User-provided display fields."""

    name: str | None
    category: str


class ProductCounts(StrictModel):
    """Five exclusive buckets and report totals."""

    submitted: int
    valid: int
    product: int
    service: int
    flagged: int
    uncertain: int
    context_mismatch: int
    no_aspect_evidence: int


class ClaimEvidence(StrictModel):
    """One displayed excerpt and its review-level score."""

    review_id: str
    clause: str
    score: float


class ProductClaim(StrictModel):
    """One supported positive or negative aspect claim."""

    aspect: str
    aspect_vi: str
    polarity: Literal["POSITIVE", "NEGATIVE"]
    count: int
    support: int
    mixed: bool
    warnings: list[str]
    evidence: list[ClaimEvidence]


class AspectSummary(StrictModel):
    """Polarity counts and distinct review support for one aspect."""

    aspect: str
    aspect_vi: str
    positive: int
    neutral: int
    negative: int
    support: int


class ServiceSummary(StrictModel):
    """Service counts and claims held outside the product claim pools."""

    reviews: int
    ser_acc_positive: int
    ser_acc_negative: int
    strengths: list[ProductClaim]
    weaknesses: list[ProductClaim]


class ProductMatch(StrictModel):
    """One deterministic MatchGate result."""

    status: Literal["MATCH", "MISMATCH", "UNCERTAIN", "NOT_CHECKED"]
    reason: Literal[
        "TYPE_MENTIONED", "COMPATIBLE_ASPECT", "OTHER_PRODUCT_TYPE",
        "INCOMPATIBLE_ASPECT", "NO_SIGNAL", "PRODUCT_TYPE_UNKNOWN",
    ]
    evidence: str | None


class ProductPair(StrictModel):
    """One ReviewInsight tag, probability or rule score, and excerpt."""

    pair: str
    score: float
    clause: str


class ReviewSummary(StrictModel):
    """Public result for one valid submitted review."""

    review_id: str
    bucket: Bucket
    label: Literal["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]
    decision_state: Literal["NO_SPAM_TOP", "SPAM_TOP", "MIXED_EVIDENCE"]
    spam_probability: float
    match: ProductMatch | None
    pairs: list[ProductPair]


class ProductItemError(StrictModel):
    """Safe per-review validation error."""

    review_id: str
    code: str


class TraceStage(StrictModel):
    """One measured, fused, aggregated, or skipped execution stage in an actual API request."""

    id: str
    label: str
    status: Literal["completed", "skipped", "conditional", "unavailable"]
    duration_ms: float | None = Field(default=None, ge=0.0)
    timing_scope: Literal["measured", "fused_unmeasured", "aggregated_per_review", "skipped"] = "measured"
    component: str
    summary: str
    details: dict[str, JsonValue] = Field(default_factory=dict)


class ExecutionTrace(StrictModel):
    """Privacy-safe execution trace returned only when include_trace=1."""

    source: Literal["ACTUAL_EXECUTION"]
    endpoint: Literal["/api/v1/analyze", "/api/v1/product/analyze"]
    execution_model: Literal["sequential_single_review", "per_review_aggregated"] = "sequential_single_review"
    timing_note: str | None = None
    total_ms: float = Field(ge=0.0)
    stages: list[TraceStage]


class ProductResponse(StrictModel):
    """The public product report contract."""

    request_id: str
    bundle_id: str
    versions: ProductVersions
    product: ProductIdentity
    counts: ProductCounts
    guard_classes: dict[str, int]
    strengths: list[ProductClaim]
    weaknesses: list[ProductClaim]
    aspects: list[AspectSummary]
    service: ServiceSummary
    reviews: list[ReviewSummary]
    errors: list[ProductItemError]
    warnings: list[str]
    timing_ms: int
    trace: ExecutionTrace | None = None


class CalibrationInfo(StrictModel):
    """Calibration identity published with one prediction."""

    applied: bool
    temperature: float


class Prediction(StrictModel):
    """One validated four-class prediction."""

    label: Literal["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]
    label_vi: str
    decision_state: Literal["NO_SPAM_TOP", "SPAM_TOP", "MIXED_EVIDENCE"]
    probabilities: dict[str, float]
    spam_probability: float

    @field_validator("probabilities")
    @classmethod
    def fixed_probability_distribution(cls, value: dict[str, float]) -> dict[str, float]:
        """Require exactly one finite probability for every fixed label."""
        if (
            set(value) != set(LABELS)
            or any(not math.isfinite(item) or not 0.0 <= item <= 1.0 for item in value.values())
            or not math.isclose(sum(value.values()), 1.0, rel_tol=0.0, abs_tol=1e-6)
        ):
            raise ValueError("invalid_probability_distribution")
        return value


class Diagnostics(StrictModel):
    """Stable diagnostics shape; M1 has no backbone-token diagnostics."""

    review_tokens: int | None
    review_truncated: bool
    description_windows_total: int | None
    description_windows_used: int | None
    description_token_coverage: float | None


class AnalyzeResponse(StrictModel):
    """Single-review analysis response."""

    request_id: str
    bundle_id: str
    model_id: Literal["M1", "M1_experimental", "M4"]
    inference_mode: Literal["review_only"]
    calibration: CalibrationInfo
    prediction: Prediction
    diagnostics: Diagnostics
    warnings: list[str]
    timing_ms: int
    trace: ExecutionTrace | None = None


class WordAttribution(StrictModel):
    """One signed word-mask occlusion delta."""

    word_index: int = Field(ge=0)
    word: str
    delta: float


class Explanation(StrictModel):
    """Whole-word mask occlusion explanation (ML_SPEC §14, SYSTEM_SPEC §3.2)."""

    status: Literal["complete", "partial", "unavailable"]
    method: Literal["word_mask_occlusion_v1"]
    reason: str | None = None
    target: Literal["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3", "ANY-SPAM"]
    baseline_probability: float
    display_text: str | None
    evaluated_words: int = Field(ge=0)
    eligible_words: int = Field(ge=0)
    top_positive: list[WordAttribution]
    top_negative: list[WordAttribution]


class ExplainResponse(AnalyzeResponse):
    """Single-review prediction paired with word-mask occlusion attributions."""

    explanation: Explanation


class BatchRowResult(StrictModel):
    """One row prediction or per-row error; never contains review text."""

    row_number: int = Field(ge=1)
    row_id: str | None
    label: Literal["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"] | None
    decision_state: Literal["NO_SPAM_TOP", "SPAM_TOP", "MIXED_EVIDENCE"] | None
    p_no_spam: float | None
    p_spam_1: float | None
    p_spam_2: float | None
    p_spam_3: float | None
    spam_probability: float | None
    inference_mode: Literal["review_only"] | None
    warnings: list[str]
    error_code: str | None


class BatchModeSummary(StrictModel):
    """Facet counts for one inference_mode."""

    total: int = Field(ge=0)
    decision_states: dict[str, int]
    labels: dict[str, int]


class BatchSummary(StrictModel):
    """Batch summary faceted by inference_mode."""

    by_inference_mode: dict[str, BatchModeSummary]


class BatchResponse(StrictModel):
    """Synchronous CSV batch JSON response (SYSTEM_SPEC §3.4)."""

    request_id: str
    bundle_id: str
    model_id: Literal["M1", "M1_experimental", "M4"]
    calibration: CalibrationInfo
    total_rows: int = Field(ge=0)
    succeeded_rows: int = Field(ge=0)
    failed_rows: int = Field(ge=0)
    blank_lines_ignored: int = Field(ge=0)
    summary: BatchSummary
    rows: list[BatchRowResult]
    timing_ms: int = Field(ge=0)


class ErrorResponse(StrictModel):
    """Safe public error body."""

    request_id: str
    code: str
    message: str
    retryable: bool


class ModelInfo(StrictModel):
    """Truthful public metadata for the B04 M1 handoff."""

    bundle_id: str
    model_id: Literal["M1", "M1_experimental", "M4"]
    stage: Literal["G1 smoke only", "experiment_only_not_promoted", "candidate_pending_g4", "release_bundle_verified_g4"]
    case_policy: Literal["A", "C"] | None
    tfidf_lowercase: bool | None
    inference_mode: Literal["review_only"]
    labels: list[str]
    label_definitions_vi: dict[str, str]
    preprocessing: str
    segmenter: str
    calibration: CalibrationInfo
    test_evaluated: bool
    production_release: bool
    context_used: bool
    limits: dict[str, int]
    rate_limits: dict[str, str]
    warnings: list[str]
    insight_model_id: Literal["I2"] | None = None
    insight_threshold: float | None = None
    backbone: dict[str, str] | None = None
    window_policy: dict[str, JsonValue] | None = None
    label_definitions_en: dict[str, str] | None = None
    aspect_definitions_vi: dict[str, str] | None = None
    aspect_definitions_en: dict[str, str] | None = None
    routing: Literal["routing_v1"] | None = None
    relevance: Literal["relevance_v1"] | None = None
    relevance_mode: Literal["display_only"] | None = None
    aggregation: Literal["aggregate_v1"] | None = None
    m_min: Literal[2] | None = None
    test_status: Literal["pending_g4", "evaluated"] | None = None
    test_metrics: dict[str, JsonValue] | None = None
    capabilities: dict[str, bool] | None = None
    limitations: list[str] | None = None
    model_card: dict[str, JsonValue] | None = None


def probability_mapping(values: list[float]) -> dict[str, float]:
    """Attach the fixed label order to four probability values."""
    return {label: value for label, value in zip(LABELS, values, strict=True)}
