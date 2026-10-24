"""Integration checks on the private research data (``pytest -m data``; skipped in CI).

Only counts and hashes are compared, never row content. Dev and Test are loaded without labels.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from reviewtrust.data.eval_sets import (
    ProtectedRows,
    exclude_eval_rows,
    load_eval_manifest,
    sample_product_order,
)
from reviewtrust.data.groups import group_summary, product_groups
from reviewtrust.data.manifests import fold_supports, groups_split_across_folds, make_fold_manifests
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark, load_raw, raw_only_mask, verify_fingerprints

pytestmark = pytest.mark.data
MANIFESTS = Path(__file__).resolve().parents[1] / "data" / "manifests"


@pytest.fixture(scope="module")
def train(vispam_repo: Path):  # type: ignore[no-untyped-def]
    return load_benchmark(vispam_repo)


def test_fingerprints(vispam_repo: Path) -> None:
    assert len(verify_fingerprints(vispam_repo)) == 9


def test_benchmark_counts(vispam_repo: Path, train, data_facts: dict) -> None:  # type: ignore[no-untyped-def]
    counts = data_facts["counts_paper_population"]
    assert len(train) == counts["train"]["total"] == 14284
    assert train["label"].value_counts().sort_index().tolist() == [10507, 211, 1103, 2463]
    other = load_benchmark(vispam_repo, splits=("dev", "test"), with_labels=False)
    assert "label" not in other.columns
    assert other["split"].value_counts().to_dict() == {"test": 3963, "dev": 1589}


def test_raw_population_and_34_rows(vispam_repo: Path) -> None:
    splits = ("train", "dev", "test")
    raw = load_raw(vispam_repo, splits=splits, with_labels=False)
    bench = load_benchmark(vispam_repo, splits=splits, with_labels=False)
    assert len(raw) == 19870
    by_split = raw_only_mask(raw, bench).groupby(raw["split"]).sum().to_dict()
    assert by_split == {"dev": 1, "test": 11, "train": 22}


def test_product_groups(train, data_facts: dict) -> None:  # type: ignore[no-untyped-def]
    summary = group_summary(train, product_groups(train))
    expected = data_facts["product_groups"]
    assert summary["products"] == data_facts["paper_train_products"] == 1684
    for key in ("groups", "multi_product_groups", "products_in_multi_product_groups",
                "rows_in_multi_product_groups", "max_products_per_group", "max_rows_per_group"):
        assert summary[key] == expected[key], key


def test_group_fold_supports_match_data_facts(train, data_facts: dict) -> None:  # type: ignore[no-untyped-def]
    groups = product_groups(train)
    manifests = make_fold_manifests(train, groups)
    labels = dict(zip(train["row_id"], train["label"].astype(int), strict=True))
    group_of = dict(zip(train["row_id"], groups, strict=True))
    for name, k, key in (("gcv3_product", 3, "gcv3"), ("gcv5_product", 5, "gcv5")):
        assert fold_supports(manifests[name], labels, k) == data_facts["group_fold_support"][key]
        assert groups_split_across_folds(manifests[name], group_of) == 0


def test_eval_sample_order_and_filter(train) -> None:  # type: ignore[no-untyped-def]
    if not (MANIFESTS / "viettrust_eval.json").is_file():
        pytest.skip("manifests not available")
    rows = load_eval_manifest(MANIFESTS / "viettrust_eval.json")
    order = sample_product_order(train, rows)
    assert len(order) == 40 and len(set(order)) == 40
    protected = ProtectedRows.from_manifests(MANIFESTS)
    assert (len(protected.eval_dev), len(protected.eval_test), len(protected.anchor)) == (84, 302, 167)
    shown = exclude_eval_rows(train, protected)
    assert len(shown) == len(train) - 386 - 167


def test_visd4sa_counts(visd4sa_repo: Path, insight_facts: dict) -> None:
    for split in ("train", "dev", "test"):
        comments = load_visd4sa(visd4sa_repo, split)
        assert len(comments) == insight_facts["visd4sa_comments"][split]
        assert sum(c.invalid_spans for c in comments) == insight_facts["visd4sa_invalid_span_offsets"][split]
        assert sum(len(c.spans) for c in comments) == insight_facts["visd4sa_spans"][split]
        assert sum(not c.spans for c in comments) == insight_facts["visd4sa_comments_without_span"][split]
    train = load_visd4sa(visd4sa_repo, "train")
    conflicting = sum(len(c.pairs) > len({p.split("#")[0] for p in c.pairs}) for c in train)
    assert conflicting == insight_facts["visd4sa_train_comments_with_conflicting_polarity"] == 515
