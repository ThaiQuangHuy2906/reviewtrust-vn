"""One-fold N01 smoke and measured N02 jobs on explicitly requested CUDA.

This runner does not search hyperparameters, select a backbone, calibrate on
ViSpamReviews Dev, or evaluate any Test set. Its artifacts belong in private
storage. Only aggregate metadata is returned to notebooks and the CLI.
"""

import importlib.metadata
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Any, Literal, cast

import numpy as np
import torch
import yaml
from numpy.typing import NDArray
from torch import nn

from reviewtrust.constants import PAIRS
from reviewtrust.data.fingerprints import FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, inner_split, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.evaluation.metrics import per_class_report
from reviewtrust.models.backbones import (
    BackboneSpec,
    TokenizerAdapter,
    load_backbone,
    load_backbone_specs,
    load_tokenizer,
)
from reviewtrust.models.neural import InsightModel, M4Model, M5Model, encode_description_windows
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter
from reviewtrust.training.classical import prepared_train
from reviewtrust.training.neural import NeuralCollator, NeuralExample, NeuralTrainConfig, train_fold
from reviewtrust.training.registry import (
    RunRecord,
    append_run,
    code_identity,
    save_predictions,
    verify_predictions,
)
from reviewtrust.training.timing import measure_fold_epoch


class NeuralRunPending(RuntimeError):
    """Required GPU/account work is unavailable; no model run has started."""


_FIELDS = {
    "version",
    "backbone",
    "manifest",
    "fold",
    "seed",
    "loss_id",
    "learning_rate",
    "max_epochs",
    "batch_size",
    "gradient_accumulation_steps",
    "device",
    "backbones_config",
    "segmenter_config",
    "local_files_only",
}


def _config(path: Path) -> dict[str, Any]:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if (
        not isinstance(document, dict)
        or set(document) != _FIELDS
        or document.get("version") != "neural_smoke_v1"
    ):
        raise ValueError("Expected the complete neural_smoke_v1 YAML configuration.")
    if document["backbone"] not in ("phobert", "visobert", "bamibert"):
        raise ValueError("The smoke backbone must be one of the three registered resources.")
    if document["manifest"] not in ("cv3_row", "gcv3_product"):
        raise ValueError("The smoke requires a frozen three-fold Train manifest.")
    if type(document["fold"]) is not int or document["fold"] not in range(3):
        raise ValueError("The smoke fold must be zero-based in [0, 2].")
    if type(document["seed"]) is not int or document["seed"] != 42:
        raise ValueError("The smoke and timing seed is fixed at 42.")
    if document["loss_id"] != "L0" or document["learning_rate"] != 2e-5:
        raise ValueError("Smoke and timing use L0 and learning rate 2e-5; this runner performs no search.")
    for key in ("backbones_config", "segmenter_config", "device"):
        if not isinstance(document[key], str) or not document[key].strip():
            raise ValueError("Resource paths and the explicit device must be nonempty strings.")
    if type(document["local_files_only"]) is not bool:
        raise ValueError("local_files_only must be an explicit boolean.")
    if type(document["max_epochs"]) is not int or not 1 <= document["max_epochs"] <= 10:
        raise ValueError("The smoke schedule permits 1 to 10 epochs.")
    if (
        type(document["batch_size"]) is not int
        or type(document["gradient_accumulation_steps"]) is not int
        or document["batch_size"] < 1
        or document["gradient_accumulation_steps"] < 1
        or document["batch_size"] * document["gradient_accumulation_steps"] != 16
    ):
        raise ValueError("Smoke and timing require effective batch size 16.")
    return cast(dict[str, Any], document)


def _require_cuda(device_name: str) -> torch.device:
    device = torch.device(device_name)
    if device.type != "cuda" or not torch.cuda.is_available():
        raise NeuralRunPending(
            "CUDA is required for the Kaggle smoke and GPU timing; device/account setup remains pending."
        )
    if device.index is not None and device.index >= torch.cuda.device_count():
        raise NeuralRunPending("The requested CUDA device is unavailable; GPU setup remains pending.")
    return device


def _resource(config_path: Path, reference: str) -> Path:
    path = Path(reference)
    return path if path.is_absolute() else config_path.parent.parent / path


