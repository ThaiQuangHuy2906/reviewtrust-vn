"""Label-free D07 measurements on the complete frozen Train population."""

import importlib.metadata
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np

from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES, verify_corpora
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone_specs
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter
from reviewtrust.text.windows import encode_description, encode_review
from reviewtrust.training.registry import code_identity

TOKENIZER_FILES = (
    "config.json", "tokenizer_config.json", "special_tokens_map.json", "added_tokens.json",
    "tokenizer.json", "vocab.txt", "vocab.json", "merges.txt", "bpe.codes", "sentencepiece.bpe.model",
    "spiece.model", "tokenizer.model",
)


def pinned_tokenizer(
    spec: BackboneSpec, *, local_files_only: bool = False,
) -> tuple[Any, dict[str, str]]:
    """Fetch tokenizer files at the registered commit, never encoder weights."""
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snapshot = Path(snapshot_download(
        spec.hf_id, revision=spec.revision, allow_patterns=list(TOKENIZER_FILES),
        local_files_only=local_files_only, max_workers=2,
    ))
    if snapshot.name != spec.revision:
        raise ValueError("Tokenizer snapshot does not identify the pinned commit.")
    hashes = {name: sha256((snapshot / name).read_bytes()).hexdigest()
              for name in TOKENIZER_FILES if (snapshot / name).is_file()}
    tokenizer = AutoTokenizer.from_pretrained(
        snapshot, local_files_only=True, use_fast=spec.use_fast, trust_remote_code=False,
    )
    # The same adapter checks special tokens, pad ID and whole-word encoding in N03.
    TokenizerAdapter(tokenizer, spec.name).encode_units(("pin", "tốt"))
    return tokenizer, hashes


def distribution(values: Sequence[float | int]) -> dict[str, float | int]:
    """Summarize every supplied observation, retaining its multiplicity."""
    array = np.asarray(values, dtype=np.float64)
    if not len(array) or array.ndim != 1 or not np.isfinite(array).all():
        raise ValueError("A distribution requires finite, nonempty observations.")
    return {
        "count": len(array), "min": float(array.min()), "mean": float(array.mean()),
        **{f"p{q}": float(np.percentile(array, q)) for q in (50, 90, 95, 99)},
        "max": float(array.max()),
    }


def measure_context(
    reviews: Sequence[str], descriptions: Sequence[str], tokenizer: Any,
) -> dict[str, Any]:
    """Measure prepared text without labels; memoization never removes rows.

    Content positions follow the tokenizer mask, retaining unknown tokens.
    Window coverage uses the
    same packed-token denominator and L=254/K=4 policy as the model adapter.
    """
    if not reviews or len(reviews) != len(descriptions):
        raise ValueError("D07 requires aligned nonempty review and description sequences.")
    if any(not isinstance(text, str) for text in (*reviews, *descriptions)):
        raise TypeError("D07 inputs must be prepared strings.")
    def encode(text: str) -> list[int]:
        ids = tokenizer.encode(text, add_special_tokens=False, truncation=False)
        if not isinstance(ids, list) or any(type(value) is not int or value < 0 for value in ids):
            raise ValueError("Tokenizer returned invalid content IDs.")
        return ids

    def usable(text: str, retained: int | None = None) -> bool:
        encoded = tokenizer(
            text, add_special_tokens=False, truncation=False, return_special_tokens_mask=True,
            return_attention_mask=False, return_token_type_ids=False,
        )
        mask = encoded["special_tokens_mask"]
        if len(mask) != len(encoded["input_ids"]) or any(value not in (0, 1) for value in mask):
            raise ValueError("Tokenizer returned an invalid special-token mask.")
        return any(value == 0 for value in mask[:retained])

    desc_cache = {}
    for text in dict.fromkeys(descriptions):
        encoded = encode_description(text.split(), encode)
        description_eligible = usable(text)
        desc_cache[text] = (encoded, description_eligible)
    desc_rows = [desc_cache[text] for text in descriptions]
    review_cache = {text: encode_review(text.split(), encode) for text in dict.fromkeys(reviews)}
    review_rows = [review_cache[text] for text in reviews]
    review_usable = {text: usable(" ".join(item.units), len(item.input_ids))
                     for text, item in review_cache.items()}
    usable_reviews = sum(review_usable[text] for text in reviews)
    unknown_only = sum(bool(item.input_ids) and all(token == tokenizer.unk_token_id for token in item.input_ids)
                       for item in review_rows)
    eligible = sum(item[1] for item in desc_rows)
    truncated = sum(item.truncated for item in review_rows)

    def desc_summary(items: Sequence[Any]) -> dict[str, Any]:
        return {
            "token_coverage": distribution([item[0].token_coverage for item in items]),
            "windows_total": distribution([item[0].windows_total for item in items]),
            "windows_used": distribution([item[0].windows_used for item in items]),
            "content_tokens": distribution([item[0].total_tokens for item in items]),
            "coverage_below_one": sum(item[0].token_coverage < 1 for item in items),
            "more_than_four_windows": sum(item[0].windows_total > 4 for item in items),
            "pathological_word_descriptions": sum(bool(item[0].warnings) for item in items),
        }

    return {
        "rows": len(reviews), "eligible_rows": eligible, "ineligible_rows": len(reviews) - eligible,
        "eligibility_rate": eligible / len(reviews), "m4_e_required_if_selected": eligible != len(reviews),
        "usable_review_rows": usable_reviews, "unknown_only_review_rows": unknown_only,
        "truncated_reviews": truncated,
        "review_truncation_rate": truncated / len(reviews),
        "head_tail_ablation_required": truncated / len(reviews) > 0.01,
        "pathological_word_reviews": sum(bool(item.warnings) for item in review_rows),
        "review_content_tokens": distribution([item.total_tokens for item in review_rows]),
        "description_rows": desc_summary(desc_rows),
        "unique_prepared_descriptions": desc_summary(list(desc_cache.values())),
    }


