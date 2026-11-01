"""Synthetic boundary checks for D03; no corpus text is stored here."""

import hashlib
import importlib
import json
from zipfile import ZipFile

import pandas as pd
import pytest

from reviewtrust.data import fingerprints
from reviewtrust.data.errors import DataIntegrityError, SchemaError


def synthetic_rows():
    return pd.DataFrame(
        {
            "link": ["https://tiki.vn/p1?x=1", " https://shopee.vn/p2 "],
            "rating": [5, 4],
            "comment": ["NA", "Pin ổn."],
            "categories": ["['Điện Tử']", "['Điện Tử']"],
            "category": ["Điện Tử"] * 2,
            "product_name": ["Máy A", "Máy B"],
            "description": ["Mô tả A", "Mô tả B"],
            "num_sold": [0, 2],
            "num_review": [1, 3],
            "label": [0, 1],
            "spam_label": [0, 2],
            "clean_tokenized_comment": ["secret_clean_a", "secret_clean_b"],
        }
    )


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    directory = tmp_path / "dataset"
    directory.mkdir()
    frame = synthetic_rows()
    payloads = {split: frame.to_csv(index=False).encode("utf-8") for split in ("train", "dev", "test")}
    path = directory / "full_meta_data.zip"
    with ZipFile(path, "w") as archive:
        for split, payload in payloads.items():
            archive.writestr(f"full_meta_data/preprocessed/{split}.csv", payload)
        archive.writestr("__MACOSX/ignored.csv", b"not data")
    monkeypatch.setattr(fingerprints, "ARCHIVES", {path.name: hashlib.sha256(path.read_bytes()).hexdigest()})
    monkeypatch.setattr(
        fingerprints,
        "FILES",
        {
            f"full_meta_data.zip:full_meta_data/preprocessed/{split}.csv": hashlib.sha256(payload).hexdigest()
            for split, payload in payloads.items()
        },
    )
    return tmp_path, payloads


def test_benchmark_preserves_na_order_duplicates_and_excludes_author_clean_columns(corpus):
    loader = importlib.import_module("reviewtrust.data.vispam")
    root, _ = corpus
    result = loader.load_benchmark(root)
    assert result["review_text"].tolist() == ["NA", "Pin ổn."]
    assert result["row_id"].tolist() == ["train:0", "train:1"]
    assert result["label"].tolist() == [0, 2]
    assert result["label_binary"].tolist() == [0, 1]
    assert result["platform"].tolist() == ["tiki", "shopee"]
    assert result["product_key"].tolist() == ["https://tiki.vn/p1", "https://shopee.vn/p2"]
    assert result["product_category_path"].tolist() == [["Điện Tử"], ["Điện Tử"]]
    assert not any(name.startswith("clean_") for name in result.columns)


def test_extracted_csvs_and_zip_have_identical_canonical_rows(corpus, tmp_path):
    loader = importlib.import_module("reviewtrust.data.vispam")
    root, payloads = corpus
    extracted = tmp_path / "extracted"
    extracted.mkdir()
    for split, payload in payloads.items():
        (extracted / f"{split}.csv").write_bytes(payload)
    pd.testing.assert_frame_equal(loader.load_benchmark(root), loader.load_benchmark(extracted))
    (extracted / "train.csv").write_bytes(payloads["train"] + b"\n")
    with pytest.raises(DataIntegrityError):
        loader.load_benchmark(extracted)


def test_archive_hash_failure_precedes_parsing(corpus):
    loader = importlib.import_module("reviewtrust.data.vispam")
    root, _ = corpus
    (root / "dataset/full_meta_data.zip").write_bytes(b"broken zip")
    with pytest.raises(DataIntegrityError):
        loader.load_benchmark(root)


def test_nontrain_labels_are_gated_and_label_free_reads_drop_both_labels(corpus):
    loader = importlib.import_module("reviewtrust.data.vispam")
    root, _ = corpus
    with pytest.raises(SchemaError):
        loader.load_benchmark(root, splits=("dev",), has_gate=lambda _: False)
    result = loader.load_benchmark(root, splits=("dev", "test"), with_labels=False)
    assert len(result) == 4
    assert not {"label", "label_binary", "spam_label"} & set(result.columns)
    assert result["row_id"].tolist() == ["dev:0", "dev:1", "test:0", "test:1"]


