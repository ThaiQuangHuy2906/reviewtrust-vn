"""D-81: finite Train-only 2x2 case/weight study with immutable fold transactions."""

import hashlib
import json
import subprocess
import warnings
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np
import yaml
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]

from reviewtrust.constants import LABELS
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.manifests import FOLD_HASHES, canonical_sha256, load_manifest
from reviewtrust.data.storage import json_bytes
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.evaluation.case_weight import feature_diagnostics, summarize
from reviewtrust.evaluation.metrics import macro_f1, per_class_report
from reviewtrust.models.classical_bundle import load_m1
from reviewtrust.models.m1_experimental import RawM1Adapter, make_experimental
from reviewtrust.text.segment import Segmenter, sha256_file
from reviewtrust.training.case_position import PAIRS, VIEWS, raw_views
from reviewtrust.training.classical import _execution_identity, prepared_train
from reviewtrust.training.cv import score_predictions
from reviewtrust.training.registry import code_identity, save_predictions, verify_predictions, write_matching
from reviewtrust.training.threading import configure_threadpools

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "configs/experiments/m1_case_weight_v1.yaml"
CONFIG_HASH = "3cf743dea2a3045c5de76a934b8bab6fc7e8fe4b8b8ba1130e81c237204a88be"
ARMS = ("A_none", "A_balanced", "C_none", "C_balanced")
COLUMNS = ["light_text", "segmented_text"]


def validate_config(config: Any) -> None:
    """Reject any drift from the configuration registered before fitting."""
    if not isinstance(config, dict) or canonical_sha256(config) != CONFIG_HASH:
        raise ValueError("Unsupported D-81 configuration.")


def _validated_folds(frame: Any, views: Any, mapping: Any, manifest: str) -> Any:
    ids = [f"train:{i}" for i in range(len(frame))]
    if (manifest not in FOLD_HASHES or not len(frame) or frame.row_id.tolist() != ids
        or not frame.split.eq("train").all() or not frame.label.isin(range(4)).all()
        or set(mapping) != set(ids) or any(type(v) is not int for v in mapping.values())
        or set(views) != {"A", "C"}
        or any(set(v) != set(VIEWS) or any(len(x) != len(frame) for x in v.values()) for v in views.values())
        or not views["A"]["original"][COLUMNS].equals(frame[COLUMNS].reset_index(drop=True))):
        raise ValueError("Complete aligned Train rows and views are required.")
    folds = np.asarray([mapping[key] for key in ids])
    count = 5 if "5" in manifest else 3
    if set(folds.tolist()) != set(range(count)):
        raise ValueError("Incomplete scoring folds.")
    expected_raw = raw_views(frame.review_text.tolist())
    if any(view.display_text.tolist() != expected_raw[name]
           for policy in views.values() for name, view in policy.items()):
        raise ValueError("Case views do not preserve row alignment.")
    for fold in range(count):
        fit, score = frame[folds != fold], frame[folds == fold]
        if set(fit.label) != set(range(4)):
            raise ValueError("Every fitting partition requires all four classes.")
        if manifest.startswith("gcv") and set(fit.product_group) & set(score.product_group):
            raise ValueError("Product groups must be disjoint.")
    return folds


def _check_arrays(p: Any, oov: Any, rows: int) -> None:
    if (p.shape != (rows, 4, 4) or not np.isfinite(p).all() or np.any((p < 0) | (p > 1))
        or not np.allclose(p.sum(axis=2), 1, rtol=0, atol=1e-8)
        or oov.shape != (rows, 2) or not np.isfinite(oov).all() or np.any((oov < 0) | (oov > 1))):
        raise ValueError("Invalid or incomplete OOF arrays.")


def _read_job(directory: Path, identity: dict[str, Any], rows: int) -> tuple[Any, Any, Any]:
    payload = (directory / "result.json").read_bytes()
    if hashlib.sha256(payload).hexdigest() != (directory / "result.sha256").read_text().strip():
        raise ValueError("Fold result fingerprint differs.")
    result = json.loads(payload)
    if result["identity"] != identity:
        raise ValueError("Fold result identity differs.")
    hashes = verify_predictions("arrays", directory=directory)
    if hashes != result["array_hashes"] or set(hashes) != {"probabilities.npy", "oov.npy"}:
        raise ValueError("Fold array fingerprint differs.")
    p = np.load(directory / "arrays/probabilities.npy", allow_pickle=False)
    oov = np.load(directory / "arrays/oov.npy", allow_pickle=False)
    _check_arrays(p, oov, rows)
    return result["report"], p, oov


