"""Thế Giới Di Động adapter of the unlabelled development pool (VietTrust-TGDD-Extra v1, decision D-41).

Only requests observed on 2026-10-24 in a browser that was not logged in are sent, through
:class:`reviewtrust.data.access.GuardedFetcher`:

* a category page ``https://www.thegioididong.com/<category>`` (HTML, first page only): product links
  ``/<category>/<slug>`` in the order the page lists them;
* a product page ``https://www.thegioididong.com/<category>/<slug>`` (HTML): its schema.org JSON-LD gives the
  product name, a short description and the breadcrumb;
* the review list the product's review page loads: ``POST https://api.thegioididong.com/gw/bus-tgdd-tmdt/api/
  Comment/Product/Code`` with the JSON body below. ``score`` 0 is the default view ("Xếp theo: Mới nhất");
  the page sent 1, 2 and 3 when the 1-, 2- and 3-star filters were clicked. Only ``pageIndex`` 0 with
  ``pageSize`` 20 was observed, so at most 20 reviews per view are read; no further page is requested;
* the product sitemap that robots.txt declares (``/newsitemap/sitemap-product``, an index of pages of 50
  product URLs): decision D-42 adds a seeded random sample of its pages as a second discovery frame
  (:meth:`TgddSource.sitemap_frame`).

``www.thegioididong.com/robots.txt`` sets ``Crawl-delay: 5``; the run applies it to every request of the
source. The API host answers 404 for robots.txt (no restrictions). The headers sent are the plain client
parameters the page sends (``os``, ``platform``, ``siteid``, ``provinceid``, a random ``deviceid`` per run,
empty tokens); no cookie, account, token or signature is involved.

Privacy on ingestion: a review response is reduced to comment ID, text (contacts masked), score and creation
time before it is cached; names, gender, purchase and delivery dates, attachments and shop replies are never
written.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import uuid
from collections import Counter
from collections.abc import Mapping
from typing import Any

import numpy as np

from reviewtrust.data.access import AccessStopped, DiskCache, GuardedFetcher
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.extra_pool import ProductInfo, ProductRef, ReviewPage, SourceReview
from reviewtrust.data.tiki import redact

WWW = "https://www.thegioididong.com"
API_HOST = "https://api.thegioididong.com"
REVIEWS_URL = f"{API_HOST}/gw/bus-tgdd-tmdt/api/Comment/Product/Code"
SCORES = {"newest": ("0",), "low_rating": ("1", "2", "3")}
"""Review views as observed: A is the default newest-first view; B reads the 1-, 2- and 3-star filters in
turn."""
INVALID_PARAMETER = 10004
"""The review API's answer for a product URL it does not accept ("Tham số truyền vào không hợp lệ."); D-44
skips such a product instead of stopping the source."""
MAX_CONSECUTIVE_INVALID = 5
"""Consecutive invalid-parameter answers after which the source stops anyway (a systematic fault, D-44)."""
LD_JSON = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
SIZE_SUFFIX = re.compile(r"(?:-\d+(?:gb|tb))+$")
SITEMAP_INDEX = f"{WWW}/newsitemap/sitemap-product"
LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
PRODUCT_URL = re.compile(rf"^{re.escape(WWW)}/([a-z0-9-]+)/([a-z0-9-]+)/?$")
SITEMAP_CHUNK = 40


def model_key(slug: str) -> str:
    """Slug without trailing memory sizes (``samsung-galaxy-a27-6gb-128gb`` → ``samsung-galaxy-a27``), so that
    variants of one model, which share their reviews, count as one model for the diversity cap."""
    return SIZE_SUFFIX.sub("", slug)


def listing_slugs(page_html: str, category: str) -> list[str]:
    """Product slugs linked as ``/<category>/<slug>`` in first-appearance order."""
    pattern = re.compile(rf'href="/{re.escape(category)}/([a-z0-9-]+)"')
    return list(dict.fromkeys(pattern.findall(page_html)))


def sitemap_locs(xml: str) -> list[str]:
    """``<loc>`` values of a sitemap or sitemap index, in file order (entities such as ``&amp;`` decoded)."""
    return [html.unescape(u) for u in LOC.findall(xml)]


def product_ld(page_html: str) -> dict[str, Any]:
    """Name, description and breadcrumb names from a product page's schema.org JSON-LD (empty when absent)."""
    out: dict[str, Any] = {"name": None, "description": None, "breadcrumbs": []}
    for block in LD_JSON.findall(page_html):
        try:
            doc = json.loads(block)
        except json.JSONDecodeError:
            continue
        for item in doc if isinstance(doc, list) else [doc]:
            if not isinstance(item, dict):
                continue
            kind = item.get("@type")
            if kind in ("ProductGroup", "Product") and out["name"] is None:
                out["name"] = item.get("name")
                out["description"] = item.get("description")
            elif kind == "BreadcrumbList":
                names = []
                for el in item.get("itemListElement") or []:
                    target = el.get("item") if isinstance(el.get("item"), dict) else {}
                    name = el.get("name") or target.get("name")
                    if name:
                        names.append(html.unescape(str(name)))
                out["breadcrumbs"] = names
    return out


