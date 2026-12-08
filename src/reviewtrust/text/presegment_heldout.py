"""E02 prerequisite: label-free held-out, VietTrust-Live and robustness pre-segmentation.

Writes a separate private cache ``data/interim/segmented_heldout_v2.parquet`` (plus
``.sha256`` sidecar) with the exact pinned D05 ``Segmenter`` resources, leaving the
frozen ``configs/text/segmenter.yaml`` and ``data/interim/segmented_v2.parquet`` files
untouched byte-for-byte. No held-out labels are ever read or parsed here.
"""

import json
import re
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import Any, Protocol, cast

import yaml

from reviewtrust.data import fingerprints
from reviewtrust.data.annotation_io import git_gate
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.vispam import load_benchmark, load_raw
from reviewtrust.evaluation.robustness import (
    TRANSFORMS,
    load_robustness_config,
    load_teencode,
    transformer,
)
from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.normalize import normalize_with_offsets, project_light_v2
from reviewtrust.text.segment import (
    DEFAULT_CONFIG,
    CachedSegmenter,
    SegmentedRow,
    Segmenter,
    load_segmenter_config,
    sha256_file,
    write_segmented_cache,
)

_DIGEST_RE = re.compile(r"[0-9a-f]{64}")
_CONFIG_FIELDS = {
    "version",
    "segmenter_config",
    "segmenter_config_sha256",
    "d05_cache_path",
    "d05_cache_sha256",
    "robustness_config",
    "robustness_config_sha256",
    "output_cache_path",
    "live_v1_facts",
    "live_v3_facts",
    "expected_counts",
}
_EXPECTED_SPLIT_KEYS = {
    "vispam:dev",
    "vispam:test",
    "vispam_raw_only:test",
    "uit:test",
    "live:v1",
    "live:v3",
}


class TextSegmenter(Protocol):
    """Minimal segmenter protocol so CPU tests can inject a deterministic double."""

    def normalize_tone(self, text: str) -> str: ...

    def segment(self, text: str) -> str: ...


def _repo_root(config_path: Path) -> Path:
    resolved = config_path.resolve()
    for parent in resolved.parents:
        if (parent / "configs").is_dir() and (parent / "reproducibility").is_dir():
            return parent
    return Path(__file__).resolve().parents[3]


def _resolve(root: Path, reference: str) -> Path:
    path = Path(reference)
    return path if path.is_absolute() else (root / path).resolve()


