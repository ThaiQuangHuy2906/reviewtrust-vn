"""ViSpamReviews loader on team-written fake CSVs (no research data)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd
import pytest

from reviewtrust.data import vispam
from reviewtrust.data.errors import DataIntegrityError, SchemaError
from reviewtrust.data.fingerprints import sha256_bytes

HEADER = ("link,rating,comment,categories,category,product_name,description,num_sold,num_review,label,"
          "spam_label,clean_comment,clean_tokenized_comment,clean_product_name,clean_tokenized_product_name,"
          "clean_description,clean_tokenized_description\n")
ROWS = (
    "https://tiki.vn/p1?spid=9,5,Pin trâu NA,['A'],Khác,Sạc dự phòng,Mô tả 1,3,4,0,0,x,x,x,x,x,x\n"
    "https://shopee.vn/p2,4,giao nhanh,['A'],Khác,Ốp,Mô tả 2,1,1,1,2,x,x,x,x,x,x\n"
    "https://tiki.vn/p1,5,nan,['A'],Khác,Sạc dự phòng,Mô tả 1,3,4,1,3,x,x,x,x,x,x\n"
)


def _csv(rows: str = ROWS) -> bytes:
    return (HEADER + rows).encode("utf-8")


@pytest.fixture
def fake_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    data = _csv()
    for split in ("train", "dev", "test"):
        (tmp_path / f"{split}.csv").write_bytes(data)
    monkeypatch.setattr(vispam, "BENCHMARK_FILES", {s: sha256_bytes(data) for s in ("train", "dev", "test")})
    return tmp_path


def test_canonical_schema_and_na_strings(fake_dir: Path) -> None:
    df = vispam.load_benchmark(fake_dir)
    assert list(df.columns) == list(vispam.CANONICAL_COLUMNS)
    assert df["row_id"].tolist() == ["train:0", "train:1", "train:2"]
    assert df["review_text"].tolist() == ["Pin trâu NA", "giao nhanh", "nan"]  # 'nan' stays text
    assert df["product_key"].tolist() == ["https://tiki.vn/p1", "https://shopee.vn/p2", "https://tiki.vn/p1"]
    assert df["platform"].tolist() == ["tiki", "shopee", "tiki"]
    assert not any(c.startswith("clean") or c.startswith("paper_") for c in df.columns)


def test_train_only_by_default_and_label_free_option(fake_dir: Path) -> None:
    assert set(vispam.load_benchmark(fake_dir)["split"]) == {"train"}
    df = vispam.load_benchmark(fake_dir, splits=("dev", "test"), with_labels=False)
    assert set(df["split"]) == {"dev", "test"} and "label" not in df.columns
    assert df["row_id"].iloc[0] == "dev:0"


def test_paper_columns_only_on_request(fake_dir: Path) -> None:
    df = vispam.load_benchmark(fake_dir, include_paper_columns=True)
    assert "paper_clean_tokenized_comment" in df.columns


def test_hash_mismatch_stops(fake_dir: Path) -> None:
    (fake_dir / "train.csv").write_bytes(_csv().replace(b"Pin", b"Pim"))
    with pytest.raises(DataIntegrityError, match="does not match"):
        vispam.load_benchmark(fake_dir)


def test_zip_source_checks_archive_hash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data = _csv()
    (tmp_path / "dataset").mkdir()
    archive = tmp_path / "dataset" / "full_meta_data.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("full_meta_data/preprocessed/train.csv", data)
        zf.writestr("__MACOSX/._train.csv", b"junk")
    monkeypatch.setattr(vispam, "BENCHMARK_FILES", {"train": sha256_bytes(data)})
    monkeypatch.setattr(vispam, "VISPAM_ARCHIVES", {"full_meta_data.zip": sha256_bytes(archive.read_bytes())})
    assert len(vispam.load_benchmark(tmp_path)) == 3
    monkeypatch.setattr(vispam, "VISPAM_ARCHIVES", {"full_meta_data.zip": "0" * 64})
    with pytest.raises(DataIntegrityError):
        vispam.load_benchmark(tmp_path)


@pytest.mark.parametrize(("bad_row", "message"), [
    ("https://tiki.vn/p,5,ok,[],Khác,n,d,1,1,1,0,x,x,x,x,x,x\n", "label_binary"),
    ("https://tiki.vn/p,5,ok,[],Khác,n,d,1,1,1,4,x,x,x,x,x,x\n", "label outside"),
    ("https://tiki.vn/p,5,   ,[],Khác,n,d,1,1,0,0,x,x,x,x,x,x\n", "empty review"),
    ("https://lazada.vn/p,5,ok,[],Khác,n,d,1,1,0,0,x,x,x,x,x,x\n", "neither"),
])
def test_invariants(bad_row: str, message: str) -> None:
    frame = pd.read_csv(__import__("io").BytesIO(_csv(bad_row)), keep_default_na=False)
    with pytest.raises(SchemaError, match=message):
        vispam.to_canonical(frame, "train")


def test_raw_only_mask() -> None:
    bench = pd.DataFrame({"split": ["train"], "product_key": ["a"], "review_text": ["x"]})
    raw = pd.DataFrame({"split": ["train", "train", "dev"], "product_key": ["a", "a", "a"],
                        "review_text": ["x", "tốt", "x"]})
    assert vispam.raw_only_mask(raw, bench).tolist() == [False, True, True]


def test_unknown_split_rejected(fake_dir: Path) -> None:
    with pytest.raises(ValueError):
        vispam.load_benchmark(fake_dir, splits=("validation",))
