"""N16: M5 context-sensitivity probe (ML_SPEC 17.5) and three remaining M5 controls (ML_SPEC 7.5).

Part A (context-sensitivity probe, diagnostic, pre-Test):
- Uses the kept seed-42 ``gcv3_product`` M5 fold models from N07 and the frozen N06 cache.
- For every gold ``NO-SPAM`` review in Train, replaces its description and category with
  those of a random product from a different category and different product group (seed 42),
  recomputes ``copy_containment``, and runs fp32 inference (no autocast).
- Reports aggregate shifts in ``p_S3``, ``q = 1 - p_NO``, decision-state transitions and
  predicted-class transitions. Uncalibrated (``T = 1``); no Dev/Test labels used.

Part B (three remaining M5 controls, 9 fits on ``cv3_row``, seed 42, lr 2e-5, L0):
- ``category_only``: description vector and copy signal zeroed; category active.
- ``description_only``: category vector zeroed; description windows and copy signal active.
- ``no_copy_signal``: copy signal zeroed; description windows and category active.
- Paired product-cluster bootstrap against N07 M5 (seed 42) and N03 M4 (seed 42).
"""

import importlib.metadata
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray
from safetensors.torch import load_file
from torch.utils.data import DataLoader

from reviewtrust.aggregation.decision import decision_state
from reviewtrust.constants import LABELS
from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.evaluation.metrics import macro_f1
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone, load_backbone_specs
from reviewtrust.models.neural import M5ContextMode, M5Model
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.training.classical import prepared_train
from reviewtrust.training.context_cv import _fold_vocabulary, _softmax, _with_category
from reviewtrust.training.description_cache import CACHE_MANIFEST
from reviewtrust.training.group_cv import _verified_summary
from reviewtrust.training.neural import (
    NeuralCollator,
    NeuralExample,
    NeuralTrainConfig,
    _Examples,
    train_fold,
)
from reviewtrust.training.neural_runner import (
    _description_cache,
    _partition_ids,
    _require_cuda,
    _resource,
    _review_examples,
)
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

_CONTROLS: tuple[M5ContextMode, ...] = ("category_only", "description_only", "no_copy_signal")
_STATES: tuple[str, ...] = ("NO_SPAM_TOP", "MIXED_EVIDENCE", "SPAM_TOP")
_FIELDS = {
    "version", "backbone", "loss", "learning_rate", "control_manifest", "control_seed", "controls",
    "probe_manifest", "probe_seed", "probe_swap_seed", "bootstrap_replicates", "bootstrap_seed",
    "row_reference_dir", "row_reference_summary_sha256",
    "description_cache_dir", "description_cache_summary_sha256",
    "context_cv_dir", "context_cv_summary_sha256",
    "max_epochs", "batch_size", "gradient_accumulation_steps",
    "device", "backbones_config", "segmenter_config", "local_files_only",
}
_EXPECTED: dict[str, Any] = {
    "version": "context_probe_v1",
    "backbone": "phobert",
    "loss": "L0",
    "learning_rate": 2e-5,
    "control_manifest": "cv3_row",
    "control_seed": 42,
    "controls": list(_CONTROLS),
    "probe_manifest": "gcv3_product",
    "probe_seed": 42,
    "probe_swap_seed": 42,
    "bootstrap_replicates": 2000,
    "bootstrap_seed": 2026,
    "max_epochs": 10,
}
_REFERENCES = (
    ("row_reference", "N03"),
    ("description_cache", "N06"),
    ("context_cv", "N07"),
)


class _SessionLimit(Exception):
    pass


