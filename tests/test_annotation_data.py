"""Local A02 checks that publish only aggregate counts, never corpus examples."""

from pathlib import Path

import pytest

from reviewtrust.data.annotation_io import build_items, load_annotation_config
from reviewtrust.data.eval_sets import (
    ProtectedRows,
    annotation_train,
    exclude_eval_rows,
    load_anchor_manifest,
    load_eval_manifest,
    load_swap_manifest,
    sample_product_order,
)
from reviewtrust.paths import data_root

pytestmark = pytest.mark.data
REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def private_data():
    root = data_root()
    if not (root / "manifests/viettrust_eval.json").exists():
        pytest.skip("Private A02 manifests are not installed.")
    return root


def test_frozen_sample_sizes_and_order(private_data):
    evaluation = load_eval_manifest(private_data)
    assert len(evaluation) == 386
    assert sum(row["subset"] == "dev" for row in evaluation) == 84
    assert len(load_swap_manifest(private_data)) == 386
    assert len(load_anchor_manifest(private_data)) == 167
    assert len(sample_product_order(private_data)) == 40


def test_real_display_filter_keeps_benchmark_intact(private_data):
    frame = annotation_train(private_data)
    assert len(frame) == 14284
    assert not {"spam_label", "label", "clean_comment", "clean_tokenized_comment"} & set(frame.columns)
    protected = ProtectedRows.from_manifests(private_data)
    shown = exclude_eval_rows(frame, protected=protected)
    assert len(shown) == 14284 - 386 - 167
    assert len(frame) == 14284


def test_blind_dev_exports_have_registered_counts(private_data):
    config = load_annotation_config(REPO / "configs/annotation.yaml")
    assert len(build_items("aspect", "calib", private_data, config)) == 50
    assert len(build_items("aspect", "dev", private_data, config)) == 84
    match = build_items("match", "dev", private_data, config)
    assert len(match) == 168
    assert sum(item.identity["pairing"] == "own" for item in match) == 84
    assert len(build_items("type", "dev", private_data, config)) == 10
