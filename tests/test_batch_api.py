"""Unit and API tests for R10 synchronous CSV batch endpoint (/api/v1/batch)."""

from __future__ import annotations

import csv
import io
import logging
import threading
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

import reviewtrust.serving.app as app_module
from reviewtrust.constants import LABELS
from reviewtrust.serving.batch import (
    BATCH_CSV_COLUMNS,
    MAX_BATCH_FILE_BYTES,
    parse_batch_csv,
    render_batch_csv,
    sanitize_csv_cell,
)
from reviewtrust.serving.bundle import default_bundle_path
from reviewtrust.serving.errors import ApiError


class _FakeLegacySegmenter:
    def __init__(self) -> None:
        self.config = {"version": "segmenter_v2"}

    def normalize_tone(self, text: str) -> str:
        return text

    def segment(self, text: str) -> str:
        return text


class _StubNeuralSegmenter:
    def __init__(self, _path: Path, *, resource_dir: Path) -> None:
        self.config = {"version": "segmenter_v2"}

    def segment(self, text: str) -> str:
        return text.replace(",", " , ").replace(".", " . ")

    def normalize_tone(self, text: str) -> str:
        return text


def test_parse_csv_bom_quoted_multiline_and_blank_lines() -> None:
    raw = (
        '\ufeffrow_id,review_text,product_description,product_category\r\n'
        'r1,"Pin tốt, dùng ""lâu""\nmàn hình rõ","Mô tả A","Điện Thoai - Máy Tính"\r\n'
        '\r\n'
        'r2,"",,\r\n'
        '\r\n'
    ).encode()
    parsed = parse_batch_csv(raw)
    assert parsed.blank_lines_ignored == 2
    assert len(parsed.rows) == 2
    assert parsed.rows[0].row_number == 1
    assert parsed.rows[0].row_id == "r1"
    assert parsed.rows[0].review_text == 'Pin tốt, dùng "lâu"\nmàn hình rõ'
    assert parsed.rows[1].row_number == 2
    assert parsed.rows[1].row_id == "r2"
    assert parsed.rows[1].review_text == ""


@pytest.mark.parametrize(
    ("content", "expected_code"),
    [
        (b"", "BAD_HEADER"),
        (b"text_only\nhello\n", "BAD_HEADER"),
        (b"review_text,review_text\na,b\n", "BAD_HEADER"),
        (b"review_text,unknown_col\na,b\n", "BAD_HEADER"),
        (b"review_text\n", "NO_VALID_REVIEW"),
        (b"\xff\xfeinvalid_utf8", "MALFORMED_CSV"),
        (b'review_text\n"unclosed quote\n', "MALFORMED_CSV"),
        (b'review_text\n"bad"trailing\n', "MALFORMED_CSV"),
        (b"review_text,row_id\nonly_one_col\n", "MALFORMED_CSV"),
    ],
)
def test_parse_csv_rejects_bad_headers_and_malformed_inputs(content: bytes, expected_code: str) -> None:
    with pytest.raises(ApiError) as exc_info:
        parse_batch_csv(content)
    assert exc_info.value.code == expected_code


def test_parse_csv_row_count_boundary_200_vs_201() -> None:
    rows_200 = ("review_text\n" + "pin tốt\n" * 200).encode("utf-8")
    parsed = parse_batch_csv(rows_200)
    assert len(parsed.rows) == 200

    rows_201 = ("review_text\n" + "pin tốt\n" * 201).encode("utf-8")
    with pytest.raises(ApiError) as exc_info:
        parse_batch_csv(rows_201)
    assert exc_info.value.code == "TOO_MANY_ROWS"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("r1", "r1"),
        ("=CMD()", "'=CMD()"),
        ("+1+2", "'+1+2"),
        ("-2+3", "'-2+3"),
        ("@SUM(A1)", "'@SUM(A1)"),
        ("\t=1", "'\t=1"),
        ("\r+1", "'\r+1"),
        ("   =1", "'   =1"),
        ("\uff1dSUM", "'\uff1dSUM"),
        ("\uff0b1", "'\uff0b1"),
        ("\uff0d1", "'\uff0d1"),
        ("\uff20SUM", "'\uff20SUM"),
        (None, ""),
    ],
)
def test_sanitize_csv_cell_formula_protection(raw: str | None, expected: str) -> None:
    assert sanitize_csv_cell(raw) == expected


