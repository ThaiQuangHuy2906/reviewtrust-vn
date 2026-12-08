"""Evaluate N15 or N19 from verified A04 Dev data and fixed I2 artifacts."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import torch

from reviewtrust.aggregation.relevance import aspect_signals, relevance_v1, target_type
from reviewtrust.aggregation.resources import load_product_types
from reviewtrust.data.adjudicated_dev import DevReview, load_eval_dev, verify_adjudicated_dev
from reviewtrust.data.annotation_io import load_annotation_config
from reviewtrust.data.eval_sets import load_eval_manifest, load_swap_manifest, sample_product_order
from reviewtrust.data.storage import json_bytes
from reviewtrust.data.visd4sa import load_visd4sa, verify_visd4sa
from reviewtrust.evaluation.matchgate_dev import evaluate_matchgate_dev
from reviewtrust.insight.evaluation import insight_report
from reviewtrust.insight.evidence import scored_evidence
from reviewtrust.insight.i1 import fit_i1, make_i1, pair_matrix, threshold_pairs
from reviewtrust.insight.i2_artifact import I2Artifact
from reviewtrust.insight.lexicon import apply_i0
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.insight.runtime_budget import read_runtime_budget
from reviewtrust.paths import data_root
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, Segmenter, sha256_file
from reviewtrust.training.registry import code_identity, write_matching

RECEIPT = Path("reproducibility/agreement/dev_adjudication_20261114.json")
BASELINE = Path("reproducibility/metrics/insight_dev.json")
LEXICON = Path("configs/insight/lexicon_v1.yaml")
TYPES = Path("configs/relevance/product_types_v1.yaml")


def main() -> None:
    """Emit only aggregate results. Keep the G2a decisions separate from execution."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("n15", "n19-review", "n19-policy"))
    parser.add_argument("--i2-run", required=True, type=Path)
    parser.add_argument("--baseline-run", type=Path, default=Path("artifacts/insight/baselines_v4_r1"))
    parser.add_argument("--budget", type=Path, help="Reviewed CPU measurement record for the named N15 candidates.")
    parser.add_argument("--runtime-decision", type=Path, help="N15 aggregate result with a selected model.")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = data_root()
    private = verify_adjudicated_dev(data, RECEIPT)
    reviews = load_eval_dev(data, private["aspect"])
    torch.set_num_threads(2)
    i2 = I2Artifact(args.i2_run)
    source = data / "raw/UIT-ViSD4SA"
    verify_visd4sa(source)
    train, dev = (load_visd4sa(source, split) for split in ("train", "dev"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    cache_path = data / "interim/segmented_v2.parquet"
    lexicon = load_reviewed_lexicon(LEXICON)
    if lexicon is None or sha256_file(LEXICON) != baseline["lexicon_sha256"]:
        raise ValueError("Unexpected I0 resource.")
    if sha256_file(cache_path) != baseline["cache_sha256"]:
        raise ValueError("Unexpected I1 training cache.")
    cache = CachedSegmenter(cache_path)
    selected = baseline["selection"]
    i1 = make_i1(selected["C"])

    def cached_features(rows, split):
        return np.asarray([
            [cache.segment(f"uit:{split}:{i}"), project_light_v2(row.text)] for i, row in enumerate(rows)
        ], dtype=object)

    fit_i1(i1, cached_features(train, "train"), pair_matrix([row.pairs for row in train]))
    prior_path = args.baseline_run / f"dev_probabilities_C{selected['C']}.npy"
    if sha256_file(prior_path) != baseline["prediction_sha256_by_C"][str(selected["C"])] or not np.allclose(
        i1.predict_proba(cached_features(dev, "dev")), np.load(prior_path, allow_pickle=False), rtol=0, atol=1e-12,
    ):
        raise ValueError("I1 failed to reproduce the selected B08 run.")

    segmenter = Segmenter()

    def segment(text):
        return segmenter.segment(segmenter.normalize_tone(text))

    def i1_features(texts):
        return np.asarray([[segment(text), text] for text in texts], dtype=object)

    provenance = {
        **code_identity(), "task": args.task, "a04_receipt_sha256": sha256_file(RECEIPT),
        "i1_baseline_sha256": sha256_file(BASELINE), "i2_weights_sha256": i2.weights_sha256,
        "i0_lexicon_sha256": sha256_file(LEXICON),
    }
    if args.task == "n15":
        from dataclasses import asdict

        from reviewtrust.insight.runtime import choose_runtime, runtime_difference

        pool = [row for row in reviews.values() if row.spam_label == 0]
        raw = [row.text for row in pool]
        labels = [row.pairs for row in pool]
        i0_labels = [frozenset(p.pair for p in apply_i0(lexicon, text, segment_clause=segment)) for text in raw]
        i1_labels = threshold_pairs(
            i1.predict_proba(i1_features([project_light_v2(text) for text in raw])), selected["threshold"],
        )
        i2_labels = i2.labels(raw, segmenter)
        values = {
            name: insight_report(labels, predictions) for name, predictions in
            (("I0", i0_labels), ("I1", i1_labels), ("I2", i2_labels))
        }
        i0_f, i1_f, i2_f = (values[name]["pair_micro_f1"] for name in ("I0", "I1", "I2"))
        budget = read_runtime_budget(
            args.budget, i2_weights=i2.weights_sha256, i2_revision=i2.backbone_revision,
            i1_baseline=provenance["i1_baseline_sha256"],
        )
        if args.budget is not None and args.budget.is_file():
            provenance["budget_sha256"] = sha256_file(args.budget)
        decision = choose_runtime(i0_f, i1_f, i2_f, i2_budget_passed=budget.i2_passed)
        report = {
            **provenance, "metrics": values, "candidate_decision": asdict(decision),
            "budget_measured": budget.i2_passed is not None, "budget": asdict(budget),
            "difference": runtime_difference(
                labels, i1_labels if decision.simple == "I1" else i0_labels,
                i2_labels, [row.product_index for row in pool],
            ),
        }
    else:
        if args.runtime_decision is None:
            raise ValueError("N19 needs the N15 candidate identity.")
        runtime = json.loads(args.runtime_decision.read_text(encoding="utf-8"))
        if any(runtime.get(key) != value for key, value in provenance.items() if key.endswith("_sha256")):
            raise ValueError("N19 candidate model provenance differs from N15.")
        model = runtime["candidate_decision"]["selected"]
        if model not in ("I0", "I1", "I2"):
            raise ValueError("The ReviewInsight runtime decision is pending.")
        types = load_product_types(TYPES, allow_draft=args.task == "n19-review")
        order = {key: index for index, key in enumerate(sample_product_order(data)[:10])}
        first_rows: dict[int, DevReview] = {}
        for row in reviews.values():
            first_rows.setdefault(row.product_index, row)
        own = [(entry["row_id"], reviews[entry["row_id"]].product_index, False)
               for entry in load_eval_manifest(data) if entry["subset"] == "dev"]
        swap = [(entry["row_id"], order[entry["target_product_key"]], True)
                for entry in load_swap_manifest(data) if entry["subset"] == "dev"]
        cfg = load_annotation_config(Path("configs/annotation.yaml"))
        candidates = own + swap
        permutation = np.random.default_rng(cfg["match"]["shuffle_seed"]).permutation(len(candidates))
        tasks = [candidates[int(index)] for index in permutation]
        policy = args.task == "n19-policy"
        selected_indices = range(5, 10) if policy else range(5)
        detected_types = {
            index: target_type(first_rows[index].name, first_rows[index].description, types)
            for index in selected_indices
        }
        saved_pairs = {}

        def predict(row, target):
            if row.row_id not in saved_pairs:
                if model == "I0":
                    pairs = apply_i0(lexicon, row.text, segment_clause=segment)
                elif model == "I1":
                    probabilities = i1.predict_proba(i1_features([project_light_v2(row.text)]))[0]
                    pairs = scored_evidence(row.text, probabilities, selected["threshold"],
                                            lambda texts: i1.decision_function(i1_features(texts)))
                else:
                    pairs = i2.evidence(row.text, segmenter)
                saved_pairs[row.row_id] = pairs
            return relevance_v1(
                target, row.text, aspect_signals(row.text, saved_pairs[row.row_id], lexicon, segment), types,
            )

        report = {
            **provenance, "insight_model_id": model, "product_types_sha256": sha256_file(TYPES),
            "evidence_decision": "D-113",
            "n15_result_sha256": sha256_file(args.runtime_decision),
            **evaluate_matchgate_dev(
                reviews, tasks, private["match"], private["type"], detected_types, predict, policy=policy,
            ),
        }
    write_matching(args.output, json_bytes(report))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
