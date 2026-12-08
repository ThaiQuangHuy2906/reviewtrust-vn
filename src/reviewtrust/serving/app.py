"""FastAPI application factory for the temporary B04 M1 review service."""

import asyncio
import json
import logging
import os
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, TypeVar
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from reviewtrust.aggregation.resources import load_matchgate_policy
from reviewtrust.constants import LABELS
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.product.report import ProductReportService
from reviewtrust.serving.bundle import LoadedBundle, default_bundle_path, load_bundle
from reviewtrust.serving.errors import ApiError, ReviewInputError, error_response
from reviewtrust.serving.inference import (
    LABELS_VI,
    InferenceService,
)
from reviewtrust.serving.openapi_docs import DOCS_CSS, DOCS_HTML, DOCS_JS
from reviewtrust.serving.ratelimit import InferenceGate, RateLimiter
from reviewtrust.serving.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    CalibrationInfo,
    Diagnostics,
    ModelInfo,
    ProductRequest,
    ProductResponse,
)
from reviewtrust.text.segment import Segmenter

MAX_ANALYZE_BODY = 256 * 1024
ANALYZE_TIMEOUT_SECONDS = 30.0
PRODUCT_TIMEOUT_SECONDS = 90.0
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


async def _run_worker(gate: InferenceGate, timeout: float, work: Callable[[], T]) -> T:
    async with gate.slot() as lease:
        worker = asyncio.create_task(asyncio.to_thread(work))
        gate.track(worker)
        try:
            return await asyncio.wait_for(asyncio.shield(worker), timeout=timeout)
        except (TimeoutError, asyncio.CancelledError):
            lease.release_when_done(worker)
            raise


def _peer_key(request: Request) -> str:
    """Use only the direct peer. B04 does not trust forwarding headers."""
    return request.client.host if request.client is not None else "unknown-peer"


def _model_info(bundle: LoadedBundle, segmenter: Segmenter) -> ModelInfo:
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
        },
        rate_limits={"analyze": "20 requests/minute/direct peer"},
        warnings=["M1_UNCALIBRATED_SMOKE", "NOT_A_G5_RELEASE_BUNDLE"],
    )


def create_app(bundle_dir: str | Path | None = None) -> FastAPI:
    """Create the B04 app; choose its only bundle from startup configuration."""
    configured = Path(bundle_dir) if bundle_dir is not None else None

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.ready = False
        app.state.bundle = None
        app.state.inference = None
        app.state.product_reports = None
        app.state.segmenter = None
        selected = configured
        try:
            if selected is None:
                environment_path = os.environ.get("VIETTRUST_BUNDLE")
                selected = Path(environment_path) if environment_path else default_bundle_path()
            bundle = await asyncio.to_thread(load_bundle, selected)
            segmenter = await asyncio.to_thread(Segmenter)
            app.state.segmenter = segmenter
            inference = InferenceService(bundle, segmenter)
            warmup = asyncio.create_task(asyncio.to_thread(inference.warm_up))
            app.state.inference_gate.track(warmup)
            await asyncio.wait_for(
                asyncio.shield(warmup), timeout=ANALYZE_TIMEOUT_SECONDS
            )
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
            app.state.ready = True
        except Exception:  # noqa: BLE001 -- startup errors can contain internal paths.
            logger.error(
                "request_id=startup route=lifespan status=503 duration_ms=0 bundle_id=none code=NOT_READY"
            )
        try:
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

    app = FastAPI(
        title="VietTrust B04 M1 API",
        version="4.2.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    app.state.rate_limiter = RateLimiter()
    app.state.product_rate_limiter = RateLimiter(limit=3)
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
        bundle: LoadedBundle = app.state.bundle
        return {"status": "ready", "bundle_id": bundle.bundle_id}

    @app.get("/api/v1/model", response_model=ModelInfo)
    async def model_info(request: Request) -> ModelInfo:
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        bundle: LoadedBundle = app.state.bundle
        segmenter: Segmenter = app.state.segmenter
        return _model_info(bundle, segmenter)

    @app.post(
        "/api/v1/analyze",
        response_model=AnalyzeResponse,
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {"application/json": {"schema": AnalyzeRequest.model_json_schema()}},
            }
        },
    )
    async def analyze(request: Request) -> AnalyzeResponse:
        _require_json(request)
        await app.state.rate_limiter.check(_peer_key(request))
        body = await _read_limited_body(request)
        payload = _parse_request(body)
        if not app.state.ready:
            raise ApiError("NOT_READY", retryable=True)
        service: InferenceService = app.state.inference
        context_supplied = payload.product_description is not None or payload.product_category is not None
        try:
            result = await _run_worker(
                app.state.inference_gate, ANALYZE_TIMEOUT_SECONDS,
                lambda: service.predict(payload.review_text, context_supplied=context_supplied),
            )
        except ReviewInputError as exc:
            raise ApiError(exc.code) from None
        except ApiError:
            raise
        except TimeoutError:
            raise ApiError("TIMEOUT", retryable=True) from None
        except Exception:  # noqa: BLE001 -- model and Java errors can disclose input or paths.
            raise ApiError("INFERENCE_FAILED") from None
        prediction = {
            key: result[key]
            for key in ("label", "label_vi", "decision_state", "probabilities", "spam_probability")
        }
        bundle: LoadedBundle = app.state.bundle
        return AnalyzeResponse(
            request_id=_request_id(request),
            bundle_id=bundle.bundle_id,
            model_id=bundle.card["model_id"],
            inference_mode="review_only",
            calibration=CalibrationInfo(applied=False, temperature=1.0),
            prediction=prediction,  # type: ignore[arg-type]
            diagnostics=Diagnostics(
                review_tokens=None,
                review_truncated=False,
                description_windows_total=None,
                description_windows_used=None,
                description_token_coverage=None,
            ),
            warnings=result["warnings"],  # type: ignore[arg-type]
            timing_ms=result["timing_ms"],  # type: ignore[arg-type]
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
        try:
            result = await _run_worker(
                app.state.inference_gate, PRODUCT_TIMEOUT_SECONDS,
                lambda: service.build(payload, _request_id(request)),
            )
            return ProductResponse.model_validate(result)
        except TimeoutError:
            raise ApiError("TIMEOUT", retryable=True) from None

    @app.get("/", include_in_schema=False)
    async def trial_home() -> FileResponse:
        return FileResponse(_ROOT / "web/index.html")

    # Mount last: API routes retain their error handling and lifecycle.
    web_root = Path(__file__).resolve().parents[3] / "web"
    app.mount("/", StaticFiles(directory=web_root, html=False, follow_symlink=False), name="web")
    return app
