"""CLI checks use synthetic text and cannot modify any frozen corpus."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from reviewtrust.data.annotation_io import export_bundle, load_annotation_config, smoke_items, to_tasks
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.eval_sets import ProtectedRows, exclude_eval_rows

REPO = Path(__file__).resolve().parents[1]


def test_completion_flags_cannot_be_strings():
    import pandas as pd

    rows = ProtectedRows(frozenset(), frozenset({"synthetic:test"}), frozenset())
    with pytest.raises(SchemaError):
        exclude_eval_rows(
            pd.DataFrame({"row_id": ["synthetic:test"]}), (), protected=rows, completed={"eval_test": "false"}
        )


def test_cli_rejects_reassigned_private_identity(tmp_path):
    config = load_annotation_config(REPO / "configs/annotation.yaml")
    bundle = tmp_path / "bundle"
    items = smoke_items()
    export_bundle(items, "aspect", "calib", "SV2", bundle, config)
    sidecar_path = bundle / "items.json"
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    sidecar["items"]["1"]["row_id"] = "synthetic:wrong"
    sidecar_path.write_text(json.dumps(sidecar), encoding="utf-8")
    tasks = copy.deepcopy(to_tasks(items))
    for task in tasks:
        task["annotations"] = [{"result": []}]
    exported = tmp_path / "export.json"
    exported.write_text(json.dumps(tasks), encoding="utf-8")
    output = tmp_path / "labels.jsonl"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(REPO / "scripts/annotation_import.py"),
            "--task",
            "aspect",
            "--subset",
            "calib",
            "--annotator",
            "SV2",
            "--data",
            str(tmp_path),
            "--bundle",
            str(bundle),
            "--input",
            str(exported),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "DataError" in result.stderr
    assert not output.exists()
