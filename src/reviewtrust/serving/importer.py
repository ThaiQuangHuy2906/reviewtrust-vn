"""Feature-flagged Tiki public product-page importer (SYSTEM_SPEC §3.6, D10)."""

from __future__ import annotations

import asyncio
import html
import ipaddress
import json
import os
import re
import time
from collections.abc import Callable
from typing import Any, Final
from urllib.parse import urlsplit

import httpx

from reviewtrust.serving.errors import ApiError
from reviewtrust.text.normalize import project_light_v2

ALLOWED_HOSTS: Final = frozenset({"tiki.vn", "www.tiki.vn"})
TIKI_PRODUCT_ENDPOINT: Final = "https://tiki.vn/api/v2/products/{product_id}"
TIKI_REVIEWS_ENDPOINT: Final = (
    "https://tiki.vn/api/v2/reviews?product_id={product_id}&limit=20&page={page}&sort=id|desc"
)
UPSTREAM_TIMEOUT_SECONDS: Final = 5.0
TOTAL_IMPORT_DEADLINE_SECONDS: Final = 25.0
MAX_UPSTREAM_BYTES: Final = 2 * 1024 * 1024
MAX_IMPORTED_REVIEWS: Final = 50
MAX_IMPORTED_TOTAL_CODEPOINTS: Final = 100_000
MAX_REVIEW_PAGES: Final = 5
UPSTREAM_MIN_INTERVAL_SECONDS: Final = 1.0
MAX_OUTBOUND_CONCURRENCY: Final = 2
IMPORT_NOTICE_VI: Final = (
    "Các review được nhập trực tiếp từ Tiki; VietTrust không xác minh nguồn gốc, người mua hay độ xác thực của review."
)

_PRODUCT_ID_RE = re.compile(r"(?:^|[-/])p(\d{1,15})(?:\.html)?$", re.IGNORECASE)
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_WS_RE = re.compile(r"\s+")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]*\d){8,10}(?!\d)")

# Deterministic mapping from Tiki root/breadcrumb category names to ViSpamReviews categories.
_CATEGORY_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("điện thoại", "máy tính bảng", "laptop", "máy tính"), "Điện Thoai - Máy Tính"),
    (("máy ảnh", "máy quay"), "Máy Ảnh"),
    (("thiết bị số", "phụ kiện số", "điện tử", "điện lạnh", "âm thanh", "tivi"), "Điện Tử"),
    (("giày", "dép"), "Giày Dép"),
    (("thời trang", "túi thời trang", "phụ kiện thời trang", "đồng hồ"), "Thời Trang"),
    (("làm đẹp", "sức khỏe", "mỹ phẩm", "chăm sóc sắc đẹp"), "Sắc Đẹp"),
    (("nhà cửa", "đời sống", "điện gia dụng", "bách hóa"), "Nhà Cửa - Đời Sống"),
    (("đồ chơi", "mẹ & bé", "mẹ và bé"), "Đồ Chơi"),
    (("thể thao", "dã ngoại"), "Thể Thao"),
    (("ô tô", "xe máy", "xe đạp"), "Phương Tiện"),
    (("nhà sách", "sách"), "Sách"),
)


def is_product_import_enabled() -> bool:
    """Return True only when VIETTRUST_ENABLE_PRODUCT_IMPORT is explicitly enabled."""
    value = os.environ.get("VIETTRUST_ENABLE_PRODUCT_IMPORT", "0").strip().lower()
    return value in {"1", "true", "yes", "on"}


def parse_tiki_product_id(raw_url: str) -> str:
    """Strictly validate a Tiki product URL and extract only its numeric product ID."""
    candidate = raw_url.strip()
    if not candidate or len(candidate) > 2048 or "\\" in candidate or _CONTROL_RE.search(candidate):
        raise ApiError("UNSUPPORTED_URL")
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        raise ApiError("UNSUPPORTED_URL") from None
    if parsed.scheme.lower() != "https":
        raise ApiError("UNSUPPORTED_URL")
    if parsed.username is not None or parsed.password is not None:
        raise ApiError("UNSUPPORTED_URL")
    try:
        port = parsed.port
    except ValueError:
        raise ApiError("UNSUPPORTED_URL") from None
    if port not in (None, 443):
        raise ApiError("UNSUPPORTED_URL")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ApiError("UNSUPPORTED_URL")
    try:
        ipaddress.ip_address(host)
        raise ApiError("UNSUPPORTED_URL")
    except ValueError:
        pass
    path = parsed.path or ""
    lowered_path = path.lower()
    if (
        not path.startswith("/")
        or ".." in path
        or "//" in path
        or "%2e" in lowered_path
        or "%2f" in lowered_path
        or "%5c" in lowered_path
    ):
        raise ApiError("UNSUPPORTED_URL")
    last_segment = path.rsplit("/", 1)[-1]
    match = _PRODUCT_ID_RE.search(last_segment)
    if match is None:
        raise ApiError("UNSUPPORTED_URL")
    product_id = match.group(1)
    if int(product_id) <= 0:
        raise ApiError("UNSUPPORTED_URL")
    return product_id


