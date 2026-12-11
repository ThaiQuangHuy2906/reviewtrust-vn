"""E02: one-time fp32 ViSpamReviews Dev run and temperature scaling (ML_SPEC §8).

Scores frozen full-Train ``M4`` and ``M5`` (seed 42) strictly once on Dev
(1,589 rows; M5 on eligible rows) in pure ``fp32`` (autocast and TF32 disabled),
persists private raw logits with SHA-256 manifests, fits one scalar temperature
``T = exp(t)`` per model via the frozen ``fit_temperature`` implementation,
checks every ML_SPEC §8 validity rule, and exports aggregate-only calibration
evidence (including 15-bin in-sample Dev reliability tables) to
``reproducibility/metrics/calibration.json``.
"""

import importlib.metadata
import json
import math
import re
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray
from safetensors.torch import load_file
from scipy.special import logsumexp  # type: ignore[import-untyped]
from torch import nn

from reviewtrust.aggregation.decision import decision_state
from reviewtrust.data.annotation_io import git_gate
from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES, verify_corpora
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.evaluation.calibration import fit_temperature
from reviewtrust.evaluation.metrics import (
    average_precision_any_spam,
    binary_brier_any_spam,
    binary_log_loss_any_spam,
    brier,
    confusion,
    ece15_q,
    ece15_top,
    nll,
    per_class_report,
    roc_auc_any_spam,
)
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone, load_backbone_specs
from reviewtrust.models.neural import M4Model, M5Model, encode_description_windows
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, sha256_file
from reviewtrust.training.description_cache import CACHE_MANIFEST
from reviewtrust.training.neural import NeuralCollator, NeuralExample
from reviewtrust.training.neural_runner import _require_cuda
from reviewtrust.training.registry import (
    RunRecord,
    append_run,
    code_identity,
    save_predictions,
    write_matching,
)
from reviewtrust.training.screen import _read_verified, _write_result

_DIGEST_RE = re.compile(r"[0-9a-f]{64}")
_STATES = ("NO_SPAM_TOP", "SPAM_TOP", "MIXED_EVIDENCE")
_LOWER_BOUND_LOG = math.log(0.05)
_UPPER_BOUND_LOG = math.log(20.0)
_BOUND_MARGIN = 1e-4
_E02_PRIVATE_DIRECTORY = Path("artifacts/e02")
_E02_PUBLIC_RECEIPT = Path("reproducibility/metrics/calibration.json")
_E02_ATTEMPT_EXISTS = (
    "E02 Dev calibration output or reservation already exists; ViSpamReviews Dev may be scored only once (ML_SPEC §8)."
)
_CONFIG_FIELDS = {
    "version",
    "task",
    "backbone",
    "seed",
    "models",
    "license_fallback_required",
    "expected_dev_rows",
    "inference_batch_size",
    "device",
    "local_files_only",
    "e01_artifacts_dir",
    "n06_description_cache_dir",
    "heldout_cache_path",
    "heldout_evidence_path",
    "backbones_config",
    "backbones_config_sha256",
    "segmenter_config",
    "segmenter_config_sha256",
}


def _resolve(root: Path, reference: str) -> Path:
    path = Path(reference)
    return path if path.is_absolute() else (root / path).resolve()


