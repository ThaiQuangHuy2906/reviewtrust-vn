"""Reproducible R05 load test for VietTrust serving endpoints (SYSTEM_SPEC §7).

Uses only team-authored synthetic Vietnamese review text and records strictly
aggregate timing, status counts, and metadata (never raw text or predictions).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import time
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

AUTHORED_SINGLE_REVIEWS: tuple[str, ...] = (
    "Pin dùng từ sáng tới tối vẫn ổn, màn hình nhìn rõ khi học trực tuyến.",
    "Shop giao hàng nhanh, hộp được bọc cẩn thận và nhân viên lịch sự.",
    "Máy chạy mượt khi mở nhiều tác vụ, nhưng loa ngoài hơi nhỏ trong phòng rộng.",
    "Bàn phím gõ êm, tuy nhiên phím cách hơi cứng khi nhấn ở cạnh bên.",
    "Sạc nhanh ổn định, nhiệt độ máy tăng nhẹ lúc chơi trò chơi lâu.",
)

AUTHORED_EXPLAIN_REVIEW = (
    "Pin dùng ổn cả ngày nhưng màn hình hơi tối khi ra ngoài trời, "
    "còn shop giao hàng nhanh và đóng gói cẩn thận."
)

AUTHORED_PRODUCT_BASE: tuple[str, ...] = (
    "Pin dùng rất tốt, cả ngày mới cần sạc lại.",
    "Pin ổn và máy mát khi dùng tác vụ văn phòng.",
    "Pin yếu hơn mong đợi, chiều đã phải cắm sạc.",
    "Màn hình đẹp, màu sắc rõ ràng khi xem tài liệu.",
    "Màn hình sắc nét nhưng độ sáng ngoài nắng hơi thấp.",
    "Camera chụp đủ sáng đẹp, ban đêm hơi nhiễu hạt.",
    "Hiệu năng mượt, chuyển ứng dụng không bị khựng.",
    "Thiết kế gọn nhẹ, cầm một tay thoải mái.",
    "Shop giao hàng nhanh, đóng gói chắc chắn.",
    "Nhân viên tư vấn nhiệt tình, bảo hành rõ ràng.",
)


def build_product_50_payload() -> dict[str, Any]:
    """Build a 50-review authored product request matching SYSTEM_SPEC §7."""
    reviews = [
        {"review_id": f"r{i + 1}", "text": f"{AUTHORED_PRODUCT_BASE[i % len(AUTHORED_PRODUCT_BASE)]} (mẫu {i + 1})"}
        for i in range(50)
    ]
    return {
        "product": {
            "name": "Điện thoại Mẫu Kiểm Tải R05",
            "category": "Điện Thoai - Máy Tính",
            "description": "Điện thoại màn hình 6.5 inch, pin 5000mAh, sạc nhanh, camera 50MP.",
        },
        "reviews": reviews,
    }


def build_batch_200_csv() -> bytes:
    """Build a 200-row authored CSV payload matching SYSTEM_SPEC §7."""
    lines = ["row_id,review_text,product_category"]
    for i in range(200):
        text = AUTHORED_PRODUCT_BASE[i % len(AUTHORED_PRODUCT_BASE)]
        lines.append(f'r{i + 1},"{text} (dòng {i + 1})","Điện Thoai - Máy Tính"')
    return ("\n".join(lines) + "\n").encode("utf-8")


def percentile(values: list[float], pct: float) -> float | None:
    """Compute linear-interpolated percentile on sorted latency values."""
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (pct / 100.0) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def summarize_latencies(latencies_s: list[float], status_counts: Counter[int | str], elapsed_s: float) -> dict[str, Any]:
    """Summarize latencies (for HTTP 200 responses only) and status codes."""
    ok_count = status_counts.get(200, 0)
    total = sum(status_counts.values())
    return {
        "total_requests": total,
        "status_counts": {str(k): v for k, v in sorted(status_counts.items(), key=lambda kv: str(kv[0]))},
        "ok_count": ok_count,
        "throughput_rps": round(total / elapsed_s, 4) if elapsed_s > 0 else 0.0,
        "ok_throughput_rps": round(ok_count / elapsed_s, 4) if elapsed_s > 0 else 0.0,
        "p50_s": round(val, 4) if (val := percentile(latencies_s, 50.0)) is not None else None,
        "p95_s": round(val, 4) if (val := percentile(latencies_s, 95.0)) is not None else None,
        "max_s": round(max(latencies_s), 4) if latencies_s else None,
        "min_s": round(min(latencies_s), 4) if latencies_s else None,
    }


@dataclass
class EndpointStats:
    latencies_s: list[float]
    statuses: Counter[int | str]


def _response_metadata(response: httpx.Response) -> dict[str, Any]:
    """Require a JSON object that identifies the response's bundle."""
    try:
        value = response.json()
    except ValueError:
        value = None
    if isinstance(value, dict) and isinstance(value.get("bundle_id"), str) and value["bundle_id"]:
        return value
    raise RuntimeError("Expected a JSON object with a bundle ID.")


