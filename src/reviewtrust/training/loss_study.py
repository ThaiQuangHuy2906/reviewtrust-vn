"""N04 loss study: L1 and L2 against the verified N03 L0 baseline.

ML_SPEC 7.3 step 4 compares each Target loss with L0 (seed 42) on the same
rows. The L0 baseline is the N03 run of ``B*``; this module verifies its
private predictions by hash instead of fitting L0 again. D-102 decides
between two qualifying candidates.
"""

import importlib.metadata
import json
import math
import re
from collections.abc import Callable
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from typing import Any, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray

from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes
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
from reviewtrust.training.screen import (
    _read_verified,
    _recover_result,
    _remove_completed_checkpoints,
    _report,
    _write_result,
)
from reviewtrust.training.selection import LOSS_CANDIDATES, LossScores, choose_loss

_FIELDS = {
    "version", "manifest", "backbone", "learning_rate", "seed", "candidates", "contingent_seeds",
    "baseline_dir", "baseline_summary_sha256", "max_epochs", "batch_size", "gradient_accumulation_steps",
    "device", "backbones_config", "segmenter_config", "local_files_only",
}
# D-101 fixed B*, its rate and the seed-42 L0 baseline; ML_SPEC 7.3 step 4 fixes the rest.
_EXPECTED: dict[str, Any] = {
    "version": "neural_loss_v1", "manifest": "cv3_row", "backbone": "phobert", "learning_rate": 2e-5,
    "seed": 42, "candidates": list(LOSS_CANDIDATES), "contingent_seeds": [13, 2026], "max_epochs": 10,
}


class _SessionLimit(Exception):
    pass