def mask_pii(text: str) -> str:
    """Redact emails, URLs and phone numbers on ingestion (DATA_SPEC §15.2)."""
    masked = _EMAIL_RE.sub("<EMAIL>", text)
    masked = _URL_RE.sub("<URL>", masked)
    masked = _PHONE_RE.sub("<PHONE>", masked)
    return _WS_RE.sub(" ", masked).strip()


def html_to_text(raw: str) -> str:
    """Strip HTML tags cleanly for product description display."""
    cleaned = _SCRIPT_STYLE_RE.sub(" ", raw)
    cleaned = _TAG_RE.sub(" ", cleaned)
    cleaned = html.unescape(cleaned)
    return _WS_RE.sub(" ", cleaned).strip()


def map_tiki_category(product_payload: dict[str, Any]) -> str | None:
    """Map Tiki breadcrumb/category names to the 12 ViSpamReviews categories or None."""
    candidates: list[str] = []
    breadcrumbs = product_payload.get("breadcrumbs")
    if isinstance(breadcrumbs, list):
        for item in breadcrumbs:
            if isinstance(item, dict) and isinstance(item.get("name"), str):
                candidates.append(item["name"])
    categories = product_payload.get("categories")
    if isinstance(categories, dict) and isinstance(categories.get("name"), str):
        candidates.append(categories["name"])
    for raw_name in candidates:
        lowered = raw_name.lower()
        for keywords, mapped in _CATEGORY_KEYWORDS:
            if any(keyword in lowered for keyword in keywords):
                return mapped
    return None


class UpstreamThrottle:
    """Process-wide async pacing enforcing >= min_interval seconds between upstream HTTP calls."""

    def __init__(
        self,
        *,
        min_interval: float = UPSTREAM_MIN_INTERVAL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], Any] = asyncio.sleep,
    ) -> None:
        self._min_interval = min_interval
        self._clock = clock
        self._sleeper = sleeper
        self._lock = asyncio.Lock()
        self._next_allowed = 0.0

    async def wait(self) -> None:
        async with self._lock:
            now = self._clock()
            if now < self._next_allowed:
                await self._sleeper(self._next_allowed - now)
                now = self._clock()
            self._next_allowed = now + self._min_interval