def test_r1_reproduction_allows_author_dev_recipe_but_keeps_test_gated(corpus):
    loader = importlib.import_module("reviewtrust.data.vispam")
    root, _ = corpus
    result = loader.load_benchmark(root, splits=("dev",), reproduction=True)
    assert result["clean_tokenized_comment"].tolist() == ["secret_clean_a", "secret_clean_b"]
    assert result["label"].tolist() == [0, 2]
    with pytest.raises(SchemaError):
        loader.load_benchmark(root, splits=("test",), reproduction=True, has_gate=lambda _: False)


def test_canonicalization_rejects_invalid_binary_labels_and_empty_inputs(corpus, tmp_path, monkeypatch):
    loader = importlib.import_module("reviewtrust.data.vispam")
    _root, _ = corpus
    directory = tmp_path / "invalid"
    directory.mkdir()
    for changed in ({"label": [1, 1]}, {"comment": ["\u0000  ", "ok"]}, {"spam_label": [0, 4]}):
        frame = synthetic_rows().assign(**changed)
        payload = frame.to_csv(index=False).encode("utf-8")
        (directory / "train.csv").write_bytes(payload)
        monkeypatch.setitem(
            fingerprints.FILES,
            "full_meta_data.zip:full_meta_data/preprocessed/train.csv",
            hashlib.sha256(payload).hexdigest(),
        )
        with pytest.raises(SchemaError):
            loader.load_benchmark(directory)


def test_product_groups_use_transitive_descriptions_and_preserve_index():
    groups = importlib.import_module("reviewtrust.data.groups")
    frame = pd.DataFrame(
        {
            "split": ["train"] * 5,
            "product_key": ["a", "a", "b", "c", "d"],
            "product_description": ["một", "hai", "hai", "một", ""],
        },
        index=[10, 11, 12, 13, 14],
    )
    result = groups.product_groups(frame)
    assert result.tolist() == ["D:hai", "D:hai", "D:hai", "D:hai", "P:d"]
    assert result.index.tolist() == [10, 11, 12, 13, 14]
    with pytest.raises(SchemaError):
        groups.product_groups(frame.assign(split="test"))


def test_visd4sa_preserves_invalid_span_tags_and_empty_pair_sets(tmp_path, monkeypatch):
    loader = importlib.import_module("reviewtrust.data.visd4sa")
    directory = tmp_path / "data"
    directory.mkdir()
    records = [
        {"text": "Pin ổn.", "labels": [[0, 3, "BATTERY#POSITIVE"], [5, 99, "GENERAL#NEGATIVE"]]},
        {"text": "...", "labels": []},
    ]
    payload = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records).encode("utf-8")
    (directory / "train.jsonl").write_bytes(payload)
    monkeypatch.setitem(fingerprints.UIT_FILES, "data/train.jsonl", hashlib.sha256(payload).hexdigest())
    comments = loader.load_visd4sa(tmp_path, "train")
    assert len(comments) == 2
    assert comments[0].pairs == frozenset({"BATTERY#POSITIVE", "GENERAL#NEGATIVE"})
    assert comments[0].invalid_spans == 1
    assert len(comments[0].spans) == 2
    assert comments[1].pairs == frozenset()
    (directory / "test.jsonl").write_bytes(payload)
    with pytest.raises(SchemaError):
        loader.load_visd4sa(tmp_path, "test", has_gate=lambda _: False)


def test_verified_runner_gate_allows_wheel_loading_without_git(corpus):
    loader = importlib.import_module("reviewtrust.data.vispam")
    root, _ = corpus
    result = loader.load_benchmark(root, splits=("dev",), has_gate=lambda tag: tag == "design-freeze")
    assert result["label"].tolist() == [0, 2]
    with pytest.raises(SchemaError):
        loader.load_benchmark(root, splits=("test",), has_gate=lambda _: "approved")


def test_missing_git_fails_closed_but_verified_runner_does_not_need_git(monkeypatch):
    module = importlib.import_module("reviewtrust.data.partitions")

    def missing_git(*args, **kwargs):
        raise FileNotFoundError("git is not installed")

    monkeypatch.setattr(module.subprocess, "run", missing_git)
    with pytest.raises(SchemaError):
        module.require_label_access("test")
    module.require_label_access("test", has_gate=lambda tag: tag == "design-freeze")
    module.require_label_access("train")