def load_loss_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N04 recipe; any other study needs a new config and decision."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS:
        raise ValueError("Expected the complete neural_loss_v1 config.")
    if any(cfg[name] != value for name, value in _EXPECTED.items()):
        raise ValueError("N04 recipe differs from the registered loss study (D-101, D-102).")
    if type(cfg["learning_rate"]) is not float or any(type(cfg[name]) is not int for name in (
        "seed", "max_epochs", "batch_size", "gradient_accumulation_steps",
    )) or any(type(seed) is not int for seed in cfg["contingent_seeds"]):
        raise ValueError("N04 rates, seeds and batch counts must have registered numeric types.")
    if type(cfg["local_files_only"]) is not bool:
        raise ValueError("N04 flags must be booleans.")
    if cfg["batch_size"] < 1 or cfg["gradient_accumulation_steps"] < 1 or (
        cfg["batch_size"] * cfg["gradient_accumulation_steps"] != 16
    ):
        raise ValueError("N04 requires effective batch 16.")
    if not isinstance(cfg["baseline_summary_sha256"], str) or not re.fullmatch(
        r"[0-9a-f]{64}", cfg["baseline_summary_sha256"]
    ):
        raise ValueError("N04 requires the SHA-256 of the N03 baseline summary.")
    for name in ("device", "backbones_config", "segmenter_config", "baseline_dir"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N04 requires explicit device, resource and baseline paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N04 corpus fitting requires CUDA.")
    return cast(dict[str, Any], cfg)


def loss_plan(config: Path) -> dict[str, Any]:
    """Describe the finite N04 budget without loading data, tokenizers or models."""
    cfg = load_loss_config(config)
    return {
        "version": "neural_loss_plan_v1", "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "manifest": cfg["manifest"], "manifest_sha256": FOLD_HASHES[cfg["manifest"]],
        "backbone": cfg["backbone"], "learning_rate": cfg["learning_rate"], "seed": cfg["seed"],
        "candidates": cfg["candidates"], "candidate_fits": 3 * len(cfg["candidates"]),
        "contingent_fits_if_replaced": 3 * len(cfg["contingent_seeds"]),
        "maximum_total_fits": 3 * (len(cfg["candidates"]) + len(cfg["contingent_seeds"])),
        "baseline": {"source": "N03 seed-42 L0 of B*", "dir": cfg["baseline_dir"],
                     "summary_sha256": cfg["baseline_summary_sha256"]},
        "selection_rule": "ML_SPEC 7.3 step 4 with D-102", "max_epochs": cfg["max_epochs"],
        "fits_started": 0, "held_out_used": False,
    }


def _baseline_run_id(cfg: dict[str, Any], fold: int) -> str:
    return f"N03.M4.{cfg['backbone']}.lr{cfg['learning_rate']:.0e}.seed{cfg['seed']}.fold{fold}"


def verify_baseline(directory: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Return the N03 L0 seed-42 fold arrays after summary and prediction hash checks."""
    summary_path = directory / "summary.json"
    if not summary_path.is_file():
        raise ValueError("The N03 baseline summary is missing.")
    digest = sha256(summary_path.read_bytes()).hexdigest()
    if digest != cfg["baseline_summary_sha256"]:
        raise ValueError("The N03 baseline summary differs from the registered hash.")
    summary = _read_verified(summary_path)
    expected = {
        "status": "complete", "selection_performed": True, "held_out_used": False,
        "B_star": cfg["backbone"], "learning_rate": cfg["learning_rate"], "loss": "L0",
        "manifest": cfg["manifest"],
    }
    if any(summary.get(name) != value for name, value in expected.items()):
        raise ValueError("The N03 baseline does not describe the registered B*, rate and L0 screen.")
    sd_l0 = summary.get("SD_L0")
    if isinstance(sd_l0, bool) or not isinstance(sd_l0, (int, float)) or not math.isfinite(sd_l0) or sd_l0 < 0:
        raise ValueError("The N03 baseline SD_L0 is invalid.")
    seed42 = summary["finalist_seeds"][str(cfg["seed"])]
    folds = []
    for fold, saved in enumerate(seed42["folds"]):
        run_id = _baseline_run_id(cfg, fold)
        if saved.get("run_id") != run_id or saved.get("fold") != fold:
            raise ValueError("The N03 baseline folds are not the seed-42 B* folds.")
        hashes = verify_predictions(run_id, directory=directory / "predictions")
        if hashes != saved["prediction_hashes"]:
            raise ValueError("The N03 baseline predictions differ from its summary.")
        arrays = directory / "predictions" / run_id
        folds.append((
            run_id,
            np.load(arrays / "row_ids.npy", allow_pickle=False).tolist(),
            np.load(arrays / "labels.npy", allow_pickle=False),
            np.load(arrays / "logits.npy", allow_pickle=False),
            hashes,
        ))
    if len(folds) != 3:
        raise ValueError("The N03 baseline requires three cv3_row folds.")
    return {"summary_sha256": digest, "SD_L0": float(sd_l0), "pooled": seed42["pooled"], "folds": folds}


def run_loss_study(
    config: Path, data: Path, output: Path, *, max_new_fits: int | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run/resume N04: verify L0, fit L1/L2, choose a loss and run contingent seeds.

    The baseline check runs before any corpus access. A session can stop
    between fits with ``max_new_fits``; an unfinished study exports no decision.
    """
    cfg = load_loss_config(config)
    if max_new_fits is not None and (type(max_new_fits) is not int or max_new_fits < 1):
        raise ValueError("The per-session fit limit must be a positive integer.")
    baseline = verify_baseline(_resource(config, cfg["baseline_dir"]), cfg)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N04 output requires a new directory or an existing loss-study identity.")
    device = _require_cuda(cfg["device"])
    specs_path = _resource(config, cfg["backbones_config"])
    segmenter_path = _resource(config, cfg["segmenter_config"])
    spec = load_backbone_specs(specs_path)[cfg["backbone"]]
    frame = prepared_train(data, config_path=segmenter_path)
    manifest = load_manifest(cfg["manifest"], directory=data / "manifests")
    partitions = [_partition_ids(frame, manifest, {**cfg, "fold": fold}) for fold in range(3)]
    all_ids = frame["row_id"].tolist()
    positions = {row_id: index for index, row_id in enumerate(all_ids)}
    gold = frame["label"].to_numpy(dtype=np.int64)

    # ML_SPEC 7.3 step 4 compares on the same rows: the N03 folds must equal these folds.
    pooled_l0: NDArray[np.float32] = np.empty((len(frame), 4), dtype=np.float32)
    covered: set[str] = set()
    for (_, _, score_ids), (_, ids, labels, logits, _) in zip(partitions, baseline["folds"], strict=True):
        indices = [positions[row] for row in score_ids]
        if ids != score_ids or not np.array_equal(labels, gold[indices]):
            raise ValueError("The N03 baseline rows or labels differ from the N04 folds.")
        pooled_l0[indices] = logits
        covered.update(ids)
    if covered != set(all_ids) or _report(gold, pooled_l0) != baseline["pooled"]:
        raise ValueError("The N03 baseline rows do not reproduce its pooled report.")

    package = Path(__file__).resolve().parents[1]
    sources = {path.relative_to(package).as_posix(): sha256(path.read_bytes()).hexdigest()
               for path in sorted(package.rglob("*.py"))}
    versions = {name: importlib.metadata.version(name) for name in (
        "torch", "transformers", "tokenizers", "sentencepiece", "numpy", "pandas",
        "scikit-learn", "safetensors", "huggingface_hub", "pyarrow",
    )}
    identity: dict[str, Any] = {
        "config": cfg, "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": asdict(spec),
        "backbone_config_sha256": sha256(specs_path.read_bytes()).hexdigest(),
        "segmenter_config_sha256": sha256(segmenter_path.read_bytes()).hexdigest(),
        "cache_sha256": sha256((data / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "source_files_sha256": sources, "versions": versions,
        "device": str(device), "gpu_name": torch.cuda.get_device_name(device),
        "manifest_sha256": FOLD_HASHES[cfg["manifest"]],
        "dataset_hashes": {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}},
        "baseline_summary_sha256": baseline["summary_sha256"],
    }
    identity_sha256 = sha256(json_bytes(identity)).hexdigest()
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config.read_bytes())
    for path in sorted(package.rglob("*.py")):
        write_matching(output / "source" / path.relative_to(package), path.read_bytes())

    new_fits = 0
    encoded: dict[str, Any] = {}
    all_jobs: list[str] = []
    rate = cfg["learning_rate"]

    def evaluate(loss_id: str, seed: int) -> dict[str, Any]:
        nonlocal new_fits
        pooled: NDArray[np.float32] = np.empty((len(frame), 4), dtype=np.float32)
        seen: set[str] = set()
        fold_results = []
        for fold, (fit_ids, stop_ids, score_ids) in enumerate(partitions):
            run_id = f"N04.M4.{cfg['backbone']}.lr{rate:.0e}.{loss_id}.seed{seed}.fold{fold}"
            job = output / "jobs" / run_id
            completed = job / "result.json"
            _recover_result(completed)
            indices = [positions[row] for row in score_ids]
            if completed.exists():
                saved = _read_verified(completed)
                hashes = verify_predictions(run_id, directory=output / "predictions")
                if hashes != saved["prediction_hashes"]:
                    raise ValueError("N04 predictions differ from the completed fold.")
            else:
                if max_new_fits is not None and new_fits >= max_new_fits:
                    raise _SessionLimit
                if "examples" not in encoded:
                    tokenizer, tokenizer_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
                    adapter = TokenizerAdapter(tokenizer, cfg["backbone"])
                    examples, review_meta = _review_examples(frame, adapter, spec, {})
                    write_matching(output / "tokenizers" / f"{cfg['backbone']}.json", json_bytes(
                        {"files_sha256": tokenizer_hashes, "review_encoding": review_meta}
                    ))
                    encoded.update(adapter=adapter, examples=examples, review_meta=review_meta)
                adapter, examples = encoded["adapter"], encoded["examples"]
                fit = [examples[row] for row in fit_ids]
                stop = [examples[row] for row in stop_ids]
                score = [replace(examples[row], label=None) for row in score_ids]
                train_cfg = NeuralTrainConfig(
                    model_factory=lambda: M4Model(load_backbone(spec, local_files_only=cfg["local_files_only"])),
                    checkpoint_dir=job / "checkpoints", learning_rate=rate, pad_token_id=adapter.pad_token_id,
                    model_identity=f"{identity_sha256}:M4:{cfg['backbone']}:{loss_id}",
                    seed=seed, max_epochs=cfg["max_epochs"], batch_size=cfg["batch_size"],
                    gradient_accumulation_steps=cfg["gradient_accumulation_steps"], loss_id=loss_id,
                    device=str(device), checkpoint_retention="latest_best",
                )
                result = train_fold(train_cfg, fit, stop, score)
                if list(result.score_row_ids) != score_ids:
                    raise ValueError("N04 trainer changed scoring row order.")
                hashes = save_predictions(
                    run_id, directory=output / "predictions", row_ids=np.asarray(score_ids),
                    logits=result.score_logits, labels=gold[indices],
                )
                saved = {
                    "run_id": run_id, "backbone": cfg["backbone"], "learning_rate": rate, "loss_id": loss_id,
                    "seed": seed, "fold": fold, "fit_rows": len(fit), "stop_rows": len(stop),
                    "score_rows": len(score), "metrics": _report(gold[indices], result.score_logits),
                    "best_epoch": result.best_epoch, "epochs_run": result.epochs_run,
                    "best_stop_nll": result.best_stop_nll, "history": [asdict(item) for item in result.history],
                    "runtime_seconds": result.runtime_seconds, "prediction_hashes": hashes,
                    "best_checkpoint_sha256": sha256((job / "checkpoints/best.safetensors").read_bytes()).hexdigest(),
                    "review_encoding": encoded["review_meta"], "code_identity": code_identity(),
                    "checkpoint_policy": "retired_after_verified_fold_logits",
                }
                _write_result(completed, saved)
                new_fits += 1
            arrays = output / "predictions" / run_id
            ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
            labels = np.load(arrays / "labels.npy", allow_pickle=False)
            logits = np.load(arrays / "logits.npy", allow_pickle=False)
            if ids != score_ids or seen.intersection(ids) or not np.array_equal(labels, gold[indices]):
                raise ValueError("N04 scoring rows/labels do not match the frozen fold.")
            if _report(labels, logits) != saved["metrics"]:
                raise ValueError("N04 fold metrics do not match its private predictions.")
            _remove_completed_checkpoints(job, saved)
            pooled[indices] = logits
            seen.update(ids)
            fold_results.append(saved)
            all_jobs.append(run_id)
            append_run(RunRecord(
                run_id=run_id, model_id="M4", manifest=cfg["manifest"], manifest_sha256=FOLD_HASHES[cfg["manifest"]],
                fold=fold, seed=seed, dataset_hashes=identity["dataset_hashes"],
                config={"backbone": cfg["backbone"], "learning_rate": rate, "loss_id": loss_id,
                        "identity_sha256": identity_sha256},
                metrics=saved["metrics"], runtime_seconds=saved["runtime_seconds"],
                backbone_revision=spec.revision, device=str(device), library_versions=versions,
                **saved["code_identity"],
            ), output / "runs.json")
            if progress is not None:
                progress({"run_id": run_id, "status": "verified", "new_fits_this_session": new_fits})
        if seen != set(all_ids):
            raise ValueError("N04 pooled OOF must cover every Train row exactly once.")
        return {"loss_id": loss_id, "seed": seed, "pooled": _report(gold, pooled), "folds": fold_results}

    try:
        candidates = {loss_id: evaluate(loss_id, cfg["seed"]) for loss_id in cfg["candidates"]}
        decision = choose_loss(
            LossScores.from_report(baseline["pooled"]),
            {loss_id: LossScores.from_report(item["pooled"]) for loss_id, item in candidates.items()},
            baseline["SD_L0"],
        )
        contingent: dict[int, dict[str, Any]] = {}
        if decision.selected != "L0":
            contingent = {seed: evaluate(decision.selected, seed) for seed in cfg["contingent_seeds"]}
    except _SessionLimit:
        return {"status": "pending", "reason": "SESSION_FIT_LIMIT", "selection_performed": False,
                "verified_jobs_this_session": len(set(all_jobs)), "new_fits_this_session": new_fits}

    recipe_seeds: dict[str, Any] = {}
    sd_selected = None
    best_epochs: list[int] = []
    if decision.selected != "L0":
        runs = {cfg["seed"]: candidates[decision.selected], **contingent}
        recipe_seeds = {str(seed): runs[seed] for seed in sorted(runs)}
        sd_selected = float(np.std([item["pooled"]["macro_f1"] for item in runs.values()], ddof=1))
        best_epochs = [fold["best_epoch"] for item in runs.values() for fold in item["folds"]]
    result: dict[str, Any] = {
        "version": "loss_study_v1", "status": "complete", "manifest": cfg["manifest"],
        "backbone": cfg["backbone"], "learning_rate": rate, "seed": cfg["seed"],
        "baseline": {
            "source": "N03 seed-42 L0 of B* (D-101)", "summary_sha256": baseline["summary_sha256"],
            "L0_seed42": baseline["pooled"], "SD_L0": baseline["SD_L0"],
            "fold_prediction_hashes": [fold[4] for fold in baseline["folds"]],
        },
        "candidates": candidates,
        "decision": json.loads(json_bytes(asdict(decision))),
        "selected_loss": decision.selected,
        "selected_recipe_seeds": recipe_seeds,
        "SD_selected": sd_selected, "seed_sd_ddof": 1,
        "selected_recipe_best_epochs": best_epochs,
        "total_fits": len(set(all_jobs)), "held_out_used": False, "selection_performed": True,
        "identity_sha256": identity_sha256,
        "interpretation": "Train CV development estimates with selection bias; no Test claim",
    }
    _write_result(output / "summary.json", result)
    return result
