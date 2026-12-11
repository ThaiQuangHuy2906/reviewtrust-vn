"""Playwright browser tests for R10 synchronous CSV batch page (/batch.html)."""

from __future__ import annotations

import json
import os
import socket
import time
from pathlib import Path
from threading import Thread
from types import SimpleNamespace

import pytest
import uvicorn

import reviewtrust.serving.app as app_module
from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import LABELS
from reviewtrust.serving.errors import ReviewInputError
from reviewtrust.serving.inference import LABELS_VI
from reviewtrust.serving.release_bundle import CANDIDATE_STAGE
from reviewtrust.serving.schemas import CalibrationInfo, ModelInfo

pytestmark = pytest.mark.slow


@pytest.fixture
def batch_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    class FakeBatchInference:
        def context_warning(self, description: str | None) -> str:
            return "CONTEXT_MISSING" if not description else "CONTEXT_MODEL_NOT_DEPLOYED"

        def prepare_review(self, text: str):
            if not text.strip():
                raise ReviewInputError("EMPTY_REVIEW")
            return SimpleNamespace(text=text)

        def predict_batch_prepared(self, items, *, batch_size=16):
            out = []
            for item in items:
                values = (0.10, 0.05, 0.80, 0.05) if "Shop" in item.text else (0.85, 0.05, 0.05, 0.05)
                route = route_v1(values)
                out.append({
                    "label": route.label,
                    "label_vi": LABELS_VI[route.label],
                    "decision_state": route.decision_state,
                    "probabilities": dict(zip(LABELS, values, strict=True)),
                    "spam_probability": route.spam_probability,
                    "warnings": [],
                })
            return out

    def startup(app, _path, *, candidate):
        app.state.bundle = SimpleNamespace(bundle_id="r10batchbundle")
        app.state.inference = FakeBatchInference()
        app.state.model_info = ModelInfo(
            bundle_id="r10batchbundle", model_id="M4", stage=CANDIDATE_STAGE, case_policy=None,
            tfidf_lowercase=None, inference_mode="review_only", labels=list(LABELS),
            label_definitions_vi=LABELS_VI, preprocessing="project_light_v2", segmenter="segmenter_v2",
            calibration=CalibrationInfo(applied=True, temperature=1.212),
            test_evaluated=False, production_release=False, context_used=False,
            limits={"batch_file_bytes": 1024 * 1024, "batch_max_rows": 200},
            rate_limits={"batch": "2/5min"}, warnings=[],
            capabilities={"explain": True, "product_import": False, "batch": True},
        )

    monkeypatch.setattr(app_module, "_load_neural", startup)
    app = app_module.create_app(tmp_path, bundle_mode="candidate")
    app.state.batch_rate_limiter = app_module.RateLimiter(limit=10, window_seconds=300.0)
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


def test_batch_page_upload_sort_filter_downloads_and_mobile(batch_app, browser, tmp_path: Path) -> None:
    url, app = batch_app
    page = browser.new_page(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True)
    page.goto(f"{url}/batch.html")
    page.locator("#model-status").filter(has_text="r10batchbundle").wait_for()

    # 1. Template download works
    with page.expect_download() as tpl_dl:
        page.locator("#download-template").click()
    tpl_path = tmp_path / "tpl.csv"
    tpl_dl.value.save_as(tpl_path)
    assert "review_text" in tpl_path.read_text(encoding="utf-8")

    # 2. Upload CSV with formula-like row_id, normal review, spam review, and empty review
    upload_csv = tmp_path / "sample.csv"
    upload_csv.write_text(
        "row_id,review_text\n"
        "r1,Pin tốt dùng ổn SECRET_UI_TEXT\n"
        "=SUM(A1),Shop giao nhanh\n"
        "r3,\n",
        encoding="utf-8",
    )
    page.locator("#batch-file").set_input_files(str(upload_csv))
    page.locator("#batch-submit").click()
    page.locator("#batch-results").wait_for(state="visible")
    assert page.locator("#batch-table-body tr").count() == 3
    assert "SECRET_UI_TEXT" not in page.locator("#batch-results").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth") <= 360

    # 3. Sort by P(spam) desc puts =SUM(A1) (0.90) first and ERROR row last
    page.locator("#sort-rows").select_option("spam_desc")
    first_row_id = page.locator("#batch-table-body tr").first.locator("td").nth(1).inner_text()
    assert first_row_id == "=SUM(A1)"

    # 4. Filter by ERROR shows only r3
    page.locator("#filter-state").select_option("ERROR")
    assert page.locator("#batch-table-body tr").count() == 1
    assert "EMPTY_REVIEW" in page.locator("#batch-table-body tr").first.inner_text()

    # 5. CSV & JSON download work without re-calling API, with formula prefix on CSV
    with page.expect_download() as csv_dl:
        page.locator("#download-csv").click()
    out_csv = tmp_path / "out.csv"
    csv_dl.value.save_as(out_csv)
    csv_text = out_csv.read_text(encoding="utf-8")
    assert "'=SUM(A1)" in csv_text
    assert "SECRET_UI_TEXT" not in csv_text

    with page.expect_download() as json_dl:
        page.locator("#download-json").click()
    out_json = tmp_path / "out.json"
    json_dl.value.save_as(out_json)
    parsed = json.loads(out_json.read_text(encoding="utf-8"))
    assert parsed["total_rows"] == 3 and parsed["failed_rows"] == 1

    page.locator("#batch-file").set_input_files({
        "name": "replacement.csv",
        "mimeType": "text/csv",
        "buffer": "review_text\nMàn hình rõ.\n".encode(),
    })
    assert page.locator("#batch-results").is_hidden()
    assert page.locator("#download-csv").is_hidden()
    assert page.locator("#download-json").is_hidden()
    assert page.locator("#batch-submit").is_enabled()
    assert page.locator("#batch-status").get_attribute("data-kind") == "idle"

    # 6. 503 NOT_READY state for the replacement input
    app.state.ready = False
    page.locator("#batch-submit").click()
    page.locator("#batch-status").filter(has_text="chưa sẵn sàng").wait_for()
