"""N05: M4 on ``gcv3_product`` with three seeds (ML_SPEC 7.5).

The recipe is fixed by earlier verified runs: ``B*`` and its rate come from the
N03 summary (D-101) and the loss from the N04 summary (D-103). Both summaries
are checked by hash before any corpus access. The run keeps the unscaled
out-of-fold logits of every Train row and the seed-42 fold models, because N17
and the VietTrust-Swap scoring use them (ML_SPEC 17.2, 17.7). It makes no
selection: the row/group comparison is descriptive input for N10 and RQ1.
"""

import importlib.metadata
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

_FIELDS = {
    "version", "manifest", "backbone", "learning_rate", "loss", "seeds", "kept_weights_seed",
    "row_reference_dir", "row_reference_summary_sha256", "loss_study_dir", "loss_study_summary_sha256",
    "max_epochs", "batch_size", "gradient_accumulation_steps", "device", "backbones_config",
    "segmenter_config", "local_files_only",
}
# D-101 fixed B* and its rate, D-103 kept L0; ML_SPEC 7.3/7.5 fix seeds and regime.
_EXPECTED: dict[str, Any] = {
    "version": "neural_group_v1", "manifest": "gcv3_product", "backbone": "phobert", "learning_rate": 2e-5,
    "loss": "L0", "seeds": [42, 13, 2026], "kept_weights_seed": 42, "max_epochs": 10,
}
_SUMMARY_METRICS = ("macro_f1", "spam1_f1", "spam2_f1")


class _SessionLimit(Exception):
    pass


def load_group_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N05 recipe; any other run needs a new config and decision."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS:
        raise ValueError("Expected the complete neural_group_v1 config.")
    if any(cfg[name] != value for name, value in _EXPECTED.items()):
        raise ValueError("N05 recipe differs from the registered M4 group-CV run (D-101, D-103).")
    if type(cfg["learning_rate"]) is not float or any(type(cfg[name]) is not int for name in (
        "kept_weights_seed", "max_epochs", "batch_size", "gradient_accumulation_steps",
    )) or any(type(seed) is not int for seed in cfg["seeds"]):
        raise ValueError("N05 rates, seeds and batch counts must have registered numeric types.")
    if type(cfg["local_files_only"]) is not bool:
        raise ValueError("N05 flags must be booleans.")
    if cfg["batch_size"] < 1 or cfg["gradient_accumulation_steps"] < 1 or (
        cfg["batch_size"] * cfg["gradient_accumulation_steps"] != 16
    ):
        raise ValueError("N05 requires effective batch 16.")
    for name in ("row_reference_summary_sha256", "loss_study_summary_sha256"):
        if not isinstance(cfg[name], str) or not re.fullmatch(r"[0-9a-f]{64}", cfg[name]):
            raise ValueError("N05 requires the SHA-256 of the N03 and N04 summaries.")
    for name in ("device", "backbones_config", "segmenter_config", "row_reference_dir", "loss_study_dir"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N05 requires explicit device, resource and reference paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N05 corpus fitting requires CUDA.")
    return cast(dict[str, Any], cfg)


def group_plan(config: Path) -> dict[str, Any]:
    """Describe the finite N05 budget without loading data, tokenizers or models."""
    cfg = load_group_config(config)
    return {
        "version": "neural_group_plan_v1", "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "manifest": cfg["manifest"], "manifest_sha256": FOLD_HASHES[cfg["manifest"]],
        "backbone": cfg["backbone"], "learning_rate": cfg["learning_rate"], "loss": cfg["loss"],
        "seeds": cfg["seeds"], "total_fits": 3 * len(cfg["seeds"]),
        "kept_fold_models": f"seed {cfg['kept_weights_seed']}, three folds (ML_SPEC 17.2)",
        "references": {"N03": cfg["row_reference_summary_sha256"], "N04": cfg["loss_study_summary_sha256"]},
        "max_epochs": cfg["max_epochs"], "fits_started": 0, "held_out_used": False,
        "selection_performed": False,
    }


def _verified_summary(directory: Path, digest: str, label: str) -> dict[str, Any]:
    path = directory / "summary.json"
    if not path.is_file():
        raise ValueError(f"The {label} summary is missing.")
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"The {label} summary differs from the registered hash.")
    return _read_verified(path)


