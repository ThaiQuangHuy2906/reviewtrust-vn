"""API contract tests with a tiny M1 bundle and controlled segmenter."""

import asyncio
import hashlib
import json
import logging
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

import reviewtrust.serving.app as app_module
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1
from reviewtrust.serving.app import MAX_ANALYZE_BODY, create_app
from reviewtrust.serving.errors import ApiError
from reviewtrust.serving.ratelimit import InferenceGate

_ROOT = Path(__file__).resolve().parents[1]
_D05_FILES = (
    "configs/text/segmenter.yaml",
    "configs/text/tone_v1.yaml",
    "src/reviewtrust/text/normalize.py",
    "src/reviewtrust/text/segment.py",
)


def runtime_metadata() -> dict[str, object]:
    """Return the production identity fields expected by the B04 loader."""
    return {
        "C": 2.0,
        "seed": 42,
        "train_rows": 14_284,
        "training_partition": "synthetic",
        "execution_identity": {
            "source_files": {
                relative: hashlib.sha256((_ROOT / relative).read_bytes()).hexdigest()
                for relative in _D05_FILES
            }
        },
    }


class FakeSegmenter:
    """Deterministic D05 boundary for API tests."""

    loads = 0
    calls = 0
    seen: ClassVar[list[str]] = []

    def __init__(self) -> None:
        type(self).loads += 1
        self.config = {"version": "segmenter_v2"}

    def normalize_tone(self, text: str) -> str:
        return text

    def segment(self, text: str) -> str:
        type(self).calls += 1
        type(self).seen.append(text)
        return text


@pytest.fixture
def bundle_dir(tmp_path: Path) -> Path:
    frame = pd.DataFrame(
        {
            "light_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
            "segmented_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
        }
    )
    model = make_classical("M1", C=2.0).fit(frame, list(range(4)) * 3)
    path = tmp_path / "bundle"
    export_m1(model, path, runtime_metadata())
    return path


@pytest.fixture
def client(bundle_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    FakeSegmenter.loads = 0
    FakeSegmenter.calls = 0
    FakeSegmenter.seen = []
    monkeypatch.setattr(app_module, "Segmenter", FakeSegmenter)
    with TestClient(create_app(bundle_dir, bundle_mode="legacy")) as test_client:
        yield test_client


def post(client: TestClient, payload: object):
    return client.post("/api/v1/analyze", content=json.dumps(payload), headers={"content-type": "application/json"})


def test_analyze_returns_full_m1_contract_and_security_headers(client: TestClient):
    response = post(client, {"review_text": "Pin dùng tốt 😊"})
    assert response.status_code == 200
    body = response.json()
    assert body["model_id"] == "M1"
    assert body["inference_mode"] == "review_only"
    assert body["calibration"] == {"applied": False, "temperature": 1.0}
    assert list(body["prediction"]["probabilities"]) == ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]
    assert sum(body["prediction"]["probabilities"].values()) == pytest.approx(1.0)
    assert body["prediction"]["spam_probability"] == pytest.approx(
        1.0 - body["prediction"]["probabilities"]["NO-SPAM"]
    )
    assert body["diagnostics"]["review_tokens"] is None
    assert body["diagnostics"]["review_truncated"] is False
    assert body["warnings"] == ["M1_UNCALIBRATED_SMOKE"]
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_context_is_ignored_without_changing_m1_probabilities(client: TestClient):
    plain = post(client, {"review_text": "lop1 pin tốt"}).json()
    contextual = post(
        client,
        {
            "review_text": "lop1 pin tốt",
            "product_description": "Mô tả sản phẩm khác hẳn.",
            "product_category": "Điện Tử",
        },
    ).json()
    assert contextual["prediction"]["probabilities"] == plain["prediction"]["probabilities"]
    assert contextual["warnings"] == ["M1_UNCALIBRATED_SMOKE", "CONTEXT_NOT_USED_M1"]


@pytest.mark.parametrize(
    ("payload", "code"),
    [
        ({"review_text": "tốt", "unknown": 1}, "UNKNOWN_FIELD"),
        ({"review_text": 7}, "INVALID_TYPE"),
        ({"review_text": None}, "INVALID_TYPE"),
        ({}, "INVALID_TYPE"),
        ({"review_text": "tốt", "product_description": 2}, "INVALID_TYPE"),
        ({"review_text": "tốt", "product_category": "x" * 101}, "TEXT_TOO_LONG"),
        ({"review_text": "tốt", "product_description": "x" * 20_001}, "TEXT_TOO_LONG"),
        ({"review_text": "x" * 3_001}, "TEXT_TOO_LONG"),
        ({"review_text": " \n\t &#32; "}, "EMPTY_REVIEW"),
    ],
)
def test_strict_schema_and_text_limits(client: TestClient, payload: object, code: str):
    response = post(client, payload)
    assert response.status_code == 422
    assert response.json()["code"] == code


