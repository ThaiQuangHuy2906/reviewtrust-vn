"""Create the four frozen fold manifests of ML_SPEC §5.1 (ROADMAP D04) and publish their hashes.

Usage:
    python -X utf8 -I scripts/make_folds.py data/raw/vispamdetection data/manifests reproducibility/folds.md

Reads ``P_bench`` Train only (hash-checked), builds the product groups of D-23, writes ``<name>.json`` once into
the private manifest directory (an existing manifest with different content stops the run) and writes the
public summary: rule, SHA-256 of the row → fold mapping, scikit-learn version and class supports per scoring fold.
The group supports must equal ``group_fold_support`` in ``reproducibility/DATA_FACTS.json``; otherwise the run
stops before anything is written. Prints counts and hashes only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import sklearn

from reviewtrust.data.errors import DataIntegrityError
from reviewtrust.data.groups import group_summary, product_groups
from reviewtrust.data.manifests import (
    MANIFEST_SPECS,
    canonical_sha256,
    fold_supports,
    groups_split_across_folds,
    make_fold_manifests,
    save_manifest,
)
from reviewtrust.data.storage import atomic_write
from reviewtrust.data.vispam import load_benchmark

PINNED_SKLEARN = "1.9.1"


def main(repo: Path, out_dir: Path, summary_path: Path) -> None:
    """Build, check, freeze and summarize the fold manifests."""
    if sklearn.__version__ != PINNED_SKLEARN:
        raise SystemExit(f"scikit-learn {sklearn.__version__} != pinned {PINNED_SKLEARN}; folds could differ")
    root = Path(__file__).resolve().parents[1]
    facts = json.loads((root / "reproducibility" / "DATA_FACTS.json").read_text(encoding="utf-8"))
    train = load_benchmark(repo)
    groups = product_groups(train)
    manifests = make_fold_manifests(train, groups)
    labels = dict(zip(train["row_id"], train["label"].astype(int), strict=True))
    group_of = dict(zip(train["row_id"], groups, strict=True))
    rows = []
    for name, (k, grouped) in MANIFEST_SPECS.items():
        supports = fold_supports(manifests[name], labels, k)
        if grouped:
            if supports != facts["group_fold_support"][f"gcv{k}"]:
                raise DataIntegrityError(
                    f"{name}: supports differ from DATA_FACTS.json; fix the code, not the facts"
                )
            if groups_split_across_folds(manifests[name], group_of):
                raise DataIntegrityError(f"{name}: a product group spans two folds")
        rows.append((name, k, grouped, canonical_sha256(manifests[name]), supports))
    for name, *_ in rows:
        save_manifest(name, manifests[name], out_dir)
    summary = group_summary(train, groups)
    lines = [
        "# Fold manifests (ROADMAP D04)",
        "",
        "Frozen once on `P_bench` Train (14,284 rows, file order) by `scripts/make_folds.py`; never regenerated. "
        "The manifests themselves (row ID → fold) are private in `data/manifests/`; this file holds only their "
        "hashes and class supports. SHA-256 = canonical JSON of the row → fold mapping "
        "(`reviewtrust.data.manifests.canonical_sha256`).",
        "",
        f"- scikit-learn {sklearn.__version__}, `shuffle=True`, `random_state=42` (ML_SPEC §5.1).",
        f"- Product groups (D-23): {summary['groups']:,} groups for {summary['products']:,} products; "
        f"{summary['multi_product_groups']} groups hold several products "
        f"(max {summary['max_products_per_group']} products, {summary['max_rows_per_group']} rows).",
        "- Group manifests: no product group spans two folds; supports equal `group_fold_support` in "
        "`reproducibility/DATA_FACTS.json` (checked by the script and by `tests/test_data_real.py`).",
        "",
        "| Manifest | Splitter | Folds | Assignments SHA-256 | Scoring-fold supports (NO / S1 / S2 / S3) |",
        "|---|---|---:|---|---|",
    ]
    for name, k, grouped, digest, supports in rows:
        splitter = "StratifiedGroupKFold (product groups)" if grouped else "StratifiedKFold"
        cells = "; ".join("/".join(str(x) for x in fold) for fold in supports)
        lines.append(f"| `{name}` | {splitter} | {k} | `{digest}` | {cells} |")
    lines += [
        "",
        "Inner early-stopping splits (ML_SPEC §5.4) are regenerated at run time by "
        "`reviewtrust.data.manifests.inner_split` with the same pinned scikit-learn version.",
        "",
    ]
    atomic_write(summary_path, "\n".join(lines).encode("utf-8"))
    print(
        json.dumps(
            {name: {"sha256": digest, "supports": supports} for name, _, _, digest, supports in rows},
            indent=1,
        )
    )


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
