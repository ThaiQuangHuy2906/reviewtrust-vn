"""D-78: paired Train-only M1 fits and raw-text case perturbations."""

import hashlib
import io
import json
import warnings
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]

from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import load_m1
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import DEFAULT_CONFIG, Segmenter, sha256_file
from reviewtrust.training.classical import _execution_identity, _json_parameter, prepared_train
from reviewtrust.training.cv import score_predictions
from reviewtrust.training.registry import code_identity
from reviewtrust.training.threading import configure_threadpools

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_STUDY = ROOT / "configs/experiments/m1_lowercase_v1.yaml"
PAIRS = (("original", "lower"), ("original", "upper"), ("lower", "upper"))
COLUMNS = ["light_text", "segmented_text"]


def prepare_cases(raw_texts: list[str], segmenter: Any) -> tuple[dict[str, Any], dict[str, int]]:
    """Reprocess raw case variants separately, without lowercasing before wseg."""
    if not raw_texts or any(not isinstance(text, str) or not text.strip() for text in raw_texts):
        raise ValueError("Nonempty raw texts are required.")
    frames = {}
    tones = {}
    memo: dict[str, str] = {}
    for variant in ("original", "lower", "upper"):
        raw = [getattr(text, variant)() if variant != "original" else text for text in raw_texts]
        light = [project_light_v2(text) for text in raw]
        tone = [segmenter.normalize_tone(text) for text in light]
        segmented = []
        for text in tone:
            if text not in memo:
                memo[text] = segmenter.segment(text)
            segmented.append(memo[text])
        if any(not a.strip() or not b.strip() for a, b in zip(light, segmented, strict=True)):
            raise ValueError("A case variant became unusable.")
        frames[variant] = pd.DataFrame({"light_text": light, "segmented_text": segmented})
        tones[variant] = tone
    low, up = frames["lower"], frames["upper"]
    counters = {
        "rows": len(raw_texts),
        "light_lower_equal": int(low.light_text.eq(up.light_text.str.lower()).sum()),
        "tone_lower_equal": sum(a.lower() == b.lower() for a, b in zip(tones["lower"], tones["upper"], strict=True)),
        "segmented_lower_equal": int(low.segmented_text.eq(up.segmented_text.str.lower()).sum()),
        "unique_segmentation_inputs": len(memo),
    }
    return frames, counters


def case_stability(left: Any, right: Any, changed: Any) -> dict[str, Any]:
    """Measure paired label flips and raw probability distances on changed inputs."""
    a, b = np.asarray(left), np.asarray(right)
    mask = np.asarray(changed, dtype=bool)
    if a.shape != b.shape or a.ndim != 2 or a.shape[1] != 4 or mask.shape != (len(a),):
        raise ValueError("Case pairs must align with four-class distributions.")
    for p in (a, b):
        if not np.isfinite(p).all() or np.any(p < 0) or not np.allclose(p.sum(axis=1), 1):
            raise ValueError("Invalid case-pair probability distribution.")
    flips = a.argmax(axis=1) != b.argmax(axis=1)
    differences = np.abs(a - b)
    linf = differences.max(axis=1)
    tv = differences.sum(axis=1) / 2
    return {
        "rows": len(a),
        "changed_raw_rows": int(mask.sum()),
        "label_flips": int(flips.sum()),
        "label_flip_rate": float(flips.mean()),
        "changed_raw_label_flip_rate": float(flips[mask].mean()) if mask.any() else None,
        "mean_linf": float(linf.mean()),
        "p95_linf": float(np.quantile(linf, 0.95)),
        "max_linf": float(linf.max()),
        "mean_total_variation": float(tv.mean()),
        "mean_absolute_per_class": differences.mean(axis=0).tolist(),
        "changed_raw_mean_linf": float(linf[mask].mean()) if mask.any() else None,
    }


def _changed(raw: list[str], left: str, right: str) -> Any:
    def transform(text: str, variant: str) -> str:
        return text if variant == "original" else str(getattr(text, variant)())

    return np.array([transform(text, left) != transform(text, right) for text in raw])


