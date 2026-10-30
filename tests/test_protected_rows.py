"""Protect display samples without changing the official training population."""

import pandas as pd
import pytest

from reviewtrust.data.errors import DataIntegrityError, SchemaError
from reviewtrust.data.eval_sets import ProtectedRows, exclude_eval_rows, load_eval_manifest


@pytest.fixture
def rows():
    return ProtectedRows(
        frozenset({"synthetic:dev"}), frozenset({"synthetic:test"}), frozenset({"synthetic:anchor"})
    )


def test_filter_is_a_copy_and_cannot_bypass_unfinished_subsets(rows):
    frame = pd.DataFrame(
        {"row_id": ["synthetic:dev", "synthetic:test", "synthetic:anchor", "synthetic:other"]}
    )
    assert len(exclude_eval_rows(frame, (), protected=rows)) == 1
    assert len(frame) == 4
    result = exclude_eval_rows(
        frame, (), protected=rows, completed={"eval_dev": True, "eval_test": False, "live_anchor": False}
    )
    assert result["row_id"].tolist() == ["synthetic:dev", "synthetic:other"]
    assert (
        len(
            exclude_eval_rows(
                frame,
                (),
                protected=rows,
                completed={"eval_dev": True, "eval_test": True, "live_anchor": True},
            )
        )
        == 4
    )


def test_filter_fails_closed(rows, tmp_path, monkeypatch):
    frame = pd.DataFrame({"row_id": ["synthetic:other"]})
    monkeypatch.setenv("VIETTRUST_DATA", str(tmp_path))
    with pytest.raises(FileNotFoundError):
        exclude_eval_rows(frame)
    with pytest.raises(SchemaError):
        exclude_eval_rows(pd.DataFrame({"text": ["Tự viết"]}), protected=rows)


def test_manifest_rejects_wrong_bytes(tmp_path):
    folder = tmp_path / "manifests"
    folder.mkdir()
    (folder / "viettrust_eval.json").write_text("[]", encoding="utf-8")
    with pytest.raises(DataIntegrityError):
        load_eval_manifest(tmp_path)
