"""Build the D05 cache from verified, explicitly permitted corpus splits."""

import json
from pathlib import Path
from typing import Any

from reviewtrust.data import fingerprints
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.normalize import normalize_with_offsets, project_light_v2
from reviewtrust.text.segment import (
    DEFAULT_CONFIG,
    CachedSegmenter,
    SegmentedRow,
    Segmenter,
    sha256_file,
    write_segmented_cache,
)


def build_d05_cache(
    data_dir: Path,
    output: Path,
    *,
    config_path: Path = DEFAULT_CONFIG,
) -> dict[str, Any]:
    """Verify source bytes, process Train/UIT Dev and return counts and hashes only."""
    if output.exists() or output.with_suffix(output.suffix + ".sha256").exists():
        raise FileExistsError("D05 cache already exists; keep the previous artifact.")
    # This checks every §2/§13.1 hash, including held-out bytes, without parsing
    # held-out records. Only the three permitted partitions are parsed below.
    fingerprints.verify_corpora(data_dir)
    source_hashes = {**fingerprints.ARCHIVES, **fingerprints.FILES, **fingerprints.UIT_FILES}
    frozen = {p.name: sha256_file(p) for p in (data_dir / "manifests").glob("*") if p.is_file()}
    segmenter = Segmenter(config_path)
    memo: dict[str, str] = {}
    rows: list[SegmentedRow] = []
    counts: dict[str, int] = {}
    empty = 0
    clauses = 0

    def process(raw: str, *, review: bool) -> str:
        nonlocal empty, clauses
        light = project_light_v2(raw)
        empty += int(not light.strip())
        if review:
            mapped = normalize_with_offsets(raw)
            if mapped.text != light:
                raise RuntimeError("Normalization and offset views disagree.")
            parts = clauses_v1(raw)
            if any(
                light[c.start : c.end] != c.text or not 0 <= c.raw_start < c.raw_end <= len(raw)
                for c in parts
            ):
                raise RuntimeError("Clause offset integrity check failed.")
            clauses += len(parts)
        prepared = segmenter.normalize_tone(light)
        if prepared not in memo:
            memo[prepared] = segmenter.segment(prepared)
        return memo[prepared]

    frame = load_benchmark(data_dir / "raw/vispamdetection", ("train",), with_labels=False)
    counts["vispam:train"] = len(frame)
    if len(frame) != 14284:
        raise RuntimeError("Unexpected benchmark Train row count.")
    for row in frame.itertuples(index=False):
        rows.append(
            SegmentedRow(
                row.row_id,
                process(row.review_text, review=True),
                process(row.product_description, review=False),
            )
        )
    for split, expected_count in (("train", 7785), ("dev", 1112)):
        path = data_dir / "raw/UIT-ViSD4SA/data" / f"{split}.jsonl"
        texts = [
            json.loads(line)["text"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
        ]
        if len(texts) != expected_count or not all(isinstance(text, str) for text in texts):
            raise RuntimeError("Unexpected UIT split structure.")
        counts[f"uit:{split}"] = len(texts)
        for index, raw in enumerate(texts):
            rows.append(SegmentedRow(f"uit:{split}:{index}", process(raw, review=True)))
    digest = write_segmented_cache(output, rows, source_hashes, config_path=config_path)
    cached = CachedSegmenter(output, expected_sha256=digest, config_path=config_path)
    for row in rows:
        if cached.segment(row.row_id) != row.review_segmented:
            raise RuntimeError("Review cache round-trip mismatch.")
        if (
            row.description_segmented is not None
            and cached.segment(row.row_id, "description") != row.description_segmented
        ):
            raise RuntimeError("Description cache round-trip mismatch.")
    after = {p.name: sha256_file(p) for p in (data_dir / "manifests").glob("*") if p.is_file()}
    if frozen != after:
        raise RuntimeError("Frozen manifest bytes changed during preprocessing.")
    return {
        "preprocess_version": "project_light_v2",
        "cache_version": "segmented_v2",
        "source_hashes_verified": True,
        "source_hashes": source_hashes,
        "rows_by_split": counts,
        "cache_rows": len(cached),
        "cache_sha256": digest,
        "segmented_fields": len(rows) + len(frame),
        "unique_segmentation_inputs": len(memo),
        "empty_step3_fields": empty,
        "review_clauses": clauses,
        "round_trip_verified_fields": len(rows) + len(frame),
        "manifest_hashes_unchanged": True,
        "manifest_hashes": frozen,
        "held_out_preprocessing": False,
        "training_or_model_evaluation": False,
    }
