"""Polite, resumable collector for VietTrust-Live versions from Tiki's public interface (DATA_SPEC §15.2).

Guarantees, each covered by ``tests/test_tiki_collector.py`` with a fake HTTP client:

* **rule first** — the selection rule is a YAML file whose SHA-256 is recorded in the output; the decision
  that fixes it must be committed before the first request (decisions.md D11, D-33);
* **politeness** — robots.txt is read first and every endpoint pattern must be allowed for our User-Agent; at
  least ``min_seconds_between_requests`` between requests; a hard request budget; no cookies, no login;
* **stop, never evade** — HTTP 403 or 429, a robots disallow or an exhausted budget stops the run
  (:class:`CollectionStopped`); only network errors and 5xx answers are retried, twice, with back-off;
* **privacy on ingestion** — review responses are reduced to text, rating and time before anything is written;
  phone numbers, emails and URLs become placeholders; listing and product responses hold shop/product data
  only;
* **resumable without duplicates** — every response is cached on disk under its request; a rerun reads the
  cache and sends no request twice; reviews repeated across page boundaries are dropped by a content key;
* **frozen output** — the dataset file is written once; a different result never overwrites an existing
  version.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import json
import re
import statistics
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Protocol

import yaml

from reviewtrust.data.errors import CollectionStopped, SchemaError
from reviewtrust.data.storage import atomic_write, json_bytes, write_once

TZ = dt.timezone(dt.timedelta(hours=7))  # Asia/Ho_Chi_Minh
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(
    r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|vn|net|org|info|biz|me|ee|ly|io|co|gl)\b(?:/\S*)?",
    re.IGNORECASE,
)
PHONE = re.compile(r"(?<![\w.,])(?:\+84|84|0)(?:[\s.-]?\d){8,10}(?![\w.,]?\d)")


# ----------------------------------------------------------------------------------------------- sanitizing
def redact(text: str) -> tuple[str, Counter[str]]:
    """Replace emails, URLs and phone numbers with ``<EMAIL>``, ``<URL>``, ``<PHONE>``; return text and
    counts."""
    counts: Counter[str] = Counter()
    for name, pattern in (("email", EMAIL), ("url", URL), ("phone", PHONE)):
        text, n = pattern.subn(f"<{name.upper()}>", text)
        counts[name] += n
    return text, counts


class _Text(HTMLParser):
    BLOCKS = frozenset(
        {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol"}
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def html_to_text(fragment: str) -> str:
    """Plain text of an HTML description: tags removed, entities decoded, blank lines and space runs
    collapsed."""
    parser = _Text()
    parser.feed(fragment or "")
    lines = (re.sub(r"[ \t ]+", " ", line).strip() for line in "".join(parser.parts).splitlines())
    return "\n".join(line for line in lines if line)


def norm_name(name: str) -> str:
    """Key used to skip repeated products: NFC, lowercase, whitespace collapsed."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", name).lower()).strip()


def sanitize_review(r: dict[str, Any]) -> dict[str, Any] | None:
    """Keep only text (NFC, redacted), rating and creation time of a review with text; drop everything
    else."""
    text = unicodedata.normalize("NFC", str(r.get("content") or "")).strip()
    if not text:
        return None
    return {"content": redact(text)[0], "rating": int(r["rating"]), "created_at": int(r["created_at"])}


def review_key(r: dict[str, Any]) -> str:
    """Content key that identifies a sanitized review across page boundaries without storing a review ID."""
    digest = hashlib.sha256(r["content"].encode("utf-8")).hexdigest()[:16]
    return f"{r['created_at']}:{r['rating']}:{digest}"


# ----------------------------------------------------------------------------------------------- the rule
@dataclass(frozen=True)
class CategoryQuota:
    tiki_category_id: int
    name: str
    quota: int


