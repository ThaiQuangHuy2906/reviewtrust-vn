"""ViSpamReviews v2 loader: hash check first, then the canonical schema of DATA_SPEC §3.

Sources accepted (IMPLEMENTATION_PLAN D03, §3.2):

* the author repository clone (``<repo>/dataset/full_meta_data.zip`` and ``vispamdetectionv2.zip``);
* a directory holding the three extracted benchmark CSVs ``train.csv``, ``dev.csv``, ``test.csv`` (Kaggle).

Every CSV is read with ``keep_default_na=False`` and never filtered, deduplicated or relabelled (AGENTS rule
4). The authors' ``clean_*`` columns are excluded unless explicitly requested for the R1 reproduction (rule
3).

Protocol guard: the default loads **Train only**. Dev and Test may be loaded for label-free structural checks
(counts, hashes, overlap) with ``with_labels=False``; their labels are used only after the design freeze
(AGENTS rule 10).
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterable, Sequence
from pathlib import Path

import pandas as pd

from reviewtrust.data.errors import DataIntegrityError, SchemaError
from reviewtrust.data.fingerprints import (
    BENCHMARK_FILES,
    BENCHMARK_MEMBER,
    RAW_V2_FILES,
    VISPAM_ARCHIVES,
    check_digest,
    sha256_bytes,
    verify_file,
)

SPLITS: tuple[str, ...] = ("train", "dev", "test")
RAW_COLUMNS: tuple[str, ...] = (
    "link",
    "rating",
    "comment",
    "categories",
    "category",
    "product_name",
    "description",
    "num_sold",
    "num_review",
    "label",
    "spam_label",
)
PAPER_COLUMNS: tuple[str, ...] = (
    "clean_comment",
    "clean_tokenized_comment",
    "clean_product_name",
    "clean_tokenized_product_name",
    "clean_description",
    "clean_tokenized_description",
)
CANONICAL_COLUMNS: tuple[str, ...] = (
    "row_id",
    "split",
    "review_text",
    "label",
    "label_binary",
    "product_key",
    "platform",
    "product_description",
    "product_category",
    "product_category_path",
    "product_name",
    "rating",
    "num_sold",
    "num_review",
)
LABEL_COLUMNS: tuple[str, ...] = ("label", "label_binary")


def product_key(link: pd.Series) -> pd.Series:
    """``link`` without its query string, whitespace stripped (DATA_SPEC §3)."""
    return link.astype(str).str.split("?").str[0].str.strip()


def platform_of(link: pd.Series) -> pd.Series:
    """``tiki`` or ``shopee`` from the link domain; anything else is a schema error."""
    text = link.astype(str)
    out = pd.Series("other", index=link.index, dtype="object")
    out[text.str.contains("shopee.vn", regex=False)] = "shopee"
    out[text.str.contains("tiki.vn", regex=False)] = "tiki"
    if (out == "other").any():
        raise SchemaError(f"{int((out == 'other').sum())} links belong to neither tiki.vn nor shopee.vn")
    return out


def _check_splits(splits: Iterable[str]) -> tuple[str, ...]:
    chosen = tuple(splits)
    unknown = sorted(set(chosen) - set(SPLITS))
    if unknown or not chosen:
        raise ValueError(f"splits must be a non-empty subset of {SPLITS}, got {chosen}")
    return chosen


def _read_csv_bytes(data: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(data), keep_default_na=False)


def _benchmark_bytes(source: Path, split: str) -> bytes:
    """Return the verified bytes of one benchmark CSV from a repository clone or an extracted directory."""
    source = Path(source)
    archive = source / "dataset" / "full_meta_data.zip"
    if archive.is_file():
        verify_file(archive, VISPAM_ARCHIVES["full_meta_data.zip"], "full_meta_data.zip")
        with zipfile.ZipFile(archive) as zf:
            data = zf.read(BENCHMARK_MEMBER.format(split=split))
    elif (source / f"{split}.csv").is_file():
        data = (source / f"{split}.csv").read_bytes()
    else:
        raise DataIntegrityError(
            f"no benchmark source in {source}: expected dataset/full_meta_data.zip or {split}.csv"
        )
    check_digest(f"benchmark {split}.csv", sha256_bytes(data), BENCHMARK_FILES[split])
    return data


def _raw_bytes(repo_dir: Path, split: str) -> bytes:
    archive = Path(repo_dir) / "dataset" / "vispamdetectionv2.zip"
    verify_file(archive, VISPAM_ARCHIVES["vispamdetectionv2.zip"], "vispamdetectionv2.zip")
    with zipfile.ZipFile(archive) as zf:
        data = zf.read(f"{split}.csv")
    check_digest(f"raw {split}.csv", sha256_bytes(data), RAW_V2_FILES[split])
    return data


def to_canonical(
    frame: pd.DataFrame, split: str, row_prefix: str | None = None, include_paper_columns: bool = False
) -> pd.DataFrame:
    """Map raw ViSpamReviews columns to the canonical schema of DATA_SPEC §3 and assert its invariants.

    ``row_id`` is ``"{split}:{zero-based file row index}"`` (``row_prefix`` replaces the split part, used for
    the raw population). Rows are never dropped or reordered.
    """
    missing = [c for c in RAW_COLUMNS if c not in frame.columns]
    if missing:
        raise SchemaError(f"{split}: missing raw columns {missing}")
    prefix = row_prefix or split
    out = pd.DataFrame(
        {
            "row_id": [f"{prefix}:{i}" for i in range(len(frame))],
            "split": split,
            "review_text": frame["comment"].astype(str),
            "label": frame["spam_label"].astype("int64"),
            "label_binary": frame["label"].astype("int64"),
            "product_key": product_key(frame["link"]),
            "platform": platform_of(frame["link"]),
            "product_description": frame["description"].astype(str),
            "product_category": frame["category"].astype(str),
            "product_category_path": frame["categories"].astype(str),
            "product_name": frame["product_name"].astype(str),
            "rating": frame["rating"].astype("int64"),
            "num_sold": frame["num_sold"].astype("int64"),
            "num_review": frame["num_review"].astype("int64"),
        }
    )
    if include_paper_columns:
        absent = [c for c in PAPER_COLUMNS if c not in frame.columns]
        if absent:
            raise SchemaError(f"{split}: paper columns {absent} are only in the preprocessed benchmark files")
        for col in PAPER_COLUMNS:
            out[f"paper_{col}"] = frame[col].astype(str)
    validate_canonical(out)
    return out


def validate_canonical(df: pd.DataFrame) -> None:
    """Assert the invariants of DATA_SPEC §3, §7: labels 0-3, consistent binary label, no empty review."""
    if not df["label"].between(0, 3).all():
        raise SchemaError("label outside 0-3")
    if not (df["label_binary"] == (df["label"] > 0).astype("int64")).all():
        raise SchemaError("label_binary disagrees with spam_label > 0")
    if (df["review_text"].str.strip() == "").any():
        raise SchemaError("empty review_text")
    if not df["rating"].between(1, 5).all():
        raise SchemaError("rating outside 1-5")
    if df["row_id"].duplicated().any():
        raise SchemaError("duplicate row_id")


def load_benchmark(
    source: Path,
    splits: Sequence[str] = ("train",),
    with_labels: bool = True,
    include_paper_columns: bool = False,
) -> pd.DataFrame:
    """Load ``P_bench`` (DATA_SPEC §5.1) in file order with canonical columns, after verifying every hash.

    Args:
        source: author repository clone or a directory with the three extracted benchmark CSVs.
        splits: which splits to load; Train only by default (see the module docstring).
        with_labels: ``False`` drops ``label`` and ``label_binary`` (use for label-free Dev/Test audits).
        include_paper_columns: add the authors' ``clean_*`` columns as ``paper_*`` (reproduction R1 only).
    """
    frames = []
    for split in _check_splits(splits):
        raw = _read_csv_bytes(_benchmark_bytes(source, split))
        frames.append(to_canonical(raw, split, include_paper_columns=include_paper_columns))
    out = pd.concat(frames, ignore_index=True)
    return out if with_labels else out.drop(columns=list(LABEL_COLUMNS))


def load_raw(repo_dir: Path, splits: Sequence[str] = ("train",), with_labels: bool = True) -> pd.DataFrame:
    """Load ``P_raw`` (DATA_SPEC §5.2) from ``vispamdetectionv2.zip``; ``row_id`` is
    ``raw-{split}:{index}``."""
    frames = []
    for split in _check_splits(splits):
        raw = _read_csv_bytes(_raw_bytes(repo_dir, split))
        frames.append(to_canonical(raw, split, row_prefix=f"raw-{split}"))
    out = pd.concat(frames, ignore_index=True)
    return out if with_labels else out.drop(columns=list(LABEL_COLUMNS))


def raw_only_mask(raw: pd.DataFrame, bench: pd.DataFrame) -> pd.Series:
    """Boolean mask of ``raw`` rows absent from ``bench`` in the same split (the 34 rows of DATA_SPEC §5.2).

    A raw row is matched by (split, product key, review text). ``scripts/data_facts.py`` used the full link;
    the data tests check that both keys give the same 34 rows.
    """

    def keys(df: pd.DataFrame) -> pd.Series:
        return df["split"] + "\x00" + df["product_key"] + "\x00" + df["review_text"]

    return ~keys(raw).isin(set(keys(bench)))


def verify_fingerprints(repo_dir: Path) -> dict[str, str]:
    """Verify the three archives and the six CSV members of the author clone; return name → digest."""
    repo_dir = Path(repo_dir)
    digests = {
        name: verify_file(repo_dir / "dataset" / name, expected, name)
        for name, expected in VISPAM_ARCHIVES.items()
    }
    for split in SPLITS:
        digests[f"benchmark:{split}"] = sha256_bytes(_benchmark_bytes(repo_dir, split))
        digests[f"raw:{split}"] = sha256_bytes(_raw_bytes(repo_dir, split))
    return digests
