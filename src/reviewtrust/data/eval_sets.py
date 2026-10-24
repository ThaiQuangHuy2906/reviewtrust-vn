"""VietTrust-Eval, VietTrust-Swap and VietTrust-Anchor manifests (DATA_SPEC §14, §16) and the blindness
filter.

The manifests were written by ``scripts/insight_data_facts.py``; their recorded hashes are SHA-256 of the file
bytes, so they are checked on bytes, never re-serialized. :func:`exclude_eval_rows` must wrap every display of
labelled Train examples (EDA example tables, n-grams with examples, error-analysis samples) until the
corresponding annotation pass has ended (AGENTS rule 7).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from reviewtrust.constants import EVAL_CATEGORY
from reviewtrust.data.errors import DataIntegrityError, SchemaError
from reviewtrust.data.fingerprints import SAMPLE_MANIFESTS, check_digest, sha256_bytes

EVAL_SEED = 2026
EVAL_MIN_TRAIN_ROWS = 5
EVAL_N_PRODUCTS = 40
EVAL_N_DEV = 10


def _load_verified(path: Path, name: str, verify: bool) -> list[dict[str, str]]:
    data = Path(path).read_bytes()
    if verify:
        check_digest(f"{name} manifest", sha256_bytes(data), SAMPLE_MANIFESTS[name])
    rows = json.loads(data.decode("utf-8"))
    if not isinstance(rows, list) or not all(isinstance(r, dict) and "row_id" in r for r in rows):
        raise SchemaError(f"{name}: expected a list of objects with row_id")
    return rows


def load_eval_manifest(path: Path, verify: bool = True) -> list[dict[str, str]]:
    """Rows of VietTrust-Eval: ``{"row_id", "subset"}`` with subset ``dev`` or ``test`` (DATA_SPEC §14.2)."""
    return _load_verified(path, "viettrust_eval", verify)


def load_swap_manifest(path: Path, verify: bool = True) -> list[dict[str, str]]:
    """VietTrust-Swap pairs: ``{"row_id", "subset", "target_product_key"}`` (DATA_SPEC §14.6)."""
    return _load_verified(path, "viettrust_swap", verify)


def load_anchor_manifest(path: Path, verify: bool = True) -> list[dict[str, str]]:
    """VietTrust-Anchor rows ``{"row_id"}`` in shuffled sample order (DATA_SPEC §16.2)."""
    return _load_verified(path, "viettrust_anchor", verify)


def sample_product_order(
    train_df: pd.DataFrame, eval_rows: Iterable[dict[str, str]] | None = None
) -> list[str]:
    """Recompute the 40 sampled product keys in sample order (``product_index`` 0-39; 0-9 = dev).

    Same sampler as ``scripts/insight_data_facts.py``. If ``eval_rows`` (the loaded manifest) is given, the
    order is checked against it: same product set, and the first 10 products are exactly the dev products.
    """
    pool = train_df[train_df["product_category"] == EVAL_CATEGORY]
    size = pool.groupby("product_key").size()
    eligible = sorted(size[size >= EVAL_MIN_TRAIN_ROWS].index)
    rng = np.random.default_rng(EVAL_SEED)
    chosen = [
        str(k) for k in rng.choice(np.array(eligible, dtype=object), size=EVAL_N_PRODUCTS, replace=False)
    ]
    if eval_rows is not None:
        key_of = dict(zip(train_df["row_id"], train_df["product_key"], strict=True))
        by_subset: dict[str, set[str]] = {"dev": set(), "test": set()}
        for row in eval_rows:
            by_subset[row["subset"]].add(key_of[row["row_id"]])
        if by_subset["dev"] != set(chosen[:EVAL_N_DEV]) or by_subset["test"] != set(chosen[EVAL_N_DEV:]):
            raise DataIntegrityError("recomputed VietTrust-Eval product order does not match the manifest")
    return chosen


@dataclass(frozen=True)
class ProtectedRows:
    """Row IDs that labelled-example displays must not show (AGENTS rule 7, DATA_SPEC §14.3, §16.3)."""

    eval_dev: frozenset[str]
    eval_test: frozenset[str]
    anchor: frozenset[str]

    @classmethod
    def from_manifests(cls, directory: Path, verify: bool = True) -> ProtectedRows:
        """Load the three private manifests from ``directory`` (normally ``data/manifests``)."""
        directory = Path(directory)
        ev = load_eval_manifest(directory / "viettrust_eval.json", verify)
        an = load_anchor_manifest(directory / "viettrust_anchor.json", verify)
        return cls(
            frozenset(r["row_id"] for r in ev if r["subset"] == "dev"),
            frozenset(r["row_id"] for r in ev if r["subset"] == "test"),
            frozenset(r["row_id"] for r in an),
        )

    def rows(self, subsets: Iterable[str] = ("dev", "test"), include_anchor: bool = True) -> frozenset[str]:
        """Union of the protected row IDs for the given Eval subsets, plus the anchor rows by default."""
        chosen = set(subsets)
        unknown = chosen - {"dev", "test"}
        if unknown:
            raise ValueError(f"unknown subsets {sorted(unknown)}")
        out: set[str] = set()
        if "dev" in chosen:
            out |= self.eval_dev
        if "test" in chosen:
            out |= self.eval_test
        if include_anchor:
            out |= self.anchor
        return frozenset(out)


def exclude_eval_rows(
    df: pd.DataFrame,
    protected: ProtectedRows,
    subsets: Iterable[str] = ("dev", "test"),
    include_anchor: bool = True,
) -> pd.DataFrame:
    """Drop VietTrust-Eval rows of ``subsets`` and, by default, VietTrust-Anchor rows from a display frame.

    Dev rows may be shown again only after dev annotation ends, test rows after test annotation ends, anchor
    rows after the VietTrust-Live pass (A06). Use the defaults until then.
    """
    blocked = protected.rows(subsets, include_anchor)
    return df[~df["row_id"].isin(blocked)]
