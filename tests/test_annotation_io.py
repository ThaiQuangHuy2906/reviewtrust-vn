"""Label Studio round trip on team-written items: tasks show only allowed fields, import restores records."""

from __future__ import annotations

import pytest

from reviewtrust.constants import EVAL_CATEGORY
from reviewtrust.data.annotation_io import (
    Item,
    calibration_indices,
    import_aspect,
    import_match,
    import_spam,
    import_type,
    label_config,
    spam_pass_items,
    to_tasks,
)
from reviewtrust.data.annotations import codepoint_to_utf16
from reviewtrust.data.errors import AnnotationError


def test_calibration_sample_is_fixed() -> None:
    first = calibration_indices(7785)
    assert first == calibration_indices(7785) and len(set(first)) == 50 and max(first) < 7785


def test_tasks_hide_sources() -> None:
    items = [Item({"row_id": "train:9", "pairing": "swap"}, "Pin trâu", "Tai nghe X", "Điện Tử")]
    tasks, key = to_tasks(items)
    assert tasks == [
        {
            "data": {
                "item_id": "item-0001",
                "text": "Pin trâu",
                "product_name": "Tai nghe X",
                "category": "Điện Tử",
            }
        }
    ]
    assert key == {"item-0001": {"row_id": "train:9", "pairing": "swap"}}


def test_spam_pass_presentation_is_uniform() -> None:
    live = [Item({"live_id": "live:00:00"}, "Tốt", "SP A", "Thiết Bị Số")]
    anchor = [Item({"row_id": "train:1"}, "Gọi 0912345678 nhé", "SP B", "Điện Thoai - Máy Tính")]
    mixed = spam_pass_items(live, anchor)
    assert {i.category for i in mixed} == {EVAL_CATEGORY}
    assert any(i.text == "Gọi <PHONE> nhé" for i in mixed)


def test_label_configs() -> None:
    assert label_config("aspect").count("<Label ") == 30
    assert 'value="MISMATCH"' in label_config("match") and 'value="SPAM-1"' in label_config("spam")
    with pytest.raises(ValueError):
        label_config("other")


def _ls_task(item_id: str, text: str, results: list[dict]) -> dict:
    return {"data": {"item_id": item_id, "text": text}, "annotations": [{"result": results}]}


def test_aspect_import_converts_utf16_offsets() -> None:
    text = "Pin 😍 trâu, loa nhỏ"
    start = codepoint_to_utf16(text, text.index("trâu"))
    loa = codepoint_to_utf16(text, text.index("loa nhỏ"))
    export = [
        _ls_task(
            "item-0001",
            text,
            [
                {
                    "type": "labels",
                    "value": {
                        "start": start,
                        "end": start + 4,
                        "text": "trâu",
                        "labels": ["BATTERY#POSITIVE"],
                    },
                },
                {
                    "type": "labels",
                    "value": {
                        "start": loa,
                        "end": loa + 7,
                        "text": "loa nhỏ",
                        "labels": ["FEATURES#NEGATIVE"],
                    },
                },
                {"type": "textarea", "value": {"text": ["ổn"]}},
            ],
        )
    ]
    records = import_aspect(export, {"item-0001": {"row_id": "train:3"}}, {"train:3": text}, "SV1")
    assert records[0]["pairs"] == [
        {"pair": "BATTERY#POSITIVE", "spans": [[6, 10]]},
        {"pair": "FEATURES#NEGATIVE", "spans": [[12, 19]]},
    ]
    assert "text" not in records[0] and records[0]["note"] == "ổn"


def test_aspect_import_rejects_changed_text_and_double_annotation() -> None:
    export = [_ls_task("item-0001", "khác", [])]
    with pytest.raises(AnnotationError, match="differs"):
        import_aspect(export, {"item-0001": {"row_id": "train:3"}}, {"train:3": "gốc"}, "SV1")
    twice = [
        {"data": {"item_id": "item-0001", "text": "gốc"}, "annotations": [{"result": []}, {"result": []}]}
    ]
    with pytest.raises(AnnotationError, match="exactly one"):
        import_aspect(twice, {"item-0001": {"row_id": "train:3"}}, {"train:3": "gốc"}, "SV1")


def test_choice_imports() -> None:
    choice = [{"type": "choices", "value": {"choices": ["MISMATCH"]}}]
    key = {"item-0001": {"row_id": "train:3", "pairing": "swap", "product_index": 4}}
    match = import_match([_ls_task("item-0001", "x", choice)], key, "SV2")
    assert match[0]["pairing"] == "swap" and match[0]["match"] == "MISMATCH"
    kind = [{"type": "choices", "value": {"choices": ["chuột, bàn phím"]}}]
    assert import_type([_ls_task("item-0001", "x", kind)], key) == [
        {"product_index": 4, "type": "chuột, bàn phím"}
    ]
    spam = import_spam(
        [_ls_task("item-0002", "x", [{"type": "choices", "value": {"choices": ["SPAM-3"]}}])], "SV1"
    )
    assert spam[0] == {
        "item_id": "item-0002",
        "annotator": "SV1",
        "guideline_version": "3.3.0",
        "spam_label": "SPAM-3",
        "note": "",
    }
    with pytest.raises(AnnotationError, match="one choice"):
        import_spam([_ls_task("item-0003", "x", [])], "SV1")


def test_annotation_seconds() -> None:
    from reviewtrust.data.annotation_io import annotation_seconds

    export = [{"annotations": [{"lead_time": t}]} for t in (30.0, 40.0, 50.0)] + [{"annotations": []}]
    out = annotation_seconds(export)
    assert out["items_timed"] == 3 and out["median"] == 40.0
    assert annotation_seconds([]) == {"items_timed": 0}
