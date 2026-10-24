"""Robots rules, POST through the guard, the Tiki and TGDĐ adapters and the D-41 pool rules (fake HTTP)."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path

import pytest

from reviewtrust.data.access import (
    ALLOW_ALL,
    AccessPolicy,
    AccessStopped,
    DiskCache,
    GuardedFetcher,
    Response,
    RobotsRules,
)
from reviewtrust.data.extra_pool import (
    UNLIMITED,
    CollectionPlan,
    PoolStore,
    ProductInfo,
    ProductRef,
    ReviewPage,
    SourceReview,
    collect_pool,
    pool_records,
)
from reviewtrust.data.hoangha import HoangHaSource, product_fields, review_blocks
from reviewtrust.data.tgdd import SITEMAP_INDEX, TgddSource, listing_slugs, model_key, product_ld
from reviewtrust.data.tiki_extra import TikiSource

ROOT = Path(__file__).resolve().parents[1]
UA = "VietTrust-research"


# ----------------------------------------------------------------------------------------------- robots
TIKI_LIKE = """# tiki-fe robots file
User-agent: *
Disallow: /search?q=*.com
Disallow: /*c65694*
Disallow: /*.live*  # Blocks anything ending in .live
Disallow: /api/v2/me/
Disallow: /api/v2/reviews/writable
Sitemap: https://tiki.vn/clover/sitemap_index.xml
"""
TGDD_LIKE = """User-agent: *
Crawl-delay: 5
Disallow: /gio-hang*
Disallow: /commentv4/*
Disallow: /may-tinh-tin-hoc
User-agent: PetalBot
Disallow: /may-doi-tra/*
"""
GROUPED = """User-agent: *
User-agent: Googlebot
Disallow:
Disallow: /*?*
Allow: *?v=*
Disallow: /lapi/*
User-agent: VietTrust-research
Disallow: /private$
"""


def test_robots_wildcards_comments_and_longest_match() -> None:
    r = RobotsRules.parse(TIKI_LIKE, UA)
    assert r.allows("https://tiki.vn/api/v2/reviews?product_id=1&page=1&limit=20&sort=id%7Cdesc")
    assert r.allows("https://tiki.vn/api/v2/reviews?product_id=1&sort=id%7Cdesc%2Cstars%7C1%7C3%7C2")
    assert not r.allows("https://tiki.vn/api/v2/reviews/writable?x=1")
    assert not r.allows("https://tiki.vn/abc-c65694-def")
    assert not r.allows("https://tiki.vn/search?q=win.com")
    assert r.allows("https://tiki.vn/api/personalish/v1/blocks/listings?limit=40&category=1789&page=1")
    assert r.allows("https://tiki.vn/robots.txt") and r.crawl_delay is None


def test_robots_groups_crawl_delay_and_anchor() -> None:
    t = RobotsRules.parse(TGDD_LIKE, UA)
    assert t.crawl_delay == 5.0
    assert not t.allows("https://www.thegioididong.com/gio-hang-moi")
    assert t.allows("https://www.thegioididong.com/dtdd/samsung-galaxy-a27-6gb-128gb")
    assert t.allows("https://www.thegioididong.com/may-doi-tra/x")  # PetalBot's group does not apply to us
    g = RobotsRules.parse(GROUPED, UA)  # a specific group wins over '*'
    assert not g.allows("https://x.vn/private") and g.allows("https://x.vn/private/2")
    assert g.allows("https://x.vn/a?b=1")
    star = RobotsRules.parse(GROUPED, "OtherBot")
    assert not star.allows("https://x.vn/a?b=1") and star.allows(
        "https://x.vn/a?v=2"
    )  # Allow wins the longer match
    assert star.allows("https://x.vn/") and not star.allows("https://x.vn/lapi/q")


# ----------------------------------------------------------------------------------------------- fake HTTP
class Web:
    """Answers by (method, URL without query order changes); records every request."""

    def __init__(self, routes: Mapping[tuple[str, str], Callable[[bytes | None], Response]]) -> None:
        self.routes = dict(routes)
        self.sent: list[tuple[str, str, bytes | None, dict[str, str]]] = []

    def __call__(
        self,
        url: str,
        timeout: float,
        data: bytes | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Response:
        method = "GET" if data is None else "POST"
        self.sent.append((method, url, data, dict(headers or {})))
        handler = self.routes.get((method, url))
        if handler is None:
            return Response(404, url)
        return handler(data)


def body(doc: object, url: str = "https://x") -> Callable[[bytes | None], Response]:
    return lambda _data: Response(200, url, {}, json.dumps(doc, ensure_ascii=False).encode("utf-8"))


def guard(web: Web, robots: Mapping[str, RobotsRules] | None = None) -> GuardedFetcher:
    return GuardedFetcher(AccessPolicy(min_interval_s=0.0), web, lambda s: None, lambda: 0.0, robots=robots)


def test_guard_checks_robots_before_sending_and_posts() -> None:
    web = Web({("POST", "https://api.x.vn/c"): body({"code": 0})})
    http = guard(web, {"https://api.x.vn": ALLOW_ALL, "https://www.x.vn": RobotsRules.parse(TGDD_LIKE, UA)})
    with pytest.raises(AccessStopped) as stop:
        http.get("https://www.x.vn/gio-hang-1")
    assert stop.value.outcome == "robots" and web.sent == []
    with pytest.raises(AccessStopped):
        http.get("https://unknown.vn/a")
    resp = http.post("https://api.x.vn/c", b'{"a":1}', {"os": "WebTGDD"})
    assert resp.status == 200 and web.sent[0][0] == "POST" and web.sent[0][3] == {"os": "WebTGDD"}


def test_read_robots_absent_file_allows_and_403_stops() -> None:
    web = Web({("GET", "https://a.vn/robots.txt"): lambda _d: Response(404, "https://a.vn/robots.txt")})
    http = guard(web, {"https://seed.vn": ALLOW_ALL})
    rules, raw = http.read_robots("https://a.vn", UA)
    assert rules is ALLOW_ALL and raw == b"" and http.robots["https://a.vn"] is ALLOW_ALL
    web.routes[("GET", "https://b.vn/robots.txt")] = lambda _d: Response(403, "https://b.vn/robots.txt")
    with pytest.raises(AccessStopped):
        http.read_robots("https://b.vn", UA)


# ----------------------------------------------------------------------------------------------- Tiki adapter
TIKI_LISTING = (
    "https://tiki.vn/api/personalish/v1/blocks/listings?limit=40&category=1789&page=1&sort=top_seller"
)
TIKI_A = "https://tiki.vn/api/v2/reviews?product_id=7&page=1&limit=20&sort=id%7Cdesc"
TIKI_A2 = "https://tiki.vn/api/v2/reviews?product_id=7&page=2&limit=20&sort=id%7Cdesc"
TIKI_B = "https://tiki.vn/api/v2/reviews?product_id=7&page=1&limit=20&sort=id%7Cdesc%2Cstars%7C1%7C3%7C2"


def tiki_web() -> Web:
    listing = {
        "data": [
            {
                "id": 7,
                "name": "Điện thoại X",
                "url_path": "dien-thoai-x-p7.html?spid=1",
                "seller_id": 9,
                "advertisement": None,
                "review_count": 12,
                "price": 1,
            },
            {
                "id": 8,
                "name": "Ốp QC",
                "url_path": "op-p8.html",
                "seller_id": 3,
                "advertisement": {"ad": 1},
                "review_count": 2,
            },
        ],
        "paging": {"last_page": 1},
    }
    review = {
        "id": 501,
        "content": "Pin tốt, gọi 0901234567 nhé",
        "rating": 5,
        "created_at": 1760000000,
        "created_by": {"full_name": "Nguyễn Văn A", "avatar_url": "x"},
        "images": ["y"],
    }
    return Web(
        {
            ("GET", TIKI_LISTING): body(listing),
            ("GET", "https://tiki.vn/api/v2/products/7"): body(
                {
                    "name": "Điện thoại X 128GB",
                    "url_path": "dien-thoai-x-p7.html",
                    "breadcrumbs": [
                        {"name": "Điện Thoại - Máy Tính Bảng"},
                        {"name": "Điện thoại Smartphone"},
                    ],
                    "description": "<p>Pin 5000mAh</p>",
                    "current_seller": {"name": "Shop"},
                }
            ),
            ("GET", TIKI_A): body(
                {
                    "data": [review, {"id": 502, "content": "", "rating": 4, "created_at": 1759000000}],
                    "paging": {"last_page": 2},
                }
            ),
            ("GET", TIKI_A2): body({"data": [], "paging": {"last_page": 2}}),
            ("GET", TIKI_B): body({"data": [], "paging": {"last_page": 1}}),
        }
    )


def test_tiki_adapter_maps_sanitizes_and_caches(tmp_path: Path) -> None:
    web = tiki_web()
    source = TikiSource(guard(web), DiskCache(tmp_path))
    refs = source.discover("1789", 1)
    assert [r.product_id for r in refs] == ["7", "8"] and refs[1].sponsored and not refs[0].sponsored
    assert refs[0].url == "https://tiki.vn/dien-thoai-x-p7.html" and refs[0].shop_id == "9"
    assert refs[0].listed_review_count == 12 and refs[0].listing_rank == 1
    page = source.reviews(refs[0], "newest", None)
    assert page.next_token == "2" and page.reviews[0].source_review_id == "501"
    assert page.reviews[0].text == "Pin tốt, gọi <PHONE> nhé" and page.reviews[0].rating == 5
    assert source.reviews(refs[0], "newest", "2").next_token is None
    source.reviews(refs[0], "low_rating", None)
    assert ("GET", TIKI_B, None, {"Accept": "application/json"}) in web.sent
    info = source.product(refs[0])
    assert info.category_path[0] == "Điện Thoại - Máy Tính Bảng" and info.description_format == "html"
    cached = "".join(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.json"))
    assert "Nguyễn Văn A" not in cached and "0901234567" not in cached and "avatar" not in cached
    assert "current_seller" not in cached and "price" not in cached
    before = len(web.sent)
    TikiSource(guard(web), DiskCache(tmp_path)).reviews(refs[0], "newest", None)  # cached: no request
    assert len(web.sent) == before


# ----------------------------------------------------------------------------------------------- TGDĐ adapter
TGDD_PAGE = (
    '<a href="/dtdd/samsung-galaxy-a27-6gb-128gb">A27</a><a href="/dtdd/samsung-galaxy-a27-8gb-256gb">\n'
    '<a href="/dtdd/samsung-galaxy-a27-6gb-128gb">again</a><a href="/laptop/x">other</a>'
    '<a href="/dtdd/realme-c100x">r</a>'
)
TGDD_PRODUCT = (
    '<script type="application/ld+json">{"@type":"BreadcrumbList","itemListElement":[\n'
    '{"@type":"ListItem","position":1,"item":{"@id":"u","name":"Điện thoại"}},'
    '{"@type":"ListItem","name":"Samsung"}]}\n'
    '</script><script type="application/ld+json">{"@type":"ProductGroup","name":"Samsung Galaxy A27",\n'
    '"description":"Máy pin 5000mAh &amp; sạc 25W"}</script>'
)
API = "https://api.thegioididong.com/gw/bus-tgdd-tmdt/api/Comment/Product/Code"


def test_tgdd_parsers() -> None:
    assert listing_slugs(TGDD_PAGE, "dtdd") == [
        "samsung-galaxy-a27-6gb-128gb",
        "samsung-galaxy-a27-8gb-256gb",
        "realme-c100x",
    ]
    assert model_key("samsung-galaxy-a27-6gb-128gb") == "samsung-galaxy-a27"
    assert model_key("samsung-galaxy-a27") == "samsung-galaxy-a27"
    assert model_key("iphone-duo-1tb") == "iphone-duo" and model_key("oppo-a5-5g") == "oppo-a5-5g"
    ld = product_ld(TGDD_PRODUCT)
    assert ld["name"] == "Samsung Galaxy A27" and ld["breadcrumbs"] == ["Điện thoại", "Samsung"]


def tgdd_web(code: int = 0) -> Web:
    def api(data: bytes | None) -> Response:
        req = json.loads(data or b"{}")
        rows = [
            {
                "commentId": 10 + req["score"],
                "content": f"Máy ổn {req['score']} email a@b.vn",
                "score": max(1, req["score"]),
                "createdDate": "2026-08-20T00:22:57+07:00",
                "fullName": "Trần B",
                "gender": 1,
                "cbuyDate": "2026-08-01",
                "responseContent": "Cảm ơn",
            }
        ]
        doc = {"code": code, "data": {"total": 1, "comments": rows}}
        return Response(200, API, {}, json.dumps(doc).encode())

    return Web(
        {
            ("GET", "https://www.thegioididong.com/dtdd"): lambda _d: Response(
                200, "u", {}, TGDD_PAGE.encode()
            ),
            ("GET", "https://www.thegioididong.com/dtdd/realme-c100x"): lambda _d: Response(
                200, "u", {}, TGDD_PRODUCT.encode()
            ),
            ("POST", API): api,
        }
    )


def test_tgdd_adapter_views_body_and_privacy(tmp_path: Path) -> None:
    web = tgdd_web()
    source = TgddSource(guard(web), DiskCache(tmp_path), device_id="dev-1")
    refs = source.discover("dtdd", 1)
    assert source.discover("dtdd", 2) == [] and refs[0].listed_name == "samsung-galaxy-a27"
    ref = refs[2]
    a = source.reviews(ref, "newest", None)
    assert a.next_token is None and a.reviews[0].text == "Máy ổn 0 email <EMAIL>"
    assert a.reviews[0].created_at == 1787160177  # 2026-08-19T17:22:57Z
    tokens, token = [], None
    while True:
        page = source.reviews(ref, "low_rating", token)
        tokens.append(token)
        if page.next_token is None:
            break
        token = page.next_token
    assert tokens == [None, "2", "3"]
    posts = [json.loads(d or b"{}") for m, _u, d, _h in web.sent if m == "POST"]
    assert [p["score"] for p in posts] == [0, 1, 2, 3] and {p["pageIndex"] for p in posts} == {0}
    assert all(p["url"] == "/dtdd/realme-c100x" and p["pageSize"] == 20 for p in posts)
    headers = next(h for m, _u, _d, h in web.sent if m == "POST")
    assert headers["deviceid"] == "dev-1" and headers["os"] == "WebTGDD" and "Cookie" not in headers
    info = source.product(ref)
    assert info.description_note == "schema_org_summary" and info.description_format == "text"
    cached = "".join(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.json"))
    for secret in ("Trần B", "fullName", "cbuyDate", "Cảm ơn", "a@b.vn"):
        assert secret not in cached


def test_tgdd_other_api_error_code_skips_the_product_and_is_counted(tmp_path: Path) -> None:
    source = TgddSource(guard(tgdd_web(code=1)), DiskCache(tmp_path))  # D-45: any code != 0 skips the product
    ref = ProductRef("tgdd", "dtdd/realme-c100x", "https://www.thegioididong.com/dtdd/realme-c100x", "realme")
    assert source.reviews(ref, "newest", None).reviews == ()
    assert source.counters == {"review_api_code_1": 1}


# --------------------------------------------------------------------------------------- pool rules (D-41)
class Variants:
    """Two variants of one model share their reviews; product 3 is excluded; product 4 lists 2 reviews."""

    name = "fake"

    def __init__(self) -> None:
        self.calls: list[str] = []

    def discover(self, keyword: str, page: int) -> list[ProductRef]:
        if page != 1:
            return []
        return [
            ProductRef("fake", "1", "u1", "Máy A 128", listed_review_count=9),
            ProductRef("fake", "2", "u2", "Máy A 256", listed_review_count=9),
            ProductRef("fake", "3", "u3", "Máy Live"),
            ProductRef("fake", "4", "u4", "Máy C", listed_review_count=2),
        ]

    def product(self, ref: ProductRef) -> ProductInfo:
        self.calls.append(f"product:{ref.product_id}")
        return ProductInfo(ref.listed_name)

    def reviews(self, ref: ProductRef, order: str, token: str | None) -> ReviewPage:
        self.calls.append(f"reviews:{ref.product_id}:{order}")
        rows = tuple(SourceReview(f"Câu số {i}", 5, 1760000000 - i, f"r{i}") for i in range(6))
        return ReviewPage(rows if order == "newest" else (), None)


def test_exclusion_listing_minimum_and_cross_product_duplicates(tmp_path: Path) -> None:
    plan = CollectionPlan("X", "v1", {"phones_tablets": 4}, {"phones_tablets": ("k",)}, max_per_model=5)
    source = Variants()
    stats = collect_pool(source, plan, PoolStore(tmp_path), pilot=False, excluded_ids=frozenset({"3"}))
    assert stats.skipped["excluded_protected_or_earlier_set"] == 1
    assert stats.skipped["fewer_listed_reviews_than_minimum"] == 1
    assert stats.skipped["fewer_text_reviews_than_minimum"] == 1 and stats.cross_product_duplicates == 6
    assert not any(c.endswith(":3") or ":3:" in c or ":4:" in c for c in source.calls)
    # A is read first: a product without fresh reviews costs no product request
    assert "product:2" not in source.calls
    records = pool_records(PoolStore(tmp_path))
    assert len(records) == 6 and len({r["review_key"] for r in records}) == 6
    again = Variants()
    collect_pool(again, plan, PoolStore(tmp_path), pilot=False, excluded_ids=frozenset({"3"}))
    assert again.calls == []  # product 1 kept and product 2 skipped are both checkpointed


def test_repo_rule_files_load() -> None:
    import yaml

    for name, interval, decision in (("tiki", 3.0, "D-41"), ("tgdd", 5.0, "D-41"), ("hoangha", 3.0, "D-43")):
        path = ROOT / "configs" / "data" / f"{name}_extra_v1.yaml"
        plan = CollectionPlan.from_yaml(path)
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert doc["source"] == name and doc["labels"] == "unlabeled" and doc["decision"] == decision
        # D-43: no quota and no product, review or request cap; the per-product limits and the pilot remain
        assert set(plan.quotas.values()) == {UNLIMITED} and plan.max_products == plan.max_reviews == UNLIMITED
        assert plan.pilot_products == 5 and plan.pilot_reviews_per_product == 20
        assert plan.max_unique_per_product <= 55 and plan.min_text_reviews == 5
        policy = AccessPolicy.from_config(doc, crawl_delay=5.0 if name == "tgdd" else None)
        assert policy.min_interval_s == interval and policy.max_requests == UNLIMITED
        assert policy.max_runtime_s == 240 * 60
    assert CollectionPlan.from_yaml(ROOT / "configs" / "data" / "tgdd_extra_v1.yaml").max_per_model == 1


def test_tgdd_sitemap_frame_is_seeded_cached_and_typed(tmp_path: Path) -> None:
    pages = [
        f"https://www.thegioididong.com/newsitemap/sitemap-product-2026-10?page={i}" for i in range(1, 7)
    ]
    index = "".join(f"<sitemap><loc>{u.replace('?', '?')}</loc></sitemap>" for u in pages)
    routes: dict[tuple[str, str], Callable[[bytes | None], Response]] = {
        ("GET", SITEMAP_INDEX): lambda _d: Response(200, "u", {}, index.encode())
    }
    for i, url in enumerate(pages, start=1):
        locs = [f"https://www.thegioididong.com/dtdd/phone-{i}-{k}" for k in range(3)] + [
            f"https://www.thegioididong.com/tu-lanh/fridge-{i}",
            f"https://www.thegioididong.com/laptop/lap-{i}",
        ]
        xml = "".join(f"<url><loc>{u}</loc></url>" for u in locs)
        routes[("GET", url)] = lambda _d, xml=xml: Response(200, "u", {}, xml.encode())
    cfg = {"seed": 7, "pages": 3, "categories": {"dtdd": "phones_tablets", "laptop": "computers_related"}}
    web = Web(routes)
    source = TgddSource(guard(web), DiskCache(tmp_path), sitemap=cfg)
    phones = source.discover("sitemap:phones_tablets", 1)
    assert len(phones) == 9 and len({r.product_id for r in phones}) == 9
    assert all(r.product_id.startswith("dtdd/") and r.discovery.startswith("sitemap:seed7:") for r in phones)
    assert len(source.discover("sitemap:computers_related", 1)) == 3
    assert (
        source.discover("sitemap:phones_tablets", 2) == [] and source.discover("sitemap:accessories", 1) == []
    )
    assert len(web.sent) == 4  # index + 3 sampled pages; fridges are out of scope
    again = TgddSource(guard(web), DiskCache(tmp_path), sitemap=cfg)
    assert [r.product_id for r in again.discover("sitemap:phones_tablets", 1)] == [
        r.product_id for r in phones
    ]
    assert len(web.sent) == 4  # the frame comes from the cache


# ------------------------------------------------------------------------------------------- Hoàng Hà (D-43)
HH_PAGE = (
    '<h1 class="t">Điện thoại iPhone 11 (64GB)</h1>'
    '<meta name="description" content="Mua iPhone 11 &amp; nhận quà">'
    '<form id="reviewForm"><input name="ModelID" type="hidden" value="7">'
    '<input type="hidden" name="SystemTypeID" value="3"></form>'
)


def hh_block(text: str, author: str) -> str:
    return (
        '<div class="comment-block"><div class="comment-main"><div class="comment-body">'
        f'<div class="comment-meta"><span class="comment-author">{author}</span>'
        '<div class="comment-time"><span>năm ngoái</span></div></div>'
        f'<div class="comment-text">{text}</div></div></div><div class="reply-box"><div class="reply-text">'
        f"Cảm ơn anh {author}</div></div></div>"
    )


HH_NEXT = (
    '<li class="text next"><a data-req="%7b%22path%22%3a%22%2fajax%2freview%22%2c%22modelId%22%3a7'
    '%2c%22systemTypeId%22%3a3%2c%22p%22%3a%222%22%7d" href="javascript:;">Trang sau</a></li>'
)
HH_URLS = ("dien-thoai-di-dong/iphone-11", "tu-lanh/lg-1", "laptop/mac-1", "dien-thoai-di-dong", "tai-nghe/a")
HH_SITEMAP = "".join(f"<url><loc>https://hoanghamobile.com/{u}</loc></url>" for u in HH_URLS)


def test_hoangha_parsers() -> None:
    fields = product_fields(HH_PAGE)
    assert fields == {
        "model_id": "7",
        "system_type_id": "3",
        "name": "Điện thoại iPhone 11 (64GB)",
        "description": "Mua iPhone 11 & nhận quà",
    }
    texts, nxt = review_blocks(hh_block("Pin tốt<br />gọi 0901234567", "Lan") + HH_NEXT)
    assert texts == ["Pin tốt\ngọi 0901234567"] and nxt == {
        "path": "/ajax/review",
        "modelId": 7,
        "systemTypeId": 3,
        "p": "2",
    }
    assert review_blocks("<div></div>") == ([], None)


def test_hoangha_adapter_bodies_ratings_and_privacy(tmp_path: Path) -> None:
    bodies: list[str] = []

    def review(data: bytes | None) -> Response:
        form = (data or b"").decode()
        bodies.append(form)
        if "filterRated=2" in form:
            frag = hh_block("Pin tốt<br />gọi 0901234567", "Lan")
        elif "p=2" in form:
            frag = hh_block("Máy nóng", "Minh")
        elif "filterRated=0" in form:
            frag = hh_block("Pin tốt<br />gọi 0901234567", "Lan") + HH_NEXT
        else:
            frag = ""
        return Response(200, "u", {}, frag.encode())

    page = HH_PAGE.encode()
    web = Web(
        {
            ("GET", "https://hoanghamobile.com/sitemap.xml"): lambda _d: Response(
                200, "u", {}, HH_SITEMAP.encode()
            ),
            ("GET", "https://hoanghamobile.com/dien-thoai-di-dong/iphone-11"): lambda _d: Response(
                200, "u", {}, page
            ),
            ("POST", "https://hoanghamobile.com/ajax/review"): review,
        }
    )
    cfg = {"seed": 1, "categories": {"dien-thoai-di-dong": "phones_tablets", "laptop": "computers_related"}}
    source = HoangHaSource(guard(web), DiskCache(tmp_path), sitemap=cfg)
    refs = source.discover("sitemap:phones_tablets", 1)
    # the fridge and the category page itself are out of the frame
    assert [r.product_id for r in refs] == ["dien-thoai-di-dong/iphone-11"]
    assert [r.product_id for r in source.discover("sitemap:computers_related", 1)] == ["laptop/mac-1"]
    plan = CollectionPlan(
        "H", "v1", {"phones_tablets": 1}, {"phones_tablets": ("sitemap:phones_tablets",)}, min_text_reviews=2
    )
    collect_pool(source, plan, PoolStore(tmp_path / "pool"), pilot=False)
    records = pool_records(PoolStore(tmp_path / "pool"))
    assert sorted((r["review_text"], r["rating"], "+".join(r["sample_components"])) for r in records) == [
        ("Máy nóng", None, "A"),
        ("Pin tốt\ngọi <PHONE>", 2, "A+B"),  # the 2-star filter tells the rating the default view hid
    ]
    assert bodies[0] == "path=%2Fajax%2Freview&modelId=7&systemTypeId=3&ismaster=false&p=1&filterRated=0"
    assert bodies[1] == "path=%2Fajax%2Freview&modelId=7&systemTypeId=3&p=2"
    assert bodies[2:] == [
        f"path=%2Fajax%2Freview&modelId=7&systemTypeId=3&ismaster=true&p=1&filterRated={r}" for r in (1, 2, 3)
    ]
    cached = "".join(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.json"))
    for secret in ("Lan", "Minh", "năm ngoái", "Cảm ơn", "0901234567"):
        assert secret not in cached


def test_tgdd_invalid_parameter_skips_the_product_until_a_run_of_them(tmp_path: Path) -> None:
    source = TgddSource(guard(tgdd_web(code=10004)), DiskCache(tmp_path))
    for i in range(4):  # D-44: code 10004 means the API does not accept this product's URL
        ref = ProductRef("tgdd", f"dtdd/p{i}", f"https://www.thegioididong.com/dtdd/p{i}", "p")
        assert source.reviews(ref, "newest", None).reviews == ()
    assert source.counters["review_api_invalid_parameter"] == 4
    with pytest.raises(AccessStopped):  # the fifth in a row stops the source
        source.reviews(
            ProductRef("tgdd", "dtdd/p9", "https://www.thegioididong.com/dtdd/p9", "p"), "newest", None
        )
