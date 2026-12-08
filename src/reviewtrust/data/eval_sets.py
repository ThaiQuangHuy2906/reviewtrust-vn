"""Frozen sample manifests and protected display rows for A02."""

import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from zipfile import ZipFile

import numpy as np
import pandas as pd

from reviewtrust.data.errors import SchemaError
from reviewtrust.data.fingerprints import SAMPLE_HASHES, verify_corpora, verify_digest
from reviewtrust.paths import data_root


def _manifest(name: str, data_dir: Path | None) -> list[dict[str, Any]]:
    root = data_dir if data_dir is not None else data_root()
    content = (root / "manifests" / f"viettrust_{name}.json").read_bytes()
    verify_digest(content, SAMPLE_HASHES[name])
    records: Any = json.loads(content)
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        raise SchemaError("Invalid sample manifest schema.")
    ids = [row.get("row_id") for row in records]
    if not all(isinstance(row_id, str) and row_id.startswith("train:") for row_id in ids):
        raise SchemaError("Sample manifest contains a non-Train identifier.")
    if len(ids) != len(set(ids)):
        raise SchemaError("Sample manifest has duplicate identifiers.")
    return cast(list[dict[str, Any]], records)


def load_eval_manifest(data_dir: Path | None = None) -> list[dict[str, Any]]:
    """Read the frozen Eval manifest after checking its byte hash."""
    return _manifest("eval", data_dir)


def load_swap_manifest(data_dir: Path | None = None) -> list[dict[str, Any]]:
    """Read the frozen Swap manifest after checking its byte hash."""
    return _manifest("swap", data_dir)


def load_anchor_manifest(data_dir: Path | None = None) -> list[dict[str, Any]]:
    """Read the frozen Anchor manifest after checking its byte hash."""
    return _manifest("anchor", data_dir)


def annotation_train(data_dir: Path, *, metadata_only: bool = False) -> Any:
    """Read only raw Train fields needed by A02, without labels or clean columns."""
    verify_corpora(data_dir)
    source = data_dir / "raw/vispamdetection/dataset/full_meta_data.zip"
    with ZipFile(source) as zipped:
        frame = pd.read_csv(
            io.BytesIO(zipped.read("full_meta_data/preprocessed/train.csv")),
            keep_default_na=False,
            usecols=["link", "category"] if metadata_only else ["link", "comment", "category", "product_name"],
        )
    frame["row_id"] = [f"train:{index}" for index in range(len(frame))]
    frame["product_key"] = frame["link"].str.split("?").str[0].str.strip()
    return frame


def sample_product_order(data_dir: Path | None = None) -> list[str]:
    """Reproduce product indices and require exact agreement with frozen Eval rows."""
    root = data_dir if data_dir is not None else data_root()
    frame = annotation_train(root, metadata_only=True)
    pool = frame.loc[frame["category"] == "Điện Thoai - Máy Tính"]
    sizes = pool.groupby("product_key").size()
    eligible = sorted(sizes[sizes >= 5].index)
    chosen = [
        str(key)
        for key in np.random.default_rng(2026).choice(
            np.array(eligible, dtype=object),
            size=40,
            replace=False,
        )
    ]
    subsets = {key: "dev" if index < 10 else "test" for index, key in enumerate(chosen)}
    actual = [
        {"row_id": row.row_id, "subset": subsets[row.product_key]}
        for row in pool.itertuples()
        if row.product_key in subsets
    ]
    if actual != load_eval_manifest(root):
        raise SchemaError("Product sampling does not reproduce the frozen manifest.")
    return chosen


@dataclass(frozen=True)
class ProtectedRows:
    """Private identities used only to suppress unfinished annotation examples."""

    eval_dev: frozenset[str]
    eval_test: frozenset[str]
    anchor: frozenset[str]

    @classmethod
    def from_manifests(cls, data_dir: Path | None = None) -> "ProtectedRows":
        """Fail closed if a required private manifest is absent or corrupt."""
        evaluation = load_eval_manifest(data_dir)
        return cls(
            frozenset(row["row_id"] for row in evaluation if row["subset"] == "dev"),
            frozenset(row["row_id"] for row in evaluation if row["subset"] == "test"),
            frozenset(row["row_id"] for row in load_anchor_manifest(data_dir)),
        )


def exclude_eval_rows(
    df: Any,
    subsets: tuple[str, ...] = ("dev", "test"),
    *,
    protected: ProtectedRows | None = None,
    completed: dict[str, bool] | None = None,
) -> Any:
    """Filter display copies only; unfinished subsets always remain protected.

    ``subsets`` can additionally hide completed Eval subsets. Passing an empty
    tuple never exposes an unfinished subset. Anchor stays hidden until A06 ends.
    """
    if not set(subsets) <= {"dev", "test"}:
        raise SchemaError("Unknown protected subset.")
    rows = protected if protected is not None else ProtectedRows.from_manifests()
    done = completed or {}
    if any(type(value) is not bool for value in done.values()):
        raise SchemaError("Annotation completion states must be booleans.")
    hidden: set[str] = set()
    for subset, identities in (("dev", rows.eval_dev), ("test", rows.eval_test)):
        if subset in subsets or not done.get(f"eval_{subset}", False):
            hidden.update(identities)
    if not done.get("live_anchor", False):
        hidden.update(rows.anchor)
    if "row_id" not in df.columns:
        raise SchemaError("Display filtering requires row identities.")
    return df.loc[~df["row_id"].isin(hidden)].copy()