def _runtime_identity() -> dict[str, str]:
    """Bind resume to installed model/training code, independently of dirty Git state."""
    package = Path(__file__).resolve().parents[1]
    files = (
        "models/backbones.py",
        "models/neural.py",
        "models/losses.py",
        "training/neural.py",
        "training/neural_runner.py",
        "training/timing.py",
        "text/windows.py",
        "text/units.py",
        "text/normalize.py",
        "text/segment.py",
        "text/copy_signal.py",
        "data/vispam.py",
        "data/visd4sa.py",
        "data/manifests.py",
        "data/groups.py",
        "data/fingerprints.py",
        "training/classical.py",
        "training/registry.py",
        "evaluation/metrics.py",
        "constants.py",
    )
    hashes = {name: sha256((package / name).read_bytes()).hexdigest() for name in files}
    return {"source_sha256": sha256(json_bytes(hashes)).hexdigest()}


def _write_consistent(path: Path, document: dict[str, Any]) -> None:
    if path.exists():
        if json.loads(path.read_text(encoding="utf-8")) != document:
            raise ValueError("An existing private run has a different configuration or result.")
    else:
        write_once(path, json_bytes(document))


def _partition_ids(
    frame: Any, manifest: dict[str, int], cfg: dict[str, Any]
) -> tuple[list[str], list[str], list[str]]:
    ids = frame["row_id"].tolist()
    if (
        ids != [f"train:{index}" for index in range(len(frame))]
        or set(ids) != set(manifest)
        or not frame["split"].eq("train").all()
        or not frame["label"].isin(range(4)).all()
    ):
        raise ValueError("The neural smoke requires the full original-order Train manifest population.")
    score_ids = [row_id for row_id in ids if manifest[row_id] == cfg["fold"]]
    outer_ids = [row_id for row_id in ids if manifest[row_id] != cfg["fold"]]
    if not score_ids or not outer_ids:
        raise ValueError("The selected frozen scoring fold is empty or incomplete.")
    indexed = frame.set_index("row_id", drop=False)
    outer = indexed.loc[outer_ids]
    fitting, stopping = inner_split(
        outer_ids,
        outer["label"].astype(int).tolist(),
        outer["product_group"].tolist(),
        cfg["fold"],
        cfg["manifest"].startswith("gcv"),
    )
    if set(fitting) & set(stopping) or set(fitting) | set(stopping) != set(outer_ids):
        raise ValueError(
            "Inner fitting and stopping partitions must cover the outer fitting population disjointly."
        )
    if cfg["manifest"].startswith("gcv"):
        seen: set[str] = set()
        for partition in (fitting, stopping, score_ids):
            groups = set(indexed.loc[partition]["product_group"])
            if not groups or seen.intersection(groups):
                raise ValueError(
                    "Selected product groups must be disjoint across fitting, stopping and scoring."
                )
            seen.update(groups)
    # Stable file order keeps paired model runs and their private identities aligned.
    fit_set, stop_set = set(fitting), set(stopping)
    return (
        [row_id for row_id in ids if row_id in fit_set],
        [row_id for row_id in ids if row_id in stop_set],
        score_ids,
    )


def _review_examples(
    frame: Any,
    adapter: TokenizerAdapter,
    spec: BackboneSpec,
    categories: dict[str, int],
    caches: dict[str, NDArray[np.float32]] | None = None,
) -> tuple[dict[str, NeuralExample], dict[str, Any]]:
    examples: dict[str, NeuralExample] = {}
    truncated = pathological = 0
    for row in frame.itertuples(index=False):
        encoded = adapter.encode_prepared(row.segmented_text if spec.segmented else row.light_text)
        truncated += int(encoded.truncated)
        pathological += int(bool(encoded.warnings))
        examples[row.row_id] = NeuralExample(
            row.row_id,
            encoded.input_ids,
            encoded.special_tokens_mask,
            int(row.label),
            row.product_group,
            None if caches is None else caches[row.row_id],
            categories.get(row.product_category, 0),
            float(row.copy_containment),
        )
    return examples, {
        "reviews": len(frame),
        "truncated_reviews": truncated,
        "truncation_rate": truncated / len(frame),
        "pathological_word_reviews": pathological,
    }


