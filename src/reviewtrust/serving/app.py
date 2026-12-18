"""FastAPI application factory for VietTrust review and product reports."""

import asyncio
import json
import logging
import os
import time
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Event
from typing import Any, TypeVar, cast
from uuid import uuid4

import numpy as np
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.types import Scope

from reviewtrust.aggregation.resources import load_matchgate_policy
from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import LABELS
from reviewtrust.explain.occlusion import (
    PreparedReview,
    explanation_target,
    unavailable_explanation,
)
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.product.report import ASPECT_NAMES, ProductReportService
from reviewtrust.serving.batch import (
    MAX_BATCH_FILE_BYTES,
    MAX_BATCH_MULTIPART_BODY,
    MAX_BATCH_ROWS,
    execute_batch,
    parse_batch_csv,
    render_batch_csv,
)
from reviewtrust.serving.bundle import LoadedBundle, default_bundle_path, load_bundle
from reviewtrust.serving.errors import ApiError, ReviewInputError, error_response
from reviewtrust.serving.importer import TikiProductImporter, is_product_import_enabled
from reviewtrust.serving.inference import (
    LABELS_VI,
    InferenceService,
)
from reviewtrust.serving.model_card import (
    DATASETS_METADATA,
    LIMITATIONS_VI,
    METRIC_DEFINITIONS_VI,
    build_neural_model_card,
)
from reviewtrust.serving.openapi_docs import DOCS_CSS, DOCS_HTML, DOCS_JS
from reviewtrust.serving.ratelimit import InferenceGate, RateLimiter
from reviewtrust.serving.release_bundle import (
    CANDIDATE_STAGE,
    RELEASE_STAGE,
    SEGMENTER_CONFIG,
    SEGMENTER_DIR,
    SERVING_JAVA,
    SERVING_SEGMENTER_CONFIG,
    NeuralBundle,
    read_json,
    verify_neural_bundle,
)
from reviewtrust.serving.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    BatchResponse,
    CalibrationInfo,
    Diagnostics,
    ExecutionTrace,
    ExplainResponse,
    Explanation,
    ModelInfo,
    ProductImportRequest,
    ProductImportResponse,
    ProductRequest,
    ProductResponse,
    TraceStage,
)
from reviewtrust.text.segment import Segmenter

MAX_ANALYZE_BODY = 256 * 1024
ANALYZE_TIMEOUT_SECONDS = 30.0
EXPLAIN_TIMEOUT_SECONDS = 30.0
BATCH_TIMEOUT_SECONDS = 120.0
PRODUCT_TIMEOUT_SECONDS = 90.0
NEURAL_STARTUP_TIMEOUT_SECONDS = 120.0
MAX_PRODUCT_BODY = 1024 * 1024
_ROOT = Path(__file__).resolve().parents[3]
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
logger = logging.getLogger("reviewtrust.serving")
T = TypeVar("T")


class _WebStaticFiles(StaticFiles):
    """Serve ES modules and WOFF2 fonts with canonical media types on every platform."""

    def file_response(
        self, full_path: str | os.PathLike[str], stat_result: os.stat_result, scope: Scope,
        status_code: int = 200,
    ) -> Response:
        response = super().file_response(full_path, stat_result, scope, status_code)
        if isinstance(response, FileResponse):
            suffix = Path(full_path).suffix.lower()
            if suffix == ".mjs":
                response.headers["Content-Type"] = "text/javascript; charset=utf-8"
            elif suffix == ".woff2":
                response.headers["Content-Type"] = "font/woff2"
        return response


def _request_id(request: Request) -> str:
    value = getattr(request.state, "request_id", None)
    return value if isinstance(value, str) else str(uuid4())


def _duplicate_safe_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate")
        result[key] = value
    return result


def _reject_constant(_: str) -> None:
    raise ValueError("constant")


async def _read_limited_body(request: Request, limit: int = MAX_ANALYZE_BODY) -> bytes:
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > limit:
                raise ApiError("PAYLOAD_TOO_LARGE")
        except ValueError:
            pass
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > limit:
            raise ApiError("PAYLOAD_TOO_LARGE")
    return bytes(body)


