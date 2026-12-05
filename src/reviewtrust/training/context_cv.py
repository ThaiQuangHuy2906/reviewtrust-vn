"""N07 and N08: M5 (ContextTrust) on ``B*`` and its shuffled-description control.

Registered sequence (ML_SPEC 7.1, 7.3, 7.5, 7.6, 12.1):

1. Learning-rate screen of M5 on ``cv3_row`` with seed 42 over ``{1e-5, 2e-5, 3e-5}``;
   the edge rule adds one rate when the best rate is at an edge. Highest pooled
   macro-F1 wins; a tie selects the smaller rate.
2. Seeds 13 and 2026 on ``cv3_row`` at the selected rate.
3. Seeds 42, 13 and 2026 on ``gcv3_product``; the seed-42 fold models are kept (ML_SPEC 17.2).
4. N08: the shuffled-description control with seeds 13 and 2026 on ``cv3_row``.
5. RQ1 analysis: paired product-cluster bootstrap on predictions averaged over
   seeds 13 and 2026 (M5 - M4 in each regime, the gain difference, and
   M5 - M5 shuffled). M4 predictions come from N03/N05 and are verified by hash.

Every check of the earlier summaries runs before corpus access. The summary has
aggregates only. N10 makes the promotion decision; this module selects only the
M5 learning rate.
"""

import importlib.metadata
import re
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, replace
from decimal import ROUND_HALF_UP, Decimal
from hashlib import sha256
from pathlib import Path
from statistics import median
from typing import Any, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray

from reviewtrust.data.context_audit import pinned_tokenizer
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.evaluation.metrics import macro_f1
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone, load_backbone_specs
from reviewtrust.models.neural import M5Model
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.training.classical import prepared_train
from reviewtrust.training.description_cache import CACHE_MANIFEST
from reviewtrust.training.group_cv import _verified_summary, regime_table
from reviewtrust.training.neural import NeuralExample, NeuralTrainConfig, train_fold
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

_FIELDS = {
    "version", "backbone", "loss", "rate_grid", "edge_rates", "screen_seed", "finalist_seeds", "group_seeds",
    "kept_weights_seed", "shuffle_seed", "bootstrap_replicates", "bootstrap_seed",
    "row_reference_dir", "row_reference_summary_sha256", "loss_study_dir", "loss_study_summary_sha256",
    "group_reference_dir", "group_reference_summary_sha256", "description_cache_dir",
    "description_cache_summary_sha256", "max_epochs", "batch_size", "gradient_accumulation_steps", "device",
    "backbones_config", "segmenter_config", "local_files_only",
}
# ML_SPEC 7.1 (grid, edge rule, seeds), 7.6 (shuffle seed), 12.1 (bootstrap); D-101/D-103 (B*, L0).
_EXPECTED: dict[str, Any] = {
    "version": "neural_context_v1", "backbone": "phobert", "loss": "L0", "rate_grid": [1e-5, 2e-5, 3e-5],
    "edge_rates": {"low": 5e-6, "high": 5e-5}, "screen_seed": 42, "finalist_seeds": [13, 2026],
    "group_seeds": [42, 13, 2026], "kept_weights_seed": 42, "shuffle_seed": 42,
    "bootstrap_replicates": 2000, "bootstrap_seed": 2026, "max_epochs": 10,
}
_REFERENCES = (
    ("row_reference", "N03"), ("loss_study", "N04"), ("group_reference", "N05"), ("description_cache", "N06"),
)


class _SessionLimit(Exception):
    pass


