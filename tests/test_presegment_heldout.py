"""Synthetic CPU tests for label-free E02 held-out, Live and robustness pre-segmentation."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from reviewtrust.data.errors import SchemaError
from reviewtrust.evaluation.robustness import TRANSFORMS
from reviewtrust.text import presegment_heldout
from reviewtrust.text.presegment_heldout import (
    build_heldout_cache,
    heldout_presegment_plan,
    load_heldout_presegment_config,
)
from reviewtrust.text.segment import CachedSegmenter, sha256_file

REPO = Path(__file__).resolve().parents[1]


class _FakeSegmenter:
    def normalize_tone(self, text: str) -> str:
        return text

    def segment(self, text: str) -> str:
        return " ".join(f"w_{token}" for token in text.split())


def test_heldout_presegment_config_and_plan():
    cfg_path = REPO / "configs/text/presegment_heldout_v1.yaml"
    cfg = load_heldout_presegment_config(cfg_path)
    assert cfg["expected_counts"]["vispam:dev"] == 1589
    assert cfg["expected_counts"]["vispam:test"] == 3963
    assert cfg["expected_counts"]["vispam_raw_only:test"] == 11
    assert cfg["expected_counts"]["uit:test"] == 2225
    assert cfg["expected_counts"]["live:v1"] == 178
    assert cfg["expected_counts"]["live:v3"] == 37
    plan = heldout_presegment_plan(cfg_path)
    assert plan["expected_total_cache_rows"] == 1589 + 3963 + 11 + 2225 + 178 + 37 + 4 * 3963
    assert plan["labels_read"] is False
    assert plan["test_evaluated"] is False


def test_build_heldout_cache_requires_design_freeze_gate(tmp_path: Path):
    with pytest.raises(SchemaError, match="design-freeze"):
        build_heldout_cache(
            REPO / "configs/text/presegment_heldout_v1.yaml",
            tmp_path / "data",
            tmp_path / "out.parquet",
            has_gate=lambda _: False,
        )


def test_build_heldout_cache_synthetic_label_free_and_immutable(monkeypatch, tmp_path: Path):
    data_dir = tmp_path / "data"
    d05_path = data_dir / "interim/segmented_v2.parquet"
    d05_path.parent.mkdir(parents=True)
    d05_bytes = b"synthetic-frozen-d05-bytes"
    d05_path.write_bytes(d05_bytes)
    d05_sha = hashlib.sha256(d05_bytes).hexdigest()

    manifest_file = data_dir / "manifests/dummy.json"
    manifest_file.parent.mkdir(parents=True)
    manifest_file.write_text('{"ok": true}\n', encoding="utf-8")

    # UIT test file WITHOUT reading "labels" (even malformed sentinel triggers failure if accessed).
    uit_path = data_dir / "raw/UIT-ViSD4SA/data/test.jsonl"
    uit_path.parent.mkdir(parents=True)
    uit_lines = [
        json.dumps({"text": "Pin rất bền, màn đẹp.", "labels": "FORBIDDEN"}),
        json.dumps({"text": "Máy chạy mượt không nóng.", "labels": "FORBIDDEN"}),
    ]
    uit_path.write_text("\n".join(uit_lines) + "\n", encoding="utf-8")

    v1_doc = {
        "products": [{"product_index": 0, "description": "Mô tả live v1"}],
        "reviews": [{"live_id": "lv1_0", "product_index": 0, "text": "Hàng tốt lắm!"}],
    }
    v3_doc = {
        "products": [{"product_index": 0, "description": "Mô tả live v3"}],
        "reviews": [{"live_id": "lv3_0", "product_index": 0, "text": "Giao hàng rất nhanh."}],
    }
    v1_path = data_dir / "live/viettrust_live.json"
    v3_path = data_dir / "live/v3/viettrust_live_v3.json"
    v1_path.parent.mkdir(parents=True)
    v3_path.parent.mkdir(parents=True)
    v1_bytes = json.dumps(v1_doc, ensure_ascii=False).encode("utf-8")
    v3_bytes = json.dumps(v3_doc, ensure_ascii=False).encode("utf-8")
    v1_path.write_bytes(v1_bytes)
    v3_path.write_bytes(v3_bytes)

    v1_facts = tmp_path / "LIVE_FACTS.json"
    v3_facts = tmp_path / "LIVE_V3_FACTS.json"
    v1_facts.write_text(
        json.dumps({"reviews": 1, "dataset_sha256": hashlib.sha256(v1_bytes).hexdigest()}),
        encoding="utf-8",
    )
    v3_facts.write_text(
        json.dumps({"reviews": 1, "dataset_sha256": hashlib.sha256(v3_bytes).hexdigest()}),
        encoding="utf-8",
    )

    def fake_load_benchmark(_dir, splits, *, with_labels=True, **_kw):
        assert with_labels is False, "Held-out pre-segmentation must never request labels."
        if splits == ("dev",):
            return pd.DataFrame(
                {
                    "row_id": ["dev:0", "dev:1"],
                    "product_key": ["https://tiki.vn/p1", "https://tiki.vn/p2"],
                    "review_text": ["Sản phẩm không tệ, rất tốt.", "Đóng gói kỹ càng!"],
                    "product_description": ["Mô tả sản phẩm 1", "Mô tả sản phẩm 2"],
                }
            )
        if splits == ("test",):
            return pd.DataFrame(
                {
                    "row_id": ["test:0", "test:1", "test:2"],
                    "product_key": ["https://tiki.vn/p1", "https://tiki.vn/p2", "https://tiki.vn/p3"],
                    "review_text": [
                        "Không được tốt lắm, giao hơi chậm!",
                        "Quá đẹp, pin rất bền.",
                        "Hài lòng với shop.",
                    ],
                    "product_description": ["Mô tả T1", "Mô tả T2", "Mô tả T3"],
                }
            )
        raise AssertionError(f"Unexpected splits: {splits}")

    def fake_load_raw(_dir, splits, *, with_labels=True, **_kw):
        assert with_labels is False
        assert splits == ("test",)
        return pd.DataFrame(
            {
                "row_id": ["test:0", "test:1", "test:2", "test:3"],
                "product_key": [
                    "https://tiki.vn/p1",
                    "https://tiki.vn/p2",
                    "https://tiki.vn/p3",
                    "https://tiki.vn/p4",
                ],
                "review_text": [
                    "Không được tốt lắm, giao hơi chậm!",
                    "Quá đẹp, pin rất bền.",
                    "Hài lòng với shop.",
                    "Tốt",
                ],
                "product_description": ["Mô tả T1", "Mô tả T2", "Mô tả T3", "Mô tả raw only"],
            }
        )

    monkeypatch.setattr(presegment_heldout, "load_benchmark", fake_load_benchmark)
    monkeypatch.setattr(presegment_heldout, "load_raw", fake_load_raw)

    seg_cfg = REPO / "configs/text/segmenter.yaml"
    rob_cfg = REPO / "configs/robustness/robustness_v1.yaml"
    out_cache = data_dir / "interim/segmented_heldout_v2.parquet"
    cfg_doc = {
        "version": "presegment_heldout_v1",
        "segmenter_config": str(seg_cfg),
        "segmenter_config_sha256": sha256_file(seg_cfg),
        "d05_cache_path": str(d05_path),
        "d05_cache_sha256": d05_sha,
        "robustness_config": str(rob_cfg),
        "robustness_config_sha256": sha256_file(rob_cfg),
        "output_cache_path": str(out_cache),
        "live_v1_facts": str(v1_facts),
        "live_v3_facts": str(v3_facts),
        "expected_counts": {
            "vispam:dev": 2,
            "vispam:test": 3,
            "vispam_raw_only:test": 1,
            "uit:test": 2,
            "live:v1": 1,
            "live:v3": 1,
        },
    }
    cfg_path = tmp_path / "presegment_heldout_test.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg_doc, sort_keys=False), encoding="utf-8")

    # Refuse overwriting D05 cache.
    with pytest.raises(ValueError, match="D05 cache"):
        build_heldout_cache(
            cfg_path,
            data_dir,
            d05_path,
            repo_root=REPO,
            segmenter_factory=lambda _p: _FakeSegmenter(),
            has_gate=lambda tag: tag == "design-freeze",
            verify_sources=False,
        )

    evidence = build_heldout_cache(
        cfg_path,
        data_dir,
        out_cache,
        repo_root=REPO,
        segmenter_factory=lambda _p: _FakeSegmenter(),
        has_gate=lambda tag: tag == "design-freeze",
        verify_sources=False,
    )
    assert evidence["cache_rows"] == 2 + 3 + 1 + 2 + 1 + 1 + 4 * 3
    assert evidence["labels_read"] is False
    assert evidence["test_evaluated"] is False
    assert evidence["d05_cache_unchanged"] is True
    assert evidence["segmenter_config_unchanged"] is True
    assert d05_path.read_bytes() == d05_bytes

    cached = CachedSegmenter(out_cache, expected_sha256=evidence["cache_sha256"], config_path=seg_cfg)
    assert cached.segment("dev:0").startswith("w_")
    assert cached.segment("dev:0", "description").startswith("w_")
    assert cached.segment("raw_only:test:3") == "w_Tốt"
    assert cached.segment("uit:test:0").startswith("w_")
    assert cached.segment("live:v1:lv1_0").startswith("w_")
    assert cached.segment("live:v3:lv3_0", "description").startswith("w_")
    for name in TRANSFORMS:
        for i in range(3):
            assert cached.segment(f"robustness:{name}:test:{i}")

    # Write-once guard refuses regenerating an existing held-out cache.
    with pytest.raises(FileExistsError):
        build_heldout_cache(
            cfg_path,
            data_dir,
            out_cache,
            repo_root=REPO,
            segmenter_factory=lambda _p: _FakeSegmenter(),
            has_gate=lambda tag: tag == "design-freeze",
            verify_sources=False,
        )
