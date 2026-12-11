"""Unit and API tests for R09 feature-flagged Tiki product import."""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

import reviewtrust.serving.app as app_module
from reviewtrust.serving.errors import ApiError
from reviewtrust.serving.importer import (
    IMPORT_NOTICE_VI,
    TikiProductImporter,
    UpstreamThrottle,
    mask_pii,
    parse_tiki_product_id,
)


class _FakeLegacySegmenter:
    def __init__(self) -> None:
        self.config = {"version": "segmenter_v2"}

    def normalize_tone(self, text: str) -> str:
        return text

    def segment(self, text: str) -> str:
        return text


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://tiki.vn/dien-thoai-mau-p12345678.html", "12345678"),
        ("https://www.tiki.vn/p987654.html?spid=111#reviews", "987654"),
        ("https://tiki.vn/tai-nghe-bluetooth-p42", "42"),
    ],
)
def test_parse_tiki_product_id_valid(url: str, expected: str) -> None:
    assert parse_tiki_product_id(url) == expected


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "http://tiki.vn/item-p123.html",
        "https://shopee.vn/item-p123.html",
        "https://evil.tiki.vn/item-p123.html",
        "https://tiki.vn.evil.com/item-p123.html",
        "https://user:pass@tiki.vn/item-p123.html",
        "https://tiki.vn:8443/item-p123.html",
        "https://127.0.0.1/item-p123.html",
        "https://tiki.vn/../api/v2/products/p123.html",
        "https://tiki.vn/%2e%2e/item-p123.html",
        "https://tiki.vn/a//b-p123.html",
        "https://tiki.vn\\item-p123.html",
        "https://tiki.vn/item-p0.html",
        "https://tiki.vn/khong-co-id.html",
        "https://tiki.vn/item-p123.html\r\nX-Injected: 1",
    ],
)
def test_parse_tiki_product_id_rejects_spoofing_and_ssrf(bad_url: str) -> None:
    with pytest.raises(ApiError) as exc_info:
        parse_tiki_product_id(bad_url)
    assert exc_info.value.code == "UNSUPPORTED_URL"


def test_mask_pii_redacts_email_url_and_phone() -> None:
    raw = "Liên hệ 0912.345.678 hoặc +84 987-654-321, email test.user@example.com tại https://evil.example/a"
    masked = mask_pii(raw)
    assert "0912" not in masked and "987" not in masked
    assert "test.user@example.com" not in masked
    assert "https://evil.example" not in masked
    assert "<PHONE>" in masked and "<EMAIL>" in masked and "<URL>" in masked


def test_upstream_throttle_spaces_concurrent_calls() -> None:
    now = 100.0
    slept: list[float] = []

    def clock() -> float:
        return now

    async def sleeper(delay: float) -> None:
        nonlocal now
        slept.append(delay)
        now += delay

    throttle = UpstreamThrottle(min_interval=1.0, clock=clock, sleeper=sleeper)

    async def run() -> None:
        await asyncio.gather(throttle.wait(), throttle.wait(), throttle.wait())

    asyncio.run(run())
    assert len(slept) == 2
    assert all(delay == pytest.approx(1.0) for delay in slept)


def _mock_transport(handler) -> httpx.MockTransport:
    return httpx.MockTransport(handler)


