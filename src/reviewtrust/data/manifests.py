"""Fold manifests (ML_SPEC §5.1), the inner early-stopping split (§5.4) and canonical hashing.

Manifests map ``row_id`` to a fold number for ``P_bench`` Train only. They are created once with the pinned
scikit-learn version, stored privately and never regenerated (IMPLEMENTATION_PLAN D04); only their SHA-256 and
aggregate supports are published (``reproducibility/folds.md``).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold, train_test_split

from reviewtrust.data.errors import DataIntegrityError, SchemaError
from reviewtrust.data.storage import json_bytes, write_once

FOLD_SEED = 42
MANIFEST_SPECS: Mapping[str, tuple[int, bool]] = {
    "cv5_row": (5, False),
    "cv3_row": (3, False),
    "gcv5_product": (5, True),
    "gcv3_product": (3, True),
}
"""name → (number of folds, grouped by product group)."""


def canonical_sha256(obj: object) -> str:
    """SHA-256 of canonical JSON (sorted keys, compact separators, UTF-8, ``ensure_ascii=False``)."""
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_fold_manifests(train_df: pd.DataFrame, groups: pd.Series) -> dict[str, dict[str, int]]:
    """Build the four frozen fold manifests of ML_SPEC §5.1 from Train rows in file order.

    ``train_df`` needs ``row_id`` and ``label``; ``groups`` holds the :func:`product_groups` labels aligned
    with it. The splitters receive the rows in file order exactly as ``scripts/data_facts.py`` did.
    """
    if len(train_df) != len(groups):
        raise SchemaError("groups must align with train_df")
    if not train_df["row_id"].str.startswith("train:").all():
        raise SchemaError("fold manifests are built on P_bench Train rows only")
    y = train_df["label"].to_numpy()
    x = np.zeros((len(y), 1))
    row_ids = train_df["row_id"].tolist()
    out: dict[str, dict[str, int]] = {}
    for name, (k, grouped) in MANIFEST_SPECS.items():
        assign = np.full(len(y), -1, dtype=int)
        if grouped:
            splitter = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=FOLD_SEED)
            splits = splitter.split(x, y, groups.to_numpy())
        else:
            splits = StratifiedKFold(n_splits=k, shuffle=True, random_state=FOLD_SEED).split(x, y)
        for fold, (_, score_idx) in enumerate(splits):
            assign[score_idx] = fold
        if (assign < 0).any():
            raise SchemaError(f"{name}: some rows got no fold")
        out[name] = dict(zip(row_ids, assign.tolist(), strict=True))
    return out


def fold_supports(assignments: Mapping[str, int], labels: Mapping[str, int], k: int) -> list[list[int]]:
    """Class counts (order NO/S1/S2/S3) of each scoring fold; aggregate only, safe to publish."""
    counts = [[0, 0, 0, 0] for _ in range(k)]
    for row_id, fold in assignments.items():
        counts[fold][labels[row_id]] += 1
    return counts


def groups_split_across_folds(assignments: Mapping[str, int], groups: Mapping[str, str]) -> int:
    """Number of product groups whose rows fall in more than one fold (must be 0 for group manifests)."""
    seen: dict[str, set[int]] = {}
    for row_id, fold in assignments.items():
        seen.setdefault(groups[row_id], set()).add(fold)
    return sum(len(f) > 1 for f in seen.values())


def manifest_document(name: str, assignments: Mapping[str, int]) -> dict[str, object]:
    """File content of a fold manifest; ``assignments_sha256`` covers the row → fold mapping only."""
    k = MANIFEST_SPECS[name][0]
    return {
        "manifest": name,
        "rule": f"{'StratifiedGroupKFold' if MANIFEST_SPECS[name][1] else 'StratifiedKFold'}"
        f"(n_splits={k}, shuffle=True, random_state={FOLD_SEED}) on P_bench Train in file order",
        "sklearn_version": sklearn.__version__,
        "assignments_sha256": canonical_sha256(dict(assignments)),
        "assignments": dict(assignments),
    }


def save_manifest(name: str, assignments: Mapping[str, int], directory: Path) -> str:
    """Write ``<directory>/<name>.json`` once and return the assignments hash; refuse different content."""
    doc = manifest_document(name, assignments)
    write_once(Path(directory) / f"{name}.json", json_bytes(doc))
    return str(doc["assignments_sha256"])


def load_manifest(name: str, directory: Path, expected_sha256: str | None = None) -> dict[str, int]:
    """Read a fold manifest, recompute its hash and compare with the stored one and ``expected_sha256``."""
    doc = json.loads((Path(directory) / f"{name}.json").read_text(encoding="utf-8"))
    assignments = {str(k): int(v) for k, v in doc["assignments"].items()}
    actual = canonical_sha256(assignments)
    for label, want in (("stored", doc.get("assignments_sha256")), ("expected", expected_sha256)):
        if want is not None and actual != want:
            raise DataIntegrityError(f"fold manifest {name}: hash {actual} != {label} {want}")
    return assignments


def inner_split(
    fit_row_ids: Sequence[str], labels: Sequence[int], groups: Sequence[str], fold_id: int, grouped: bool
) -> tuple[list[str], list[str]]:
    """Hold out 10% of a fitting partition for early stopping (ML_SPEC §5.4); returns ``(fit, stop)`` row IDs.

    Row manifests: ``train_test_split(test_size=0.1, stratify=labels, random_state=1000 + fold_id)``.
    Group manifests: first fold of ``StratifiedGroupKFold(10, shuffle=True, random_state=1000 + fold_id)``.
    """
    ids = np.asarray(fit_row_ids, dtype=object)
    y = np.asarray(labels)
    seed = 1000 + fold_id
    if grouped:
        splitter = StratifiedGroupKFold(n_splits=10, shuffle=True, random_state=seed)
        fit_idx, stop_idx = next(
            iter(splitter.split(np.zeros((len(y), 1)), y, np.asarray(groups, dtype=object)))
        )
        return ids[fit_idx].tolist(), ids[stop_idx].tolist()
    fit_ids, stop_ids = train_test_split(ids, test_size=0.1, stratify=y, random_state=seed)
    return list(fit_ids), list(stop_ids)