def _parse_json(body: bytes) -> dict[str, Any]:
    try:
        decoded = body.decode("utf-8")
        value = json.loads(
            decoded,
            object_pairs_hook=_duplicate_safe_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
        raise ApiError("MALFORMED_JSON") from None
    if not isinstance(value, dict):
        raise ApiError("INVALID_TYPE")
    return value


def _parse_request(body: bytes) -> AnalyzeRequest:
    value = _parse_json(body)
    try:
        return AnalyzeRequest.model_validate(value)
    except ValidationError as exc:
        errors = exc.errors(include_input=False, include_url=False)
        if any(error["type"] == "extra_forbidden" for error in errors):
            raise ApiError("UNKNOWN_FIELD") from None
        if any(
            error["type"] == "value_error"
            and isinstance(error.get("ctx"), dict)
            and "text_too_long" in str(error["ctx"].get("error"))
            for error in errors
        ):
            raise ApiError("TEXT_TOO_LONG") from None
        raise ApiError("INVALID_TYPE") from None


def _require_json(request: Request) -> None:
    parts = [part.strip().lower() for part in request.headers.get("content-type", "").split(";")]
    charset = [part for part in parts[1:] if part.startswith("charset=")]
    if parts[0] != "application/json" or (charset and charset != ["charset=utf-8"]):
        raise ApiError("UNSUPPORTED_MEDIA_TYPE")


def _accept_quality(accept_header: str, media_type: str) -> float | None:
    """Return the highest RFC 9110 q-value for a specific media_type, or None if absent."""
    best: float | None = None
    for item in accept_header.split(","):
        parts = [part.strip().lower() for part in item.split(";") if part.strip()]
        if not parts or parts[0] != media_type:
            continue
        quality = 1.0
        for param in parts[1:]:
            if param.startswith("q="):
                try:
                    quality = float(param[2:])
                except ValueError:
                    quality = 0.0
        if best is None or quality > best:
            best = quality
    return best


def _wants_csv(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    csv_q = _accept_quality(accept, "text/csv")
    if csv_q is None or csv_q <= 0.0:
        return False
    json_q = _accept_quality(accept, "application/json")
    if json_q is None or json_q <= 0.0:
        return True
    if csv_q != json_q:
        return csv_q > json_q
    lowered = accept.lower()
    return lowered.index("text/csv") < lowered.index("application/json")


async def _read_batch_upload(request: Request) -> bytes:
    content_type = request.headers.get("content-type", "")
    if content_type.split(";", 1)[0].strip().lower() != "multipart/form-data":
        raise ApiError("UNSUPPORTED_MEDIA_TYPE")
    body = await _read_limited_body(request, MAX_BATCH_MULTIPART_BODY)

    async def _body_stream() -> AsyncGenerator[bytes, None]:
        yield body

    parser = MultiPartParser(
        request.headers,
        _body_stream(),
        max_files=2,
        max_fields=4,
        max_part_size=MAX_BATCH_FILE_BYTES + 1,
    )
    try:
        form = await parser.parse()
    except MultiPartException as exc:
        if "too many fields" in str(exc).lower():
            raise ApiError("UNKNOWN_FIELD") from None
        raise ApiError("MALFORMED_CSV") from None
    try:
        items = form.multi_items()
        unknown = [name for name, _ in items if name != "file"]
        if unknown:
            raise ApiError("UNKNOWN_FIELD")
        file_items = [val for name, val in items if name == "file"]
        if len(file_items) != 1 or not isinstance(file_items[0], UploadFile):
            raise ApiError("INVALID_TYPE")
        raw = await file_items[0].read(MAX_BATCH_FILE_BYTES + 1)
        if len(raw) > MAX_BATCH_FILE_BYTES:
            raise ApiError("PAYLOAD_TOO_LARGE")
        return raw
    finally:
        await form.close()


async def _run_worker(gate: InferenceGate, timeout: float, work: Callable[[float], T]) -> T:
    """Start the inference budget after the request acquires a slot."""
    async with gate.slot() as lease:
        deadline = time.monotonic() + timeout
        abandoned = Event()

        def run() -> T:
            if abandoned.is_set() or time.monotonic() >= deadline:
                raise TimeoutError
            result = work(deadline)
            if time.monotonic() >= deadline:
                raise TimeoutError
            return result

        worker = asyncio.create_task(asyncio.to_thread(run))
        gate.track(worker)
        try:
            async with asyncio.timeout(max(0.0, deadline - time.monotonic())):
                return await asyncio.shield(worker)
        except (TimeoutError, asyncio.CancelledError):
            abandoned.set()
            lease.release_when_done(worker)
            raise


def _peer_key(request: Request) -> str:
    """Use only the direct peer. B04 does not trust forwarding headers."""
    return request.client.host if request.client is not None else "unknown-peer"


def _wants_trace(request: Request) -> bool:
    if not request.scope.get("query_string"):
        return False
    raw = request.query_params.get("include_trace", "").strip().lower()
    return raw in {"1", "true", "yes"}


def _build_analyze_response(
    request_id: str,
    info: ModelInfo,
    result: dict[str, object],
    *,
    trace: ExecutionTrace | None = None,
) -> AnalyzeResponse:
    prediction = {
        key: result[key]
        for key in ("label", "label_vi", "decision_state", "probabilities", "spam_probability")
    }
    kwargs: dict[str, Any] = {
        "request_id": request_id,
        "bundle_id": info.bundle_id,
        "model_id": info.model_id,
        "inference_mode": "review_only",
        "calibration": info.calibration,
        "prediction": prediction,
        "diagnostics": Diagnostics(
            review_tokens=result.get("review_tokens"),  # type: ignore[arg-type]
            review_truncated=result.get("review_truncated", False),  # type: ignore[arg-type]
            description_windows_total=None,
            description_windows_used=None,
            description_token_coverage=None,
        ),
        "warnings": result["warnings"],
        "timing_ms": result["timing_ms"],
    }
    if trace is not None:
        kwargs["trace"] = trace
    return AnalyzeResponse(**kwargs)


def _model_info(bundle: LoadedBundle, segmenter: Segmenter, *, product_import: bool = False) -> ModelInfo:
    segmenter_version = str(segmenter.config["version"])
    return ModelInfo(
        bundle_id=bundle.bundle_id,
        model_id=bundle.card["model_id"],
        stage=bundle.card["stage"],
        case_policy=bundle.case_policy,
        tfidf_lowercase=bundle.model.word.lowercase,
        inference_mode="review_only",
        labels=list(LABELS),
        label_definitions_vi=LABELS_VI,
        preprocessing="project_light_v2",
        segmenter=segmenter_version,
        calibration=CalibrationInfo(applied=False, temperature=1.0),
        test_evaluated=False,
        production_release=False,
        context_used=False,
        limits={
            "review_codepoints": 3_000,
            "description_codepoints": 20_000,
            "category_codepoints": 100,
            "body_bytes": MAX_ANALYZE_BODY,
            "batch_file_bytes": MAX_BATCH_FILE_BYTES,
            "batch_max_rows": MAX_BATCH_ROWS,
        },
        rate_limits={
            "analyze": "20 requests/minute/direct peer",
            "explain": "4 requests/minute/direct peer",
            "batch": "2 requests/5 minutes/direct peer",
            "product_import": "1 request/10 seconds/direct peer",
        },
        warnings=["M1_UNCALIBRATED_SMOKE", "NOT_A_G5_RELEASE_BUNDLE"],
        capabilities={"explain": False, "product_import": product_import, "batch": True},
        limitations=list(LIMITATIONS_VI),
        model_card={
            "status": "legacy_smoke",
            "datasets": DATASETS_METADATA,
            "metric_definitions_vi": METRIC_DEFINITIONS_VI,
        },
    )


def _neural_model_info(
    bundle: NeuralBundle,
    segmenter: Segmenter,
    *,
    threshold: float,
    product_import: bool = False,
) -> ModelInfo:
    released = bundle.card["stage"] == RELEASE_STAGE
    preprocess = read_json(bundle.root / "preprocess.json")
    return ModelInfo(
        bundle_id=bundle.bundle_id, model_id="M4", stage=RELEASE_STAGE if released else CANDIDATE_STAGE, case_policy=None,
        tfidf_lowercase=None, inference_mode="review_only", labels=list(LABELS),
        label_definitions_vi=LABELS_VI, preprocessing="project_light_v2",
        segmenter=str(segmenter.config["version"]), calibration=CalibrationInfo(
            applied=True, temperature=bundle.card["calibration"]["M4"]["T"],
        ),
        test_evaluated=released, production_release=False, context_used=False,
        insight_model_id="I2", insight_threshold=threshold,
        backbone=bundle.card["backbone"], window_policy=preprocess["windows"],
        aspect_definitions_vi=ASPECT_NAMES,
        label_definitions_en={
            "NO-SPAM": "Product review", "SPAM-1": "Misleading or promotional content",
            "SPAM-2": "Brand, seller or delivery only", "SPAM-3": "No meaningful review content",
        },
        aspect_definitions_en={
            "SCREEN": "Screen", "CAMERA": "Camera", "FEATURES": "Features", "BATTERY": "Battery",
            "PERFORMANCE": "Performance", "STORAGE": "Storage", "DESIGN": "Design", "PRICE": "Price",
            "GENERAL": "General", "SER&ACC": "Service and accessories",
        },
        routing="routing_v1", relevance="relevance_v1", relevance_mode="display_only",
        aggregation="aggregate_v1", m_min=2, test_status="evaluated" if released else "pending_g4",
        test_metrics=bundle.card["test_metrics"],
        limits={
            "review_codepoints": 3_000, "description_codepoints": 20_000, "category_codepoints": 100,
            "body_bytes": MAX_ANALYZE_BODY, "explain_max_words": 128, "product_reviews": 100,
            "product_total_review_codepoints": 100_000, "product_body_bytes": MAX_PRODUCT_BODY,
            "product_import_reviews": 50, "batch_file_bytes": MAX_BATCH_FILE_BYTES,
            "batch_max_rows": MAX_BATCH_ROWS,
        },
        rate_limits={
            "analyze": "20 requests/minute/direct peer",
            "explain": "4 requests/minute/direct peer",
            "batch": "2 requests/5 minutes/direct peer",
            "product": "3 requests/minute/direct peer",
            "product_import": "1 request/10 seconds/direct peer",
        },
        warnings=[] if released else ["NOT_A_G5_RELEASE_BUNDLE"],
        capabilities={"explain": True, "product_import": product_import, "batch": True},
        limitations=list(LIMITATIONS_VI),
        model_card=build_neural_model_card(bundle),
    )


def _load_neural(app: FastAPI, path: Path, *, candidate: bool) -> None:
    from reviewtrust.serving.neural import NeuralInference

    bundle = verify_neural_bundle(path, allow_candidate=candidate)
    resources = bundle.root / SEGMENTER_DIR
    config = bundle.root / SEGMENTER_CONFIG
    if bundle.serving_segmenter:
        from reviewtrust.text.segment import _jvm_resource_directory, load_segmenter_config

        config = bundle.root / SERVING_SEGMENTER_CONFIG
        resources = _jvm_resource_directory(resources, {**load_segmenter_config(config)["files"], **SERVING_JAVA})
    segmenter = Segmenter(config, resource_dir=resources)
    app.state.segmenter = segmenter
    inference = NeuralInference.load(bundle, segmenter)
    lexicon = load_reviewed_lexicon(bundle.root / "lexicon_v1.yaml")
    types, mode = load_matchgate_policy(bundle.root)
    if lexicon is None or mode != "display_only":
        raise ValueError("Invalid bundled MatchGate resources.")
    reports = ProductReportService(
        inference.predict, lambda text: segmenter.segment(segmenter.normalize_tone(text)),
        lexicon, bundle_id=bundle.bundle_id, model_id="M4", types=types, mode=mode,
        insight=inference.evidence, insight_model_id="I2", context_warning=inference.context_warning,
    )
    warm_text = "Pin dùng tốt, nhưng màn hình hơi tối."
    inference.predict(warm_text)
    inference.evidence(warm_text)
    reports.build(ProductRequest.model_validate({
        "product": {"name": "Điện thoại mẫu"}, "reviews": [{"text": warm_text}],
    }), "startup")
    app.state.product_reports = reports
    app.state.bundle = bundle
    app.state.inference = inference
    app.state.model_info = _neural_model_info(
        bundle, segmenter, threshold=inference.threshold,
        product_import=bool(getattr(app.state, "product_import_enabled", False)),
    )


def create_app(
    bundle_dir: str | Path | None = None,
    *,
    bundle_mode: str | None = None,
    enable_product_import: bool | None = None,
) -> FastAPI:
    """Select the startup profile and bundle independently of requests."""
    configured = Path(bundle_dir) if bundle_dir is not None else None

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.ready = False
        app.state.bundle = None
        app.state.inference = None
        app.state.product_reports = None
        app.state.segmenter = None
        app.state.model_info = None
        selected = configured
        try:
            try:
                mode = bundle_mode if bundle_mode is not None else os.environ.get("VIETTRUST_BUNDLE_MODE", "release")
                if selected is None:
                    environment_path = os.environ.get("VIETTRUST_BUNDLE")
                    selected = Path(environment_path) if environment_path else None
                if mode in {"candidate", "release"}:
                    if selected is None:
                        raise ValueError("A neural bundle path is required.")
                    startup = asyncio.create_task(
                        asyncio.to_thread(_load_neural, app, selected, candidate=mode == "candidate")
                    )
                    app.state.inference_gate.track(startup)
                    async with asyncio.timeout(NEURAL_STARTUP_TIMEOUT_SECONDS):
                        await asyncio.shield(startup)
                elif mode == "legacy":
                    startup = asyncio.create_task(_load_legacy(app, selected or default_bundle_path()))
                    app.state.inference_gate.track(startup)
                    await asyncio.shield(startup)
                else:
                    raise ValueError("Unknown bundle startup profile.")
                app.state.ready = True
            except Exception:  # noqa: BLE001 -- startup errors can contain internal paths.
                logger.error(
                    "request_id=startup route=lifespan status=503 duration_ms=0 bundle_id=none code=NOT_READY"
                )
            yield
        finally:
            app.state.ready = False
            await app.state.inference_gate.drain()
            segmenter = app.state.segmenter
            close = getattr(segmenter, "close", None)
            if callable(close):
                try:
                    await asyncio.to_thread(close)
                except Exception:  # noqa: BLE001 -- shutdown must not disclose Java details.
                    logger.error(
                        "request_id=shutdown route=lifespan status=500 duration_ms=0 "
                        "bundle_id=none code=INFERENCE_FAILED"
                    )
            app.state.inference = None
            app.state.product_reports = None
            app.state.segmenter = None
            app.state.bundle = None
            app.state.model_info = None

    async def _load_legacy(app: FastAPI, selected: Path) -> None:
        bundle = await asyncio.to_thread(load_bundle, selected)
        segmenter = await asyncio.to_thread(Segmenter)
        app.state.segmenter = segmenter
        inference = InferenceService(bundle, segmenter)
        warmup = asyncio.create_task(asyncio.to_thread(inference.warm_up))
        app.state.inference_gate.track(warmup)
        async with asyncio.timeout(ANALYZE_TIMEOUT_SECONDS):
            await asyncio.shield(warmup)
        lexicon = await asyncio.to_thread(load_reviewed_lexicon, _ROOT / "configs/insight/lexicon_v1.yaml")
        if lexicon is None:
            raise ValueError("Product reports require a reviewed I0 lexicon.")
        product_types, match_mode = await asyncio.to_thread(load_matchgate_policy, _ROOT / "configs/relevance")
        app.state.product_reports = ProductReportService(
            inference.predict, lambda text: segmenter.segment(segmenter.normalize_tone(text)),
            lexicon, bundle_id=bundle.bundle_id, model_id=bundle.card["model_id"],
            types=product_types, mode=match_mode,
        )
        app.state.bundle = bundle
        app.state.segmenter = segmenter
        app.state.inference = inference
        app.state.model_info = _model_info(
            bundle, segmenter, product_import=bool(getattr(app.state, "product_import_enabled", False)),
        )

    app = FastAPI(
        title="VietTrust API",
        version="4.2.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.state.product_import_enabled = (
        enable_product_import if enable_product_import is not None else is_product_import_enabled()
    )
    app.state.rate_limiter = RateLimiter()
    app.state.explain_rate_limiter = RateLimiter(limit=4, window_seconds=60.0)
    app.state.batch_rate_limiter = RateLimiter(limit=2, window_seconds=300.0)
    app.state.product_rate_limiter = RateLimiter(limit=3)
    app.state.import_rate_limiter = RateLimiter(limit=1, window_seconds=10.0)
    app.state.product_importer = TikiProductImporter()
    app.state.inference_gate = InferenceGate()

    @app.middleware("http")
    async def request_metadata(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = str(uuid4())
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:  # noqa: BLE001 -- exception details can contain submitted text.
            response = error_response(ApiError("INFERENCE_FAILED"), _request_id(request))
            response.headers["X-Error-Code"] = "INFERENCE_FAILED"
        for name, value in SECURITY_HEADERS.items():
            response.headers[name] = value
        response.headers["X-Request-ID"] = request.state.request_id
        duration_ms = max(0, round((time.perf_counter() - started) * 1000))
        code = "none"
        if response.status_code >= 400 and response.headers.get("content-type", "").startswith(
            "application/json"
        ):
            code = response.headers.get("X-Error-Code", "error")
        bundle = getattr(app.state, "bundle", None)
        bundle_id = bundle.bundle_id if bundle is not None else "none"
        route = getattr(request.scope.get("route"), "path", "unmatched")
        logger.info(
            "request_id=%s route=%s status=%s duration_ms=%s bundle_id=%s code=%s",
            request.state.request_id,
            route,
            response.status_code,
            duration_ms,
            bundle_id,
            code,
        )
        return response

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, error: ApiError) -> JSONResponse:
        response = error_response(error, _request_id(request))
        response.headers["X-Error-Code"] = error.code
        return response

    @app.exception_handler(RequestValidationError)
    async def handle_framework_validation(request: Request, _: RequestValidationError) -> JSONResponse:
        response = error_response(ApiError("INVALID_TYPE"), _request_id(request))
        response.headers["X-Error-Code"] = "INVALID_TYPE"
        return response

    @app.get("/healthz")
    async def health() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
    async def openapi_docs() -> str:
        """Serve a same-origin OpenAPI viewer without a runtime CDN."""
        return DOCS_HTML

    @app.get("/docs/app.js", response_class=PlainTextResponse, include_in_schema=False)
    async def openapi_docs_script() -> Response:
        return Response(DOCS_JS, media_type="application/javascript")

    @app.get("/docs/style.css", response_class=PlainTextResponse, include_in_schema=False)
    async def openapi_docs_style() -> Response:
        return Response(DOCS_CSS, media_type="text/css")

    @app.get("/readyz")
    async def readiness() -> dict[str, str]:
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        bundle: LoadedBundle | NeuralBundle = app.state.bundle
        return {"status": "ready", "bundle_id": bundle.bundle_id}

    @app.get("/api/v1/model", response_model=ModelInfo, response_model_exclude_unset=True)
    async def model_info() -> ModelInfo:
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        info: ModelInfo = app.state.model_info
        return info

    @app.post(
        "/api/v1/analyze",
        response_model=AnalyzeResponse,
        response_model_exclude_unset=True,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": AnalyzeRequest.model_json_schema()}},
            }
        },
    )
    async def analyze(request: Request) -> AnalyzeResponse:
        t_req_start = time.perf_counter()
        _require_json(request)
        await app.state.rate_limiter.check(_peer_key(request))
        body = await _read_limited_body(request)
        payload = _parse_request(body)
        t_val_ms = (time.perf_counter() - t_req_start) * 1000.0
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        service = app.state.inference
        info: ModelInfo = app.state.model_info
        context_supplied = payload.product_description is not None or payload.product_category is not None
        include_trace = _wants_trace(request)
        trace_timings: dict[str, float] = {}
        trace_meta: dict[str, Any] = {"preprocess_measured": False}

        def predict(_deadline: float) -> dict[str, object]:
            t_total = time.perf_counter()
            result: dict[str, object]
            if info.model_id == "M4":
                if include_trace and hasattr(service, "prepare_review") and hasattr(service, "predict_prepared"):
                    t_pre = time.perf_counter()
                    prepared = service.prepare_review(payload.review_text)
                    trace_timings["preprocess_ms"] = (time.perf_counter() - t_pre) * 1000.0
                    trace_meta["preprocess_measured"] = True
                    trace_meta["preprocess_scope"] = "project_light_v2 + tone_v1 + RDRSegmenter + PhoBERT BPE"
                    trace_meta["review_tokens"] = len(prepared.encoded.input_ids)
                    trace_meta["review_truncated"] = bool(prepared.encoded.truncated)
                    t_inf = time.perf_counter()
                    pred_out, _ = service.predict_prepared(prepared)
                    result = cast(dict[str, object], pred_out)
                    trace_timings["guard_ms"] = (time.perf_counter() - t_inf) * 1000.0
                    result["timing_ms"] = max(0, round((time.perf_counter() - t_total) * 1000))
                else:
                    t_inf = time.perf_counter()
                    result = cast(dict[str, object], service.predict(payload.review_text))
                    trace_timings["guard_ms"] = (time.perf_counter() - t_inf) * 1000.0
                result["warnings"] = [
                    service.context_warning(payload.product_description), *cast(list[str], result["warnings"]),
                ]
                return result

            if include_trace and hasattr(service, "prepare") and hasattr(service, "predict_prepared"):
                t_pre = time.perf_counter()
                prepared_m1 = service.prepare(payload.review_text)
                trace_timings["preprocess_ms"] = (time.perf_counter() - t_pre) * 1000.0
                trace_meta["preprocess_measured"] = True
                trace_meta["preprocess_scope"] = "project_light_v2 + tone_v1 + RDRSegmenter"
                trace_meta["normalized_codepoints"] = len(prepared_m1.light_text)
                trace_meta["changed"] = prepared_m1.light_text != payload.review_text
                t_inf = time.perf_counter()
                result = cast(
                    dict[str, object],
                    service.predict_prepared(prepared_m1, context_supplied=context_supplied),
                )
                trace_timings["guard_ms"] = (time.perf_counter() - t_inf) * 1000.0
                result["timing_ms"] = max(0, round((time.perf_counter() - t_total) * 1000))
                return result

            t_inf = time.perf_counter()
            result = cast(
                dict[str, object],
                service.predict(payload.review_text, context_supplied=context_supplied),
            )
            trace_timings["guard_ms"] = (time.perf_counter() - t_inf) * 1000.0
            return result

        try:
            result = await _run_worker(
                app.state.inference_gate, ANALYZE_TIMEOUT_SECONDS,
                predict,
            )
        except ReviewInputError as exc:
            raise ApiError(exc.code) from None
        except ApiError:
            raise
        except TimeoutError:
            raise ApiError("TIMEOUT", retryable=True) from None
        except Exception:  # noqa: BLE001 -- model and Java errors can disclose input or paths.
            raise ApiError("INFERENCE_FAILED") from None

        trace_obj: ExecutionTrace | None = None
        if include_trace:
            t_rt = time.perf_counter()
            probs_map = cast(dict[str, float], result["probabilities"])
            routed = route_v1([probs_map[label] for label in LABELS])
            route_ms = (time.perf_counter() - t_rt) * 1000.0
            total_ms = (time.perf_counter() - t_req_start) * 1000.0
            pre_measured = bool(trace_meta.get("preprocess_measured"))
            if pre_measured and info.model_id == "M4":
                pre_summary = (
                    f"Chạy một lần project_light_v2, chuẩn hóa dấu, tách từ và mã hóa {result.get('review_tokens')} token "
                    f"(cắt độ dài: {'có' if result.get('review_truncated') else 'không'})."
                )
                pre_details: dict[str, Any] = {
                    "input_codepoints": len(payload.review_text),
                    "scope": str(trace_meta.get("preprocess_scope", "")),
                    "review_tokens": cast(int | None, result.get("review_tokens")),
                    "review_truncated": bool(result.get("review_truncated", False)),
                    "single_pass_shared_with_inference": True,
                }
                pre_component = "reviewtrust.serving.neural.NeuralInference.prepare_review"
            elif pre_measured:
                pre_summary = (
                    f"Chạy một lần project_light_v2 (còn {int(trace_meta.get('normalized_codepoints', 0))} ký tự), "
                    "chuẩn hóa dấu và tách từ cho M1."
                )
                pre_details = {
                    "input_codepoints": len(payload.review_text),
                    "normalized_codepoints": int(trace_meta.get("normalized_codepoints", 0)),
                    "changed": bool(trace_meta.get("changed", False)),
                    "scope": str(trace_meta.get("preprocess_scope", "")),
                    "single_pass_shared_with_inference": True,
                }
                pre_component = "reviewtrust.serving.inference.prepare_m1_review"
            else:
                pre_summary = "Tích hợp trong bước suy luận ReviewGuard, không đo riêng."
                pre_details = {
                    "input_codepoints": len(payload.review_text),
                    "measured_separately": False,
                }
                pre_component = "reviewtrust.text.normalize.project_light_v2"
            trace_obj = ExecutionTrace(
                source="ACTUAL_EXECUTION",
                endpoint="/api/v1/analyze",
                execution_model="sequential_single_review",
                timing_note=(
                    "Mỗi bước được đo đúng một lần trong cùng lượt xử lý yêu cầu. "
                    "Bước hiệu chỉnh nhiệt độ được tích hợp ngay trong phép tính đầu ra ReviewGuard nên không đo riêng."
                ),
                total_ms=round(total_ms, 2),
                stages=[
                    TraceStage(
                        id="validation",
                        label="Kiểm tra hợp lệ & giới hạn độ dài",
                        status="completed",
                        duration_ms=round(t_val_ms, 2),
                        timing_scope="measured",
                        component="reviewtrust.serving.app.analyze",
                        summary=f"Review {len(payload.review_text)} ký tự; ngữ cảnh SP kèm theo: {'có' if context_supplied else 'không'}.",
                        details={
                            "review_codepoints": len(payload.review_text),
                            "context_supplied": context_supplied,
                        },
                    ),
                    TraceStage(
                        id="preprocessing",
                        label="Tiền xử lý & mã hóa đầu vào",
                        status="completed",
                        duration_ms=round(trace_timings["preprocess_ms"], 2) if pre_measured else None,
                        timing_scope="measured" if pre_measured else "fused_unmeasured",
                        component=pre_component,
                        summary=pre_summary,
                        details=pre_details,
                    ),
                    TraceStage(
                        id="guard_inference",
                        label=f"Suy luận ReviewGuard ({info.model_id})",
                        status="completed",
                        duration_ms=round(trace_timings.get("guard_ms", 0.0), 2),
                        timing_scope="measured",
                        component=f"ReviewGuard:{info.model_id}",
                        summary=(
                            f"Chấm xác suất 4 lớp ở chế độ review_only"
                            f"{' (bao gồm hiệu chỉnh nhiệt độ tích hợp)' if info.calibration.applied else ''}; "
                            f"tokens={result.get('review_tokens')}, "
                            f"cắt độ dài={'có' if result.get('review_truncated') else 'không'}."
                        ),
                        details={
                            "model_id": info.model_id,
                            "inference_mode": "review_only",
                            "review_tokens": cast(int | None, result.get("review_tokens")),
                            "review_truncated": bool(result.get("review_truncated", False)),
                            "includes_fused_calibration": info.calibration.applied,
                        },
                    ),
                    TraceStage(
                        id="calibration",
                        label="Hiệu chỉnh nhiệt độ (Temperature Scaling)",
                        status="completed" if info.calibration.applied else "skipped",
                        duration_ms=None,
                        timing_scope="fused_unmeasured" if info.calibration.applied else "skipped",
                        component="temperature_scaling_v1",
                        summary=(
                            f"Áp dụng T = {info.calibration.temperature:.6f} (tích hợp trong bước suy luận ReviewGuard, không đo riêng; giữ nguyên argmax)."
                            if info.calibration.applied
                            else "Không áp dụng hiệu chỉnh nhiệt độ ở cấu hình hiện tại (T = 1.0)."
                        ),
                        details={
                            "applied": info.calibration.applied,
                            "temperature": info.calibration.temperature,
                            "fused_in_guard_pass": info.calibration.applied,
                            "measured_separately": False,
                        },
                    ),
                    TraceStage(
                        id="routing",
                        label="Quyết định trạng thái & định tuyến routing_v1",
                        status="completed",
                        duration_ms=round(route_ms, 2),
                        timing_scope="measured",
                        component="reviewtrust.aggregation.routing.route_v1",
                        summary=f"Nhãn {routed.label}, trạng thái {routed.decision_state}, bucket {routed.bucket}.",
                        details={
                            "label": routed.label,
                            "decision_state": routed.decision_state,
                            "spam_probability": round(routed.spam_probability, 6),
                            "bucket": routed.bucket,
                        },
                    ),
                    TraceStage(
                        id="insight",
                        label="Trích xuất khía cạnh ReviewInsight",
                        status="skipped",
                        duration_ms=0.0,
                        timing_scope="skipped",
                        component="ReviewInsight",
                        summary="Bỏ qua: endpoint /api/v1/analyze chỉ chạy ReviewGuard cho 1 review.",
                        details={"reason": "single_review_endpoint_guard_only"},
                    ),
                    TraceStage(
                        id="matchgate",
                        label="Kiểm tra đúng sản phẩm MatchGate",
                        status="skipped",
                        duration_ms=0.0,
                        timing_scope="skipped",
                        component="MatchGate:relevance_v1",
                        summary="Bỏ qua: MatchGate chỉ chạy trong pipeline báo cáo sản phẩm /api/v1/product/analyze.",
                        details={"reason": "single_review_endpoint_guard_only"},
                    ),
                ],
            )
        return _build_analyze_response(_request_id(request), info, result, trace=trace_obj)

    @app.post(
        "/api/v1/explain",
        response_model=ExplainResponse,
        response_model_exclude_unset=True,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": AnalyzeRequest.model_json_schema()}},
            }
        },
    )
    async def explain(request: Request) -> ExplainResponse:
        _require_json(request)
        await app.state.explain_rate_limiter.check(_peer_key(request))
        body = await _read_limited_body(request)
        payload = _parse_request(body)
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        service = app.state.inference
        info: ModelInfo = app.state.model_info
        context_supplied = payload.product_description is not None or payload.product_category is not None
        started = time.perf_counter()
        baseline_holder: dict[str, Any] = {}

        def _record_baseline(baseline: dict[str, object], prepared: PreparedReview, probs: Any) -> None:
            baseline_holder["snapshot"] = (dict(baseline), prepared, probs)

        def run_explain(deadline: float) -> tuple[dict[str, object], dict[str, object]]:
            if info.model_id == "M4":
                return cast(
                    tuple[dict[str, object], dict[str, object]],
                    service.explain(
                        payload.review_text,
                        product_description=payload.product_description,
                        deadline=deadline,
                        on_baseline=_record_baseline,
                    ),
                )
            legacy_result: dict[str, object] = service.predict(payload.review_text, context_supplied=context_supplied)
            probs_map = cast(dict[str, float], legacy_result["probabilities"])
            probs = np.array([probs_map[label] for label in LABELS], dtype=np.float64)
            target, baseline_prob = explanation_target(
                probs, str(legacy_result["label"]), str(legacy_result["decision_state"]),
            )
            explanation_obj = unavailable_explanation(
                reason="UNSUPPORTED_MODEL",
                target=target,
                baseline_probability=baseline_prob,
                display_text=None,
                eligible_words=0,
            )
            return legacy_result, explanation_obj

        try:
            baseline_result, explanation_data = await _run_worker(
                app.state.inference_gate, EXPLAIN_TIMEOUT_SECONDS, run_explain,
            )
        except ReviewInputError as exc:
            raise ApiError(exc.code) from None
        except ApiError:
            raise
        except TimeoutError:
            snapshot = baseline_holder.get("snapshot")
            if snapshot is None:
                raise ApiError("TIMEOUT", retryable=True) from None
            snap_baseline, prepared, probs = snapshot
            baseline_result = dict(snap_baseline)
            baseline_result["timing_ms"] = round((time.perf_counter() - started) * 1000)
            target, baseline_prob = explanation_target(
                probs, str(baseline_result["label"]), str(baseline_result["decision_state"]),
            )
            explanation_data = unavailable_explanation(
                reason="TIMEOUT",
                target=target,
                baseline_probability=baseline_prob,
                display_text=prepared.display_text,
                eligible_words=len(prepared.eligible_word_indices),
            )
        except Exception:  # noqa: BLE001 -- model and Java errors can disclose input or paths.
            raise ApiError("INFERENCE_FAILED") from None

        base = _build_analyze_response(_request_id(request), info, baseline_result)
        return ExplainResponse(
            **base.model_dump(exclude_unset=True),
            explanation=Explanation.model_validate(explanation_data),
        )

    product_schema = ProductRequest.model_json_schema(ref_template="#/components/schemas/{model}")
    product_components = product_schema.pop("$defs", {})
    default_openapi = app.openapi

    def openapi() -> dict[str, Any]:
        """Register models for the product body that the route parses manually."""
        schema = default_openapi()
        components = schema.setdefault("components", {}).setdefault("schemas", {})
        for name, definition in product_components.items():
            if components.setdefault(name, definition) != definition:
                raise ValueError("Conflicting product OpenAPI component.")
        return schema

    app.openapi = openapi  # type: ignore[method-assign]

    @app.post(
        "/api/v1/product/analyze",
        response_model=ProductResponse,
        response_model_exclude_unset=True,
        openapi_extra={"requestBody": {"required": True, "content": {
            "application/json": {"schema": product_schema},
        }}},
    )
    async def analyze_product(request: Request) -> ProductResponse:
        _require_json(request)
        await app.state.product_rate_limiter.check(_peer_key(request))
        value = _parse_json(await _read_limited_body(request, MAX_PRODUCT_BODY))
        if isinstance(value.get("reviews"), list) and len(value["reviews"]) > 100:
            raise ApiError("TOO_MANY_REVIEWS")
        try:
            payload = ProductRequest.model_validate(value)
        except ValidationError as exc:
            errors = exc.errors(include_input=False, include_url=False)
            if any(error["type"] == "extra_forbidden" for error in errors):
                raise ApiError("UNKNOWN_FIELD") from None
            if any(error["type"] == "string_too_long" for error in errors):
                raise ApiError("TEXT_TOO_LONG") from None
            raise ApiError("INVALID_TYPE") from None
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        service: ProductReportService = app.state.product_reports
        include_trace = _wants_trace(request)
        try:
            result = await _run_worker(
                app.state.inference_gate, PRODUCT_TIMEOUT_SECONDS,
                lambda deadline: service.build(
                    payload, _request_id(request), deadline=deadline, include_trace=include_trace,
                ),
            )
            return ProductResponse.model_validate(result)
        except TimeoutError:
            raise ApiError("TIMEOUT", retryable=True) from None

    @app.post(
        "/api/v1/product/import",
        response_model=ProductImportResponse,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": ProductImportRequest.model_json_schema()}},
            }
        },
    )
    async def import_product(request: Request) -> ProductImportResponse:
        if not app.state.product_import_enabled:
            raise ApiError("FEATURE_DISABLED")
        _require_json(request)
        await app.state.import_rate_limiter.check(_peer_key(request))
        value = _parse_json(await _read_limited_body(request, MAX_ANALYZE_BODY))
        try:
            payload = ProductImportRequest.model_validate(value)
        except ValidationError as exc:
            errors = exc.errors(include_input=False, include_url=False)
            if any(error["type"] == "extra_forbidden" for error in errors):
                raise ApiError("UNKNOWN_FIELD") from None
            if any(error["type"] == "string_too_long" for error in errors):
                raise ApiError("UNSUPPORTED_URL") from None
            raise ApiError("INVALID_TYPE") from None
        importer: TikiProductImporter = app.state.product_importer
        try:
            data = await importer.import_product(payload.product_url)
            return ProductImportResponse.model_validate(data)
        except ApiError:
            raise
        except Exception:  # noqa: BLE001 -- upstream payloads must never leak details.
            raise ApiError("LOOKUP_FAILED") from None

    @app.post(
        "/api/v1/batch",
        response_model=BatchResponse,
        responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}},
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "multipart/form-data": {
                        "schema": {
                            "type": "object",
                            "required": ["file"],
                            "properties": {"file": {"type": "string", "format": "binary"}},
                        }
                    }
                },
            }
        },
    )
    async def batch_analyze(request: Request) -> Response:
        content_type = request.headers.get("content-type", "")
        if content_type.split(";", 1)[0].strip().lower() != "multipart/form-data":
            raise ApiError("UNSUPPORTED_MEDIA_TYPE")
        await app.state.batch_rate_limiter.check(_peer_key(request))
        raw_bytes = await _read_batch_upload(request)
        parsed = parse_batch_csv(raw_bytes)
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        service = app.state.inference
        info: ModelInfo = app.state.model_info
        try:
            computed = await _run_worker(
                app.state.inference_gate,
                BATCH_TIMEOUT_SECONDS,
                lambda deadline: execute_batch(parsed, service, model_id=info.model_id, deadline=deadline),
            )
        except ApiError:
            raise
        except TimeoutError:
            raise ApiError("TIMEOUT", retryable=True) from None
        except Exception:  # noqa: BLE001 -- model and Java errors can disclose input or paths.
            raise ApiError("INFERENCE_FAILED") from None

        validated = BatchResponse.model_validate({
            "request_id": _request_id(request),
            "bundle_id": info.bundle_id,
            "model_id": info.model_id,
            "calibration": info.calibration.model_dump(),
            **computed,
        })
        if _wants_csv(request):
            csv_body = render_batch_csv(computed["rows"])
            return Response(
                content=csv_body,
                media_type="text/csv; charset=utf-8",
                headers={"Content-Disposition": 'attachment; filename="viettrust-batch.csv"'},
            )
        return JSONResponse(content=validated.model_dump())

    @app.get("/", include_in_schema=False)
    async def trial_home() -> FileResponse:
        return FileResponse(_ROOT / "web/index.html")

    # Mount last: API routes retain their error handling and lifecycle.
    web_root = Path(__file__).resolve().parents[3] / "web"
    app.mount("/", _WebStaticFiles(directory=web_root, html=False, follow_symlink=False), name="web")
    return app