@pytest.mark.parametrize("review", ["x" * 3_000, "😊", "12345", "!!!", "a\u0301", "&amp;"])
def test_codepoint_boundaries_and_nonletter_signals_are_valid(client: TestClient, review: str):
    assert post(client, {"review_text": review}).status_code == 200


def test_html_entity_is_decoded_exactly_once(client: TestClient):
    assert post(client, {"review_text": "&amp;amp;"}).status_code == 200
    assert FakeSegmenter.seen[-1] == "&amp;"


@pytest.mark.parametrize(
    "content",
    [
        b"{",
        b'{"review_text":"a","review_text":"b"}',
        b'{"review_text":NaN}',
        b"[]",
        b'{"review_text":"\xff"}',
        b'{"review_text":' + b'[' * 1500 + b'0' + b']' * 1500 + b'}',
    ],
)
def test_malformed_duplicate_nonstandard_and_non_utf8_json(client: TestClient, content: bytes):
    response = client.post(
        "/api/v1/analyze", content=content, headers={"content-type": "application/json"}
    )
    expected = "INVALID_TYPE" if content == b"[]" else "MALFORMED_JSON"
    assert response.json()["code"] == expected


def test_payload_limit_checks_header_and_chunked_stream(client: TestClient):
    oversized = b"x" * (MAX_ANALYZE_BODY + 1)
    response = client.post(
        "/api/v1/analyze",
        content=oversized,
        headers={"content-type": "application/json", "content-length": str(len(oversized))},
    )
    assert response.status_code == 413
    assert response.json()["code"] == "PAYLOAD_TOO_LARGE"

    def chunks() -> Iterator[bytes]:
        yield b'{"review_text":"'
        yield oversized
        yield b'"}'

    streamed = client.post(
        "/api/v1/analyze", content=chunks(), headers={"content-type": "application/json"}
    )
    assert streamed.status_code == 413
    assert streamed.json()["code"] == "PAYLOAD_TOO_LARGE"


def test_unsupported_media_type(client: TestClient):
    response = client.post("/api/v1/analyze", content="{}", headers={"content-type": "text/plain"})
    assert response.status_code == 415
    assert response.json()["code"] == "UNSUPPORTED_MEDIA_TYPE"


def test_health_ready_model_and_docs_publish_only_implemented_state(client: TestClient):
    assert client.get("/healthz").status_code == 200
    ready = client.get("/readyz")
    assert ready.status_code == 200
    model = client.get("/api/v1/model").json()
    assert model["model_id"] == "M1"
    assert model["test_evaluated"] is False
    assert model["production_release"] is False
    assert model["context_used"] is False
    assert model["segmenter"] == "segmenter_v2"
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "<title>VietTrust API</title>" in docs.text
    assert "<h1>VietTrust API</h1>" in docs.text
    assert "/openapi.json" in docs.text
    assert "cdn" not in docs.text.lower()
    assert client.get("/docs/app.js").status_code == 200
    assert client.get("/docs/style.css").status_code == 200
    assert client.get("/openapi.json").json()["paths"]["/api/v1/analyze"]["post"]["requestBody"]


def test_invalid_bundle_keeps_process_alive_but_not_ready(tmp_path: Path):
    with TestClient(create_app(tmp_path / "missing", bundle_mode="legacy")) as client:
        assert client.get("/healthz").status_code == 200
        for path in ("/readyz", "/api/v1/model"):
            response = client.get(path)
            assert response.status_code == 503
            assert response.json()["code"] == "NOT_READY"
        response = post(client, {"review_text": "tự viết"})
        assert response.status_code == 503
        assert response.json()["code"] == "NOT_READY"


def test_bundle_and_segmenter_load_once_for_multiple_requests(client: TestClient):
    warmup_calls = FakeSegmenter.calls
    assert FakeSegmenter.loads == 1
    assert post(client, {"review_text": "một"}).status_code == 200
    assert post(client, {"review_text": "hai"}).status_code == 200
    assert FakeSegmenter.loads == 1
    assert FakeSegmenter.calls == warmup_calls + 2


