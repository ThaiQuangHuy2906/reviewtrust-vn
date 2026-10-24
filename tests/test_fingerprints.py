"""The hash registry in code must agree with the facts files and DATA_SPEC (no data needed)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from reviewtrust.data import fingerprints as fp
from reviewtrust.data.errors import DataIntegrityError


def test_registry_matches_data_facts(data_facts: dict) -> None:
    assert dict(fp.VISPAM_ARCHIVES) == data_facts["archives"]
    files = data_facts["files"]
    for split in ("train", "dev", "test"):
        member = f"full_meta_data.zip:full_meta_data/preprocessed/{split}.csv"
        assert fp.BENCHMARK_FILES[split] == files[member]
        assert fp.RAW_V2_FILES[split] == files[f"vispamdetectionv2.zip:{split}.csv"]


def test_registry_matches_insight_facts(insight_facts: dict) -> None:
    assert {f"data/{s}.jsonl": h for s, h in fp.VISD4SA_FILES.items()} == insight_facts["visd4sa_files"]
    assert insight_facts["visfd_archive"] == fp.VISFD_ARCHIVE
    for name in ("viettrust_eval", "viettrust_swap", "viettrust_anchor"):
        assert fp.SAMPLE_MANIFESTS[name] == insight_facts[f"{name}_manifest_sha256"]


def test_live_registry_matches_live_facts(root: Path) -> None:
    live = json.loads((root / "reproducibility" / "LIVE_FACTS.json").read_text(encoding="utf-8"))
    assert fp.LIVE_DATASETS["v1"] == live["dataset_sha256"]


def test_every_registered_hash_is_in_data_spec(root: Path) -> None:
    spec = (root / "docs" / "DATA_SPEC.md").read_text(encoding="utf-8")
    hashes = [*fp.VISPAM_ARCHIVES.values(), *fp.BENCHMARK_FILES.values(), *fp.VISD4SA_FILES.values(),
              fp.VISFD_ARCHIVE, *fp.SAMPLE_MANIFESTS.values(), fp.LIVE_DATASETS["v1"]]
    assert [h for h in hashes if h not in spec] == []


def test_verify_file_detects_mismatch_and_missing(tmp_path: Path) -> None:
    target = tmp_path / "a.bin"
    target.write_bytes(b"abc")
    good = fp.sha256_bytes(b"abc")
    assert fp.verify_file(target, good) == good
    with pytest.raises(DataIntegrityError, match="does not match"):
        fp.verify_file(target, "0" * 64)
    with pytest.raises(DataIntegrityError, match="not found"):
        fp.verify_file(tmp_path / "missing.bin", good)
