"""Prepared Train inputs and resumable registered classical screening."""

import hashlib
import importlib.metadata
import json
import platform
from dataclasses import asdict
from pathlib import Path
from typing import Any, cast

from reviewtrust.data.fingerprints import FILES, verify_corpora
from reviewtrust.data.groups import product_groups
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.models.classical import make_classical
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter
from reviewtrust.training.cv import CVResult, run_classical_cv
from reviewtrust.training.registry import (
    RunRecord,
    append_run,
    code_identity,
    save_predictions,
    verify_predictions,
    write_matching,
)
from reviewtrust.training.selection import best_classical, choose_C


def prepared_train(data_dir: Path, config_path: Path = Path("configs/text/segmenter.yaml")) -> Any:
    """Verify all fingerprints and join the private v2 cache without dropping rows."""
    verify_corpora(data_dir)
    frame = load_benchmark(data_dir / "raw/vispamdetection")
    if len(frame) != 14284:
        raise ValueError("Unexpected official Train population.")
    for name in FOLD_HASHES:
        load_manifest(name, directory=data_dir / "manifests")
    cache = CachedSegmenter(data_dir / "interim/segmented_v2.parquet", config_path=config_path)
    frame["light_text"] = frame["review_text"].map(project_light_v2)
    frame["description_light"] = frame["product_description"].map(project_light_v2)
    frame["segmented_text"] = [cache.segment(row_id) for row_id in frame["row_id"]]
    frame["copy_containment"] = [
        copy_containment(review, description)
        for review, description in zip(frame["light_text"], frame["description_light"], strict=True)
    ]
    frame["product_group"] = product_groups(frame)
    if frame["light_text"].str.strip().eq("").any() or frame["segmented_text"].str.strip().eq("").any():
        raise ValueError("An official Train review became unusable.")
    return frame


_SOURCE_FILES = (
    "src/reviewtrust/features/handcrafted.py",
    "src/reviewtrust/features/tfidf.py",
    "src/reviewtrust/models/classical.py",
    "src/reviewtrust/training/classical.py",
    "src/reviewtrust/training/cv.py",
    "src/reviewtrust/training/selection.py",
    "src/reviewtrust/training/registry.py",
    "src/reviewtrust/training/threading.py",
    "src/reviewtrust/evaluation/metrics.py",
    "src/reviewtrust/data/vispam.py",
    "src/reviewtrust/data/groups.py",
    "src/reviewtrust/data/fingerprints.py",
    "src/reviewtrust/data/manifests.py",
    "src/reviewtrust/text/normalize.py",
    "src/reviewtrust/text/segment.py",
    "src/reviewtrust/text/copy_signal.py",
)
_RESOURCE_CONFIGS = ("configs/text/segmenter.yaml", "configs/text/tone_v1.yaml")


