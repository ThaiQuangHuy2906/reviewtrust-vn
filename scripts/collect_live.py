"""Collect VietTrust-Live from Tiki's public interface under the pre-registered rule (DATA_SPEC §15.2, decisions D10/D11).

Usage:
    python -I scripts/collect_live.py data/live reproducibility/LIVE_FACTS.json
    python -I scripts/collect_live.py --self-test        # offline checks of the sanitizer, no request

Rule (reproducibility/decisions.md, "ROADMAP D11", committed before the first request): 20 products from three Tiki
category listings sorted by best sellers, in proportion to the product types of the corpus category
"Điện Thoai - Máy Tính"; a product is taken when its 100 most recent reviews contain at least 5 with text written on or
after 2025-01-01, and keeps the 15 most recent of them.

Personal data never reaches the disk: reviewer names and IDs, avatars, images, review IDs, order data and seller replies
are dropped from every review response before it is written, and phone numbers, emails and URLs in review text become
<PHONE>, <EMAIL> and <URL>. Listing and product responses (shop and product data only) are kept raw. The script prints
counts only, so nobody reads the reviews before they are labelled blind (ROADMAP A06).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import statistics
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

CATEGORIES = [
    (1789, "Điện Thoại - Máy Tính Bảng", 8),  # (Tiki category ID, expected name, products)
    (1846, "Laptop - Máy Vi Tính - Linh kiện", 2),
    (1815, "Thiết Bị Số - Phụ Kiện Số", 10),
]
SORT, LISTING_PAGES, LISTING_SIZE = "top_seller", 3, 40
REVIEW_PAGES, REVIEW_SIZE = 5, 20  # the 100 most recent reviews
MIN_TEXT_REVIEWS, MAX_REVIEWS = 5, 15
TZ = dt.timezone(dt.timedelta(hours=7))  # Asia/Ho_Chi_Minh
SINCE = int(dt.datetime(2025, 1, 1, tzinfo=TZ).timestamp())
MODEL_CATEGORY = "Điện Thoai - Máy Tính"  # corpus spelling, the M5 category input
DELAY = 1.1  # seconds between requests (rule: at least 1 s)
USER_AGENT = "VietTrust-research/0.1 (non-commercial university ML course project; about 100 requests at 1 request per second)"
API = "https://tiki.vn/api"

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(
    r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|vn|net|org|info|biz|me|ee|ly|io|co|gl)\b(?:/\S*)?",
    re.IGNORECASE,
)
PHONE = re.compile(r"(?<![\w.,])(?:\+84|84|0)(?:[\s.-]?\d){8,10}(?![\w.,]?\d)")


def redact(text: str) -> tuple[str, Counter]:
    """Replace emails, URLs and phone numbers with placeholders; return the text and how many of each were replaced."""
    counts: Counter = Counter()
    for name, pattern in (("email", EMAIL), ("url", URL), ("phone", PHONE)):
        text, n = pattern.subn(f"<{name.upper()}>", text)
        counts[name] += n
    return text, counts


class _Text(HTMLParser):
    """Collect the text of an HTML fragment, with a line break at every block element."""

    BLOCKS = frozenset(
        {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol"}
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def html_to_text(fragment: str) -> str:
    """Plain text of a product description: tags removed, entities decoded, blank lines and runs of spaces collapsed."""
    parser = _Text()
    parser.feed(fragment or "")  # convert_charrefs decodes &nbsp;, &quot;, …
    lines = (re.sub(r"[ \t ]+", " ", line).strip() for line in "".join(parser.parts).splitlines())
    return "\n".join(line for line in lines if line)


def norm_name(name: str) -> str:
    """Key used to skip repeated products: NFC, lowercase, whitespace collapsed."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", name).lower()).strip()


def sanitize_review(r: dict) -> dict | None:
    """Keep only text, rating and creation time of a review with text; everything else, including identity, is dropped."""
    text = unicodedata.normalize("NFC", (r.get("content") or "")).strip()
    if not text:
        return None
    return {"content": text, "rating": int(r["rating"]), "created_at": int(r["created_at"])}