def load_context_config(path: Path) -> dict[str, Any]:
    """Accept only the registered N07/N08 recipe."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _FIELDS:
        raise ValueError("Expected the complete neural_context_v1 config.")
    if any(cfg[name] != value for name, value in _EXPECTED.items()):
        raise ValueError("N07/N08 recipe differs from ML_SPEC 7.1, 7.6 and 12.1.")
    if any(type(rate) is not float for rate in cfg["rate_grid"]) or any(
        type(rate) is not float for rate in cfg["edge_rates"].values()
    ):
        raise ValueError("N07 learning rates must be floats.")
    if type(cfg["local_files_only"]) is not bool or any(type(cfg[name]) is not int for name in (
        "batch_size", "gradient_accumulation_steps", "max_epochs",
    )):
        raise ValueError("N07 flags and batch counts must have registered types.")
    if cfg["batch_size"] < 1 or cfg["gradient_accumulation_steps"] < 1 or (
        cfg["batch_size"] * cfg["gradient_accumulation_steps"] != 16
    ):
        raise ValueError("N07 requires effective batch 16.")
    for prefix, _ in _REFERENCES:
        digest, directory = cfg[f"{prefix}_summary_sha256"], cfg[f"{prefix}_dir"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("N07 requires the SHA-256 of the N03, N04, N05 and N06 summaries.")
        if not isinstance(directory, str) or not directory.strip():
            raise ValueError("N07 requires explicit reference directories.")
    for name in ("device", "backbones_config", "segmenter_config"):
        if not isinstance(cfg[name], str) or not cfg[name].strip():
            raise ValueError("N07 requires explicit device and resource paths.")
    if torch.device(cfg["device"]).type != "cuda":
        raise ValueError("N07 corpus fitting requires CUDA.")
    return cast(dict[str, Any], cfg)


def context_plan(config: Path) -> dict[str, Any]:
    """Describe the finite N07/N08 budget without loading data, tokenizers or models."""
    cfg = load_context_config(config)
    base = 3 * (len(cfg["rate_grid"]) + len(cfg["finalist_seeds"]) + len(cfg["group_seeds"]))
    shuffled = 3 * len(cfg["finalist_seeds"])
    return {
        "version": "neural_context_plan_v1", "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "model": "M5", "backbone": cfg["backbone"], "loss": cfg["loss"], "rate_grid": cfg["rate_grid"],
        "n07_fits": base, "n08_fits": shuffled, "edge_rule_fits_if_needed": 3,
        "maximum_total_fits": base + shuffled + 3, "fits_started": 0, "held_out_used": False,
    }


def verify_references(config: Path, cfg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Check the N03-N06 summaries before corpus access and return them."""
    loaded = {
        label: _verified_summary(_resource(config, cfg[f"{prefix}_dir"]), cfg[f"{prefix}_summary_sha256"], label)
        for prefix, label in _REFERENCES
    }
    n03, n04, n05, n06 = (loaded[label] for _, label in _REFERENCES)
    rate = 2e-5
    if (n03.get("status"), n03.get("selection_performed"), n03.get("held_out_used"), n03.get("manifest"),
        n03.get("B_star"), n03.get("learning_rate"), n03.get("loss")) != (
        "complete", True, False, "cv3_row", cfg["backbone"], rate, "L0"
    ) or set(n03.get("finalist_seeds", {})) != {"13", "42", "2026"}:
        raise ValueError("The N03 summary does not describe the registered M4 row reference.")
    if (n04.get("status"), n04.get("selected_loss")) != ("complete", cfg["loss"]):
        raise ValueError("The N04 summary does not select the registered loss.")
    if (n05.get("status"), n05.get("task"), n05.get("manifest"), n05.get("loss")) != (
        "complete", "N05", "gcv3_product", cfg["loss"]
    ) or set(n05.get("seeds", {})) != {"13", "42", "2026"}:
        raise ValueError("The N05 summary does not describe the registered M4 group reference.")
    if (n06.get("status"), n06.get("task"), n06.get("backbone"), n06.get("m4_e_required")) != (
        "complete", "N06", cfg["backbone"], False
    ) or n06.get("context_eligible_rows") != n06.get("train_rows"):
        raise ValueError("The N06 summary does not describe a complete B* cache with E(x) on every row.")
    manifest = _resource(config, cfg["description_cache_dir"]) / CACHE_MANIFEST
    if not manifest.is_file() or sha256(manifest.read_bytes()).hexdigest() != n06["cache_manifest_sha256"]:
        raise ValueError("The N06 description cache differs from its summary.")
    return loaded