def test_batch_api_neural_parity_memoization_csv_export_and_safe_logs(
    candidate: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(app_module, "Segmenter", _StubNeuralSegmenter)
    monkeypatch.setattr(app_module, "_ROOT", candidate)
    app = app_module.create_app(candidate, bundle_mode="candidate")
    app.state.batch_rate_limiter = app_module.RateLimiter(limit=10, window_seconds=300.0)

    with TestClient(app) as client:
        # Spy on context_warning to verify per-request description memoization.
        desc_calls: list[str | None] = []
        orig_ctx = app.state.inference.context_warning

        def counting_ctx(desc: str | None) -> str:
            desc_calls.append(desc)
            return orig_ctx(desc)

        monkeypatch.setattr(app.state.inference, "context_warning", counting_ctx)

        csv_payload = (
            "row_id,review_text,product_description,product_category\n"
            "r1,Pin tốt màn hình đẹp SECRET_BATCH_TEXT,Mô tả chung SECRET_DESC,Điện Thoai - Máy Tính\n"
            "=SUM(A1),Pin tốt,Mô tả chung SECRET_DESC,Điện Thoai - Máy Tính\n"
            "\n"
            "r3,,Mô tả chung SECRET_DESC,\n"
        ).encode()

        # Scalar reference for row 1
        scalar = client.post(
            "/api/v1/analyze",
            json={"review_text": "Pin tốt màn hình đẹp SECRET_BATCH_TEXT", "product_description": "Mô tả chung SECRET_DESC"},
        ).json()

        desc_calls.clear()
        with caplog.at_level(logging.INFO, logger="reviewtrust.serving"):
            res_json = client.post(
                "/api/v1/batch",
                files={"file": ("batch.csv", csv_payload, "text/csv")},
                headers={"Accept": "application/json"},
            )
        assert res_json.status_code == 200, res_json.text
        data = res_json.json()
        assert data["total_rows"] == 3
        assert data["succeeded_rows"] == 2
        assert data["failed_rows"] == 1
        assert data["blank_lines_ignored"] == 1
        assert desc_calls == ["Mô tả chung SECRET_DESC"]  # memoized across row 1 & row 2!
        assert "SECRET_BATCH_TEXT" not in res_json.text
        assert "SECRET_DESC" not in res_json.text
        assert "SECRET_BATCH_TEXT" not in caplog.text
        assert "SECRET_DESC" not in caplog.text

        row1 = data["rows"][0]
        assert row1["row_number"] == 1 and row1["row_id"] == "r1"
        assert row1["label"] == scalar["prediction"]["label"]
        assert row1["decision_state"] == scalar["prediction"]["decision_state"]
        batch_probs = [row1["p_no_spam"], row1["p_spam_1"], row1["p_spam_2"], row1["p_spam_3"]]
        scalar_probs = [scalar["prediction"]["probabilities"][label] for label in LABELS]
        np.testing.assert_allclose(batch_probs, scalar_probs, atol=1e-5, rtol=0)

        row3 = data["rows"][2]
        assert row3["row_number"] == 3 and row3["error_code"] == "EMPTY_REVIEW"
        assert data["summary"]["by_inference_mode"]["review_only"]["total"] == 2

        # Same CSV with Accept: text/csv
        res_csv = client.post(
            "/api/v1/batch",
            files={"file": ("batch.csv", csv_payload, "text/csv")},
            headers={"Accept": "text/csv"},
        )
        assert res_csv.status_code == 200
        assert res_csv.headers["content-type"].startswith("text/csv")
        assert "SECRET_BATCH_TEXT" not in res_csv.text
        parsed_out = list(csv.reader(io.StringIO(res_csv.text)))
        assert tuple(parsed_out[0]) == BATCH_CSV_COLUMNS
        assert len(parsed_out) == 4  # header + 3 rows
        assert parsed_out[2][1] == "'=SUM(A1)"  # formula-prefixed!
        assert float(parsed_out[2][4]) >= 0.0  # numeric column stays numeric!
        assert parsed_out[3][11] == "EMPTY_REVIEW"
        # JSON -> render_batch_csv equivalence
        assert render_batch_csv(data["rows"]) == res_csv.text


def test_batch_api_errors_limits_ratelimit_not_ready_and_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app_module, "Segmenter", _FakeLegacySegmenter)
    app = app_module.create_app(default_bundle_path(), bundle_mode="legacy")

    with TestClient(app) as client:
        # 415 on non-multipart
        r415 = client.post("/api/v1/batch", content=b"review_text\nhi\n", headers={"Content-Type": "text/csv"})
        assert r415.status_code == 415 and r415.json()["code"] == "UNSUPPORTED_MEDIA_TYPE"

        # 422 on unknown multipart field
        r_unknown = client.post(
            "/api/v1/batch",
            files={"file": ("a.csv", b"review_text\nPin tot\n", "text/csv")},
            data={"extra": "1"},
        )
        assert r_unknown.status_code == 422 and r_unknown.json()["code"] == "UNKNOWN_FIELD"

        # 413 on > 1 MiB file
        app.state.batch_rate_limiter = app_module.RateLimiter(limit=10, window_seconds=300.0)
        huge = b"review_text\n" + b"a" * (MAX_BATCH_FILE_BYTES + 10)
        r413 = client.post("/api/v1/batch", files={"file": ("big.csv", huge, "text/csv")})
        assert r413.status_code == 413 and r413.json()["code"] == "PAYLOAD_TOO_LARGE"

        # 503 when not ready
        app.state.ready = False
        r503 = client.post("/api/v1/batch", files={"file": ("a.csv", b"review_text\nPin tot\n", "text/csv")})
        assert r503.status_code == 503 and r503.json()["code"] == "NOT_READY"
        app.state.ready = True

        # 504 on timeout (no partial response!)
        release = threading.Event()
        orig_predict = app.state.inference.predict

        def slow_predict(*args, **kwargs):
            release.wait(timeout=2.0)
            return orig_predict(*args, **kwargs)

        monkeypatch.setattr(app.state.inference, "predict", slow_predict)
        monkeypatch.setattr(app_module, "BATCH_TIMEOUT_SECONDS", 0.05)
        r504 = client.post("/api/v1/batch", files={"file": ("a.csv", b"review_text\nPin tot\n", "text/csv")})
        release.set()
        assert r504.status_code == 504 and r504.json()["code"] == "TIMEOUT"
        monkeypatch.setattr(app.state.inference, "predict", orig_predict)
        monkeypatch.setattr(app_module, "BATCH_TIMEOUT_SECONDS", 120.0)

        # Rate limit: 2 requests / 5 minutes / peer
        app.state.batch_rate_limiter = app_module.RateLimiter(limit=2, window_seconds=300.0)
        ok1 = client.post("/api/v1/batch", files={"file": ("a.csv", b"review_text\nPin tot\n", "text/csv")})
        ok2 = client.post("/api/v1/batch", files={"file": ("a.csv", b"review_text\nPin tot\n", "text/csv")})
        r429 = client.post("/api/v1/batch", files={"file": ("a.csv", b"review_text\nPin tot\n", "text/csv")})
        assert ok1.status_code == 200 and ok2.status_code == 200
        assert r429.status_code == 429 and r429.json()["code"] == "RATE_LIMITED"
        assert "Retry-After" in r429.headers

        # Accept quality-weight negotiation and oversized row_id protection
        app.state.batch_rate_limiter = app_module.RateLimiter(limit=10, window_seconds=300.0)
        long_id = "x" * 300
        csv_body = f"row_id,review_text\n{long_id},Pin tot\nr2,Pin tot\n".encode()
        prefer_json = client.post(
            "/api/v1/batch",
            files={"file": ("a.csv", csv_body, "text/csv")},
            headers={"Accept": "text/csv;q=0, application/json;q=1"},
        )
        assert prefer_json.status_code == 200
        assert prefer_json.headers["content-type"].startswith("application/json")
        rows = prefer_json.json()["rows"]
        assert rows[0]["error_code"] == "BAD_REVIEW_ID" and rows[0]["row_id"] is None
        assert long_id not in prefer_json.text
        assert rows[1]["error_code"] is None

        prefer_csv = client.post(
            "/api/v1/batch",
            files={"file": ("a.csv", csv_body, "text/csv")},
            headers={"Accept": "application/json;q=0.5, text/csv;q=0.9"},
        )
        assert prefer_csv.status_code == 200
        assert prefer_csv.headers["content-type"].startswith("text/csv")