def load_probe_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N16 probe and M5-controls recipe."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS:
        raise ValueError("Expected the complete context_probe_v1 config.")
    if any(cfg[name] != value for name, value in _EXPECTED.items()):
        raise ValueError("N16 recipe differs from ML_SPEC 7.5 and 17.5.")
    if type(cfg["local_files_only"]) is not bool or any(
        type(cfg[name]) is not int for name in ("batch_size", "gradient_accumulation_steps", "max_epochs")
    ):
        raise ValueError("N16 flags and batch counts must have registered types.")
    if cfg["batch_size"] < 1 or cfg["gradient_accumulation_steps"] < 1 or (
        cfg["batch_size"] * cfg["gradient_accumulation_steps"] != 16
    ):
        raise ValueError("N16 requires effective batch 16.")
    for prefix, _ in _REFERENCES:
        digest, directory = cfg[f"{prefix}_summary_sha256"], cfg[f"{prefix}_dir"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("N16 requires the SHA-256 of the N03, N06 and N07 summaries.")
        if not isinstance(directory, str) or not directory.strip():
            raise ValueError("N16 requires explicit N03, N06 and N07 directories.")
    for name in ("device", "backbones_config", "segmenter_config"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N16 requires explicit device and resource paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N16 execution requires CUDA.")
    return cast(dict[str, Any], cfg)


def probe_plan(config: Path) -> dict[str, Any]:
    """Describe N16 without loading corpus rows, tokenizers or models."""
    cfg = load_probe_config(config)
    return {
        "version": "context_probe_plan_v1",
        "task": "N16",
        "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": cfg["backbone"],
        "loss": cfg["loss"],
        "learning_rate": cfg["learning_rate"],
        "probe_manifest": cfg["probe_manifest"],
        "probe_seed": cfg["probe_seed"],
        "probe_swap_seed": cfg["probe_swap_seed"],
        "controls": cfg["controls"],
        "control_manifest": cfg["control_manifest"],
        "control_seed": cfg["control_seed"],
        "control_fits": 3 * len(cfg["controls"]),
        "fits_started": 0,
        "held_out_used": False,
    }


def verify_probe_references(config: Path, cfg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Verify N03, N06 and N07 summaries and kept N07 seed-42 checkpoints before corpus access."""
    loaded = {
        label: _verified_summary(_resource(config, cfg[f"{prefix}_dir"]), cfg[f"{prefix}_summary_sha256"], label)
        for prefix, label in _REFERENCES
    }
    n03, n06, n07 = loaded["N03"], loaded["N06"], loaded["N07"]
    if (n03.get("status"), n03.get("B_star"), n03.get("learning_rate"), n03.get("loss")) != (
        "complete", cfg["backbone"], cfg["learning_rate"], cfg["loss"]
    ) or str(cfg["control_seed"]) not in n03.get("finalist_seeds", {}):
        raise ValueError("The N03 summary does not match the registered M4 reference.")
    if (n06.get("status"), n06.get("task"), n06.get("backbone"), n06.get("m4_e_required")) != (
        "complete", "N06", cfg["backbone"], False
    ) or n06.get("context_eligible_rows") != n06.get("train_rows"):
        raise ValueError("The N06 summary does not describe a complete B* description cache.")
    cache_manifest = _resource(config, cfg["description_cache_dir"]) / CACHE_MANIFEST
    if not cache_manifest.is_file() or sha256(cache_manifest.read_bytes()).hexdigest() != n06["cache_manifest_sha256"]:
        raise ValueError("The N06 description cache differs from its summary.")
    if (n07.get("status"), n07.get("backbone"), n07.get("loss"), n07.get("selected_learning_rate")) != (
        "complete", cfg["backbone"], cfg["loss"], cfg["learning_rate"]
    ):
        raise ValueError("The N07 summary does not match the registered M5 run.")
    n07_dir = _resource(config, cfg["context_cv_dir"])
    kept = n07.get("kept_fold_models", {})
    gcv_folds = n07["gcv3_product"][str(cfg["probe_seed"])]["folds"]
    if len(gcv_folds) != 3:
        raise ValueError("N07 must contain all three seed-42 gcv3_product folds.")
    for fold_item in gcv_folds:
        run_id = fold_item["run_id"]
        entry = kept.get(run_id)
        if not isinstance(entry, dict) or "path" not in entry or "sha256" not in entry:
            raise ValueError("N07 summary is missing a kept seed-42 gcv3_product fold model.")
        ckpt_path = n07_dir / entry["path"]
        if not ckpt_path.is_file() or sha256(ckpt_path.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Kept N07 checkpoint {run_id} is missing or fails SHA-256 verification.")
    return loaded


def probe_swap_sources(frame: Any, seed: int) -> tuple[dict[str, dict[str, str]], dict[str, Any]]:
    """Map every gold NO-SPAM Train row to a random product from a different category and group.

    Products are ordered deterministically by ``product_key``; each product uses
    its first Train row in file order as its canonical description/category source.
    A single ``default_rng(seed)`` draws one candidate uniformly for each gold
    ``NO-SPAM`` row in file order among products with both a different
    ``product_category`` and a different ``product_group`` (ML_SPEC 17.5).
    """
    rows = list(frame.itertuples(index=False))
    by_product: dict[str, Any] = {}
    product_categories: dict[str, set[str]] = {}
    product_descriptions: dict[str, set[str]] = {}
    for row in rows:
        key = str(row.product_key)
        by_product.setdefault(key, row)
        product_categories.setdefault(key, set()).add(str(row.product_category))
        product_descriptions.setdefault(key, set()).add(str(row.description_light))
    catalog = [by_product[key] for key in sorted(by_product)]
    rng = np.random.default_rng(seed)
    mapping: dict[str, dict[str, str]] = {}
    for row in rows:
        if int(row.label) != 0:
            continue
        row_cat = str(row.product_category)
        row_group = str(row.product_group)
        candidates = [
            item for item in catalog
            if str(item.product_category) != row_cat and str(item.product_group) != row_group
        ]
        if not candidates:
            raise ValueError("No cross-category replacement product is available for a NO-SPAM row.")
        chosen = candidates[int(rng.integers(len(candidates)))]
        mapping[row.row_id] = {
            "source_row_id": str(chosen.row_id),
            "product_category": str(chosen.product_category),
            "description_light": str(chosen.description_light),
        }
    return mapping, {
        "nospam_rows": len(mapping),
        "candidate_products": len(catalog),
        "categories": len({str(item.product_category) for item in catalog}),
        "multi_category_products": sum(len(cats) > 1 for cats in product_categories.values()),
        "multi_description_products": sum(len(descs) > 1 for descs in product_descriptions.values()),
        "swap_seed": seed,
        "different_category_guaranteed": True,
        "different_product_group_guaranteed": True,
    }


def _distribution_summary(values: NDArray[np.float64]) -> dict[str, float]:
    quantiles = np.quantile(values, [0.05, 0.25, 0.50, 0.75, 0.95])
    return {
        "mean": float(np.mean(values)),
        "sd": float(np.std(values, ddof=1)) if len(values) > 1 else 0.0,
        "min": float(np.min(values)),
        "p05": float(quantiles[0]),
        "p25": float(quantiles[1]),
        "median": float(quantiles[2]),
        "p75": float(quantiles[3]),
        "p95": float(quantiles[4]),
        "max": float(np.max(values)),
        "share_positive": float(np.mean(values > 0.0)),
        "share_ge_0_05": float(np.mean(values >= 0.05)),
        "share_ge_0_10": float(np.mean(values >= 0.10)),
    }


def summarize_probe(
    original_logits: NDArray[np.float32],
    swapped_logits: NDArray[np.float32],
    folds: NDArray[np.int64],
    original_copy: NDArray[np.float32],
    swapped_copy: NDArray[np.float32],
    *,
    unseen_replacement_category_rows: int,
    max_abs_diff_vs_saved_n07_logits: float,
    swap_meta: dict[str, Any],
) -> dict[str, Any]:
    """Compute aggregate context-sensitivity diagnostics from original and swapped fp32 logits."""
    if original_logits.shape != swapped_logits.shape or original_logits.ndim != 2 or original_logits.shape[1] != 4:
        raise ValueError("Probe logits must be aligned [N, 4] arrays.")
    orig_probs = _softmax(original_logits)
    swap_probs = _softmax(swapped_logits)
    orig_p_s3, swap_p_s3 = orig_probs[:, 3], swap_probs[:, 3]
    orig_q, swap_q = 1.0 - orig_probs[:, 0], 1.0 - swap_probs[:, 0]
    delta_p_s3 = swap_p_s3 - orig_p_s3
    delta_q = swap_q - orig_q

    orig_states = [decision_state(prob) for prob in orig_probs]
    swap_states = [decision_state(prob) for prob in swap_probs]
    changed = np.asarray([a != b for a, b in zip(orig_states, swap_states, strict=True)], dtype=bool)
    state_transitions = {
        src: {dst: 0 for dst in _STATES} for src in _STATES
    }
    for src, dst in zip(orig_states, swap_states, strict=True):
        state_transitions[src][dst] += 1

    orig_cls = orig_probs.argmax(axis=1)
    swap_cls = swap_probs.argmax(axis=1)
    class_transitions = {
        src: {dst: 0 for dst in LABELS} for src in LABELS
    }
    for src_i, dst_i in zip(orig_cls, swap_cls, strict=True):
        class_transitions[LABELS[int(src_i)]][LABELS[int(dst_i)]] += 1

    per_fold = []
    for fold in sorted({int(value) for value in folds}):
        mask = folds == fold
        per_fold.append({
            "fold": fold,
            "rows": int(mask.sum()),
            "delta_p_S3_mean": float(np.mean(delta_p_s3[mask])),
            "delta_p_S3_median": float(np.median(delta_p_s3[mask])),
            "delta_q_mean": float(np.mean(delta_q[mask])),
            "delta_q_median": float(np.median(delta_q[mask])),
            "decision_state_changed_count": int(changed[mask].sum()),
            "decision_state_changed_rate": float(np.mean(changed[mask])),
        })

    return {
        "n_nospam_rows": len(original_logits),
        "swap_design": swap_meta,
        "unseen_replacement_category_rows": unseen_replacement_category_rows,
        "max_abs_diff_vs_saved_n07_logits": max_abs_diff_vs_saved_n07_logits,
        "p_S3": {
            "original_mean": float(np.mean(orig_p_s3)),
            "swapped_mean": float(np.mean(swap_p_s3)),
            "delta": _distribution_summary(delta_p_s3),
        },
        "q": {
            "original_mean": float(np.mean(orig_q)),
            "swapped_mean": float(np.mean(swap_q)),
            "delta": _distribution_summary(delta_q),
        },
        "other_class_mean_deltas": {
            "p_NO": float(np.mean(swap_probs[:, 0] - orig_probs[:, 0])),
            "p_S1": float(np.mean(swap_probs[:, 1] - orig_probs[:, 1])),
            "p_S2": float(np.mean(swap_probs[:, 2] - orig_probs[:, 2])),
        },
        "copy_containment": {
            "original_mean": float(np.mean(original_copy)),
            "swapped_mean": float(np.mean(swapped_copy)),
            "original_nonzero_share": float(np.mean(original_copy > 0.0)),
            "swapped_nonzero_share": float(np.mean(swapped_copy > 0.0)),
        },
        "decision_state_changed_count": int(changed.sum()),
        "decision_state_changed_rate": float(np.mean(changed)),
        "decision_state_transitions": state_transitions,
        "predicted_class_changed_count": int(np.sum(orig_cls != swap_cls)),
        "predicted_class_changed_rate": float(np.mean(orig_cls != swap_cls)),
        "predicted_class_transitions": class_transitions,
        "per_fold": per_fold,
        "calibration_applied": False,
        "diagnostic_only": True,
        "held_out_used": False,
    }


def _score_fp32(
    model: M5Model, examples: Sequence[NeuralExample], pad_token_id: int, batch_size: int, device: torch.device,
) -> NDArray[np.float32]:
    model.eval()
    loader = cast(DataLoader[dict[str, torch.Tensor]], DataLoader(
        _Examples(examples), batch_size=batch_size, shuffle=False,
        collate_fn=NeuralCollator(pad_token_id), num_workers=0,
    ))
    outputs: list[NDArray[np.float32]] = []
    with torch.inference_mode():
        for batch in loader:
            inputs = {key: value.to(device) for key, value in batch.items() if key != "labels"}
            outputs.append(model(**inputs).float().cpu().numpy())
    return np.concatenate(outputs).astype(np.float32) if outputs else np.empty((0, 4), dtype=np.float32)


def _reference_seed42_logits(
    directory: Path, folds: Sequence[dict[str, Any]], positions: dict[str, int], gold: NDArray[np.int64],
) -> NDArray[np.float32]:
    pooled: NDArray[np.float32] = np.full((len(gold), 4), np.nan, dtype=np.float32)
    for fold_item in folds:
        run_id = fold_item["run_id"]
        if verify_predictions(run_id, directory=directory / "predictions") != fold_item["prediction_hashes"]:
            raise ValueError(f"Reference predictions for {run_id} differ from their summary.")
        arrays = directory / "predictions" / run_id
        ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
        labels = np.load(arrays / "labels.npy", allow_pickle=False)
        indices = [positions[row] for row in ids]
        if not np.array_equal(labels, gold[indices]):
            raise ValueError(f"Reference labels for {run_id} differ from the frozen Train labels.")
        pooled[indices] = np.load(arrays / "logits.npy", allow_pickle=False)
    if not np.isfinite(pooled).all():
        raise ValueError("Reference seed-42 predictions must cover every Train row.")
    return pooled


def _m5_control_factory(
    spec: BackboneSpec, local_files_only: bool, count: int, mode: M5ContextMode,
) -> Callable[[], M5Model]:
    return lambda: M5Model(load_backbone(spec, local_files_only=local_files_only), count, context_mode=mode)


def _bootstrap_diff(
    gold: NDArray[np.int64], a: NDArray[np.int64], b: NDArray[np.int64],
    groups: Any, cfg: dict[str, Any],
) -> dict[str, Any]:
    result = paired_cluster_bootstrap(
        gold, a, b, groups, macro_f1, n=cfg["bootstrap_replicates"], seed=cfg["bootstrap_seed"],
    )
    return {name: value for name, value in asdict(result).items() if name != "replicates"}


def run_context_probe(
    config: Path,
    data: Path,
    output: Path,
    *,
    probe_only: bool = False,
    max_new_fits: int | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run or resume N16: Part A context-sensitivity probe and Part B three M5 controls."""
    cfg = load_probe_config(config)
    if max_new_fits is not None and (type(max_new_fits) is not int or max_new_fits < 1):
        raise ValueError("The per-session fit limit must be a positive integer.")
    references = verify_probe_references(config, cfg)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N16 output requires a new directory or an existing context-probe identity.")
    device = _require_cuda(cfg["device"])
    specs_path = _resource(config, cfg["backbones_config"])
    segmenter_path = _resource(config, cfg["segmenter_config"])
    spec = load_backbone_specs(specs_path)[cfg["backbone"]]
    frame = prepared_train(data, config_path=segmenter_path)
    if references["N06"]["train_rows"] != len(frame):
        raise ValueError("The N06 cache does not cover this Train population.")

    manifests = {
        name: load_manifest(name, directory=data / "manifests")
        for name in (cfg["probe_manifest"], cfg["control_manifest"])
    }
    partitions = {
        name: [_partition_ids(frame, manifest, {"manifest": name, "fold": fold}) for fold in range(3)]
        for name, manifest in manifests.items()
    }
    all_ids = frame["row_id"].tolist()
    positions = {row_id: index for index, row_id in enumerate(all_ids)}
    gold = frame["label"].to_numpy(dtype=np.int64)
    groups = frame["product_group"].to_numpy(dtype=object)
    category_of = dict(zip(all_ids, frame["product_category"], strict=True))
    light_of = dict(zip(all_ids, frame["light_text"], strict=True))
    swap_map, swap_meta = probe_swap_sources(frame, cfg["probe_swap_seed"])

    package = Path(__file__).resolve().parents[1]
    versions = {name: importlib.metadata.version(name) for name in (
        "torch", "transformers", "tokenizers", "numpy", "pandas", "scikit-learn",
        "safetensors", "huggingface_hub", "pyarrow",
    )}
    identity: dict[str, Any] = {
        "config": cfg,
        "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": asdict(spec),
        "backbone_config_sha256": sha256(specs_path.read_bytes()).hexdigest(),
        "segmenter_config_sha256": sha256(segmenter_path.read_bytes()).hexdigest(),
        "cache_sha256": sha256((data / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "source_files_sha256": {
            path.relative_to(package).as_posix(): sha256(path.read_bytes()).hexdigest()
            for path in sorted(package.rglob("*.py"))
        },
        "versions": versions,
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(device),
        "manifest_sha256": {name: FOLD_HASHES[name] for name in manifests},
        "dataset_hashes": {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}},
        "reference_summaries_sha256": {label: cfg[f"{prefix}_summary_sha256"] for prefix, label in _REFERENCES},
        "probe_swap": swap_meta,
    }
    identity_sha256 = sha256(json_bytes(identity)).hexdigest()
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config.read_bytes())
    for path in sorted(package.rglob("*.py")):
        write_matching(output / "source" / path.relative_to(package), path.read_bytes())

    state: dict[str, Any] = {"new_fits": 0, "jobs": []}

    def encoded() -> tuple[TokenizerAdapter, dict[str, NeuralExample], dict[str, NDArray[np.float32]], dict[str, Any]]:
        if "examples" not in state:
            tokenizer, tokenizer_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
            adapter = TokenizerAdapter(tokenizer, cfg["backbone"])
            caches, cache_meta = _description_cache(
                frame, data, _resource(config, cfg["description_cache_dir"]), adapter, spec, cfg,
                segmenter_path, device,
            )
            original, review_meta = _review_examples(frame, adapter, spec, {}, caches)
            write_matching(output / "tokenizers" / f"{cfg['backbone']}.json", json_bytes({
                "files_sha256": tokenizer_hashes,
                "review_encoding": review_meta,
                "description_cache": {
                    k: v for k, v in cache_meta.items() if k not in {"setup_seconds", "temporary_for_timing"}
                },
            }))
            state.update(adapter=adapter, examples=original, caches=caches, review_meta=review_meta)
        return state["adapter"], state["examples"], state["caches"], state["review_meta"]

    # Part A: Context-sensitivity probe (ML_SPEC 17.5)
    probe_run_id = f"N16.probe.M5.{cfg['backbone']}.{cfg['probe_manifest']}.seed{cfg['probe_seed']}"
    probe_result_path = output / "probe" / "result.json"
    _recover_result(probe_result_path)
    if probe_result_path.exists():
        probe_saved = _read_verified(probe_result_path)
        if verify_predictions(probe_run_id, directory=output / "predictions") != probe_saved["prediction_hashes"]:
            raise ValueError("N16 probe predictions differ from the completed probe summary.")
    else:
        probe_start = perf_counter()
        adapter, examples, caches, _ = encoded()
        n07_dir = _resource(config, cfg["context_cv_dir"])
        n07 = references["N07"]
        gcv_folds = n07["gcv3_product"][str(cfg["probe_seed"])]["folds"]
        kept = n07["kept_fold_models"]

        probe_row_ids: list[str] = []
        probe_folds: list[int] = []
        orig_chunks: list[NDArray[np.float32]] = []
        swap_chunks: list[NDArray[np.float32]] = []
        orig_copy_list: list[float] = []
        swap_copy_list: list[float] = []
        unseen_cats = 0
        max_abs_diff = 0.0

        for fold, (fit_ids, _, score_ids) in enumerate(partitions[cfg["probe_manifest"]]):
            fold_item = gcv_folds[fold]
            if fold_item["fold"] != fold:
                raise ValueError("N07 gcv3_product folds are out of order.")
            vocabulary = _fold_vocabulary(fit_ids, category_of)
            if len(vocabulary) != fold_item["category_vocabulary_size"]:
                raise ValueError("Reconstructed fold category vocabulary differs from N07.")
            ckpt_path = n07_dir / kept[fold_item["run_id"]]["path"]
            model = M5Model(load_backbone(spec, local_files_only=cfg["local_files_only"]), len(vocabulary))
            model.load_state_dict(load_file(str(ckpt_path), device="cpu"))
            model.to(device)

            nospam_ids = [row_id for row_id in score_ids if int(gold[positions[row_id]]) == 0]
            orig_items = [
                replace(_with_category(examples[row_id], vocabulary, category_of[row_id]), label=None)
                for row_id in nospam_ids
            ]
            swap_items = []
            for row_id in nospam_ids:
                swap = swap_map[row_id]
                cat_id = vocabulary.get(swap["product_category"], 0)
                if cat_id == 0:
                    unseen_cats += 1
                recomputed_copy = copy_containment(light_of[row_id], swap["description_light"])
                swap_items.append(replace(
                    examples[row_id],
                    label=None,
                    description_embeddings=caches[swap["source_row_id"]],
                    category_id=cat_id,
                    copy_containment=recomputed_copy,
                ))
                orig_copy_list.append(float(examples[row_id].copy_containment))
                swap_copy_list.append(float(recomputed_copy))

            orig_logits = _score_fp32(model, orig_items, adapter.pad_token_id, cfg["batch_size"], device)
            swap_logits = _score_fp32(model, swap_items, adapter.pad_token_id, cfg["batch_size"], device)

            # Cross-check fp32 original logits against saved N07 fold predictions.
            if verify_predictions(fold_item["run_id"], directory=n07_dir / "predictions") != fold_item["prediction_hashes"]:
                raise ValueError("N07 gcv3_product fold predictions differ from their summary.")
            saved_arrays = n07_dir / "predictions" / fold_item["run_id"]
            saved_ids = np.load(saved_arrays / "row_ids.npy", allow_pickle=False).tolist()
            saved_logits = np.load(saved_arrays / "logits.npy", allow_pickle=False)
            saved_pos = {row_id: idx for idx, row_id in enumerate(saved_ids)}
            n07_nospam_logits = saved_logits[[saved_pos[row_id] for row_id in nospam_ids]]
            fold_diff = float(np.max(np.abs(orig_logits - n07_nospam_logits)))
            max_abs_diff = max(max_abs_diff, fold_diff)

            probe_row_ids.extend(nospam_ids)
            probe_folds.extend([fold] * len(nospam_ids))
            orig_chunks.append(orig_logits)
            swap_chunks.append(swap_logits)
            del model
            if device.type == "cuda":
                torch.cuda.empty_cache()

        all_orig = np.concatenate(orig_chunks).astype(np.float32)
        all_swap = np.concatenate(swap_chunks).astype(np.float32)
        folds_arr = np.asarray(probe_folds, dtype=np.int64)
        orig_copy_arr = np.asarray(orig_copy_list, dtype=np.float32)
        swap_copy_arr = np.asarray(swap_copy_list, dtype=np.float32)
        probe_hashes = save_predictions(
            probe_run_id,
            directory=output / "predictions",
            row_ids=np.asarray(probe_row_ids),
            folds=folds_arr,
            original_logits=all_orig,
            swapped_logits=all_swap,
            original_copy=orig_copy_arr,
            swapped_copy=swap_copy_arr,
        )
        probe_metrics = summarize_probe(
            all_orig, all_swap, folds_arr, orig_copy_arr, swap_copy_arr,
            unseen_replacement_category_rows=unseen_cats,
            max_abs_diff_vs_saved_n07_logits=max_abs_diff,
            swap_meta=swap_meta,
        )
        probe_saved = {
            "run_id": probe_run_id,
            "task": "N16",
            "model": "M5",
            "manifest": cfg["probe_manifest"],
            "seed": cfg["probe_seed"],
            "metrics": probe_metrics,
            "runtime_seconds": perf_counter() - probe_start,
            "prediction_hashes": probe_hashes,
            "code_identity": code_identity(),
        }
        _write_result(probe_result_path, probe_saved)
        if progress is not None:
            progress({
                "run_id": probe_run_id,
                "status": "verified",
                "delta_p_S3_mean": probe_metrics["p_S3"]["delta"]["mean"],
                "delta_q_mean": probe_metrics["q"]["delta"]["mean"],
                "decision_state_changed_rate": probe_metrics["decision_state_changed_rate"],
            })

    if probe_only:
        return {
            "version": "context_probe_v1",
            "status": "probe_only",
            "task": "N16",
            "probe": probe_saved,
            "controls_completed": 0,
            "held_out_used": False,
        }

    # Part B: Three remaining M5 controls on cv3_row, seed 42 (9 fits)
    control_outputs: dict[str, Any] = {}
    control_logits: dict[str, NDArray[np.float32]] = {}
    try:
        for control in _CONTROLS:
            model_name = f"M5_{control}"
            pooled: NDArray[np.float32] = np.empty((len(frame), 4), dtype=np.float32)
            seen: set[str] = set()
            fold_results: list[dict[str, Any]] = []
            for fold, (fit_ids, stop_ids, score_ids) in enumerate(partitions[cfg["control_manifest"]]):
                run_id = (
                    f"N16.{model_name}.{cfg['backbone']}.{cfg['control_manifest']}"
                    f".lr{cfg['learning_rate']:.0e}.seed{cfg['control_seed']}.fold{fold}"
                )
                job = output / "jobs" / run_id
                completed = job / "result.json"
                _recover_result(completed)
                indices = [positions[row] for row in score_ids]
                if completed.exists():
                    saved = _read_verified(completed)
                    if verify_predictions(run_id, directory=output / "predictions") != saved["prediction_hashes"]:
                        raise ValueError(f"N16 predictions for {run_id} differ from the completed fold.")
                else:
                    if max_new_fits is not None and state["new_fits"] >= max_new_fits:
                        raise _SessionLimit
                    adapter, examples, _, review_meta = encoded()
                    vocabulary = _fold_vocabulary(fit_ids, category_of)
                    fit = [_with_category(examples[row], vocabulary, category_of[row]) for row in fit_ids]
                    stop = [_with_category(examples[row], vocabulary, category_of[row]) for row in stop_ids]
                    score = [
                        replace(_with_category(examples[row], vocabulary, category_of[row]), label=None)
                        for row in score_ids
                    ]
                    train_cfg = NeuralTrainConfig(
                        model_factory=_m5_control_factory(spec, cfg["local_files_only"], len(vocabulary), control),
                        checkpoint_dir=job / "checkpoints",
                        learning_rate=cfg["learning_rate"],
                        pad_token_id=adapter.pad_token_id,
                        model_identity=f"{identity_sha256}:{model_name}:{control}:{cfg['backbone']}:{cfg['control_manifest']}",
                        seed=cfg["control_seed"],
                        max_epochs=cfg["max_epochs"],
                        batch_size=cfg["batch_size"],
                        gradient_accumulation_steps=cfg["gradient_accumulation_steps"],
                        loss_id=cfg["loss"],
                        device=str(device),
                        checkpoint_retention="latest_best",
                    )
                    result = train_fold(train_cfg, fit, stop, score)
                    if list(result.score_row_ids) != score_ids:
                        raise ValueError("N16 trainer changed scoring row order.")
                    hashes = save_predictions(
                        run_id, directory=output / "predictions",
                        row_ids=np.asarray(score_ids), logits=result.score_logits, labels=gold[indices],
                    )
                    saved = {
                        "run_id": run_id,
                        "task": "N16",
                        "model": model_name,
                        "context_mode": control,
                        "manifest": cfg["control_manifest"],
                        "learning_rate": cfg["learning_rate"],
                        "seed": cfg["control_seed"],
                        "fold": fold,
                        "fit_rows": len(fit),
                        "stop_rows": len(stop),
                        "score_rows": len(score),
                        "category_vocabulary_size": len(vocabulary),
                        "metrics": _report(gold[indices], result.score_logits),
                        "best_epoch": result.best_epoch,
                        "epochs_run": result.epochs_run,
                        "best_stop_nll": result.best_stop_nll,
                        "history": [asdict(item) for item in result.history],
                        "runtime_seconds": result.runtime_seconds,
                        "prediction_hashes": hashes,
                        "best_checkpoint_sha256": sha256(
                            (job / "checkpoints/best.safetensors").read_bytes()
                        ).hexdigest(),
                        "review_encoding": review_meta,
                        "code_identity": code_identity(),
                        "checkpoint_policy": "retired_after_verified_fold_logits",
                    }
                    _write_result(completed, saved)
                    state["new_fits"] += 1
                arrays = output / "predictions" / run_id
                ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
                labels = np.load(arrays / "labels.npy", allow_pickle=False)
                logits = np.load(arrays / "logits.npy", allow_pickle=False)
                if ids != score_ids or seen.intersection(ids) or not np.array_equal(labels, gold[indices]):
                    raise ValueError(f"N16 scoring rows/labels for {run_id} do not match the frozen fold.")
                if _report(labels, logits) != saved["metrics"]:
                    raise ValueError(f"N16 fold metrics for {run_id} do not match private predictions.")
                _remove_completed_checkpoints(job, saved, keep_best=False)
                pooled[indices] = logits
                seen.update(ids)
                fold_results.append(saved)
                state["jobs"].append(run_id)
                append_run(RunRecord(
                    run_id=run_id,
                    model_id=model_name,
                    manifest=cfg["control_manifest"],
                    manifest_sha256=FOLD_HASHES[cfg["control_manifest"]],
                    fold=fold,
                    seed=cfg["control_seed"],
                    dataset_hashes=identity["dataset_hashes"],
                    config={
                        "backbone": cfg["backbone"],
                        "learning_rate": cfg["learning_rate"],
                        "loss_id": cfg["loss"],
                        "context_mode": control,
                        "identity_sha256": identity_sha256,
                    },
                    metrics=saved["metrics"],
                    runtime_seconds=saved["runtime_seconds"],
                    backbone_revision=spec.revision,
                    device=str(device),
                    library_versions=versions,
                    **saved["code_identity"],
                ), output / "runs.json")
                if progress is not None:
                    progress({"run_id": run_id, "status": "verified", "new_fits_this_session": state["new_fits"],
                              "fold_macro_f1": saved["metrics"]["macro_f1"]})
            if seen != set(all_ids):
                raise ValueError(f"N16 pooled OOF for {model_name} must cover every Train row exactly once.")
            control_logits[control] = pooled
            control_outputs[control] = {
                "model": model_name,
                "context_mode": control,
                "seed": cfg["control_seed"],
                "learning_rate": cfg["learning_rate"],
                "pooled": _report(gold, pooled),
                "folds": fold_results,
            }
    except _SessionLimit:
        return {
            "status": "pending",
            "reason": "SESSION_FIT_LIMIT",
            "probe_completed": True,
            "verified_jobs_this_session": len(set(state["jobs"])),
            "new_fits_this_session": state["new_fits"],
            "held_out_used": False,
        }

    # Paired bootstrap against N07 M5 (seed 42 cv3_row) and N03 M4 (seed 42 cv3_row)
    seed_key = str(cfg["control_seed"])
    m4_logits = _reference_seed42_logits(
        _resource(config, cfg["row_reference_dir"]),
        references["N03"]["finalist_seeds"][seed_key]["folds"],
        positions, gold,
    )
    m5_logits = _reference_seed42_logits(
        _resource(config, cfg["context_cv_dir"]),
        references["N07"]["cv3_row"][seed_key]["folds"],
        positions, gold,
    )
    m4_preds = cast(NDArray[np.int64], m4_logits.argmax(axis=1))
    m5_preds = cast(NDArray[np.int64], m5_logits.argmax(axis=1))
    bootstrap_comparisons: dict[str, Any] = {}
    for control in _CONTROLS:
        ctrl_preds = cast(NDArray[np.int64], control_logits[control].argmax(axis=1))
        bootstrap_comparisons[control] = {
            "control_minus_m5_full": _bootstrap_diff(gold, ctrl_preds, m5_preds, groups, cfg),
            "control_minus_m4": _bootstrap_diff(gold, ctrl_preds, m4_preds, groups, cfg),
        }

    total_control_runtime = sum(
        float(fold["runtime_seconds"])
        for item in control_outputs.values()
        for fold in item["folds"]
    )
    summary: dict[str, Any] = {
        "version": "context_probe_v1",
        "status": "complete",
        "task": "N16",
        "backbone": cfg["backbone"],
        "backbone_revision": spec.revision,
        "loss": cfg["loss"],
        "learning_rate": cfg["learning_rate"],
        "probe": probe_saved,
        "controls": control_outputs,
        "references_cv3_row_seed42": {
            "M4": _report(gold, m4_logits),
            "M5_full": _report(gold, m5_logits),
        },
        "control_bootstrap": {
            "manifest": cfg["control_manifest"],
            "seed": cfg["control_seed"],
            "clusters": "product groups (D-23)",
            "replicates": cfg["bootstrap_replicates"],
            "bootstrap_seed": cfg["bootstrap_seed"],
            "comparisons": bootstrap_comparisons,
        },
        "total_control_fits": len(set(state["jobs"])),
        "runtime_seconds_probe": float(probe_saved["runtime_seconds"]),
        "runtime_seconds_controls": total_control_runtime,
        "runtime_seconds_total": float(probe_saved["runtime_seconds"]) + total_control_runtime,
        "device": str(device),
        "gpu_name": identity["gpu_name"],
        "versions": versions,
        "identity_sha256": identity_sha256,
        "held_out_used": False,
        "selection_performed": False,
        "interpretation": (
            "Extension-tier Train diagnostics (ML_SPEC 7.5 and 17.5); exploratory only, "
            "no model selection, no Dev/Test claim"
        ),
    }
    _write_result(output / "summary.json", summary)
    return summary
