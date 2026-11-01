"""Private corpus checks report aggregate counts only, with held-out labels closed."""

import pytest

from reviewtrust.data.groups import product_groups
from reviewtrust.data.visd4sa import load_visd4sa, verify_visd4sa
from reviewtrust.data.vispam import load_benchmark, load_raw, verify_fingerprints
from reviewtrust.paths import data_root

pytestmark = pytest.mark.data


@pytest.fixture
def corpus_root():
    root = data_root()
    if not (root / "raw/vispamdetection/dataset/full_meta_data.zip").exists():
        pytest.skip("Private corpora are not installed.")
    return root


def test_registered_hashes_counts_and_train_groups(corpus_root):
    root = corpus_root / "raw/vispamdetection"
    verify_fingerprints(root)
    train = load_benchmark(root)
    assert len(train) == 14284
    counts = train["label"].value_counts().sort_index().tolist()
    assert counts == [10507, 211, 1103, 2463]
    grouped = train.assign(product_group=product_groups(train))
    assert int(train["product_key"].nunique()) == 1684
    assert int(grouped["product_group"].nunique()) == 1637
    assert int(grouped.groupby("product_group")["product_key"].nunique().max()) == 19
    assert int(grouped.groupby("product_group").size().max()) == 133
    assert len(load_raw(root)) == 14306
    held_out = load_benchmark(root, splits=("dev", "test"), with_labels=False)
    assert held_out.groupby("split", sort=False).size().tolist() == [1589, 3963]
    assert not {"label", "label_binary"} & set(held_out.columns)


def test_uit_counts_without_test_labels_and_train_annotations(corpus_root):
    root = corpus_root / "raw/UIT-ViSD4SA"
    assert verify_visd4sa(root) == {"train": 7785, "dev": 1112, "test": 2225}
    comments = load_visd4sa(root, "train")
    assert len(comments) == 7785
    assert sum(len(comment.spans) for comment in comments) == 24771
    assert sum(comment.invalid_spans for comment in comments) == 81
    assert sum(not comment.pairs for comment in comments) == 160
