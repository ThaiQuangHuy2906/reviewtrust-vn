"""Calculate exploratory cluster intervals from existing private M1 OOF arrays."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewtrust.data.manifests import FOLD_HASHES
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.evaluation.bootstrap import BootstrapResult, paired_cluster_bootstrap
from reviewtrust.evaluation.metrics import macro_f1, per_class_report
from reviewtrust.training.classical import _execution_identity, prepared_train
from reviewtrust.training.cv import score_predictions
from reviewtrust.training.registry import code_identity


def spam1_f1(labels: Any, predictions: Any) -> float:
    """Use the same fixed-class F1 definition as the original study."""
    return float(per_class_report(labels, predictions)["per_class"]["SPAM-1"]["f1"])


def interval(result: BootstrapResult) -> dict[str, Any]:
    """Keep descriptive intervals, without a post-hoc superiority test."""
    return {
        "B_minus_A": result.estimate,
        "ci95_lower": result.ci_lower,
        "ci95_upper": result.ci_upper,
        "valid_replicates": result.valid_replicates,
        "status": result.status,
    }


def analyze(data_dir: Path, study_dir: Path, output: Path) -> dict[str, Any]:
    """Verify and resample the frozen observations, retaining aggregate results only."""
    if output.exists():
        raise FileExistsError("Preserve the existing uncertainty report.")
    config_path = ROOT / "configs/experiments/m1_lowercase_bootstrap_v1.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if config != {
        "version": "m1_lowercase_bootstrap_v1", "replicates": 2000, "seed": 2026,
        "clusters": "product_group", "direction": "B_minus_A", "metrics": ["macro_f1", "spam1_f1"],
    }:
        raise ValueError("Unsupported uncertainty recipe.")
    payload = (study_dir / "summary.json").read_bytes()
    source_hash = hashlib.sha256(payload).hexdigest()
    original_check = json.loads(
        (ROOT / "reproducibility/experiments/m1_lowercase_validation.json").read_text(encoding="utf-8")
    )
    if source_hash != original_check["summary_sha256"]:
        raise ValueError("The source study differs from the verified snapshot.")
    study = json.loads(payload)
    if {item["manifest"] for item in study["results"]} != set(FOLD_HASHES) or len(study["results"]) != 4:
        raise ValueError("All four registered OOF comparisons are required.")
    frame = prepared_train(data_dir)
    results = []
    for report in study["results"]:
        manifest = report["manifest"]
        predictions = {}
        for name in ("A", "B"):
            path = study_dir / "private" / manifest / f"{name}.npy"
            if hashlib.sha256(path.read_bytes()).hexdigest() != report["private_probability_sha256"][name]:
                raise ValueError("The saved OOF fingerprint differs.")
            p = np.load(path, allow_pickle=False)
            if p.shape != (14284, 3, 4) or not np.isfinite(p).all():
                raise ValueError("Invalid private OOF array.")
            predictions[name] = p[:, 0].argmax(axis=1)
            if score_predictions(frame.label, predictions[name], p[:, 0]) != report["models"][name]["original"]:
                raise ValueError("Original OOF metrics differ from the study.")
        item: dict[str, Any] = {"manifest": manifest, "manifest_sha256": FOLD_HASHES[manifest]}
        for metric_name, metric in (("macro_f1", macro_f1), ("spam1_f1", spam1_f1)):
            boot = paired_cluster_bootstrap(
                frame.label.to_numpy(), predictions["B"], predictions["A"],
                frame.product_group.to_numpy(), metric,
                n=config["replicates"], seed=config["seed"],
            )
            item[metric_name] = interval(boot)
            print(json.dumps({"manifest": manifest, "metric": metric_name, **item[metric_name]}), flush=True)
        results.append(item)
    document = {
        "config": config, "date": "2026-11-11", "source_summary_sha256": source_hash,
        "rows": len(frame), "clusters": int(frame.product_group.nunique()),
        "source_predictions_refitted": False, "held_out_evaluated": False,
        "exploratory": True, "multiple_comparison_adjustment": False,
        "interpretation": "Percentile intervals conditional on existing pooled OOF models; no superiority test.",
        "execution_identity": _execution_identity(ROOT), **code_identity(),
        "analysis_source_hashes": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (Path(__file__), config_path, ROOT / "src/reviewtrust/evaluation/bootstrap.py")
        },
        "results": results,
    }
    write_once(output, json_bytes(document))
    return document


def main() -> int:
    """Print safe aggregate progress; keep third-party private inputs out of errors."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--study", type=Path, default=ROOT / "artifacts/experiments/m1_lowercase_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "reproducibility/metrics/m1_lowercase_bootstrap_v1.json")
    args = parser.parse_args()
    try:
        analyze(args.data, args.study, args.output)
    except Exception as exc:  # noqa: BLE001 -- estimator exceptions can contain corpus text.
        print(f"Uncertainty analysis stopped ({type(exc).__name__}); private rows were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