def load_heldout_presegment_config(path: Path) -> dict[str, Any]:
    """Validate the pinned E02 held-out pre-segmentation configuration."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _CONFIG_FIELDS:
        raise ValueError("Expected the complete presegment_heldout_v1 config.")
    if cfg["version"] != "presegment_heldout_v1":
        raise ValueError("Unsupported held-out pre-segmentation config version.")
    for key in (
        "segmenter_config",
        "d05_cache_path",
        "robustness_config",
        "output_cache_path",
        "live_v1_facts",
        "live_v3_facts",
    ):
        if not isinstance(cfg[key], str) or not cfg[key].strip():
            raise ValueError(f"Expected nonempty path string for {key}.")
    for key in ("segmenter_config_sha256", "d05_cache_sha256", "robustness_config_sha256"):
        if not isinstance(cfg[key], str) or _DIGEST_RE.fullmatch(cfg[key]) is None:
            raise ValueError(f"Expected SHA-256 hex digest for {key}.")
    counts = cfg["expected_counts"]
    if (
        not isinstance(counts, dict)
        or set(counts) != _EXPECTED_SPLIT_KEYS
        or any(type(value) is not int or value < 1 for value in counts.values())
    ):
        raise ValueError("Expected positive integer counts for every held-out split.")
    return cast(dict[str, Any], cfg)


def heldout_presegment_plan(config_path: Path) -> dict[str, Any]:
    """Return a data-free plan of E02 pre-segmentation counts and pinned hashes."""
    cfg = load_heldout_presegment_config(config_path)
    counts = cfg["expected_counts"]
    total = sum(counts.values()) + len(TRANSFORMS) * counts["vispam:test"]
    return {
        "version": "presegment_heldout_plan_v1",
        "config_sha256": sha256_file(config_path),
        "gate_required": "design-freeze",
        "output_cache_path": cfg["output_cache_path"],
        "d05_cache_preserved": cfg["d05_cache_path"],
        "expected_counts": dict(counts),
        "robustness_transforms": list(TRANSFORMS),
        "expected_robustness_rows_per_transform": counts["vispam:test"],
        "expected_total_cache_rows": total,
        "labels_read": False,
        "test_evaluated": False,
        "note": (
            "repeated_characters is pre-segmented for all Test rows without reading labels; "
            "E05 selects only gold NO-SPAM rows at the single Test event."
        ),
    }


def _raw_only_test_rows(vispam_dir: Path, bench_test: Any) -> Any:
    """Return the P_raw-only Test rows without reading any label column (DATA_SPEC §5.2)."""
    raw_test = load_raw(vispam_dir, ("test",), with_labels=False)
    bench_keys = set(bench_test["product_key"] + "\x00" + bench_test["review_text"])
    raw_keys = raw_test["product_key"] + "\x00" + raw_test["review_text"]
    return raw_test[~raw_keys.isin(bench_keys)]


def _load_live_source(facts_path: Path, data_path: Path) -> tuple[str, list[tuple[str, str, str]]]:
    """Verify one private VietTrust-Live JSON by SHA-256 and extract unlabeled review/description texts."""
    facts = json.loads(facts_path.read_text(encoding="utf-8"))
    expected_sha = facts["dataset_sha256"]
    raw_bytes = data_path.read_bytes()
    fingerprints.verify_digest(raw_bytes, expected_sha)
    document = json.loads(raw_bytes)
    products = {product["product_index"]: product for product in document["products"]}
    records: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for review in document["reviews"]:
        live_id = review["live_id"]
        if not isinstance(live_id, str) or not live_id or live_id in seen:
            raise ValueError("Invalid or duplicate VietTrust-Live review identifier.")
        seen.add(live_id)
        product = products[review["product_index"]]
        text = review["text"]
        description = product["description"]
        if not isinstance(text, str) or not isinstance(description, str):
            raise TypeError("VietTrust-Live review and description must be strings.")
        records.append((live_id, text, description))
    if len(records) != int(facts["reviews"]):
        raise ValueError("VietTrust-Live review count disagrees with its facts record.")
    return expected_sha, records


def build_heldout_cache(
    config_path: Path,
    data_dir: Path,
    output: Path | None = None,
    *,
    repo_root: Path | None = None,
    segmenter_factory: Callable[[Path], TextSegmenter] | None = None,
    has_gate: Callable[[str], bool] | None = None,
    verify_sources: bool = True,
) -> dict[str, Any]:
    """Pre-segment Dev, Test, raw-only Test, UIT Test, Live v1/v3 and 4 Test robustness transforms.

    Refuses to overwrite an existing cache or sidecar, requires ``design-freeze``,
    preserves ``configs/text/segmenter.yaml`` and ``data/interim/segmented_v2.parquet``
    byte-for-byte, and never accesses any split labels.
    """
    root = (repo_root or _repo_root(config_path)).resolve()
    gate = (lambda tag: git_gate(root, tag)) if has_gate is None else has_gate
    if gate("design-freeze") is not True:
        raise SchemaError("Held-out pre-segmentation requires the design-freeze gate.")

    cfg = load_heldout_presegment_config(config_path)
    segmenter_cfg_path = _resolve(root, cfg["segmenter_config"])
    if sha256_file(segmenter_cfg_path) != cfg["segmenter_config_sha256"]:
        raise ValueError("Frozen segmenter.yaml differs from its pinned SHA-256.")
    load_segmenter_config(segmenter_cfg_path)

    rob_cfg_path = _resolve(root, cfg["robustness_config"])
    if sha256_file(rob_cfg_path) != cfg["robustness_config_sha256"]:
        raise ValueError("Frozen robustness_v1.yaml differs from its pinned SHA-256.")
    rob_cfg = load_robustness_config(rob_cfg_path)
    if rob_cfg["status"] != "frozen":
        raise ValueError("Robustness config must be frozen before pre-segmenting Test transforms.")
    dictionary = load_teencode(rob_cfg_path.parent / rob_cfg["teencode_dictionary"])

    data_resolved = data_dir.resolve()
    d05_path = _resolve(root, cfg["d05_cache_path"])
    if not d05_path.is_file() or sha256_file(d05_path) != cfg["d05_cache_sha256"]:
        raise ValueError("Frozen D05 cache is missing or differs from its pinned SHA-256.")

    target = (output or _resolve(root, cfg["output_cache_path"])).resolve()
    if target == d05_path.resolve():
        raise ValueError("Held-out cache output must not overwrite the frozen D05 cache.")
    if target.exists() or target.with_suffix(target.suffix + ".sha256").exists():
        raise FileExistsError("Held-out segmented cache already exists; keep the recorded artifact.")

    if verify_sources:
        fingerprints.verify_corpora(data_resolved)
    manifests_dir = data_resolved / "manifests"
    manifests_before = (
        {p.name: sha256_file(p) for p in sorted(manifests_dir.glob("*")) if p.is_file()}
        if manifests_dir.is_dir()
        else {}
    )

    live_v1_sha, live_v1 = _load_live_source(
        _resolve(root, cfg["live_v1_facts"]),
        data_resolved / "live/viettrust_live.json",
    )
    live_v3_sha, live_v3 = _load_live_source(
        _resolve(root, cfg["live_v3_facts"]),
        data_resolved / "live/v3/viettrust_live_v3.json",
    )
    expected = cfg["expected_counts"]

    vispam_dir = data_resolved / "raw/vispamdetection"
    dev_frame = load_benchmark(vispam_dir, ("dev",), with_labels=False)
    test_frame = load_benchmark(vispam_dir, ("test",), with_labels=False)
    raw_only_frame = _raw_only_test_rows(vispam_dir, test_frame)

    uit_test_path = data_resolved / "raw/UIT-ViSD4SA/data/test.jsonl"
    uit_test_bytes = uit_test_path.read_bytes()
    if verify_sources:
        fingerprints.verify_digest(uit_test_bytes, fingerprints.UIT_FILES["data/test.jsonl"])
    # Parse only the input "text" field; never read "labels".
    uit_texts = [
        json.loads(line)["text"]
        for line in uit_test_bytes.decode("utf-8").splitlines()
        if line.strip()
    ]
    if not all(isinstance(text, str) for text in uit_texts):
        raise RuntimeError("Unexpected UIT test text structure.")

    observed_counts = {
        "vispam:dev": len(dev_frame),
        "vispam:test": len(test_frame),
        "vispam_raw_only:test": len(raw_only_frame),
        "uit:test": len(uit_texts),
        "live:v1": len(live_v1),
        "live:v3": len(live_v3),
    }
    if observed_counts != expected:
        raise RuntimeError(f"Observed held-out row counts {observed_counts} differ from {expected}.")

    segmenter = Segmenter(segmenter_cfg_path) if segmenter_factory is None else segmenter_factory(segmenter_cfg_path)
    memo: dict[str, str] = {}
    rows: list[SegmentedRow] = []
    empty_fields = 0
    empty_by_split: dict[str, int] = {}
    clauses_total = 0
    fields_segmented = 0

    def process(raw: str, *, split_key: str, review: bool) -> str:
        nonlocal empty_fields, clauses_total, fields_segmented
        fields_segmented += 1
        light = project_light_v2(raw)
        if not light.strip():
            empty_fields += 1
            empty_by_split[split_key] = empty_by_split.get(split_key, 0) + 1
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
            clauses_total += len(parts)
        prepared = segmenter.normalize_tone(light)
        if prepared not in memo:
            memo[prepared] = segmenter.segment(prepared)
        return memo[prepared]

    for split_key, frame, prefix in (
        ("vispam:dev", dev_frame, ""),
        ("vispam:test", test_frame, ""),
        ("vispam_raw_only:test", raw_only_frame, "raw_only:"),
    ):
        for row in frame.itertuples(index=False):
            rows.append(
                SegmentedRow(
                    f"{prefix}{row.row_id}",
                    process(row.review_text, split_key=split_key, review=True),
                    process(row.product_description, split_key=split_key, review=False),
                )
            )

    for index, raw_text in enumerate(uit_texts):
        rows.append(
            SegmentedRow(
                f"uit:test:{index}",
                process(raw_text, split_key="uit:test", review=True),
            )
        )

    for split_key, live_records in (("live:v1", live_v1), ("live:v3", live_v3)):
        for live_id, raw_text, raw_desc in live_records:
            rows.append(
                SegmentedRow(
                    f"{split_key}:{live_id}",
                    process(raw_text, split_key=split_key, review=True),
                    process(raw_desc, split_key=split_key, review=False),
                )
            )

    rows_by_split: dict[str, int] = dict(observed_counts)
    robustness_stats: dict[str, dict[str, int]] = {}
    test_pairs = list(zip(test_frame["row_id"].tolist(), test_frame["review_text"].tolist(), strict=True))
    for name in TRANSFORMS:
        apply_fn = transformer(name, rob_cfg, dictionary)
        split_key = f"robustness:{name}:test"
        changed = 0
        for row_id, raw_text in test_pairs:
            transformed = apply_fn(row_id, raw_text)
            changed += int(transformed != raw_text)
            rows.append(
                SegmentedRow(
                    f"robustness:{name}:{row_id}",
                    process(transformed, split_key=split_key, review=True),
                )
            )
        rows_by_split[split_key] = len(test_pairs)
        robustness_stats[name] = {
            "total_rows": len(test_pairs),
            "changed_rows": changed,
            "unchanged_rows": len(test_pairs) - changed,
        }

    source_hashes = {
        **(
            {**fingerprints.ARCHIVES, **fingerprints.FILES, **fingerprints.UIT_FILES}
            if verify_sources
            else {"uit:test": sha256(uit_test_bytes).hexdigest()}
        ),
        "live:v1": live_v1_sha,
        "live:v3": live_v3_sha,
        "robustness_config": cfg["robustness_config_sha256"],
        "teencode_dictionary": rob_cfg["teencode_dictionary_sha256"],
    }
    digest = write_segmented_cache(target, rows, source_hashes, config_path=segmenter_cfg_path)
    cached = CachedSegmenter(target, expected_sha256=digest, config_path=segmenter_cfg_path)
    for row in rows:
        if cached.segment(row.row_id) != row.review_segmented:
            raise RuntimeError("Held-out review cache round-trip mismatch.")
        if (
            row.description_segmented is not None
            and cached.segment(row.row_id, "description") != row.description_segmented
        ):
            raise RuntimeError("Held-out description cache round-trip mismatch.")

    if sha256_file(segmenter_cfg_path) != cfg["segmenter_config_sha256"]:
        raise RuntimeError("Frozen segmenter.yaml changed during held-out pre-segmentation.")
    if sha256_file(d05_path) != cfg["d05_cache_sha256"]:
        raise RuntimeError("Frozen D05 cache changed during held-out pre-segmentation.")
    manifests_after = (
        {p.name: sha256_file(p) for p in sorted(manifests_dir.glob("*")) if p.is_file()}
        if manifests_dir.is_dir()
        else {}
    )
    if manifests_before != manifests_after:
        raise RuntimeError("Frozen manifest bytes changed during held-out pre-segmentation.")

    return {
        "version": "heldout_presegment_v1",
        "task": "E02",
        "scope": "Label-free pre-segmentation counts and hashes only. No text, rows or labels.",
        "preprocess_version": "project_light_v2",
        "cache_version": "segmented_v2",
        "cache_path": cfg["output_cache_path"],
        "cache_sha256": digest,
        "cache_rows": len(cached),
        "rows_by_split": rows_by_split,
        "key_formats": {
            "vispam:dev": "dev:{index}",
            "vispam:test": "test:{index}",
            "vispam_raw_only:test": "raw_only:test:{raw_index}",
            "uit:test": "uit:test:{index}",
            "live:v1": "live:v1:{live_id}",
            "live:v3": "live:v3:{live_id}",
            "robustness": "robustness:{transform}:test:{index}",
        },
        "robustness": {
            "config_sha256": cfg["robustness_config_sha256"],
            "teencode_dictionary_sha256": rob_cfg["teencode_dictionary_sha256"],
            "seed": rob_cfg["seed"],
            "transforms": robustness_stats,
            "repeated_characters_note": (
                "Pre-segmented for all 3,963 Test rows without reading labels; "
                "E05 scores only gold NO-SPAM rows per ML_SPEC §11."
            ),
        },
        "segmented_fields": fields_segmented,
        "unique_segmentation_inputs": len(memo),
        "empty_step3_fields": empty_fields,
        "empty_step3_fields_by_split": empty_by_split,
        "review_clauses": clauses_total,
        "round_trip_verified_fields": fields_segmented,
        "segmenter_config_sha256": cfg["segmenter_config_sha256"],
        "segmenter_config_unchanged": True,
        "d05_cache_sha256": cfg["d05_cache_sha256"],
        "d05_cache_unchanged": True,
        "manifest_hashes_unchanged": True,
        "manifest_hashes": manifests_before,
        "source_hashes_verified": verify_sources,
        "live_hashes": {"v1": live_v1_sha, "v3": live_v3_sha},
        "labels_read": False,
        "test_evaluated": False,
        "config_sha256": sha256_file(config_path),
    }


__all__ = [
    "DEFAULT_CONFIG",
    "build_heldout_cache",
    "heldout_presegment_plan",
    "load_heldout_presegment_config",
]