def created_unix(value: object) -> int | None:
    """Unix time of an ISO-8601 ``createdDate`` such as ``2026-08-20T00:22:57+07:00``; None if unreadable."""
    try:
        return int(dt.datetime.fromisoformat(str(value)).timestamp())
    except ValueError:
        return None


class TgddSource:
    """:class:`reviewtrust.data.extra_pool.ReviewSource` over thegioididong.com pages and their review
    list."""

    name = "tgdd"

    def __init__(
        self,
        http: GuardedFetcher,
        cache: DiskCache,
        device_id: str | None = None,
        sitemap: Mapping[str, Any] | None = None,
    ) -> None:
        self.http, self.cache = http, cache
        self.device_id = device_id or str(uuid.uuid4())
        self.sitemap = dict(sitemap or {})
        self._frame: dict[str, list[list[str]]] | None = None
        self.counters: Counter[str] = Counter()
        self._consecutive_invalid = 0

    def sitemap_frame(self) -> dict[str, list[list[str]]]:
        """Second discovery frame (D-42): product type → [category, slug] in a seeded random order.

        Reads the sitemap index, draws ``pages`` of its page URLs uniformly without replacement with
        ``numpy.random.default_rng(seed)``, reads those pages in index order, keeps product URLs whose
        category is mapped to a product type in ``categories``, drops repeats, and shuffles each type with the
        same generator. Every response and the frame itself are cached, so a rerun draws the same frame with
        no request.
        """
        if self._frame is not None:
            return self._frame
        seed, n_pages = int(self.sitemap["seed"]), int(self.sitemap["pages"])
        types: Mapping[str, str] = self.sitemap["categories"]

        def build() -> dict[str, Any]:
            index = self.cache.json(
                "sitemap_index.json", lambda: {"locs": sitemap_locs(self._html(SITEMAP_INDEX))}
            )["locs"]
            rng = np.random.default_rng(seed)
            picked = sorted(
                int(i) for i in rng.choice(len(index), size=min(n_pages, len(index)), replace=False)
            )
            frame: dict[str, list[list[str]]] = {t: [] for t in sorted(set(types.values()))}
            seen: set[str] = set()
            for i in picked:

                def page(url: str = index[i]) -> dict[str, Any]:
                    return {"url": url, "locs": sitemap_locs(self._html(url))}

                locs = self.cache.json(f"sitemap_page_{i:04d}.json", page)["locs"]
                for loc in locs:
                    m = PRODUCT_URL.match(loc)
                    if m and m.group(1) in types and loc not in seen:
                        seen.add(loc)
                        frame[types[m.group(1)]].append([m.group(1), m.group(2)])
            for kind in sorted(frame):
                order = rng.permutation(len(frame[kind]))
                frame[kind] = [frame[kind][int(j)] for j in order]
            return {"seed": seed, "pages": picked, "index_size": len(index), "frame": frame}

        doc = self.cache.json(f"sitemap_frame_seed{seed}_p{n_pages}.json", build)
        self._frame = {str(k): list(v) for k, v in doc["frame"].items()}
        return self._frame

    def _api_headers(self) -> Mapping[str, str]:
        return {
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json",
            "os": "WebTGDD",
            "platform": "1",
            "siteid": "1",
            "provinceid": "1027",
            "deviceid": self.device_id,
            "accesstoken": "",
            "devicetoken": "",
            "customerid": "",
            "isverify": "0",
        }

    def _html(self, url: str) -> str:
        return self.http.get(url, {"Accept": "text/html"}).body.decode("utf-8", errors="replace")

    def discover(self, keyword: str, page: int) -> list[ProductRef]:
        """Products of category page ``keyword`` in listed order (first page only), or chunk ``page`` of the
        sitemap frame when ``keyword`` is ``sitemap:<product type>``."""
        if keyword.startswith("sitemap:"):
            items = self.sitemap_frame().get(keyword.split(":", 1)[1], [])
            start = (page - 1) * SITEMAP_CHUNK
            return [
                ProductRef(
                    source=self.name,
                    product_id=f"{cat}/{slug}",
                    url=f"{WWW}/{cat}/{slug}",
                    listed_name=model_key(slug),
                    listing_rank=start + k + 1,
                    discovery=f"sitemap:seed{self.sitemap['seed']}:rank{start + k + 1}",
                )
                for k, (cat, slug) in enumerate(items[start : start + SITEMAP_CHUNK])
            ]
        if page != 1:
            return []

        def fetch() -> dict[str, Any]:
            return {"slugs": listing_slugs(self._html(f"{WWW}/{keyword}"), keyword)}

        doc = self.cache.json(f"listing_{keyword}_p1.json", fetch)
        return [
            ProductRef(
                source=self.name,
                product_id=f"{keyword}/{slug}",
                url=f"{WWW}/{keyword}/{slug}",
                listed_name=model_key(slug),
                listing_rank=rank,
                discovery=f"category:{keyword}:listed_order:p1",
            )
            for rank, slug in enumerate(doc["slugs"], start=1)
        ]

    def product(self, ref: ProductRef) -> ProductInfo:
        def fetch() -> dict[str, Any]:
            return product_ld(self._html(ref.url))

        doc = self.cache.json(f"product_{ref.product_id.replace('/', '__')}.json", fetch)
        description = doc.get("description")
        return ProductInfo(
            name=str(doc.get("name") or ref.listed_name),
            category_path=tuple(doc.get("breadcrumbs") or ()),
            description_raw=str(description) if description else None,
            description_format="text" if description else None,
            description_note="schema_org_summary" if description else None,
        )

    def reviews(self, ref: ProductRef, order: str, token: str | None) -> ReviewPage:
        if order not in SCORES:
            raise SchemaError(f"unknown review order {order!r}")
        views = SCORES[order]
        score = token or views[0]
        if score not in views:
            raise SchemaError(f"unknown review view {score!r} for {order}")
        body = {
            "pageIndex": 0,
            "pageSize": 20,
            "variantCode": "",
            "productCode": "",
            "score": int(score),
            "orderBy": 0,
            "hasImage": 0,
            "modelCode": "",
            "url": "/" + ref.product_id,
        }

        def fetch() -> dict[str, Any]:
            raw = self.http.post(REVIEWS_URL, json.dumps(body).encode("utf-8"), self._api_headers()).body
            doc = json.loads(raw.decode("utf-8"))
            if isinstance(doc, dict) and doc.get("code") == INVALID_PARAMETER:
                # D-44: the API does not accept this product's URL; skip the product, stop on a run of them
                self.counters["review_api_invalid_parameter"] += 1
                self._consecutive_invalid += 1
                if self._consecutive_invalid >= MAX_CONSECUTIVE_INVALID:
                    raise AccessStopped(
                        "unexpected",
                        f"{self._consecutive_invalid} consecutive invalid-parameter answers (code 10004); "
                        "the source is stopped",
                    )
                return {"total": 0, "data": [], "api_code": INVALID_PARAMETER}
            if not isinstance(doc, dict) or doc.get("code") != 0:
                code = doc.get("code") if isinstance(doc, dict) else None
                # the server's own error text (never user content) so that the stop can be diagnosed offline
                said = " | ".join(
                    str(doc.get(k))[:120]
                    for k in ("messageTitle", "message", "errormessage")
                    if isinstance(doc, dict) and doc.get(k)
                )
                raise AccessStopped(
                    "unexpected",
                    f"review API answered code {code!r} ({said or 'no message'}) for {ref.product_id}; "
                    "the source is stopped",
                )
            self._consecutive_invalid = 0
            data = doc.get("data") or {}
            rows = []
            for c in data.get("comments") or []:
                text = str(c.get("content") or "").strip()
                rows.append(
                    {
                        "id": c.get("commentId"),
                        "content": redact(text)[0] if text else "",
                        "score": c.get("score"),
                        "created_at": created_unix(c.get("createdDate")),
                    }
                )
            return {"total": data.get("total"), "data": rows}

        name = ref.product_id.replace("/", "__")
        doc = self.cache.json(f"reviews_{name}_{order}_s{score}.json", fetch)
        reviews = tuple(
            SourceReview(
                text=str(r["content"]),
                rating=int(r["score"]) if r.get("score") is not None else None,
                created_at=r.get("created_at"),
                source_review_id=str(r["id"]) if r.get("id") is not None else None,
            )
            for r in doc["data"]
        )
        position = views.index(score)
        return ReviewPage(reviews, views[position + 1] if position + 1 < len(views) else None)
