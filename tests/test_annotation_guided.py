"""Guided span selection preserves canonical pairs and rejects ambiguous exports."""

import copy
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

from reviewtrust.constants import PAIRS
from reviewtrust.data.annotation_io import (
    export_bundle,
    import_annotations,
    label_config,
    load_annotation_config,
    smoke_items,
)
from reviewtrust.data.errors import SchemaError

REPO = Path(__file__).resolve().parents[1]


def guided_result(text, selected, region_id, paths, *, offset_unit="codepoint"):
    start = text.index(selected)
    end = start + len(selected)
    if offset_unit == "utf16":
        start = len(text[:start].encode("utf-16-le")) // 2
        end = start + len(selected.encode("utf-16-le")) // 2
    return [
        {
            "id": region_id,
            "from_name": "evidence",
            "to_name": "text",
            "type": "labels",
            "value": {"start": start, "end": end, "text": selected, "labels": ["OPINION"]},
        },
        {
            "id": region_id,
            "from_name": "pairs",
            "to_name": "text",
            "type": "taxonomy",
            "value": {"start": start, "end": end, "text": selected, "taxonomy": paths},
        },
    ]


@pytest.fixture
def guided_bundle(tmp_path):
    config = load_annotation_config(REPO / "configs/annotation.yaml")
    bundle = tmp_path / "guided"
    export_bundle(smoke_items(), "aspect", "calib", "SV1", bundle, config, aspect_interface="guided_v2")
    tasks = json.loads((bundle / "tasks.json").read_text(encoding="utf-8"))
    sidecar = json.loads((bundle / "items.json").read_text(encoding="utf-8"))
    return tasks, sidecar, config


def test_guided_menu_has_all_pairs_and_preserves_raw_character_selection():
    root = ElementTree.fromstring(label_config("aspect", aspect_interface="guided_v2"))
    menu = root.find(".//Taxonomy")
    assert menu is not None and menu.attrib["perRegion"] == "true"
    assert menu.attrib["leafsOnly"] == "true"
    assert menu.attrib["required"] == "true"
    assert [
        f"{aspect.attrib['alias']}#{polarity.attrib['alias']}" for aspect in menu for polarity in aspect
    ] == list(PAIRS)
    assert root.find(".//Text[@name='text']").attrib["granularity"] == "symbol"
    assert len(list(root.iter("Label"))) == 1
    legacy = ElementTree.fromstring(label_config("aspect", aspect_interface="pairs_v1"))
    assert [node.attrib["value"] for node in legacy.iter("Label")] == list(PAIRS)


def test_tool_preselection_does_not_prefill_annotation_decisions():
    root = ElementTree.fromstring(label_config("aspect", aspect_interface="guided_v2"))
    marker = root.find(".//Label")
    assert marker.attrib.get("selected") == "true"
    assert marker.attrib["alias"] == "OPINION"
    assert not any(node.attrib.get("selected") == "true" for node in root.iter("Choice"))
    note = root.find(".//TextArea[@name='note']")
    assert note.attrib["rows"] == "1"
    assert note.attrib["maxSubmissions"] == "1"
    assert note.attrib["editable"] == "true"


@pytest.mark.parametrize("offset_unit", ["codepoint", "utf16"])
def test_guided_roundtrip_joins_regions_without_cross_product(guided_bundle, offset_unit):
    tasks, sidecar, config = guided_bundle
    selections = [
        [("trâu", [["BATTERY", "POSITIVE"], ["GENERAL", "NEGATIVE"]])],
        [(tasks[1]["data"]["review"], [["SCREEN", "POSITIVE"]])],
        [("Pin bền", [["BATTERY", "POSITIVE"]]), ("giá cao", [["PRICE", "NEGATIVE"]])],
        [("không nóng", [["PERFORMANCE", "POSITIVE"]])],
        [],
    ]
    exported = copy.deepcopy(tasks)
    for task, spans in zip(exported, selections, strict=True):
        results = []
        for index, (selected, paths) in enumerate(spans):
            results.extend(
                guided_result(task["data"]["review"], selected, f"r{index}", paths, offset_unit=offset_unit)
            )
        task["annotations"] = [{"result": results[::-1]}]
    records = import_annotations(exported, tasks, sidecar, config, offset_unit=offset_unit)
    assert records[0]["pairs"] == [
        {"pair": "BATTERY#POSITIVE", "spans": [[6, 10]]},
        {"pair": "GENERAL#NEGATIVE", "spans": [[6, 10]]},
    ]
    assert records[1]["pairs"][0]["spans"] == [[0, len(tasks[1]["data"]["review"])]]
    assert records[2]["pairs"] == [
        {"pair": "BATTERY#POSITIVE", "spans": [[0, 7]]},
        {"pair": "PRICE#NEGATIVE", "spans": [[9, 16]]},
    ]
    assert records[4]["pairs"] == []
    assert all("text" not in record for record in records)


