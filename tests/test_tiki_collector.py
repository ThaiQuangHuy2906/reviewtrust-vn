"""VietTrust-Live collector against a fake Tiki API (no network). Reviews are team-written strings."""

from __future__ import annotations

import datetime as dt
import json
import urllib.parse
from pathlib import Path
from typing import Any

import pytest

from reviewtrust.data.errors import CollectionStopped, FrozenArtifactError
from reviewtrust.data.tiki import (
    TZ,
    CachedApi,
    CategoryQuota,
    PoliteClient,
    Rule,
    check_robots,
    collect,
    html_to_text,
    redact,
    sanitize_review,
    write_dataset,
)

CAT = "Điện Thoại - Máy Tính Bảng"


def ts(day: str) -> int:
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(12), tzinfo=TZ).timestamp())


def make_rule(**overrides: Any) -> Rule:
    base: dict[str, Any] = dict(
        version="v9",
        categories=(CategoryQuota(1789, CAT, 2),),
        sort="top_seller",
        page_size=3,
        max_listing_pages=2,
        min_listed_review_count=5,
        min_text_reviews=2,
        reviews_since=dt.date(2024, 1, 1),
        review_pages=3,
        review_page_size=2,
        review_sort="id|desc",
        max_reviews_per_product=3,
        min_seconds_between_requests=1.1,
        timeout_seconds=5,
        max_requests=60,
        retries=2,
        user_agent="VietTrust-test/0",
        api="https://tiki.example/api",
        model_category="Điện Thoai - Máy Tính",
        exclude_versions=("v1",),
        max_total_products=20,
        max_total_reviews=300,
        sha256="abc",
    )
    base.update(overrides)
    return Rule(**base)