class TikiProductImporter:
    """Bounded, cookie-free, redirect-free Tiki product & review importer."""

    def __init__(
        self,
        *,
        throttle: UpstreamThrottle | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout_seconds: float = UPSTREAM_TIMEOUT_SECONDS,
        total_deadline_seconds: float = TOTAL_IMPORT_DEADLINE_SECONDS,
        max_bytes: int = MAX_UPSTREAM_BYTES,
        max_reviews: int = MAX_IMPORTED_REVIEWS,
        max_total_codepoints: int = MAX_IMPORTED_TOTAL_CODEPOINTS,
        max_pages: int = MAX_REVIEW_PAGES,
    ) -> None:
        self.throttle = throttle or UpstreamThrottle()
        self._transport = transport
        self._timeout = timeout_seconds
        self._total_deadline_seconds = total_deadline_seconds
        self._max_bytes = max_bytes
        self._max_reviews = max_reviews
        self._max_total_codepoints = max_total_codepoints
        self._max_pages = max_pages
        self._semaphore = asyncio.Semaphore(MAX_OUTBOUND_CONCURRENCY)

    async def _fetch_json(self, client: httpx.AsyncClient, url: str, *, deadline: float) -> dict[str, Any]:
        loop = asyncio.get_running_loop()
        if deadline <= loop.time():
            raise ApiError("TIMEOUT", retryable=True)
        await self.throttle.wait()
        call_timeout = min(self._timeout, deadline - loop.time())
        if call_timeout <= 0:
            raise ApiError("TIMEOUT", retryable=True)

        async def _stream_once() -> bytes:
            async with client.stream("GET", url) as response:
                if response.status_code != 200:
                    raise ApiError("LOOKUP_FAILED")
                content_length = response.headers.get("content-length")
                if content_length is not None:
                    try:
                        if int(content_length) > self._max_bytes:
                            raise ApiError("LOOKUP_FAILED")
                    except ValueError:
                        pass
                buf = bytearray()
                async for chunk in response.aiter_bytes():
                    buf.extend(chunk)
                    if len(buf) > self._max_bytes:
                        raise ApiError("LOOKUP_FAILED")
                return bytes(buf)

        try:
            async with asyncio.timeout(call_timeout):
                raw_body = await _stream_once()
        except ApiError:
            raise
        except (TimeoutError, httpx.TimeoutException):
            raise ApiError("TIMEOUT", retryable=True) from None
        except httpx.HTTPError:
            raise ApiError("LOOKUP_FAILED") from None
        finally:
            # Each import reuses its client for sequential calls. Do not replay upstream cookies.
            client.cookies.clear()

        try:
            parsed = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
            raise ApiError("LOOKUP_FAILED") from None
        if not isinstance(parsed, dict):
            raise ApiError("LOOKUP_FAILED")
        return parsed

    async def import_product(self, product_url: str) -> dict[str, Any]:
        """Validate URL, fetch Tiki product metadata and up to 50 newest text reviews."""
        product_id = parse_tiki_product_id(product_url)
        deadline = asyncio.get_running_loop().time() + self._total_deadline_seconds
        try:
            async with asyncio.timeout_at(deadline):
                return await self._import_product(product_id, deadline=deadline)
        except TimeoutError:
            raise ApiError("TIMEOUT", retryable=True) from None

    async def _import_product(self, product_id: str, *, deadline: float) -> dict[str, Any]:
        headers = {
            "User-Agent": "VietTrust/4.2.0 (academic product review analyzer; +https://github.com)",
            "Accept": "application/json",
        }
        client_kwargs: dict[str, Any] = {
            "headers": headers,
            "follow_redirects": False,
            "trust_env": False,
            "timeout": httpx.Timeout(self._timeout),
        }
        if self._transport is not None:
            client_kwargs["transport"] = self._transport

        async with self._semaphore, httpx.AsyncClient(**client_kwargs) as client:
            product_raw = await self._fetch_json(
                client, TIKI_PRODUCT_ENDPOINT.format(product_id=product_id), deadline=deadline,
            )
            raw_name = product_raw.get("name")
            name = (
                mask_pii(html.unescape(raw_name))[:300]
                if isinstance(raw_name, str) and raw_name.strip()
                else None
            )
            raw_desc = product_raw.get("description") or product_raw.get("short_description")
            description = (
                mask_pii(html_to_text(raw_desc))[:20_000]
                if isinstance(raw_desc, str) and raw_desc.strip()
                else None
            )
            category = map_tiki_category(product_raw)

            collected: list[tuple[int, int, str]] = []
            # New reviews can shift the offsets between consecutive pages.
            seen_review_ids: set[int] = set()
            total_codepoints = 0
            seen_order = 0
            for page in range(1, self._max_pages + 1):
                if len(collected) >= self._max_reviews or total_codepoints >= self._max_total_codepoints:
                    break
                reviews_raw = await self._fetch_json(
                    client, TIKI_REVIEWS_ENDPOINT.format(product_id=product_id, page=page), deadline=deadline,
                )
                rows = reviews_raw.get("data")
                if not isinstance(rows, list) or not rows:
                    break
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    raw_id = row.get("id")
                    review_id = raw_id if type(raw_id) is int and raw_id > 0 else None
                    if review_id is not None and review_id in seen_review_ids:
                        continue
                    # Drop reviewer names, IDs, avatars, images, and seller replies on arrival.
                    content = row.get("content")
                    if not isinstance(content, str) or not content.strip():
                        continue
                    cleaned = mask_pii(content)
                    if not project_light_v2(cleaned):
                        continue
                    if len(cleaned) > 3_000:
                        cleaned = cleaned[:3_000]
                    if total_codepoints + len(cleaned) > self._max_total_codepoints:
                        break
                    created_raw = row.get("created_at")
                    created_at = int(created_raw) if isinstance(created_raw, int) and not isinstance(created_raw, bool) else 0
                    collected.append((created_at, seen_order, cleaned))
                    if review_id is not None:
                        seen_review_ids.add(review_id)
                    total_codepoints += len(cleaned)
                    seen_order += 1
                    if len(collected) >= self._max_reviews:
                        break
                paging = reviews_raw.get("paging")
                last_page = paging.get("last_page") if isinstance(paging, dict) else None
                if isinstance(last_page, int) and page >= last_page:
                    break

        if not collected:
            raise ApiError("NO_VALID_REVIEW")

        collected.sort(key=lambda item: (-item[0], item[1]))
        selected = collected[: self._max_reviews]
        return {
            "product": {"name": name, "category": category, "description": description},
            "reviews": [
                {"review_id": f"r{idx}", "text": text}
                for idx, (_, _, text) in enumerate(selected, start=1)
            ],
            "source": "tiki",
            "notice": IMPORT_NOTICE_VI,
        }
