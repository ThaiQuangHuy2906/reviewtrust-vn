"""Export per-epoch learning-curve aggregates from private fold records.

The neural CV runs (N03, N05, N07) keep one ``result.json`` per fold in
Git-ignored artifact folders. Each record has a per-epoch ``history`` with the
running mean training loss and the unweighted NLL on the inner early-stopping
split. This module copies only those epoch-level scalars, plus row counts and
the selected epoch, into a public aggregate. It never reads row IDs, labels,
logits or text. Each record is checked against its ``result.sha256`` file, and
the selected epochs and fold macro-F1 values are checked against the public
metrics files that already describe the same runs.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

LEARNING_CURVES_VERSION = "learning_curves_v1"
_TOLERANCE = 1e-12


@dataclass(frozen=True)
class CurveSource:
    """One registered group of fold records and the public evidence that describes it."""

    key: str
    model: str
    manifest: str
    run_dir: str
    job_prefix: str
    seeds: tuple[int, ...]
    folds: int
    summary_reference: str
    summary_key: tuple[str, ...]


SOURCES: tuple[CurveSource, ...] = (
    CurveSource(
        "M4_cv3_row", "M4", "cv3_row", "artifacts/week7/n03", "N03.M4.phobert.lr2e-05.seed",
        (42, 13, 2026), 3, "backbone_screen.json", ("private_outputs", "summary_sha256"),
    ),
    CurveSource(
        "M4_gcv3_product", "M4", "gcv3_product", "artifacts/n05", "N05.M4.phobert.lr2e-05.L0.seed",
        (42, 13, 2026), 3, "m4_group_cv.json", ("summary_sha256",),
    ),
    CurveSource(
        "M5_cv3_row", "M5", "cv3_row", "artifacts/n07", "N07.M5.phobert.cv3_row.lr2e-05.seed",
        (42, 13, 2026), 3, "rq1_cv.json", ("summary_sha256",),
    ),
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    return float(value)


def _lookup(document: Mapping[str, Any], path: Sequence[str]) -> Any:
    value: Any = document
    for key in path:
        value = value[key]
    return value


def read_fold_record(job_dir: Path) -> dict[str, Any]:
    """Read one fold record after its SHA-256 sidecar matches, and keep epoch scalars only."""
    record_path = job_dir / "result.json"
    expected = (job_dir / "result.sha256").read_text(encoding="utf-8").split()[0].strip()
    if _sha256(record_path) != expected:
        raise ValueError(f"{job_dir.name}: result.json does not match result.sha256.")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    history = record["history"]
    if not isinstance(history, list) or not history:
        raise ValueError(f"{job_dir.name}: the fold record has no epoch history.")
    epochs = []
    for index, item in enumerate(history, start=1):
        if item["epoch"] != index:
            raise ValueError(f"{job_dir.name}: epochs must be consecutive from 1.")
        epochs.append({
            "epoch": index,
            "train_loss": _finite(item["train_loss"], "train_loss"),
            "stop_nll": _finite(item["stop_nll"], "stop_nll"),
        })
    best_epoch = record["best_epoch"]
    if type(best_epoch) is not int or not 1 <= best_epoch <= len(epochs):
        raise ValueError(f"{job_dir.name}: best_epoch is outside the history.")
    best_nll = min(item["stop_nll"] for item in epochs)
    if abs(epochs[best_epoch - 1]["stop_nll"] - best_nll) > _TOLERANCE:
        raise ValueError(f"{job_dir.name}: best_epoch is not the minimum stop NLL.")
    return {
        "run_id": str(record["run_id"]),
        "seed": int(record["seed"]),
        "fold": int(record["fold"]),
        "fit_rows": int(record["fit_rows"]),
        "stop_rows": int(record["stop_rows"]),
        "score_rows": int(record["score_rows"]),
        "best_epoch": best_epoch,
        "epochs_run": len(epochs),
        "fold_macro_f1": _finite(record["metrics"]["macro_f1"], "macro_f1"),
        "code_dirty": bool(record["code_identity"]["code_dirty"]),
        "result_sha256": expected,
        "history": epochs,
    }


def _public_fold_checks(source: CurveSource, metrics: Mapping[str, Any], runs: list[dict[str, Any]]) -> None:
    """Compare selected epochs and fold scores with the already published aggregates."""
    by_seed: dict[int, list[dict[str, Any]]] = {}
    for run in runs:
        by_seed.setdefault(run["seed"], []).append(run)
    for seed, seed_runs in by_seed.items():
        seed_runs.sort(key=lambda item: item["fold"])
        if source.key == "M4_cv3_row":
            public = metrics["e01_refit.json"]["final_epochs_derivation"]["M4"]["fold_best_epochs"]
            if sorted(item["best_epoch"] for item in runs) != sorted(public):
                raise ValueError("M4 cv3_row best epochs differ from e01_refit.json.")
            pooled = metrics["backbone_screen.json"]["B_star_seeds"][str(seed)]
            if not 0 < pooled["macro_f1"] <= 1:
                raise ValueError("Invalid public pooled macro-F1.")
            continue
        if source.key == "M4_gcv3_product":
            public_seed = metrics["m4_group_cv.json"]["seeds"][str(seed)]
        else:
            public_seed = metrics["rq1_cv.json"]["cv3_row"][str(seed)]
        if [item["best_epoch"] for item in seed_runs] != public_seed["best_epochs"]:
            raise ValueError(f"{source.key} seed {seed}: best epochs differ from public metrics.")
        if [item["epochs_run"] for item in seed_runs] != public_seed["epochs_run"]:
            raise ValueError(f"{source.key} seed {seed}: epochs run differ from public metrics.")
        for item, public_f1 in zip(seed_runs, public_seed["fold_macro_f1"], strict=True):
            if abs(item["fold_macro_f1"] - public_f1) > 1e-9:
                raise ValueError(f"{source.key} seed {seed}: fold macro-F1 differs from public metrics.")


def collect_source(source: CurveSource, root: Path, metrics: Mapping[str, Any]) -> dict[str, Any]:
    """Collect and verify every fold record of one registered source."""
    run_dir = root / source.run_dir
    expected_summary = _lookup(metrics[source.summary_reference], source.summary_key)
    if _sha256(run_dir / "summary.json") != expected_summary:
        raise ValueError(f"{source.key}: the private summary hash differs from {source.summary_reference}.")
    runs = []
    for seed in source.seeds:
        for fold in range(source.folds):
            runs.append(read_fold_record(run_dir / "jobs" / f"{source.job_prefix}{seed}.fold{fold}"))
            if runs[-1]["seed"] != seed or runs[-1]["fold"] != fold:
                raise ValueError(f"{source.key}: the record identity differs from its folder name.")
    _public_fold_checks(source, metrics, runs)
    return {
        "model": source.model,
        "manifest": source.manifest,
        "summary_reference": f"reproducibility/metrics/{source.summary_reference}",
        "summary_sha256": expected_summary,
        "runs": runs,
    }


def build_learning_curves(root: Path, metrics_dir: Path) -> dict[str, Any]:
    """Build the public learning-curve aggregate from verified private fold records."""
    names = {source.summary_reference for source in SOURCES} | {"e01_refit.json"}
    metrics = {name: json.loads((metrics_dir / name).read_text(encoding="utf-8")) for name in sorted(names)}
    return {
        "version": LEARNING_CURVES_VERSION,
        "scope": (
            "Epoch-level aggregates of neural Train CV fits only: running mean training loss and "
            "unweighted NLL on the inner early-stopping split, with row counts and selected epochs. "
            "No rows, row IDs, labels, predictions or logits."
        ),
        "held_out_used": False,
        "train_loss_definition": (
            "Mean L0 cross-entropy over the optimizer steps of the epoch, in training mode "
            "(dropout on, mixed precision on CUDA)."
        ),
        "validation_loss_definition": (
            "Unweighted multiclass NLL on the inner early-stopping split (10% of the fitting "
            "partition, ML_SPEC 5.4), in evaluation mode after the epoch."
        ),
        "per_epoch_accuracy_logged": False,
        "early_stopping": {"monitor": "stop_nll", "patience": 2, "max_epochs": 10, "restore_best": True},
        "groups": {source.key: collect_source(source, root, metrics) for source in SOURCES},
    }


def write_learning_curves(root: Path, metrics_dir: Path, destination: Path) -> dict[str, Any]:
    """Write the public aggregate as stable UTF-8 JSON and return it."""
    document = build_learning_curves(root, metrics_dir)
    destination.write_text(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8", newline="\n")
    return document