def test_rate_limit_returns_retry_after(bundle_dir: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(app_module, "Segmenter", FakeSegmenter)
    with TestClient(create_app(bundle_dir, bundle_mode="legacy")) as client:
        for _ in range(20):
            assert post(client, {"review_text": "tốt"}).status_code == 200
        response = post(client, {"review_text": "tốt"})
        assert response.status_code == 429
        assert response.json()["code"] == "RATE_LIMITED"
        assert int(response.headers["retry-after"]) >= 1


def test_unexpected_failure_returns_safe_secured_error(client: TestClient, monkeypatch):
    async def fail_safely(_: str) -> None:
        raise RuntimeError("private implementation detail")

    monkeypatch.setattr(client.app.state.rate_limiter, "check", fail_safely)
    response = post(client, {"review_text": "không ghi nội dung này"})
    assert response.status_code == 500
    assert response.json()["code"] == "INFERENCE_FAILED"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cache-control"] == "no-store"
    assert "private implementation detail" not in response.text


@pytest.mark.parametrize(
    "output",
    [
        [[np.nan, 0.2, 0.3, 0.5]],
        [[np.inf, 0.0, 0.0, 0.0]],
        [[0.4, 0.2, 0.2, 0.1]],
        [[0.5, 0.5, 0.0]],
    ],
)
def test_invalid_model_output_is_inference_failed(client: TestClient, output: list[list[float]]):
    class BadModel:
        def predict_proba(self, frame):
            return np.asarray(output)

    object.__setattr__(client.app.state.inference.bundle, "model", BadModel())
    response = post(client, {"review_text": "tốt"})
    assert response.status_code == 500
    assert response.json()["code"] == "INFERENCE_FAILED"


def test_timeout_is_safe_and_retryable(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    original = client.app.state.inference.predict

    def slow_predict(*args, **kwargs):
        time.sleep(0.05)
        return original(*args, **kwargs)

    monkeypatch.setattr(client.app.state.inference, "predict", slow_predict)
    monkeypatch.setattr(app_module, "ANALYZE_TIMEOUT_SECONDS", 0.001)
    response = post(client, {"review_text": "tốt"})
    assert response.status_code == 504
    assert response.json()["code"] == "TIMEOUT"
    assert response.json()["retryable"] is True


def test_logs_and_error_bodies_do_not_disclose_review(client: TestClient, caplog: pytest.LogCaptureFixture):
    secret = "NOI_DUNG_RIENG_TU_987"
    with caplog.at_level(logging.INFO, logger="reviewtrust.serving"):
        response = post(client, {"review_text": secret, "bad": True})
    assert response.status_code == 422
    assert secret not in response.text
    assert secret not in caplog.text
    assert "route=/api/v1/analyze" in caplog.text


@pytest.mark.parametrize("review,code", [("   ", "EMPTY_REVIEW"), ("x" * 3001, "TEXT_TOO_LONG")])
def test_expected_worker_validation_does_not_log_server_failure(client, caplog, review, code):
    with caplog.at_level(logging.INFO, logger="reviewtrust.serving"):
        response = post(client, {"review_text": review})
    assert response.status_code == 422
    assert response.json()["code"] == code
    assert f"code={code}" in caplog.text
    assert "status=422" in caplog.text
    assert "INFERENCE_FAILED" not in caplog.text
    assert "status=500" not in caplog.text


def test_unmatched_url_and_query_are_not_logged(client: TestClient, caplog):
    secret = "PRIVATE_URL_MARKER"
    with caplog.at_level(logging.INFO, logger="reviewtrust.serving"):
        assert client.get(f"/{secret}?review_text={secret}").status_code == 404
        assert client.get(f"/healthz?review_text={secret}").status_code == 200
    assert secret not in caplog.text
    assert "route=unmatched" in caplog.text


def test_cancelled_analyze_holds_capacity_until_native_worker_finishes():
    async def exercise():
        app = create_app(bundle_mode="legacy")
        app.state.ready = True
        app.state.model_info = SimpleNamespace(model_id="M1")
        gate = InferenceGate(wait_seconds=0.01)
        app.state.inference_gate = gate
        started, finished = threading.Event(), threading.Event()

        def predict(*args, **kwargs):
            started.set()
            finished.wait(timeout=5)
            return {}

        app.state.inference = SimpleNamespace(predict=predict)
        endpoint = next(route.endpoint for route in app.routes if route.path == "/api/v1/analyze")

        async def receive():
            return {"type": "http.request", "body": b'{"review_text":"synthetic"}', "more_body": False}

        request = Request(
            {"type": "http", "method": "POST", "path": "/api/v1/analyze",
             "headers": [(b"content-type", b"application/json")],
             "client": ("127.0.0.1", 123), "app": app}, receive
        )
        task = asyncio.create_task(endpoint(request))
        try:
            assert await asyncio.to_thread(started.wait, 2)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            with pytest.raises(ApiError, match="RATE_LIMITED"):
                async with gate.slot():
                    pytest.fail("A cancelled request released its running worker's slot.")
        finally:
            finished.set()
            await gate.drain()
        async with gate.slot():
            pass

    asyncio.run(exercise())


@pytest.mark.parametrize("timeout", [False, True])
def test_failed_warmup_remains_unready_and_cleans_up(bundle_dir, monkeypatch, timeout):
    finished, closed = threading.Event(), threading.Event()

    class ClosableSegmenter(FakeSegmenter):
        def close(self):
            assert finished.is_set()
            closed.set()

    def warmup(_):
        if timeout:
            finished.wait(timeout=5)
        else:
            finished.set()
            raise RuntimeError("private warmup detail")

    monkeypatch.setattr(app_module, "Segmenter", ClosableSegmenter)
    monkeypatch.setattr(app_module.InferenceService, "warm_up", warmup)
    monkeypatch.setattr(app_module, "ANALYZE_TIMEOUT_SECONDS", 0.01)
    with TestClient(create_app(bundle_dir, bundle_mode="legacy")) as client:
        try:
            assert client.get("/readyz").status_code == 503
            assert not closed.is_set()
        finally:
            finished.set()
    assert closed.is_set()


@pytest.mark.parametrize("cancel", [False, True])
def test_expired_inference_does_not_start_in_the_executor(cancel, caplog):
    async def exercise():
        release_executor, ran_inference = threading.Event(), threading.Event()
        tracked = asyncio.Event()

        class ProbedGate(InferenceGate):
            def track(self, task):
                super().track(task)
                tracked.set()

        def predict(_):
            ran_inference.set()

        loop = asyncio.get_running_loop()
        loop.set_default_executor(ThreadPoolExecutor(max_workers=1))
        occupied = loop.run_in_executor(None, release_executor.wait, 5)
        gate = ProbedGate()
        task = asyncio.create_task(app_module._run_worker(gate, 5 if cancel else 0.03, predict))
        try:
            await asyncio.wait_for(tracked.wait(), timeout=2)
            if cancel:
                task.cancel()
            with pytest.raises(asyncio.CancelledError if cancel else TimeoutError):
                await task
        finally:
            release_executor.set()
            await occupied
            await gate.drain()
        assert not ran_inference.is_set()
        async with gate.slot():
            pass

    asyncio.run(exercise())
    assert "code=INFERENCE_FAILED" not in caplog.text


@pytest.mark.parametrize("mode", ["legacy", "release"])
def test_cancelled_startup_drains_worker_and_closes_segmenter(tmp_path, monkeypatch, mode):
    async def exercise():
        started, finished = threading.Event(), threading.Event()
        closed = threading.Event()

        class ClosableSegmenter:
            def __init__(self):
                started.set()
                finished.wait(timeout=5)

            def close(self):
                closed.set()

        def load_neural(app, *args, **kwargs):
            app.state.segmenter = ClosableSegmenter()

        def fail_warmup(_):
            raise RuntimeError("Synthetic warmup stopped.")

        monkeypatch.setattr(app_module, "_load_neural", load_neural)
        monkeypatch.setattr(app_module, "load_bundle", lambda _: object())
        monkeypatch.setattr(app_module, "Segmenter", ClosableSegmenter)
        monkeypatch.setattr(app_module.InferenceService, "warm_up", fail_warmup)
        app = create_app(tmp_path, bundle_mode=mode)
        lifespan = app.router.lifespan_context(app)
        task = asyncio.create_task(lifespan.__aenter__())
        try:
            assert await asyncio.to_thread(started.wait, 2)
            task.cancel()
            await asyncio.sleep(0)
        finally:
            finished.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        await app.state.inference_gate.drain()
        assert closed.is_set()
        assert app.state.segmenter is None
        assert not app.state.ready

    asyncio.run(exercise())
