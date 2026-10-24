"""VietTrust-Live datasets (DATA_SPEC §15): versioned, hash-checked loading and schema/privacy validation.

Each version is a separate frozen file (``data/live/viettrust_live.json`` for v1, ``data/live/v2/...`` for
v2); versions are never merged in place or overwritten. Validation reports counts only, so it can run before
the blind labelling pass (ROADMAP A06) without anyone reading a review.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reviewtrust.data.errors import SchemaError
from reviewtrust.data.fingerprints import LIVE_DATASETS, check_digest, sha256_bytes
from reviewtrust.data.quality import EMAIL, PHONE, URL

LIVE_PATHS: dict[str, str] = {
    "v1": "live/viettrust_live.json",
    "v2": "live/v2/viettrust_live_v2.json",
    "v3": "live/v3/viettrust_live_v3.json",
}
"""Version → path relative to the data root."""

PRODUCT_KEYS = frozenset(
    {
        "product_index",
        "product_id",
        "tiki_category_id",
        "tiki_category",
        "listing_rank",
        "name",
        "url",
        "category_path",
        "description",
        "model_category",
        "n_reviews",
    }
)
REVIEW_KEYS = frozenset({"live_id", "product_index", "text", "rating", "date"})
LIVE_ID = re.compile(r"^live(?:-v\d+)?:\d{2}:\d{2}$")
PLACEHOLDERS = ("<PHONE>", "<EMAIL>", "<URL>")


@dataclass(frozen=True)
class LiveDataset:
    """One frozen VietTrust-Live version."""

    version: str
    sha256: str
    meta: dict[str, Any]
    products: list[dict[str, Any]]
    reviews: list[dict[str, Any]]


def load_live(path: Path, version: str, verify: bool = True) -> LiveDataset:
    """Read a Live version and check its byte hash against ``LIVE_DATASETS[version]``."""
    data = Path(path).read_bytes()
    digest = sha256_bytes(data)
    if verify:
        check_digest(f"VietTrust-Live {version}", digest, LIVE_DATASETS[version])
    doc = json.loads(data.decode("utf-8"))
    meta = {k: v for k, v in doc.items() if k not in ("products", "reviews")}
    return LiveDataset(version, digest, meta, list(doc["products"]), list(doc["reviews"]))


def validate_live(
    ds: LiveDataset, since: str = "2025-01-01", min_reviews: int = 5, max_reviews: int = 15
) -> dict[str, Any]:
    """Check the schema, identity-free fields and per-product rules; return aggregate counts (no text).

    Raises :class:`SchemaError` on a structural violation (unknown or missing keys, bad IDs, ratings, dates,
    review counts, residual phone numbers, emails or URLs that escaped redaction).
    """
    for p in ds.products:
        if set(p) != PRODUCT_KEYS:
            raise SchemaError(
                f"product keys differ: extra {sorted(set(p) - PRODUCT_KEYS)}, "
                f"missing {sorted(PRODUCT_KEYS - set(p))}"
            )
    indices = [p["product_index"] for p in ds.products]
    if indices != list(range(len(indices))):
        raise SchemaError("product_index must be 0..n-1 in order")
    if len({p["product_id"] for p in ds.products}) != len(ds.products):
        raise SchemaError("repeated product_id")
    per_product: Counter[int] = Counter()
    residual = Counter[str]()
    placeholders = Counter[str]()
    first = last = None
    for r in ds.reviews:
        if set(r) != REVIEW_KEYS:
            raise SchemaError(f"review keys differ: {sorted(set(r) ^ REVIEW_KEYS)}")
        if not LIVE_ID.match(r["live_id"]):
            raise SchemaError("bad live_id format")
        if r["product_index"] not in range(len(ds.products)):
            raise SchemaError("review points to an unknown product")
        if r["rating"] not in (1, 2, 3, 4, 5):
            raise SchemaError("rating outside 1-5")
        if not str(r["text"]).strip():
            raise SchemaError("empty review text")
        day = dt.date.fromisoformat(r["date"]).isoformat()
        if day < since:
            raise SchemaError(f"review dated before {since}")
        first = day if first is None or day < first else first
        last = day if last is None or day > last else last
        per_product[r["product_index"]] += 1
        text = str(r["text"])
        for token in PLACEHOLDERS:
            placeholders[token] += text.count(token)
        scrubbed = text
        for token in PLACEHOLDERS:
            scrubbed = scrubbed.replace(token, " ")
        residual["phone"] += bool(PHONE.search(scrubbed))
        residual["email"] += bool(EMAIL.search(scrubbed))
        residual["url"] += bool(URL.search(scrubbed))
    if len({r["live_id"] for r in ds.reviews}) != len(ds.reviews):
        raise SchemaError("repeated live_id")
    counts = [per_product.get(i, 0) for i in range(len(ds.products))]
    if counts and not all(min_reviews <= c <= max_reviews for c in counts):
        raise SchemaError(f"reviews per product must be within [{min_reviews}, {max_reviews}]")
    for p, c in zip(ds.products, counts, strict=True):
        if p["n_reviews"] != c:
            raise SchemaError("n_reviews disagrees with the review list")
    if sum(residual.values()):
        raise SchemaError(f"personal-data patterns escaped redaction: {dict(residual)}")
    within = Counter((r["product_index"], " ".join(str(r["text"]).lower().split())) for r in ds.reviews)
    lengths = sorted(len(str(r["text"])) for r in ds.reviews)
    return {
        "version": ds.version,
        "sha256": ds.sha256,
        "products": len(ds.products),
        "reviews": len(ds.reviews),
        "reviews_per_product": {
            "min": min(counts, default=0),
            "median": statistics.median(counts) if counts else 0,
            "max": max(counts, default=0),
        },
        "ratings": {str(s): sum(r["rating"] == s for r in ds.reviews) for s in range(1, 6)},
        "dates": {"first": first, "last": last},
        "review_chars": {
            "p50": lengths[len(lengths) // 2] if lengths else 0,
            "p90": lengths[int(0.9 * (len(lengths) - 1))] if lengths else 0,
        },
        "placeholders": {k.strip("<>").lower(): v for k, v in placeholders.items()},
        "same_text_repeated_within_product": sum(c - 1 for c in within.values() if c > 1),
        "products_with_description": sum(bool(p["description"]) for p in ds.products),
        "tiki_categories": dict(Counter(p["tiki_category"] for p in ds.products)),
    }
