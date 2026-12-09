"""Playwright acceptance through the actual local product API."""

import os
import socket
import time
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import pytest
import uvicorn

import reviewtrust.serving.app as app_module
from reviewtrust.aggregation.resources import load_matchgate_policy
from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import LABELS
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.product.report import ASPECT_NAMES, ProductReportService
from reviewtrust.serving.inference import LABELS_VI
from reviewtrust.serving.release_bundle import CANDIDATE_STAGE
from reviewtrust.serving.schemas import CalibrationInfo, ModelInfo

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.slow


@pytest.fixture
def local_app(monkeypatch, tmp_path):
    def guard(text):
        if text == "Yêu cầu chậm":
            time.sleep(0.6)
        values = (0.1, 0.05, 0.8, 0.05) if "Shop" in text else (0.85, 0.05, 0.05, 0.05)
        route = route_v1(values)
        return {
            "label": route.label, "decision_state": route.decision_state,
            "probabilities": dict(zip(LABELS, values, strict=True)), "spam_probability": route.spam_probability,
        }

    def insight(text):
        for term, pair in [
            ("Pin tốt", "BATTERY#POSITIVE"), ("Pin yếu", "BATTERY#NEGATIVE"), ("Shop", "SER&ACC#POSITIVE"),
        ]:
            if term in text:
                offset = text.index(term)
                return [InsightPair(pair, 0.9, offset, offset + len(term))]
        return []

    def startup(app, _path, *, candidate):
        assert candidate
        lexicon = load_reviewed_lexicon(ROOT / "configs/insight/lexicon_v1.yaml")
        assert lexicon is not None
        types, mode = load_matchgate_policy(ROOT / "configs/relevance")
        app.state.bundle = SimpleNamespace(bundle_id="123456abcdef")
        app.state.model_info = ModelInfo(
            bundle_id="123456abcdef", model_id="M4", stage=CANDIDATE_STAGE, case_policy=None,
            tfidf_lowercase=None, inference_mode="review_only", labels=list(LABELS),
            label_definitions_vi=LABELS_VI, preprocessing="project_light_v2", segmenter="segmenter_v2",
            calibration=CalibrationInfo(applied=True, temperature=1.2120311692266492),
            test_evaluated=False, production_release=False, context_used=False,
            insight_model_id="I2", insight_threshold=0.5, aspect_definitions_vi=ASPECT_NAMES,
            routing="routing_v1", relevance="relevance_v1", relevance_mode="display_only",
            aggregation="aggregate_v1", m_min=2, test_status="pending_g4", test_metrics=None,
            limits={"review_codepoints": 3_000, "product_reviews": 100},
            rate_limits={"analyze": "20/min", "product": "3/min"},
            warnings=["NOT_A_G5_RELEASE_BUNDLE"],
        )
        app.state.product_reports = ProductReportService(
            guard, lambda text: text, lexicon, bundle_id="123456abcdef", model_id="M4",
            types=types, mode=mode, insight=insight, insight_model_id="I2",
        )

    monkeypatch.setattr(app_module, "_load_neural", startup)
    monkeypatch.setattr(app_module, "PRODUCT_TIMEOUT_SECONDS", 0.25)
    app = app_module.create_app(tmp_path, bundle_mode="candidate")
    server = uvicorn.Server(uvicorn.Config(app, log_level="error", ws="none", access_log=False))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        deadline = time.monotonic() + 5
        try:
            while not server.started and worker.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started
            yield f"http://127.0.0.1:{port}", app
        finally:
            server.should_exit = True
            worker.join(timeout=5)


@pytest.fixture
def browser():
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as driver:
        instance = driver.chromium.launch(channel=os.environ.get("VIETTRUST_PLAYWRIGHT_CHANNEL"))
        try:
            yield instance
        finally:
            instance.close()


