"""Compute E04 Test-event statistics and export leak-checked public aggregates."""

import json
import re
from collections.abc import Collection, Hashable, Mapping, Sequence
from hashlib import sha256
from math import isfinite
from numbers import Real
from pathlib import Path
from statistics import mean, stdev
from typing import Any, cast

import numpy as np
from numpy.typing import NDArray

from reviewtrust.constants import LABELS
from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.evaluation.metrics import confusion, per_class_report
from reviewtrust.evaluation.stats import holm, wilson_interval
from reviewtrust.evaluation.test_event import (
    IDENTITY_FILE,
    PHASES,
    SUMMARY_FILE,
    VERSION,
    EventError,
    fingerprint,
    phase_registry,
    read_completed,
)
from reviewtrust.evaluation.test_event_guard import GUARD_CLASSICAL_FILES, GUARD_NEURAL_FILES
from reviewtrust.evaluation.test_event_guard_metrics import _read_rows
from reviewtrust.models.classical import CLASSICAL_MODELS

STATS_VERSION = "e04_guard_stats_v1"
ENVELOPE_VERSION = "test_event_public_report_v1"
MANIFEST_VERSION = "test_event_public_manifest_v1"
DEFAULT_REPLICATES = 2000
DEFAULT_SEED = 2026
DEFAULT_ALPHA = 0.05
MIN_VALID_REPLICATES = 1900
DEFAULT_BEST_CLASSICAL = "M2w"
SEEDS = (13, 42, 2026)
MULTI_SEED_ROLES: Mapping[str, str] = {
    "M4": "secondary_seed_variation_runtime_model",
    "M5": "secondary_seed_variation_context_model",
    "R1": "extension_author_protocol_research_only",
}
HOLM_FAMILY = ("C1", "C2")
HOLM_MISSING_POLICY = "retain_family_size_two_with_conservative_unit_placeholder_for_missing_pvalue"
PUBLIC_OUTPUT_DIR = Path("reproducibility/metrics")
REPLAY_EXPORTS: tuple[tuple[str, str], ...] = (
    ("e03_guard_metrics.json", "e03_guard_test.json"),
    ("e07_insight_metrics.json", "e07_insight_test.json"),
    ("e08_policy_metrics.json", "e08_endtoend_test.json"),
    ("e09_matchgate_metrics.json", "e09_matchgate_test.json"),
)
STATS_FILENAME = "e04_guard_stats.json"
MANIFEST_FILENAME = "test_event_manifest.json"
PUBLIC_EXPORT_FILES = frozenset({*(target for _, target in REPLAY_EXPORTS), STATS_FILENAME, MANIFEST_FILENAME})
EXCLUDED_PRIVATE_OUTPUTS = ("classical/*.jsonl", "neural/*.jsonl", "e09_matchgate_predictions.jsonl")
BENCHMARK_GUARD_FILES = tuple(
    sorted(name for name in (*GUARD_CLASSICAL_FILES, *GUARD_NEURAL_FILES) if name.startswith("guard-benchmark."))
)
FORBIDDEN_PUBLIC_KEYS = frozenset({
    "annotator",
    "clean_tokenized_comment",
    "comment",
    "description",
    "display_text",
    "email",
    "gold_spans",
    "item_id",
    "item_ids",
    "logits",
    "note",
    "notes",
    "phone",
    "predictions",
    "product_description",
    "product_key",
    "product_keys",
    "product_name",
    "product_names",
    "raw_logits",
    "raw_text",
    "review",
    "review_id",
    "review_ids",
    "review_text",
    "row_id",
    "row_ids",
    "sv1",
    "sv2",
    "text",
    "user_id",
    "username",
})
_TOKEN_RE = re.compile(r"[^\s,;\"'()\[\]{}]+")


def _reject_constant(_: str) -> Any:
    raise ValueError("Non-finite JSON constant is not allowed.")


def _load_json_object(path: Path, label: str) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise EventError(f"Required {label} file is missing or invalid.")
    try:
        parsed = json.loads(path.read_bytes().decode("utf-8"), parse_constant=_reject_constant)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise EventError(f"Could not decode {label} JSON.") from exc
    if not isinstance(parsed, dict):
        raise EventError(f"Expected a JSON object in {label}.")
    return cast(dict[str, Any], parsed)


