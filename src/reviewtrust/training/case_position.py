"""D-79: a separate M1 lowercase-position study with immutable D-78 controls."""

import hashlib
import io
import json
import re
import warnings
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits  # type: ignore[import-untyped]

from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.evaluation.metrics import macro_f1, per_class_report
from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import load_m1
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import Segmenter, sha256_file
from reviewtrust.training.classical import _execution_identity, prepared_train
from reviewtrust.training.cv import score_predictions
from reviewtrust.training.lowercase import COLUMNS, ROOT, _feature_counts, case_stability
from reviewtrust.training.registry import code_identity
from reviewtrust.training.threading import configure_threadpools

VIEWS = ("original", "lower", "upper", "mixed")
ARMS = ("A", "B", "C")
PAIRS = ((0, 1), (0, 2), (0, 3), (1, 2))
CONFIG = ROOT / "configs/experiments/m1_case_position_v1.yaml"


def validate_control(study: dict[str, Any], reference: dict[str, Any]) -> None:
    """Accept a fresh replay by scientific identity, without pinning wall-clock fields."""
    keys = ("version", "rows", "C", "seed", "labels", "calibration_applied", "held_out_evaluated")
    if (any(study.get(key) != reference[key] for key in keys)
        or {item["manifest"] for item in study["results"]} != set(FOLD_HASHES)
        or len(study["results"]) != len(FOLD_HASHES)):
        raise ValueError("The A/B control recipe differs from the published study.")
    expected = {item["manifest"]: item for item in reference["results"]}
    for item in study["results"]:
        if (item["manifest_sha256"] != FOLD_HASHES[item["manifest"]]
            or any(item["models"][arm]["original"] != expected[item["manifest"]]["models"][arm]["original"]
                   for arm in ("A", "B"))):
            raise ValueError("The A/B control metrics differ from the published study.")


def mixed_case(text: str) -> str:
    """Change only case, alternating whitespace words, keeping their order and spaces."""
    index = -1

    def replace(match: re.Match[str]) -> str:
        nonlocal index
        index += 1
        return match[0].upper() if index % 2 == 0 else match[0].lower()

    return re.sub(r"\S+", replace, text)


def raw_views(texts: list[str]) -> dict[str, list[str]]:
    """Build deterministic case-only stress inputs from original raw strings."""
    if not texts or any(not isinstance(text, str) or not text.strip() for text in texts):
        raise ValueError("Usable raw texts are required.")
    return {"original": texts, "lower": [s.lower() for s in texts],
            "upper": [s.upper() for s in texts], "mixed": [mixed_case(s) for s in texts]}


def prepare_views(
    texts: list[str], segmenter: Any, *, lower_before_segment: bool = False,
) -> dict[str, Any]:
    """Keep char light text intact; optionally lower only the M1 word-path input."""
    result = {}
    memo: dict[str, str] = {}
    for view, strings in raw_views(texts).items():
        light = [project_light_v2(s) for s in strings]
        segmented = []
        for text in light:
            prepared = segmenter.normalize_tone(text.lower() if lower_before_segment else text)
            if prepared not in memo:
                memo[prepared] = segmenter.segment(prepared)
            segmented.append(memo[prepared])
        if any(not a.strip() or not b.strip() for a, b in zip(light, segmented, strict=True)):
            raise ValueError("A case view became unusable.")
        result[view] = pd.DataFrame({"light_text": light, "segmented_text": segmented})
    return result


