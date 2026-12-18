"""Playwright browser tests for R02 (/review.html explanation UI and /model.html)."""

from __future__ import annotations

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
from reviewtrust.explain.occlusion import EXPLANATION_METHOD
from reviewtrust.product.report import ASPECT_NAMES
from reviewtrust.serving.inference import LABELS_VI
from reviewtrust.serving.model_card import DATASETS_METADATA, LIMITATIONS_VI, METRIC_DEFINITIONS_VI
from reviewtrust.serving.release_bundle import RELEASE_STAGE
from reviewtrust.serving.schemas import CalibrationInfo, ModelInfo

pytestmark = pytest.mark.slow


def _sample_model_card() -> dict[str, object]:
    return {
        "status": "evaluated",
        "datasets": DATASETS_METADATA,
        "metric_definitions_vi": METRIC_DEFINITIONS_VI,
        "reviewguard": {
            "deployed_model": "M4",
            "seed": 42,
            "rows": 3963,
            "scored_rows": 3963,
            "macro_f1": 0.7718,
            "accuracy": 0.9099,
            "weighted_f1": 0.9082,
            "per_class": {
                "NO-SPAM": {"precision": 0.93, "recall": 0.96, "f1": 0.945, "support": 2911},
                "SPAM-1": {"precision": 0.74, "recall": 0.52, "f1": 0.609, "support": 54},
                "SPAM-2": {"precision": 0.69, "recall": 0.60, "f1": 0.641, "support": 309},
                "SPAM-3": {"precision": 0.92, "recall": 0.87, "f1": 0.892, "support": 689},
            },
            "confusion_matrix": {
                "labels": list(LABELS),
                "matrix": [
                    [2796, 8, 70, 37],
                    [16, 28, 1, 9],
                    [117, 1, 186, 5],
                    [78, 1, 14, 596],
                ],
            },
            "calibration": {
                "temperature": 1.212031,
                "raw": {"ece15_top": 0.03, "ece15_q": 0.03, "multiclass_nll": 0.29, "multiclass_brier": 0.14},
                "calibrated": {"ece15_top": 0.015, "ece15_q": 0.012, "multiclass_nll": 0.27, "multiclass_brier": 0.138},
            },
            "comparators": [
                {"model": "M2w", "role": "Best classical", "macro_f1": 0.7203, "accuracy": 0.8895, "rows": 3963},
                {"model": "M4", "role": "PhoBERT deployed", "macro_f1": 0.7718, "accuracy": 0.9099, "rows": 3963},
            ],
            "primary_comparisons": {
                "C1": {
                    "model_a": "M4", "model_b": "M2w", "estimate": 0.0515,
                    "ci95": [0.0222, 0.0803], "p_value": 0.001, "p_value_holm": 0.002, "significant": True,
                },
            },
            "seed_summaries": {"M4": {"n": 3, "mean": 0.7707, "sd": 0.0036, "min": 0.7667, "max": 0.7735}},
            "paper_comparison": {
                "authors_2022_phobert_macro_f1": 0.7156,
                "authors_2024_metadata_macro_f1": 0.7349,
                "viettrust_m4_seed42_macro_f1": 0.7718,
                "viettrust_r1_3seed_mean_macro_f1": 0.6835,
                "note_vi": "Khác biệt quy trình tiền xử lý và early stopping.",
            },
            "robustness": [
                {
                    "perturbation": "no_diacritics", "label_vi": "Bỏ dấu tiếng Việt",
                    "metric": "macro_f1", "benchmark": 0.7718, "perturbed": 0.4487, "delta": -0.3231, "rows": 3963,
                },
            ],
            "rq3c": {
                "descriptive_only": True,
                "a_test": {"macro_f1": 0.7718, "rows": 3963},
                "b_anchor_corpus": {"macro_f1": 0.7702, "rows": 167},
                "c_anchor_team": {"macro_f1": 0.5726, "rows": 167},
                "c_minus_b": -0.1976,
                "d_live_primary_v1": {
                    "macro_f1": 0.3763, "rows": 178, "products": 16, "d_minus_a": -0.3955, "d_minus_c": -0.1906,
                },
                "annotation_kappa": {"anchor": 0.356, "live_primary_v1": 0.236},
            },
        },
        "reviewinsight": {
            "deployed_model": "I2",
            "seed": 42,
            "uit_visd4sa": [{"model": "I2", "comments": 2225, "pair_micro_f1": 0.8411, "pair_macro_f1": 0.62, "aspect_micro_f1": 0.8925, "aspect_macro_f1": 0.85}],
            "viettrust_eval_gold_no_spam": [
                {"model": "I2", "comments": 214, "pair_micro_f1": 0.6578, "pair_macro_f1": 0.45,
                 "aspect_micro_f1": 0.74, "aspect_macro_f1": 0.69}
            ],
            "viettrust_eval": [{"model": "I2", "comments": 302, "pair_micro_f1": 0.66, "pair_macro_f1": 0.45, "aspect_micro_f1": 0.7469, "aspect_macro_f1": 0.69}],
        },
        "end_to_end": {
            "guard_source": "N17.M4.gcv3_product.seed42.eval",
            "guard_source_note_vi": "Dự đoán OOF theo nhóm sản phẩm N17.",
            "products": 30,
            "policies": [
                {"policy": "P0", "label_vi": "Không lọc", "precision": 0.8, "recall": 0.753, "f1": 0.776, "contamination": 0.137, "evidence_support": 0.664, "coverage": 1.0, "displayed": 80, "reference": 85},
                {"policy": "P1", "label_vi": "Có lọc M4", "precision": 0.842, "recall": 0.753, "f1": 0.795, "contamination": 0.046, "evidence_support": 0.75, "coverage": 0.755, "displayed": 76, "reference": 85},
            ],
            "paired_comparisons": {
                "P1-P0": {"contamination": {"estimate": -0.0915, "ci95": [-0.150, -0.048]}, "precision": {"estimate": 0.0098, "ci95": [-0.004, 0.025]}},
            },
        },
        "matchgate": {
            "runtime_mode": "display_only",
            "natural": {"items": 302, "coverage": 0.930, "false_rejection": 0.012, "gold_match": 247, "gold_mismatch": 2},
            "swap": {"items": 302, "coverage": 0.911, "precision": 0.852, "recall": 0.258, "different_type_recall": 0.253, "p1_outside_product": 0.022, "p1r_outside_product": 0.270},
        },
    }


