"""D04 checks: order, group isolation, frozen storage and deterministic inner splits."""

import importlib
import json

import pandas as pd
import pytest

from reviewtrust.data.errors import FrozenArtifactError, SchemaError


def training_rows():
    return pd.DataFrame(
        {
            "row_id": [f"train:{i}" for i in range(240)],
            "split": ["train"] * 240,
            "label": [i % 4 for i in range(240)],
        }
    )


def test_four_manifests_keep_every_row_and_product_group_in_one_fold():
    module = importlib.import_module("reviewtrust.data.manifests")
    frame = training_rows()
    groups = pd.Series([f"group:{i // 4}" for i in range(len(frame))])
    manifests = module.make_fold_manifests(frame, groups)
    assert set(manifests) == {"cv5_row", "cv3_row", "gcv5_product", "gcv3_product"}
    assert manifests == module.make_fold_manifests(frame, groups)
    for name, mapping in manifests.items():
        assert list(mapping) == frame["row_id"].tolist()
        n = 5 if "5" in name else 3
        assert set(mapping.values()) == set(range(n))
        if name.startswith("gcv"):
            assigned = pd.DataFrame({"group": groups, "fold": list(mapping.values())})
            assert int(assigned.groupby("group")["fold"].nunique().max()) == 1
    with pytest.raises(SchemaError):
        module.make_fold_manifests(frame.iloc[::-1], groups.iloc[::-1])


@pytest.mark.parametrize("grouped", [False, True])
def test_inner_split_is_seeded_complete_and_group_disjoint(grouped):
    module = importlib.import_module("reviewtrust.data.manifests")
    frame = training_rows()
    ids = frame["row_id"].tolist()
    labels = frame["label"].tolist()
    groups = [f"group:{i // 4}" for i in range(len(frame))]
    fit, stop = module.inner_split(ids, labels, groups, fold_id=1, grouped=grouped)
    assert (fit, stop) == module.inner_split(ids, labels, groups, fold_id=1, grouped=grouped)
    assert set(fit).isdisjoint(stop)
    assert set(fit) | set(stop) == set(ids)
    assert len(stop) == 24
    if grouped:
        by_row = dict(zip(ids, groups, strict=True))
        assert {by_row[key] for key in fit}.isdisjoint({by_row[key] for key in stop})
    else:
        assert all(labels[ids.index(key)] in range(4) for key in stop)


def test_save_manifest_requires_temporary_output_and_never_overwrites(tmp_path, monkeypatch):
    module = importlib.import_module("reviewtrust.data.manifests")
    monkeypatch.setenv("VIETTRUST_DATA", str(tmp_path / "private"))
    mapping = {f"train:{i}": i % 3 for i in range(12)}
    frozen = tmp_path / "private/manifests"
    with pytest.raises(FrozenArtifactError):
        module.save_manifest("cv3_row", mapping, directory=frozen)
    out = tmp_path / "temporary"
    digest = module.save_manifest("cv3_row", mapping, directory=out)
    assert len(digest) == 64
    assert json.loads((out / "cv3_row.json").read_text(encoding="utf-8"))["assignments"] == mapping
    with pytest.raises(FrozenArtifactError):
        module.save_manifest("cv3_row", mapping, directory=out)


@pytest.mark.parametrize("invalid", [{"test:0": 0}, {"train:0": True}, {"train:0": 3}, {}])
def test_manifest_writer_rejects_invalid_rows_and_fold_ids(tmp_path, invalid):
    module = importlib.import_module("reviewtrust.data.manifests")
    with pytest.raises(SchemaError):
        module.save_manifest("cv3_row", invalid, directory=tmp_path)
