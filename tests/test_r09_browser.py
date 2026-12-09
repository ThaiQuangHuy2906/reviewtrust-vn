"""Playwright browser tests for R09 Tiki product import flow on /."""

from __future__ import annotations

import os
import socket
import time
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import httpx
import pytest
import uvicorn

import reviewtrust.serving.app as app_module
from reviewtrust.aggregation.resources import load_matchgate_policy
from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import LABELS
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.product.report import ASPECT_NAMES, ProductReportService
from reviewtrust.serving.importer import TikiProductImporter, UpstreamThrottle
from reviewtrust.serving.inference import LABELS_VI
from reviewtrust.serving.release_bundle import CANDIDATE_STAGE
from reviewtrust.serving.schemas import CalibrationInfo, ModelInfo

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.slow


def _start_server(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *, enable_import: bool, transport: httpx.MockTransport):
    def guard(text: str):
        values = (0.85, 0.05, 0.05, 0.05)
        route = route_v1(values)
        return {
            "label": route.label, "decision_state": route.decision_state,
            "probabilities": dict(zip(LABELS, values, strict=True)), "spam_probability": route.spam_probability,
        }

    def insight(text: str):
        if "Pin tốt" in text:
            pos = text.index("Pin tốt")
            return [InsightPair("BATTERY#POSITIVE", 0.92, pos, pos + len("Pin tốt"))]
        return []

    def startup(app, _path, *, candidate):
        lexicon = load_reviewed_lexicon(ROOT / "configs/insight/lexicon_v1.yaml")
        assert lexicon is not None
        types, mode = load_matchgate_policy(ROOT / "configs/relevance")
        app.state.bundle = SimpleNamespace(bundle_id="r09testbundle")
        app.state.model_info = ModelInfo(
            bundle_id="r09testbundle", model_id="M4", stage=CANDIDATE_STAGE, case_policy=None,
            tfidf_lowercase=None, inference_mode="review_only", labels=list(LABELS),
            label_definitions_vi=LABELS_VI, preprocessing="project_light_v2", segmenter="segmenter_v2",
            calibration=CalibrationInfo(applied=True, temperature=1.212),
            test_evaluated=False, production_release=False, context_used=False,
            insight_model_id="I2", insight_threshold=0.5, aspect_definitions_vi=ASPECT_NAMES,
            routing="routing_v1", relevance="relevance_v1", relevance_mode="display_only",
            aggregation="aggregate_v1", m_min=2, test_status="pending_g4", test_metrics=None,
            limits={"review_codepoints": 3000, "product_reviews": 100},
            rate_limits={"analyze": "20/min", "product": "3/min", "product_import": "1/10s"},
            warnings=[], capabilities={"explain": True, "product_import": enable_import, "batch": False},
        )
        app.state.product_reports = ProductReportService(
            guard, lambda text: text, lexicon, bundle_id="r09testbundle", model_id="M4",
            types=types, mode=mode, insight=insight, insight_model_id="I2",
        )

    monkeypatch.setattr(app_module, "_load_neural", startup)
    app = app_module.create_app(tmp_path, bundle_mode="candidate", enable_product_import=enable_import)
    app.state.import_rate_limiter = app_module.RateLimiter(limit=10, window_seconds=10.0)
    app.state.product_importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=transport,
    )
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", ws="none", access_log=False))
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    worker = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    worker.start()
    deadline = time.monotonic() + 5
    while not server.started and worker.is_alive() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert server.started
    return f"http://127.0.0.1:{port}", server, worker, sock


@pytest.fixture
def browser():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as driver:
        instance = driver.chromium.launch(channel=os.environ.get("VIETTRUST_PLAYWRIGHT_CHANNEL"))
        try:
            yield instance
        finally:
            instance.close()


def test_import_hidden_when_flag_off(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, browser) -> None:
    transport = httpx.MockTransport(lambda _r: httpx.Response(500))
    url, server, worker, sock = _start_server(monkeypatch, tmp_path, enable_import=False, transport=transport)
    try:
        page = browser.new_page()
        page.goto(url)
        page.locator("footer #model-status").filter(has_text="r09testbundle").wait_for()
        assert page.locator("#import-panel").is_hidden()
        page.locator("#reviews").fill("Pin tốt cả ngày.\nPin tốt thật sự.")
        page.get_by_role("button", name="Phân tích", exact=True).click()
        page.get_by_text("Pin: 2/2 review có nhận xét tích cực").wait_for()
    finally:
        server.should_exit = True
        worker.join(timeout=5)
        sock.close()


def test_import_populates_form_shows_notice_runs_report_and_handles_error_and_xss(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, browser,
) -> None:
    xss_title = 'Tai nghe <img src=x onerror="window.importXss=1">'

    def handler(request: httpx.Request) -> httpx.Response:
        if "/api/v2/products/999" in str(request.url):
            return httpx.Response(502)
        if "/api/v2/products/12345" in str(request.url):
            return httpx.Response(200, json={
                "name": xss_title,
                "description": "<p>Tai nghe pin lâu</p>",
                "breadcrumbs": [{"name": "Điện Thoại - Máy Tính Bảng"}],
            })
        return httpx.Response(200, json={
            "data": [
                {"content": "Pin tốt dùng cả ngày.", "created_at": 200},
                {"content": "Pin tốt, sạc nhanh.", "created_at": 100},
            ],
            "paging": {"last_page": 1},
        })

    url, server, worker, sock = _start_server(
        monkeypatch, tmp_path, enable_import=True, transport=httpx.MockTransport(handler),
    )
    try:
        page = browser.new_page()
        page.goto(url)
        page.locator("#import-panel").wait_for(state="visible")
        page.locator("#import-url").fill("https://tiki.vn/tai-nghe-p12345.html")
        page.locator("#import-btn").click()
        page.locator("#import-notice").filter(has_text="VietTrust không xác minh").wait_for(state="visible")
        assert page.locator("#name").input_value() == xss_title
        assert page.locator("#category").input_value() == "Điện Thoai - Máy Tính"
        assert "Pin tốt dùng cả ngày." in page.locator("#reviews").input_value()
        page.get_by_role("button", name="Phân tích", exact=True).click()
        page.get_by_text("Pin: 2/2 review có nhận xét tích cực").wait_for()
        assert page.evaluate("window.importXss ?? 0") == 0

        # Failed import keeps manual form usable
        page.locator("#import-url").fill("https://tiki.vn/loi-p999.html")
        page.locator("#import-btn").click()
        page.locator("#import-status").filter(has_text="Bạn vẫn có thể dán review").wait_for()
        assert page.locator("#name").input_value() == xss_title
    finally:
        server.should_exit = True
        worker.join(timeout=5)
        sock.close()
