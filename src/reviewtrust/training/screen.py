"""Finite N03 backbone selection; real execution requires G1 and GPU evidence."""

import importlib.metadata
import json
import math
from collections.abc import Callable, Mapping
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Any, cast
from urllib.parse import urlsplit

import numpy as np
import torch
import yaml
from numpy.typing import NDArray

from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes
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
from reviewtrust.models.backbones import TokenizerAdapter, load_backbone, load_backbone_specs
from reviewtrust.models.neural import M4Model
from reviewtrust.training.classical import prepared_train
from reviewtrust.training.neural import NeuralTrainConfig, train_fold
from reviewtrust.training.neural_runner import _partition_ids, _require_cuda, _resource, _review_examples
from reviewtrust.training.registry import (
    RunRecord,
    append_run,
    code_identity,
    save_predictions,
    verify_predictions,
    write_matching,
)

BACKBONES = ("phobert", "visobert", "bamibert")
RATES = (1e-5, 2e-5, 3e-5)
EDGE_RATES = {1e-5: 5e-6, 3e-5: 5e-5}
_FIELDS = {
    "version", "manifest", "backbones", "learning_rates", "edge_rule", "screen_seed",
    "additional_seeds", "loss_id", "max_epochs", "batch_size", "gradient_accumulation_steps",
    "device", "backbones_config", "segmenter_config", "local_files_only",
}


class ScreenPending(RuntimeError):
    """A recorded prerequisite is absent; no new model fitting is permitted."""


class _SessionLimit(Exception):
    pass


def _scores(scores: Mapping[Any, float]) -> None:
    if not scores or any(type(value) not in (int, float) or not math.isfinite(value)
                         or not 0 <= value <= 1 for value in scores.values()):
        raise ValueError("Selection requires finite pooled macro-F1 values in [0, 1].")


def choose_learning_rate(scores: Mapping[float, float]) -> float:
    """Highest pooled OOF macro-F1, with an exact tie resolved to the lower rate."""
    _scores(scores)
    if any(rate not in (*RATES, *EDGE_RATES.values()) for rate in scores):
        raise ValueError("Unregistered learning rate.")
    return min(scores, key=lambda rate: (-scores[rate], rate))


def choose_backbone(scores: Mapping[str, float]) -> str:
    """Apply ML_SPEC §7.3's strict challenger margin and ViSoBERT tie preference."""
    _scores(scores)
    if set(scores) != set(BACKBONES):
        raise ValueError("The full N03 screen requires all three registered backbones.")
    # Decimal preserves the stated boundary for decimal-valued fixture scores.
    values = {name: Decimal(str(value)) for name, value in scores.items()}
    margin = Decimal("0.005")
    eligible = [name for name in BACKBONES[1:] if values[name] - values["phobert"] > margin]
    if not eligible:
        return "phobert"
    if len(eligible) == 1:
        return eligible[0]
    return "bamibert" if values["bamibert"] - values["visobert"] > margin else "visobert"


