"""Unlabelled development pool from a review source (decision D-40): schema, sampling, checkpoints, audit,
export.

This module is source-agnostic. A source adapter implements :class:`ReviewSource` (listing discovery, product
details, review pages in two verified orders); everything else lives here and is tested with fixtures:

* canonical record schema ``extra_review_v1`` (``label_status`` always ``unlabeled``), stable record IDs;
* versioned transforms: ``description_text_v1`` (HTML → text with a bounded second entity pass) and the PII
  redaction of :func:`reviewtrust.data.tiki.redact`;
* sampling: component A (baseline: the source's verified newest-first order) and component B (purposive: the
  source's own low-rating filter), merged without double counting; selection reasons kept per record;
* quotas, per-shop and per-model diversity caps, product/review caps, per-product write-once checkpoints;
* overlap audit against protected sets, annotation-candidate selection and CSV export with a formula guard.

No source adapter for Shopee exists: access was stopped by a login wall and a CAPTCHA (D-40), so no Shopee
endpoint or schema was observed and none is assumed here.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import html
import io
import itertools
import json
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import numpy as np
import yaml

from reviewtrust.data.dedup import dup_key, near_duplicates
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.groups import normalize_description
from reviewtrust.data.quality import text_flags
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.tiki import html_to_text, redact
from reviewtrust.text.normalize import has_letter, project_light_v1

SCHEMA_VERSION = "extra_review_v1"
DESCRIPTION_VIEW = "description_text_v1"
SANITIZER = "redact_v1"
TZ = dt.timezone(dt.timedelta(hours=7))
ENTITY = re.compile(r"&(?:[a-zA-Z][a-zA-Z0-9]{1,31}|#\d{1,7}|#[xX][0-9a-fA-F]{1,6});")
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
CANDIDATE_FLAGS: tuple[str, ...] = (
    "low_rating",
    "very_short",
    "long",
    "no_diacritics",
    "informal_token",
    "emoji",
    "service_word",
    "negation",
    "contrast_word",
    "repeat_run_4",
)
"""Observable flags used only to pick annotation candidates; they are not labels and are never shown to
annotators."""


# ----------------------------------------------------------------------------------------------- source
# interface
@dataclass(frozen=True)
class ProductRef:
    """A product as listed by a discovery page, in listed order."""

    source: str
    product_id: str
    url: str
    listed_name: str
    shop_id: str | None = None
    sponsored: bool = False
    listing_rank: int = 0
    discovery: str = ""
    listed_review_count: int | None = None  # what the listing says, when it says it (saves requests)


@dataclass(frozen=True)
class ProductInfo:
    """Product context as the source returned it; ``description_format`` says how it arrived."""

    name: str
    category_path: tuple[str, ...] = ()
    description_raw: str | None = None
    description_format: str | None = None  # "html", "text" or None when absent
    description_note: str | None = None  # e.g. "schema_org_summary" when only a short summary exists


@dataclass(frozen=True)
class SourceReview:
    """One review as returned by the source, before sanitizing; identity fields never enter this object."""

    text: str
    rating: int | None
    created_at: int | None = None  # Unix time if the source gives one
    source_review_id: str | None = None


@dataclass(frozen=True)
class ReviewPage:
    """One page of reviews and the token of the next page (None when there is no further page)."""

    reviews: tuple[SourceReview, ...]
    next_token: str | None


class ReviewSource(Protocol):
    """What a verified source adapter provides; every call is one active request through the access guard."""

    name: str

    def discover(self, keyword: str, page: int) -> list[ProductRef]: ...

    def product(self, ref: ProductRef) -> ProductInfo: ...

    def reviews(self, ref: ProductRef, order: str, token: str | None) -> ReviewPage: ...


# ----------------------------------------------------------------------------------------------- transforms
def description_text_v1(raw: str | None, fmt: str | None) -> tuple[str | None, tuple[str, ...]]:
    """Plain-text view of a product description and the flags explaining what was done.

    HTML is converted once by :func:`html_to_text` (tags → line breaks, character references decoded). If
    entities are still present afterwards (double-encoded input such as ``&amp;agrave;``), one more
    ``html.unescape`` pass runs and is flagged; anything left after that is flagged, never decoded further.
    Plain text with entities gets one decoding pass, flagged. Line breaks are kept; NFC is applied. Missing or
    blank input returns ``None``.
    """
    if raw is None or not raw.strip():
        return None, ("description_missing",)
    flags: list[str] = []
    if fmt == "html":
        text = html_to_text(raw)
    elif fmt == "text":
        text = raw
        if ENTITY.search(text):
            text = html.unescape(text)
            flags.append("entities_in_plain_text_decoded")
    else:
        raise SchemaError(f"unknown description format {fmt!r}")
    if ENTITY.search(text):
        text = html.unescape(text)
        flags.append("double_encoded_entities_decoded")
    if ENTITY.search(text):
        flags.append("entities_remain")
    text = unicodedata.normalize("NFC", text).strip()
    if not text:
        return None, (*flags, "description_empty_after_conversion")
    return text, tuple(flags)


def sanitize_review_text(text: str) -> tuple[str | None, dict[str, int]]:
    """NFC, trim, mask phone numbers, emails and URLs; None if nothing is left. Prices, units, specs are
    kept."""
    clean = unicodedata.normalize("NFC", text or "").strip()
    if not clean:
        return None, {}
    masked, counts = redact(clean)
    return masked, {k: int(v) for k, v in counts.items() if v}


def stable_record_id(source: str, product_id: str, review: SourceReview, text: str) -> tuple[str, str]:
    """Record ID and its basis. Prefer the source's own review ID (hashed, never stored as such); fall back to
    a content key of product, creation time, rating and text hash. The fallback merges two genuinely different
    reviews only if they share product, second, rating and exact text, and it cannot separate reviews without
    a creation time; that limitation is reported through ``id_basis``."""
    if review.source_review_id:
        payload, basis = f"{source}|{product_id}|rid|{review.source_review_id}", "source_review_id"
    else:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        payload, basis = f"{source}|{product_id}|c|{review.created_at}|{review.rating}|{digest}", "content"
    return "sx1-" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24], basis


def review_key(source: str, review: SourceReview, text: str) -> str:
    """Product-independent key of a review, used to drop the same review listed under two products (variants
    of one model can share their reviews). Hashed; the source's review ID itself is never stored."""
    if review.source_review_id:
        payload = f"{source}|rid|{review.source_review_id}"
    else:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        payload = f"{source}|c|{review.created_at}|{review.rating}|{digest}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def candidate_flags(text: str, rating: int | None, informal: frozenset[str] = frozenset()) -> tuple[str, ...]:
    """Observable selection flags of a review (never labels): low rating, length, diacritics, informal
    words…"""
    flags = text_flags(text, informal)
    light = project_light_v1(text)
    out = []
    if rating is not None and rating <= 3:
        out.append("low_rating")
    if len(light) < 15:
        out.append("very_short")
    if len(light) > 300:
        out.append("long")
    for name in (
        "no_diacritics",
        "informal_token",
        "emoji",
        "service_word",
        "negation",
        "contrast_word",
        "repeat_run_4",
    ):
        if flags[name]:
            out.append(name)
    return tuple(out)