def _feature_counts(model: Any, lower: Any, upper: Any) -> dict[str, int]:
    branches = model.named_steps["features"].named_steps["branches"].named_transformers_
    counts = {}
    for branch, column in (("word", "segmented_text"), ("char", "light_text")):
        difference = branches[branch].transform(lower[column]) - branches[branch].transform(upper[column])
        difference.eliminate_zeros()
        counts[branch + "_different_rows"] = int(np.count_nonzero(difference.getnnz(axis=1)))
    return counts


def evaluate_manifest(
    frame: Any,
    cases: dict[str, Any],
    mapping: dict[str, int],
    manifest: str,
    *,
    progress: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fit fresh A/B models per fold and retain only validation predictions."""
    expected_ids = [f"train:{i}" for i in range(len(frame))]
    variants = ("original", "lower", "upper")
    if (
        manifest not in FOLD_HASHES
        or frame.row_id.tolist() != expected_ids
        or not frame.split.eq("train").all()
        or set(mapping) != set(expected_ids)
        or not frame.label.isin(range(4)).all()
        or set(cases) != set(variants)
        or any(len(cases[name]) != len(frame) for name in variants)
        or not cases["original"][COLUMNS].equals(frame[COLUMNS].reset_index(drop=True))
    ):
        raise ValueError("Complete aligned Train rows and case views are required.")
    folds = np.array([mapping[key] for key in expected_ids])
    n_folds = 5 if "5" in manifest else 3
    if set(folds.tolist()) != set(range(n_folds)):
        raise ValueError("Incomplete frozen folds.")
    y = np.asarray(frame.label, dtype=np.int64)
    probabilities = {name: np.full((len(frame), 3, 4), np.nan) for name in ("A", "B")}
    reports: dict[str, Any] = {name: {"folds": [], "features": []} for name in ("A", "B")}
    configure_threadpools()
    for fold in range(n_folds):
        fit, score = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        if manifest.startswith("gcv") and (
            "product_group" not in frame
            or set(frame.iloc[fit].product_group) & set(frame.iloc[score].product_group)
        ):
            raise ValueError("Product groups must be disjoint.")
        if set(y[fit]) != set(range(4)):
            raise ValueError("Each fitting partition must contain all four classes.")
        for name, lowercase in (("A", False), ("B", True)):
            start = perf_counter()
            model = make_classical("M1", C=2.0, lowercase=lowercase)
            with threadpool_limits(limits=2), warnings.catch_warnings():
                warnings.simplefilter("error", ConvergenceWarning)
                model.fit(frame.iloc[fit][COLUMNS], y[fit])
                for index, variant in enumerate(variants):
                    probabilities[name][score, index] = model.predict_proba(cases[variant].iloc[score])
                features = _feature_counts(model, cases["lower"].iloc[score], cases["upper"].iloc[score])
            p = probabilities[name][score, 0]
            report = score_predictions(y[score], p.argmax(axis=1), p)
            branches = model.named_steps["features"].named_steps["branches"].named_transformers_
            report.update(
                fold=fold,
                fitting_rows=len(fit),
                scoring_rows=len(score),
                runtime_seconds=perf_counter() - start,
                iterations=model.named_steps["classifier"].n_iter_.tolist(),
                vocabulary_sizes={key: len(branches[key].vocabulary_) for key in ("word", "char")},
            )
            reports[name]["folds"].append(report)
            reports[name]["features"].append(features)
            if progress is not None:
                progress({"manifest": manifest, "fold": fold, "variant": name, "macro_f1": report["macro_f1"]})
    for name in ("A", "B"):
        p = probabilities[name]
        if not np.isfinite(p).all():
            raise RuntimeError("Incomplete OOF coverage.")
        reports[name]["original"] = score_predictions(y, p[:, 0].argmax(axis=1), p[:, 0])
        reports[name]["perturbed_quality"] = {
            variant: score_predictions(y, p[:, index].argmax(axis=1), p[:, index])
            for index, variant in ((1, "lower"), (2, "upper"))
        }
        reports[name]["stability"] = {
            f"{left}_vs_{right}": case_stability(
                p[:, variants.index(left)], p[:, variants.index(right)],
                _changed(frame.review_text.tolist(), left, right),
            )
            for left, right in PAIRS
        }
        feature_reports = reports[name].pop("features")
        reports[name]["feature_differences_lower_upper"] = {
            key: sum(fold[key] for fold in feature_reports)
            for key in ("word_different_rows", "char_different_rows")
        }
    a, b = probabilities["A"][:, 0].argmax(axis=1), probabilities["B"][:, 0].argmax(axis=1)
    comparison = {
        "original_label_disagreements": int((a != b).sum()),
        "A_correct_B_wrong": int(((a == y) & (b != y)).sum()),
        "A_wrong_B_correct": int(((a != y) & (b == y)).sum()),
        "both_wrong_different_labels": int(((a != y) & (b != y) & (a != b)).sum()),
        "delta_macro_f1_B_minus_A": reports["B"]["original"]["macro_f1"] - reports["A"]["original"]["macro_f1"],
    }
    return {"manifest": manifest, "manifest_sha256": FOLD_HASHES[manifest], "models": reports, "comparison": comparison}, probabilities


def _synthetic_study(frame: Any, segmenter: Any, reviews: list[str], baseline: Any) -> dict[str, Any]:
    """Use authored examples to compare full-Train models, never estimate quality."""
    cases, counters = prepare_cases(reviews, segmenter)
    results: dict[str, Any] = {"preprocessing": counters, "examples": []}
    predictions = {}
    for name, lower in (("A", False), ("B", True)):
        model = make_classical("M1", C=2.0, lowercase=lower)
        with threadpool_limits(limits=2), warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            model.fit(frame[COLUMNS], frame.label)
            predictions[name] = {key: model.predict_proba(value) for key, value in cases.items()}
        if name == "A":
            errors = [
                np.max(np.abs(predictions[name][key] - baseline.predict_proba(value)))
                for key, value in cases.items()
            ]
            results["A_vs_delivered_bundle_max_abs"] = float(max(errors))
            if max(errors) > 1e-10:
                raise ValueError("Refitted A does not reproduce the delivered bundle on authored probes.")
    for i, text in enumerate(reviews):
        example: dict[str, Any] = {"authored_text": text, "segmented": {
            key: value.iloc[i].segmented_text for key, value in cases.items()
        }}
        for name in ("A", "B"):
            example[name] = {
                key: {"label": int(p[i].argmax()), "probabilities": p[i].tolist()}
                for key, p in predictions[name].items()
            }
            example[name]["lower_upper_linf"] = float(np.max(np.abs(
                predictions[name]["lower"][i] - predictions[name]["upper"][i]
            )))
        results["examples"].append(example)
    return results


def run_lowercase_study(
    data_dir: Path,
    output: Path,
    *,
    baseline_dir: Path,
    config_path: Path = DEFAULT_STUDY,
    segmenter_config: Path = DEFAULT_CONFIG,
) -> dict[str, Any]:
    """Verify inputs, run D-78 once, and save aggregates separately from private OOF."""
    if output.exists():
        raise FileExistsError("Preserve the previous experiment; choose a new output directory.")
    if not output.resolve().is_relative_to((ROOT / "artifacts/experiments").resolve()):
        raise ValueError("Experiment artifacts must stay under artifacts/experiments.")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config != {
        "version": "m1_lowercase_v1", "model_id": "M1", "C": 2.0, "seed": 42,
        "preprocess_version": "project_light_v2",
        "manifests": ["cv5_row", "gcv5_product", "cv3_row", "gcv3_product"],
        "variants": {"A": False, "B": True}, "perturbations": ["original", "lower", "upper"],
        "synthetic_reviews": ["sản phẩm rất tốt", "tôi bị ngu", "hàng giao nhanh", "máy dùng rất tệ",
                              "điện thoại có màn hình đẹp", "hòa hợp và ủy quyền"],
    }:
        raise ValueError("Unsupported experimental recipe.")
    baseline = load_m1(baseline_dir)
    card = json.loads((baseline_dir / "card.json").read_text(encoding="utf-8"))
    if any(card.get(key) != value for key, value in {
        "model_id": "M1", "C": 2.0, "seed": 42, "train_rows": 14284,
        "preprocess_version": "project_light_v2", "test_evaluated": False,
        "calibration": {"T": 1.0, "applied": False},
    }.items()):
        raise ValueError("Delivered M1 metadata does not match the controlled comparison.")
    g0 = json.loads((ROOT / "reproducibility/week6/g0_evidence.json").read_text(encoding="utf-8"))
    if g0.get("local_requirements_passed") is not True:
        raise ValueError("Verified local G0 requirements are required.")
    identity = _execution_identity(ROOT)
    for package, version in card["execution_identity"]["versions"].items():
        if identity["versions"].get(package) != version:
            raise ValueError("The runtime differs from the delivered M1 environment.")
    frame = prepared_train(data_dir, config_path=segmenter_config)
    segmenter = Segmenter(segmenter_config)
    start = perf_counter()
    cases, preprocessing = prepare_cases(frame.review_text.tolist(), segmenter)
    if not cases["original"][COLUMNS].equals(frame[COLUMNS].reset_index(drop=True)):
        raise ValueError("Live original preprocessing differs from the frozen cache.")
    extra_files = [Path(__file__), ROOT / "scripts/run_m1_lowercase.py", config_path, segmenter_config,
                   ROOT / "src/reviewtrust/models/classical_bundle.py"]
    frozen = {str(path.relative_to(data_dir)): sha256_file(path)
              for path in (data_dir / "manifests").glob("*.json")}
    baseline_hash = sha256_file(baseline_dir / "manifest.json")
    snapshot = {
        "config": config, "execution_identity": identity, **code_identity(),
        "extra_source_hashes": {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in extra_files},
        "dataset_hashes": {**ARCHIVES, **FILES, **UIT_FILES},
        "cache_sha256": sha256_file(data_dir / "interim/segmented_v2.parquet"),
        "baseline_manifest_sha256": baseline_hash,
        "project_parameters": {name: _json_parameter(make_classical("M1", 2.0, lowercase=lower))
                               for name, lower in config["variants"].items()},
    }
    write_once(output / "config.json", json_bytes(snapshot))
    write_once(output / "config.yaml", config_path.read_bytes())
    for name in ("segmenter.yaml", "tone_v1.yaml"):
        source = segmenter_config if name == "segmenter.yaml" else segmenter.tone_table_path
        write_once(output / name, source.read_bytes())
    document: dict[str, Any] = {
        "version": config["version"], "population": "ViSpamReviews Train", "rows": len(frame),
        "labels": ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"],
        "C": 2.0, "seed": 42, "calibration_applied": False, "held_out_evaluated": False,
        "classification_input": "original raw review", "perturbation_order": config["perturbations"],
        "preprocessing": preprocessing, "identity": snapshot, "results": [],
    }
    configure_threadpools()
    for manifest in config["manifests"]:
        report, arrays = evaluate_manifest(
            frame, cases, load_manifest(manifest, directory=data_dir / "manifests"), manifest,
            progress=lambda item: print(json.dumps(item), flush=True),
        )
        hashes = {}
        for name, values in arrays.items():
            buffer = io.BytesIO()
            np.save(buffer, values, allow_pickle=False)
            payload = buffer.getvalue()
            write_once(output / "private" / manifest / f"{name}.npy", payload)
            hashes[name] = hashlib.sha256(payload).hexdigest()
        report["private_probability_sha256"] = hashes
        document["results"].append(report)
        write_once(output / f"{manifest}.json", json_bytes(report))
    document["synthetic"] = _synthetic_study(frame, segmenter, config["synthetic_reviews"], baseline)
    if frozen != {str(path.relative_to(data_dir)): sha256_file(path)
                  for path in (data_dir / "manifests").glob("*.json")}:
        raise RuntimeError("Frozen manifest files changed.")
    load_m1(baseline_dir)
    if sha256_file(baseline_dir / "manifest.json") != baseline_hash:
        raise RuntimeError("The delivered bundle changed.")
    document.update(runtime_seconds=perf_counter() - start, original_cache_matches=True,
                    frozen_manifests_unchanged=True, delivered_bundle_unchanged=True)
    write_once(output / "summary.json", json_bytes(document))
    return document
