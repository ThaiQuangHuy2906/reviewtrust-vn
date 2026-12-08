"""Score evidence clauses on hash-verified UIT Dev without exporting predictions."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from numpy.typing import NDArray

from reviewtrust.data.storage import json_bytes
from reviewtrust.data.visd4sa import load_visd4sa, verify_visd4sa
from reviewtrust.insight.evidence import EvidenceTies, evidence_report, scored_evidence
from reviewtrust.insight.i1 import fit_i1, make_i1, pair_matrix
from reviewtrust.insight.i2_artifact import I2Artifact
from reviewtrust.insight.lexicon import apply_i0, apply_ib
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.paths import data_root
from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, sha256_file
from reviewtrust.training.registry import code_identity, write_matching

BASELINE = Path("reproducibility/metrics/insight_dev.json")


def main() -> None:
    """Reproduce the registered I1 fit and measure rule/learned evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-run", type=Path, default=Path("artifacts/insight/baselines_v4_r1"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/insight/n14_dev.json"))
    parser.add_argument("--i2-run", type=Path)
    parser.add_argument("--i2-device", default="cpu")
    args = parser.parse_args()
    source = data_root() / "raw/UIT-ViSD4SA"
    verify_visd4sa(source)
    train, dev = (load_visd4sa(source, split) for split in ("train", "dev"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    lexicon_path = Path("configs/insight/lexicon_v1.yaml")
    lexicon = load_reviewed_lexicon(lexicon_path)
    if lexicon is None or sha256_file(lexicon_path) != baseline["lexicon_sha256"]:
        raise ValueError("The I0 resource differs from B07.")
    segment_path = data_root() / "interim/segmented_v2.parquet"
    clause_path = args.baseline_run / "clauses_dev.json"
    if sha256_file(segment_path) != baseline["cache_sha256"]:
        raise ValueError("The segmented cache differs from B08.")
    if sha256_file(clause_path) != baseline["clause_cache"]["sha256"]:
        raise ValueError("The private clause cache differs from B07.")
    clauses = json.loads(clause_path.read_text(encoding="utf-8"))["clauses"]
    results = {
        "IB": evidence_report(dev, [apply_ib(row.text) for row in dev]),
        "I0": evidence_report(dev, [apply_i0(lexicon, row.text, segment_clause=clauses.__getitem__) for row in dev]),
    }
    cache = CachedSegmenter(segment_path)

    def features(split, rows):
        return np.asarray([
            [cache.segment(f"uit:{split}:{index}"), project_light_v2(row.text)]
            for index, row in enumerate(rows)
        ], dtype=object)

    selected = baseline["selection"]
    rate, threshold = selected["C"], selected["threshold"]
    model = make_i1(rate)
    fit_i1(model, features("train", train), pair_matrix([row.pairs for row in train]))
    probabilities = model.predict_proba(features("dev", dev))
    prior = args.baseline_run / f"dev_probabilities_C{rate}.npy"
    if sha256_file(prior) != baseline["prediction_sha256_by_C"][str(rate)]:
        raise ValueError("The recorded Dev prediction fingerprint differs from B08.")
    if not np.allclose(probabilities, np.load(prior, allow_pickle=False), rtol=0, atol=1e-12):
        raise ValueError("The reconstructed I1 does not reproduce B08 on UIT Dev.")

    def score(clauses_to_score) -> NDArray[np.float64]:
        samples = np.asarray([[clauses[clause], clause] for clause in clauses_to_score], dtype=object)
        return model.decision_function(samples)

    i1_ties = EvidenceTies()
    predictions = [
        scored_evidence(row.text, scores, threshold, score, ties=i1_ties)
        for row, scores in zip(dev, probabilities, strict=True)
    ]
    results["I1"] = evidence_report(dev, predictions)
    i2_state = "pending"
    i2_sha256 = None
    i2_ties = None
    if args.i2_run is not None:
        i2 = I2Artifact(args.i2_run, device=args.i2_device)
        segmented = i2.selection.backbone == "phobert"
        scores = i2.probabilities([
            cache.segment(f"uit:dev:{index}") if segmented else project_light_v2(row.text)
            for index, row in enumerate(dev)
        ])

        def score_i2(clause_texts):
            return i2.logits([clauses[text] if segmented else text for text in clause_texts])

        i2_ties = EvidenceTies()
        i2_predictions = [
            scored_evidence(row.text, review_scores, i2.selection.threshold, score_i2, ties=i2_ties)
            for row, review_scores in zip(dev, scores, strict=True)
        ]
        results["I2"] = evidence_report(dev, i2_predictions)
        i2_state = "measured"
        i2_sha256 = i2.weights_sha256
    zero_clause = [index for index, row in enumerate(dev) if not clauses_v1(row.text)]
    zero_clause_predictions = {"I1": sum(bool(predictions[index]) for index in zero_clause)}
    if i2_ties is not None:
        zero_clause_predictions["I2"] = sum(bool(i2_predictions[index]) for index in zero_clause)
    report = {
        **code_identity(), "partition": "UIT Dev", "comments": len(dev), "metrics": results,
        "baseline_run_id": baseline["run_id"], "i1_C": rate, "i1_threshold": threshold,
        "baseline_record_sha256": sha256_file(BASELINE), "evidence_decision": "D-113",
        "exact_ties": {"I1": asdict(i1_ties), "I2": asdict(i2_ties) if i2_ties is not None else None},
        "zero_clause_reviews": len(zero_clause), "zero_clause_fallback_reviews": zero_clause_predictions,
        "lexicon_sha256": sha256_file(lexicon_path), "clause_cache_sha256": sha256_file(clause_path),
        "i2": i2_state, "i2_weights_sha256": i2_sha256, "i2_device": args.i2_device if args.i2_run else None,
    }
    write_matching(args.output, json_bytes(report))
    print(json.dumps(report))


if __name__ == "__main__":
    main()