def quality_flags(text: str) -> tuple[str, ...]:
    """Integrity flags of the stored text (data properties, not reasons to drop a review)."""
    flags = text_flags(text)
    names = ("not_nfc", "control_char", "zero_width", "html_remnant", "mojibake", "replacement_char")
    out = [n for n in names if flags[n]]
    if not has_letter(project_light_v1(text)):
        out.append("no_letter")
    return tuple(out)


# ----------------------------------------------------------------------------------------------- plan
UNLIMITED = 10**9
"""Stand-in for "no limit" in a rule file (``null``); larger than any count a run can reach."""


def limit(value: object) -> int:
    """A quota or cap from a rule file: an integer, or ``null`` for no limit."""
    return UNLIMITED if value is None else int(str(value))


@dataclass(frozen=True)
class CollectionPlan:
    """The parts of a pool rule file (``configs/data/<source>_extra_v1.yaml``) the collector uses."""

    dataset: str
    version: str
    quotas: Mapping[str, int]
    keywords: Mapping[str, tuple[str, ...]]
    max_listing_pages: int = 3
    max_per_shop: int = 2
    max_per_model: int = 2
    min_text_reviews: int = 5
    limit_a: int = 40
    limit_b: int = 15
    max_unique_per_product: int = 55
    max_products: int = 100
    max_reviews: int = 5000
    pilot_products: int = 5
    pilot_reviews_per_product: int = 20
    max_review_pages: int = 10

    @classmethod
    def from_yaml(cls, path: Path) -> CollectionPlan:
        """Load a rule file; a quota or cap written as ``null`` means no limit (D-43)."""
        d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        budget, disc, per = d["budget"], d["discovery"], d["per_product"]
        return cls(
            dataset=str(d["dataset"]),
            version=str(d["version"]),
            quotas={str(k): limit(v) for k, v in d["quotas"].items()},
            keywords={str(k): tuple(str(x) for x in v) for k, v in disc["keywords"].items()},
            max_listing_pages=int(disc.get("max_listing_pages", 3)),
            max_per_shop=int(disc.get("max_per_shop", 2)),
            max_per_model=int(disc.get("max_per_model", 2)),
            min_text_reviews=int(disc["min_text_reviews"]),
            limit_a=int(per.get("limit_a", 40)),
            limit_b=int(per.get("limit_b", 15)),
            max_review_pages=int(per.get("max_review_pages", 10)),
            max_unique_per_product=int(per["max_unique_reviews"]),
            max_products=limit(budget["cap"]["products"]),
            max_reviews=limit(budget["cap"]["reviews"]),
            pilot_products=int(budget["pilot"]["max_products"]),
            pilot_reviews_per_product=int(budget["pilot"]["reviews_per_product"]),
        )