def _fast_macro_f1(labels: NDArray[np.int64], predicted: NDArray[np.int64]) -> float:
    """Compute fixed four-class macro-F1 with zero_division=0 via confusion bincount."""
    counts = np.bincount(labels * 4 + predicted, minlength=16).reshape(4, 4)
    diagonal = np.diagonal(counts).astype(np.float64)
    denominator = (counts.sum(axis=0) + counts.sum(axis=1)).astype(np.float64)
    scores = np.divide(2.0 * diagonal, denominator, out=np.zeros(4, dtype=np.float64), where=denominator > 0)
    return float(scores.mean())


def _is_valid_cluster(value: Any) -> bool:
    if value is None or isinstance(value, bool) or not isinstance(value, Hashable):
        return False
    return not (isinstance(value, Real) and not isfinite(float(value)))


def _seed_stats(values: Sequence[float]) -> dict[str, float | int]:
    floats = [float(value) for value in values]
    if len(floats) < 2 or not all(isfinite(value) for value in floats):
        raise ValueError("Seed variation summary requires at least two finite measurements.")
    return {
        "mean": float(mean(floats)),
        "sd": float(stdev(floats)),
        "ddof": 1,
        "min": min(floats),
        "max": max(floats),
        "n": len(floats),
    }


def _benchmark_filename(model: str, seed: int) -> str:
    return f"guard-benchmark.{model}.seed{seed}.jsonl"


def _paths_overlap(left: Path, right: Path) -> bool:
    a, b = left.resolve(), right.resolve()
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def verify_event_receipt(event_dir: Path, *, allow_synthetic: bool = False) -> tuple[dict[str, Any], str]:
    """Verify event.json, every registered phase output hash, and event_receipt.json verbatim."""
    if event_dir.is_symlink() or not event_dir.is_dir():
        raise EventError("The Test event directory is missing or invalid.")
    identity = _load_json_object(event_dir / IDENTITY_FILE, IDENTITY_FILE)
    mode = identity.get("mode")
    allowed_modes = {"test", "synthetic"} if allow_synthetic else {"test"}
    if identity.get("version") != VERSION or mode not in allowed_modes:
        raise EventError("The saved event mode or version is not permitted for this operation.")
    registry = phase_registry()
    phases = {phase: read_completed(event_dir, phase, registry[phase]) for phase in PHASES}
    expected = {
        "status": "recorded",
        "identity": identity,
        "started_utc": phases["classical"]["started_utc"],
        "completed_utc": phases["replay"]["completed_utc"],
        "phases": {phase: phases[phase]["files_sha256"] for phase in PHASES},
    }
    receipt_path = event_dir / SUMMARY_FILE
    if receipt_path.is_symlink() or not receipt_path.is_file():
        raise EventError("The Test event receipt file is missing or invalid.")
    if receipt_path.read_bytes() != json_bytes(expected):
        raise EventError("The saved event receipt disagrees with the verified phase checksums.")
    return expected, fingerprint(receipt_path)


def assert_public_aggregate_safe(payload: Any, *, forbidden_values: Collection[str] = ()) -> None:
    """Reject non-finite values, row-level keys, and leaked private identifiers before export."""
    blocked = {value for value in forbidden_values if value}
    stack: list[Any] = [payload]
    while stack:
        current = stack.pop()
        if current is None or isinstance(current, (bool, int)):
            continue
        if isinstance(current, float):
            if not isfinite(current):
                raise ValueError("Public aggregate output cannot contain non-finite floating-point values.")
            continue
        if isinstance(current, str):
            if blocked and (current in blocked or any(token in blocked for token in _TOKEN_RE.findall(current))):
                raise ValueError("Public aggregate output contains a forbidden private identifier.")
            continue
        if isinstance(current, (list, tuple)):
            stack.extend(current)
            continue
        if isinstance(current, Mapping):
            for key, value in current.items():
                if not isinstance(key, str):
                    raise TypeError("Public aggregate output requires string object keys.")
                if key.casefold() in FORBIDDEN_PUBLIC_KEYS:
                    raise ValueError(f"Public aggregate output contains a forbidden private key: {key}.")
                if blocked and key in blocked:
                    raise ValueError("Public aggregate output contains a forbidden private identifier.")
                stack.append(value)
            continue
        raise ValueError(f"Unsupported public aggregate value type: {type(current).__name__}.")


