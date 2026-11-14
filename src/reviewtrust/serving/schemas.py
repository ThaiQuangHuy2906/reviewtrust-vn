"""Strict Pydantic schemas for the B04 single-review API."""

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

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
    """B04 response for the temporary uncalibrated M1 service."""

    request_id: str
    bundle_id: str
    model_id: Literal["M1", "M1_experimental"]
    inference_mode: Literal["review_only"]
    calibration: CalibrationInfo
    prediction: Prediction
    diagnostics: Diagnostics
    warnings: list[str]
    timing_ms: int


class ErrorResponse(StrictModel):
    """Safe public error body."""

    request_id: str
    code: str
    message: str
    retryable: bool


class ModelInfo(StrictModel):
    """Truthful public metadata for the B04 M1 handoff."""

    bundle_id: str
    model_id: Literal["M1", "M1_experimental"]
    stage: Literal["G1 smoke only", "experiment_only_not_promoted"]
    case_policy: Literal["A", "C"]
    tfidf_lowercase: bool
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


def probability_mapping(values: list[float]) -> dict[str, float]:
    """Attach the fixed label order to four probability values."""
    return {label: value for label, value in zip(LABELS, values, strict=True)}