@dataclass(frozen=True)
class Rule:
    """Selection rule of one VietTrust-Live version (the YAML file in ``configs/live/``)."""

    version: str
    categories: tuple[CategoryQuota, ...]
    sort: str
    page_size: int
    max_listing_pages: int
    min_listed_review_count: int
    min_text_reviews: int
    reviews_since: dt.date
    review_pages: int
    review_page_size: int
    review_sort: str
    max_reviews_per_product: int
    min_seconds_between_requests: float
    timeout_seconds: float
    max_requests: int
    retries: int
    user_agent: str
    api: str
    model_category: str
    exclude_versions: tuple[str, ...]
    max_total_products: int
    max_total_reviews: int
    sha256: str = field(default="")

    @classmethod
    def from_yaml(cls, path: Path) -> Rule:
        """Load and validate the rule; ``sha256`` is the hash of the file bytes."""
        data = Path(path).read_bytes()
        d = yaml.safe_load(data.decode("utf-8"))
        try:
            return cls(
                version=str(d["version"]),
                categories=tuple(
                    CategoryQuota(int(c["tiki_category_id"]), str(c["name"]), int(c["quota"]))
                    for c in d["categories"]
                ),
                sort=str(d["listing"]["sort"]),
                page_size=int(d["listing"]["page_size"]),
                max_listing_pages=int(d["listing"]["max_pages"]),
                min_listed_review_count=int(d["eligibility"]["min_listed_review_count"]),
                min_text_reviews=int(d["eligibility"]["min_text_reviews"]),
                reviews_since=dt.date.fromisoformat(str(d["eligibility"]["reviews_since"])),
                review_pages=int(d["eligibility"]["review_pages"]),
                review_page_size=int(d["eligibility"]["review_page_size"]),
                review_sort=str(d["eligibility"]["review_sort"]),
                max_reviews_per_product=int(d["keep"]["max_reviews_per_product"]),
                min_seconds_between_requests=float(d["politeness"]["min_seconds_between_requests"]),
                timeout_seconds=float(d["politeness"]["timeout_seconds"]),
                max_requests=int(d["politeness"]["max_requests"]),
                retries=int(d["politeness"]["retries_on_transient_errors"]),
                user_agent=str(d["politeness"]["user_agent"]),
                api=str(d["api"]),
                model_category=str(d["model_category"]),
                exclude_versions=tuple(str(v) for v in d["exclude"]["live_versions"]),
                max_total_products=int(d["cap"]["max_total_products"]),
                max_total_reviews=int(d["cap"]["max_total_reviews"]),
                sha256=hashlib.sha256(data).hexdigest(),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise SchemaError(f"invalid collection rule {path}: {exc}") from exc

    @property
    def since_ts(self) -> int:
        """Unix time of ``reviews_since`` at 00:00 in Vietnam."""
        return int(dt.datetime.combine(self.reviews_since, dt.time(), tzinfo=TZ).timestamp())

    def endpoint_paths(self) -> list[str]:
        """Representative request paths checked against robots.txt before the first data request."""
        return ["/api/personalish/v1/blocks/listings", "/api/v2/products/1", "/api/v2/reviews"]


# ----------------------------------------------------------------------------------------------- HTTP
class Fetcher(Protocol):
    """Anything that can GET a URL and return (status, body)."""

    def __call__(self, url: str, headers: dict[str, str], timeout: float) -> tuple[int, bytes]: ...


def urllib_fetch(url: str, headers: dict[str, str], timeout: float) -> tuple[int, bytes]:
    """Plain GET without cookies; HTTP errors are returned as their status code."""
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), bytes(resp.read())
    except urllib.error.HTTPError as err:
        return int(err.code), b""