class Client:
    """Polite GET client: at least DELAY seconds between requests, no cookies, stops at the first 403 or 429."""

    def __init__(self) -> None:
        self.sent, self._last = 0, 0.0

    def get(self, path: str) -> dict:
        wait = self._last + DELAY - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(
            f"{API}{path}", headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                sys.exit(
                    f"stopped: HTTP {e.code} on {path.split('?')[0]} after {self.sent} requests (rule D11)"
                )
            raise
        finally:
            self._last = time.monotonic()
            self.sent += 1
        return json.loads(body.decode("utf-8"))


def write_json(path: Path, obj: object) -> bytes:
    """Write UTF-8 JSON with LF endings and return the bytes written."""
    data = (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


def recent_text_reviews(client: Client, pid: int, raw_dir: Path) -> list[dict]:
    """Up to MAX_REVIEWS most recent reviews with text since SINCE, read newest first from the first REVIEW_PAGES pages."""
    kept: list[dict] = []
    for page in range(1, REVIEW_PAGES + 1):
        resp = client.get(f"/v2/reviews?product_id={pid}&page={page}&limit={REVIEW_SIZE}&sort=id%7Cdesc")
        rows = resp.get("data") or []
        clean = [s for s in (sanitize_review(r) for r in rows) if s]
        for s in clean:
            s["content"] = redact(s["content"])[0]
        write_json(raw_dir / f"reviews_{pid}_p{page}.json", {"paging": resp.get("paging"), "data": clean})
        kept += [s for s in clean if s["created_at"] >= SINCE]
        too_old = bool(rows) and int(rows[-1]["created_at"]) < SINCE
        if (
            len(kept) >= MAX_REVIEWS
            or too_old
            or page >= int((resp.get("paging") or {}).get("last_page") or 0)
        ):
            break
    return kept[:MAX_REVIEWS]


def collect(out: Path, facts_path: Path) -> None:
    """Apply the D11 rule, write the private set to `out` and the public counts to `facts_path`."""
    if (
        out / "viettrust_live.json"
    ).exists():  # v1 is frozen (DATA_SPEC §15.6); a new collection is a new version
        sys.exit(
            f"refusing to overwrite the frozen {out / 'viettrust_live.json'}; the v2/v3 collector is in the Git tag archive/pre-rollback-e13f25d"
        )
    client, raw = Client(), out / "raw"
    started = dt.datetime.now(TZ)
    products: list[dict] = []
    reviews: list[dict] = []
    seen_ids: set[int] = set()
    seen_names: set[str] = set()
    per_cat: list[dict] = []
    for cat_id, cat_name, quota in CATEGORIES:
        stats: Counter = Counter()
        taken = 0
        verified = False
        for page in range(1, LISTING_PAGES + 1):
            listing = client.get(
                f"/personalish/v1/blocks/listings?limit={LISTING_SIZE}&category={cat_id}&page={page}&sort={SORT}"
            )
            write_json(raw / f"listing_{cat_id}_p{page}.json", listing)
            items = listing.get("data") or []
            if (
                not verified and items
            ):  # the category name is checked on the first listed product, before any review
                first = client.get(f"/v2/products/{items[0]['id']}")
                write_json(raw / f"product_{items[0]['id']}.json", first)
                got = ((first.get("breadcrumbs") or [{}])[0]).get("name")
                if got != cat_name:
                    sys.exit(
                        f"stopped: category {cat_id} is {got!r}, expected {cat_name!r}; correct the D11 rule first"
                    )
                verified = True
            for rank, it in enumerate(items, start=(page - 1) * LISTING_SIZE + 1):
                if taken >= quota:
                    break
                stats["listed"] += 1
                pid, key = int(it["id"]), norm_name(it.get("name") or "")
                if it.get("advertisement"):
                    stats["skipped_advertisement"] += 1
                    continue
                if pid in seen_ids or key in seen_names:
                    stats["skipped_duplicate"] += 1
                    continue
                seen_ids.add(pid)
                seen_names.add(key)
                if int(it.get("review_count") or 0) < MIN_TEXT_REVIEWS:
                    stats["skipped_fewer_than_5_reviews_listed"] += 1
                    continue
                kept = recent_text_reviews(client, pid, raw)
                if len(kept) < MIN_TEXT_REVIEWS:
                    stats["skipped_fewer_than_5_recent_text_reviews"] += 1
                    continue
                prod_path = raw / f"product_{pid}.json"
                prod = (
                    json.loads(prod_path.read_text(encoding="utf-8"))
                    if prod_path.exists()
                    else client.get(f"/v2/products/{pid}")
                )
                write_json(prod_path, prod)
                index = len(products)
                products.append(
                    {
                        "product_index": index,
                        "product_id": pid,
                        "tiki_category_id": cat_id,
                        "tiki_category": cat_name,
                        "listing_rank": rank,
                        "name": prod.get("name") or it.get("name"),
                        "url": f"https://tiki.vn/{prod.get('url_path') or it.get('url_path')}",
                        "category_path": [b.get("name") for b in prod.get("breadcrumbs") or []],
                        "description": html_to_text(prod.get("description") or ""),
                        "model_category": MODEL_CATEGORY,
                        "n_reviews": len(kept),
                    }
                )
                for k, r in enumerate(kept):
                    reviews.append(
                        {
                            "live_id": f"live:{index:02d}:{k:02d}",
                            "product_index": index,
                            "text": r["content"],
                            "rating": r["rating"],
                            "date": dt.datetime.fromtimestamp(r["created_at"], TZ).date().isoformat(),
                        }
                    )
                taken += 1
            if taken >= quota or page >= int((listing.get("paging") or {}).get("last_page") or 0):
                break
        stats["selected"] = taken
        per_cat.append(
            {
                "tiki_category_id": cat_id,
                "tiki_category": cat_name,
                "quota": quota,
                "shortfall": quota - taken,
                **dict(sorted(stats.items())),
            }
        )

    dataset = {
        "collected_on": started.date().isoformat(),
        "rule": "reproducibility/decisions.md, ROADMAP D11",
        "products": products,
        "reviews": reviews,
    }
    digest = hashlib.sha256(write_json(out / "viettrust_live.json", dataset)).hexdigest()
    redactions: Counter = Counter()
    for r in reviews:
        redactions.update({k: r["text"].count(f"<{k.upper()}>") for k in ("email", "url", "phone")})
    per_product = [p["n_reviews"] for p in products]
    lengths = sorted(len(r["text"]) for r in reviews)
    facts = {
        "generator": "scripts/collect_live.py (VietTrust)",
        "platform": "tiki",
        "collected_on": started.date().isoformat(),
        "rule": "reproducibility/decisions.md, ROADMAP D11",
        "user_agent": USER_AGENT,
        "min_seconds_between_requests": DELAY,
        "requests_sent": client.sent,
        "reviews_since": "2025-01-01",
        "categories": per_cat,
        "products": len(products),
        "reviews": len(reviews),
        "reviews_per_product": {
            "min": min(per_product, default=0),
            "median": statistics.median(per_product) if per_product else 0,
            "max": max(per_product, default=0),
        },
        "ratings": {str(s): sum(r["rating"] == s for r in reviews) for s in range(1, 6)},
        "review_months": {
            "first": min((r["date"][:7] for r in reviews), default=None),
            "last": max((r["date"][:7] for r in reviews), default=None),
        },
        "review_chars": {
            "p50": lengths[len(lengths) // 2] if lengths else 0,
            "p90": lengths[int(0.9 * (len(lengths) - 1))] if lengths else 0,
        },
        "placeholders_in_kept_reviews": dict(redactions),
        "products_with_description": sum(bool(p["description"]) for p in products),
        "dataset_file": "data/live/viettrust_live.json (private)",
        "dataset_sha256": digest,
    }
    write_json(facts_path, facts)
    print(
        json.dumps(
            {
                k: facts[k]
                for k in (
                    "requests_sent",
                    "products",
                    "reviews",
                    "categories",
                    "ratings",
                    "review_months",
                    "placeholders_in_kept_reviews",
                    "dataset_sha256",
                )
            },
            ensure_ascii=False,
            indent=1,
        )
    )


def self_test() -> None:
    """Offline checks of the sanitizer on team-written strings; no request is sent."""
    text, n = redact(
        "Liên hệ 0912 345 678 hoặc +84 912.345.678, mail a.b@gmail.com, xem https://x.vn/a?b=1 và shope.ee/abc"
    )
    assert text == "Liên hệ <PHONE> hoặc <PHONE>, mail <EMAIL>, xem <URL> và <URL>", text
    assert n == Counter({"phone": 2, "email": 1, "url": 2}), n
    assert (
        redact("Giá 10.000.000đ, pin 5000mAh, mua 2 cái, v.v.")[0]
        == "Giá 10.000.000đ, pin 5000mAh, mua 2 cái, v.v."
    )
    assert (
        html_to_text("<p>Pin&nbsp;<b>5000</b> mAh</p><ul><li>Màn 6,5&quot;</li></ul>")
        == 'Pin 5000 mAh\nMàn 6,5"'
    )
    assert sanitize_review({"content": "  ", "rating": 5, "created_at": 1}) is None
    kept = sanitize_review(
        {"content": "Tốt", "rating": 4, "created_at": 2, "created_by": {"name": "x"}, "customer_id": 1}
    )
    assert kept == {"content": "Tốt", "rating": 4, "created_at": 2}, kept
    assert norm_name("  Ốp  Lưng ") == norm_name("ốp lưng")
    print("self-test passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 3:
        collect(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
