"""Synthetic tests of blind tasks, exact offsets, gates and write-once imports."""

import copy
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

from reviewtrust.constants import PAIRS
from reviewtrust.data.annotation_io import (
    AnnotationItem,
    export_bundle,
    import_annotations,
    label_config,
    load_annotation_config,
    private_path,
    require_gate,
    smoke_items,
    to_tasks,
)
from reviewtrust.data.annotations import checked_span, utf16_to_codepoint
from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.data.storage import write_once

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def config():
    return load_annotation_config(REPO / "configs/annotation.yaml")


def annotate(task, spans, *, offset_unit="utf16"):
    result = copy.deepcopy(task)
    text = task["data"]["review"]
    results = []
    for selected, tag in spans:
        left = text.index(selected)
        right = left + len(selected)
        start = left if offset_unit == "codepoint" else len(text[:left].encode("utf-16-le")) // 2
        end = right if offset_unit == "codepoint" else len(text[:right].encode("utf-16-le")) // 2
        results.append(
            {
                "from_name": "pairs",
                "to_name": "text",
                "type": "labels",
                "value": {"start": start, "end": end, "text": selected, "labels": [tag]},
            }
        )
    result["annotations"] = [{"result": results, "was_cancelled": False}]
    return result


def test_surrogate_and_exact_raw_offsets():
    assert checked_span("Pin 😍 trâu", 7, 11, "trâu") == (6, 10)
    with pytest.raises(SchemaError, match="surrogate"):
        utf16_to_codepoint("😍", 1)
    with pytest.raises(SchemaError):
        checked_span("Ma\u0300n", 0, 4, "Màn")


def test_offset_unit_is_explicit_and_never_falls_back():
    assert checked_span("Pin 😍 trâu", 6, 10, "trâu", offset_unit="codepoint") == (6, 10)
    with pytest.raises(SchemaError):
        checked_span("Pin 😍 trâu", 6, 10, "trâu")
    with pytest.raises(SchemaError):
        checked_span("Pin 😍 trâu", 7, 11, "trâu", offset_unit="codepoint")
    with pytest.raises(SchemaError):
        checked_span("Ma\u0300n", 0, 4, "Màn", offset_unit="codepoint")
    for start, end in ((True, 4), (-1, 2), (0, 99), (0, 1.5)):
        with pytest.raises(SchemaError):
            checked_span("abc", start, end, "a", offset_unit="codepoint")
    with pytest.raises(SchemaError):
        checked_span("abc", 0, 1, "a", offset_unit="auto")


@pytest.mark.parametrize("offset", [-1, True, 1.5, None, 99])
def test_invalid_offsets(offset):
    with pytest.raises(SchemaError):
        utf16_to_codepoint("😍", offset)


def test_interface_escapes_ampersand_and_has_thirty_pairs():
    root = ElementTree.fromstring(label_config("aspect"))
    assert [node.attrib["value"] for node in root.iter("Label")] == list(PAIRS)
    for task in ("match", "type", "spam"):
        ElementTree.fromstring(label_config(task))


def test_no_gold_or_pairing_in_tasks():
    items = [
        AnnotationItem(
            "Câu tự viết",
            "Tên tự viết",
            "Khác",
            {"row_id": "synthetic:1", "pairing": "swap", "spam_label": 3},
        )
    ]
    task = to_tasks(items)[0]
    assert set(task) == {"data"}
    assert set(task["data"]) == {"item_id", "review", "product_name", "category"}
    assert "pairing" not in label_config("match")
    assert "spam_label" not in repr(items)
    assert "Câu tự viết" not in repr(items)


@pytest.mark.parametrize(
    "task,subset,tag",
    [
        ("aspect", "test", "insight-freeze"),
        ("match", "test", "insight-freeze"),
        ("type", "test", "insight-freeze"),
        ("spam", "live", "design-freeze"),
    ],
)
def test_locked_subsets(task, subset, tag):
    with pytest.raises(SchemaError, match=tag):
        require_gate(task, subset, lambda _: False)
    require_gate(task, subset, lambda candidate: candidate == tag)


@pytest.mark.parametrize("task,subset", [("match", "calib"), ("type", "live"), ("spam", "test")])
def test_invalid_subset_combinations(task, subset):
    with pytest.raises(SchemaError):
        require_gate(task, subset, lambda _: True)