def _execution_identity(root: Path | None = None) -> dict[str, Any]:
    root = root or Path(__file__).resolve().parents[3]
    files = {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in (*_SOURCE_FILES, *_RESOURCE_CONFIGS)
    }
    return {
        "source_sha256": hashlib.sha256(json_bytes(files)).hexdigest(),
        "source_files": files,
        "lock_sha256": hashlib.sha256((root / "requirements.lock").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "versions": {
            name: importlib.metadata.version(name)
            for name in ("numpy", "pandas", "scikit-learn", "scipy", "lightgbm", "threadpoolctl", "regex")
        },
    }


def _json_parameter(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _json_parameter(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_parameter(item) for item in value]
    if hasattr(value, "get_params") and not isinstance(value, type):
        return {
            "class": f"{type(value).__module__}.{type(value).__qualname__}",
            "parameters": _json_parameter(value.get_params(deep=False)),
        }
    if callable(value):
        return f"{value.__module__}.{value.__qualname__}"
    raise TypeError("An estimator parameter has no stable JSON representation.")


def _project_parameters(model_id: str, C: float | None) -> dict[str, Any]:
    return cast(dict[str, Any], _json_parameter(make_classical(model_id, C)))


def _complete_pending(directory: Path, config: dict[str, Any], registry_path: Path) -> dict[str, Any]:
    pending = json.loads((directory / "pending.json").read_text(encoding="utf-8"))
    checksum = (directory / "pending.sha256").read_text(encoding="utf-8").strip()
    if hashlib.sha256(json_bytes(pending)).hexdigest() != checksum or pending["config"] != config:
        raise ValueError("Stored CV transaction or recipe does not match this request.")
    hashes = verify_predictions(directory.name, directory=directory.parent / "predictions")
    if pending["prediction_hashes"] != hashes:
        raise ValueError("CV predictions do not match the stored transaction.")
    for record in pending["records"]:
        append_run(RunRecord(**record), registry_path)
    write_matching(directory / "summary.json", json_bytes(pending["summary"]))
    return cast(dict[str, Any], pending["summary"])


def _resume_result(
    directory: Path, config: dict[str, Any], *, registry_path: Path = Path("reproducibility/runs.json")
) -> dict[str, Any]:
    if json.loads((directory / "config.json").read_text(encoding="utf-8")) != config:
        raise ValueError("Stored CV recipe does not match this request.")
    return _complete_pending(directory, config, registry_path)


def _persist_result(
    result: CVResult,
    directory: Path,
    config: dict[str, Any],
    *,
    registry_path: Path = Path("reproducibility/runs.json"),
) -> None:
    run_id = directory.name
    arrays: dict[str, Any] = {"row_ids": result.row_ids, "predicted_labels": result.oof_labels}
    if result.oof_probabilities is not None:
        arrays["probabilities"] = result.oof_probabilities
    hashes = save_predictions(run_id, directory=directory.parent / "predictions", **arrays)
    write_matching(directory / "config.json", json_bytes(config))
    versions = {
        package: importlib.metadata.version(package)
        for package in ("numpy", "pandas", "scikit-learn", "scipy", "lightgbm")
    }
    identity = code_identity()
    records = []
    for fold in result.fold_scores:
        records.append(
            asdict(
                RunRecord(
                    run_id=f"{run_id}.fold{fold['fold']}",
                    model_id=result.model_id,
                    manifest=result.manifest_name,
                    manifest_sha256=FOLD_HASHES[result.manifest_name],
                    fold=fold["fold"],
                    seed=42,
                    dataset_hashes=dict(FILES),
                    config=config,
                    metrics=fold,
                    runtime_seconds=fold["runtime_seconds"],
                    library_versions=versions,
                    **identity,
                )
            )
        )
    pending = {"config": config, "prediction_hashes": hashes, "summary": result.summary(), "records": records}
    write_matching(directory / "pending.json", json_bytes(pending))
    write_matching(
        directory / "pending.sha256", (hashlib.sha256(json_bytes(pending)).hexdigest() + "\n").encode()
    )
    _complete_pending(directory, config, registry_path)


def run_classical_screen(
    data_dir: Path,
    *,
    output: Path = Path("reproducibility/metrics/classical_cv.json"),
    artifacts: Path = Path("artifacts/week6/classical"),
    config_path: Path = Path("configs/classical_v1.yaml"),
) -> dict[str, Any]:
    """Run B02/B03 on Train, resuming only completed jobs with matching identities."""
    import yaml

    if output.exists():
        raise FileExistsError("Classical summary already exists; preserve the recorded run.")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if config != {
        "version": "classical_v1",
        "seed": 42,
        "C_grid": [0.5, 1.0, 2.0],
        "models": ["M0", "M1", "M1w", "M2", "M2w", "M3"],
        "preprocess_version": "project_light_v2",
        "m1c_C": "selected_M1",
    }:
        raise ValueError("Classical configuration differs from the registered recipe.")
    g0 = Path("reproducibility/week6/g0_evidence.json")
    if (
        not g0.exists()
        or json.loads(g0.read_text(encoding="utf-8")).get("local_requirements_passed") is not True
    ):
        raise ValueError("Verified G0 evidence is required before classical execution.")
    frame = prepared_train(data_dir)
    identity = {
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "train_sha256": FILES["full_meta_data.zip:full_meta_data/preprocessed/train.csv"],
        "cache_sha256": json.loads(
            Path("reproducibility/week6/cache_validation.json").read_text(encoding="utf-8")
        )["cache_sha256"],
        "execution_identity": _execution_identity(),
    }
    results: list[dict[str, Any]] = []

    def job(model: str, C: float | None, manifest: str) -> dict[str, Any]:
        # Keep an interrupted older recipe in its own immutable namespace.
        namespace = hashlib.sha256(json_bytes(identity)).hexdigest()[:12]
        key = f"{model}.C{C}.{manifest}.{namespace}"
        directory = artifacts / key
        snapshot = {
            **config,
            **identity,
            "model_id": model,
            "C": C,
            "manifest": manifest,
            "manifest_sha256": FOLD_HASHES[manifest],
            "population_rows": len(frame),
            "project_parameters": _project_parameters(model, C),
        }
        if (directory / "pending.json").exists():
            summary = _resume_result(directory, snapshot)
        else:
            result = run_classical_cv(model, C, manifest, frame)
            _persist_result(result, directory, snapshot)
            summary = result.summary()
        print(
            json.dumps(
                {
                    "model": model,
                    "C": C,
                    "manifest": manifest,
                    "pooled_macro_f1": summary["pooled"]["macro_f1"],
                }
            ),
            flush=True,
        )
        results.append(summary)
        return summary

    selected: dict[str, float | None] = {}
    selected_scores = {}
    for model in config["models"]:
        if model in ("M0", "M3"):
            summary = job(model, None, "cv5_row")
            selected[model] = None
        else:
            candidates = {C: job(model, C, "cv5_row")["pooled"]["macro_f1"] for C in config["C_grid"]}
            selected[model] = choose_C(candidates)
            summary = next(
                r
                for r in results
                if r["model_id"] == model and r["C"] == selected[model] and r["manifest"] == "cv5_row"
            )
        if model != "M0":
            selected_scores[model] = summary["pooled"]["macro_f1"]
        job(model, selected[model], "gcv5_product")
    best = best_classical(selected_scores)
    for manifest in ("cv3_row", "gcv3_product"):
        job(best, selected[best], manifest)
        job("M1c", selected["M1"], manifest)
    document = {
        "version": "classical_cv_v1",
        "selection_statistic": "pooled_oof_macro_f1",
        "data_partition": "ViSpamReviews Train",
        "rows": len(frame),
        "selected_C": selected,
        "best_classical": best,
        "M1c_C_source": "selected_M1",
        "identity": identity,
        "results": results,
        "code": code_identity(),
        "held_out_evaluated": False,
    }
    write_once(output, json_bytes(document))
    return document