def run_context_audit(
    data: Path, output: Path, *, backbones_config: Path = Path("configs/backbones.yaml"),
    segmenter_config: Path = Path("configs/text/segmenter.yaml"), local_files_only: bool = False,
) -> dict[str, Any]:
    """Verify sources, audit Train with three pinned tokenizers, and write once."""
    if output.exists() or output.is_symlink():
        raise FileExistsError("D07 output exists; preserve the completed measurement.")
    specs = load_backbone_specs(backbones_config)
    verify_corpora(data)
    frame = load_benchmark(data / "raw/vispamdetection", ("train",), with_labels=False)
    if frame["row_id"].tolist() != [f"train:{index}" for index in range(14284)]:
        raise ValueError("D07 requires all original-order benchmark Train rows.")
    for name in FOLD_HASHES:
        if set(load_manifest(name, directory=data / "manifests")) != set(frame["row_id"]):
            raise ValueError("Frozen fold population differs from D07 Train.")
    cache = CachedSegmenter(data / "interim/segmented_v2.parquet", config_path=segmenter_config)
    light_reviews = [project_light_v2(text) for text in frame["review_text"]]
    light_descriptions = [project_light_v2(text) for text in frame["product_description"]]
    rows = frame["row_id"].tolist()
    results = {}
    for name, spec in specs.items():
        started = perf_counter()
        tokenizer, hashes = pinned_tokenizer(spec, local_files_only=local_files_only)
        reviews = [cache.segment(row) for row in rows] if spec.segmented else light_reviews
        descriptions = ([cache.segment(row, "description") for row in rows]
                        if spec.segmented else light_descriptions)
        results[name] = {
            "hf_id": spec.hf_id, "revision": spec.revision,
            "tokenizer_class": type(tokenizer).__name__, "tokenizer_files_sha256": hashes,
            **measure_context(reviews, descriptions, tokenizer),
            "elapsed_seconds": perf_counter() - started,
        }
    package = Path(__file__).resolve().parents[1]
    files = (
        "data/context_audit.py", "data/vispam.py", "data/fingerprints.py", "data/manifests.py",
        "models/backbones.py", "text/normalize.py", "text/segment.py", "text/units.py", "text/windows.py",
    )
    result = {
        "version": "context_audit_v1", "population": "P_bench Train", "rows": len(frame),
        "labels_loaded": False, "held_out_loaded": False, "model_fits": 0,
        "window_policy": {"L": 254, "K": 4, "index_rounding": "half_up"},
        "coverage_denominator": "all packed content tokens before pathological-word clipping",
        "primary_weighting": "one observation per Train row; unique descriptions are secondary",
        "token_usability": "content positions (special_tokens_mask=0); unknown IDs remain content",
        "source_hashes": {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}},
        "fold_hashes": FOLD_HASHES, "preprocess_version": "project_light_v2",
        "segmentation_cache_sha256": sha256((data / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "config_hashes": {"backbones": sha256(backbones_config.read_bytes()).hexdigest(),
                          "segmenter": sha256(segmenter_config.read_bytes()).hexdigest()},
        "source_files_sha256": {name: sha256((package / name).read_bytes()).hexdigest() for name in files},
        "versions": {name: importlib.metadata.version(name) for name in (
            "numpy", "pandas", "transformers", "tokenizers", "sentencepiece", "huggingface_hub", "pyarrow",
        )},
        **code_identity(), "backbones": results,
    }
    write_once(output, json_bytes(result))
    return result