def _description_cache(
    frame: Any,
    data_dir: Path,
    directory: Path,
    adapter: TokenizerAdapter,
    spec: BackboneSpec,
    cfg: dict[str, Any],
    segmenter_config: Path,
    device: torch.device,
) -> tuple[dict[str, NDArray[np.float32]], dict[str, Any]]:
    started = perf_counter()
    segmented = CachedSegmenter(data_dir / "interim/segmented_v2.parquet", config_path=segmenter_config)
    unique: dict[str, tuple[Any, ...]] = {}
    row_hashes: dict[str, str] = {}
    coverage: list[float] = []
    totals: list[int] = []
    for row in frame.itertuples(index=False):
        text = segmented.segment(row.row_id, "description") if spec.segmented else row.description_light
        key = sha256(text.encode("utf-8")).hexdigest()
        row_hashes[row.row_id] = key
        if key not in unique:
            encoded, windows = adapter.encode_description_prepared(text)
            if not encoded:
                raise ValueError("The M5 timing population contains an unusable description.")
            unique[key] = encoded
            coverage.append(windows.token_coverage)
            totals.append(windows.windows_total)
    identity = {
        "preprocess_version": "project_light_v2",
        "encoder_revision": spec.revision,
        "window_policy": {"L": 254, "K": 4},
        "description_set_sha256": sha256(json_bytes(sorted(unique))).hexdigest(),
    }
    metadata_path = directory / "cache_identity.json"
    _write_consistent(metadata_path, identity)
    cache_dir = directory / "arrays" / "description-windows"
    if cache_dir.exists():
        hashes = json.loads((cache_dir / "manifest.json").read_text(encoding="utf-8"))
        if set(hashes) != {"embeddings.npy", "offsets.npy", "description_hashes.npy"}:
            raise ValueError("Private description-cache manifest is incomplete.")
        for name, expected in hashes.items():
            if sha256((cache_dir / name).read_bytes()).hexdigest() != expected:
                raise ValueError("Private description-cache bytes do not match the recorded hashes.")
        embeddings = np.load(cache_dir / "embeddings.npy", allow_pickle=False)
        offsets = np.load(cache_dir / "offsets.npy", allow_pickle=False)
        keys = np.load(cache_dir / "description_hashes.npy", allow_pickle=False).tolist()
        if (
            keys != sorted(unique)
            or embeddings.ndim != 2
            or embeddings.shape[1] != 768
            or offsets.tolist() != [0, *np.cumsum([len(unique[key]) for key in keys]).tolist()]
            or embeddings.shape[0] != int(offsets[-1])
            or not np.isfinite(embeddings).all()
        ):
            raise ValueError("Private description-cache arrays violate the selected window identities.")
    else:
        encoder = load_backbone(spec, local_files_only=cfg["local_files_only"]).to(device)
        vectors: list[NDArray[np.float32]] = []
        offsets_list = [0]
        keys = sorted(unique)
        for key in keys:
            batch = NeuralCollator(adapter.pad_token_id)(
                [
                    NeuralExample(f"window:{index}", window.input_ids, window.special_tokens_mask, None)
                    for index, window in enumerate(unique[key])
                ]
            )
            embedded = encode_description_windows(
                encoder, {name: value.to(device) for name, value in batch.items()}
            )
            vectors.append(embedded.numpy())
            offsets_list.append(offsets_list[-1] + len(embedded))
        embeddings = np.concatenate(vectors).astype(np.float32)
        offsets = np.asarray(offsets_list, dtype=np.int64)
        save_predictions(
            "description-windows",
            directory=directory / "arrays",
            embeddings=embeddings,
            offsets=offsets,
            description_hashes=np.asarray(keys),
        )
        del encoder
        if device.type == "cuda":
            torch.cuda.empty_cache()
    by_hash = {
        key: embeddings[int(offsets[index]) : int(offsets[index + 1])] for index, key in enumerate(keys)
    }
    by_row = {row_id: by_hash[key] for row_id, key in row_hashes.items()}
    return by_row, {
        **identity,
        "unique_descriptions": len(unique),
        "encoded_windows": len(embeddings),
        "coverage_mean": float(np.mean(coverage)),
        "coverage_min": float(np.min(coverage)),
        "coverage_below_one": sum(value < 1 for value in coverage),
        "windows_total_max": max(totals),
        "descriptions_over_four_windows": sum(total > 4 for total in totals),
        "setup_seconds": perf_counter() - started,
        "temporary_for_timing": True,
    }


def _insight_examples(
    data_dir: Path,
    adapter: TokenizerAdapter,
    spec: BackboneSpec,
    segmenter_config: Path,
) -> tuple[list[NeuralExample], list[NeuralExample]]:
    cache = CachedSegmenter(data_dir / "interim/segmented_v2.parquet", config_path=segmenter_config)
    partitions: list[list[NeuralExample]] = []
    for split in ("train", "dev"):
        records = load_visd4sa(data_dir / "raw/UIT-ViSD4SA", split)
        examples = []
        for index, row in enumerate(records):
            row_id = f"uit:{split}:{index}"
            text = cache.segment(row_id) if spec.segmented else project_light_v2(row.text)
            encoded = adapter.encode_prepared(text)
            labels = tuple(float(pair in row.pairs) for pair in PAIRS)
            examples.append(NeuralExample(row_id, encoded.input_ids, encoded.special_tokens_mask, labels))
        partitions.append(examples)
    return partitions[0], partitions[1]