async def _timed_call(
    client: httpx.AsyncClient, endpoint: str, idx: int, bundle_id: str,
) -> tuple[int | str, float]:
    t0 = time.perf_counter()
    try:
        if endpoint == "analyze":
            review = AUTHORED_SINGLE_REVIEWS[idx % len(AUTHORED_SINGLE_REVIEWS)]
            res = await client.post("/api/v1/analyze", json={"review_text": review}, timeout=45.0)
        elif endpoint == "explain":
            res = await client.post("/api/v1/explain", json={"review_text": AUTHORED_EXPLAIN_REVIEW}, timeout=45.0)
        elif endpoint == "product_50":
            res = await client.post("/api/v1/product/analyze", json=build_product_50_payload(), timeout=110.0)
        elif endpoint == "batch_200":
            res = await client.post(
                "/api/v1/batch",
                files={"file": ("load_200.csv", build_batch_200_csv(), "text/csv")},
                headers={"Accept": "application/json"},
                timeout=140.0,
            )
        else:
            raise ValueError(f"Unknown endpoint: {endpoint}")
        elapsed = time.perf_counter() - t0
        if res.status_code == 200 and _response_metadata(res)["bundle_id"] != bundle_id:
            raise RuntimeError("An inference response used a different bundle ID.")
        return res.status_code, elapsed
    except httpx.TimeoutException:
        return "client_timeout", time.perf_counter() - t0
    except httpx.HTTPError:
        return "http_error", time.perf_counter() - t0


