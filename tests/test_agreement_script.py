"""scripts/agreement.py on fake annotation files (aspect and match passes)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("agreement_script", ROOT / "scripts" / "agreement.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


def _aspect(row: str, who: str, pairs: list[str]) -> dict:
    return {
        "row_id": row,
        "annotator": who,
        "guideline_version": "3.3.0",
        "pairs": [{"pair": p, "spans": [[0, 2]]} for p in pairs],
        "note": "",
    }


def test_dev_and_match_passes(tmp_path: Path) -> None:
    ann = tmp_path / "annotations"
    _write(
        ann / "dev.SV1.jsonl",
        [_aspect("train:1", "SV1", ["BATTERY#POSITIVE"]), _aspect("train:2", "SV1", [])],
    )
    _write(
        ann / "dev.SV2.jsonl",
        [_aspect("train:1", "SV2", ["BATTERY#POSITIVE"]), _aspect("train:2", "SV2", [])],
    )
    match = [
        {
            "item_id": f"item-{i}",
            "row_id": f"train:{i}",
            "pairing": p,
            "annotator": "x",
            "guideline_version": "3.3.0",
            "match": m,
            "note": "",
        }
        for i, (p, m) in enumerate([("own", "MATCH"), ("swap", "MISMATCH"), ("swap", "NONE")])
    ]
    _write(ann / "match_dev.SV1.jsonl", match)
    _write(
        ann / "match_dev.SV2.jsonl", [dict(r, match="MATCH") if r["pairing"] == "own" else r for r in match]
    )
    script = _script()
    dev = script.main("dev", tmp_path, ("SV1", "SV2"), out_dir=tmp_path / "out")
    assert dev["inter_annotator"]["aspect_presence"]["BATTERY"]["kappa"] == pytest.approx(1.0)
    m = script.main("match_dev", tmp_path, ("SV1", "SV2"), out_dir=tmp_path / "out")
    assert m["all"]["items"] == 3 and m["swap"]["observed_agreement"] == 1.0
    assert (tmp_path / "out" / "match_dev.json").is_file()
