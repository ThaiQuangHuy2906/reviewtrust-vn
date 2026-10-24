"""Hoàng Hà Mobile adapter of the unlabelled development pool (VietTrust-HoangHa-Extra v1, decision D-43).

Only requests observed on 2026-10-24 in a browser that was not logged in are sent, through
:class:`reviewtrust.data.access.GuardedFetcher`:

* the sitemap that robots.txt declares (``/sitemap.xml``): product URLs ``/<category>/<slug>``; a seeded
  random order of the in-scope categories is the discovery frame;
* a product page (HTML): the review form's hidden ``ModelID`` and ``SystemTypeID``, the ``<h1>`` name and the
  meta description (a short summary);
* the review list the page loads: ``POST /ajax/review`` with a form body. First page of the default view:
  ``path=/ajax/review&modelId=M&systemTypeId=S&ismaster=false&p=1&filterRated=0``; later pages: the body the
  response itself puts in the "Trang sau" link (``data-req``, observed as ``…&p=2``); star filters 1, 2 and 3:
  ``…&ismaster=true&p=1&filterRated=R`` (first page only, as observed).

robots.txt disallows ``/Ajax/``; under RFC 9309 path matching is case-sensitive, so ``/ajax/review`` is
allowed (D-43 reverses the stricter reading of D-41). The default view shows no star rating and only relative
times ("năm ngoái"), and blocks carry no review ID: a review's rating is known only when a star filter returns
it, its time is unknown, and its ID is a hash of its text.

Privacy on ingestion: a review block is reduced to its text (contacts masked) before it is cached; reviewer
names, avatars, relative times and shop replies are never written.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
from collections.abc import Mapping
from typing import Any

import numpy as np

from reviewtrust.data.access import DiskCache, GuardedFetcher
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.extra_pool import ProductInfo, ProductRef, ReviewPage, SourceReview
from reviewtrust.data.tiki import html_to_text, redact

HOST = "https://hoanghamobile.com"
SITEMAP = f"{HOST}/sitemap.xml"
REVIEWS_URL = f"{HOST}/ajax/review"
STARS = ("1", "2", "3")
CHUNK = 40
LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
PRODUCT_URL = re.compile(rf"^{re.escape(HOST)}/([a-z0-9-]+)/([a-z0-9-]+)/?$")
MODEL_ID = re.compile(r'name="ModelID"[^>]*value="(\d+)"|value="(\d+)"[^>]*name="ModelID"')
SYSTEM_TYPE = re.compile(r'name="SystemTypeID"[^>]*value="(\d+)"|value="(\d+)"[^>]*name="SystemTypeID"')
H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
META_DESCRIPTION = re.compile(r'<meta name="description" content="([^"]*)"')
NEXT = re.compile(r'class="text next"><a data-req="([^"]+)"')
TEXT = re.compile(r'<div class="comment-text">(.*?)</div>', re.S)


def product_fields(page_html: str) -> dict[str, Any]:
    """Model ID, system type, name and meta description of a product page (None when absent)."""

    def first(pattern: re.Pattern[str]) -> str | None:
        m = pattern.search(page_html)
        return next((g for g in m.groups() if g), None) if m else None

    name = H1.search(page_html)
    desc = META_DESCRIPTION.search(page_html)
    return {
        "model_id": first(MODEL_ID),
        "system_type_id": first(SYSTEM_TYPE),
        "name": html_to_text(name.group(1)) if name else None,
        "description": html.unescape(desc.group(1)).strip() if desc and desc.group(1).strip() else None,
    }


def review_blocks(fragment: str) -> tuple[list[str], dict[str, Any] | None]:
    """Texts of the review blocks of an ``/ajax/review`` answer (shop replies excluded) and the parameters of
    the next page from its "Trang sau" link (None on the last page)."""
    texts = []
    for block in fragment.split('class="comment-block"')[1:]:
        own = block.split('class="reply-box"')[0]  # the shop's reply follows the review in the same block
        m = TEXT.search(own)
        if m:
            texts.append(html_to_text(m.group(1)))
    nxt = NEXT.search(fragment)
    params = json.loads(urllib.parse.unquote(html.unescape(nxt.group(1)))) if nxt else None
    return texts, params if isinstance(params, dict) else None


class HoangHaSource:
    """:class:`reviewtrust.data.extra_pool.ReviewSource` over hoanghamobile.com pages and their review
    list."""

    name = "hoangha"

    def __init__(self, http: GuardedFetcher, cache: DiskCache, sitemap: Mapping[str, Any]) -> None:
        self.http, self.cache = http, cache
        self.sitemap = dict(sitemap)
        self._frame: dict[str, list[list[str]]] | None = None

    def _html(self, url: str) -> str:
        return self.http.get(url, {"Accept": "text/html"}).body.decode("utf-8", errors="replace")

    def frame(self) -> dict[str, list[list[str]]]:
        """Product type → [category, slug] of the in-scope sitemap URLs, shuffled with the rule's seed."""
        if self._frame is not None:
            return self._frame
        seed = int(self.sitemap["seed"])
        types: Mapping[str, str] = self.sitemap["categories"]

        def build() -> dict[str, Any]:
            rng = np.random.default_rng(seed)
            frame: dict[str, list[list[str]]] = {t: [] for t in sorted(set(types.values()))}
            seen: set[str] = set()
            for loc in LOC.findall(self._html(SITEMAP)):
                m = PRODUCT_URL.match(html.unescape(loc))
                if m and m.group(1) in types and m.group(0) not in seen:
                    seen.add(m.group(0))
                    frame[types[m.group(1)]].append([m.group(1), m.group(2)])
            for kind in sorted(frame):
                order = rng.permutation(len(frame[kind]))
                frame[kind] = [frame[kind][int(j)] for j in order]
            return {"seed": seed, "frame": frame}

        doc = self.cache.json(f"sitemap_frame_seed{seed}.json", build)
        self._frame = {str(k): list(v) for k, v in doc["frame"].items()}
        return self._frame

    def discover(self, keyword: str, page: int) -> list[ProductRef]:
        """Chunk ``page`` (40 products) of the frame of product type ``sitemap:<type>``."""
        if not keyword.startswith("sitemap:"):
            raise SchemaError(f"unknown discovery keyword {keyword!r}")
        items = self.frame().get(keyword.split(":", 1)[1], [])
        start = (page - 1) * CHUNK
        return [
            ProductRef(
                source=self.name,
                product_id=f"{cat}/{slug}",
                url=f"{HOST}/{cat}/{slug}",
                listed_name=slug,
                listing_rank=start + k + 1,
                discovery=f"sitemap:seed{self.sitemap['seed']}:rank{start + k + 1}",
            )
            for k, (cat, slug) in enumerate(items[start : start + CHUNK])
        ]

    def _page(self, ref: ProductRef) -> dict[str, Any]:
        return self.cache.json(
            f"product_{ref.product_id.replace('/', '__')}.json", lambda: product_fields(self._html(ref.url))
        )

    def product(self, ref: ProductRef) -> ProductInfo:
        doc = self._page(ref)
        description = doc.get("description")
        return ProductInfo(
            name=str(doc.get("name") or ref.listed_name),
            category_path=(ref.product_id.split("/", 1)[0],),
            description_raw=str(description) if description else None,
            description_format="text" if description else None,
            description_note="meta_description_summary" if description else None,
        )

    def reviews(self, ref: ProductRef, order: str, token: str | None) -> ReviewPage:
        page = self._page(ref)
        if not page.get("model_id") or not page.get("system_type_id"):
            return ReviewPage((), None)  # no review form on the page: nothing to read
        base = {"path": "/ajax/review", "modelId": page["model_id"], "systemTypeId": page["system_type_id"]}
        if order == "newest":
            if token is None:
                params: dict[str, Any] = {**base, "ismaster": "false", "p": 1, "filterRated": 0}
            else:
                params = json.loads(token)
            rating = None
            name = f"p{params.get('p')}"
        elif order == "low_rating":
            star = token or STARS[0]
            if star not in STARS:
                raise SchemaError(f"unknown star view {star!r}")
            params = {**base, "ismaster": "true", "p": 1, "filterRated": int(star)}
            rating = int(star)
            name = f"s{star}"
        else:
            raise SchemaError(f"unknown review order {order!r}")
        body = urllib.parse.urlencode({k: params[k] for k in params}).encode("utf-8")

        def fetch() -> dict[str, Any]:
            headers = {
                "Accept": "*/*",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "X-Requested-With": "XMLHttpRequest",
            }
            fragment = self.http.post(REVIEWS_URL, body, headers).body.decode("utf-8", errors="replace")
            texts, nxt = review_blocks(fragment)
            return {"data": [redact(t)[0] for t in texts if t.strip()], "next": nxt}

        doc = self.cache.json(f"reviews_{ref.product_id.replace('/', '__')}_{order}_{name}.json", fetch)
        reviews = tuple(
            SourceReview(
                text=str(t),
                rating=rating,
                created_at=None,
                source_review_id="t:" + hashlib.sha256(str(t).encode("utf-8")).hexdigest()[:16],
            )
            for t in doc["data"]
        )
        if order == "newest":
            nxt = doc.get("next")
            next_token = json.dumps(nxt) if nxt else None  # the site's own parameters, in its order
        else:
            position = STARS.index(name[1:])
            next_token = STARS[position + 1] if position + 1 < len(STARS) else None
        return ReviewPage(reviews, next_token)
