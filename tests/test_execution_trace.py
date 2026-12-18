"""Contract, truthfulness, and privacy tests for opt-in ?include_trace=1 execution traces (VT-06)."""

import hashlib
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import reviewtrust.serving.app as app_module
import reviewtrust.serving.inference as inference_module
from reviewtrust.aggregation.resources import load_product_types
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1
from reviewtrust.product.report import ProductReportService
from reviewtrust.serving.app import create_app
from reviewtrust.serving.schemas import ProductRequest

_ROOT = Path(__file__).resolve().parents[1]
_D05_FILES = (
    "configs/text/segmenter.yaml",
    "configs/text/tone_v1.yaml",
    "src/reviewtrust/text/normalize.py",
    "src/reviewtrust/text/segment.py",
)


class _FakeSegmenter:
    def __init__(self) -> None:
        self.config = {"version": "segmenter_v2"}

    def normalize_tone(self, text: str) -> str:
        return text

    def segment(self, text: str) -> str:
        return text


def _make_bundle(tmp_path: Path) -> Path:
    frame = pd.DataFrame(
        {
            "light_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
            "segmented_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
        }
    )
    model = make_classical("M1", C=2.0).fit(frame, list(range(4)) * 3)
    path = tmp_path / "bundle"
    meta: dict[str, object] = {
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
    export_m1(model, path, meta)
    return path


def test_analyze_omits_trace_by_default_and_avoids_double_preprocessing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle = _make_bundle(tmp_path)
    monkeypatch.setattr(app_module, "Segmenter", _FakeSegmenter)

    norm_calls = 0
    real_norm = inference_module.project_light_v2

    def _counting_norm(text: str) -> str:
        nonlocal norm_calls
        norm_calls += 1
        return real_norm(text)

    monkeypatch.setattr(inference_module, "project_light_v2", _counting_norm)
    secret_review = "Pin trau dung ca ngay khong nong may SECRET_SENTINEL_123"
    with TestClient(create_app(bundle, bundle_mode="legacy")) as client:
        norm_calls = 0  # Reset after warm_up()
        default_res = client.post("/api/v1/analyze", json={"review_text": secret_review})
        assert default_res.status_code == 200
        assert "trace" not in default_res.json()
        assert norm_calls == 1

        norm_calls = 0
        traced_res = client.post("/api/v1/analyze?include_trace=1", json={"review_text": secret_review})
        assert traced_res.status_code == 200
        # VT-06: Tracing must execute preprocessing ONCE, shared with inference (never a duplicate pass).
        assert norm_calls == 1

        trace = traced_res.json()["trace"]
        assert trace["source"] == "ACTUAL_EXECUTION"
        assert trace["endpoint"] == "/api/v1/analyze"
        assert trace["execution_model"] == "sequential_single_review"
        assert trace["total_ms"] >= 0.0
        assert [s["id"] for s in trace["stages"]] == [
            "validation", "preprocessing", "guard_inference",
            "calibration", "routing", "insight", "matchgate",
        ]
        stage_map = {s["id"]: s for s in trace["stages"]}
        assert stage_map["preprocessing"]["timing_scope"] == "measured"
        assert stage_map["preprocessing"]["details"]["single_pass_shared_with_inference"] is True
        # M1 is uncalibrated -> calibration is skipped with duration_ms=None (never "< 0,01 ms").
        assert stage_map["calibration"]["status"] == "skipped"
        assert stage_map["calibration"]["duration_ms"] is None
        assert stage_map["calibration"]["timing_scope"] == "skipped"
        assert "< 0,01" not in stage_map["calibration"]["summary"]
        assert stage_map["insight"]["status"] == "skipped"
        assert stage_map["matchgate"]["status"] == "skipped"
        assert "SECRET_SENTINEL_123" not in str(trace)


def test_analyze_calibrated_trace_marks_calibration_as_fused_unmeasured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Calibrated M4 trace reports calibration as fused and unmeasured, never '< 0,01 ms'."""
    bundle = _make_bundle(tmp_path)
    monkeypatch.setattr(app_module, "Segmenter", _FakeSegmenter)
    app = create_app(bundle, bundle_mode="legacy")

    class _EncodedStub:
        input_ids = (0, 12, 34, 2)
        truncated = True

    class _PreparedStub:
        encoded = _EncodedStub()

    class _CalibratedM4Stub:
        def __init__(self) -> None:
            self.prepare_calls = 0
            self.predict_prepared_calls = 0

        def prepare_review(self, text: str) -> _PreparedStub:
            self.prepare_calls += 1
            return _PreparedStub()

        def predict_prepared(self, prepared: _PreparedStub) -> tuple[dict[str, object], object]:
            self.predict_prepared_calls += 1
            return (
                {
                    "label": "NO-SPAM",
                    "label_vi": "Review bình thường",
                    "decision_state": "NO_SPAM_TOP",
                    "probabilities": {"NO-SPAM": 0.85, "SPAM-1": 0.05, "SPAM-2": 0.05, "SPAM-3": 0.05},
                    "spam_probability": 0.15,
                    "review_tokens": 4,
                    "review_truncated": True,
                    "warnings": ["REVIEW_TRUNCATED"],
                    "timing_ms": 1,
                },
                None,
            )

        def context_warning(self, description: str | None) -> str:
            return "CONTEXT_MISSING" if description is None else "CONTEXT_MODEL_NOT_DEPLOYED"

    with TestClient(app) as client:
        stub = _CalibratedM4Stub()
        app.state.inference = stub
        app.state.model_info = app.state.model_info.model_copy(
            update={
                "model_id": "M4",
                "calibration": app.state.model_info.calibration.model_copy(
                    update={"applied": True, "temperature": 1.212031}
                ),
            }
        )
        res = client.post("/api/v1/analyze?include_trace=1", json={"review_text": "Pin dùng ổn lắm"})
        assert res.status_code == 200
        assert stub.prepare_calls == 1
        assert stub.predict_prepared_calls == 1
        trace = res.json()["trace"]
        stage_map = {s["id"]: s for s in trace["stages"]}
        cal = stage_map["calibration"]
        assert cal["status"] == "completed"
        assert cal["duration_ms"] is None
        assert cal["timing_scope"] == "fused_unmeasured"
        assert cal["details"]["fused_in_guard_pass"] is True
        assert cal["details"]["measured_separately"] is False
        assert "không đo riêng" in cal["summary"]
        assert "< 0,01" not in cal["summary"]
        assert stage_map["preprocessing"]["details"]["review_truncated"] is True


def test_product_analyze_omits_trace_by_default_and_measures_real_stages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle = _make_bundle(tmp_path)
    monkeypatch.setattr(app_module, "Segmenter", _FakeSegmenter)
    payload = {
        "product": {
            "name": "Tai nghe Bluetooth VietTrust Demo",
            "category": "Điện Tử",
            "description": "Tai nghe không dây chống ồn, pin 30 giờ.",
        },
        "reviews": [
            {"review_id": "r1", "text": "Pin dùng lâu, âm thanh rõ ràng SECRET_PROD_A"},
            {"review_id": "r2", "text": "Pin tốt, đeo êm tai không đau SECRET_PROD_B"},
            {"review_id": "r3", "text": "Shop giao hàng siêu nhanh, đóng gói đẹp"},
            {"review_id": "r4", "text": "Okok 5 sao nhận xu asdfghjkl"},
        ],
    }
    with TestClient(create_app(bundle, bundle_mode="legacy")) as client:
        default_res = client.post("/api/v1/product/analyze", json=payload)
        assert default_res.status_code == 200
        assert "trace" not in default_res.json()

        traced_res = client.post("/api/v1/product/analyze?include_trace=1", json=payload)
        assert traced_res.status_code == 200
        trace = traced_res.json()["trace"]
        assert trace["source"] == "ACTUAL_EXECUTION"
        assert trace["endpoint"] == "/api/v1/product/analyze"
        assert trace["execution_model"] == "per_review_aggregated"
        assert trace["timing_note"] and "cộng dồn" in trace["timing_note"]
        assert trace["total_ms"] >= 0.0
        stage_map = {s["id"]: s for s in trace["stages"]}
        assert list(stage_map) == [
            "validation", "target_detection", "preprocessing", "guard_inference",
            "routing", "insight", "matchgate", "aggregation",
        ]
        assert stage_map["validation"]["details"]["submitted"] == 4
        assert stage_map["validation"]["details"]["valid"] == 4
        assert stage_map["target_detection"]["timing_scope"] == "measured"
        assert stage_map["target_detection"]["details"]["runs_once_before_review_loop"] is True
        assert stage_map["preprocessing"]["timing_scope"] == "aggregated_per_review"
        assert "truncated_reviews" not in stage_map["preprocessing"]["details"]
        assert "truncated_reviews" in stage_map["guard_inference"]["details"]
        assert stage_map["routing"]["details"]["before_matchgate"] is True
        assert "SECRET_PROD_A" not in str(trace)
        assert "SECRET_PROD_B" not in str(trace)


def test_product_trace_separates_initial_and_final_buckets_and_skipped_matchgate() -> None:
    """VT-06: Initial routing buckets != post-MatchGate buckets in active mode; skipped MatchGate is 0 ms."""
    lexicon = load_reviewed_lexicon(_ROOT / "configs/insight/lexicon_v1.yaml")
    types = load_product_types(_ROOT / "configs/relevance/product_types_v1.yaml")

    def _guard_active(text: str) -> dict[str, object]:
        if "giao hàng" in text:
            return {
                "label": "SPAM-2",
                "decision_state": "SPAM_TOP",
                "spam_probability": 1.0 - 0.1,
                "probabilities": {"NO-SPAM": 0.1, "SPAM-1": 0.05, "SPAM-2": 0.8, "SPAM-3": 0.05},
                "review_truncated": False,
            }
        return {
            "label": "NO-SPAM",
            "decision_state": "NO_SPAM_TOP",
            "spam_probability": 1.0 - 0.9,
            "probabilities": {"NO-SPAM": 0.9, "SPAM-1": 0.04, "SPAM-2": 0.03, "SPAM-3": 0.03},
            "review_truncated": "rất dài" in text,
        }

    def _insight_stub(text: str) -> list[InsightPair]:
        if "giao hàng" in text:
            return [
                InsightPair("BATTERY#POSITIVE", 0.7, 0, len(text)),
                InsightPair("SER&ACC#POSITIVE", 0.9, 0, len(text)),
            ]
        return [InsightPair("SCREEN#POSITIVE", 0.8, 0, len(text))]

    active_service = ProductReportService(
        _guard_active,
        lambda s: s,
        lexicon,
        bundle_id="test-active",
        model_id="M4",
        types=types,
        mode="active",
        insight=_insight_stub,
        insight_model_id="I2",
    )
    payload = ProductRequest.model_validate(
        {
            "product": {
                "name": "Tai nghe Bluetooth chống ồn",
                "category": "Điện Tử",
                "description": "Tai nghe nhét tai không dây.",
            },
            "reviews": [
                {"review_id": "r1", "text": "Máy in in rất rõ nét, khay giấy chắc chắn, rất dài"},
                {"review_id": "r2", "text": "Shop giao hàng nhanh, pin ổn"},
                {"review_id": "r3", "text": "   "},
            ],
        }
    )
    report = active_service.build(payload, "req-active", include_trace=True)
    stages = {s["id"]: s for s in report["trace"]["stages"]}

    # Preprocessing checked 3 string reviews (2 valid, 1 rejected EMPTY_REVIEW), does NOT own truncation.
    assert stages["preprocessing"]["details"]["reviews_checked"] == 3
    assert stages["preprocessing"]["details"]["valid_reviews"] == 2
    assert stages["preprocessing"]["details"]["rejected_after_normalization"] == 1
    assert "truncated_reviews" not in stages["preprocessing"]["details"]

    # Guard owns truncation count.
    assert stages["guard_inference"]["details"]["truncated_reviews"] == 1

    # Routing reports initial buckets BEFORE MatchGate (product=1, context_mismatch=0).
    assert stages["routing"]["details"]["before_matchgate"] is True
    assert stages["routing"]["details"]["initial_buckets"]["product"] == 1
    assert stages["routing"]["details"]["initial_buckets"]["service"] == 1
    assert stages["routing"]["details"]["initial_buckets"]["context_mismatch"] == 0

    # Insight tracks raw extracted (3) vs retained (2 after filtering BATTERY#POSITIVE from service review).
    assert stages["insight"]["details"]["pairs_extracted_raw"] == 3
    assert stages["insight"]["details"]["pairs_retained"] == 2
    assert stages["insight"]["details"]["pairs_filtered_non_service"] == 1

    # MatchGate reassigned 1 product review to context_mismatch in active mode.
    assert stages["matchgate"]["details"]["reassigned_to_context_mismatch"] == 1
    assert stages["matchgate"]["details"]["final_buckets"]["product"] == 0
    assert stages["matchgate"]["details"]["final_buckets"]["context_mismatch"] == 1
    assert stages["aggregation"]["details"]["final_buckets"]["context_mismatch"] == 1

    # Now verify display_only mode does NOT reassign bucket even when MISMATCH is detected.
    display_service = ProductReportService(
        _guard_active,
        lambda s: s,
        lexicon,
        bundle_id="test-display",
        model_id="M4",
        types=types,
        mode="display_only",
        insight=_insight_stub,
        insight_model_id="I2",
    )
    rep_display = display_service.build(payload, "req-display", include_trace=True)
    st_display = {s["id"]: s for s in rep_display["trace"]["stages"]}
    assert st_display["matchgate"]["details"]["status_counts"].get("MISMATCH") == 1
    assert st_display["matchgate"]["details"]["reassigned_to_context_mismatch"] == 0
    assert st_display["matchgate"]["details"]["final_buckets"]["product"] == 1
    assert st_display["matchgate"]["details"]["final_buckets"]["context_mismatch"] == 0

    # Finally verify skipped MatchGate has duration_ms == 0.0 (target_detection is separate).
    only_service_payload = ProductRequest.model_validate(
        {
            "product": {
                "name": "Tai nghe Bluetooth chống ồn",
                "category": "Điện Tử",
                "description": "Tai nghe nhét tai không dây.",
            },
            "reviews": [{"review_id": "r1", "text": "Shop giao hàng nhanh"}],
        }
    )
    rep_skip = display_service.build(only_service_payload, "req-skip", include_trace=True)
    st_skip = {s["id"]: s for s in rep_skip["trace"]["stages"]}
    assert st_skip["target_detection"]["status"] == "completed"
    assert st_skip["target_detection"]["details"]["target_type"] is not None
    assert st_skip["matchgate"]["status"] == "skipped"
    assert st_skip["matchgate"]["duration_ms"] == 0.0
    assert st_skip["matchgate"]["timing_scope"] == "skipped"
