"""Tiki adapter of the unlabelled development pool (VietTrust-Tiki-Extra v1, decision D-41).

Only requests already observed on tiki.vn are sent, through :class:`reviewtrust.data.access.GuardedFetcher`:

* category listing ``/api/personalish/v1/blocks/listings?limit=40&category=<id>&page=<n>&sort=top_seller``
  (used by the VietTrust-Live v1/v3 collector, D-33/D-34);
* product ``/api/v2/products/<id>`` (same collector);
* reviews ``/api/v2/reviews?product_id=<id>&page=<n>&limit=20&sort=id|desc`` for component A (newest first,
  verified on Live) and ``sort=id|desc,stars|1|3|2`` for component B, the value the product page itself sent
  when the 1-, 3- and 2-star filters were ticked on 2026-10-24 (browser network log of the probe).

Privacy on ingestion: a review page is reduced to review ID, text (contacts masked), rating and creation time
before it is cached; reviewer names, IDs, avatars, images, seller replies and purchase data are never written.
Product responses are reduced to name, URL path, breadcrumb names and description.
"""

from __future__ import annotations

import json
import urllib.parse
from typing import Any

from reviewtrust.data.access import DiskCache, GuardedFetcher
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.extra_pool import ProductInfo, ProductRef, ReviewPage, SourceReview
from reviewtrust.data.tiki import redact

HOST = "https://tiki.vn"
API = f"{HOST}/api"
SORTS = {"newest": "id|desc", "low_rating": "id|desc,stars|1|3|2"}
"""Review orders as observed: A is newest first; B is newest first restricted to 1-3 stars."""


class TikiSource:
    """:class:`reviewtrust.data.extra_pool.ReviewSource` over Tiki's public JSON interface."""

    name = "tiki"

    def __init__(
        self,
        http: GuardedFetcher,
        cache: DiskCache,
        listing_sort: str = "top_seller",
        listing_page_size: int = 40,
        review_page_size: int = 20,
    ) -> None:
        self.http, self.cache = http, cache
        self.listing_sort, self.listing_page_size, self.review_page_size = (
            listing_sort,
            listing_page_size,
            review_page_size,
        )

    def _json(self, url: str) -> dict[str, Any]:
        doc = json.loads(self.http.get(url, {"Accept": "application/json"}).body.decode("utf-8"))
        if not isinstance(doc, dict):
            raise SchemaError(f"unexpected JSON from {url.split('?')[0]}")
        return doc

    def discover(self, keyword: str, page: int) -> list[ProductRef]:
        """One page of a category listing (``keyword`` is the Tiki category ID), advertisements marked."""
        query = urllib.parse.urlencode(
            {"limit": self.listing_page_size, "category": keyword, "page": page, "sort": self.listing_sort}
        )

        def fetch() -> dict[str, Any]:
            doc = self._json(f"{API}/personalish/v1/blocks/listings?{query}")
            keep = ("id", "name", "url_path", "seller_id", "advertisement", "review_count")
            return {
                "paging": doc.get("paging") or {},
                "data": [{k: it.get(k) for k in keep} for it in doc.get("data") or []],
            }

        doc = self.cache.json(f"listing_{keyword}_p{page}.json", fetch)
        refs = []
        for rank, it in enumerate(doc["data"], start=(page - 1) * self.listing_page_size + 1):
            refs.append(
                ProductRef(
                    source=self.name,
                    product_id=str(it["id"]),
                    url=f"{HOST}/{it.get('url_path') or ''}".split("?")[0],
                    listed_name=str(it.get("name") or ""),
                    shop_id=str(it["seller_id"]) if it.get("seller_id") else None,
                    sponsored=bool(it.get("advertisement")),
                    listing_rank=rank,
                    discovery=f"category:{keyword}:{self.listing_sort}:p{page}",
                    listed_review_count=int(it.get("review_count") or 0),
                )
            )
        return refs

    def product(self, ref: ProductRef) -> ProductInfo:
        def fetch() -> dict[str, Any]:
            doc = self._json(f"{API}/v2/products/{int(ref.product_id)}")
            return {
                "name": doc.get("name"),
                "url_path": doc.get("url_path"),
                "breadcrumbs": [str(b.get("name") or "") for b in doc.get("breadcrumbs") or []],
                "description": doc.get("description"),
            }

        doc = self.cache.json(f"product_{int(ref.product_id)}.json", fetch)
        description = doc.get("description")
        return ProductInfo(
            name=str(doc.get("name") or ref.listed_name),
            category_path=tuple(doc.get("breadcrumbs") or ()),
            description_raw=str(description) if description else None,
            description_format="html" if description else None,
        )

    def reviews(self, ref: ProductRef, order: str, token: str | None) -> ReviewPage:
        if order not in SORTS:
            raise SchemaError(f"unknown review order {order!r}")
        page = int(token or 1)
        query = urllib.parse.urlencode(
            {
                "product_id": int(ref.product_id),
                "page": page,
                "limit": self.review_page_size,
                "sort": SORTS[order],
            }
        )

        def fetch() -> dict[str, Any]:
            doc = self._json(f"{API}/v2/reviews?{query}")
            rows = []
            for r in doc.get("data") or []:
                text = str(r.get("content") or "").strip()
                rows.append(
                    {
                        "id": r.get("id"),
                        "content": redact(text)[0] if text else "",
                        "rating": r.get("rating"),
                        "created_at": r.get("created_at"),
                    }
                )
            paging = doc.get("paging") or {}
            return {"last_page": int(paging.get("last_page") or 0), "data": rows}

        doc = self.cache.json(f"reviews_{int(ref.product_id)}_{order}_p{page}.json", fetch)
        reviews = tuple(
            SourceReview(
                text=str(r["content"]),
                rating=int(r["rating"]) if r.get("rating") is not None else None,
                created_at=int(r["created_at"]) if r.get("created_at") is not None else None,
                source_review_id=str(r["id"]) if r.get("id") is not None else None,
            )
            for r in doc["data"]
        )
        return ReviewPage(reviews, str(page + 1) if page < int(doc["last_page"]) else None)