def load_calibration_config(path: Path) -> dict[str, Any]:
    """Validate the E02 one-time Dev calibration YAML configuration strictly."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _CONFIG_FIELDS:
        raise ValueError("Expected the complete calibration_v1 YAML configuration.")
    if (
        cfg["version"] != "calibration_v1"
        or cfg["task"] != "E02"
        or cfg["backbone"] != "phobert"
        or cfg["seed"] != 42
        or cfg["models"] != ["M4", "M5"]
        or cfg["license_fallback_required"] is not False
    ):
        raise ValueError("E02 calibration config disagrees with frozen G2 decisions (D-116, ML_SPEC §8).")
    if type(cfg["local_files_only"]) is not bool:
        raise ValueError("local_files_only must be a boolean.")
    for name in ("expected_dev_rows", "inference_batch_size"):
        if type(cfg[name]) is not int or cfg[name] < 1:
            raise ValueError(f"{name} must be a positive integer.")
    if cfg["expected_dev_rows"] != 1589:
        raise ValueError("Official ViSpamReviews Dev split has exactly 1,589 rows.")
    for name in (
        "device",
        "e01_artifacts_dir",
        "n06_description_cache_dir",
        "heldout_cache_path",
        "heldout_evidence_path",
        "backbones_config",
        "segmenter_config",
    ):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError(f"{name} must be a nonempty string.")
    for name in ("backbones_config_sha256", "segmenter_config_sha256"):
        if not isinstance(cfg[name], str) or _DIGEST_RE.fullmatch(cfg[name]) is None:
            raise ValueError(f"{name} must be a 64-character lowercase SHA-256 hex digest.")
    if torch.device(cfg["device"]).type not in ("cuda", "cpu"):
        raise ValueError("Supported devices are cuda and cpu.")
    return cast(dict[str, Any], cfg)


def calibration_plan(config_path: Path) -> dict[str, Any]:
    """Return a data-free plan of the one-time E02 Dev calibration run."""
    cfg = load_calibration_config(config_path)
    return {
        "version": "calibration_plan_v1",
        "task": "E02",
        "config_sha256": sha256_file(config_path),
        "gate_required": "design-freeze",
        "split": "vispam:dev (1,589 rows, strictly one-time)",
        "models": list(cfg["models"]),
        "seed": cfg["seed"],
        "backbone": cfg["backbone"],
        "license_fallback_required": cfg["license_fallback_required"],
        "precision": "fp32 (autocast disabled, TF32 disabled)",
        "optimizer": {
            "method": "scipy.optimize.minimize_scalar(method='bounded')",
            "parameter": "t = log(T)",
            "bounds_T": [0.05, 20.0],
            "xatol": 1e-7,
            "bound_margin": _BOUND_MARGIN,
        },
        "test_used": False,
        "runs_started": 0,
    }


def _softmax_f64(logits: NDArray[np.float64], temperature: float = 1.0) -> NDArray[np.float64]:
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("Temperature must be finite and strictly positive.")
    scaled = (logits - logits.max(axis=1, keepdims=True)) / temperature
    exp = np.exp(scaled)
    return np.asarray(exp / exp.sum(axis=1, keepdims=True), dtype=np.float64)


def _nll_logsumexp(logits: NDArray[np.float64], labels: NDArray[np.int64], temperature: float = 1.0) -> float:
    scaled = (logits - logits.max(axis=1, keepdims=True)) / temperature
    losses = logsumexp(scaled, axis=1) - scaled[np.arange(len(labels)), labels]
    return float(np.mean(losses))


def reliability_bins(
    confidence: NDArray[np.float64],
    observed: NDArray[np.bool_],
    *,
    num_bins: int = 15,
) -> list[dict[str, Any]]:
    """Aggregate 15 equal-width reliability bins matching ``evaluation.metrics._ece``."""
    if confidence.ndim != 1 or observed.shape != confidence.shape or len(confidence) == 0:
        raise ValueError("Expected aligned nonempty 1D arrays for reliability binning.")
    boundaries = np.arange(num_bins + 1, dtype=np.float64) / num_bins
    indices = np.minimum(np.searchsorted(boundaries, confidence, side="right") - 1, num_bins - 1)
    total = len(confidence)
    result: list[dict[str, Any]] = []
    for index in range(num_bins):
        mask = indices == index
        count = int(mask.sum())
        if count == 0:
            result.append(
                {
                    "bin_index": index,
                    "lower": float(boundaries[index]),
                    "upper": float(boundaries[index + 1]),
                    "upper_inclusive": index == num_bins - 1,
                    "count": 0,
                    "weight": 0.0,
                    "mean_confidence": None,
                    "mean_observed": None,
                    "abs_gap": None,
                }
            )
        else:
            mean_conf = float(confidence[mask].mean())
            mean_obs = float(observed[mask].mean())
            result.append(
                {
                    "bin_index": index,
                    "lower": float(boundaries[index]),
                    "upper": float(boundaries[index + 1]),
                    "upper_inclusive": index == num_bins - 1,
                    "count": count,
                    "weight": float(count / total),
                    "mean_confidence": mean_conf,
                    "mean_observed": mean_obs,
                    "abs_gap": abs(mean_conf - mean_obs),
                }
            )
    return result


def _metrics_block(
    logits_f64: NDArray[np.float64],
    labels: NDArray[np.int64],
    temperature: float,
    *,
    calibrated: bool,
) -> tuple[dict[str, Any], list[str]]:
    probs = _softmax_f64(logits_f64, temperature=temperature)
    predicted = np.asarray(probs.argmax(axis=1), dtype=np.int64)
    states = [decision_state(probs[i]) for i in range(len(probs))]
    state_counts = {state: states.count(state) for state in _STATES}
    top_conf = probs.max(axis=1)
    top_correct = predicted == labels
    q_conf = 1.0 - probs[:, 0]
    any_spam = labels > 0
    block: dict[str, Any] = {
        **per_class_report(labels, predicted),
        "confusion_counts": confusion(labels, predicted).tolist(),
        "confusion_normalized": confusion(labels, predicted, normalize=True).tolist(),
        "probability_metrics": {
            "nll_logsumexp": _nll_logsumexp(logits_f64, labels, temperature=temperature),
            "nll": nll(labels, probs),
            "brier": brier(labels, probs),
            "ECE15_top": ece15_top(labels, probs),
            "ECE15_q": ece15_q(labels, probs),
            "binary_log_loss": binary_log_loss_any_spam(labels, probs),
            "binary_brier": binary_brier_any_spam(labels, probs),
            "average_precision": average_precision_any_spam(labels, probs),
            "roc_auc": roc_auc_any_spam(labels, probs),
        },
        "decision_states": state_counts,
        "reliability_diagram": {
            "num_bins": 15,
            "in_sample_after_dev_fit": calibrated,
            "label_warning": (
                "In-sample on Dev after fitting T on the same Dev logits (ML_SPEC §8); "
                "use Test for unbiased post-calibration evaluation."
                if calibrated
                else "Uncalibrated (T = 1.0) on Dev before temperature fitting."
            ),
            "top_class": reliability_bins(top_conf, top_correct, num_bins=15),
            "any_spam_q": reliability_bins(q_conf, any_spam, num_bins=15),
        },
    }
    return block, states


def evaluate_dev_calibration(logits: NDArray[np.float32], labels: NDArray[np.int64]) -> dict[str, Any]:
    """Fit scalar temperature on fp32 Dev logits and compute raw + calibrated summaries."""
    y = np.asarray(labels, dtype=np.int64)
    logits_f64 = np.asarray(logits, dtype=np.float64)
    if logits_f64.shape != (len(y), 4) or not np.isfinite(logits_f64).all():
        raise ValueError("Expected finite N×4 Dev logits aligned with Dev labels.")

    fit = fit_temperature(logits_f64, y)
    t_log = math.log(fit.T)
    dist_low = t_log - _LOWER_BOUND_LOG
    dist_high = _UPPER_BOUND_LOG - t_log
    interior = dist_low > _BOUND_MARGIN and dist_high > _BOUND_MARGIN
    nll_non_increasing = fit.nll_after <= fit.nll_before
    if fit.applied and not (interior and nll_non_increasing):
        raise RuntimeError("fit_temperature returned applied=True while failing a validity check.")
    if not fit.applied and fit.T != 1.0:
        raise RuntimeError("fit_temperature fallback must use T = 1.0.")

    raw_block, raw_states = _metrics_block(logits_f64, y, 1.0, calibrated=False)
    cal_block, cal_states = _metrics_block(logits_f64, y, fit.T, calibrated=fit.applied)

    raw_pred = logits_f64.argmax(axis=1)
    cal_pred = (logits_f64 / fit.T).argmax(axis=1)
    argmax_identical = bool(np.array_equal(raw_pred, cal_pred))
    if not argmax_identical:
        raise RuntimeError("Positive temperature scaling unexpectedly changed argmax predictions.")

    transitions: dict[str, int] = {}
    changed_rows = 0
    for before, after in zip(raw_states, cal_states, strict=True):
        key = f"{before}->{after}"
        transitions[key] = transitions.get(key, 0) + 1
        changed_rows += int(before != after)

    return {
        "rows_evaluated": len(y),
        "calibration": {
            "T": float(fit.T),
            "applied": bool(fit.applied),
            "nll_before": float(fit.nll_before),
            "nll_after": float(fit.nll_after),
            "nll_delta": float(fit.nll_after - fit.nll_before),
            "brier_before": float(raw_block["probability_metrics"]["brier"]),
            "brier_after": float(cal_block["probability_metrics"]["brier"]),
            "brier_delta": float(cal_block["probability_metrics"]["brier"] - raw_block["probability_metrics"]["brier"]),
            "ECE15_top_before": float(raw_block["probability_metrics"]["ECE15_top"]),
            "ECE15_top_after": float(cal_block["probability_metrics"]["ECE15_top"]),
            "ECE15_top_delta": float(
                cal_block["probability_metrics"]["ECE15_top"] - raw_block["probability_metrics"]["ECE15_top"]
            ),
            "ECE15_q_before": float(raw_block["probability_metrics"]["ECE15_q"]),
            "ECE15_q_after": float(cal_block["probability_metrics"]["ECE15_q"]),
            "ECE15_q_delta": float(
                cal_block["probability_metrics"]["ECE15_q"] - raw_block["probability_metrics"]["ECE15_q"]
            ),
            "validity_checks": {
                "t_log_temperature": float(t_log),
                "bounds_log": [_LOWER_BOUND_LOG, _UPPER_BOUND_LOG],
                "bounds_T": [0.05, 20.0],
                "xatol": 1e-7,
                "bound_margin_required": _BOUND_MARGIN,
                "distance_to_lower_bound": float(dist_low),
                "distance_to_upper_bound": float(dist_high),
                "interior_to_bounds": bool(interior),
                "nll_non_increasing": bool(nll_non_increasing),
                "argmax_identical": argmax_identical,
            },
        },
        "state_transitions": dict(sorted(transitions.items())),
        "changed_state_rows": changed_rows,
        "raw": raw_block,
        "calibrated": cal_block,
    }


def predict_logits_fp32(
    model: nn.Module,
    examples: Sequence[NeuralExample],
    *,
    batch_size: int,
    pad_token_id: int,
    device: torch.device,
) -> NDArray[np.float32]:
    """Run strict IEEE fp32 inference (autocast and TF32 disabled) with labels stripped."""
    if not examples:
        return np.empty((0, 4), dtype=np.float32)
    collator = NeuralCollator(pad_token_id)
    stripped = [
        NeuralExample(
            item.row_id,
            item.input_ids,
            item.special_tokens_mask,
            None,
            item.product_group,
            item.description_embeddings,
            item.category_id,
            item.copy_containment,
        )
        for item in examples
    ]
    model.float()
    model.eval()
    prev_matmul_tf32: bool | None = None
    prev_cudnn_tf32: bool | None = None
    if device.type == "cuda":
        prev_matmul_tf32 = bool(torch.backends.cuda.matmul.allow_tf32)
        prev_cudnn_tf32 = bool(torch.backends.cudnn.allow_tf32)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    outputs: list[NDArray[np.float32]] = []
    try:
        amp_off = torch.autocast("cuda", enabled=False) if device.type == "cuda" else nullcontext()
        with torch.inference_mode(), amp_off:
            for start in range(0, len(stripped), batch_size):
                batch = collator(stripped[start : start + batch_size])
                inputs = {key: value.to(device) for key, value in batch.items() if key != "labels"}
                logits = cast(torch.Tensor, model(**inputs))
                if logits.dtype != torch.float32:
                    raise RuntimeError(f"Expected float32 inference logits, got {logits.dtype}.")
                outputs.append(logits.detach().cpu().numpy().astype(np.float32, copy=False))
    finally:
        if device.type == "cuda" and prev_matmul_tf32 is not None and prev_cudnn_tf32 is not None:
            torch.backends.cuda.matmul.allow_tf32 = prev_matmul_tf32
            torch.backends.cudnn.allow_tf32 = prev_cudnn_tf32
    result = np.concatenate(outputs, axis=0)
    if result.shape != (len(examples), 4) or not np.isfinite(result).all():
        raise ValueError("fp32 inference produced invalid or nonfinite logits.")
    return result


def encode_dev_descriptions_fp32(
    frame: Any,
    segmented_cache: CachedSegmenter,
    cache_output_dir: Path,
    adapter: TokenizerAdapter,
    spec: BackboneSpec,
    device: torch.device,
    *,
    encoder_factory: Callable[[], nn.Module],
    n06_cache_dir: Path | None = None,
) -> tuple[dict[str, NDArray[np.float32]], list[str], dict[str, Any]]:
    """Encode unique eligible Dev descriptions with frozen ``B*`` in strict fp32."""
    unique: dict[str, tuple[Any, ...]] = {}
    row_hashes: dict[str, str] = {}
    ineligible_ids: list[str] = []
    coverage: list[float] = []
    totals: list[int] = []
    for row in frame.itertuples(index=False):
        text = segmented_cache.segment(row.row_id, "description") if spec.segmented else row.description_light
        encoded, windows = adapter.encode_description_prepared(text)
        if not encoded:
            ineligible_ids.append(str(row.row_id))
            continue
        key = sha256(text.encode("utf-8")).hexdigest()
        row_hashes[str(row.row_id)] = key
        if key not in unique:
            unique[key] = encoded
            coverage.append(windows.token_coverage)
            totals.append(windows.windows_total)

    keys = sorted(unique)
    identity = {
        "split": "vispam:dev",
        "preprocess_version": "project_light_v2",
        "encoder_revision": spec.revision,
        "window_policy": {"L": 254, "K": 4, "index_rounding": "half_up"},
        "precision": "fp32_no_autocast_no_tf32",
        "description_set_sha256": sha256(json_bytes(keys)).hexdigest(),
    }
    write_matching(cache_output_dir / "cache_identity.json", json_bytes(identity))

    prev_matmul_tf32: bool | None = None
    prev_cudnn_tf32: bool | None = None
    if device.type == "cuda":
        prev_matmul_tf32 = bool(torch.backends.cuda.matmul.allow_tf32)
        prev_cudnn_tf32 = bool(torch.backends.cudnn.allow_tf32)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    started = perf_counter()
    encoder = encoder_factory().float().to(device)
    vectors: list[NDArray[np.float32]] = []
    offsets_list = [0]
    collator = NeuralCollator(adapter.pad_token_id)
    try:
        amp_off = torch.autocast("cuda", enabled=False) if device.type == "cuda" else nullcontext()
        with amp_off:
            for key in keys:
                batch = collator(
                    [
                        NeuralExample(f"window:{idx}", window.input_ids, window.special_tokens_mask, None)
                        for idx, window in enumerate(unique[key])
                    ]
                )
                embedded = encode_description_windows(
                    encoder, {name: value.to(device) for name, value in batch.items()}
                )
                vectors.append(embedded.numpy().astype(np.float32, copy=False))
                offsets_list.append(offsets_list[-1] + len(embedded))
    finally:
        del encoder
        if device.type == "cuda":
            if prev_matmul_tf32 is not None and prev_cudnn_tf32 is not None:
                torch.backends.cuda.matmul.allow_tf32 = prev_matmul_tf32
                torch.backends.cudnn.allow_tf32 = prev_cudnn_tf32
            torch.cuda.empty_cache()
    encode_seconds = perf_counter() - started

    embeddings = np.concatenate(vectors, axis=0).astype(np.float32) if vectors else np.empty((0, 768), np.float32)
    offsets = np.asarray(offsets_list, dtype=np.int64)
    array_hashes = save_predictions(
        "description-windows",
        directory=cache_output_dir / "arrays",
        embeddings=embeddings,
        offsets=offsets,
        description_hashes=np.asarray(keys),
    )
    by_hash = {key: embeddings[int(offsets[i]) : int(offsets[i + 1])] for i, key in enumerate(keys)}
    by_row = {row_id: by_hash[key] for row_id, key in row_hashes.items()}

    overlap_check: dict[str, Any] | None = None
    if n06_cache_dir is not None and (n06_cache_dir / CACHE_MANIFEST).is_file():
        n06_arrays = n06_cache_dir / "arrays" / "description-windows"
        n06_emb = np.load(n06_arrays / "embeddings.npy", allow_pickle=False)
        n06_off = np.load(n06_arrays / "offsets.npy", allow_pickle=False)
        n06_keys = np.load(n06_arrays / "description_hashes.npy", allow_pickle=False).tolist()
        n06_map = {k: n06_emb[int(n06_off[i]) : int(n06_off[i + 1])] for i, k in enumerate(n06_keys)}
        diffs = [float(np.max(np.abs(by_hash[k] - n06_map[k]))) for k in keys if k in n06_map]
        overlap_check = {
            "overlapping_unique_descriptions": len(diffs),
            "max_abs_diff_vs_n06": max(diffs) if diffs else None,
        }

    meta = {
        **identity,
        "dev_rows": len(frame),
        "context_eligible_rows": len(by_row),
        "ineligible_rows": len(ineligible_ids),
        "unique_descriptions": len(keys),
        "encoded_windows": len(embeddings),
        "coverage_mean": float(np.mean(coverage)) if coverage else None,
        "coverage_min": float(np.min(coverage)) if coverage else None,
        "coverage_below_one": sum(value < 1 for value in coverage),
        "windows_total_max": max(totals) if totals else 0,
        "descriptions_over_four_windows": sum(total > 4 for total in totals),
        "encode_seconds": encode_seconds,
        "cache_manifest_sha256": sha256_file(cache_output_dir / CACHE_MANIFEST),
        "array_hashes": array_hashes,
        "n06_overlap_check": overlap_check,
    }
    return by_row, ineligible_ids, meta


def _load_e01_checkpoint_entry(e01_summary: dict[str, Any], model_id: str, seed: int) -> dict[str, Any]:
    matches = [
        entry
        for entry in e01_summary["neural"].values()
        if entry["model_id"] == model_id and int(entry["seed"]) == seed
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one E01 neural checkpoint for {model_id} seed {seed}.")
    return cast(dict[str, Any], matches[0])


def run_calibration(
    config_path: Path,
    data_dir: Path,
    output_dir: Path,
    *,
    public_output: Path | None = None,
    repo_root: Path | None = None,
    has_gate: Callable[[str], bool] | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run ViSpamReviews Dev strictly ONE time in fp32 for M4 and M5 seed 42."""
    root = (repo_root or Path(__file__).resolve().parents[3]).resolve()
    gate = (lambda tag: git_gate(root, tag)) if has_gate is None else has_gate
    if gate("design-freeze") is not True:
        raise SchemaError("E02 Dev calibration requires the design-freeze gate.")

    output = output_dir.resolve()
    canonical_directory = root / _E02_PRIVATE_DIRECTORY
    attempt = canonical_directory / "calibration.started.json"
    if attempt.exists() or any(
        (directory / name).exists()
        for directory in (canonical_directory, output)
        for name in ("summary.json", "summary.sha256", "predictions", "dev-description-cache")
    ):
        raise FrozenArtifactError(_E02_ATTEMPT_EXISTS)
    if (root / _E02_PUBLIC_RECEIPT).exists() or (public_output is not None and public_output.resolve().exists()):
        raise FrozenArtifactError(
            "Public calibration.json already exists; refusing to overwrite the one-time Dev calibration."
        )
    if output_dir.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise FrozenArtifactError("E02 output directory must be new and empty for the one-time Dev run.")

    cfg = load_calibration_config(config_path)
    backbones_path = _resolve(root, cfg["backbones_config"])
    segmenter_path = _resolve(root, cfg["segmenter_config"])
    if sha256_file(backbones_path) != cfg["backbones_config_sha256"]:
        raise ValueError("Frozen backbones.yaml differs from its pinned SHA-256.")
    if sha256_file(segmenter_path) != cfg["segmenter_config_sha256"]:
        raise ValueError("Frozen segmenter.yaml differs from its pinned SHA-256.")

    heldout_evidence_path = _resolve(root, cfg["heldout_evidence_path"])
    if not heldout_evidence_path.is_file():
        raise FileNotFoundError("Missing E02 held-out pre-segmentation evidence JSON.")
    heldout_evidence = json.loads(heldout_evidence_path.read_text(encoding="utf-8"))
    heldout_cache_path = _resolve(root, cfg["heldout_cache_path"])
    if not heldout_cache_path.is_file():
        raise FileNotFoundError("Missing held-out segmented Parquet cache.")
    heldout_cache_sha = cast(str, heldout_evidence["cache_sha256"])
    heldout_cache = CachedSegmenter(
        heldout_cache_path, expected_sha256=heldout_cache_sha, config_path=segmenter_path
    )

    e01_dir = _resolve(root, cfg["e01_artifacts_dir"])
    e01_summary_path = e01_dir / "summary.json"
    e01_summary = _read_verified(e01_summary_path)
    if e01_summary.get("status") != "complete" or e01_summary.get("held_out_used") is not False:
        raise ValueError("E01 summary must be complete with held_out_used=False.")
    e01_summary_sha = sha256_file(e01_summary_path)

    m4_entry = _load_e01_checkpoint_entry(e01_summary, "M4", cfg["seed"])
    m5_entry = _load_e01_checkpoint_entry(e01_summary, "M5", cfg["seed"])
    m4_ckpt = e01_dir / m4_entry["final_checkpoint_relative_path"]
    m5_ckpt = e01_dir / m5_entry["final_checkpoint_relative_path"]
    if sha256_file(m4_ckpt) != m4_entry["final_checkpoint_sha256"]:
        raise ValueError("M4 seed-42 final.safetensors differs from E01 summary SHA-256.")
    if sha256_file(m5_ckpt) != m5_entry["final_checkpoint_sha256"]:
        raise ValueError("M5 seed-42 final.safetensors differs from E01 summary SHA-256.")

    vocab_path = e01_dir / e01_summary["m5_category_vocabulary"]["path"]
    vocab_sha = sha256_file(vocab_path)
    if vocab_sha != e01_summary["m5_category_vocabulary"]["sha256"] or vocab_sha != m5_entry["category_vocabulary_sha256"]:
        raise ValueError("M5 category_vocabulary.json differs from E01 summary SHA-256.")
    vocab_doc = json.loads(vocab_path.read_text(encoding="utf-8"))
    m5_vocab: dict[str, int] = {str(k): int(v) for k, v in vocab_doc["categories"].items()}

    device = _require_cuda(cfg["device"]) if torch.device(cfg["device"]).type == "cuda" else torch.device("cpu")

    data_resolved = data_dir.resolve()
    verify_corpora(data_resolved)
    # Reserve the checkout's single attempt only after input preflight. Keep
    # it even if labeled loading or inference fails so a retry needs review.
    config_sha256 = sha256_file(config_path)
    try:
        write_once(attempt, json_bytes({
            "task": "E02",
            "split": "vispam:dev",
            "config_sha256": config_sha256,
            "started_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        }))
    except FrozenArtifactError:
        raise FrozenArtifactError(_E02_ATTEMPT_EXISTS) from None
    # Load strictly ViSpamReviews Dev only — NEVER Test.
    dev_frame = load_benchmark(
        data_resolved / "raw/vispamdetection",
        ("dev",),
        with_labels=True,
        has_gate=gate,
    )
    if len(dev_frame) != cfg["expected_dev_rows"] or not dev_frame["split"].eq("dev").all():
        raise ValueError("Unexpected ViSpamReviews Dev row count or split identity.")

    dev_frame["light_text"] = dev_frame["review_text"].map(project_light_v2)
    dev_frame["description_light"] = dev_frame["product_description"].map(project_light_v2)
    dev_frame["segmented_text"] = [heldout_cache.segment(row_id) for row_id in dev_frame["row_id"]]
    dev_frame["copy_containment"] = [
        copy_containment(review, description)
        for review, description in zip(dev_frame["light_text"], dev_frame["description_light"], strict=True)
    ]
    if dev_frame["light_text"].str.strip().eq("").any() or dev_frame["segmented_text"].str.strip().eq("").any():
        raise ValueError("An official Dev review became unusable after normalization/segmentation.")

    spec = load_backbone_specs(backbones_path)[cfg["backbone"]]
    tokenizer, tok_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
    adapter = TokenizerAdapter(tokenizer, spec.name)

    versions = {
        name: importlib.metadata.version(name)
        for name in (
            "torch",
            "transformers",
            "tokenizers",
            "sentencepiece",
            "numpy",
            "pandas",
            "scikit-learn",
            "scipy",
            "safetensors",
            "huggingface_hub",
            "pyarrow",
        )
    }
    dataset_hashes = {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}}
    dev_sha = FILES["full_meta_data.zip:full_meta_data/preprocessed/dev.csv"]

    output.mkdir(parents=True, exist_ok=True)
    write_matching(output / "config.yaml", config_path.read_bytes())

    m4_examples: list[NeuralExample] = []
    truncated = pathological = 0
    for row in dev_frame.itertuples(index=False):
        encoded = adapter.encode_prepared(row.segmented_text if spec.segmented else row.light_text)
        truncated += int(encoded.truncated)
        pathological += int(bool(encoded.warnings))
        m4_examples.append(
            NeuralExample(
                str(row.row_id),
                encoded.input_ids,
                encoded.special_tokens_mask,
                None,
                None,
                None,
                m5_vocab.get(str(row.product_category), 0),
                float(row.copy_containment),
            )
        )
    review_encoding = {
        "rows": len(dev_frame),
        "truncated_reviews": truncated,
        "truncation_rate": truncated / len(dev_frame),
        "pathological_word_reviews": pathological,
    }
    unknown_categories = int(sum(1 for item in m4_examples if item.category_id == 0))

    n06_dir = _resolve(root, cfg["n06_description_cache_dir"])
    if progress is not None:
        progress({"stage": "dev_description_cache", "status": "starting", "dev_rows": len(dev_frame)})
    dev_desc_map, ineligible_ids, dev_desc_meta = encode_dev_descriptions_fp32(
        dev_frame,
        heldout_cache,
        output / "dev-description-cache",
        adapter,
        spec,
        device,
        encoder_factory=lambda: load_backbone(spec, local_files_only=cfg["local_files_only"]),
        n06_cache_dir=n06_dir if n06_dir.is_dir() else None,
    )
    if progress is not None:
        progress(
            {
                "stage": "dev_description_cache",
                "status": "complete",
                "unique_descriptions": dev_desc_meta["unique_descriptions"],
                "eligible_rows": dev_desc_meta["context_eligible_rows"],
                "encode_seconds": dev_desc_meta["encode_seconds"],
            }
        )

    all_row_ids = dev_frame["row_id"].tolist()
    all_labels = dev_frame["label"].to_numpy(dtype=np.int64)
    label_by_id = dict(zip(all_row_ids, all_labels.tolist(), strict=True))
    dev_class_counts = {str(k): int(np.sum(all_labels == k)) for k in range(4)}

    m5_examples = [
        NeuralExample(
            item.row_id,
            item.input_ids,
            item.special_tokens_mask,
            None,
            None,
            dev_desc_map[item.row_id],
            item.category_id,
            item.copy_containment,
        )
        for item in m4_examples
        if item.row_id in dev_desc_map
    ]
    m5_row_ids = [item.row_id for item in m5_examples]
    m5_labels = np.asarray([label_by_id[row_id] for row_id in m5_row_ids], dtype=np.int64)

    model_reports: dict[str, dict[str, Any]] = {}
    for model_id, entry, ckpt_path, examples, rids, labels_arr in (
        ("M4", m4_entry, m4_ckpt, m4_examples, all_row_ids, all_labels),
        ("M5", m5_entry, m5_ckpt, m5_examples, m5_row_ids, m5_labels),
    ):
        run_id = f"E02.{model_id}.{spec.name}.dev_fp32.seed{cfg['seed']}"
        if progress is not None:
            progress({"stage": "dev_inference", "run_id": run_id, "status": "starting", "rows": len(examples)})
        started = perf_counter()
        encoder = load_backbone(spec, local_files_only=cfg["local_files_only"])
        model: nn.Module = M5Model(encoder, len(m5_vocab)) if model_id == "M5" else M4Model(encoder)
        model.load_state_dict(load_file(str(ckpt_path), device="cpu"))
        model = model.float().to(device)
        logits = predict_logits_fp32(
            model,
            examples,
            batch_size=int(cfg["inference_batch_size"]),
            pad_token_id=adapter.pad_token_id,
            device=device,
        )
        infer_seconds = perf_counter() - started
        del model
        if device.type == "cuda":
            torch.cuda.empty_cache()

        pred_hashes = save_predictions(
            run_id,
            directory=output / "predictions",
            row_ids=np.asarray(rids),
            labels=labels_arr,
            logits=logits,
        )
        evaluation = evaluate_dev_calibration(logits, labels_arr)

        compact = {
            "version": "model_calibration_v1",
            "model_id": model_id,
            "source_run_id": entry["run_id"],
            "checkpoint_sha256": entry["final_checkpoint_sha256"],
            "seed": cfg["seed"],
            "backbone": spec.name,
            "backbone_hf_id": spec.hf_id,
            "backbone_revision": spec.revision,
            "split": "vispam:dev",
            "rows_evaluated": evaluation["rows_evaluated"],
            "precision": "fp32",
            "T": evaluation["calibration"]["T"],
            "applied": evaluation["calibration"]["applied"],
            "nll_before": evaluation["calibration"]["nll_before"],
            "nll_after": evaluation["calibration"]["nll_after"],
        }
        write_once(output / f"{model_id}.calibration.json", json_bytes(compact))

        code_id = code_identity()
        model_reports[model_id] = {
            "run_id": run_id,
            "model_id": model_id,
            "role": entry["role"],
            "source_e01_run_id": entry["run_id"],
            "checkpoint_sha256": entry["final_checkpoint_sha256"],
            "seed": cfg["seed"],
            "backbone": spec.name,
            "backbone_hf_id": spec.hf_id,
            "backbone_revision": spec.revision,
            "backbone_licence": spec.licence,
            "final_epochs": entry["final_epochs"],
            "learning_rate": entry["learning_rate"],
            "loss_id": entry["loss_id"],
            "precision": "fp32",
            "autocast_enabled": False,
            "tf32_disabled": device.type == "cuda",
            "inference_seconds": infer_seconds,
            "prediction_hashes": pred_hashes,
            "unknown_category_rows": unknown_categories if model_id == "M5" else None,
            "ineligible_rows_excluded": len(ineligible_ids) if model_id == "M5" else 0,
            **evaluation,
            "code_identity": code_id,
        }
        append_run(
            RunRecord(
                run_id=run_id,
                model_id=model_id,
                manifest="vispam:dev",
                manifest_sha256=dev_sha,
                fold=None,
                seed=cfg["seed"],
                dataset_hashes=dataset_hashes,
                config={
                    "task": "E02",
                    "source_e01_run_id": entry["run_id"],
                    "checkpoint_sha256": entry["final_checkpoint_sha256"],
                    "precision": "fp32",
                    "autocast_enabled": False,
                    "tf32_disabled": device.type == "cuda",
                },
                metrics={
                    "T": evaluation["calibration"]["T"],
                    "applied": evaluation["calibration"]["applied"],
                    "nll_before": evaluation["calibration"]["nll_before"],
                    "nll_after": evaluation["calibration"]["nll_after"],
                    "macro_f1": evaluation["raw"]["macro_f1"],
                    "brier_before": evaluation["calibration"]["brier_before"],
                    "brier_after": evaluation["calibration"]["brier_after"],
                    "ECE15_top_before": evaluation["calibration"]["ECE15_top_before"],
                    "ECE15_top_after": evaluation["calibration"]["ECE15_top_after"],
                    "ECE15_q_before": evaluation["calibration"]["ECE15_q_before"],
                    "ECE15_q_after": evaluation["calibration"]["ECE15_q_after"],
                },
                runtime_seconds=infer_seconds,
                backbone_revision=spec.revision,
                device=str(device),
                library_versions=versions,
                **code_id,
            ),
            output / "runs.json",
        )
        if progress is not None:
            progress(
                {
                    "stage": "dev_inference",
                    "run_id": run_id,
                    "status": "complete",
                    "T": evaluation["calibration"]["T"],
                    "applied": evaluation["calibration"]["applied"],
                    "nll_before": evaluation["calibration"]["nll_before"],
                    "nll_after": evaluation["calibration"]["nll_after"],
                    "macro_f1": evaluation["raw"]["macro_f1"],
                }
            )

    summary: dict[str, Any] = {
        "version": "calibration_evidence_v1",
        "task": "E02",
        "gate": "G3 (after design-freeze)",
        "scope": (
            "One-time fp32 ViSpamReviews Dev calibration aggregates only (M4 and M5, seed 42). "
            "No raw rows, row IDs, predictions or logits. No Test set touched or evaluated."
        ),
        "protocol_note": (
            "Per ML_SPEC §8: Dev was evaluated strictly once in fp32 (autocast off, TF32 off) "
            "with no hyperparameter changes. Seeds 13 and 2026 are uncalibrated. No license-fallback "
            "model is needed because B* = vinai/phobert-base is MIT-licensed (D-116). "
            "Temperature scaling preserves argmax and does not fix class-specific bias or domain/temporal shift."
        ),
        "split": "vispam:dev",
        "dev_rows": len(dev_frame),
        "dev_class_counts": dev_class_counts,
        "dev_csv_sha256": dev_sha,
        "dev_single_pass": True,
        "test_used": False,
        "license_fallback_required": False,
        "runtime_model": "M4",
        "runtime_seed": 42,
        "precision": {
            "dtype": "float32",
            "autocast_enabled": False,
            "tf32_disabled": device.type == "cuda",
        },
        "review_encoding": review_encoding,
        "tokenizer_files_sha256": tok_hashes,
        "dev_description_cache": dev_desc_meta,
        "models": model_reports,
        "provenance": {
            "config_sha256": config_sha256,
            "backbones_config_sha256": cfg["backbones_config_sha256"],
            "segmenter_config_sha256": cfg["segmenter_config_sha256"],
            "heldout_evidence_sha256": sha256_file(heldout_evidence_path),
            "heldout_cache_sha256": heldout_cache_sha,
            "e01_summary_sha256": e01_summary_sha,
            "m5_category_vocabulary_sha256": vocab_sha,
        },
        "execution": {
            "device": str(device),
            "gpu_name": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
            "versions": versions,
            "code_identity": code_identity(),
        },
        "private_outputs": {
            "directory": "artifacts/e02 (ignored)",
            "m4_calibration_file": "artifacts/e02/M4.calibration.json",
            "m5_calibration_file": "artifacts/e02/M5.calibration.json",
        },
    }
    _write_result(output / "summary.json", summary)
    summary_sha = sha256_file(output / "summary.json")
    public_doc = {
        **summary,
        "private_outputs": {
            **summary["private_outputs"],
            "summary_sha256": summary_sha,
        },
    }
    if public_output is not None:
        write_once(public_output.resolve(), json_bytes(public_doc))
    return public_doc