class PoliteClient:
    """Rate-limited GET client with a request budget; counts every request it sends."""

    def __init__(
        self,
        rule: Rule,
        fetch: Fetcher = urllib_fetch,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.rule, self.fetch, self.sleep, self.clock = rule, fetch, sleep, clock
        self.sent = 0
        self.retried = 0
        self._last: float | None = None

    def get(self, url: str, accept: str = "application/json") -> bytes:
        """GET ``url`` politely; stop on 403/429 or budget; retry network errors and 5xx at most ``retries``
        times."""
        for attempt in range(self.rule.retries + 1):
            if self.sent >= self.rule.max_requests:
                raise CollectionStopped(f"request budget of {self.rule.max_requests} reached")
            if self._last is not None:
                wait = self._last + self.rule.min_seconds_between_requests - self.clock()
                if wait > 0:
                    self.sleep(wait)
            try:
                status, body = self.fetch(
                    url, {"User-Agent": self.rule.user_agent, "Accept": accept}, self.rule.timeout_seconds
                )
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                status, body = -1, b""
            finally:
                self._last = self.clock()
                self.sent += 1
            if status in (403, 429):
                raise CollectionStopped(f"HTTP {status} on {url.split('?')[0]} after {self.sent} requests")
            if status == 200:
                return body
            if status == -1 or status >= 500:
                if attempt < self.rule.retries:
                    self.retried += 1
                    self.sleep(2.0 * (attempt + 1))
                    continue
                raise CollectionStopped(f"transient errors persisted on {url.split('?')[0]}")
            raise CollectionStopped(f"unexpected HTTP {status} on {url.split('?')[0]}")
        raise CollectionStopped("unreachable")


class CachedApi:
    """Tiki API calls with an on-disk cache; review pages are sanitized before they are cached."""

    def __init__(self, client: PoliteClient, raw_dir: Path) -> None:
        self.client, self.raw_dir = client, Path(raw_dir)
        self.cache_hits = 0

    def _cached(self, name: str, fetch: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        path = self.raw_dir / name
        if path.exists():
            self.cache_hits += 1
            loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
            return loaded
        doc = fetch()
        atomic_write(path, json_bytes(doc))
        return doc

    def _json(self, path: str) -> dict[str, Any]:
        doc: dict[str, Any] = json.loads(self.client.get(f"{self.client.rule.api}{path}").decode("utf-8"))
        return doc

    def listing(self, cat: int, page: int) -> dict[str, Any]:
        r = self.client.rule
        return self._cached(
            f"listing_{cat}_p{page}.json",
            lambda: self._json(
                f"/personalish/v1/blocks/listings?limit={r.page_size}&category={cat}"
                f"&page={page}&sort={r.sort}"
            ),
        )

    def product(self, pid: int) -> dict[str, Any]:
        return self._cached(f"product_{pid}.json", lambda: self._json(f"/v2/products/{pid}"))

    def review_page(self, pid: int, page: int) -> dict[str, Any]:
        """Sanitized review page: kept text reviews plus the raw row count and the last raw creation time."""
        r = self.client.rule

        def fetch() -> dict[str, Any]:
            sort = urllib.parse.quote(r.review_sort, safe="")
            resp = self._json(
                f"/v2/reviews?product_id={pid}&page={page}&limit={r.review_page_size}&sort={sort}"
            )
            rows = resp.get("data") or []
            kept = [s for s in (sanitize_review(x) for x in rows) if s]
            return {
                "paging": resp.get("paging"),
                "raw_rows": len(rows),
                "last_created_at": int(rows[-1]["created_at"]) if rows else None,
                "data": kept,
            }

        return self._cached(f"reviews_{pid}_p{page}.json", fetch)


def check_robots(client: PoliteClient, rule: Rule) -> str:
    """Fetch robots.txt (one request), refuse if any endpoint pattern is disallowed; return its SHA-256."""
    base = rule.api.rsplit("/api", 1)[0]
    body = client.get(f"{base}/robots.txt", accept="text/plain")
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(body.decode("utf-8", errors="replace").splitlines())
    for path in rule.endpoint_paths():
        if not parser.can_fetch(rule.user_agent, f"{base}{path}"):
            raise CollectionStopped(f"robots.txt disallows {path}")
    return hashlib.sha256(body).hexdigest()


# ----------------------------------------------------------------------------------------------- collection
@dataclass
class Collected:
    products: list[dict[str, Any]]
    reviews: list[dict[str, Any]]
    per_category: list[dict[str, Any]]
    order_pairs: int
    order_inversions: int
    cross_page_duplicates: int


def recent_text_reviews(api: CachedApi, pid: int, rule: Rule) -> tuple[list[dict[str, Any]], int, int, int]:
    """Most recent text reviews since the rule date (newest first, at most the cap), plus order/duplicate
    counts."""
    kept: list[dict[str, Any]] = []
    seen: set[str] = set()
    stamps: list[int] = []
    dups = 0
    for page in range(1, rule.review_pages + 1):
        resp = api.review_page(pid, page)
        for row in resp["data"]:
            key = review_key(row)
            if key in seen:
                dups += 1
                continue
            seen.add(key)
            stamps.append(int(row["created_at"]))
            if row["created_at"] >= rule.since_ts:
                kept.append(row)
        last = resp.get("last_created_at")
        too_old = last is not None and int(last) < rule.since_ts
        last_page = int((resp.get("paging") or {}).get("last_page") or 0)
        if len(kept) >= rule.max_reviews_per_product or too_old or page >= last_page:
            break
    pairs = max(0, len(stamps) - 1)
    inversions = sum(b > a for a, b in itertools.pairwise(stamps))
    return kept[: rule.max_reviews_per_product], pairs, inversions, dups


def collect(
    api: CachedApi, rule: Rule, exclude_ids: set[int], exclude_names: set[str], start_index: int = 0
) -> Collected:
    """Apply the rule to the listings; ``exclude_*`` hold products of earlier versions (never re-selected)."""
    products: list[dict[str, Any]] = []
    reviews: list[dict[str, Any]] = []
    per_cat: list[dict[str, Any]] = []
    seen_ids, seen_names = set(exclude_ids), set(exclude_names)
    order_pairs = order_inv = dups = 0
    for cat in rule.categories:
        stats: Counter[str] = Counter()
        taken = 0
        for page in range(1, rule.max_listing_pages + 1):
            listing = api.listing(cat.tiki_category_id, page)
            items = listing.get("data") or []
            if page == 1 and items:
                first = api.product(int(items[0]["id"]))
                got = ((first.get("breadcrumbs") or [{}])[0]).get("name")
                if got != cat.name:
                    raise CollectionStopped(
                        f"category {cat.tiki_category_id} is {got!r}, rule says {cat.name!r}"
                    )
            for rank, it in enumerate(items, start=(page - 1) * rule.page_size + 1):
                if taken >= cat.quota:
                    break
                stats["listed"] += 1
                pid, key = int(it["id"]), norm_name(str(it.get("name") or ""))
                if it.get("advertisement"):
                    stats["skipped_advertisement"] += 1
                    continue
                if pid in exclude_ids or key in exclude_names:
                    stats["skipped_in_earlier_version"] += 1
                    continue
                if pid in seen_ids or key in seen_names:
                    stats["skipped_duplicate"] += 1
                    continue
                seen_ids.add(pid)
                seen_names.add(key)
                if int(it.get("review_count") or 0) < rule.min_listed_review_count:
                    stats["skipped_fewer_than_min_reviews_listed"] += 1
                    continue
                kept, pairs, inv, dup = recent_text_reviews(api, pid, rule)
                order_pairs, order_inv, dups = order_pairs + pairs, order_inv + inv, dups + dup
                if len(kept) < rule.min_text_reviews:
                    stats["skipped_fewer_than_min_recent_text_reviews"] += 1
                    continue
                prod = api.product(pid)
                index = start_index + len(products)
                products.append(
                    {
                        "product_index": index,
                        "product_id": pid,
                        "tiki_category_id": cat.tiki_category_id,
                        "tiki_category": cat.name,
                        "listing_rank": rank,
                        "name": prod.get("name") or it.get("name"),
                        "url": f"https://tiki.vn/{prod.get('url_path') or it.get('url_path')}",
                        "category_path": [b.get("name") for b in prod.get("breadcrumbs") or []],
                        "description": html_to_text(str(prod.get("description") or "")),
                        "model_category": rule.model_category,
                        "n_reviews": len(kept),
                    }
                )
                for k, r in enumerate(kept):
                    reviews.append(
                        {
                            "live_id": f"live-{rule.version}:{index:02d}:{k:02d}",
                            "product_index": index,
                            "text": r["content"],
                            "rating": r["rating"],
                            "date": dt.datetime.fromtimestamp(r["created_at"], TZ).date().isoformat(),
                        }
                    )
                taken += 1
            last_page = int((listing.get("paging") or {}).get("last_page") or 0)
            if taken >= cat.quota or page >= last_page:
                break
        per_cat.append(
            {
                "tiki_category_id": cat.tiki_category_id,
                "tiki_category": cat.name,
                "quota": cat.quota,
                "selected": taken,
                "shortfall": cat.quota - taken,
                **dict(sorted(stats.items())),
            }
        )
    return Collected(products, reviews, per_cat, order_pairs, order_inv, dups)


def facts(
    rule: Rule,
    result: Collected,
    client: PoliteClient,
    api: CachedApi,
    robots_sha256: str,
    dataset_sha256: str,
    collected_on: str,
) -> dict[str, Any]:
    """Public, text-free summary of a collection run."""
    per_product = [p["n_reviews"] for p in result.products]
    lengths = sorted(len(r["text"]) for r in result.reviews)
    years = Counter(r["date"][:4] for r in result.reviews)
    return {
        "generator": "scripts/collect_live_v2.py (VietTrust)",
        "platform": "tiki",
        "version": rule.version,
        "collected_on": collected_on,
        "rule_file_sha256": rule.sha256,
        "robots_txt_sha256": robots_sha256,
        "user_agent": rule.user_agent,
        "min_seconds_between_requests": rule.min_seconds_between_requests,
        "requests_sent": client.sent,
        "retries": client.retried,
        "cache_hits": api.cache_hits,
        "reviews_since": rule.reviews_since.isoformat(),
        "categories": result.per_category,
        "products": len(result.products),
        "reviews": len(result.reviews),
        "reviews_per_product": {
            "min": min(per_product, default=0),
            "median": statistics.median(per_product) if per_product else 0,
            "max": max(per_product, default=0),
        },
        "ratings": {str(s): sum(r["rating"] == s for r in result.reviews) for s in range(1, 6)},
        "review_years": dict(sorted(years.items())),
        "review_months": {
            "first": min((r["date"][:7] for r in result.reviews), default=None),
            "last": max((r["date"][:7] for r in result.reviews), default=None),
        },
        "review_chars": {
            "p50": lengths[len(lengths) // 2] if lengths else 0,
            "p90": lengths[int(0.9 * (len(lengths) - 1))] if lengths else 0,
        },
        "order_check": {"adjacent_pairs": result.order_pairs, "newer_after_older": result.order_inversions},
        "cross_page_duplicates_dropped": result.cross_page_duplicates,
        "products_with_description": sum(bool(p["description"]) for p in result.products),
        "dataset_file": f"data/live/{rule.version}/viettrust_live_{rule.version}.json (private)",
        "dataset_sha256": dataset_sha256,
    }


def write_dataset(out_dir: Path, rule: Rule, result: Collected, collected_on: str) -> tuple[Path, str]:
    """Write the dataset once; an existing file with different content stops with FrozenArtifactError."""
    doc = {
        "collected_on": collected_on,
        "rule": f"configs/live/live_{rule.version}.yaml (sha256 {rule.sha256})",
        "version": rule.version,
        "products": result.products,
        "reviews": result.reviews,
    }
    data = json_bytes(doc)
    path = Path(out_dir) / f"viettrust_live_{rule.version}.json"
    write_once(path, data)
    return path, hashlib.sha256(data).hexdigest()