def load_best_classical(root: Path, expected: str = DEFAULT_BEST_CLASSICAL) -> str:
    """Confirm the registered best classical baseline recorded in classical_cv.json."""
    record = _load_json_object(root / "reproducibility/metrics/classical_cv.json", "classical_cv.json")
    selected = record.get("best_classical")
    if not isinstance(selected, str) or selected not in CLASSICAL_MODELS or selected != expected:
        raise EventError("The recorded best classical baseline differs from the frozen expectation.")
    return selected


def paired_macro_f1_comparison(
    rows_a: Sequence[Mapping[str, Any]],
    rows_b: Sequence[Mapping[str, Any]],
    *,
    comparison_id: str,
    model_a: str,
    model_b: str,
    file_a: str,
    file_b: str,
    replicates: int = DEFAULT_REPLICATES,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    """Estimate macro-F1(A) - macro-F1(B) with the frozen paired product-cluster bootstrap."""
    if len(rows_a) != len(rows_b) or not rows_a:
        raise ValueError("Paired Test predictions must be nonempty and align row for row.")
    golds: list[int] = []
    pred_a: list[int] = []
    pred_b: list[int] = []
    clusters: list[Any] = []
    excluded = 0
    for left, right in zip(rows_a, rows_b, strict=True):
        cluster_a, cluster_b = left.get("cluster"), right.get("cluster")
        if (
            left["row_id"] != right["row_id"]
            or left["gold"] != right["gold"]
            or not _is_valid_cluster(cluster_a)
            or not _is_valid_cluster(cluster_b)
            or cluster_a != cluster_b
            or type(cluster_a) is not type(cluster_b)
        ):
            raise ValueError("Paired Test predictions do not align on row_id, gold label, and cluster.")
        if left["predicted"] is None or right["predicted"] is None:
            excluded += 1
            continue
        golds.append(int(left["gold"]))
        pred_a.append(int(left["predicted"]))
        pred_b.append(int(right["predicted"]))
        clusters.append(cluster_a)
    if not golds:
        raise ValueError("Paired Test comparison has no jointly scored rows.")
    y_arr = np.asarray(golds, dtype=np.int64)
    a_arr = np.asarray(pred_a, dtype=np.int64)
    b_arr = np.asarray(pred_b, dtype=np.int64)
    result = paired_cluster_bootstrap(y_arr, a_arr, b_arr, clusters, _fast_macro_f1, n=replicates, seed=seed)
    return {
        "id": comparison_id,
        "model_a": model_a,
        "model_b": model_b,
        "file_a": file_a,
        "file_b": file_b,
        "metric": "macro_f1",
        "replicates": int(replicates),
        "seed": int(seed),
        "min_valid_replicates": MIN_VALID_REPLICATES,
        "total_rows": len(rows_a),
        "paired_scored_rows": len(golds),
        "excluded_ineligible_rows": excluded,
        "clusters": len(set(clusters)),
        "score_a": _fast_macro_f1(y_arr, a_arr),
        "score_b": _fast_macro_f1(y_arr, b_arr),
        "estimate": float(result.estimate),
        "ci95_lower": result.ci_lower,
        "ci95_upper": result.ci_upper,
        "p_value": result.p_value,
        "valid_replicates": result.valid_replicates,
        "missing_class_replicates": int(replicates) - result.valid_replicates,
        "status": result.status,
    }


def adjust_primary_family(
    comparisons: Mapping[str, Mapping[str, Any]],
    *,
    alpha: float = DEFAULT_ALPHA,
) -> dict[str, dict[str, Any]]:
    """Apply Holm-Bonferroni across the registered primary family, preserving full family size."""
    if not comparisons:
        raise ValueError("Expected at least one registered comparison for Holm adjustment.")
    if isinstance(alpha, bool) or not isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ValueError("Expected a significance level alpha strictly between 0 and 1.")
    keys = list(comparisons)
    raw_pvalues: list[float] = []
    estimable: list[bool] = []
    for key in keys:
        entry = comparisons[key]
        status = entry.get("status")
        pvalue = entry.get("p_value")
        if status == "ok":
            if isinstance(pvalue, bool) or not isinstance(pvalue, Real):
                raise ValueError(f"Comparison {key} marked ok is missing a numeric p_value.")
            raw_pvalues.append(float(pvalue))
            estimable.append(True)
        elif status == "not_estimable" and pvalue is None:
            # Keep the registered family denominator unchanged when one contrast is not estimable.
            raw_pvalues.append(1.0)
            estimable.append(False)
        else:
            raise ValueError(f"Comparison {key} has an invalid bootstrap status or p_value.")
    adjusted = holm(raw_pvalues)
    output: dict[str, dict[str, Any]] = {}
    for key, is_ok, adj in zip(keys, estimable, adjusted, strict=True):
        output[key] = {
            **comparisons[key],
            "alpha": float(alpha),
            "p_value_holm": float(adj) if is_ok else None,
            "significant": bool(adj < alpha) if is_ok else None,
        }
    return output


def summarize_model_seeds(
    event_dir: Path,
    model: str,
    *,
    seeds: Sequence[int] = SEEDS,
    role: str,
) -> dict[str, Any]:
    """Summarize multi-seed benchmark Test metrics as sample mean and SD (ddof=1)."""
    ordered_seeds = tuple(int(seed) for seed in seeds)
    if len(ordered_seeds) < 2 or len(set(ordered_seeds)) != len(ordered_seeds):
        raise ValueError("Seed summary requires at least two distinct integer seeds.")
    files: dict[str, str] = {}
    per_seed: dict[str, dict[str, Any]] = {}
    reference_ids: list[tuple[str, int]] | None = None
    for seed in ordered_seeds:
        filename = _benchmark_filename(model, seed)
        rows = _read_rows(event_dir / filename)
        identities = [(str(row["row_id"]), int(row["gold"])) for row in rows]
        if reference_ids is None:
            reference_ids = identities
        elif identities != reference_ids:
            raise ValueError(f"Seed prediction files for {model} do not align on row_id and gold.")
        scored = [row for row in rows if row["predicted"] is not None]
        if not scored:
            raise ValueError(f"Seed prediction file for {model} seed {seed} has no scored rows.")
        report = per_class_report([row["gold"] for row in scored], [row["predicted"] for row in scored])
        files[str(seed)] = filename
        per_seed[str(seed)] = {
            "rows": len(rows),
            "scored_rows": len(scored),
            "coverage": len(scored) / len(rows),
            "macro_f1": float(report["macro_f1"]),
            "accuracy": float(report["accuracy"]),
            "weighted_f1": float(report["weighted_f1"]),
            "per_class_f1": {label: float(report["per_class"][label]["f1"]) for label in LABELS},
            "per_class_recall": {label: float(report["per_class"][label]["recall"]) for label in LABELS},
        }
    return {
        "model": model,
        "role": role,
        "seeds": list(ordered_seeds),
        "files": files,
        "macro_f1": _seed_stats([per_seed[str(seed)]["macro_f1"] for seed in ordered_seeds]),
        "accuracy": _seed_stats([per_seed[str(seed)]["accuracy"] for seed in ordered_seeds]),
        "weighted_f1": _seed_stats([per_seed[str(seed)]["weighted_f1"] for seed in ordered_seeds]),
        "per_class_f1": {
            label: _seed_stats([per_seed[str(seed)]["per_class_f1"][label] for seed in ordered_seeds])
            for label in LABELS
        },
        "per_seed": per_seed,
    }


def recall_wilson_table(event_dir: Path, files: Sequence[str] | None = None) -> dict[str, dict[str, Any]]:
    """Aggregate per-class recall and 95% Wilson intervals for each benchmark ReviewGuard file."""
    selected = tuple(BENCHMARK_GUARD_FILES if files is None else files)
    table: dict[str, dict[str, Any]] = {}
    for filename in selected:
        rows = _read_rows(event_dir / filename)
        scored = [row for row in rows if row["predicted"] is not None]
        if not scored:
            classes: dict[str, dict[str, float | int | None]] = {
                label: {"tp": 0, "support": 0, "recall": None, "ci95_lower": None, "ci95_upper": None}
                for label in LABELS
            }
        else:
            matrix = confusion([row["gold"] for row in scored], [row["predicted"] for row in scored])
            classes = {}
            for index, label in enumerate(LABELS):
                tp = int(matrix[index, index])
                support = int(matrix[index].sum())
                low, high = wilson_interval(tp, support) if support else (None, None)
                classes[label] = {
                    "tp": tp,
                    "support": support,
                    "recall": tp / support if support else None,
                    "ci95_lower": low,
                    "ci95_upper": high,
                }
        table[filename] = {
            "rows": len(rows),
            "scored_rows": len(scored),
            "coverage": len(scored) / len(rows),
            "per_class": classes,
        }
    return table


def _collect_private_row_ids(event_dir: Path) -> set[str]:
    registry = phase_registry()
    row_ids: set[str] = set()
    for phase in ("classical", "neural"):
        for filename in sorted(registry[phase]):
            for line in (event_dir / filename).read_bytes().splitlines():
                if not line.strip():
                    continue
                record = json.loads(line.decode("utf-8"), parse_constant=_reject_constant)
                row_id = record.get("row_id")
                if isinstance(row_id, str) and row_id:
                    row_ids.add(row_id)
    return row_ids


def compute_e04_statistics(
    event_dir: Path,
    *,
    best_classical: str = DEFAULT_BEST_CLASSICAL,
    replicates: int = DEFAULT_REPLICATES,
    seed: int = DEFAULT_SEED,
    alpha: float = DEFAULT_ALPHA,
    verify_receipt: bool = True,
    allow_synthetic: bool = False,
) -> dict[str, Any]:
    """Compute E04 primary C1/C2 bootstrap-Holm tests, multi-seed summaries, and Wilson recalls."""
    if best_classical not in CLASSICAL_MODELS:
        raise ValueError("Expected a registered classical model identifier for C1.")
    receipt_summary: dict[str, Any] | None = None
    receipt_sha256: str | None = None
    if verify_receipt:
        receipt_summary, receipt_sha256 = verify_event_receipt(event_dir, allow_synthetic=allow_synthetic)
    file_best = _benchmark_filename(best_classical, 42)
    file_m4 = _benchmark_filename("M4", 42)
    file_m5 = _benchmark_filename("M5", 42)
    rows_best = _read_rows(event_dir / file_best)
    rows_m4 = _read_rows(event_dir / file_m4)
    rows_m5 = _read_rows(event_dir / file_m5)
    raw_primary = {
        "C1": paired_macro_f1_comparison(
            rows_m4,
            rows_best,
            comparison_id="C1",
            model_a="M4 (seed 42)",
            model_b=f"{best_classical} (seed 42)",
            file_a=file_m4,
            file_b=file_best,
            replicates=replicates,
            seed=seed,
        ),
        "C2": paired_macro_f1_comparison(
            rows_m5,
            rows_m4,
            comparison_id="C2",
            model_a="M5 (seed 42)",
            model_b="M4 (seed 42)",
            file_a=file_m5,
            file_b=file_m4,
            replicates=replicates,
            seed=seed,
        ),
    }
    identity = receipt_summary["identity"] if receipt_summary is not None else {}
    report: dict[str, Any] = {
        "version": STATS_VERSION,
        "task": "E04",
        "event_mode": identity.get("mode"),
        "event_receipt_sha256": receipt_sha256,
        "code_commit": identity.get("code_commit"),
        "alpha": float(alpha),
        "significance_rule": "p_value_holm < alpha",
        "bootstrap": {
            "method": "paired_product_cluster_bootstrap",
            "replicates": int(replicates),
            "seed": int(seed),
            "min_valid_replicates": MIN_VALID_REPLICATES,
            "interval": "percentile_95",
        },
        "holm_family": list(HOLM_FAMILY),
        "holm_not_estimable_policy": HOLM_MISSING_POLICY,
        "best_classical": best_classical,
        "primary_comparisons": adjust_primary_family(raw_primary, alpha=alpha),
        "reference_comparisons": {
            "C3": {
                "partition": "ViSpamReviews Train cv3_row CV only",
                "source": "reproducibility/metrics/loss_study.json",
                "summary": "L0 retained under D-103; not tested on Test.",
            },
            "C4": {
                "partition": "VietTrust-Eval test (30 products)",
                "source": "e08_endtoend_test.json",
                "summary": "Reported with paired product-cluster bootstrap intervals only; no hypothesis test.",
            },
        },
        "seed_summaries": {
            model: summarize_model_seeds(event_dir, model, seeds=SEEDS, role=role)
            for model, role in MULTI_SEED_ROLES.items()
        },
        "per_class_recall_wilson": recall_wilson_table(event_dir),
    }
    row_ids = {str(row["row_id"]) for row in (*rows_best, *rows_m4, *rows_m5)}
    assert_public_aggregate_safe(report, forbidden_values=row_ids)
    return report


def _check_output_directory(event_dir: Path, output_dir: Path) -> None:
    if _paths_overlap(event_dir, output_dir):
        raise EventError("The public export directory must be separate from the private Test event directory.")
    if output_dir.is_symlink():
        raise EventError("The public export directory must not be a symlink.")
    target = output_dir.resolve()
    if any(parent.exists() and not parent.is_dir() for parent in (target, *target.parents)):
        raise EventError("The public export destination parent is not a directory.")
    for filename in sorted(PUBLIC_EXPORT_FILES):
        destination = output_dir / filename
        if destination.exists() or destination.is_symlink():
            raise FrozenArtifactError(f"Public export file already exists: {filename}")


def export_public_test_metrics(
    event_dir: Path,
    output_dir: Path,
    *,
    root: Path | None = None,
    best_classical: str = DEFAULT_BEST_CLASSICAL,
    replicates: int = DEFAULT_REPLICATES,
    seed: int = DEFAULT_SEED,
    alpha: float = DEFAULT_ALPHA,
    allow_synthetic: bool = False,
) -> dict[str, Any]:
    """Verify event_receipt.json, compute E04, leak-check all summaries, and write them once."""
    _check_output_directory(event_dir, output_dir)
    if root is not None:
        load_best_classical(root, expected=best_classical)
    receipt, receipt_sha256 = verify_event_receipt(event_dir, allow_synthetic=allow_synthetic)
    private_row_ids = _collect_private_row_ids(event_dir)
    identity = receipt["identity"]

    e04 = compute_e04_statistics(
        event_dir,
        best_classical=best_classical,
        replicates=replicates,
        seed=seed,
        alpha=alpha,
        verify_receipt=False,
        allow_synthetic=allow_synthetic,
    )
    e04["event_mode"] = identity.get("mode")
    e04["event_receipt_sha256"] = receipt_sha256
    e04["code_commit"] = identity.get("code_commit")

    staged: dict[str, dict[str, Any]] = {STATS_FILENAME: e04}
    replay_hashes = receipt["phases"]["replay"]
    for source_name, target_name in REPLAY_EXPORTS:
        source_payload = _load_json_object(event_dir / source_name, source_name)
        staged[target_name] = {
            "version": ENVELOPE_VERSION,
            "source_file": source_name,
            "source_sha256": replay_hashes[source_name],
            "event_mode": identity.get("mode"),
            "event_receipt_sha256": receipt_sha256,
            "code_commit": identity.get("code_commit"),
            "metrics": source_payload,
        }

    encoded: dict[str, bytes] = {}
    exported_hashes: dict[str, str] = {}
    for filename in sorted(staged):
        assert_public_aggregate_safe(staged[filename], forbidden_values=private_row_ids)
        raw = json_bytes(staged[filename])
        encoded[filename] = raw
        exported_hashes[filename] = sha256(raw).hexdigest()

    manifest: dict[str, Any] = {
        "version": MANIFEST_VERSION,
        "event_mode": identity.get("mode"),
        "event_version": identity.get("version"),
        "event_receipt_sha256": receipt_sha256,
        "code_commit": identity.get("code_commit"),
        "started_utc": receipt["started_utc"],
        "completed_utc": receipt["completed_utc"],
        "freeze_tags": identity.get("freeze_tags"),
        "input_receipts_sha256": identity.get("input_receipts_sha256"),
        "phase_files_sha256": receipt["phases"],
        "exported_files_sha256": exported_hashes,
        "excluded_private_outputs": list(EXCLUDED_PRIVATE_OUTPUTS),
    }
    assert_public_aggregate_safe(manifest, forbidden_values=private_row_ids)
    encoded[MANIFEST_FILENAME] = json_bytes(manifest)

    for filename in sorted(encoded):
        write_once(output_dir / filename, encoded[filename])
    return manifest