def verify_references(config: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """Check the N03 row-CV reference and the N04 loss decision before corpus access."""
    n03 = _verified_summary(_resource(config, cfg["row_reference_dir"]), cfg["row_reference_summary_sha256"], "N03")
    expected = {
        "status": "complete", "selection_performed": True, "held_out_used": False, "manifest": "cv3_row",
        "B_star": cfg["backbone"], "learning_rate": cfg["learning_rate"], "loss": "L0",
    }
    if any(n03.get(name) != value for name, value in expected.items()):
        raise ValueError("The N03 reference does not describe the registered B*, rate and L0 seeds.")
    seeds = n03.get("finalist_seeds")
    if not isinstance(seeds, dict) or set(seeds) != {str(seed) for seed in cfg["seeds"]}:
        raise ValueError("The N03 reference requires the three finalist seeds.")
    n04 = _verified_summary(_resource(config, cfg["loss_study_dir"]), cfg["loss_study_summary_sha256"], "N04")
    expected = {
        "status": "complete", "selection_performed": True, "held_out_used": False,
        "backbone": cfg["backbone"], "learning_rate": cfg["learning_rate"], "selected_loss": cfg["loss"],
    }
    if any(n04.get(name) != value for name, value in expected.items()):
        raise ValueError("The N04 loss decision does not select the registered N05 loss.")
    return {"row_seeds": {seed: seeds[seed]["pooled"] for seed in sorted(seeds)}}


def _scores(report: dict[str, Any]) -> dict[str, float]:
    per_class = report["per_class"]
    return {"macro_f1": report["macro_f1"], "spam1_f1": per_class["SPAM-1"]["f1"],
            "spam2_f1": per_class["SPAM-2"]["f1"]}


def regime_table(seed_reports: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Per-seed scores plus mean and sample SD (ddof=1) across the seeds."""
    scores = {seed: _scores(report) for seed, report in sorted(seed_reports.items())}
    table: dict[str, Any] = {"seeds": scores}
    for metric in _SUMMARY_METRICS:
        values = [item[metric] for item in scores.values()]
        table[f"{metric}_mean"] = float(np.mean(values))
        table[f"{metric}_sd"] = float(np.std(values, ddof=1)) if len(values) > 1 else math.nan
    return table


def run_group_cv(
    config: Path, data: Path, output: Path, *, max_new_fits: int | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run/resume N05 and write an aggregate-only summary when all nine fits are verified.

    A session can stop between fits with ``max_new_fits``; an unfinished run exports no table.
    """
    cfg = load_group_config(config)
    if max_new_fits is not None and (type(max_new_fits) is not int or max_new_fits < 1):
        raise ValueError("The per-session fit limit must be a positive integer.")
    references = verify_references(config, cfg)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N05 output requires a new directory or an existing group-CV identity.")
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
        "reference_summaries_sha256": {"N03": cfg["row_reference_summary_sha256"],
                                       "N04": cfg["loss_study_summary_sha256"]},
    }
    identity_sha256 = sha256(json_bytes(identity)).hexdigest()
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config.read_bytes())
    for path in sorted(package.rglob("*.py")):
        write_matching(output / "source" / path.relative_to(package), path.read_bytes())

    new_fits = 0
    encoded: dict[str, Any] = {}
    all_jobs: list[str] = []
    rate, loss_id = cfg["learning_rate"], cfg["loss"]

    def evaluate(seed: int) -> dict[str, Any]:
        nonlocal new_fits
        keep = seed == cfg["kept_weights_seed"]
        pooled: NDArray[np.float32] = np.empty((len(frame), 4), dtype=np.float32)
        seen: set[str] = set()
        fold_results = []
        for fold, (fit_ids, stop_ids, score_ids) in enumerate(partitions):
            run_id = f"N05.M4.{cfg['backbone']}.lr{rate:.0e}.{loss_id}.seed{seed}.fold{fold}"
            job = output / "jobs" / run_id
            completed = job / "result.json"
            _recover_result(completed)
            indices = [positions[row] for row in score_ids]
            if completed.exists():
                saved = _read_verified(completed)
                hashes = verify_predictions(run_id, directory=output / "predictions")
                if hashes != saved["prediction_hashes"]:
                    raise ValueError("N05 predictions differ from the completed fold.")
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
                    model_identity=f"{identity_sha256}:M4:{cfg['backbone']}:{loss_id}:gcv3",
                    seed=seed, max_epochs=cfg["max_epochs"], batch_size=cfg["batch_size"],
                    gradient_accumulation_steps=cfg["gradient_accumulation_steps"], loss_id=loss_id,
                    device=str(device), checkpoint_retention="latest_best",
                )
                result = train_fold(train_cfg, fit, stop, score)
                if list(result.score_row_ids) != score_ids:
                    raise ValueError("N05 trainer changed scoring row order.")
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
                    "checkpoint_policy": "kept_best_for_N17" if keep else "retired_after_verified_fold_logits",
                }
                _write_result(completed, saved)
                new_fits += 1
            arrays = output / "predictions" / run_id
            ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
            labels = np.load(arrays / "labels.npy", allow_pickle=False)
            logits = np.load(arrays / "logits.npy", allow_pickle=False)
            if ids != score_ids or seen.intersection(ids) or not np.array_equal(labels, gold[indices]):
                raise ValueError("N05 scoring rows/labels do not match the frozen fold.")
            if _report(labels, logits) != saved["metrics"]:
                raise ValueError("N05 fold metrics do not match its private predictions.")
            _remove_completed_checkpoints(job, saved, keep_best=keep)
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
            raise ValueError("N05 pooled OOF must cover every Train row exactly once.")
        return {"seed": seed, "pooled": _report(gold, pooled), "folds": fold_results}

    try:
        runs = {str(seed): evaluate(seed) for seed in cfg["seeds"]}
    except _SessionLimit:
        return {"status": "pending", "reason": "SESSION_FIT_LIMIT", "selection_performed": False,
                "verified_jobs_this_session": len(set(all_jobs)), "new_fits_this_session": new_fits}

    group = regime_table({seed: item["pooled"] for seed, item in runs.items()})
    row = regime_table(references["row_seeds"])
    kept = {
        fold["run_id"]: {"path": f"jobs/{fold['run_id']}/checkpoints/best.safetensors",
                         "sha256": fold["best_checkpoint_sha256"]}
        for fold in runs[str(cfg["kept_weights_seed"])]["folds"]
    }
    result: dict[str, Any] = {
        "version": "group_cv_v1", "status": "complete", "task": "N05", "model": "M4",
        "manifest": cfg["manifest"], "backbone": cfg["backbone"], "learning_rate": rate, "loss": loss_id,
        "seeds": runs,
        "comparison": {
            "cv3_row": row, "gcv3_product": group,
            "row_minus_group": {metric: row[f"{metric}_mean"] - group[f"{metric}_mean"]
                                for metric in _SUMMARY_METRICS},
            "row_source": "N03 finalist seeds (D-101), verified summary",
        },
        "group_best_epochs": [fold["best_epoch"] for item in runs.values() for fold in item["folds"]],
        "kept_fold_models": kept,
        "total_fits": len(set(all_jobs)), "seed_sd_ddof": 1, "held_out_used": False,
        "selection_performed": False, "identity_sha256": identity_sha256,
        "interpretation": "Train CV development estimates; descriptive row/group gap, no Test claim",
    }
    _write_result(output / "summary.json", result)
    return result
