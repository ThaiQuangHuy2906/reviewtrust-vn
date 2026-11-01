"""Frozen fold reconstruction and fold-local early-stopping partitions."""

import hashlib
import json
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold, train_test_split

from reviewtrust.data.errors import DataIntegrityError, FrozenArtifactError, SchemaError
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.paths import data_root

FOLD_HASHES = {
    "cv5_row": "4b03b9d003fcaaba8b8ec0f67f9dd6ef1293a3226e01b8839a24a6f293f03213",
    "cv3_row": "75ab7e969cb397602b09856f456e8ca2da57da5375954c046080cc310597d430",
    "gcv5_product": "107ca5ddfc84e7d24e99249572aeff860c50b3f440e411c36c3ca1e20267e75e",
    "gcv3_product": "5e29e0e5424097aa6fca4700f98d55310d26bd0e858f9778fb572c89a5a269d5",
}


def canonical_sha256(obj: object) -> str:
    """Hash canonical UTF-8 JSON, as specified in IMPLEMENTATION_PLAN §4.1."""
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _version() -> None:
    if sklearn.__version__ != "1.9.1":
        raise DataIntegrityError("Fold reconstruction requires scikit-learn 1.9.1.")


def _validate(name: str, mapping: Any) -> dict[str, int]:
    if name not in FOLD_HASHES or not isinstance(mapping, dict) or not mapping:
        raise SchemaError("Invalid fold manifest.")
    maximum = 5 if "5" in name else 3
    for key, value in mapping.items():
        if not isinstance(key, str) or not key.startswith("train:") or not key[6:].isdigit():
            raise SchemaError("Fold manifests contain Train row identifiers only.")
        if type(value) is not int or not 0 <= value < maximum:
            raise SchemaError("Invalid scoring fold identifier.")
    return cast(dict[str, int], mapping)


def make_fold_manifests(train_df: Any, groups: Any) -> dict[str, dict[str, int]]:
    """Reconstruct all four assignments without writing any frozen artifact."""
    _version()
    if not {"row_id", "label", "split"} <= set(train_df.columns):
        raise SchemaError("Fold generation requires canonical labeled Train rows.")
    ids = train_df["row_id"].tolist()
    if ids != [f"train:{index}" for index in range(len(train_df))] or not train_df["split"].eq("train").all():
        raise SchemaError("Fold generation requires original complete Train file order.")
    if not train_df["label"].isin([0, 1, 2, 3]).all():
        raise SchemaError("Invalid four-class labels.")
    if isinstance(groups, pd.Series) and not groups.index.equals(train_df.index):
        raise SchemaError("Product groups are not aligned to Train rows.")
    group_values = np.asarray(groups)
    if group_values.ndim != 1 or len(group_values) != len(ids):
        raise SchemaError("Product groups must align with every Train row.")
    result = {}
    for name in FOLD_HASHES:
        n = 5 if "5" in name else 3
        splitter = (
            StratifiedGroupKFold(n, shuffle=True, random_state=42)
            if name.startswith("gcv")
            else StratifiedKFold(n, shuffle=True, random_state=42)
        )
        assignment = np.full(len(ids), -1, dtype=int)
        for fold, (_, scoring) in enumerate(
            splitter.split(train_df, train_df["label"], group_values)
            if name.startswith("gcv")
            else splitter.split(train_df, train_df["label"])
        ):
            assignment[scoring] = fold
        if np.any(assignment < 0):
            raise SchemaError("A Train row has no scoring fold.")
        result[name] = dict(zip(ids, assignment.tolist(), strict=True))
    return result


def save_manifest(name: str, mapping: dict[str, int], *, directory: Path | None = None) -> str:
    """Write a reconstruction once to an explicit directory outside frozen storage."""
    _validate(name, mapping)
    frozen = (data_root() / "manifests").resolve()
    if directory is None or Path(directory).resolve().is_relative_to(frozen):
        raise FrozenArtifactError("Frozen manifests cannot be generated or replaced.")
    digest = canonical_sha256(mapping)
    document = {
        "manifest": name,
        "rule": "ML_SPEC 5.1; Train file order; seed 42",
        "sklearn_version": sklearn.__version__,
        "assignments_sha256": digest,
        "assignments": mapping,
    }
    write_once(Path(directory) / f"{name}.json", json_bytes(document))
    return digest


def load_manifest(name: str, *, directory: Path | None = None) -> dict[str, int]:
    """Load and check an existing manifest against its frozen assignment hash."""
    if name not in FOLD_HASHES:
        raise SchemaError("Unknown frozen manifest name.")
    root = directory if directory is not None else data_root() / "manifests"
    document = json.loads((root / f"{name}.json").read_text(encoding="utf-8"))
    mapping = _validate(name, document.get("assignments") if isinstance(document, dict) else None)
    digest = canonical_sha256(mapping)
    if digest != FOLD_HASHES[name] or document.get("assignments_sha256") != digest:
        raise DataIntegrityError("Frozen manifest assignments do not match.")
    if document.get("manifest") != name or document.get("sklearn_version") != "1.9.1":
        raise DataIntegrityError("Frozen manifest metadata does not match.")
    return mapping


def inner_split(
    fit_row_ids: list[str],
    labels: list[int],
    groups: list[str],
    fold_id: int,
    grouped: bool,
) -> tuple[list[str], list[str]]:
    """Use the prescribed 10% row split or first product-disjoint 10-fold split."""
    _version()
    if (
        type(fold_id) is not int
        or fold_id < 0
        or not fit_row_ids
        or len(set(fit_row_ids)) != len(fit_row_ids)
        or not len(fit_row_ids) == len(labels) == len(groups)
    ):
        raise SchemaError("Invalid inner-split inputs.")
    if any(not key.startswith("train:") for key in fit_row_ids) or any(
        label not in range(4) for label in labels
    ):
        raise SchemaError("Inner splits require labeled Train rows.")
    indices = np.arange(len(fit_row_ids))
    if grouped:
        fit, stop = next(
            StratifiedGroupKFold(10, shuffle=True, random_state=1000 + fold_id).split(indices, labels, groups)
        )
    else:
        fit, stop = train_test_split(indices, test_size=0.1, stratify=labels, random_state=1000 + fold_id)
    return [fit_row_ids[int(i)] for i in fit], [fit_row_ids[int(i)] for i in stop]