@pytest.mark.parametrize("offset_unit", ["utf16", "codepoint"])
def test_roundtrip_preserves_emoji_nfd_and_multiple_pairs(config, tmp_path, offset_unit):
    output = tmp_path / "bundle"
    items = smoke_items()
    export_bundle(items, "aspect", "calib", "SV2", output, config)
    tasks = json.loads((output / "tasks.json").read_text(encoding="utf-8"))
    sidecar = json.loads((output / "items.json").read_text(encoding="utf-8"))
    selections = [
        [("trâu", "BATTERY#POSITIVE")],
        [(items[1].text, "SCREEN#POSITIVE")],
        [("Pin bền", "BATTERY#POSITIVE"), ("giá cao", "PRICE#NEGATIVE")],
        [("không nóng", "PERFORMANCE#POSITIVE")],
        [],
    ]
    exported = [
        annotate(task, spans, offset_unit=offset_unit) for task, spans in zip(tasks, selections, strict=True)
    ]
    # Label Studio server IDs are unrelated to the opaque ID inside task data.
    for index, task in enumerate(exported):
        task["id"] = 8000 + index
    records = import_annotations(exported[::-1], tasks, sidecar, config, offset_unit=offset_unit)
    assert len(records) == 5
    assert records[0]["pairs"][0]["spans"] == [[6, 10]]
    assert len(records[2]["pairs"]) == 2
    assert records[4]["pairs"] == []
    assert records[1]["pairs"][0]["spans"] == [[0, len(items[1].text)]]
    assert all("text" not in record and "review" not in record for record in records)
    with pytest.raises(FrozenArtifactError):
        export_bundle(items, "aspect", "calib", "SV2", output, config)


@pytest.mark.parametrize(
    "defect", ["text", "duplicate", "missing", "offset", "cancelled", "multiple", "config"]
)
def test_import_rejects_tampering_before_any_write(defect, config, tmp_path):
    output = tmp_path / "bundle"
    export_bundle([smoke_items()[0]], "aspect", "calib", "SV2", output, config)
    tasks = json.loads((output / "tasks.json").read_text(encoding="utf-8"))
    sidecar = json.loads((output / "items.json").read_text(encoding="utf-8"))
    exported = [annotate(tasks[0], [("trâu", "BATTERY#POSITIVE")])]
    if defect == "text":
        exported[0]["data"]["review"] += " sửa"
    elif defect == "duplicate":
        exported *= 2
    elif defect == "missing":
        exported = []
    elif defect == "offset":
        exported[0]["annotations"][0]["result"][0]["value"]["start"] = 5
    elif defect == "cancelled":
        exported[0]["annotations"][0]["was_cancelled"] = True
    elif defect == "multiple":
        exported[0]["annotations"] *= 2
    else:
        config = copy.deepcopy(config)
        config["match"]["shuffle_seed"] += 1
    with pytest.raises(SchemaError):
        import_annotations(exported, tasks, sidecar, config)


@pytest.mark.parametrize(
    "task,value,identity",
    [
        ("match", "MISMATCH", {"row_id": "synthetic:1", "pairing": "swap"}),
        ("type", "tai nghe, loa", {"product_index": 4}),
        ("spam", "2", {"row_id": "synthetic:1"}),
    ],
)
def test_choice_roundtrips(task, value, identity, config, tmp_path):
    output = tmp_path / "bundle"
    export_bundle([AnnotationItem("Câu tự viết", identity=identity)], task, "dev", "SV1", output, config)
    tasks = json.loads((output / "tasks.json").read_text(encoding="utf-8"))
    sidecar = json.loads((output / "items.json").read_text(encoding="utf-8"))
    exported = copy.deepcopy(tasks)
    exported[0]["annotations"] = [
        {"result": [{"from_name": task, "to_name": "text", "type": "choices", "value": {"choices": [value]}}]}
    ]
    records = import_annotations(exported, tasks, sidecar, config)
    assert len(records) == 1
    assert records[0]["annotator"] == "SV1"


def test_notes_are_preserved_and_duplicate_notes_rejected(config, tmp_path):
    bundle = tmp_path / "bundle"
    export_bundle([smoke_items()[0]], "aspect", "calib", "SV2", bundle, config)
    tasks = json.loads((bundle / "tasks.json").read_text(encoding="utf-8"))
    sidecar = json.loads((bundle / "items.json").read_text(encoding="utf-8"))
    exported = [annotate(tasks[0], [])]
    note = {
        "from_name": "note",
        "to_name": "text",
        "type": "textarea",
        "value": {"text": ["Cần thảo luận cách chọn span."]},
    }
    exported[0]["annotations"][0]["result"].append(note)
    assert import_annotations(exported, tasks, sidecar, config)[0]["note"] == note["value"]["text"][0]
    exported[0]["annotations"][0]["result"].append(copy.deepcopy(note))
    with pytest.raises(SchemaError):
        import_annotations(exported, tasks, sidecar, config)


def test_storage_and_private_paths(tmp_path):
    destination = private_path(tmp_path, tmp_path / "labels.jsonl")
    write_once(destination, b"synthetic\n")
    with pytest.raises(FrozenArtifactError):
        write_once(destination, b"replacement\n")
    assert destination.read_bytes() == b"synthetic\n"
    with pytest.raises(SchemaError):
        private_path(tmp_path, tmp_path / ".." / "public.json")


def test_cli_refuses_locked_exports_without_reading_data(tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(REPO / "scripts/annotation_export.py"),
            "--task",
            "aspect",
            "--subset",
            "test",
            "--annotator",
            "SV2",
            "--data",
            str(tmp_path / "absent"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "SchemaError" in result.stderr
    assert not (tmp_path / "absent").exists()
