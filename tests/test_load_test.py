"""Unit tests for the R05 scripted load-test helpers."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ID = "111111111111"
OTHER_BUNDLE_ID = "222222222222"


def _load_module():
    spec = importlib.util.spec_from_file_location("load_test", ROOT / "scripts/load_test.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_load_test_payload_sizes_and_summary_metrics() -> None:
    mod = _load_module()
    product = mod.build_product_50_payload()
    assert len(product["reviews"]) == 50
    assert product["product"]["category"] == "Điện Thoai - Máy Tính"

    csv_lines = mod.build_batch_200_csv().decode("utf-8").strip().splitlines()
    assert len(csv_lines) == 201  # header + 200 rows

    assert mod.percentile([], 95.0) is None
    assert mod.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50.0) == 3.0
    assert mod.percentile([1.0, 2.0, 3.0, 4.0, 5.0], 95.0) == 4.8

    summary = mod.summarize_latencies([0.2, 0.4, 0.6], Counter({200: 3, 429: 1}), 10.0)
    assert summary["total_requests"] == 4
    assert summary["ok_count"] == 3
    assert summary["p50_s"] == 0.4
    assert summary["throughput_rps"] == 0.4
    assert summary["ok_throughput_rps"] == 0.3


def _mock_transport(
    monkeypatch: pytest.MonkeyPatch, handler: Callable[[httpx.Request], httpx.Response],
) -> None:
    client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client(transport=httpx.MockTransport(handler), **kwargs))


@pytest.mark.parametrize(
    ("ready_status", "ready_bundle", "model_bundle", "inference_bundle", "error", "expected_posts"),
    [
        (503, None, BUNDLE_ID, BUNDLE_ID, "ready", 0),
        (200, None, BUNDLE_ID, BUNDLE_ID, "bundle", 0),
        (200, BUNDLE_ID, OTHER_BUNDLE_ID, OTHER_BUNDLE_ID, "bundle", 0),
        (200, BUNDLE_ID, BUNDLE_ID, OTHER_BUNDLE_ID, "bundle", 1),
    ],
)
def test_load_rejects_unverified_bundle_identity(
    monkeypatch: pytest.MonkeyPatch, ready_status: int, ready_bundle: str | None,
    model_bundle: str, inference_bundle: str, error: str, expected_posts: int,
) -> None:
    mod = _load_module()
    posted_to: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/readyz":
            return httpx.Response(ready_status, json={"bundle_id": ready_bundle})
        if path == "/api/v1/model":
            return httpx.Response(200, json={"bundle_id": model_bundle, "model_id": "M4"})
        assert request.method == "POST"
        posted_to.append(path)
        return httpx.Response(200, json={"bundle_id": inference_bundle})

    _mock_transport(monkeypatch, handler)
    with pytest.raises(RuntimeError, match=error):
        asyncio.run(mod.run_load_test("http://fixture.invalid", duration_seconds=1, users=1, endpoints=("analyze",)))
    assert len(posted_to) == expected_posts


def test_load_records_matching_bundle_and_rejects_wrong_explicit_target(monkeypatch: pytest.MonkeyPatch) -> None:
    mod = _load_module()
    posted_to: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            posted_to.append(request.url.path)
        return httpx.Response(200, json={"bundle_id": BUNDLE_ID, "model_id": "M4", "insight_model_id": "I2"})

    _mock_transport(monkeypatch, handler)
    options = {"duration_seconds": 1, "users": 1, "endpoints": ("analyze",)}
    with pytest.raises(RuntimeError, match="--expected-bundle"):
        asyncio.run(mod.run_load_test("http://fixture.invalid", expected_bundle=OTHER_BUNDLE_ID, **options))
    assert posted_to == []

    report = asyncio.run(mod.run_load_test("http://fixture.invalid", expected_bundle=BUNDLE_ID, **options))
    assert posted_to == ["/api/v1/analyze"]
    assert report["bundle_id"] == BUNDLE_ID
    assert report["model_id"] == "M4"
    assert report["insight_model_id"] == "I2"
    assert report["endpoints"]["analyze"]["ok_count"] == 1
    assert report["endpoints"]["analyze"]["within_budget"] is True