# ----------------------------------------------------------------------------------------------- checkpoints
def product_slug(ref: ProductRef) -> str:
    """Private file name of a product checkpoint (hash of source and product ID)."""
    return hashlib.sha256(f"{ref.source}|{ref.product_id}".encode()).hexdigest()[:20]


@dataclass
class PoolStore:
    """Per-product, write-once checkpoints under ``root`` (``data/external/<source>/<version>/``)."""

    root: Path

    def _path(self, kind: str, ref: ProductRef) -> Path:
        return Path(self.root) / kind / f"{product_slug(ref)}.json"

    def done(self, ref: ProductRef) -> dict[str, Any] | None:
        """The stored outcome for ``ref`` (kept or skipped), or None if it was never finished."""
        for kind in ("products", "skipped"):
            path = self._path(kind, ref)
            if path.exists():
                loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
                return loaded
        return None

    def keep(self, ref: ProductRef, doc: dict[str, Any]) -> None:
        write_once(self._path("products", ref), json_bytes(doc))

    def skip(self, ref: ProductRef, reason: str, details: Mapping[str, int] | None = None) -> None:
        doc = {
            "product_key": f"{ref.source}:{ref.product_id}",
            "reason": reason,
            "details": dict(details or {}),
        }
        write_once(self._path("skipped", ref), json_bytes(doc))

    def products(self) -> list[dict[str, Any]]:
        """Every kept product document, in collection order."""
        docs = [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((Path(self.root) / "products").glob("*.json"))
        ]
        return sorted(docs, key=lambda d: int(d["sequence"]))

    def skipped(self) -> list[dict[str, Any]]:
        return [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((Path(self.root) / "skipped").glob("*.json"))
        ]


# ----------------------------------------------------------------------------------------------- collection
@dataclass
class RunStats:
    """Counters of one run (aggregates only)."""

    products_kept: int = 0
    reviews_kept: int = 0
    resumed: int = 0
    skipped: Counter[str] = field(default_factory=Counter)
    cross_page_duplicates: int = 0
    cross_product_duplicates: int = 0
    stalled_cursors: int = 0
    order_pairs: int = 0
    order_inversions: int = 0
    taken: Counter[str] = field(default_factory=Counter)