def evaluate_position(
    frame: Any, views: dict[str, dict[str, Any]], mapping: dict[str, int], manifest: str,
    *, progress: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fit original text within each fold and score aligned A/B/C validation views."""
    row_ids = [f"train:{i}" for i in range(len(frame))]
    if (manifest not in FOLD_HASHES or frame.row_id.tolist() != row_ids
        or not frame.split.eq("train").all() or not frame.label.isin(range(4)).all()
        or set(mapping) != set(row_ids) or set(views) != set(ARMS)
        or any(set(views[a]) != set(VIEWS) or any(len(v) != len(frame) for v in views[a].values()) for a in ARMS)
        or not views["A"]["original"].equals(frame[COLUMNS].reset_index(drop=True))
        or any(not views["B"][v].equals(views["A"][v]) for v in VIEWS)):
        raise ValueError("Complete aligned Train rows and case views are required.")
    folds = np.asarray([mapping[key] for key in row_ids])
    count = 5 if "5" in manifest else 3
    if set(folds.tolist()) != set(range(count)):
        raise ValueError("Incomplete frozen folds.")
    y = np.asarray(frame.label, dtype=np.int64)
    arrays = {a: np.full((len(frame), len(VIEWS), 4), np.nan) for a in ARMS}
    reports: dict[str, Any] = {a: {"folds": [], "features": []} for a in ARMS}
    configure_threadpools()
    for fold in range(count):
        fit, score = np.flatnonzero(folds != fold), np.flatnonzero(folds == fold)
        if manifest.startswith("gcv") and (
            "product_group" not in frame
            or set(frame.iloc[fit].product_group) & set(frame.iloc[score].product_group)
        ):
            raise ValueError("Product groups must be disjoint.")
        if set(y[fit]) != set(range(4)):
            raise ValueError("All classes are required in fitting rows.")
        for arm in ARMS:
            started = perf_counter()
            model = make_classical("M1", C=2.0, lowercase=arm != "A")
            with threadpool_limits(limits=2), warnings.catch_warnings():
                warnings.simplefilter("error", ConvergenceWarning)
                model.fit(views[arm]["original"].iloc[fit], y[fit])
                for index, view in enumerate(VIEWS):
                    arrays[arm][score, index] = model.predict_proba(views[arm][view].iloc[score])
                features = _feature_counts(model, views[arm]["lower"].iloc[score], views[arm]["upper"].iloc[score])
            p = arrays[arm][score, 0]
            report = score_predictions(y[score], p.argmax(axis=1), p)
            report.update(fold=fold, fitting_rows=len(fit), scoring_rows=len(score),
                          runtime_seconds=perf_counter() - started,
                          iterations=model.named_steps["classifier"].n_iter_.tolist())
            reports[arm]["folds"].append(report)
            reports[arm]["features"].append(features)
            if progress is not None:
                progress({"manifest": manifest, "fold": fold, "arm": arm, "macro_f1": report["macro_f1"]})
    raw = raw_views(frame.review_text.tolist())
    for arm in ARMS:
        p = arrays[arm]
        if not np.isfinite(p).all() or not np.allclose(p.sum(axis=2), 1):
            raise RuntimeError("Incomplete or invalid OOF predictions.")
        reports[arm]["original"] = score_predictions(y, p[:, 0].argmax(axis=1), p[:, 0])
        reports[arm]["perturbed_quality"] = {
            view: score_predictions(y, p[:, index].argmax(axis=1), p[:, index])
            for index, view in enumerate(VIEWS) if index
        }
        reports[arm]["stability"] = {
            f"{VIEWS[i]}_vs_{VIEWS[j]}": case_stability(
                p[:, i], p[:, j], np.array([a != b for a, b in zip(raw[VIEWS[i]], raw[VIEWS[j]], strict=True)])
            ) for i, j in PAIRS
        }
        feature_reports = reports[arm].pop("features")
        reports[arm]["feature_differences_lower_upper"] = {
            key: sum(f[key] for f in feature_reports) for key in feature_reports[0]
        }
    return {"manifest": manifest, "manifest_sha256": FOLD_HASHES[manifest], "models": reports}, arrays


def _spam1_f1(y: Any, p: Any) -> float:
    return float(per_class_report(y, p)["per_class"]["SPAM-1"]["f1"])


def _authored_probes(
    frame: Any, full_views: dict[str, dict[str, Any]], segmenter: Any,
    reviews: list[str], baseline: Any,
) -> list[dict[str, Any]]:
    normal = prepare_views(reviews, segmenter)
    lowered = prepare_views(reviews, segmenter, lower_before_segment=True)
    views = {"A": normal, "B": normal, "C": lowered}
    examples: list[dict[str, Any]] = [{"authored_text": text, "models": {}} for text in reviews]
    for arm in ARMS:
        model = make_classical("M1", C=2.0, lowercase=arm != "A")
        with threadpool_limits(limits=2), warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            model.fit(full_views[arm]["original"], frame.label)
            for view in VIEWS:
                probabilities = model.predict_proba(views[arm][view])
                if arm == "A" and not np.allclose(probabilities, baseline.predict_proba(views[arm][view]), rtol=0, atol=1e-10):
                    raise ValueError("Authored A probes differ from the delivered bundle.")
                for index, p in enumerate(probabilities):
                    label = int(p.argmax())
                    state = "SPAM_TOP" if label else ("NO_SPAM_TOP" if p[0] >= 0.5 else "MIXED_EVIDENCE")
                    examples[index]["models"].setdefault(arm, {})[view] = {
                        "probabilities": p.tolist(), "label": label, "decision_state_on_raw_p": state,
                        "segmented_text": views[arm][view].iloc[index].segmented_text,
                    }
    return examples


def run_position_study(data_dir: Path, output: Path, *, control: Path | None = None) -> dict[str, Any]:
    """Run a new study, verifying D-78 parity and preserving all historical inputs."""
    if output.exists():
        raise FileExistsError("Preserve the previous study; choose a new output directory.")
    if not output.resolve().is_relative_to((ROOT / "artifacts/experiments").resolve()):
        raise ValueError("Private experiment output must stay under artifacts/experiments.")
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if (config["version"] != "m1_case_position_v1" or config["model_id"] != "M1"
        or config["mixed_policy"] != "even_whitespace_words_upper_odd_lower_v1"
        or config["C"] != 2 or config["seed"] != 42
        or config["manifests"] != ["cv5_row", "gcv5_product", "cv3_row", "gcv3_product"]
        or config["views"] != list(VIEWS)
        or config["variants"] != {"A": {"tfidf_lowercase": False, "lower_before_segment": False},
                                  "B": {"tfidf_lowercase": True, "lower_before_segment": False},
                                  "C": {"tfidf_lowercase": True, "lower_before_segment": True}}
        or config["bootstrap"] != {"replicates": 2000, "seed": 2026, "contrast": "C_minus_B"}):
        raise ValueError("Unsupported case-position recipe.")
    source = control or ROOT / "artifacts/experiments/m1_lowercase_v1"
    if not source.resolve().is_relative_to((ROOT / "artifacts/experiments").resolve()):
        raise ValueError("Private A/B controls must stay under artifacts/experiments.")
    old_payload = (source / "summary.json").read_bytes()
    check = json.loads((ROOT / "reproducibility/experiments/m1_lowercase_validation.json").read_text(encoding="utf-8"))
    reference_payload = (ROOT / "reproducibility/metrics/m1_lowercase_v1.json").read_bytes()
    if hashlib.sha256(reference_payload).hexdigest() != check["summary_sha256"]:
        raise ValueError("The published D-78 reference changed.")
    old = json.loads(old_payload)
    validate_control(old, json.loads(reference_payload))
    identity = _execution_identity(ROOT)
    if identity != old["identity"]["execution_identity"]:
        raise ValueError("The A/B training environment or source identity changed.")
    frame = prepared_train(data_dir)
    baseline_dir = ROOT / "models/baseline_m1_week6"
    baseline = load_m1(baseline_dir)
    baseline_hash = sha256_file(baseline_dir / "manifest.json")
    if baseline_hash != old["identity"]["baseline_manifest_sha256"]:
        raise ValueError("The delivered bundle differs from the original experiment.")
    frozen = {p.name: sha256_file(p) for p in (data_dir / "manifests").glob("*.json")}
    started = perf_counter()
    segmenter = Segmenter()
    normal = prepare_views(frame.review_text.tolist(), segmenter)
    if not normal["original"].equals(frame[COLUMNS].reset_index(drop=True)):
        raise ValueError("Live original preprocessing differs from the frozen cache.")
    lowered = prepare_views(frame.review_text.tolist(), segmenter, lower_before_segment=True)
    views = {"A": normal, "B": normal, "C": lowered}
    extra = [Path(__file__), CONFIG, ROOT / "scripts/run_m1_case_position.py",
             ROOT / "src/reviewtrust/training/lowercase.py", ROOT / "src/reviewtrust/evaluation/bootstrap.py"]
    snapshot = {"config": config, "execution_identity": identity, **code_identity(), "device": "cpu",
                "source_summary_sha256": hashlib.sha256(old_payload).hexdigest(),
                "extra_source_hashes": {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in extra},
                "baseline_manifest_sha256": baseline_hash}
    write_once(output / "config.json", json_bytes(snapshot))
    write_once(output / "config.yaml", CONFIG.read_bytes())
    document: dict[str, Any] = {"version": config["version"], "identity": snapshot, "rows": len(frame),
        "C": 2.0, "seed": 42, "calibration_applied": False, "held_out_evaluated": False,
        "view_order": list(VIEWS), "labels": old["labels"], "results": []}
    configure_threadpools()
    for manifest in config["manifests"]:
        report, arrays = evaluate_position(frame, views, load_manifest(manifest, directory=data_dir / "manifests"),
                                          manifest, progress=lambda item: print(json.dumps(item), flush=True))
        old_report = next(r for r in old["results"] if r["manifest"] == manifest)
        report["D78_control_max_abs"] = {}
        for arm in ("A", "B"):
            path = source / "private" / manifest / f"{arm}.npy"
            if sha256_file(path) != old_report["private_probability_sha256"][arm]:
                raise ValueError("An original OOF array changed.")
            previous = np.load(path, allow_pickle=False)
            delta = float(np.max(np.abs(arrays[arm][:, :3] - previous)))
            if delta > 1e-10:
                raise ValueError("A/B no longer reproduce the original controlled experiment.")
            report["D78_control_max_abs"][arm] = delta
        hashes = {}
        for arm in ARMS:
            buffer = io.BytesIO()
            np.save(buffer, arrays[arm], allow_pickle=False)
            payload = buffer.getvalue()
            write_once(output / "private" / manifest / f"{arm}.npy", payload)
            hashes[arm] = hashlib.sha256(payload).hexdigest()
        report["private_probability_sha256"] = hashes
        report["C_minus_B_bootstrap"] = {}
        for metric_name, metric in (("macro_f1", macro_f1), ("spam1_f1", _spam1_f1)):
            result = paired_cluster_bootstrap(frame.label.to_numpy(), arrays["C"][:, 0].argmax(axis=1),
                arrays["B"][:, 0].argmax(axis=1), frame.product_group.to_numpy(), metric,
                n=config["bootstrap"]["replicates"], seed=config["bootstrap"]["seed"])
            report["C_minus_B_bootstrap"][metric_name] = {"estimate": result.estimate,
                "ci95_lower": result.ci_lower, "ci95_upper": result.ci_upper,
                "valid_replicates": result.valid_replicates, "status": result.status}
        write_once(output / f"{manifest}.json", json_bytes(report))
        document["results"].append(report)
    document["synthetic"] = _authored_probes(frame, views, segmenter, config["synthetic_reviews"], baseline)
    load_m1(baseline_dir)
    if sha256_file(baseline_dir / "manifest.json") != baseline_hash or frozen != {
        p.name: sha256_file(p) for p in (data_dir / "manifests").glob("*.json")
    } or (source / "summary.json").read_bytes() != old_payload:
        raise RuntimeError("A historical artifact changed.")
    document.update(runtime_seconds=perf_counter() - started, original_cache_matches=True,
                    historical_artifacts_unchanged=True, exploratory_intervals=True)
    write_once(output / "summary.json", json_bytes(document))
    return document
