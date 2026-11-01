"""Train-only connected components, identical to scripts/data_facts.py."""

import re
import unicodedata
from typing import Any

import pandas as pd

from reviewtrust.data.errors import SchemaError


def product_groups(train_df: Any) -> Any:
    """Return the frozen algorithm's exact string labels, aligned to input rows."""
    if not {"product_key", "product_description", "split"} <= set(train_df.columns):
        raise SchemaError("Product grouping requires canonical Train columns.")
    if not train_df["split"].eq("train").all():
        raise SchemaError("Product groups are defined on Train only.")
    parent: dict[str, str] = {}

    def find(value: str) -> str:
        while parent.setdefault(value, value) != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    keys = train_df["product_key"].tolist()
    descriptions = train_df["product_description"].tolist()
    if not all(isinstance(value, str) for value in keys + descriptions):
        raise SchemaError("Product grouping requires string keys and descriptions.")
    for key, description in zip(keys, descriptions, strict=True):
        normalized = re.sub(r"\s+", " ", unicodedata.normalize("NFC", description)).strip()
        find("P:" + key)
        if normalized:
            parent[find("P:" + key)] = find("D:" + normalized)
    return pd.Series([find("P:" + key) for key in keys], index=train_df.index, name="product_group")