class FakeTiki:
    """Minimal Tiki API: robots, listings, products and review pages; can inject failures."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.inject: dict[str, list[int]] = {}
        self.robots = "User-agent: *\nDisallow: /customer/review\nDisallow: /api/v2/reviews/writable\n"
        self.items = [
            {"id": 1, "name": "Điện thoại A", "review_count": 9},
            {"id": 2, "name": "Điện thoại B", "review_count": 2},  # too few reviews listed
            {"id": 3, "name": "Máy tính bảng C", "review_count": 7, "advertisement": {"x": 1}},
            {"id": 4, "name": "Điện thoại  a ", "review_count": 9},  # same normalized name as 1
            {"id": 5, "name": "Điện thoại E", "review_count": 8},
            {"id": 6, "name": "Điện thoại F", "review_count": 8},
        ]
        who = {"created_by": {"name": "Người mua", "id": 77}, "customer_id": 77, "images": ["u"], "id": 0}
        self.reviews = {
            1: [
                {"content": "Pin trâu, gọi 0912 345 678", "rating": 5, "created_at": ts("2026-05-01"), **who},
                {"content": "", "rating": 5, "created_at": ts("2026-04-01"), **who},
                {"content": "Máy mượt", "rating": 4, "created_at": ts("2025-03-01"), **who},
                {"content": "Loa nhỏ", "rating": 3, "created_at": ts("2023-06-01"), **who},
            ],
            5: [{"content": "Ổn", "rating": 5, "created_at": ts("2023-01-01"), **who}],
            6: [
                {"content": "Màn đẹp", "rating": 5, "created_at": ts("2025-01-02"), **who},
                {"content": "Camera tốt", "rating": 5, "created_at": ts("2024-12-01"), **who},
            ],
        }

    def page_of(self, pid: int, page: int, size: int) -> dict[str, Any]:
        rows = self.reviews.get(pid, [])
        last = max(1, -(-len(rows) // size))
        return {"data": rows[(page - 1) * size : page * size], "paging": {"last_page": last}}

    def __call__(self, url: str, headers: dict[str, str], timeout: float) -> tuple[int, bytes]:
        assert headers["User-Agent"] == "VietTrust-test/0" and "Cookie" not in headers
        parsed = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(parsed.query))
        self.calls.append(parsed.path)
        queue = self.inject.get(parsed.path)
        if queue:
            return queue.pop(0), b""
        if parsed.path == "/robots.txt":
            return 200, self.robots.encode()
        if parsed.path.endswith("/blocks/listings"):
            page, size = int(q["page"]), int(q["limit"])
            body = {"data": self.items[(page - 1) * size : page * size], "paging": {"last_page": 2}}
        elif "/v2/products/" in parsed.path:
            pid = int(parsed.path.rsplit("/", 1)[1])
            body = {
                "id": pid,
                "name": f"SP {pid}",
                "url_path": f"sp-p{pid}.html",
                "breadcrumbs": [{"name": CAT}],
                "description": "<p>Pin&nbsp;<b>5000</b> mAh</p><ul><li>Màn 6,5&quot;</li></ul>",
            }
        elif parsed.path.endswith("/v2/reviews"):
            body = self.page_of(int(q["product_id"]), int(q["page"]), int(q["limit"]))
        else:
            return 404, b""
        return 200, json.dumps(body).encode()


class Clock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    def __call__(self) -> float:
        return self.now


def run(
    tmp_path: Path,
    fake: FakeTiki,
    rule: Rule | None = None,
    exclude: tuple[set[int], set[str]] = (set(), set()),
):
    rule = rule or make_rule()
    clock = Clock()
    client = PoliteClient(rule, fake, clock.sleep, clock)
    api = CachedApi(client, tmp_path / "raw")
    robots = check_robots(client, rule)
    return collect(api, rule, *exclude), client, api, clock, robots


def test_sanitizer_drops_identity_and_redacts() -> None:
    kept = sanitize_review(
        {
            "content": " Tốt, mail a.b@gmail.com ",
            "rating": 4,
            "created_at": 2,
            "created_by": {"name": "x"},
            "customer_id": 1,
            "id": 9,
        }
    )
    assert kept == {"content": "Tốt, mail <EMAIL>", "rating": 4, "created_at": 2}
    assert sanitize_review({"content": "  ", "rating": 5, "created_at": 1}) is None
    assert redact("Giá 10.000.000đ, pin 5000mAh")[0] == "Giá 10.000.000đ, pin 5000mAh"
    assert html_to_text("<p>Pin&nbsp;<b>5000</b> mAh</p>") == "Pin 5000 mAh"


def test_collect_applies_rule(tmp_path: Path) -> None:
    fake = FakeTiki()
    result, client, _, clock, robots = run(tmp_path, fake)
    assert [p["product_id"] for p in result.products] == [1, 6]  # 2 too few, 3 sponsored, 4 repeat, 5 too old
    assert [r["text"] for r in result.reviews if r["product_index"] == 0] == [
        "Pin trâu, gọi <PHONE>",
        "Máy mượt",
    ]
    assert all(set(r) == {"live_id", "product_index", "text", "rating", "date"} for r in result.reviews)
    assert (
        result.reviews[0]["live_id"] == "live-v9:00:00"
        and result.products[0]["description"] == 'Pin 5000 mAh\nMàn 6,5"'
    )
    stats = result.per_category[0]
    assert stats["selected"] == 2 and stats["skipped_advertisement"] == 1 and stats["skipped_duplicate"] == 1
    assert stats["skipped_fewer_than_min_reviews_listed"] == 1
    assert stats["skipped_fewer_than_min_recent_text_reviews"] == 1
    assert result.order_inversions == 0 and len(robots) == 64
    assert all(s >= 1.1 - 1e-9 for s in clock.sleeps)  # every gap respects the minimum delay
    assert client.sent == len(fake.calls)


def test_resume_sends_no_data_request_twice(tmp_path: Path) -> None:
    fake = FakeTiki()
    first, _, first_api, _, _ = run(tmp_path, fake)
    data_calls = [c for c in fake.calls if c != "/robots.txt"]
    fake.calls.clear()
    second, _, api, _, _ = run(tmp_path, fake)
    # every API call of the first run (sent or already cached) is now served from disk
    assert fake.calls == ["/robots.txt"] and api.cache_hits == len(data_calls) + first_api.cache_hits
    assert second.reviews == first.reviews and second.products == first.products


def test_excluded_products_of_earlier_versions(tmp_path: Path) -> None:
    result, *_ = run(tmp_path, FakeTiki(), exclude=({1}, {"điện thoại f"}))
    assert [p["product_id"] for p in result.products] == []
    # id 1 (excluded ID) and id 6 (excluded name); id 4 only repeats id 1's name, which was not excluded
    assert result.per_category[0]["skipped_in_earlier_version"] == 2


@pytest.mark.parametrize("status", [403, 429])
def test_refusal_stops_without_retry(tmp_path: Path, status: int) -> None:
    fake = FakeTiki()
    fake.inject["/api/personalish/v1/blocks/listings"] = [status]
    with pytest.raises(CollectionStopped, match=str(status)):
        run(tmp_path, fake)
    assert fake.calls.count("/api/personalish/v1/blocks/listings") == 1


def test_transient_errors_are_retried_then_stop(tmp_path: Path) -> None:
    fake = FakeTiki()
    fake.inject["/api/personalish/v1/blocks/listings"] = [500, 502]
    result, client, *_ = run(tmp_path, fake)
    assert client.retried == 2 and len(result.products) == 2
    fake2 = FakeTiki()
    fake2.inject["/api/personalish/v1/blocks/listings"] = [500, 500, 500]
    with pytest.raises(CollectionStopped, match="transient"):
        run(tmp_path / "b", fake2)


def test_budget_and_robots(tmp_path: Path) -> None:
    with pytest.raises(CollectionStopped, match="budget"):
        run(tmp_path, FakeTiki(), make_rule(max_requests=4))
    fake = FakeTiki()
    fake.robots = "User-agent: *\nDisallow: /api/v2/reviews\n"
    with pytest.raises(CollectionStopped, match="robots"):
        run(tmp_path / "b", fake)


def test_cross_page_duplicates_and_inversions(tmp_path: Path) -> None:
    fake = FakeTiki()
    row = {"content": "Pin ổn", "rating": 5, "created_at": ts("2026-01-01")}
    fake.reviews[1] = [
        row,
        {"content": "Đẹp", "rating": 5, "created_at": ts("2026-02-01")},
        dict(row),
        {"content": "Mượt", "rating": 4, "created_at": ts("2025-12-01")},
    ]
    result, *_ = run(tmp_path, fake, make_rule(max_reviews_per_product=10))
    assert result.cross_page_duplicates == 1 and result.order_inversions == 1


def test_category_name_check(tmp_path: Path) -> None:
    with pytest.raises(CollectionStopped, match="rule says"):
        run(tmp_path, FakeTiki(), make_rule(categories=(CategoryQuota(1789, "Laptop", 1),)))


def test_dataset_is_frozen(tmp_path: Path) -> None:
    result, *_ = run(tmp_path, FakeTiki())
    rule = make_rule()
    path, digest = write_dataset(tmp_path / "out", rule, result, "2026-10-24")
    assert write_dataset(tmp_path / "out", rule, result, "2026-10-24")[1] == digest  # identical rerun: no-op
    result.reviews.pop()
    with pytest.raises(FrozenArtifactError):
        write_dataset(tmp_path / "out", rule, result, "2026-10-24")
    assert path.exists()


def test_rule_file_parses(root: Path) -> None:
    rule = Rule.from_yaml(root / "configs" / "live" / "live_v2.yaml")
    assert rule.version == "v2" and sum(c.quota for c in rule.categories) == 4 and len(rule.sha256) == 64
    assert rule.reviews_since == dt.date(2024, 1, 1) and rule.min_seconds_between_requests >= 1.0