def paginate(
    source: ReviewSource,
    ref: ProductRef,
    order: str,
    limit: int,
    stats: RunStats,
    max_pages: int = 10,
) -> list[tuple[SourceReview, str, str, str]]:
    """Up to ``limit`` unique sanitized reviews with text, as (review, text, record_id, id_basis), in source
    order.

    Stops at the last page, at the limit, after ``max_pages`` pages, or when the next-page token repeats (a
    cursor that does not advance).
    """
    out: list[tuple[SourceReview, str, str, str]] = []
    seen: set[str] = set()
    tokens: set[str | None] = set()
    token: str | None = None
    stamps: list[int] = []
    while len(out) < limit and len(tokens) < max_pages:
        if token in tokens:
            stats.stalled_cursors += 1
            break
        tokens.add(token)
        page = source.reviews(ref, order, token)
        for r in page.reviews:
            text, _ = sanitize_review_text(r.text)
            if text is None:
                continue
            rid, basis = stable_record_id(ref.source, ref.product_id, r, text)
            if rid in seen:
                stats.cross_page_duplicates += 1
                continue
            seen.add(rid)
            if r.created_at is not None:
                stamps.append(r.created_at)
            out.append((r, text, rid, basis))
            if len(out) >= limit:
                break
        if page.next_token is None:
            break
        token = page.next_token
    if order == "newest":
        stats.order_pairs += max(0, len(stamps) - 1)
        stats.order_inversions += sum(b > a for a, b in itertools.pairwise(stamps))
    return out


