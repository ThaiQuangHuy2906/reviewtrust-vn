"""Shopee-Extra pool pipeline on a fake source (team-written strings; no network, no private data)."""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

from reviewtrust.data.access import AccessStopped
from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.data.extra_pool import (
    CollectionPlan,
    PoolStore,
    ProductInfo,
    ProductRef,
    ReviewPage,
    SourceReview,
    collect_pool,
    csv_safe,
    description_text_v1,
    overlap_audit,
    pool_facts,
    pool_records,
    sanitize_review_text,
    select_annotation_batch,
    stable_record_id,
    to_csv,
)
from reviewtrust.data.shopee import shopee_source

ROOT = Path(__file__).resolve().parents[1]
TZ = dt.timezone(dt.timedelta(hours=7))


def ts(day: str) -> int:
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(12), tzinfo=TZ).timestamp())


# ----------------------------------------------------------------------------------------------- transforms
@pytest.mark.parametrize(
    ("raw", "fmt", "text", "flags"),
    [
        ("<p>Pin&nbsp;<b>5000</b> mAh &agrave; ok</p>", "html", "Pin 5000 mAh à ok", ()),
        (
            "<p>Th&amp;ocirc;ng tin s&amp;#7843;n ph&amp;#7849;m</p>",
            "html",
            "Thông tin sản phẩm",
            ("double_encoded_entities_decoded",),
        ),
        (
            "Giá &lt; 2 triệu &amp; bảo hành 12 tháng",
            "text",
            "Giá < 2 triệu & bảo hành 12 tháng",
            ("entities_in_plain_text_decoded",),
        ),
        ("Mô tả ngắn", "text", "Mô tả ngắn", ()),
    ],
)
def test_description_view(raw: str, fmt: str, text: str, flags: tuple[str, ...]) -> None:
    assert description_text_v1(raw, fmt) == (text, flags)


def test_description_view_bounded_decoding_and_missing() -> None:
    text, flags = description_text_v1("&amp;amp;agrave;", "html")
    assert text == "&agrave;" and flags == ("double_encoded_entities_decoded", "entities_remain")
    assert description_text_v1(None, None) == (None, ("description_missing",))
    assert description_text_v1("  ", "html") == (None, ("description_missing",))
    assert description_text_v1("<br><p></p>", "html") == (None, ("description_empty_after_conversion",))
    with pytest.raises(SchemaError):
        description_text_v1("x", "markdown")


def test_sanitizer_keeps_specs_and_masks_contacts() -> None:
    kept = "Giá 10.000.000đ, pin 5000mAh, 128GB, cáp 1.2m, mã SM-A546, mua 12/2025, ko đc 😍😍 kh0ng?"
    assert sanitize_review_text(kept) == (kept, {})
    text, counts = sanitize_review_text(" gọi 0912 345 678, mail a.b@gmail.com, xem https://x.vn/a ")
    assert text == "gọi <PHONE>, mail <EMAIL>, xem <URL>" and counts == {"phone": 1, "email": 1, "url": 1}
    assert sanitize_review_text("   ") == (None, {})


def test_stable_ids() -> None:
    a = SourceReview("Tốt", 5, ts("2026-01-01"), "r1")
    b = SourceReview("Tốt", 5, ts("2026-01-01"), "r2")
    assert stable_record_id("s", "p", a, "Tốt")[1] == "source_review_id"
    assert stable_record_id("s", "p", a, "Tốt")[0] != stable_record_id("s", "p", b, "Tốt")[0]
    c = SourceReview("Tốt", 5, ts("2026-01-01"))
    d = SourceReview("Tốt", 5, ts("2026-01-02"))
    assert stable_record_id("s", "p", c, "Tốt") == stable_record_id("s", "p", c, "Tốt")
    assert stable_record_id("s", "p", c, "Tốt")[0] != stable_record_id("s", "p", d, "Tốt")[0]


# ----------------------------------------------------------------------------------------------- fake source
def ref(pid: str, name: str, shop: str = "s1", sponsored: bool = False, rank: int = 1) -> ProductRef:
    return ProductRef(
        "fake", pid, f"https://fake.test/i.{pid}", name, shop, sponsored, rank, f"kw:{name[:2]}"
    )