def evaluate_manifest(
    frame: Any, views: dict[str, Any], mapping: dict[str, int], manifest: str,
    directory: Path, identity: dict[str, Any], *, progress: Any = None, probes: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fit each original fitting partition once and resume only verified completed jobs."""
    folds = _validated_folds(frame, views, mapping, manifest)
    local_identity = {
        **identity, "manifest": manifest, "mapping_hash": canonical_sha256(mapping),
        "frame_hash": hashlib.sha256(json_bytes(frame[["row_id", "label", "product_group"]].values.tolist())).hexdigest(),
        "views_hash": {a: {v: hashlib.sha256(json_bytes(x[COLUMNS].values.tolist())).hexdigest()
                            for v, x in items.items()} for a, items in views.items()},
    }
    write_matching(directory / manifest / "identity.json", json_bytes(local_identity))
    arrays = {a: np.full((len(frame), 4, 4), np.nan) for a in ARMS}
    oovs = {a: np.full((len(frame), 2), np.nan) for a in ARMS}
    reports: dict[str, Any] = {a: [] for a in ARMS}
    y = frame.label.to_numpy(dtype=np.int64)
    configure_threadpools()
    for fold in sorted(set(folds)):
        fit, score = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        for arm in ARMS:
            policy, weight = arm.split("_")
            job = directory / manifest / arm / f"fold-{fold}"
            job_identity = {**local_identity, "arm": arm, "fold": int(fold)}
            if (job / "result.json").exists():
                report, p, oov = _read_job(job, job_identity, len(score))
            else:
                if job.exists():
                    raise ValueError("Incomplete fold transaction; retain evidence, no automatic extra fit.")
                write_matching(job / "started.json", json_bytes(job_identity))
                started = perf_counter()
                model = make_experimental(policy, balanced=weight == "balanced")
                caught: list[Any] = []
                try:
                    with threadpool_limits(limits=2), warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        model.fit(views[policy]["original"].iloc[fit][COLUMNS], y[fit])
                        if any(issubclass(w.category, ConvergenceWarning) for w in caught):
                            raise ValueError("Logistic regression did not converge.")
                        classifier = model.named_steps["classifier"]
                        if classifier.classes_.tolist() != [0, 1, 2, 3]:
                            raise ValueError("Classifier class order differs.")
                        fit_seconds = perf_counter() - started
                        scored = {v: views[policy][v].iloc[score][COLUMNS] for v in VIEWS}
                        p = np.stack([model.predict_proba(scored[v]) for v in VIEWS], axis=1)
                        predict_seconds = perf_counter() - started - fit_seconds
                        features, oov = feature_diagnostics(model, scored)
                        probe_p = None if probes is None or manifest != "cv5_row" or fold != 0 else {
                            v: model.predict_proba(probes[policy][v][COLUMNS]).tolist() for v in VIEWS
                        }
                    _check_arrays(p, oov, len(score))
                    counts = np.bincount(y[fit], minlength=4)
                    report = {
                        **score_predictions(y[score], p[:, 0].argmax(axis=1), p[:, 0]),
                        "fold": int(fold), "fitting_rows": len(fit), "scoring_rows": len(score),
                        "fitting_class_counts": counts.tolist(),
                        "fitting_class_weights": (len(fit) / (4 * counts)).tolist() if weight == "balanced" else [1.0] * 4,
                        "iterations": classifier.n_iter_.tolist(), "warnings": [w.category.__name__ for w in caught],
                        "converged": True, "status": "complete", "fit_seconds": fit_seconds,
                        "predict_four_views_seconds": predict_seconds, "runtime_seconds": perf_counter() - started,
                        "features": features, "authored_probe_probabilities": probe_p,
                    }
                    hashes = save_predictions("arrays", directory=job, probabilities=p, oov=oov)
                    payload = json_bytes({"identity": job_identity, "report": report, "array_hashes": hashes})
                    write_matching(job / "result.sha256", (hashlib.sha256(payload).hexdigest() + "\n").encode())
                    write_matching(job / "result.json", payload)
                except Exception as exc:
                    write_matching(job / "failure.json", json_bytes({"exception_type": type(exc).__name__,
                                   "warning_categories": [w.category.__name__ for w in caught],
                                   "status": "failed_or_interrupted", "extra_fit_permitted": False}))
                    raise
            arrays[arm][score], oovs[arm][score] = p, oov
            reports[arm].append(report)
            if progress is not None:
                progress({"manifest": manifest, "fold": int(fold), "arm": arm, "status": "verified_complete",
                          "macro_f1": report["macro_f1"]})
    result: dict[str, Any] = {"manifest": manifest, "manifest_sha256": FOLD_HASHES[manifest], "models": {}}
    raw = raw_views(frame.review_text.tolist())
    for arm in ARMS:
        _check_arrays(arrays[arm], oovs[arm], len(frame))
        scores = [r["macro_f1"] for r in reports[arm]]
        result["models"][arm] = {**summarize(frame, arrays[arm], oovs[arm], raw),
                                 "folds": reports[arm], "fold_macro_f1_mean_descriptive": float(np.mean(scores)),
                                 "fold_macro_f1_sd_descriptive": float(np.std(scores, ddof=1))}
    return result, arrays


def _bootstrap(frame: Any, arrays: Any, config: Any) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for contrast in config["contrasts"]:
        a, b = contrast.split("-")
        result[contrast] = {}
        for name, metric in (("macro_f1", macro_f1),
                             ("spam1_f1", lambda y, p: per_class_report(y, p)["per_class"]["SPAM-1"]["f1"])):
            boot = paired_cluster_bootstrap(frame.label, arrays[a][:, 0].argmax(axis=1),
                                           arrays[b][:, 0].argmax(axis=1), frame.product_group,
                                           metric, n=config["replicates"], seed=config["seed"])
            result[contrast][name] = {"estimate": boot.estimate, "ci95_lower": boot.ci_lower,
                                     "ci95_upper": boot.ci_upper, "valid_replicates": boot.valid_replicates,
                                     "status": boot.status}
    return result


def _controls(manifest: str, arrays: Any, result: Any, source: Path, reference: Any, classical: Any) -> Any:
    item = next(r for r in reference["results"] if r["manifest"] == manifest)
    checks: dict[str, Any] = {}
    for arm, old in (("A_none", "A"), ("C_none", "C")):
        path = source / "private" / manifest / f"{old}.npy"
        if sha256_file(path) != item["private_probability_sha256"][old]:
            raise ValueError("D-79 control fingerprint differs.")
        expected = np.load(path, allow_pickle=False)
        if expected.shape != arrays[arm].shape or not np.isfinite(expected).all():
            raise ValueError("D-79 control shape differs.")
        delta = float(np.max(np.abs(expected - arrays[arm])))
        if delta > 1e-10 or abs(result["models"][arm]["original"]["macro_f1"] - item["models"][old]["original"]["macro_f1"]) > 1e-12:
            raise ValueError("D-79 control predictions or metric differ.")
        checks[arm] = {"probability_max_abs": delta, "passed": True}
    matches = [r for r in classical["results"] if r["model_id"] == "M1w" and r["C"] == 2 and r["manifest"] == manifest]
    if matches:
        current = result["models"]["A_balanced"]["original"]
        old_metrics = matches[0]["pooled"]
        if current["confusion_counts"] != old_metrics["confusion_counts"] or any(
            abs(current[k] - old_metrics[k]) > 1e-12 for k in ("macro_f1", "nll", "brier", "ece15_top")
        ):
            raise ValueError("Historical M1w control differs.")
        checks["A_balanced"] = {"historical_M1w_C2": "matched"}
    else:
        checks["A_balanced"] = {"historical_M1w_C2": "not_available_for_this_manifest"}
    return checks


def run_study(data: Path, output: Path) -> dict[str, Any]:
    """Verify sources before fitting and keep all row-level arrays under ignored artifacts."""
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    validate_config(config)
    output = output.resolve()
    if not output.is_relative_to(ROOT / "artifacts/experiments") or subprocess.run(
        ["git", "check-ignore", "--quiet", str(output)], cwd=ROOT, check=False,
    ).returncode != 0:
        raise ValueError("Private output must be ignored under artifacts/experiments.")
    baseline = ROOT / "models/baseline_m1_week6"
    if sha256_file(baseline / "manifest.json") != "9c7d990c280a8d2a2a64df807da499b2d678ee77cd5253ceaa222f2ade494066":
        raise ValueError("Delivered baseline fingerprint differs.")
    load_m1(baseline)
    g0 = json.loads((ROOT / "reproducibility/week6/g0_evidence.json").read_text(encoding="utf-8"))
    if g0.get("local_requirements_passed") is not True:
        raise ValueError("Local G0 evidence is missing.")
    source = ROOT / "artifacts/experiments/m1_case_position_verified_v1"
    reference_path = ROOT / "reproducibility/metrics/m1_case_position_v1.json"
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    if (source / "summary.json").read_bytes() != reference_path.read_bytes():
        raise ValueError("The verified D-79 summary differs from the public reference.")
    classical_path = ROOT / "reproducibility/metrics/classical_cv.json"
    classical = json.loads(classical_path.read_text(encoding="utf-8"))
    execution = _execution_identity(ROOT)
    if execution["versions"] != reference["identity"]["execution_identity"]["versions"]:
        raise ValueError("Control dependency versions differ.")
    sources = [*sorted((ROOT / "src/reviewtrust").rglob("*.py")), ROOT / "scripts/run_m1_case_weight.py",
               CONFIG, ROOT / "configs/text/segmenter.yaml", ROOT / "configs/text/tone_v1.yaml", ROOT / "requirements.lock"]
    identity = {"config": config, "config_sha256": CONFIG_HASH, "execution": execution,
                "source_hashes": {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in sources},
                "dataset_hashes": {"archives": ARCHIVES, "files": FILES, "uit": UIT_FILES},
                "fold_hashes": FOLD_HASHES, "D79_summary_sha256": sha256_file(reference_path),
                "classical_summary_sha256": sha256_file(classical_path), "device": "cpu", "seed": 42}
    write_matching(output / "identity.json", json_bytes(identity))
    if not (output / "provenance.json").exists():
        write_matching(output / "provenance.json", json_bytes(code_identity()))
    for path in sources:
        write_matching(output / "source" / path.relative_to(ROOT), path.read_bytes())
    frame = prepared_train(data, ROOT / "configs/text/segmenter.yaml")
    segmenter = Segmenter()
    started = perf_counter()
    print('Preparing verified Train case views.', flush=True)
    views, probes = {}, {}
    for policy in ("A", "C"):
        adapter = RawM1Adapter(policy, segmenter)
        views[policy] = {v: adapter.prepare(t) for v, t in raw_views(frame.review_text.tolist()).items()}
        probes[policy] = {v: adapter.prepare(t) for v, t in raw_views(config["probes"]["texts"]).items()}
    if not views["A"]["original"][COLUMNS].equals(frame[COLUMNS].reset_index(drop=True)):
        raise ValueError("Original raw preprocessing differs from the pinned cache.")
    upstream = {a: {f"{VIEWS[i]}_vs_{VIEWS[j]}": {
        col: int((items[VIEWS[i]][col].str.lower() != items[VIEWS[j]][col].str.lower()).sum())
        for col in ("light_text", "word_input", "tone_text", "segmented_text")}
        for i, j in PAIRS} for a, items in views.items()}
    results = []
    for manifest in config["manifests"]:
        mapping = load_manifest(manifest, directory=data / "manifests")
        report, arrays = evaluate_manifest(frame, views, mapping, manifest, output / "folds", identity,
                                          probes=probes, progress=lambda item: print(json.dumps(item), flush=True))
        report["controls"] = _controls(manifest, arrays, report, source, reference, classical)
        hashes = save_predictions(manifest, directory=output / "private", **arrays)
        report["private_probability_sha256"] = hashes
        boot_path = output / f"{manifest}_bootstrap.json"
        if boot_path.exists():
            payload = boot_path.read_bytes()
            if hashlib.sha256(payload).hexdigest() != boot_path.with_suffix(".sha256").read_text().strip():
                raise ValueError("Bootstrap fingerprint differs.")
            report["bootstrap"] = json.loads(payload)
        else:
            print(f"Bootstrap: {manifest}", flush=True)
            report["bootstrap"] = _bootstrap(frame, arrays, config["bootstrap"])
            payload = json_bytes(report["bootstrap"])
            write_matching(boot_path.with_suffix(".sha256"), (hashlib.sha256(payload).hexdigest() + "\n").encode())
            write_matching(boot_path, payload)
        write_matching(output / f"{manifest}.json", json_bytes(report))
        results.append(report)
    document = {
        "version": config["version"], "identity": identity,
        "provenance": json.loads((output / "provenance.json").read_text(encoding="utf-8")),
        "rows": len(frame), "product_groups": int(frame.product_group.nunique()), "labels": list(LABELS),
        "views": list(VIEWS), "fit_count": sum(len(r["models"][a]["folds"]) for r in results for a in ARMS),
        "full_train_fits": 0, "held_out_evaluated": False, "calibration_applied": False,
        "original_cache_matches": True, "upstream_differences_modulo_lowercase": upstream,
        "results": results, "authored_probe_texts": config["probes"]["texts"],
        "historical_comparator": {"model_id": "M2w", "C": 0.5,
            "results": [r for r in classical["results"] if r["model_id"] == "M2w" and r["C"] == 0.5]},
        "runtime_seconds_sum_jobs": sum(f["runtime_seconds"] for r in results for a in ARMS for f in r["models"][a]["folds"]),
    }
    if document["fit_count"] != 64:
        raise ValueError("The finite study is incomplete.")
    write_matching(output / "summary.json", json_bytes(document))
    print(json.dumps({"status": "complete", "fits": 64, "invocation_seconds": perf_counter() - started}), flush=True)
    return document
