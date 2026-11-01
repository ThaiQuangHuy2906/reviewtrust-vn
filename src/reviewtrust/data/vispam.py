"""Verified ViSpamReviews loading from author archives or extracted CSVs."""

import ast
import hashlib
import io
import re
import unicodedata
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zipfile import ZipFile

import pandas as pd

from reviewtrust.data import fingerprints
from reviewtrust.data.errors import DataIntegrityError, SchemaError
from reviewtrust.data.partitions import SPLITS, require_label_access

_FIELDS = {
    "comment": "review_text",
    "description": "product_description",
    "category": "product_category",
    "categories": "product_category_path",
    "product_name": "product_name",
    "rating": "rating",
    "num_sold": "num_sold",
    "num_review": "num_review",
}


def _source_bytes(repo_dir: Path, split: str, *, raw: bool) -> bytes:
    archive_name = "vispamdetectionv2.zip" if raw else "full_meta_data.zip"
    member = f"{split}.csv" if raw else f"full_meta_data/preprocessed/{split}.csv"
    root = Path(repo_dir)
    archive = root if root.is_file() else root / "dataset" / archive_name
    if not archive.is_file() and root.is_dir():
        archive = root / archive_name
    if archive.is_file():
        if archive.name != archive_name:
            raise SchemaError("The archive does not match the requested population.")
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != fingerprints.ARCHIVES[archive_name]:
                raise DataIntegrityError("Archive fingerprint does not match.")
        with ZipFile(archive) as zipped:
            if zipped.namelist().count(member) != 1:
                raise SchemaError("The required CSV archive member is not unique.")
            payload = zipped.read(member)
    else:
        payload = (root / f"{split}.csv").read_bytes()
    fingerprints.verify_digest(payload, fingerprints.FILES[f"{archive_name}:{member}"])
    return payload


def verify_fingerprints(repo_dir: Path | str) -> None:
    """Check all benchmark CSVs; author clones also check all archive/raw hashes."""
    root = Path(repo_dir)
    for split in SPLITS:
        _source_bytes(root, split, raw=False)
    if (root / "dataset").is_dir():
        for name, expected in fingerprints.ARCHIVES.items():
            with (root / "dataset" / name).open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    raise DataIntegrityError("Archive fingerprint does not match.")
        for split in SPLITS:
            _source_bytes(root, split, raw=True)


def _platform(link: str) -> str:
    host = (urlsplit(link.strip()).hostname or "").lower()
    for platform in ("tiki", "shopee"):
        if host == f"{platform}.vn" or host.endswith(f".{platform}.vn"):
            return platform
    raise SchemaError("Unsupported product platform.")


def _usable(text: str) -> bool:
    normalized = unicodedata.normalize("NFC", text)
    collapsed = re.sub(r"\s+", " ", normalized).strip()
    return bool(
        "".join(char for char in collapsed if not (ord(char) < 32 or 127 <= ord(char) <= 159)).strip()
    )


def _canonical(frame: Any, split: str, *, with_labels: bool, reproduction: bool) -> Any:
    if not set(_FIELDS) | {"link"} <= set(frame.columns):
        raise SchemaError("Missing required ViSpamReviews columns.")
    for column in ("comment", "description", "category", "product_name", "link"):
        if not frame[column].map(lambda value: isinstance(value, str) and _usable(value)).all():
            raise SchemaError("A required text column has an unusable value.")
    result = frame[list(_FIELDS)].rename(columns=_FIELDS).copy()
    try:
        paths = result["product_category_path"].map(ast.literal_eval)
    except (ValueError, SyntaxError):
        raise SchemaError("Invalid product category path.") from None
    if not paths.map(
        lambda value: isinstance(value, list) and all(isinstance(item, str) for item in value)
    ).all():
        raise SchemaError("Invalid product category path.")
    result["product_category_path"] = paths
    result["row_id"] = [f"{split}:{index}" for index in range(len(frame))]
    result["split"] = split
    result["product_key"] = frame["link"].str.split("?", regex=False).str[0].str.strip()
    result["platform"] = frame["link"].map(_platform)
    if with_labels:
        if not {"label", "spam_label"} <= set(frame.columns):
            raise SchemaError("Missing label columns.")
        labels, binary = frame["spam_label"], frame["label"]
        if not labels.isin([0, 1, 2, 3]).all() or not binary.isin([0, 1]).all():
            raise SchemaError("Invalid corpus labels.")
        if not ((labels > 0).astype(int) == binary).all():
            raise SchemaError("Binary and four-class labels disagree.")
        result["label"] = labels.astype("int64")
        result["label_binary"] = binary.astype("int64")
    if reproduction:
        if "clean_tokenized_comment" not in frame:
            raise SchemaError("R1 input column is missing.")
        result["clean_tokenized_comment"] = frame["clean_tokenized_comment"]
    return result


def _load(
    repo_dir: Path | str,
    splits: tuple[str, ...],
    *,
    raw: bool,
    with_labels: bool,
    reproduction: bool,
    has_gate: Callable[[str], bool] | None,
) -> Any:
    if not splits or len(set(splits)) != len(splits) or not set(splits) <= set(SPLITS):
        raise SchemaError("Select unique known corpus splits.")
    if reproduction and (raw or not with_labels):
        raise SchemaError("R1 inputs require the labeled benchmark population.")
    for split in splits:
        if with_labels and not (reproduction and split == "dev"):
            require_label_access(split, has_gate=has_gate)
    frames = []
    for split in splits:
        payload = _source_bytes(Path(repo_dir), split, raw=raw)
        frame = pd.read_csv(
            io.BytesIO(payload),
            keep_default_na=False,
            usecols=lambda name: name not in {"label", "spam_label"} or with_labels,
        )
        frames.append(_canonical(frame, split, with_labels=with_labels, reproduction=reproduction))
    return pd.concat(frames, ignore_index=True)


def load_benchmark(
    repo_dir: Path | str,
    splits: tuple[str, ...] = ("train",),
    *,
    with_labels: bool = True,
    reproduction: bool = False,
    has_gate: Callable[[str], bool] | None = None,
) -> Any:
    """Load official benchmark rows in file order, with raw project inputs only.

    Held-out structural checks use ``with_labels=False``. The explicit
    ``reproduction`` switch exposes only R1's author-tokenized column.
    """
    return _load(
        repo_dir, splits, raw=False, with_labels=with_labels, reproduction=reproduction, has_gate=has_gate
    )


def load_raw(
    repo_dir: Path | str,
    splits: tuple[str, ...] = ("train",),
    *,
    with_labels: bool = True,
    has_gate: Callable[[str], bool] | None = None,
) -> Any:
    """Load the supplementary raw population without mixing it into the benchmark."""
    return _load(repo_dir, splits, raw=True, with_labels=with_labels, reproduction=False, has_gate=has_gate)