class FakeSource:
    name = "fake"

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.listings = {
            ("dt", 1): [
                ref("1", "Điện thoại A"),
                ref("2", "Điện thoại Q", sponsored=True),
                ref("3", "Điện thoại B"),
            ],
            ("dt", 2): [ref("4", "Điện thoại C", shop="s2")],
            ("pk", 1): [ref("5", "Ốp lưng X", shop="s3"), ref("6", "Ốp lưng Y", shop="s3")],
        }
        self.info = {
            "1": ProductInfo("Điện thoại A", ("Điện thoại",), "<p>Pin &agrave;</p>", "html"),
            "3": ProductInfo("Điện thoại B"),
            "4": ProductInfo("Điện thoại C", (), "Mô tả", "text"),
            "5": ProductInfo("Ốp lưng X"),
        }
        rv = SourceReview
        self.pages: dict[tuple[str, str, str | None], ReviewPage] = {
            ("1", "newest", None): ReviewPage(
                (
                    rv("Pin trâu", 5, ts("2026-05-03"), "a1"),
                    rv("Máy mượt", 4, ts("2026-05-02"), "a2"),
                    rv("Giao nhanh", 5, ts("2026-05-01"), "a3"),
                ),
                "t2",
            ),
            ("1", "newest", "t2"): ReviewPage(
                (
                    rv("Giao nhanh", 5, ts("2026-05-01"), "a3"),
                    rv("Loa nhỏ", 2, ts("2026-04-01"), "a4"),
                    rv("ok", 5, ts("2026-03-01"), "a5"),
                    rv("  ", 5, ts("2026-02-01"), "a6"),
                ),
                None,
            ),
            ("1", "low_rating", None): ReviewPage(
                (
                    rv("Loa nhỏ", 2, ts("2026-04-01"), "a4"),
                    rv("Hay sập nguồn", 1, ts("2025-11-01"), "a7"),
                    rv("Đẹp", 5, ts("2025-10-01"), "a8"),
                ),
                None,
            ),
            ("3", "newest", None): ReviewPage(
                (rv("Tốt", 5, None), rv("ổn", 5, None), rv("được", 4, None)), None
            ),
            ("4", "newest", None): ReviewPage(
                tuple(rv(f"Câu {i}", 5, ts("2026-01-01") - i) for i in range(3)), "x"
            ),
            ("4", "newest", "x"): ReviewPage(
                tuple(rv(f"Câu {i}", 5, ts("2026-01-01") - i) for i in range(3, 6)), "x"
            ),
            ("4", "low_rating", None): ReviewPage((), None),
            ("5", "newest", None): ReviewPage(
                tuple(rv(f"Ốp {i}", None, ts("2026-02-01") - i) for i in range(6)), None
            ),
            ("5", "low_rating", None): ReviewPage((), None),
        }

    def discover(self, keyword: str, page: int) -> list[ProductRef]:
        self.calls.append(("discover", f"{keyword}:{page}"))
        return self.listings.get((keyword, page), [])

    def product(self, r: ProductRef) -> ProductInfo:
        self.calls.append(("product", r.product_id))
        return self.info[r.product_id]

    def reviews(self, r: ProductRef, order: str, token: str | None) -> ReviewPage:
        self.calls.append(("reviews", f"{r.product_id}:{order}:{token}"))
        return self.pages[(r.product_id, order, token)]


def plan(**kw: object) -> CollectionPlan:
    base: dict[str, object] = dict(
        dataset="Fake-Extra",
        version="v1",
        quotas={"phones_tablets": 2, "accessories": 1},
        keywords={"phones_tablets": ("dt",), "accessories": ("pk",)},
        min_text_reviews=5,
        limit_a=40,
        limit_b=15,
        max_unique_per_product=55,
    )
    base.update(kw)
    return CollectionPlan(**base)  # type: ignore[arg-type]


def test_main_collection_rules(tmp_path: Path) -> None:
    store = PoolStore(tmp_path)
    stats = collect_pool(FakeSource(), plan(), store, pilot=False, collected_at="2026-10-24T15:00:00+07:00")
    docs = store.products()
    assert [d["product_key"] for d in docs] == ["fake:1", "fake:4", "fake:5"]
    assert stats.skipped["sponsored"] == 1 and stats.skipped["fewer_text_reviews_than_minimum"] == 1
    # a3 repeats across product 1's newest pages; a4 in both A and B is an A∩B overlap, not a page duplicate
    assert stats.cross_page_duplicates == 1 and stats.stalled_cursors == 1 and stats.order_inversions == 0
    first = docs[0]["records"]
    comps = sorted("+".join(r["sample_components"]) for r in first)
    assert comps == ["A", "A", "A", "A", "A+B", "B"]  # a4 in both, a7 only in B, a8 (5★) not B
    assert all(r["label_status"] == "unlabeled" for r in first)
    assert first[0]["product_description"] == "Pin à" and first[0]["context_status"] == "m5_ready"
    accessory = docs[2]["records"][0]
    assert accessory["rating"] is None and accessory["product_description"] is None
    assert accessory["context_status"] == "review_only" and accessory["description_flags"] == [
        "description_missing"
    ]
    assert len(store.skipped()) == 1


def test_resume_sends_no_request_for_finished_products(tmp_path: Path) -> None:
    store = PoolStore(tmp_path)
    collect_pool(FakeSource(), plan(), store, pilot=False)
    before = pool_records(store)
    again = FakeSource()
    collect_pool(again, plan(), store, pilot=False)
    assert again.calls == []  # every quota is already met from the checkpoints: not even a listing request
    assert pool_records(store) == before