@pytest.mark.parametrize(
    "defect",
    [
        "orphan",
        "missing",
        "duplicate",
        "unknown",
        "parent",
        "empty",
        "offset",
        "mixed",
        "id",
        "path",
        "metadata",
    ],
)
def test_guided_import_rejects_incomplete_or_ambiguous_regions(guided_bundle, defect):
    tasks, sidecar, config = guided_bundle
    exported = copy.deepcopy(tasks)
    for task in exported:
        task["annotations"] = [{"result": []}]
    results = guided_result(tasks[0]["data"]["review"], "trâu", "r1", [["BATTERY", "POSITIVE"]])
    if defect == "orphan":
        results.pop(0)
    elif defect == "missing":
        results.pop()
    elif defect == "duplicate":
        results.append(copy.deepcopy(results[1]))
    elif defect == "unknown":
        results[1]["value"]["taxonomy"] = [["UNKNOWN", "POSITIVE"]]
    elif defect == "parent":
        results[1]["value"]["taxonomy"] = [["BATTERY"]]
    elif defect == "empty":
        results[1]["value"]["taxonomy"] = []
    elif defect == "offset":
        results[0]["value"]["start"] = 5
    elif defect == "mixed":
        results[0]["from_name"] = "pairs"
        results[0]["value"]["labels"] = ["BATTERY#POSITIVE"]
    elif defect == "id":
        results[1]["id"] = "r2"
    elif defect == "metadata":
        results[1]["value"].update(start=0, end=3, text="Pin")
    else:
        results[1]["value"]["taxonomy"] = [["BATTERY", "POSITIVE", "EXTRA"]]
    exported[0]["annotations"][0]["result"] = results
    with pytest.raises(SchemaError):
        import_annotations(exported, tasks, sidecar, config, offset_unit="codepoint")


def test_guided_cli_export_and_import_preserve_bundle_and_schema(tmp_path):
    data = tmp_path / "gói nhãn"
    bundle = data / "guided"
    command = [sys.executable, "-I", str(REPO / "scripts/annotation_export.py")]
    flags = ["--task", "aspect", "--subset", "calib", "--annotator", "SV1", "--data", str(data)]
    exported = subprocess.run(
        command + flags + ["--smoke", "--aspect-interface", "guided_v2", "--output", str(bundle)],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    assert exported.returncode == 0, exported.stderr
    assert str(bundle) in exported.stdout
    before = {path.name: path.read_bytes() for path in bundle.iterdir()}
    tasks = json.loads(before["tasks.json"])
    selections = [
        [("trâu", [["BATTERY", "POSITIVE"]])],
        [(tasks[1]["data"]["review"], [["SCREEN", "POSITIVE"]])],
        [("Pin bền", [["BATTERY", "POSITIVE"]]), ("giá cao", [["PRICE", "NEGATIVE"]])],
        [("không nóng", [["PERFORMANCE", "POSITIVE"]])],
        [],
    ]
    for task, spans in zip(tasks, selections, strict=True):
        results = [
            result
            for i, (selected, paths) in enumerate(spans)
            for result in guided_result(task["data"]["review"], selected, f"r{i}", paths)
        ]
        task["annotations"] = [{"result": results}]
    source = data / "synthetic-export.json"
    source.write_text(json.dumps(tasks, ensure_ascii=False), encoding="utf-8")
    output = data / "labels.jsonl"
    imported = subprocess.run(
        [sys.executable, "-I", str(REPO / "scripts/annotation_import.py")]
        + flags
        + [
            "--bundle",
            str(bundle),
            "--input",
            str(source),
            "--output",
            str(output),
            "--offset-unit",
            "codepoint",
        ],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    assert imported.returncode == 0, imported.stderr
    assert str(output) in imported.stdout
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 5
    assert records[0]["pairs"] == [{"pair": "BATTERY#POSITIVE", "spans": [[6, 10]]}]
    assert len(records[2]["pairs"]) == 2
    assert records[4]["pairs"] == []
    assert before == {path.name: path.read_bytes() for path in bundle.iterdir()}