def test_importer_pagination_newest_first_pii_and_field_drop() -> None:
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        assert "cookie" not in {k.lower() for k in request.headers}
        if "/api/v2/products/12345" in str(request.url):
            return httpx.Response(
                200,
                headers={"Set-Cookie": "locale=vi; Path=/"},
                json={
                    "id": 12345,
                    "name": "Điện thoại Mẫu 0901234567",
                    "description": "<p>Pin <b>5000mAh</b> xem tại https://tiki.vn/abc</p>",
                    "breadcrumbs": [{"name": "Điện Thoại - Máy Tính Bảng"}],
                },
            )
        page = int(request.url.params["page"])
        rows = []
        base_ts = 2_000_000 - page * 100
        # 20 reviews per page across 3 pages = 60 valid reviews + empty stubs + PII + reviewer fields
        rows.append({"id": 1, "content": "   ", "created_at": base_ts + 99, "created_by": {"full_name": "Nguyen Van A"}})
        for idx in range(20):
            rows.append({
                "id": page * 100 + idx,
                "content": f"Review p{page}-{idx} gọi 0912345678 mail a@b.co https://x.vn",
                "created_at": base_ts - idx,
                "created_by": {"customer_id": 999, "full_name": "Secret Reviewer", "avatar_url": "https://img/a.jpg"},
                "images": [{"full_path": "https://img/b.jpg"}],
                "comments": [{"content": "Shop cảm ơn"}],
            })
        return httpx.Response(
            200,
            headers={"Set-Cookie": "locale=vi; Path=/"},
            json={"data": rows, "paging": {"last_page": 4}},
        )

    importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(handler),
    )
    result = asyncio.run(importer.import_product("https://tiki.vn/dien-thoai-p12345.html?spid=ignored"))
    assert seen_urls[0] == "https://tiki.vn/api/v2/products/12345"
    assert len(seen_urls) == 4  # 1 product + 3 pages to reach 50 reviews (stops before page 4)
    assert all("spid=" not in url for url in seen_urls)
    assert result["source"] == "tiki"
    assert result["notice"] == IMPORT_NOTICE_VI
    assert result["product"]["category"] == "Điện Thoai - Máy Tính"
    assert "<PHONE>" in result["product"]["name"] and "0901234567" not in result["product"]["name"]
    assert "<URL>" in result["product"]["description"] and "<b>" not in result["product"]["description"]
    assert len(result["reviews"]) == 50
    assert result["reviews"][0]["review_id"] == "r1"
    assert result["reviews"][-1]["review_id"] == "r50"
    assert result["reviews"][0]["text"].startswith("Review p1-0")
    serialized = json.dumps(result, ensure_ascii=False)
    for forbidden in ("Secret Reviewer", "0912345678", "a@b.co", "https://x.vn", "Shop cảm ơn", "avatar_url"):
        assert forbidden not in serialized


def test_importer_counts_each_upstream_review_once_across_pages() -> None:
    shared_review = {"id": 303, "content": "Pin dùng ổn.", "created_at": 300}
    other_review = {"id": 302, "content": "Pin dùng ổn.", "created_at": 200}
    older_review = {"id": 301, "content": "Màn hình rõ.", "created_at": 100}

    def handler(request: httpx.Request) -> httpx.Response:
        if "/products/" in request.url.path:
            return httpx.Response(200, json={"name": "Điện thoại mẫu"})
        page = int(request.url.params["page"])
        rows = [shared_review, other_review] if page == 1 else [other_review, older_review]
        return httpx.Response(200, json={"data": rows, "paging": {"last_page": 2}})

    importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0), transport=_mock_transport(handler), max_reviews=3,
    )
    result = asyncio.run(importer.import_product("https://tiki.vn/p12345.html"))
    assert result["reviews"] == [
        {"review_id": "r1", "text": "Pin dùng ổn."},
        {"review_id": "r2", "text": "Pin dùng ổn."},
        {"review_id": "r3", "text": "Màn hình rõ."},
    ]


def test_import_deadline_includes_waiting_for_upstream_slot() -> None:
    def unexpected_request(_: httpx.Request) -> httpx.Response:
        pytest.fail("A request without an upstream slot must not reach Tiki.")

    async def run() -> None:
        importer = TikiProductImporter(
            transport=_mock_transport(unexpected_request), total_deadline_seconds=0.05,
        )
        async with importer._semaphore, importer._semaphore:
            with pytest.raises(ApiError) as error:
                await asyncio.wait_for(importer.import_product("https://tiki.vn/p12345.html"), timeout=1.0)
        assert error.value.code == "TIMEOUT"
        assert error.value.retryable

    asyncio.run(run())


@pytest.mark.parametrize(
    ("status_code", "expected_code"),
    [
        (302, "LOOKUP_FAILED"),
        (403, "LOOKUP_FAILED"),
        (429, "LOOKUP_FAILED"),
        (500, "LOOKUP_FAILED"),
    ],
)
def test_importer_stops_on_redirect_403_429_and_5xx(status_code: int, expected_code: str) -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status_code, headers={"Location": "https://evil.example/"})

    importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(handler),
    )
    with pytest.raises(ApiError) as exc_info:
        asyncio.run(importer.import_product("https://tiki.vn/p123.html"))
    assert exc_info.value.code == expected_code
    assert calls == 1


def test_importer_enforces_byte_cap_and_timeout() -> None:
    def oversized(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"{" + b"a" * 500 + b"}")

    importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(oversized),
        max_bytes=128,
    )
    with pytest.raises(ApiError) as exc_info:
        asyncio.run(importer.import_product("https://tiki.vn/p123.html"))
    assert exc_info.value.code == "LOOKUP_FAILED"

    def timed_out(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    timeout_importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(timed_out),
    )
    with pytest.raises(ApiError) as timeout_exc:
        asyncio.run(timeout_importer.import_product("https://tiki.vn/p123.html"))
    assert timeout_exc.value.code == "TIMEOUT"