def test_resume_after_interruption(tmp_path: Path) -> None:
    class Stopping(FakeSource):
        def product(self, r: ProductRef) -> ProductInfo:
            if r.product_id == "4":
                raise AccessStopped("captcha", "challenge page")
            return super().product(r)

    store = PoolStore(tmp_path)
    with pytest.raises(AccessStopped):
        collect_pool(Stopping(), plan(), store, pilot=False)
    second = FakeSource()
    stats = collect_pool(second, plan(), store, pilot=False)
    assert stats.resumed >= 1 and ("product", "1") not in second.calls
    assert not [c for c in second.calls if c[1].startswith("1:")]
    assert [d["product_key"] for d in store.products()] == ["fake:1", "fake:4", "fake:5"]
    ids = [r["record_id"] for r in pool_records(store)]
    assert len(ids) == len(set(ids))


def test_pilot_limits_and_no_b(tmp_path: Path) -> None:
    store = PoolStore(tmp_path)
    collect_pool(FakeSource(), plan(pilot_products=1, pilot_reviews_per_product=5), store, pilot=True)
    records = pool_records(store)
    assert len(store.products()) == 1 and len(records) == 5
    assert {tuple(r["sample_components"]) for r in records} == {("A",)}


def test_review_cap_and_checkpoint_is_frozen(tmp_path: Path) -> None:
    store = PoolStore(tmp_path)
    stats = collect_pool(FakeSource(), plan(max_reviews=7), store, pilot=False)
    assert stats.reviews_kept <= 7
    with pytest.raises(FrozenArtifactError):
        store.keep(ref("1", "Điện thoại A"), {"sequence": 0, "records": []})


def test_stop_keeps_finished_products(tmp_path: Path) -> None:
    class Stopping(FakeSource):
        def product(self, r: ProductRef) -> ProductInfo:
            if r.product_id == "4":
                raise AccessStopped("captcha", "challenge page")
            return super().product(r)

    store = PoolStore(tmp_path)
    with pytest.raises(AccessStopped):
        collect_pool(Stopping(), plan(), store, pilot=False)
    assert [d["product_key"] for d in store.products()] == ["fake:1"]


def test_overlap_audit_and_annotation_batch(tmp_path: Path) -> None:
    store = PoolStore(tmp_path)
    collect_pool(FakeSource(), plan(), store, pilot=False)
    records = pool_records(store)
    reasons, summary = overlap_audit(records, {"protected": ["Pin trâu", "Hay sập nguồn rồi"]}, ["5"])
    flagged = {rid for rid, why in reasons.items() if why}
    assert summary["by_set"]["protected"]["exact"] == 1 and summary["by_set"]["protected"]["denominator"] == 2
    assert summary["product_level_records"]["same_product_id"] == 6
    batch = select_annotation_batch(records, flagged, size=8, max_per_product=3)
    assert not set(batch) & flagged and len(batch) == len(set(batch)) <= 8
    assert batch == select_annotation_batch(records, flagged, size=8, max_per_product=3)
    per_product = {r["record_id"]: r["product_key"] for r in records}
    assert max(sum(per_product[b] == k for b in batch) for k in set(per_product.values())) <= 3


def test_csv_guard_and_facts(tmp_path: Path) -> None:
    assert (
        csv_safe("=1+1") == "'=1+1"
        and csv_safe("@x") == "'@x"
        and csv_safe("Pin tốt") == "Pin tốt"
        and csv_safe(5) == 5
    )
    data = to_csv(
        [{"review_text": "=HYPERLINK(1)", "sample_components": ["A", "B"]}],
        ["review_text", "sample_components"],
    )
    assert "'=HYPERLINK(1)" in data.decode("utf-8") and "A;B" in data.decode("utf-8")
    store = PoolStore(tmp_path)
    collect_pool(FakeSource(), plan(), store, pilot=False)
    facts = pool_facts(pool_records(store), store.skipped())
    assert (
        facts["products"] == 3
        and facts["components"]["A+B"] == 1
        and facts["label_status"] == {"unlabeled": facts["records"]}
    )
    assert facts["context_status"]["review_only"] == 6 and facts["skipped_products"] == {
        "fewer_text_reviews_than_minimum": 1
    }
    assert "review_text" not in json.dumps(facts)


def test_repo_config_and_shopee_status() -> None:
    p = CollectionPlan.from_yaml(ROOT / "configs" / "data" / "shopee_extra_v1.yaml")
    assert sum(p.quotas.values()) == 60 and p.max_products == 100 and p.max_reviews == 5000
    assert (p.pilot_products, p.pilot_reviews_per_product) == (5, 20)
    with pytest.raises(AccessStopped):
        shopee_source()


def test_cli_collect_stops_before_any_request(tmp_path: Path) -> None:
    out = subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-I",
            str(ROOT / "scripts" / "shopee_extra.py"),
            "collect",
            str(ROOT / "configs" / "data" / "shopee_extra_v1.yaml"),
            str(tmp_path),
            "pilot",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert out.returncode == 3 and '"status": "stopped"' in out.stdout
    assert not (tmp_path / "external").exists()