def test_browser_report_evidence_service_matchgate_and_filters(local_app, browser):
    url, _ = local_app
    page = browser.new_page()
    page.goto(url)
    assert page.locator("select#category option", has_text="Điện Thoai - Máy Tính").count() == 1
    assert page.locator('nav a[href="/about.html"]').is_visible()
    page.locator("footer #model-status").filter(has_text="123456abcdef").wait_for()
    page.locator("#sample").select_option("0")
    page.locator("#reviews").fill(
        "Pin tốt cả ngày.\nPin tốt, dùng lâu.\nPin yếu.\nPin yếu vào chiều.\n"
        "Shop giao hàng nhanh.\nShop bọc hàng kỹ.\nMáy in chạy ổn định."
    )
    with page.expect_response("**/api/v1/product/analyze") as response:
        page.get_by_role("button", name="Phân tích", exact=True).click()
    payload = response.value.json()
    assert payload["versions"]["guard_model_id"] == "M4"
    assert payload["versions"]["insight_model_id"] == "I2"
    assert payload["bundle_id"] == page.request.get(f"{url}/readyz").json()["bundle_id"]
    page.locator("#product-report").get_by_text(payload["bundle_id"], exact=False).wait_for()
    page.locator("footer #model-status").filter(has_text=payload["bundle_id"]).wait_for()
    page.get_by_text("Pin: 2/4 review có nhận xét tích cực").wait_for()
    page.get_by_text("Pin: 2/4 review có nhận xét tiêu cực").wait_for()
    page.get_by_text("Dịch vụ & phụ kiện: 2/2 review có nhận xét tích cực").wait_for()
    first_toggle = page.get_by_text("Xem bằng chứng", exact=True).first
    first_toggle.focus()
    first_toggle.press("Enter")
    highlight = page.locator("mark").filter(has_text="Pin tốt").first
    highlight.wait_for()
    assert highlight.evaluate("node => getComputedStyle(node).textDecorationLine") == "underline"
    page.locator("summary").filter(has_text="Có thể nói về sản phẩm khác").click()
    page.locator("mark").filter(has_text="máy in").wait_for()
    page.get_by_label("Lọc theo MatchGate").select_option("MISMATCH")
    assert page.locator("#product-report section").last.locator("li").count() == 1
    flagged = next(row for row in payload["reviews"] if row["match"] and row["match"]["status"] == "MISMATCH")
    assert flagged["bucket"] == "product"


def test_browser_mobile_no_claims_and_escaped_input(local_app, browser):
    url, _ = local_app
    page = browser.new_page(viewport={"width": 360, "height": 720}, is_mobile=True, has_touch=True)
    page.goto(url)
    literal = '<img src="/missing" onerror="window.injected=1">'
    page.locator("#name").fill(literal)
    page.locator("#reviews").fill("Một review tự viết.")
    page.get_by_role("button", name="Phân tích", exact=True).click()
    page.get_by_text("Không có điểm mạnh/yếu nào được ít nhất 2 review cùng nêu", exact=True).wait_for()
    assert page.get_by_role("heading", name=literal, exact=True).is_visible()
    assert page.locator("#product-report img, #product-report mark").count() == 0
    assert page.evaluate("window.injected ?? 0") == 0
    assert page.evaluate("document.documentElement.scrollWidth") <= 360


def test_browser_not_ready_timeout_and_retry(local_app, browser):
    url, app = local_app
    page = browser.new_page()
    page.goto(url)
    button = page.get_by_role("button", name="Phân tích", exact=True)
    button.click()
    page.get_by_text("Nhập ít nhất một review.", exact=True).wait_for()
    app.state.ready = False
    page.locator("#reviews").fill("Review thử.")
    button.click()
    page.locator("#product-status").filter(has_text="Dịch vụ chưa sẵn sàng.").wait_for()
    page.locator("footer #model-status").filter(has_text="Dịch vụ chưa sẵn sàng.").wait_for()
    assert page.locator("#product-report").is_hidden()
    app.state.ready = True
    page.locator("#reviews").fill("Yêu cầu chậm")
    button.click()
    page.get_by_text("Yêu cầu đã hết thời gian.", exact=False).wait_for()
    assert button.is_enabled() and page.locator("#product-report").is_hidden()
    page.locator("#reviews").fill("Review sau khi thử lại.")
    button.click()
    page.get_by_text("Đã phân tích xong.", exact=True).wait_for()
    assert page.locator("#product-report").is_visible()