def test_import_api_flag_off_default_404_and_flag_on_rate_limit_and_safe_logs(
    legacy_bundle: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("VIETTRUST_ENABLE_PRODUCT_IMPORT", raising=False)
    monkeypatch.setattr(app_module, "Segmenter", _FakeLegacySegmenter)

    # 1. Default OFF -> 404 without touching upstream
    off_app = app_module.create_app(legacy_bundle, bundle_mode="legacy")
    called = False

    def fail_if_called(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        raise AssertionError("Upstream must not be called when feature flag is off.")

    off_app.state.product_importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(fail_if_called),
    )
    with TestClient(off_app) as client:
        meta = client.get("/api/v1/model").json()
        assert meta["capabilities"]["product_import"] is False
        res = client.post("/api/v1/product/import", json={"product_url": "https://tiki.vn/p123.html"})
        assert res.status_code == 404
        assert res.json()["code"] == "FEATURE_DISABLED"
        assert called is False

    # 2. Flag ON -> works, enforces 1 req/10s peer rate limit, keeps logs clean, writes no files
    on_app = app_module.create_app(
        legacy_bundle, bundle_mode="legacy", enable_product_import=True,
    )

    def ok_handler(request: httpx.Request) -> httpx.Response:
        if "/api/v2/products/555" in str(request.url):
            return httpx.Response(200, json={"name": "Tai nghe SECRET_TITLE", "description": "Pin tốt"})
        return httpx.Response(200, json={
            "data": [{"content": "Review SECRET_BODY pin tốt", "created_at": 1700000000}],
            "paging": {"last_page": 1},
        })

    on_app.state.product_importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(ok_handler),
    )
    before_files = set(tmp_path.rglob("*"))
    with TestClient(on_app) as client:
        meta = client.get("/api/v1/model").json()
        assert meta["capabilities"]["product_import"] is True
        with caplog.at_level(logging.INFO, logger="reviewtrust.serving"):
            first = client.post("/api/v1/product/import", json={"product_url": "https://tiki.vn/secret-slug-p555.html"})
            second = client.post("/api/v1/product/import", json={"product_url": "https://tiki.vn/secret-slug-p555.html"})
        assert first.status_code == 200
        body = first.json()
        assert body["source"] == "tiki"
        assert len(body["reviews"]) == 1
        assert second.status_code == 429
        assert second.json()["code"] == "RATE_LIMITED"
        assert "Retry-After" in second.headers
        for secret in ("secret-slug", "SECRET_TITLE", "SECRET_BODY", "p555"):
            assert secret not in caplog.text
    assert set(tmp_path.rglob("*")) == before_files


def test_importer_caps_total_review_codepoints_unescapes_name_and_maps_unexpected_errors(
    legacy_bundle: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def long_reviews_handler(request: httpx.Request) -> httpx.Response:
        if "/api/v2/products/777" in str(request.url):
            return httpx.Response(200, json={"name": "Tai nghe &amp; Sạc", "description": "Mô tả"})
        # 20 reviews x 2,500 chars per page -> 3 pages = 60 reviews; 100,000 cap stops at 40 reviews!
        page = int(request.url.params["page"])
        rows = [{"content": ("a" * 2490) + f" p{page}-{i}", "created_at": 1000 - page * 50 - i} for i in range(20)]
        return httpx.Response(200, json={"data": rows, "paging": {"last_page": 3}})

    importer = TikiProductImporter(
        throttle=UpstreamThrottle(min_interval=0.0),
        transport=_mock_transport(long_reviews_handler),
    )
    res = asyncio.run(importer.import_product("https://tiki.vn/tai-nghe-p777.html"))
    assert res["product"]["name"] == "Tai nghe & Sạc"
    assert len(res["reviews"]) == 40
    assert sum(len(item["text"]) for item in res["reviews"]) <= 100_000

    # Unexpected error inside importer maps safely to 502 LOOKUP_FAILED
    monkeypatch.setattr(app_module, "Segmenter", _FakeLegacySegmenter)
    on_app = app_module.create_app(legacy_bundle, bundle_mode="legacy", enable_product_import=True)

    async def boom(_url: str):
        raise RuntimeError("SECRET_UPSTREAM_DUMP")

    monkeypatch.setattr(on_app.state.product_importer, "import_product", boom)
    with TestClient(on_app) as client:
        err = client.post("/api/v1/product/import", json={"product_url": "https://tiki.vn/p777.html"})
        assert err.status_code == 502
        assert err.json()["code"] == "LOOKUP_FAILED"
        assert "SECRET_UPSTREAM_DUMP" not in err.text
