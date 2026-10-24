"""Label-free sizes of the candidate pools for the two open data decisions of D-31 (proposal D-38).

Usage:
    python -X utf8 -I scripts/candidate_pools.py data reproducibility/CANDIDATE_POOLS.json

Pool: ``P_bench`` Train rows of the VietTrust-Eval category, after removing, in order,
  1. the 40 VietTrust-Eval products (all their rows);
  2. every product that shares a product group (D-23, shared description) with a VietTrust-Eval product;
  3. every product holding a VietTrust-Anchor row, so no anchor text is shown to an annotator before the blind
     VietTrust-Live pass (DATA_SPEC §16.3);
  4. (training pool only) rows whose text is an exact or near duplicate (Jaccard ≥ 0.8 of character 5-grams) of a
     VietTrust-Eval test row, so no copy of a test text can enter ReviewInsight training.

Nothing here reads a spam label: the pools are for aspect annotation, whose annotators are blind to spam labels and
whose models never see them (ML_SPEC §16.2). Ratings and platforms are reported because a sampling design may
stratify on them; no sample is drawn by this script.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from reviewtrust.constants import EVAL_CATEGORY
from reviewtrust.data.dedup import dup_key, near_duplicates
from reviewtrust.data.eval_sets import ProtectedRows
from reviewtrust.data.groups import product_groups
from reviewtrust.data.storage import atomic_write, json_bytes
from reviewtrust.data.vispam import load_benchmark


def describe(df: pd.DataFrame) -> dict[str, object]:
    sizes = df.groupby("product_key").size()
    return {"rows": len(df), "products": int(sizes.size),
            "products_with_at_least_5_rows": int((sizes >= 5).sum()),
            "rows_in_products_with_at_least_5_rows": int(sizes[sizes >= 5].sum()),
            "ratings": {str(k): int(v) for k, v in df["rating"].value_counts().sort_index().items()},
            "platforms": {str(k): int(v) for k, v in df["platform"].value_counts().sort_index().items()}}


def main(data: Path, out: Path) -> None:
    train = load_benchmark(data / "raw" / "vispamdetection", with_labels=False)
    groups = product_groups(train)
    protected = ProtectedRows.from_manifests(data / "manifests")
    in_cat = train["product_category"] == EVAL_CATEGORY
    eval_rows = protected.eval_dev | protected.eval_test
    eval_products = set(train.loc[train["row_id"].isin(eval_rows), "product_key"])
    eval_groups = set(groups[train["product_key"].isin(eval_products)])
    group_sharing = set(train.loc[groups.isin(eval_groups), "product_key"]) - eval_products
    anchor_products = set(train.loc[train["row_id"].isin(protected.anchor), "product_key"])
    steps = {"category": describe(train[in_cat])}
    pool = train[in_cat & ~train["product_key"].isin(eval_products)]
    steps["minus_eval_products"] = describe(pool)
    pool = pool[~pool["product_key"].isin(group_sharing)]
    steps["minus_products_sharing_an_eval_group"] = describe(pool)
    pool = pool[~pool["product_key"].isin(anchor_products)]
    steps["minus_products_with_anchor_rows"] = describe(pool)
    # Training pool: the unit is a review, so only the anchor rows themselves are removed (row level).
    rows_pool = train[in_cat & ~train["product_key"].isin(eval_products | group_sharing)
                      & ~train["row_id"].isin(protected.anchor)]
    steps["training_pool_minus_anchor_rows"] = describe(rows_pool)
    test_text = train.loc[train["row_id"].isin(protected.eval_test), "review_text"].tolist()
    test_keys = {dup_key(t) for t in test_text}
    exact = rows_pool["review_text"].map(dup_key).isin(test_keys).to_numpy()
    near = near_duplicates(rows_pool["review_text"].tolist(), test_text, 0.8, min_grams=10)
    near_rows = {i for i, _, _ in near.pairs}
    keep = [not (exact[i] or i in near_rows) for i in range(len(rows_pool))]
    training_pool = rows_pool[keep]
    steps["training_pool_minus_copies_of_eval_test_text"] = describe(training_pool) | {
        "removed_exact": int(exact.sum()), "removed_near_only": len(near_rows - set(exact.nonzero()[0].tolist()))}
    # Design check with Train labels (aggregate only, nothing drawn): does each anchor-exclusion rule shift the
    # spam mix? The anchor sample was stratified by spam label, so both rules are label-correlated.
    labelled = load_benchmark(data / "raw" / "vispamdetection")[["row_id", "label"]].set_index("row_id")["label"]

    def spam_mix(df: pd.DataFrame) -> dict[str, object]:
        lab = labelled.loc[df["row_id"]]
        return {"rows": len(df), "any_spam_share": round(float((lab > 0).mean()), 4),
                "by_label": {str(k): int(v) for k, v in lab.value_counts().sort_index().items()}}

    eligible = train.groupby("product_key")["row_id"].transform("size") >= 5
    base = train[in_cat & eligible & ~train["product_key"].isin(eval_products | group_sharing)]
    design_check = {
        "eligible_pool_before_anchor_exclusion": spam_mix(base),
        "product_level_exclusion_of_anchor_products": spam_mix(base[~base["product_key"].isin(anchor_products)]),
        "row_level_exclusion_of_anchor_rows": spam_mix(base[~base["row_id"].isin(protected.anchor)]),
    }
    report = {"generator": "scripts/candidate_pools.py (VietTrust)", "category": EVAL_CATEGORY,
              "excluded_products": {"eval": len(eval_products), "sharing_an_eval_group": len(group_sharing),
                                    "with_anchor_rows": len(anchor_products - eval_products - group_sharing)},
              "steps": steps,
              "design_check_train_labels_aggregate_only": design_check}
    atomic_write(out, json_bytes(report))
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