@pytest.fixture
def r02_app(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    class FakeInference:
        def context_warning(self, description: str | None) -> str:
            return "CONTEXT_MISSING" if not description else "CONTEXT_MODEL_NOT_DEPLOYED"

        def predict(self, text: str) -> dict[str, object]:
            values = (0.15, 0.05, 0.72, 0.08) if "Shop" in text else (0.80, 0.05, 0.10, 0.05)
            route = route_v1(values)
            return {
                "label": route.label, "label_vi": LABELS_VI[route.label],
                "decision_state": route.decision_state,
                "probabilities": dict(zip(LABELS, values, strict=True)),
                "spam_probability": route.spam_probability,
                "review_tokens": 8, "review_truncated": False, "warnings": [], "timing_ms": 12,
            }

        def explain(self, text: str, *, product_description=None, deadline=None, on_baseline=None):
            base = self.predict(text)
            base["warnings"] = [self.context_warning(product_description)]
            if "UNAVAILABLE_CASE" in text:
                exp = {
                    "status": "unavailable", "method": EXPLANATION_METHOD, "reason": "TIMEOUT",
                    "target": base["label"], "baseline_probability": 0.8, "display_text": text,
                    "evaluated_words": 0, "eligible_words": 3, "top_positive": [], "top_negative": [],
                }
            elif "PARTIAL_CASE" in text:
                exp = {
                    "status": "partial", "method": EXPLANATION_METHOD, "reason": None,
                    "target": base["label"], "baseline_probability": 0.8, "display_text": "giao_hàng nhanh",
                    "evaluated_words": 128, "eligible_words": 140,
                    "top_positive": [{"word_index": 0, "word": "giao_hàng", "delta": 0.19}],
                    "top_negative": [{"word_index": 1, "word": "nhanh", "delta": -0.05}],
                }
            else:
                exp = {
                    "status": "complete", "method": EXPLANATION_METHOD, "reason": None,
                    "target": base["label"], "baseline_probability": 0.72,
                    "display_text": "Shop giao_hàng <img src=x onerror=window.xss=1> nhanh",
                    "evaluated_words": 6, "eligible_words": 6,
                    "top_positive": [{"word_index": 1, "word": "giao_hàng", "delta": 0.21}],
                    "top_negative": [{"word_index": 5, "word": "nhanh", "delta": -0.04}],
                }
            return base, exp

    def startup(app, _path, *, candidate):
        app.state.bundle = SimpleNamespace(bundle_id="a94fecde69ca")
        app.state.inference = FakeInference()
        app.state.model_info = ModelInfo(
            bundle_id="a94fecde69ca", model_id="M4", stage=RELEASE_STAGE, case_policy=None,
            tfidf_lowercase=None, inference_mode="review_only", labels=list(LABELS),
            label_definitions_vi=LABELS_VI, preprocessing="project_light_v2", segmenter="segmenter_v2",
            calibration=CalibrationInfo(applied=True, temperature=1.212031),
            test_evaluated=True, production_release=False, context_used=False,
            insight_model_id="I2", insight_threshold=0.5,
            backbone={"hf_id": "vinai/phobert-base", "license": "MIT", "revision": "01daacda68afe13d83023d16ec647239e344a1e6"},
            aspect_definitions_vi=ASPECT_NAMES,
            routing="routing_v1", relevance="relevance_v1", relevance_mode="display_only",
            aggregation="aggregate_v1", m_min=2, test_status="evaluated", test_metrics={},
            limits={"review_codepoints": 3000, "explain_max_words": 128},
            rate_limits={"analyze": "20/min", "explain": "4/min"},
            warnings=[], capabilities={"explain": True, "product_import": False, "batch": False},
            limitations=list(LIMITATIONS_VI), model_card=_sample_model_card(),  # type: ignore[arg-type]
        )

    monkeypatch.setattr(app_module, "_load_neural", startup)
    app = app_module.create_app(tmp_path, bundle_mode="release")
    app.state.explain_rate_limiter = app_module.RateLimiter(limit=20, window_seconds=60.0)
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


def test_review_explain_highlights_partial_unavailable_and_xss(r02_app, browser) -> None:
    url, _ = r02_app
    page = browser.new_page()
    page.goto(f"{url}/review.html")
    page.locator("#review").fill("Shop giao hàng nhanh")
    page.locator("#analyze").click()
    page.locator("#result").wait_for(state="visible")
    page.locator("#explain-btn").click()
    page.locator("#explain-visual").wait_for(state="visible")
    assert page.locator(".tok-pos", has_text="giao hàng").count() == 1
    assert page.locator(".tok-neg", has_text="nhanh").count() == 1
    explain_note = page.locator("#explain-body .explain-note")
    assert explain_note.is_visible()
    disclaimer_text = explain_note.inner_text().lower()
    assert "ảnh hưởng của từng từ" in disclaimer_text
    assert "xác suất mô hình" in disclaimer_text
    assert "che thử" in disclaimer_text
    assert "không phải nguyên nhân" in disclaimer_text
    assert page.locator("#explain-text img").count() == 0
    assert page.evaluate("window.xss ?? 0") == 0

    # Partial status banner
    page.locator("#review").fill("PARTIAL_CASE review")
    page.locator("#analyze").click()
    page.locator("#result").wait_for(state="visible")
    page.locator("#explain-btn").click()
    page.locator("#explain-banner").filter(has_text="128/140").wait_for(state="visible")

    # Unavailable preserves result card
    page.locator("#review").fill("UNAVAILABLE_CASE review")
    page.locator("#analyze").click()
    page.locator("#result").wait_for(state="visible")
    page.locator("#explain-btn").click()
    page.locator("#explain-banner").filter(has_text="30 giây").wait_for(state="visible")
    assert page.locator("#result").is_visible()


def test_model_page_renders_live_card_not_ready_and_mobile(r02_app, browser) -> None:
    url, app = r02_app
    page = browser.new_page(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True)
    page.goto(f"{url}/model.html")
    page.locator("#model-content").wait_for(state="visible")
    assert page.get_by_text("a94fecde69ca", exact=False).first.is_visible()
    assert "undefined" not in page.locator("#model-content").inner_text()
    assert "NaN" not in page.locator("#model-content").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth") <= 360

    # Focused single-chapter reader: navigate chapters and open supporting details
    page.locator('.rail-link[data-chapter="runtime-verify"]').click()
    page.locator("#runtime-verify").wait_for(state="visible")
    assert page.get_by_text("vinai/phobert-base", exact=False).first.is_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= 360

    page.locator('.rail-link[data-chapter="spam-filter"]').click()
    page.locator("#spam-filter").wait_for(state="visible")
    page.locator("#spam-filter details.research-details summary").first.click()
    assert page.locator("#confusion-body tr").count() == 4
    assert page.get_by_text("2.796", exact=False).is_visible()

    page.locator('.rail-link[data-chapter="report-impact"]').click()
    page.locator("#report-impact").wait_for(state="visible")
    assert page.locator("#report-impact").get_by_text("display_only", exact=False).first.is_visible()

    page.locator('.rail-link[data-chapter="aspect-insight"]').click()
    page.locator("#aspect-insight").wait_for(state="visible")
    page.locator("#aspect-insight details.research-details summary").first.click()
    assert page.locator("#insight-eval-primary-body").get_by_text("214", exact=True).is_visible()
    assert page.locator("#insight-eval-body").get_by_text("302", exact=True).is_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= 360

    # 503 NOT_READY recovery with reload button
    app.state.ready = False
    page.reload()
    page.locator("#reload-model").wait_for(state="visible")
    assert page.locator("#model-load-status").filter(has_text="chưa sẵn sàng").is_visible()
    app.state.ready = True
    page.locator("#reload-model").click()
    page.locator("#model-content").wait_for(state="visible")