def choose_rate(scores: dict[float, float]) -> float:
    """Highest pooled macro-F1; a tie selects the smaller rate (ML_SPEC 7.3 step 2)."""
    best = max(Decimal(str(value)) for value in scores.values())
    return min(rate for rate, value in scores.items() if Decimal(str(value)) == best)


def final_epochs(best_epochs: list[int]) -> int:
    """Median best epoch, rounded half up, kept in [1, 10] (ML_SPEC 7.3 step 5)."""
    if len(best_epochs) != 9:
        raise ValueError("final_epochs uses the three seeds x three cv3_row folds.")
    value = int(Decimal(str(median(best_epochs))).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return min(10, max(1, value))


def _normalized(text: str) -> str:
    # The normalization of data.groups.product_groups (D-23).
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def shuffled_sources(frame: Any, seed: int) -> tuple[dict[str, str], dict[str, Any]]:
    """Map each Train row to the row whose description it receives (ML_SPEC 7.6).

    The canonical description of a group is its most frequent normalized
    description (ties: first row in file order); its representative row is the
    first row with that description. A group belongs to its most frequent
    category (ties: first row in file order). Groups are sorted by label inside
    their category, permuted with one generator over the sorted categories and
    shifted cyclically by one. In a category with a single group, each row keeps
    its own description.
    """
    rows = list(frame.itertuples(index=False))
    members: dict[str, list[Any]] = {}
    for row in rows:
        members.setdefault(row.product_group, []).append(row)
    representative: dict[str, str] = {}
    category: dict[str, str] = {}
    multi_category = 0
    for group, items in members.items():
        representative[group] = _most_frequent([(_normalized(row.product_description), row.row_id) for row in items])
        names = [(str(row.product_category), str(row.product_category)) for row in items]
        category[group] = _most_frequent(names)
        multi_category += int(len({name for name, _ in names}) > 1)
    by_category: dict[str, list[str]] = {}
    for group, name in category.items():
        by_category.setdefault(name, []).append(group)
    generator = np.random.default_rng(seed)
    receives: dict[str, str | None] = {}
    single = 0
    for name in sorted(by_category):
        groups = sorted(by_category[name])
        if len(groups) == 1:
            single += 1
            receives[groups[0]] = None
            continue
        order = [groups[int(index)] for index in generator.permutation(len(groups))]
        for index, group in enumerate(order):
            receives[group] = representative[order[(index + 1) % len(order)]]
    mapping = {row.row_id: receives[row.product_group] or row.row_id for row in rows}
    moved = sum(1 for row in rows if receives[row.product_group] is not None)
    outside = sum(1 for row in rows if receives[row.product_group] is not None
                  and str(row.product_category) != category[row.product_group])
    return mapping, {
        "groups": len(members), "categories": len(by_category), "single_group_categories": single,
        "multi_category_groups": multi_category, "rows_with_other_group_description": moved,
        "rows_keeping_own_description": len(rows) - moved,
        "moved_rows_outside_own_category": outside,
    }


def _most_frequent(items: list[tuple[str, str]]) -> str:
    """Value attached to the most frequent key; ties go to the key seen first."""
    counts: dict[str, int] = {}
    first: dict[str, str] = {}
    for key, value in items:
        counts[key] = counts.get(key, 0) + 1
        first.setdefault(key, value)
    order = {key: index for index, key in enumerate(first)}
    return first[max(counts, key=lambda key: (counts[key], -order[key]))]


def _fold_vocabulary(fit_ids: list[str], categories: dict[str, Any]) -> dict[str, int]:
    """Category vocabulary of the inner fitting rows; index 0 is unknown (ML_SPEC 4.3, 5.3)."""
    fitted = sorted({str(categories[row]) for row in fit_ids
                     if isinstance(categories[row], str) and categories[row].strip()})
    return {name: index + 1 for index, name in enumerate(fitted)}


def _m5_factory(spec: BackboneSpec, local_files_only: bool, count: int) -> Callable[[], M5Model]:
    """Build M5 on a fresh pretrained ``B*`` review encoder for each fit (ML_SPEC 6.3)."""
    return lambda: M5Model(load_backbone(spec, local_files_only=local_files_only), count)


def _with_category(item: NeuralExample, vocabulary: dict[str, int], category: Any) -> NeuralExample:
    return replace(item, category_id=vocabulary.get(str(category), 0))


def _softmax(logits: NDArray[np.float32]) -> NDArray[np.float64]:
    shifted = logits.astype(np.float64) - logits.max(axis=1, keepdims=True)
    values = np.exp(shifted)
    return cast(NDArray[np.float64], values / values.sum(axis=1, keepdims=True))


def _bootstrap(gold: Any, a: Any, b: Any, clusters: Any, cfg: dict[str, Any],
               metric: Callable[[Any, Any], float] = macro_f1) -> dict[str, Any]:
    result = paired_cluster_bootstrap(gold, a, b, clusters, metric, n=cfg["bootstrap_replicates"],
                                      seed=cfg["bootstrap_seed"])
    return {name: value for name, value in asdict(result).items() if name != "replicates"}


def _gain(labels: Any, predicted: Any) -> float:
    return macro_f1(labels, predicted[:, 0]) - macro_f1(labels, predicted[:, 1])


def run_context_cv(
    config: Path, data: Path, output: Path, *, max_new_fits: int | None = None,
    progress: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run/resume N07 and N08; an unfinished run exports no selection or analysis."""
    cfg = load_context_config(config)
    if max_new_fits is not None and (type(max_new_fits) is not int or max_new_fits < 1):
        raise ValueError("The per-session fit limit must be a positive integer.")
    references = verify_references(config, cfg)
    if output.is_symlink() or (output.exists() and (
        not output.is_dir() or (any(output.iterdir()) and not (output / "identity.json").is_file())
    )):
        raise ValueError("N07 output requires a new directory or an existing context-CV identity.")
    device = _require_cuda(cfg["device"])
    specs_path = _resource(config, cfg["backbones_config"])
    segmenter_path = _resource(config, cfg["segmenter_config"])
    spec = load_backbone_specs(specs_path)[cfg["backbone"]]
    frame = prepared_train(data, config_path=segmenter_path)
    if references["N06"]["train_rows"] != len(frame):
        raise ValueError("The N06 eligibility count does not cover this Train population.")
    manifests = {name: load_manifest(name, directory=data / "manifests") for name in ("cv3_row", "gcv3_product")}
    partitions = {
        name: [_partition_ids(frame, manifest, {"manifest": name, "fold": fold}) for fold in range(3)]
        for name, manifest in manifests.items()
    }
    all_ids = frame["row_id"].tolist()
    positions = {row_id: index for index, row_id in enumerate(all_ids)}
    gold = frame["label"].to_numpy(dtype=np.int64)
    groups = frame["product_group"].to_numpy(dtype=object)
    category_of = dict(zip(all_ids, frame["product_category"], strict=True))
    shuffle_map, shuffle_meta = shuffled_sources(frame, cfg["shuffle_seed"])

    package = Path(__file__).resolve().parents[1]
    versions = {name: importlib.metadata.version(name) for name in (
        "torch", "transformers", "tokenizers", "sentencepiece", "numpy", "pandas",
        "scikit-learn", "safetensors", "huggingface_hub", "pyarrow",
    )}
    identity: dict[str, Any] = {
        "config": cfg, "config_sha256": sha256(config.read_bytes()).hexdigest(),
        "backbone": asdict(spec), "backbone_config_sha256": sha256(specs_path.read_bytes()).hexdigest(),
        "segmenter_config_sha256": sha256(segmenter_path.read_bytes()).hexdigest(),
        "cache_sha256": sha256((data / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "source_files_sha256": {path.relative_to(package).as_posix(): sha256(path.read_bytes()).hexdigest()
                                for path in sorted(package.rglob("*.py"))},
        "versions": versions, "device": str(device), "gpu_name": torch.cuda.get_device_name(device),
        "manifest_sha256": {name: FOLD_HASHES[name] for name in manifests},
        "dataset_hashes": {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}},
        "reference_summaries_sha256": {label: cfg[f"{prefix}_summary_sha256"] for prefix, label in _REFERENCES},
        "shuffle": shuffle_meta,
    }
    identity_sha256 = sha256(json_bytes(identity)).hexdigest()
    write_matching(output / "identity.json", json_bytes(identity))
    write_matching(output / "config.yaml", config.read_bytes())
    for path in sorted(package.rglob("*.py")):
        write_matching(output / "source" / path.relative_to(package), path.read_bytes())

    state: dict[str, Any] = {"new_fits": 0, "jobs": []}

    def encoded() -> tuple[TokenizerAdapter, dict[str, dict[str, NeuralExample]], dict[str, Any]]:
        if "examples" not in state:
            tokenizer, tokenizer_hashes = pinned_tokenizer(spec, local_files_only=cfg["local_files_only"])
            adapter = TokenizerAdapter(tokenizer, cfg["backbone"])
            caches, cache_meta = _description_cache(
                frame, data, _resource(config, cfg["description_cache_dir"]), adapter, spec, cfg,
                segmenter_path, device,
            )
            original, review_meta = _review_examples(frame, adapter, spec, {}, caches)
            light = dict(zip(all_ids, frame["light_text"], strict=True))
            description = dict(zip(all_ids, frame["description_light"], strict=True))
            shuffled = {
                row: replace(item, description_embeddings=caches[shuffle_map[row]],
                             copy_containment=copy_containment(light[row], description[shuffle_map[row]]))
                for row, item in original.items()
            }
            write_matching(output / "tokenizers" / f"{cfg['backbone']}.json", json_bytes({
                "files_sha256": tokenizer_hashes, "review_encoding": review_meta,
                "description_cache": {k: v for k, v in cache_meta.items()
                                      if k not in {"setup_seconds", "temporary_for_timing"}},
            }))
            state.update(adapter=adapter, examples={"original": original, "shuffled": shuffled},
                         review_meta=review_meta)
        return state["adapter"], state["examples"], state["review_meta"]

    def evaluate(task: str, manifest: str, rate: float, seed: int, mode: str, keep: bool) -> dict[str, Any]:
        pooled: NDArray[np.float32] = np.empty((len(frame), 4), dtype=np.float32)
        seen: set[str] = set()
        fold_results = []
        model_name = "M5" if mode == "original" else "M5shuf"
        for fold, (fit_ids, stop_ids, score_ids) in enumerate(partitions[manifest]):
            run_id = f"{task}.{model_name}.{cfg['backbone']}.{manifest}.lr{rate:.0e}.seed{seed}.fold{fold}"
            job = output / "jobs" / run_id
            completed = job / "result.json"
            _recover_result(completed)
            indices = [positions[row] for row in score_ids]
            if completed.exists():
                saved = _read_verified(completed)
                if verify_predictions(run_id, directory=output / "predictions") != saved["prediction_hashes"]:
                    raise ValueError("N07 predictions differ from the completed fold.")
            else:
                if max_new_fits is not None and state["new_fits"] >= max_new_fits:
                    raise _SessionLimit
                adapter, examples, review_meta = encoded()
                vocabulary = _fold_vocabulary(fit_ids, category_of)
                source = examples[mode]
                fit = [_with_category(source[row], vocabulary, category_of[row]) for row in fit_ids]
                stop = [_with_category(source[row], vocabulary, category_of[row]) for row in stop_ids]
                score = [replace(_with_category(source[row], vocabulary, category_of[row]), label=None)
                         for row in score_ids]
                train_cfg = NeuralTrainConfig(
                    model_factory=_m5_factory(spec, cfg["local_files_only"], len(vocabulary)),
                    checkpoint_dir=job / "checkpoints", learning_rate=rate, pad_token_id=adapter.pad_token_id,
                    model_identity=f"{identity_sha256}:{model_name}:{cfg['backbone']}:{manifest}",
                    seed=seed, max_epochs=cfg["max_epochs"], batch_size=cfg["batch_size"],
                    gradient_accumulation_steps=cfg["gradient_accumulation_steps"], loss_id=cfg["loss"],
                    device=str(device), checkpoint_retention="latest_best",
                )
                result = train_fold(train_cfg, fit, stop, score)
                if list(result.score_row_ids) != score_ids:
                    raise ValueError("N07 trainer changed scoring row order.")
                hashes = save_predictions(run_id, directory=output / "predictions", row_ids=np.asarray(score_ids),
                                          logits=result.score_logits, labels=gold[indices])
                saved = {
                    "run_id": run_id, "task": task, "model": model_name, "manifest": manifest,
                    "learning_rate": rate, "seed": seed, "fold": fold, "fit_rows": len(fit),
                    "stop_rows": len(stop), "score_rows": len(score), "category_vocabulary_size": len(vocabulary),
                    "metrics": _report(gold[indices], result.score_logits), "best_epoch": result.best_epoch,
                    "epochs_run": result.epochs_run, "best_stop_nll": result.best_stop_nll,
                    "history": [asdict(item) for item in result.history],
                    "runtime_seconds": result.runtime_seconds, "prediction_hashes": hashes,
                    "best_checkpoint_sha256": sha256((job / "checkpoints/best.safetensors").read_bytes()).hexdigest(),
                    "review_encoding": review_meta, "code_identity": code_identity(),
                    "checkpoint_policy": "kept_best_for_N17" if keep else "retired_after_verified_fold_logits",
                }
                _write_result(completed, saved)
                state["new_fits"] += 1
            arrays = output / "predictions" / run_id
            ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
            labels = np.load(arrays / "labels.npy", allow_pickle=False)
            logits = np.load(arrays / "logits.npy", allow_pickle=False)
            if ids != score_ids or seen.intersection(ids) or not np.array_equal(labels, gold[indices]):
                raise ValueError("N07 scoring rows/labels do not match the frozen fold.")
            if _report(labels, logits) != saved["metrics"]:
                raise ValueError("N07 fold metrics do not match its private predictions.")
            _remove_completed_checkpoints(job, saved, keep_best=keep)
            pooled[indices] = logits
            seen.update(ids)
            fold_results.append(saved)
            state["jobs"].append(run_id)
            append_run(RunRecord(
                run_id=run_id, model_id=model_name, manifest=manifest, manifest_sha256=FOLD_HASHES[manifest],
                fold=fold, seed=seed, dataset_hashes=identity["dataset_hashes"],
                config={"backbone": cfg["backbone"], "learning_rate": rate, "loss_id": cfg["loss"],
                        "description_mode": mode, "identity_sha256": identity_sha256},
                metrics=saved["metrics"], runtime_seconds=saved["runtime_seconds"],
                backbone_revision=spec.revision, device=str(device), library_versions=versions,
                **saved["code_identity"],
            ), output / "runs.json")
            if progress is not None:
                progress({"run_id": run_id, "status": "verified", "new_fits_this_session": state["new_fits"]})
        if seen != set(all_ids):
            raise ValueError("N07 pooled OOF must cover every Train row exactly once.")
        return {"seed": seed, "learning_rate": rate, "pooled": _report(gold, pooled), "folds": fold_results,
                "logits": pooled}

    try:
        screen = {rate: evaluate("N07", "cv3_row", rate, cfg["screen_seed"], "original", False)
                  for rate in cfg["rate_grid"]}
        selected = choose_rate({rate: item["pooled"]["macro_f1"] for rate, item in screen.items()})
        edge = None
        if selected == cfg["rate_grid"][0]:
            edge = cfg["edge_rates"]["low"]
        elif selected == cfg["rate_grid"][-1]:
            edge = cfg["edge_rates"]["high"]
        if edge is not None:
            screen[edge] = evaluate("N07", "cv3_row", edge, cfg["screen_seed"], "original", False)
            selected = choose_rate({rate: item["pooled"]["macro_f1"] for rate, item in screen.items()})
        row = {str(cfg["screen_seed"]): screen[selected]}
        row.update({str(seed): evaluate("N07", "cv3_row", selected, seed, "original", False)
                    for seed in cfg["finalist_seeds"]})
        group = {str(seed): evaluate("N07", "gcv3_product", selected, seed, "original",
                                     seed == cfg["kept_weights_seed"]) for seed in cfg["group_seeds"]}
        shuffled = {str(seed): evaluate("N08", "cv3_row", selected, seed, "shuffled", False)
                    for seed in cfg["finalist_seeds"]}
    except _SessionLimit:
        return {"status": "pending", "reason": "SESSION_FIT_LIMIT", "selection_performed": False,
                "verified_jobs_this_session": len(set(state["jobs"])), "new_fits_this_session": state["new_fits"]}

    m4 = _m4_reference_logits(config, cfg, references, frame, positions, gold)
    m5 = {"cv3_row": {seed: item["logits"] for seed, item in row.items()},
          "gcv3_product": {seed: item["logits"] for seed, item in group.items()},
          "shuffled": {seed: item["logits"] for seed, item in shuffled.items()}}

    def averaged(source: dict[str, NDArray[np.float32]], seeds: list[str]) -> NDArray[np.int64]:
        return cast(NDArray[np.int64], np.mean([_softmax(source[seed]) for seed in seeds], axis=0).argmax(axis=1))

    primary = [str(seed) for seed in cfg["finalist_seeds"]]
    every = [str(seed) for seed in cfg["group_seeds"]]
    m5_row, m4_row = averaged(m5["cv3_row"], primary), averaged(m4["cv3_row"], primary)
    m5_group, m4_group = averaged(m5["gcv3_product"], primary), averaged(m4["gcv3_product"], primary)
    analysis = {
        "primary_seeds": primary, "averaging": "mean of softmax probabilities, then argmax",
        "clusters": "product groups (D-23)", "replicates": cfg["bootstrap_replicates"],
        "bootstrap_seed": cfg["bootstrap_seed"],
        "m5_minus_m4_cv3_row": _bootstrap(gold, m5_row, m4_row, groups, cfg),
        "m5_minus_m4_gcv3_product": _bootstrap(gold, m5_group, m4_group, groups, cfg),
        "row_gain_minus_group_gain": _bootstrap(
            gold, np.stack([m5_row, m4_row], axis=1), np.stack([m5_group, m4_group], axis=1), groups, cfg, _gain,
        ),
        "m5_minus_m5_shuffled_cv3_row": _bootstrap(gold, m5_row, averaged(m5["shuffled"], primary), groups, cfg),
        "secondary_three_seed": {
            "m5_minus_m4_cv3_row": _bootstrap(
                gold, averaged(m5["cv3_row"], every), averaged(m4["cv3_row"], every), groups, cfg),
            "m5_minus_m4_gcv3_product": _bootstrap(
                gold, averaged(m5["gcv3_product"], every), averaged(m4["gcv3_product"], every), groups, cfg),
        },
    }
    m5_row_table = regime_table({seed: item["pooled"] for seed, item in row.items()})
    m5_group_table = regime_table({seed: item["pooled"] for seed, item in group.items()})
    m4_tables = references["N05"]["comparison"]
    promotion = {
        regime: {
            "macro_f1_gain": m5_table["macro_f1_mean"] - m4_tables[regime]["macro_f1_mean"],
            "spam1_f1_change": m5_table["spam1_f1_mean"] - m4_tables[regime]["spam1_f1_mean"],
            "spam2_f1_change": m5_table["spam2_f1_mean"] - m4_tables[regime]["spam2_f1_mean"],
        }
        for regime, m5_table in (("cv3_row", m5_row_table), ("gcv3_product", m5_group_table))
    }
    for item in promotion.values():
        item["cv_rule_met"] = bool(item["macro_f1_gain"] >= 0.01 and item["spam1_f1_change"] >= -0.03
                                   and item["spam2_f1_change"] >= -0.03)

    def public(item: dict[str, Any]) -> dict[str, Any]:
        return {name: value for name, value in item.items() if name != "logits"}

    result: dict[str, Any] = {
        "version": "context_cv_v1", "status": "complete", "tasks": ["N07", "N08"], "model": "M5",
        "backbone": cfg["backbone"], "loss": cfg["loss"],
        "rate_screen": {f"{rate:.0e}": public(item) for rate, item in sorted(screen.items())},
        "edge_rule_rate": None if edge is None else f"{edge:.0e}", "selected_learning_rate": selected,
        "cv3_row": {seed: public(item) for seed, item in row.items()},
        "gcv3_product": {seed: public(item) for seed, item in group.items()},
        "shuffled_cv3_row": {seed: public(item) for seed, item in shuffled.items()},
        "shuffle": shuffle_meta,
        "tables": {"M5": {"cv3_row": m5_row_table, "gcv3_product": m5_group_table},
                   "M4": {"cv3_row": m4_tables["cv3_row"], "gcv3_product": m4_tables["gcv3_product"]},
                   "M5_shuffled": regime_table({seed: item["pooled"] for seed, item in shuffled.items()})},
        "final_epochs_M5": final_epochs([fold["best_epoch"] for item in row.values() for fold in item["folds"]]),
        "rq1_bootstrap": analysis,
        "promotion_cv_inputs": promotion,
        "promotion_note": "ML_SPEC 7.4 also needs the p95 CPU latency; N10 decides",
        "kept_fold_models": {
            fold["run_id"]: {"path": f"jobs/{fold['run_id']}/checkpoints/best.safetensors",
                             "sha256": fold["best_checkpoint_sha256"]}
            for fold in group[str(cfg["kept_weights_seed"])]["folds"]
        },
        "total_fits": len(set(state["jobs"])), "seed_sd_ddof": 1, "held_out_used": False,
        "selection_performed": True, "selection": "M5 learning rate only (ML_SPEC 7.3)",
        "identity_sha256": identity_sha256,
        "interpretation": "Train CV development estimates with selection bias; no Test claim",
    }
    _write_result(output / "summary.json", result)
    return result


def _m4_reference_logits(
    config: Path, cfg: dict[str, Any], references: dict[str, dict[str, Any]], frame: Any,
    positions: dict[str, int], gold: NDArray[np.int64],
) -> dict[str, dict[str, NDArray[np.float32]]]:
    """Pooled M4 OOF logits from N03 (cv3_row) and N05 (gcv3_product), verified by hash."""
    sources = {
        "cv3_row": (_resource(config, cfg["row_reference_dir"]),
                    {seed: item["folds"] for seed, item in references["N03"]["finalist_seeds"].items()}),
        "gcv3_product": (_resource(config, cfg["group_reference_dir"]),
                         {seed: item["folds"] for seed, item in references["N05"]["seeds"].items()}),
    }
    pooled: dict[str, dict[str, NDArray[np.float32]]] = {}
    for regime, (directory, seeds) in sources.items():
        pooled[regime] = {}
        for seed, folds in seeds.items():
            values: NDArray[np.float32] = np.full((len(frame), 4), np.nan, dtype=np.float32)
            for fold in folds:
                hashes = verify_predictions(fold["run_id"], directory=directory / "predictions")
                if hashes != fold["prediction_hashes"]:
                    raise ValueError("M4 reference predictions differ from their summary.")
                arrays = directory / "predictions" / fold["run_id"]
                ids = np.load(arrays / "row_ids.npy", allow_pickle=False).tolist()
                labels = np.load(arrays / "labels.npy", allow_pickle=False)
                indices = [positions[row] for row in ids]
                if not np.array_equal(labels, gold[indices]):
                    raise ValueError("M4 reference labels differ from the frozen Train labels.")
                values[indices] = np.load(arrays / "logits.npy", allow_pickle=False)
            if not np.isfinite(values).all():
                raise ValueError("M4 reference predictions must cover every Train row.")
            pooled[regime][seed] = values
    return pooled