def load_screen_config(path: Path) -> dict[str, Any]:
    """Accept only the preregistered full N03 plan; budget cuts need a new config."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS or cfg["version"] != "neural_screen_v1":
        raise ValueError("Expected the complete neural_screen_v1 config.")
    expected = {
        "manifest": "cv3_row", "backbones": list(BACKBONES), "learning_rates": list(RATES),
        "edge_rule": True, "screen_seed": 42, "additional_seeds": [13, 2026],
        "loss_id": "L0", "max_epochs": 10,
    }
    if any(cfg[name] != value for name, value in expected.items()):
        raise ValueError("N03 recipe differs from the registered screen.")
    if any(type(cfg[name]) is not bool for name in ("edge_rule", "local_files_only")):
        raise ValueError("N03 flags must be booleans.")
    if any(type(cfg[name]) is not int for name in (
        "screen_seed", "max_epochs", "batch_size", "gradient_accumulation_steps",
    )) or any(type(seed) is not int for seed in cfg["additional_seeds"]):
        raise ValueError("N03 seeds and batch counts must be integers.")
    if cfg["batch_size"] < 1 or cfg["gradient_accumulation_steps"] < 1 or (
        cfg["batch_size"] * cfg["gradient_accumulation_steps"] != 16
    ):
        raise ValueError("N03 requires effective batch 16.")
    for name in ("device", "backbones_config", "segmenter_config"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N03 requires explicit device and resource paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N03 corpus fitting requires CUDA.")
    return cast(dict[str, Any], cfg)


def screen_plan(config: Path) -> dict[str, Any]:
    """Describe the finite fit budget without loading data, tokenizers or models."""
    cfg = load_screen_config(config)
    specs = load_backbone_specs(_resource(config, cfg["backbones_config"]))
    return {
        "version": "neural_screen_plan_v1", "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "manifest": cfg["manifest"], "manifest_sha256": FOLD_HASHES[cfg["manifest"]],
        "backbones": {name: asdict(spec) for name, spec in specs.items()},
        "base_screen_fits": 27, "additional_seed_fits": 6, "maximum_edge_fits": 9,
        "maximum_total_fits": 42, "loss": "L0", "max_epochs": 10,
        "selection_statistic": "pooled OOF macro-F1", "seed_sd_ddof": 1,
        "edge_expansion": "one next rate per backbone, selected from the original grid",
        "execution_requires": ["G1 acceptance and public review URL", "current sufficient GPU budget", "CUDA"],
        "fits_started": 0, "held_out_used": False,
    }


def require_readiness(document: dict[str, Any], *, now: datetime | None = None) -> None:
    """Require explicit evidence; a handoff confirmation alone does not pass G1."""
    now = now or datetime.now(UTC)
    if document.get("version") != "screen_readiness_v1":
        raise ScreenPending("N03 readiness evidence is missing.")
    gate, budget = document.get("g1", {}), document.get("gpu_budget", {})
    if not isinstance(gate, dict) or not isinstance(budget, dict):
        raise ScreenPending("N03 readiness evidence is malformed.")
    if gate.get("accepted") is not True or not all(
        isinstance(gate.get(key), str) and gate[key].strip()
        for key in ("accepted_by", "accepted_at", "public_review_url", "evidence")
    ):
        raise ScreenPending("G1 acceptance and public review URL remain pending.")
    url = urlsplit(gate["public_review_url"])
    if url.scheme != "https" or not url.hostname or url.hostname in ("localhost", "127.0.0.1", "::1"):
        raise ScreenPending("G1 requires the deployed public review URL.")
    try:
        checked = datetime.fromisoformat(budget["checked_at"])
        available, required = budget["available_hours"], budget["required_hours"]
    except (KeyError, TypeError, ValueError):
        raise ScreenPending("Current GPU budget is missing.") from None
    if checked.tzinfo is None or not timedelta(0) <= now - checked <= timedelta(hours=24):
        raise ScreenPending("Refresh the GPU quota and budget comparison for this session.")
    if any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0
           for value in (available, required)) or available < required:
        raise ScreenPending("The recorded available GPU budget is insufficient or invalid.")
    if not all(isinstance(budget.get(key), str) and budget[key].strip()
               for key in ("account", "estimate_evidence")):
        raise ScreenPending("GPU account and measured budget provenance are required.")


def _report(labels: Any, logits: NDArray[np.float32]) -> dict[str, Any]:
    if logits.shape != (len(labels), 4) or not np.isfinite(logits).all():
        raise ValueError("Each scoring row requires four finite logits.")
    shifted = logits.astype(np.float64) - logits.max(axis=1, keepdims=True)
    exp = np.exp(shifted)
    probabilities = exp / exp.sum(axis=1, keepdims=True)
    predicted = logits.argmax(axis=1)
    return {
        **per_class_report(labels, predicted),
        "confusion_counts": confusion(labels, predicted).tolist(),
        "confusion_normalized": confusion(labels, predicted, normalize=True).tolist(),
        "probability_metrics": {
            "nll": nll(labels, probabilities), "brier": brier(labels, probabilities),
            "ECE15_top": ece15_top(labels, probabilities), "ECE15_q": ece15_q(labels, probabilities),
            "binary_log_loss": binary_log_loss_any_spam(labels, probabilities),
            "binary_brier": binary_brier_any_spam(labels, probabilities),
            "average_precision": average_precision_any_spam(labels, probabilities),
            "roc_auc": roc_auc_any_spam(labels, probabilities),
        },
        "calibration_applied": False,
    }


def _read_verified(path: Path) -> dict[str, Any]:
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != path.with_suffix(".sha256").read_text().strip():
        raise ValueError("Completed N03 result checksum differs.")
    return cast(dict[str, Any], json.loads(payload))


def _recover_result(path: Path) -> None:
    """Finish a committed result journal without repeating a completed fit."""
    pending = path.with_suffix(".pending.json")
    if not pending.exists():
        return
    payload = pending.read_bytes()
    if not isinstance(json.loads(payload), dict):
        raise TypeError("Invalid N03 result journal.")
    write_matching(path.with_suffix(".sha256"), (sha256(payload).hexdigest() + "\n").encode())
    write_matching(path, payload)
    pending.unlink()


def _write_result(path: Path, result: dict[str, Any]) -> None:
    write_matching(path.with_suffix(".pending.json"), json_bytes(result))
    _recover_result(path)


def _remove_completed_checkpoints(job: Path, saved: dict[str, Any], *, keep_best: bool = False) -> None:
    """Retire this fold's transient weights only after its logits are verified.

    With ``keep_best`` the verified ``best.safetensors`` stays (N05 keeps the
    seed-42 ``gcv3_product`` fold models for N17 and the swap pairs, ML_SPEC 17.2).
    """
    directory = job / "checkpoints"
    if keep_best:
        best = directory / "best.safetensors"
        if directory.is_symlink() or best.is_symlink() or not best.is_file():
            raise ValueError("The kept fold model is missing or is not a regular file.")
    if not directory.exists():
        return
    root = job.resolve()
    if directory.is_symlink() or not directory.resolve().is_relative_to(root):
        raise ValueError("N03 checkpoint cleanup must stay inside its own fold.")
    names = {"best.safetensors", "latest.json"}
    for epoch in range(1, saved["epochs_run"] + 1):
        names.update((f"epoch-{epoch:02d}.safetensors", f"trainer-{epoch:02d}.pt"))
    paths = list(directory.iterdir())
    if any(path.is_symlink() or not path.is_file() or path.name not in names for path in paths):
        raise ValueError("Unexpected checkpoint file; preserve the directory for inspection.")
    best = directory / "best.safetensors"
    if best.exists() and sha256(best.read_bytes()).hexdigest() != saved["best_checkpoint_sha256"]:
        raise ValueError("N03 best checkpoint differs before cleanup.")
    for path in paths:
        if not (keep_best and path.name == "best.safetensors"):
            path.unlink()
    if not keep_best:
        directory.rmdir()


def run_screen(
    config: Path, data: Path, output: Path, readiness: Path, *, max_new_fits: int | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run/resume N03 only after gate and budget checks, keeping all OOF private.

    A session may stop between fits with ``max_new_fits``. Interrupted epochs
    resume inside train_fold. Completed fits are verified without constructing
    an encoder. An unfinished study never exports a selected backbone.
    """
    cfg = load_screen_config(config)
    if max_new_fits is not None and (type(max_new_fits) is not int or max_new_fits < 1):
        raise ValueError("The per-session fit limit must be a positive integer.")
    if not readiness.is_file():
        raise ScreenPending("N03 readiness file is missing.")
    receipt = json.loads(readiness.read_text(encoding="utf-8"))
    require_readiness(receipt)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N03 output requires a new directory or an existing screen identity.")
    device = _require_cuda(cfg["device"])
    specs_path = _resource(config, cfg["backbones_config"])
    segmenter_path = _resource(config, cfg["segmenter_config"])
    specs = load_backbone_specs(specs_path)
    frame = prepared_train(data, config_path=segmenter_path)
    manifest = load_manifest(cfg["manifest"], directory=data / "manifests")
    partitions = [_partition_ids(frame, manifest, {**cfg, "fold": fold}) for fold in range(3)]
    package = Path(__file__).resolve().parents[1]
    sources = {path.relative_to(package).as_posix(): sha256(path.read_bytes()).hexdigest()
               for path in sorted(package.rglob("*.py"))}
    versions = {name: importlib.metadata.version(name) for name in (
        "torch", "transformers", "tokenizers", "sentencepiece", "numpy", "pandas",
        "scikit-learn", "safetensors", "huggingface_hub", "pyarrow",
    )}
    if versions["scikit-learn"] != "1.9.1":
        raise ValueError("Frozen N03 inner splits require scikit-learn 1.9.1.")
    identity: dict[str, Any] = {
        "config": cfg, "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbones": {name: asdict(spec) for name, spec in specs.items()},
        "backbone_config_sha256": sha256(specs_path.read_bytes()).hexdigest(),
        "segmenter_config_sha256": sha256(segmenter_path.read_bytes()).hexdigest(),
        "cache_sha256": sha256((data / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "source_files_sha256": sources, "versions": versions,
        "device": str(device), "gpu_name": torch.cuda.get_device_name(device),
        "manifest_sha256": FOLD_HASHES[cfg["manifest"]],
        "dataset_hashes": {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}},
    }
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config.read_bytes())
    receipt_hash = sha256(json_bytes(receipt)).hexdigest()
    write_matching(output / "readiness" / f"{receipt_hash}.json", json_bytes(receipt))
    # A source snapshot travels with the private run, independently of Kaggle's Git availability.
    for path in sorted(package.rglob("*.py")):
        write_matching(output / "source" / path.relative_to(package), path.read_bytes())
    new_fits = 0
    encoded_by_backbone: dict[str, Any] = {}
    all_jobs: list[str] = []
    all_ids = frame["row_id"].tolist()
    positions = {row_id: index for index, row_id in enumerate(all_ids)}
    gold = frame["label"].to_numpy(dtype=np.int64)

    def evaluate(backbone: str, rate: float, seed: int) -> dict[str, Any]:
        nonlocal new_fits
        spec = specs[backbone]
        pooled = np.empty((len(frame), 4), dtype=np.float32)
        seen: set[str] = set()
        fold_results = []
        for fold, (fit_ids, stop_ids, score_ids) in enumerate(partitions):
            run_id = f"N03.M4.{backbone}.lr{rate:.0e}.seed{seed}.fold{fold}"
            job = output / "jobs" / run_id
            completed = job / "result.json"
            _recover_result(completed)
            if completed.exists():
                saved = _read_verified(completed)
                hashes = verify_predictions(run_id, directory=output / "predictions")
                if hashes != saved["prediction_hashes"]:
                    raise ValueError("N03 predictions differ from the completed fold.")
            else:
                if max_new_fits is not None and new_fits >= max_new_fits:
                    raise _SessionLimit
                if backbone not in encoded_by_backbone:
                    tokenizer, tokenizer_hashes = pinned_tokenizer(
                        spec, local_files_only=cfg["local_files_only"],
                    )
                    adapter = TokenizerAdapter(tokenizer, backbone)
                    examples, review_meta = _review_examples(frame, adapter, spec, {})
                    token_identity = {"files_sha256": tokenizer_hashes, "review_encoding": review_meta}
                    write_matching(output / "tokenizers" / f"{backbone}.json", json_bytes(token_identity))
                    encoded_by_backbone[backbone] = (adapter, examples, review_meta)
                adapter, examples, review_meta = encoded_by_backbone[backbone]
                fit = [examples[row] for row in fit_ids]
                stop = [examples[row] for row in stop_ids]
                score = [replace(examples[row], label=None) for row in score_ids]
                train_cfg = NeuralTrainConfig(
                    model_factory=lambda: M4Model(load_backbone(spec, local_files_only=cfg["local_files_only"])),
                    checkpoint_dir=job / "checkpoints", learning_rate=rate, pad_token_id=adapter.pad_token_id,
                    model_identity=sha256(json_bytes(identity)).hexdigest() + f":M4:{backbone}",
                    seed=seed, max_epochs=10, batch_size=cfg["batch_size"],
                    gradient_accumulation_steps=cfg["gradient_accumulation_steps"], loss_id="L0",
                    device=str(device), checkpoint_retention="latest_best",
                )
                result = train_fold(train_cfg, fit, stop, score)
                if list(result.score_row_ids) != score_ids:
                    raise ValueError("N03 trainer changed scoring row order.")
                hashes = save_predictions(
                    run_id, directory=output / "predictions", row_ids=np.asarray(score_ids),
                    logits=result.score_logits, labels=gold[[positions[row] for row in score_ids]],
                )
                metrics = _report(gold[[positions[row] for row in score_ids]], result.score_logits)
                saved = {
                    "run_id": run_id, "backbone": backbone, "learning_rate": rate, "seed": seed,
                    "fold": fold, "fit_rows": len(fit), "stop_rows": len(stop), "score_rows": len(score),
                    "metrics": metrics, "best_epoch": result.best_epoch, "epochs_run": result.epochs_run,
                    "best_stop_nll": result.best_stop_nll, "history": [asdict(item) for item in result.history],
                    "runtime_seconds": result.runtime_seconds, "prediction_hashes": hashes,
                    "best_checkpoint_sha256": sha256((job / "checkpoints/best.safetensors").read_bytes()).hexdigest(),
                    "review_encoding": review_meta, "code_identity": code_identity(),
                    "checkpoint_policy": "retired_after_verified_fold_logits",
                }
                _write_result(completed, saved)
                new_fits += 1
            arrays = output / "predictions" / run_id
            ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
            labels = np.load(arrays / "labels.npy", allow_pickle=False)
            logits = np.load(arrays / "logits.npy", allow_pickle=False)
            indices = [positions[row] for row in score_ids]
            if ids != score_ids or seen.intersection(ids) or not np.array_equal(labels, gold[indices]):
                raise ValueError("N03 scoring rows/labels do not match the frozen fold.")
            if _report(labels, logits) != saved["metrics"]:
                raise ValueError("N03 fold metrics do not match its private predictions.")
            _remove_completed_checkpoints(job, saved)
            pooled[indices] = logits
            seen.update(ids)
            fold_results.append(saved)
            all_jobs.append(run_id)
            append_run(RunRecord(
                run_id=run_id, model_id="M4", manifest="cv3_row", manifest_sha256=FOLD_HASHES["cv3_row"],
                fold=fold, seed=seed, dataset_hashes=identity["dataset_hashes"],
                config={"backbone": backbone, "learning_rate": rate, "loss_id": "L0",
                        "identity_sha256": sha256(json_bytes(identity)).hexdigest()},
                metrics=saved["metrics"], runtime_seconds=saved["runtime_seconds"],
                backbone_revision=spec.revision, device=str(device), library_versions=versions,
                **saved["code_identity"],
            ), output / "runs.json")
            if progress is not None:
                progress({"run_id": run_id, "status": "verified", "new_fits_this_session": new_fits})
        if seen != set(all_ids):
            raise ValueError("N03 pooled OOF must cover every Train row exactly once.")
        return {"backbone": backbone, "learning_rate": rate, "seed": seed,
                "pooled": _report(gold, pooled), "folds": fold_results}

    screen: dict[str, Any] = {}
    try:
        for backbone in BACKBONES:
            candidates = {rate: evaluate(backbone, rate, 42) for rate in RATES}
            original = choose_learning_rate({rate: item["pooled"]["macro_f1"] for rate, item in candidates.items()})
            edge = EDGE_RATES.get(original)
            if edge is not None:
                candidates[edge] = evaluate(backbone, edge, 42)
            selected_rate = choose_learning_rate(
                {rate: item["pooled"]["macro_f1"] for rate, item in candidates.items()}
            )
            screen[backbone] = {"selected_learning_rate": selected_rate,
                                "edge_rate": edge, "candidates": list(candidates.values()),
                                "selected": candidates[selected_rate]}
        selected = choose_backbone({name: item["selected"]["pooled"]["macro_f1"] for name, item in screen.items()})
        selected_rate = screen[selected]["selected_learning_rate"]
        seeds = {42: screen[selected]["selected"]}
        for seed in (13, 2026):
            seeds[seed] = evaluate(selected, selected_rate, seed)
    except _SessionLimit:
        return {"status": "pending", "reason": "SESSION_FIT_LIMIT", "selection_performed": False,
                "verified_jobs_this_session": len(set(all_jobs)), "new_fits_this_session": new_fits}
    result = {
        "version": "backbone_screen_v1", "status": "complete", "manifest": "cv3_row",
        "B_star": selected, "learning_rate": selected_rate, "loss": "L0", "production_seed": 42,
        "screen": screen, "finalist_seeds": {str(seed): seeds[seed] for seed in (13, 42, 2026)},
        "SD_L0": float(np.std([seeds[seed]["pooled"]["macro_f1"] for seed in (13, 42, 2026)], ddof=1)),
        "seed_sd_ddof": 1, "total_fits": len(set(all_jobs)), "held_out_used": False,
        "selection_performed": True, "identity_sha256": sha256(json_bytes(identity)).hexdigest(),
        "interpretation": "Train CV development estimates with selection bias; no Test claim",
    }
    _write_result(output / "summary.json", result)
    return result
