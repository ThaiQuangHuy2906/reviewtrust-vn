"""Synthetic tests of blind tasks, exact offsets, gates and write-once imports."""

import copy
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

from reviewtrust.constants import PAIRS
from reviewtrust.data import annotation_io
from reviewtrust.data.annotation_io import (
    AnnotationItem,
    export_bundle,
    git_gate,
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


def _load_script(name: str):
    path = REPO / "scripts" / name
    spec = importlib.util.spec_from_file_location(name.removesuffix(".py"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_require_gate_rejects_truthy_non_boolean_and_missing_git(monkeypatch):
    with pytest.raises(SchemaError, match="insight-freeze"):
        require_gate("aspect", "test", lambda _: "approved")  # type: ignore[arg-type, return-value]

    def missing_git(*args, **kwargs):
        raise FileNotFoundError("git is not installed")

    monkeypatch.setattr(annotation_io.subprocess, "run", missing_git)
    assert git_gate(REPO, "insight-freeze") is False
    with pytest.raises(SchemaError, match="insight-freeze"):
        require_gate("aspect", "test", lambda tag: git_gate(REPO, tag))


def test_git_gate_enforces_tag_ancestry_in_isolated_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git_env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }

    def run_git(*args: str) -> None:
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=git_env)

    assert git_gate(tmp_path / "not_a_repo", "insight-freeze") is False
    run_git("init", "-b", "main")
    (repo / "README.md").write_text("init\n", encoding="utf-8")
    run_git("add", "README.md")
    run_git("commit", "-m", "initial")
    assert git_gate(repo, "insight-freeze") is False
    assert git_gate(repo, "design-freeze") is False

    # A tag on an unrelated orphan commit must NOT satisfy ancestry for HEAD.
    run_git("checkout", "--orphan", "other")
    (repo / "other.txt").write_text("orphan\n", encoding="utf-8")
    run_git("add", "other.txt")
    run_git("commit", "-m", "orphan")
    run_git("tag", "-a", "design-freeze", "-m", "unrelated tag")
    run_git("checkout", "main")
    assert git_gate(repo, "design-freeze") is False

    # An annotated tag on an ancestor commit satisfies the gate.
    run_git("tag", "-a", "insight-freeze", "-m", "frozen")
    (repo / "README.md").write_text("after freeze\n", encoding="utf-8")
    run_git("add", "README.md")
    run_git("commit", "-m", "after freeze")
    assert git_gate(repo, "insight-freeze") is True
    assert git_gate(repo, "design-freeze") is False


@pytest.mark.parametrize(
    "task,subset",
    [("aspect", "test"), ("match", "test"), ("type", "test"), ("spam", "live")],
)
def test_cli_refuses_locked_exports_without_reading_data(task, subset, tmp_path, capsys):
    absent = tmp_path / "absent"
    exporter = _load_script("annotation_export.py")
    export_rc = exporter.main(
        ["--task", task, "--subset", subset, "--annotator", "SV2", "--data", str(absent)],
        has_gate=lambda _: False,
    )
    export_err = capsys.readouterr().err
    assert export_rc == 1
    assert "SchemaError" in export_err
    assert not absent.exists()

    importer = _load_script("annotation_import.py")
    import_rc = importer.main(
        [
            "--task",
            task,
            "--subset",
            subset,
            "--annotator",
            "SV2",
            "--data",
            str(absent),
            "--bundle",
            str(tmp_path / "missing_bundle"),
            "--input",
            str(tmp_path / "missing_export.json"),
        ],
        has_gate=lambda _: False,
    )
    import_err = capsys.readouterr().err
    assert import_rc == 1
    assert "SchemaError" in import_err
    assert not absent.exists()


def test_cli_subprocess_fails_closed_without_git_or_data(tmp_path):
    empty_bin = tmp_path / "empty_bin"
    empty_bin.mkdir()
    minimal_env = {"PATH": str(empty_bin)}
    for key in ("SYSTEMROOT", "WINDIR"):
        if key in os.environ:
            minimal_env[key] = os.environ[key]
    absent = tmp_path / "absent"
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
            str(absent),
        ],
        capture_output=True,
        text=True,
        check=False,
        env=minimal_env,
    )
    assert result.returncode == 1
    assert "SchemaError" in result.stderr
    assert not absent.exists()


def test_live_facts_paths_match_live_items_sources():
    for facts_name, expected_rel in (
        ("LIVE_FACTS.json", "data/live/viettrust_live.json"),
        ("LIVE_V3_FACTS.json", "data/live/v3/viettrust_live_v3.json"),
    ):
        facts = json.loads((REPO / "reproducibility" / facts_name).read_text(encoding="utf-8"))
        assert facts["dataset_file"] == f"{expected_rel} (private)"


def test_live_items_mixes_v1_v3_and_anchor_blindly(monkeypatch, tmp_path, config):
    import pandas as pd

    v1 = {
        "products": [{"product_index": 0, "name": "SP Live 1", "model_category": "Khác"}],
        "reviews": [{"live_id": "v1_0", "product_index": 0, "text": "Câu live v1."}],
    }
    v3 = {
        "products": [{"product_index": 0, "name": "SP Live 3", "model_category": "Khác"}],
        "reviews": [{"live_id": "v3_0", "product_index": 0, "text": "Câu live v3."}],
    }
    data_dir = tmp_path / "data"
    v1_path = data_dir / "live/viettrust_live.json"
    v3_path = data_dir / "live/v3/viettrust_live_v3.json"
    v1_path.parent.mkdir(parents=True)
    v3_path.parent.mkdir(parents=True)
    v1_bytes = json.dumps(v1, ensure_ascii=False).encode("utf-8")
    v3_bytes = json.dumps(v3, ensure_ascii=False).encode("utf-8")
    v1_path.write_bytes(v1_bytes)
    v3_path.write_bytes(v3_bytes)

    import hashlib

    digests = {
        "LIVE_FACTS.json": hashlib.sha256(v1_bytes).hexdigest(),
        "LIVE_V3_FACTS.json": hashlib.sha256(v3_bytes).hexdigest(),
    }
    real_read_text = Path.read_text

    def fake_read_text(self: Path, *args, **kwargs) -> str:
        if self.name in digests and self.parent.name == "reproducibility":
            return json.dumps({"dataset_sha256": digests[self.name]})
        return real_read_text(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", fake_read_text)
    monkeypatch.setattr(
        annotation_io,
        "annotation_train",
        lambda _data_dir: pd.DataFrame(
            {
                "row_id": ["train:0", "train:1"],
                "comment": ["Câu anchor 0.", "Câu anchor 1."],
                "product_name": ["SP A0", "SP A1"],
                "category": ["Khác", "Khác"],
            }
        ),
    )
    monkeypatch.setattr(
        annotation_io,
        "load_anchor_manifest",
        lambda _data_dir: [{"row_id": "train:0"}, {"row_id": "train:1"}],
    )
    items = annotation_io._live_items(data_dir, config)
    assert len(items) == 4
    tasks = to_tasks(items)
    assert [task["data"]["item_id"] for task in tasks] == [1, 2, 3, 4]
    for task in tasks:
        assert set(task) == {"data"}
        assert set(task["data"]) == {"item_id", "review", "product_name", "category"}
    sources = [item.identity.get("source", "anchor") for item in items]
    assert sources.count("LIVE_FACTS.json") == 1
    assert sources.count("LIVE_V3_FACTS.json") == 1
    assert sources.count("anchor") == 2
