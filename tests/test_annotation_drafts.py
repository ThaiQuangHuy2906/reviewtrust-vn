"""Check private preannotation on authored examples only."""

import json
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

from reviewtrust.constants import PRODUCT_TYPES
from reviewtrust.data.annotation_drafts import prediction_tasks
from reviewtrust.data.annotation_io import (
    AnnotationItem,
    export_bundle,
    import_annotations,
    load_annotation_config,
    to_tasks,
)
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.manifests import canonical_sha256
from reviewtrust.data.storage import json_bytes

ROOT = Path(__file__).resolve().parents[1]


def _batch(tasks, *drafts):
    return {"tasks_sha256": canonical_sha256(tasks), "drafts": list(drafts)}


def test_guided_drafts_round_trip_and_resume(tmp_path):
    phrase = unicodedata.normalize("NFD", "Màn đẹp")
    text = f"😍 {phrase}, {phrase}!"
    rows = [
        AnnotationItem(text, identity={"row_id": "synthetic:1"}),
        AnnotationItem("...", identity={"row_id": "synthetic:2"}),
    ]
    config = load_annotation_config(ROOT / "configs/annotation.yaml")
    export_bundle(rows, "aspect", "calib", "SV2", tmp_path, config, aspect_interface="guided_v2")
    tasks = to_tasks(rows)
    draft = {"item_id": 1, "pairs": [
        {"pair": "SCREEN#POSITIVE", "evidence": [{"text": phrase, "occurrence": 2}]},
        {"pair": "GENERAL#POSITIVE", "evidence": [{"text": phrase, "occurrence": 2}]},
    ]}
    batches = [_batch(tasks, draft), _batch(tasks, {"item_id": 2, "pairs": []})]
    output = prediction_tasks(tasks, batches, task="aspect", model_version="synthetic")
    assert output == prediction_tasks(tasks, batches[::-1], task="aspect", model_version="synthetic")
    assert [item["data"] for item in output] == [item["data"] for item in tasks]
    assert all(set(item) == {"data", "predictions"} for item in output)
    assert output[1]["predictions"][0]["result"] == []
    simulated = [{"data": row["data"], "annotations": row["predictions"]} for row in output]
    sidecar = json.loads((tmp_path / "items.json").read_bytes())
    records = import_annotations(simulated, tasks, sidecar, config, offset_unit="codepoint")
    start = text.rindex(phrase)
    assert len(records[0]["pairs"]) == 2
    assert all(pair["spans"] == [[start, start + len(phrase)]] for pair in records[0]["pairs"])
    assert records[1]["pairs"] == []


@pytest.mark.parametrize(("task", "label", "choice"), [
    ("type", PRODUCT_TYPES[0], PRODUCT_TYPES[0]),
    ("match", "NONE", "NONE"),
    ("spam", "SPAM-2", "2"),
])
def test_choice_drafts_use_registered_labels(task, label, choice):
    tasks = to_tasks([AnnotationItem("Nội dung tự viết.")])
    output = prediction_tasks(
        tasks, [_batch(tasks, {"item_id": 1, "label": label})], task=task, model_version="synthetic",
    )
    assert output[0]["predictions"][0]["result"] == [
        {"from_name": task, "to_name": "text", "type": "choices", "value": {"choices": [choice]}},
    ]
    with pytest.raises(SchemaError, match="Invalid choice"):
        prediction_tasks(
            tasks, [_batch(tasks, {"item_id": 1, "label": "UNKNOWN"})], task=task, model_version="synthetic",
        )


@pytest.mark.parametrize(("tag", "evidence"), [
    ("SCREEN#POSITIVE", [{"text": "đẹp"}]),
    ("SCREEN#POSITIVE", [{"text": "đẹp", "occurrence": 3}]),
    ("SCREEN#POSITIVE", [{"text": "đẹp", "occurrence": 1}] * 2),
    ("UNKNOWN#POSITIVE", [{"text": "đẹp", "occurrence": 1}]),
    ("SCREEN#POSITIVE", []),
])
def test_rejects_invalid_or_ambiguous_evidence(tag, evidence):
    tasks = to_tasks([AnnotationItem("đẹp, đẹp")])
    draft = {"item_id": 1, "pairs": [{"pair": tag, "evidence": evidence}]}
    with pytest.raises(SchemaError):
        prediction_tasks(tasks, [_batch(tasks, draft)], task="aspect", model_version="synthetic")


def test_rejects_misalignment_incomplete_batches_and_private_fields():
    tasks = to_tasks([AnnotationItem("...")])
    batch = _batch(tasks, {"item_id": 1, "pairs": []})
    for batches in ([], [batch, batch], [{**batch, "tasks_sha256": "other"}]):
        with pytest.raises(SchemaError):
            prediction_tasks(tasks, batches, task="aspect", model_version="synthetic")
    tasks[0]["data"]["pairing"] = "synthetic"
    with pytest.raises(SchemaError, match="blind task"):
        prediction_tasks(tasks, [batch], task="aspect", model_version="synthetic")


def test_cli_writes_once_and_keeps_source_unchanged(tmp_path):
    private = tmp_path / "annotations"
    private.mkdir()
    drafts = private / "llm_drafts"
    drafts.mkdir()
    tasks = to_tasks([AnnotationItem("...")])
    source, batch, output = private / "tasks.json", drafts / "batch.json", drafts / "predictions.json"
    source.write_bytes(json_bytes(tasks))
    batch.write_bytes(json_bytes(_batch(tasks, {"item_id": 1, "pairs": []})))
    cmd = [
        sys.executable, "-I", str(ROOT / "scripts/annotation_draft_import.py"), "--data", str(tmp_path),
        "--task", "aspect", "--subset", "calib", "--tasks", str(source), "--batches", str(batch),
        "--output", str(output), "--model-version", "synthetic",
    ]
    assert subprocess.run(cmd, capture_output=True, check=False).returncode == 0
    expected = output.read_bytes()
    assert subprocess.run(cmd, capture_output=True, check=False).returncode == 1
    assert output.read_bytes() == expected
    assert source.read_bytes() == json_bytes(tasks)
    cmd[cmd.index("--output") + 1] = str(private / "test.SV2.jsonl")
    assert subprocess.run(cmd, capture_output=True, check=False).returncode == 1
    assert not (private / "test.SV2.jsonl").exists()
