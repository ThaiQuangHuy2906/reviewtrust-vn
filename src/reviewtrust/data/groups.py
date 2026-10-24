"""Product groups for group cross-validation (DATA_SPEC §6, ML_SPEC §5.1, decision D-23).

A group is a connected component of product keys that share a normalized description (NFC, whitespace
collapsed). The union-find below and its string labels are copied from ``scripts/data_facts.py`` on purpose:
``StratifiedGroupKFold`` orders groups by their labels, so any other labelling would give different folds
than the supports recorded in ``reproducibility/DATA_FACTS.json``. Group labels contain description text, so
they never leave memory; manifests store only row IDs and fold numbers.
"""

from __future__ import annotations

import re
import unicodedata

import pandas as pd


def normalize_description(text: str) -> str:
    """NFC, every whitespace run collapsed to one space, ends stripped (the D-23 grouping key)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def product_groups(train_df: pd.DataFrame) -> pd.Series:
    """Group label of every row of ``train_df`` (canonical columns ``product_key``, ``product_description``).

    Rows keep their order and index. The labels are the union-find roots of ``scripts/data_facts.py``
    (``"P:<product key>"`` or ``"D:<normalized description>"``).
    """
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    keys = train_df["product_key"].tolist()
    descriptions = [normalize_description(d) for d in train_df["product_description"].tolist()]
    for key, desc in zip(keys, descriptions, strict=True):
        find("P:" + key)
        if desc:
            parent[find("P:" + key)] = find("D:" + desc)
    return pd.Series([find("P:" + key) for key in keys], index=train_df.index, name="product_group")


def group_summary(train_df: pd.DataFrame, groups: pd.Series) -> dict[str, int]:
    """Aggregate counts of DATA_SPEC §6: groups, multi-product groups and their size (no text, no keys)."""
    frame = pd.DataFrame({"p": train_df["product_key"].to_numpy(), "g": groups.to_numpy()})
    products_per_group = frame.groupby("g")["p"].nunique()
    rows_per_group = frame["g"].value_counts()
    multi = products_per_group[products_per_group > 1]
    return {
        "products": int(frame["p"].nunique()),
        "groups": int(products_per_group.size),
        "multi_product_groups": int(multi.size),
        "products_in_multi_product_groups": int(multi.sum()),
        "rows_in_multi_product_groups": int(rows_per_group[multi.index].sum()),
        "max_products_per_group": int(products_per_group.max()),
        "max_rows_per_group": int(rows_per_group.max()),
    }