def _registered(path: Path, record: RunRecord) -> None:
    if path.exists():
        records = json.loads(path.read_text(encoding="utf-8"))["runs"]
        existing = next((item for item in records if item["run_id"] == record.run_id), None)
        if existing is not None:
            if existing != asdict(record):
                raise ValueError("The completed aggregate record differs from its private job snapshot.")
            return
    append_run(record, path)


def run_neural_smoke(
    cfg_path: Path,
    data_dir: Path,
    output_dir: Path,
    mode: Literal["smoke", "timing"] = "smoke",
) -> dict[str, Any]:
    """Run one registered M4 fold or five measured N02 jobs on actual CUDA.

    M5 timing uses a temporary frozen PhoBERT description cache before B* is
    selected. I2 timing uses PhoBERT with official UIT Train/Dev. Neither is a
    selection result. A missing CUDA device raises ``NeuralRunPending`` before
    corpus access or resource loading. Completed jobs are reused with identity
    checks; interrupted smoke fitting resumes from its private epoch checkpoint.
    """
    cfg_path, data_dir, output_dir = Path(cfg_path), Path(data_dir), Path(output_dir)
    cfg = _config(cfg_path)
    if mode not in ("smoke", "timing"):
        raise ValueError("Neural execution mode must be smoke or timing.")
    device = _require_cuda(cfg["device"])
    specs_path = _resource(cfg_path, cfg["backbones_config"])
    segmenter_config = _resource(cfg_path, cfg["segmenter_config"])
    specs = load_backbone_specs(specs_path)
    frame = prepared_train(data_dir, config_path=segmenter_config)
    manifest = load_manifest(cfg["manifest"], directory=data_dir / "manifests")
    fit_ids, stop_ids, score_ids = _partition_ids(frame, manifest, cfg)
    fitted_categories = sorted(
        {
            str(value)
            for value in frame.loc[frame["row_id"].isin(fit_ids), "product_category"]
            if isinstance(value, str) and value.strip()
        }
    )
    categories = {value: index + 1 for index, value in enumerate(fitted_categories)}
    jobs = (
        [("M4", cfg["backbone"])]
        if mode == "smoke"
        else [
            ("M4", "phobert"),
            ("M4", "visobert"),
            ("M4", "bamibert"),
            ("M5", "phobert"),
            ("I2", "phobert"),
        ]
    )
    results = []
    versions = {
        name: importlib.metadata.version(name)
        for name in ("torch", "transformers", "tokenizers", "numpy", "scikit-learn", "safetensors")
    }
    if versions["scikit-learn"] != "1.9.1":
        raise ValueError("Frozen inner partitions require scikit-learn 1.9.1.")
    cache_path = data_dir / "interim/segmented_v2.parquet"
    cache_hash = sha256(cache_path.read_bytes()).hexdigest() if cache_path.is_file() else None
    for model_id, backbone in jobs:
        spec = specs[backbone]
        run_id = f"{mode}.{model_id}.{backbone}.{cfg['manifest']}.fold{cfg['fold']}.seed42"
        directory = output_dir / run_id
        snapshot = {
            **cfg,
            "mode": mode,
            "model_id": model_id,
            "backbone": backbone,
            "backbone_hf_id": spec.hf_id,
            "backbone_revision": spec.revision,
            "manifest_sha256": FOLD_HASHES[cfg["manifest"]],
            "config_sha256": sha256(cfg_path.read_bytes()).hexdigest(),
            "backbone_config_sha256": sha256(specs_path.read_bytes()).hexdigest(),
            "runtime_identity": _runtime_identity(),
            "library_versions": versions,
            "segmented_cache_sha256": cache_hash,
            "category_vocabulary_size": len(categories) if model_id == "M5" else None,
            "temporary_backbone_for_timing": mode == "timing" and model_id in ("M5", "I2"),
        }
        _write_consistent(directory / "config.json", snapshot)
        completed = directory / "result.json"
        if completed.exists():
            saved = json.loads(completed.read_text(encoding="utf-8"))
            expected_predictions = saved["summary"].get("private_prediction_hashes")
            if (
                expected_predictions is not None
                and verify_predictions(run_id, directory=output_dir / "predictions") != expected_predictions
            ):
                raise ValueError("Completed smoke predictions differ from their recorded hashes.")
            _registered(output_dir / "runs.json", RunRecord(**saved["record"]))
            results.append(saved["summary"])
            continue
        adapter = TokenizerAdapter(load_tokenizer(spec, local_files_only=cfg["local_files_only"]), spec.name)
        description_meta: dict[str, Any] | None = None
        if model_id == "I2":
            fit, stop = _insight_examples(data_dir, adapter, spec, segmenter_config)
            score: list[NeuralExample] = []
            review_meta: dict[str, Any] = {}
        else:
            caches = None
            if model_id == "M5":
                caches, description_meta = _description_cache(
                    frame,
                    data_dir,
                    directory / "description-cache",
                    adapter,
                    spec,
                    cfg,
                    segmenter_config,
                    device,
                )
            encoded, review_meta = _review_examples(frame, adapter, spec, categories, caches)
            fit, stop = [encoded[row_id] for row_id in fit_ids], [encoded[row_id] for row_id in stop_ids]
            score = [encoded[row_id] for row_id in score_ids] if mode == "smoke" else []

        def factory(spec: BackboneSpec = spec, model_id: str = model_id) -> nn.Module:
            encoder = load_backbone(spec, local_files_only=cfg["local_files_only"])
            if model_id == "I2":
                return InsightModel(encoder)
            return M5Model(encoder, len(categories)) if model_id == "M5" else M4Model(encoder)

        architecture = {
            "version": "ML_SPEC-4.2.0",
            "model": model_id,
            "hidden": 768,
            "category_count": len(categories) if model_id == "M5" else None,
        }
        train_cfg = NeuralTrainConfig(
            model_factory=factory,
            checkpoint_dir=directory / "checkpoints",
            learning_rate=cfg["learning_rate"],
            pad_token_id=adapter.pad_token_id,
            model_identity=f"{model_id}:{spec.hf_id}@{spec.revision}:"
            + sha256(json_bytes(architecture)).hexdigest(),
            seed=42,
            max_epochs=cfg["max_epochs"],
            batch_size=cfg["batch_size"],
            gradient_accumulation_steps=cfg["gradient_accumulation_steps"],
            loss_id="L0",
            device=str(device),
            task="insight" if model_id == "I2" else "reviewguard",
            grouped=cfg["manifest"].startswith("gcv") and model_id != "I2",
        )
        summary: dict[str, Any] = {
            "run_id": run_id,
            "model_id": model_id,
            "backbone": backbone,
            "fit_rows": len(fit),
            "stop_rows": len(stop),
            "score_rows": len(score),
            "device": str(device),
            "category_vocabulary_size": len(categories) if model_id == "M5" else None,
            "review_encoding": review_meta,
            "held_out_evaluated": False,
        }
        if mode == "timing":
            measured = measure_fold_epoch(train_cfg, fit, stop)
            summary["timing"] = {**asdict(measured), "epoch_hours": measured.epoch_hours}
            runtime = measured.epoch_seconds + measured.setup_and_checkpoint_seconds
        else:
            result = train_fold(train_cfg, fit, stop, score)
            summary.update(
                {
                    "best_epoch": result.best_epoch,
                    "epochs_run": result.epochs_run,
                    "best_stop_nll": result.best_stop_nll,
                    "metrics": per_class_report(
                        [cast(int, item.label) for item in score],
                        result.score_logits.argmax(axis=1),
                    ),
                    "epoch_history": [asdict(item) for item in result.history],
                }
            )
            summary["private_prediction_hashes"] = save_predictions(
                run_id,
                directory=output_dir / "predictions",
                row_ids=np.asarray(result.score_row_ids),
                labels=np.asarray([item.label for item in score], dtype=np.int64),
                logits=result.score_logits,
            )
            runtime = result.runtime_seconds
        if description_meta is not None:
            summary["description_cache"] = description_meta
        summary["runtime_seconds"] = runtime
        insight = model_id == "I2"
        record = RunRecord(
            run_id=run_id,
            model_id=model_id,
            manifest="UIT-ViSD4SA official Train/Dev" if insight else cfg["manifest"],
            manifest_sha256=sha256(json_bytes(UIT_FILES)).hexdigest()
            if insight
            else FOLD_HASHES[cfg["manifest"]],
            fold=None if insight else cfg["fold"],
            seed=42,
            dataset_hashes=dict(UIT_FILES if insight else FILES),
            config=snapshot,
            metrics=summary,
            runtime_seconds=runtime,
            backbone_revision=spec.revision,
            device=str(device),
            library_versions=versions,
            **code_identity(),
        )
        _write_consistent(completed, {"summary": summary, "record": asdict(record)})
        _registered(output_dir / "runs.json", record)
        results.append(summary)
    summary = {
        "version": "neural_smoke_results_v1",
        "mode": mode,
        "jobs": results,
        "held_out_evaluated": False,
        "selection_performed": False,
        "timing_is_measured_on_recorded_device": mode == "timing",
    }
    _write_consistent(output_dir / "summary.json", summary)
    return summary