def make_record(
    plan: CollectionPlan,
    ref: ProductRef,
    info: ProductInfo,
    product_type: str,
    review: SourceReview,
    text: str,
    rid: str,
    basis: str,
    components: list[str],
    reasons: list[str],
    collected_at: str,
    informal: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """One canonical ``extra_review_v1`` record; unknown values stay None."""
    description, description_flags = description_text_v1(info.description_raw, info.description_format)
    if info.description_note and description is not None:
        description_flags = (*description_flags, info.description_note)
    usable_context = description is not None and has_letter(project_light_v1(description))
    when = (
        dt.datetime.fromtimestamp(review.created_at, TZ).isoformat()
        if review.created_at is not None
        else None
    )
    return {
        "record_id": rid,
        "id_basis": basis,
        "review_key": review_key(ref.source, review, text),
        "dataset": plan.dataset,
        "dataset_version": plan.version,
        "schema_version": SCHEMA_VERSION,
        "transforms": {"description": DESCRIPTION_VIEW, "review": SANITIZER},
        "source": ref.source,
        "product_key": f"{ref.source}:{ref.product_id}",
        "product_url": ref.url,
        "product_name": info.name or ref.listed_name or None,
        "product_type": product_type,
        "product_category_path": list(info.category_path) or None,
        "description_format_received": info.description_format,
        "product_description": description,
        "description_flags": list(description_flags),
        "review_text": text,
        "rating": review.rating,
        "review_time": when,
        "collected_at": collected_at,
        "sample_components": components,
        "selection_reasons": reasons,
        "discovery": ref.discovery,
        "label_status": "unlabeled",
        "context_status": "m5_ready" if usable_context else "review_only",
        "quality_flags": list(quality_flags(text)),
        "candidate_flags": list(candidate_flags(text, review.rating, informal)),
    }


def collect_pool(
    source: ReviewSource,
    plan: CollectionPlan,
    store: PoolStore,
    pilot: bool,
    collected_at: str | None = None,
    informal: frozenset[str] = frozenset(),
    excluded_ids: frozenset[str] = frozenset(),
    excluded_names: frozenset[str] = frozenset(),
) -> RunStats:
    """Apply the plan; resumable (finished products are read from their checkpoints, never refetched).

    Pilot: at most ``pilot_products`` products and ``pilot_reviews_per_product`` component-A reviews each, no
    B. Main: quotas per product type, component A up to ``limit_a`` and component B up to ``limit_b`` extra
    unique reviews, at most ``max_unique_per_product`` per product, within the product and review caps.

    Products in ``excluded_ids`` (source product IDs) or whose normalized listed name is in ``excluded_names``
    are skipped before any request (protected or earlier sets). A listing that already shows fewer reviews
    than ``min_text_reviews`` is skipped without a request. Reviews already kept under another product (same
    :func:`review_key`) are dropped before the minimum is checked. Component A is read before the product
    page, so a product skipped for too few text reviews costs no product request. Raises the source's
    :class:`AccessStopped` unchanged; everything finished before it stays on disk.
    """
    stats = RunStats()
    stamp = collected_at or dt.datetime.now(TZ).isoformat(timespec="seconds")
    sequence = len(store.products())
    seen_ids: set[str] = set()
    seen_reviews: set[str] = set()
    per_shop: Counter[str] = Counter()
    per_model: Counter[str] = Counter()
    for doc in store.products():
        stats.taken[doc["product_type"]] += 1
        stats.reviews_kept += len(doc["records"])
        seen_reviews.update(str(r["review_key"]) for r in doc["records"])
    product_cap = plan.pilot_products if pilot else plan.max_products
    excluded_norm = {normalize_description(n).lower() for n in excluded_names}

    def fresh(
        rows: list[tuple[SourceReview, str, str, str]],
    ) -> list[tuple[SourceReview, str, str, str]]:
        out = []
        for row in rows:
            if review_key(source.name, row[0], row[1]) in seen_reviews:
                stats.cross_product_duplicates += 1
                continue
            out.append(row)
        return out

    for product_type, quota in plan.quotas.items():
        for keyword in plan.keywords.get(product_type, ()):
            for page in range(1, plan.max_listing_pages + 1):
                if stats.taken[product_type] >= quota or sum(stats.taken.values()) >= product_cap:
                    break
                refs = source.discover(keyword, page)
                if not refs:
                    break
                for ref in refs:
                    if stats.taken[product_type] >= quota or sum(stats.taken.values()) >= product_cap:
                        break
                    if stats.reviews_kept >= plan.max_reviews:
                        return stats
                    model = normalize_description(ref.listed_name).lower()
                    if ref.product_id in seen_ids:
                        stats.skipped["repeated_product"] += 1
                        continue
                    seen_ids.add(ref.product_id)
                    if ref.product_id in excluded_ids or model in excluded_norm:
                        stats.skipped["excluded_protected_or_earlier_set"] += 1
                        continue
                    if ref.sponsored:
                        stats.skipped["sponsored"] += 1
                        continue
                    shop = ref.shop_id or ""
                    if (shop and per_shop[shop] >= plan.max_per_shop) or per_model[
                        model
                    ] >= plan.max_per_model:
                        stats.skipped["diversity_cap"] += 1
                        continue
                    done = store.done(ref)
                    if done is not None:
                        stats.resumed += 1
                        if "records" in done:
                            per_shop[shop] += 1
                            per_model[model] += 1
                        continue  # counted from the checkpoint above, or skipped before
                    if (
                        ref.listed_review_count is not None
                        and ref.listed_review_count < plan.min_text_reviews
                    ):
                        stats.skipped["fewer_listed_reviews_than_minimum"] += 1
                        continue  # no request and no checkpoint: the listing alone decides
                    limit_a = plan.pilot_reviews_per_product if pilot else plan.limit_a
                    a = fresh(paginate(source, ref, "newest", limit_a, stats, plan.max_review_pages))
                    if len(a) < plan.min_text_reviews:
                        store.skip(ref, "fewer_text_reviews_than_minimum", {"text_reviews_found": len(a)})
                        stats.skipped["fewer_text_reviews_than_minimum"] += 1
                        continue
                    info = source.product(ref)
                    # B reads the source's low-rating filter; it may overlap A, so read up to limit_a +
                    # limit_b rows
                    b = (
                        []
                        if pilot
                        else fresh(
                            paginate(
                                source,
                                ref,
                                "low_rating",
                                plan.limit_b + plan.limit_a,
                                stats,
                                plan.max_review_pages,
                            )
                        )
                    )
                    merged: dict[str, dict[str, Any]] = {}
                    for review, text, rid, basis in a:
                        merged[rid] = {
                            "args": (review, text, rid, basis),
                            "components": ["A"],
                            "reasons": ["A:newest_text_review"],
                        }
                    extra = 0
                    for review, text, rid, basis in b:
                        if review.rating is not None and review.rating > 3:
                            # B is defined by the source's low-rating filter; a stray rating is not B
                            continue
                        if rid in merged:
                            if merged[rid]["args"][0].rating is None and review.rating is not None:
                                # the star filter tells the rating that the default view did not show
                                merged[rid]["args"] = (review, *merged[rid]["args"][1:])
                            merged[rid]["components"].append("B")
                            merged[rid]["reasons"].append("B:rating_1_3")
                        elif extra < plan.limit_b:
                            merged[rid] = {
                                "args": (review, text, rid, basis),
                                "components": ["B"],
                                "reasons": ["B:rating_1_3"],
                            }
                            extra += 1
                    room = min(plan.max_unique_per_product, plan.max_reviews - stats.reviews_kept)
                    chosen = list(merged.values())[:room]
                    records = []
                    for m in chosen:
                        review, text, rid, basis = m["args"]
                        records.append(
                            make_record(
                                plan,
                                ref,
                                info,
                                product_type,
                                review,
                                text,
                                rid,
                                basis,
                                m["components"],
                                m["reasons"],
                                stamp,
                                informal,
                            )
                        )
                    store.keep(
                        ref,
                        {
                            "sequence": sequence,
                            "product_key": f"{ref.source}:{ref.product_id}",
                            "product_type": product_type,
                            "discovery": ref.discovery,
                            "listing_rank": ref.listing_rank,
                            "shop_id_hash": hashlib.sha256(shop.encode()).hexdigest()[:12] if shop else None,
                            "records": records,
                        },
                    )
                    seen_reviews.update(str(r["review_key"]) for r in records)
                    sequence += 1
                    per_shop[shop] += 1
                    per_model[model] += 1
                    stats.taken[product_type] += 1
                    stats.products_kept += 1
                    stats.reviews_kept += len(records)
    return stats


# ----------------------------------------------------------------------------------------------- pool, audit,
# export
def pool_records(store: PoolStore) -> list[dict[str, Any]]:
    """All records of the kept products in collection order (record IDs are unique across products)."""
    records = [r for doc in store.products() for r in doc["records"]]
    ids = [r["record_id"] for r in records]
    if len(ids) != len(set(ids)):
        raise SchemaError("duplicate record_id across products")
    return records


def overlap_audit(
    records: Sequence[Mapping[str, Any]],
    protected: Mapping[str, Sequence[str]],
    benchmark_product_ids: Iterable[str] = (),
    benchmark_descriptions: Iterable[str] = (),
    benchmark_names: Iterable[str] = (),
    threshold: float = 0.8,
) -> tuple[dict[str, list[str]], dict[str, Any]]:
    """Per-record overlap reasons and aggregate counts. Text overlap (exact key or near-duplicate) with any
    protected set quarantines the record from training candidates; product-level signals are reported
    separately: the same product ID quarantines, a shared description or an equal name is only flagged (not
    proof of identity).
    """
    texts = [str(r["review_text"]) for r in records]
    reasons: dict[str, list[str]] = {str(r["record_id"]): [] for r in records}
    summary: dict[str, Any] = {"records": len(records), "by_set": {}}
    for name, other in protected.items():
        keys = {dup_key(t) for t in other}
        exact = [i for i, t in enumerate(texts) if dup_key(t) in keys]
        near = (
            {i for i, _, _ in near_duplicates(texts, list(other), threshold).pairs}
            if texts and other
            else set()
        )
        for i in exact:
            reasons[str(records[i]["record_id"])].append(f"exact_text:{name}")
        for i in near - set(exact):
            reasons[str(records[i]["record_id"])].append(f"near_text:{name}")
        summary["by_set"][name] = {
            "exact": len(exact),
            "near_only": len(near - set(exact)),
            "denominator": len(other),
        }
    ids = set(benchmark_product_ids)
    descs = {normalize_description(d).lower() for d in benchmark_descriptions}
    names = {normalize_description(n).lower() for n in benchmark_names}
    product_flags: Counter[str] = Counter()
    for r in records:
        pid = str(r["product_key"]).split(":", 1)[1]
        if pid in ids:
            reasons[str(r["record_id"])].append("same_product_id_as_benchmark")
            product_flags["same_product_id"] += 1
        if (
            r.get("product_description")
            and normalize_description(str(r["product_description"])).lower() in descs
        ):
            product_flags["shared_description_flag_only"] += 1
        if r.get("product_name") and normalize_description(str(r["product_name"])).lower() in names:
            product_flags["same_name_flag_only"] += 1
    summary["product_level_records"] = dict(product_flags)
    summary["quarantined"] = sum(bool(v) for v in reasons.values())
    return reasons, summary


def select_annotation_batch(
    records: Sequence[Mapping[str, Any]],
    quarantined: set[str],
    size: int = 150,
    seed: int = 2031,
    max_per_product: int = 5,
) -> list[str]:
    """Record IDs for a first annotation batch: quarantined records excluded; products visited round-robin in
    a seeded order; inside a product, records that add an unseen candidate flag come first, then seeded order.
    The flags steer the choice only; they are never shown to annotators."""
    rng = np.random.default_rng(seed)
    by_product: dict[str, list[Mapping[str, Any]]] = {}
    for r in records:
        if str(r["record_id"]) not in quarantined:
            by_product.setdefault(str(r["product_key"]), []).append(r)
    queues: dict[str, list[str]] = {}
    for key, recs in by_product.items():
        order = [recs[int(i)] for i in rng.permutation(len(recs))]
        covered: set[str] = set()
        first: list[str] = []
        rest: list[str] = []
        for r in order:
            new = set(r["candidate_flags"]) - covered
            (first if new else rest).append(str(r["record_id"]))
            covered |= new
        queues[key] = (first + rest)[:max_per_product]
    ordered = sorted(queues)
    keys = [ordered[int(i)] for i in rng.permutation(len(ordered))]
    chosen: list[str] = []
    while len(chosen) < size and any(queues[k] for k in keys):
        for k in keys:
            if queues[k] and len(chosen) < size:
                chosen.append(queues[k].pop(0))
    return chosen


def csv_safe(value: object) -> object:
    """Prefix strings that a spreadsheet would read as a formula (OWASP CSV injection)."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def to_csv(records: Sequence[Mapping[str, Any]], columns: Sequence[str]) -> bytes:
    """UTF-8 CSV (with BOM for spreadsheet programs) of the chosen columns; lists become ``;``-joined text."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    for r in records:
        row = [";".join(map(str, v)) if isinstance(v := r.get(c), list) else v for c in columns]
        writer.writerow([csv_safe(v) for v in row])
    return ("﻿" + buffer.getvalue()).encode("utf-8")


def pool_facts(records: Sequence[Mapping[str, Any]], skipped: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate, text-free description of a pool (denominators included)."""

    def pct(values: list[int]) -> dict[str, float]:
        if not values:
            return {}
        arr = np.asarray(values)
        return {f"p{q}": float(np.percentile(arr, q)) for q in (10, 50, 90)}

    comps = Counter("+".join(r["sample_components"]) for r in records)
    reasons = Counter(x for r in records for x in r["selection_reasons"])
    products = {r["product_key"] for r in records}
    descs = {
        normalize_description(r["product_description"]).lower() for r in records if r["product_description"]
    }
    return {
        "records": len(records),
        "products": len(products),
        "products_by_type": dict(
            Counter(kind for _, kind in {(r["product_key"], r["product_type"]) for r in records})
        ),
        "distinct_descriptions": len(descs),
        "components": dict(comps),
        "selection_reasons": dict(reasons),
        "id_basis": dict(Counter(r["id_basis"] for r in records)),
        "ratings": dict(sorted(Counter(str(r["rating"]) for r in records).items())),
        "review_time_missing": sum(r["review_time"] is None for r in records),
        "review_years": dict(
            sorted(Counter(r["review_time"][:4] for r in records if r["review_time"]).items())
        ),
        "review_chars": pct([len(str(r["review_text"])) for r in records]),
        "context_status": dict(Counter(r["context_status"] for r in records)),
        "description_flags": dict(Counter(f for r in records for f in r["description_flags"])),
        "quality_flags": dict(Counter(f for r in records for f in r["quality_flags"])),
        "candidate_flags": dict(Counter(f for r in records for f in r["candidate_flags"])),
        "label_status": dict(Counter(r["label_status"] for r in records)),
        "skipped_products": dict(Counter(s["reason"] for s in skipped)),
    }
