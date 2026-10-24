"""Annotation validation, UTF-16 offsets and agreement on team-written sentences (guideline §9 style)."""

from __future__ import annotations

import pytest

from reviewtrust.data.annotations import (
    AspectRecord,
    aspect_agreement,
    codepoint_to_utf16,
    cohen_kappa,
    label_studio_span,
    pair_micro_f1,
    utf16_to_codepoint,
    validate_aspect_record,
    validate_match_record,
    validate_product_type_record,
    validate_spam_record,
)
from reviewtrust.data.errors import AnnotationError

TEXT = "Pin 😍 trâu, loa nhỏ"


def test_emoji_offsets_round_trip() -> None:
    start_cp = TEXT.index("trâu")
    start_u16 = codepoint_to_utf16(TEXT, start_cp)
    assert start_u16 == start_cp + 1  # the emoji is two UTF-16 units
    assert utf16_to_codepoint(TEXT, start_u16) == start_cp
    assert label_studio_span(TEXT, start_u16, start_u16 + 4, "trâu") == (start_cp, start_cp + 4)


def test_offset_errors() -> None:
    inside_emoji = TEXT.index("😍") + 1
    with pytest.raises(AnnotationError, match="surrogate"):
        utf16_to_codepoint(TEXT, inside_emoji)
    with pytest.raises(AnnotationError, match="reproduce"):
        label_studio_span(TEXT, 0, 3, "Pim")
    with pytest.raises(AnnotationError, match="beyond"):
        utf16_to_codepoint(TEXT, 999)


def test_nfd_text_keeps_raw_offsets() -> None:
    nfd = "Pin trâu"
    start = nfd.index("tra")
    assert label_studio_span(nfd, start, start + 5, "trâu") == (start, start + 5)


def _aspect(pairs: list[dict], row_id: str = "train:1", **kw: object) -> dict:
    return {
        "row_id": row_id,
        "annotator": "SV1",
        "guideline_version": "3.3.0",
        "pairs": pairs,
        "note": "",
    } | kw


def test_valid_aspect_record_with_two_polarities() -> None:
    text = "Pin lúc đầu trâu, giờ tụt nhanh"
    rec = validate_aspect_record(
        _aspect(
            [
                {"pair": "BATTERY#POSITIVE", "spans": [[0, 16]]},
                {"pair": "BATTERY#NEGATIVE", "spans": [[22, 31]]},
            ]
        ),
        text,
    )
    assert rec.aspects == {"BATTERY"} and len(rec.pair_set) == 2 and rec.warnings == ()


@pytest.mark.parametrize(
    ("pairs", "message"),
    [
        ([{"pair": "BATTERY#GOOD", "spans": [[0, 3]]}], "unknown pair"),
        ([{"pair": "PRICE#NEUTRAL", "spans": [[0, 99]]}], "outside"),
        ([{"pair": "PRICE#NEUTRAL", "spans": []}], "no span"),
        (
            [{"pair": "PRICE#NEUTRAL", "spans": [[0, 3]]}, {"pair": "PRICE#NEUTRAL", "spans": [[0, 3]]}],
            "twice",
        ),
    ],
)
def test_invalid_aspect_records(pairs: list[dict], message: str) -> None:
    with pytest.raises(AnnotationError, match=message):
        validate_aspect_record(_aspect(pairs), "Giá tầm trung")


def test_record_schema_and_version() -> None:
    with pytest.raises(AnnotationError, match="unknown"):
        validate_aspect_record(_aspect([], text="leak"), "ok")  # review text must never be stored
    with pytest.raises(AnnotationError, match="guideline_version"):
        validate_aspect_record(_aspect([], guideline_version="3.2.1"), "ok")


def test_span_style_warning() -> None:
    rec = validate_aspect_record(_aspect([{"pair": "DESIGN#POSITIVE", "spans": [[0, 7]]}]), "Đeo êm, nhẹ")
    assert rec.warnings  # span ends with a comma


def test_other_record_types() -> None:
    match = {
        "item_id": 3,
        "row_id": "train:5",
        "pairing": "swap",
        "annotator": "SV2",
        "guideline_version": "3.3.0",
        "match": "MISMATCH",
        "note": "",
    }
    assert validate_match_record(match)["match"] == "MISMATCH"
    with pytest.raises(AnnotationError):
        validate_match_record(match | {"match": "SPAM-3"})
    assert validate_product_type_record({"product_index": 0, "type": "tai nghe, loa"})
    with pytest.raises(AnnotationError):
        validate_product_type_record({"product_index": 40, "type": "tai nghe, loa"})
    spam = {
        "item_id": 1,
        "annotator": "SV1",
        "guideline_version": "3.3.0",
        "spam_label": "SPAM-2",
        "note": "",
    }
    assert validate_spam_record(spam)
    with pytest.raises(AnnotationError):
        validate_spam_record(spam | {"spam_label": "SPAM"})


def test_cohen_kappa_textbook_and_degenerate() -> None:
    a = ["y"] * 20 + ["n"] * 30
    b = ["y"] * 15 + ["n"] * 5 + ["y"] * 10 + ["n"] * 20
    assert cohen_kappa(a, b) == pytest.approx((0.7 - 0.5) / 0.5)
    assert cohen_kappa(["n"] * 5, ["n"] * 5) is None


def _rec(row_id: str, pairs: set[str]) -> AspectRecord:
    return AspectRecord(row_id, "x", {p: ((0, 1),) for p in pairs}, ())


def test_aspect_agreement_and_polarity_sets() -> None:
    first = {
        "1": _rec("1", {"BATTERY#POSITIVE"}),
        "2": _rec("2", {"BATTERY#POSITIVE", "BATTERY#NEGATIVE"}),
        "3": _rec("3", set()),
    }
    second = {
        "1": _rec("1", {"BATTERY#POSITIVE"}),
        "2": _rec("2", {"BATTERY#NEGATIVE"}),
        "3": _rec("3", set()),
    }
    out = aspect_agreement(first, second, min_positives=1)
    battery = out["aspect_presence"]["BATTERY"]
    assert battery["kappa"] == pytest.approx(1.0) and battery["polarity_set_exact_match"] == 0.5
    assert out["aspect_presence"]["CAMERA"]["kappa"] is None
    assert out["pairs"]["SCREEN#POSITIVE"]["reason"] == "fewer than 1 positives"
    with pytest.raises(AnnotationError):
        aspect_agreement(first, {"1": second["1"]})


def test_pair_micro_f1() -> None:
    gold = {"a": {"BATTERY#POSITIVE", "PRICE#NEGATIVE"}, "b": set()}
    pred = {"a": {"BATTERY#POSITIVE"}, "b": {"GENERAL#POSITIVE"}}
    out = pair_micro_f1(gold, pred)
    assert (out["tp"], out["fp"], out["fn"]) == (1, 1, 1) and out["f1"] == pytest.approx(0.5)
