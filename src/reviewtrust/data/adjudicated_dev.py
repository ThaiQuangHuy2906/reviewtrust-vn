"""Verify the private adjudicated A04 artifacts against their public receipt."""

import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from zipfile import ZipFile

from reviewtrust.data.annotations import validate_annotation
from reviewtrust.data.eval_sets import load_eval_manifest, sample_product_order
from reviewtrust.data.fingerprints import verify_corpora, verify_digest

NAMES = {
    "aspect": "dev.adjudicated.jsonl",
    "match": "match_dev.adjudicated.jsonl",
    "type": "products_dev.adjudicated.jsonl",
}


def verify_adjudicated_dev(data: Path, receipt: Path) -> dict[str, bytes]:
    """Read the exact adjudicated Dev bytes and verify all three digests before use."""
    expected = json.loads(receipt.read_text(encoding="utf-8"))
    if expected["subset"] != "dev":
        raise ValueError("The adjudication receipt is not for Dev.")
    missing = [name for name in NAMES.values() if not (data / "annotations" / name).is_file()]
    if missing:
        raise FileNotFoundError("Missing adjudicated A04: " + ", ".join(missing))
    result = {}
    for task, name in NAMES.items():
        content = (data / "annotations" / name).read_bytes()
        receipt_entry = expected["outputs"][task]
        if Path(receipt_entry["output"]).name != name:
            raise ValueError("Unexpected Dev annotation filename in receipt.")
        verify_digest(content, receipt_entry["output_sha256"])
        if sum(bool(line.strip()) for line in content.splitlines()) != receipt_entry["records"]:
            raise ValueError("Adjudicated Dev coverage differs from the receipt.")
        result[task] = content
    return result


@dataclass(frozen=True)
class DevReview:
    """One supplied Dev item. Fields stay in memory for scoring."""

    row_id: str = field(repr=False)
    text: str = field(repr=False)
    product_index: int = field(repr=False)
    name: str = field(repr=False)
    description: str = field(repr=False)
    spam_label: int = field(repr=False)
    pairs: frozenset[str] = field(repr=False)


def load_eval_dev(data: Path, aspect_bytes: bytes) -> dict[str, DevReview]:
    """Join only registered Dev entries to adjudicated aspect and raw Train data."""
    verify_corpora(data)
    allowed = {row["row_id"] for row in load_eval_manifest(data) if row["subset"] == "dev"}
    annotations = [json.loads(line) for line in aspect_bytes.splitlines() if line.strip()]
    by_id = {row["row_id"]: row for row in annotations}
    if set(by_id) != allowed or len(by_id) != len(annotations):
        raise ValueError("Aspect annotations do not match the frozen Dev membership.")
    order = {key: i for i, key in enumerate(sample_product_order(data)[:10])}
    source = data / "raw/vispamdetection/dataset/full_meta_data.zip"
    rows = {}
    with ZipFile(source) as archive, io.TextIOWrapper(
        archive.open("full_meta_data/preprocessed/train.csv"), encoding="utf-8-sig", newline=""
    ) as stream:
        for index, row in enumerate(csv.DictReader(stream)):
            row_id = f"train:{index}"
            if row_id not in allowed:
                continue
            text = row["comment"]
            annotation = by_id[row_id]
            validate_annotation(annotation, text, "aspect")
            if annotation["annotator"] != "adjudicated":
                raise ValueError("Dev aspect labels must be adjudicated.")
            key = row["link"].split("?")[0].strip()
            label = int(row["spam_label"])
            if label not in range(4):
                raise ValueError("Unknown ViSpamReviews Train label.")
            rows[row_id] = DevReview(
                row_id, text, order[key], row["product_name"], row["description"], label,
                frozenset(pair["pair"] for pair in annotation["pairs"]),
            )
    if set(rows) != allowed:
        raise ValueError("The supplied Dev rows are incomplete.")
    return rows
