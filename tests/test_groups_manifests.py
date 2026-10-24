"""Product groups, fold manifests, write-once storage and the inner split on fake rows."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from reviewtrust.data.errors import DataIntegrityError, FrozenArtifactError, SchemaError
from reviewtrust.data.groups import group_summary, normalize_description, product_groups
from reviewtrust.data.manifests import (
    canonical_sha256,
    fold_supports,
    groups_split_across_folds,
    inner_split,
    load_manifest,
    make_fold_manifests,
    save_manifest,
)
from reviewtrust.data.storage import write_once


def test_normalize_description() -> None:
    nfd = "Mô tả   sản phẩm\n"
    assert normalize_description(nfd) == "Mô tả sản phẩm"


def test_groups_join_products_sharing_a_description() -> None:
    df = pd.DataFrame({"product_key": ["a", "b", "c", "d", "a"],
                       "product_description": ["chung", "chung ", "riêng", "", "khác"]})
    g = product_groups(df)
    # a and b share "chung"; a also has "khác", so the a/b component absorbs it; c alone; d has no description
    assert g[0] == g[1] == g[4] and g[2] != g[0] and g[3] == "P:d"
    summary = group_summary(df, g)
    assert summary["groups"] == 3 and summary["max_products_per_group"] == 2


def _fake_train(n: int = 120, seed: int = 0) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(seed)
    labels = rng.choice([0, 0, 0, 1, 2, 3], size=n)
    labels[:12] = [1, 1, 1, 2, 2, 2, 3, 3, 3, 0, 0, 0]
    df = pd.DataFrame({"row_id": [f"train:{i}" for i in range(n)], "label": labels,
                       "product_key": [f"p{i // 4}" for i in range(n)],
                       "product_description": [f"d{i // 8}" for i in range(n)]})
    return df, product_groups(df)


def test_fold_manifests_are_deterministic_and_group_safe() -> None:
    df, g = _fake_train()
    first, second = make_fold_manifests(df, g), make_fold_manifests(df, g)
    assert canonical_sha256(first) == canonical_sha256(second)
    groups = dict(zip(df["row_id"], g, strict=True))
    labels = dict(zip(df["row_id"], df["label"].astype(int), strict=True))
    for name in ("gcv3_product", "gcv5_product"):
        assert groups_split_across_folds(first[name], groups) == 0
    for name, k in (("cv5_row", 5), ("cv3_row", 3)):
        supports = fold_supports(first[name], labels, k)
        assert sum(map(sum, supports)) == len(df) and len(supports) == k


def test_fold_manifests_reject_non_train_rows() -> None:
    df, g = _fake_train()
    df.loc[0, "row_id"] = "test:0"
    with pytest.raises(SchemaError):
        make_fold_manifests(df, g)


def test_canonical_hash_is_key_order_independent() -> None:
    assert canonical_sha256({"b": 1, "a": "Pin"}) == canonical_sha256({"a": "Pin", "b": 1})


def test_save_manifest_is_write_once(tmp_path: Path) -> None:
    df, g = _fake_train()
    manifests = make_fold_manifests(df, g)
    digest = save_manifest("cv3_row", manifests["cv3_row"], tmp_path)
    assert save_manifest("cv3_row", manifests["cv3_row"], tmp_path) == digest  # identical: no-op
    changed = dict(manifests["cv3_row"])
    changed["train:0"] = (changed["train:0"] + 1) % 3
    with pytest.raises(FrozenArtifactError):
        save_manifest("cv3_row", changed, tmp_path)
    assert load_manifest("cv3_row", tmp_path, expected_sha256=digest) == manifests["cv3_row"]
    with pytest.raises(DataIntegrityError):
        load_manifest("cv3_row", tmp_path, expected_sha256="0" * 64)


def test_tampered_manifest_detected(tmp_path: Path) -> None:
    df, g = _fake_train()
    save_manifest("cv5_row", make_fold_manifests(df, g)["cv5_row"], tmp_path)
    path = tmp_path / "cv5_row.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["assignments"]["train:1"] = (doc["assignments"]["train:1"] + 1) % 5
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(DataIntegrityError):
        load_manifest("cv5_row", tmp_path)


def test_write_once_never_leaves_partial_files(tmp_path: Path) -> None:
    target = tmp_path / "x.json"
    assert write_once(target, b"1") and not write_once(target, b"1")
    with pytest.raises(FrozenArtifactError):
        write_once(target, b"2")
    assert target.read_bytes() == b"1" and [p.name for p in tmp_path.iterdir()] == ["x.json"]


def test_inner_split_row_and_group() -> None:
    df, g = _fake_train(200)
    ids, y, groups = df["row_id"].tolist(), df["label"].tolist(), g.tolist()
    fit, stop = inner_split(ids, y, groups, fold_id=0, grouped=False)
    assert set(fit).isdisjoint(stop) and len(fit) + len(stop) == 200 and len(stop) == 20
    assert inner_split(ids, y, groups, 0, False) == (fit, stop)
    gfit, gstop = inner_split(ids, y, groups, fold_id=1, grouped=True)
    group_of = dict(zip(ids, groups, strict=True))
    assert {group_of[i] for i in gfit}.isdisjoint({group_of[i] for i in gstop})