async def run_load_test(
    base_url: str,
    *,
    duration_seconds: int = 300,
    users: int = 2,
    respect_rate_limits: bool = True,
    endpoints: tuple[str, ...] = ("analyze", "explain", "product_50", "batch_200"),
    expected_bundle: str | None = None,
) -> dict[str, Any]:
    """Measure warm serving latency for a single verified bundle."""
    valid_order = ("batch_200", "product_50", "explain", "analyze")
    selected = tuple(ep for ep in valid_order if ep in set(endpoints))
    if not selected:
        raise ValueError("At least one valid endpoint must be selected.")
    stats: dict[str, EndpointStats] = {name: EndpointStats([], Counter()) for name in selected}
    started_utc = datetime.now(UTC).isoformat()

    # Minimum spacing per endpoint across the shared peer IP to measure clean inference
    # latency without drowning every endpoint in HTTP 429 from instance rate limits.
    min_spacing = {
        "analyze": 3.2,      # <= 20/min/peer
        "explain": 16.0,     # <= 4/min/peer
        "product_50": 21.0,  # <= 3/min/peer
        "batch_200": 155.0,  # <= 2/5min/peer
    }
    next_allowed = {name: 0.0 for name in stats}
    schedule_lock = asyncio.Lock()

    async with httpx.AsyncClient(base_url=base_url.rstrip("/"), follow_redirects=False) as client:
        ready = await client.get("/readyz", timeout=30.0)
        if ready.status_code != 200:
            raise RuntimeError(f"Target is not ready (HTTP {ready.status_code}).")
        model_res = await client.get("/api/v1/model", timeout=30.0)
        if model_res.status_code != 200:
            raise RuntimeError(f"Target model metadata is unavailable (HTTP {model_res.status_code}).")
        bundle_id = _response_metadata(ready)["bundle_id"]
        model_json = _response_metadata(model_res)
        if model_json["bundle_id"] != bundle_id:
            raise RuntimeError("Readiness and model metadata must identify the same bundle.")
        if expected_bundle is not None and bundle_id != expected_bundle:
            raise RuntimeError("Target bundle does not match --expected-bundle.")

        wall_start = time.monotonic()
        end_time = wall_start + duration_seconds
        counter = 0

        async def pick_endpoint() -> str | None:
            async with schedule_lock:
                now = time.monotonic()
                if now >= end_time:
                    return None
                if not respect_rate_limits:
                    nonlocal counter
                    choice = selected[counter % len(selected)]
                    counter += 1
                    return choice
                # Prefer heavier endpoints whenever their rate-limit slot is open so we get
                # multi-sample warm p50/p95 for all selected budgets within the window.
                for candidate in selected:
                    if now >= next_allowed[candidate]:
                        next_allowed[candidate] = now + min_spacing[candidate]
                        return candidate
                return None

        async def worker(worker_id: int) -> None:
            local_idx = worker_id
            while time.monotonic() < end_time:
                ep = await pick_endpoint()
                if ep is None:
                    await asyncio.sleep(0.25)
                    continue
                status, dt = await _timed_call(client, ep, local_idx, bundle_id)
                local_idx += 1
                stats[ep].statuses[status] += 1
                if status == 200:
                    stats[ep].latencies_s.append(dt)

        workers = [asyncio.create_task(worker(i)) for i in range(users)]
        try:
            await asyncio.gather(*workers)
        except RuntimeError:
            for task in workers:
                task.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            raise
        elapsed_s = time.monotonic() - wall_start

    budgets = {
        "analyze": {"metric": "p95_s", "limit_s": 1.5},
        "explain": {"metric": "p95_s", "limit_s": 10.0},
        "product_50": {"metric": "p95_s", "limit_s": 20.0},
        "batch_200": {"metric": "max_s", "limit_s": 60.0},
    }
    endpoints_out: dict[str, Any] = {}
    all_latencies: list[float] = []
    all_statuses: Counter[int | str] = Counter()
    for name, ep_stats in stats.items():
        summary = summarize_latencies(ep_stats.latencies_s, ep_stats.statuses, elapsed_s)
        metric_key = str(budgets[name]["metric"])
        limit_s = float(budgets[name]["limit_s"])
        observed = summary[metric_key]
        summary["budget_metric"] = metric_key
        summary["budget_limit_s"] = limit_s
        summary["within_budget"] = (observed is not None and observed <= limit_s)
        endpoints_out[name] = summary
        all_latencies.extend(ep_stats.latencies_s)
        all_statuses.update(ep_stats.statuses)

    return {
        "target_url": base_url.rstrip("/"),
        "started_utc": started_utc,
        "completed_utc": datetime.now(UTC).isoformat(),
        "duration_s": round(elapsed_s, 3),
        "concurrent_users": users,
        "respect_rate_limits": respect_rate_limits,
        "bundle_id": bundle_id,
        "model_id": model_json.get("model_id"),
        "insight_model_id": model_json.get("insight_model_id"),
        "stage": model_json.get("stage"),
        "overall": summarize_latencies(all_latencies, all_statuses, elapsed_s),
        "endpoints": endpoints_out,
        "predictions_saved": False,
        "corpus_used": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run VietTrust R05 load test against a deployed URL.")
    parser.add_argument("url", help="Base URL of the deployed service, e.g. https://...")
    parser.add_argument("--expected-bundle", help="Bundle ID that must be active at the target URL.")
    parser.add_argument("--duration", type=int, default=300, help="Test duration in seconds (default 300).")
    parser.add_argument("--users", type=int, default=2, help="Concurrent users (default 2).")
    parser.add_argument(
        "--endpoints",
        default="analyze,explain,product_50,batch_200",
        help="Comma-separated endpoint subset from analyze,explain,product_50,batch_200.",
    )
    parser.add_argument("--ignore-rate-limits", action="store_true", help="Do not pace calls to peer rate limits.")
    parser.add_argument("--output", type=Path, help="Optional JSON output path for aggregate results.")
    args = parser.parse_args()
    selected_endpoints = tuple(part.strip() for part in args.endpoints.split(",") if part.strip())
    result = asyncio.run(
        run_load_test(
            args.url,
            duration_seconds=args.duration,
            users=args.users,
            respect_rate_limits=not args.ignore_rate_limits,
            endpoints=selected_endpoints,
            expected_bundle=args.expected_bundle,
        )
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
