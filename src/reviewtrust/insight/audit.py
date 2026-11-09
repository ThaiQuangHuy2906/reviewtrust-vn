"""Verify saved Goal 1 evidence using aggregates, without fitting or Test labels."""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml

from reviewtrust.constants import PAIRS
from reviewtrust.data.fingerprints import UIT_FILES, verify_digest
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.insight.evaluation import insight_report
from reviewtrust.insight.i1 import Trial, select_trial, threshold_pairs
from reviewtrust.insight.lexicon import apply_i0, apply_ib, mine_lexicon
from reviewtrust.insight.run import _load_reviewed
from reviewtrust.text.normalize import tone_normalize
from reviewtrust.text.segment import CachedSegmenter, sha256_file

TASKS = ("data", "ib", "lexicon", "i0", "i1", "artifacts")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check_goal1(run_dir: Path, data_dir: Path, *, task: str = "all") -> dict[str, Any]:
    """Recompute one task's evidence, keeping all row text and predictions private."""
    _require(task in (*TASKS, "all"), "Unknown Goal 1 task.")
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    config = report["config"]
    _require(report["labels"] == list(PAIRS), "Saved label order differs.")
    verify_digest((run_dir / "config.yaml").read_bytes(), report["config_sha256"])
    for name, digest in report["snapshot_sha256"].items():
        verify_digest((run_dir / name).read_bytes(), digest)
    lexicon_path = run_dir / Path(config["lexicon"]).name
    verify_digest(lexicon_path.read_bytes(), report["lexicon_sha256"])
    lexicon = _load_reviewed(lexicon_path)
    resource = yaml.safe_load(lexicon_path.read_text(encoding="utf-8"))
    _require(lexicon is not None, "Audited I0 run needs a reviewed resource.")
    assert lexicon is not None
    selected = TASKS if task == "all" else (task,)
    results: dict[str, Any] = {}
    if "artifacts" in selected:
        for name, digest in report["source_code_hashes"].items():
            verify_digest((run_dir / "code" / name).read_bytes(), digest)
        verify_digest(
            (run_dir / "code/scripts/run_insight_baselines.py").read_bytes(), report["runner_sha256"]
        )
        for C, digest in report["prediction_sha256_by_C"].items():
            verify_digest((run_dir / f"dev_probabilities_C{C}.npy").read_bytes(), digest)
        verify_digest((run_dir / "clauses_dev.json").read_bytes(), report["clause_cache"]["sha256"])
        results["artifacts"] = {
            "status": "passed",
            "snapshots_and_predictions_verified": True,
            "code_matches_current_checkout": all(
                Path(name).is_file() and sha256_file(Path(name)) == digest
                for name, digest in report["source_code_hashes"].items()
            ),
        }
    if any(t != "artifacts" for t in selected):
        uit = data_dir / "raw/UIT-ViSD4SA"
        for name, digest in UIT_FILES.items():
            verify_digest((uit / name).read_bytes(), digest)
        # Only Train/Dev records are parsed. Test bytes above are fingerprinted only.
        train = load_visd4sa(uit, "train")
        dev = load_visd4sa(uit, "dev")
        _require((len(train), len(dev)) == (7785, 1112), "Official split counts differ.")
        gold = [row.pairs for row in dev]
        if "data" in selected:
            results["data"] = {
                "status": "passed",
                "train": len(train),
                "dev": len(dev),
                "invalid_spans_train": sum(r.invalid_spans for r in train),
                "invalid_spans_dev": sum(r.invalid_spans for r in dev),
                "test_labels_parsed": False,
            }
        if "ib" in selected:
            output = [apply_ib(row.text) for row in dev]
            _require(
                all(
                    len(p) == 1
                    and p[0].pair == "GENERAL#POSITIVE"
                    and p[0].raw_start == 0
                    and p[0].raw_end == len(row.text)
                    for row, p in zip(dev, output, strict=True)
                ),
                "IB constant or evidence differs.",
            )
            metrics = insight_report(gold, [frozenset(p.pair for p in output_row) for output_row in output])
            _require(metrics == report["metrics"]["IB"], "IB metrics differ.")
            results["ib"] = {"status": "passed", "pair_micro_f1": metrics["pair_micro_f1"]}
        if "lexicon" in selected:
            cache = CachedSegmenter(
                Path(config["cache"]), config_path=run_dir / Path(config["segmenter_config"]).name
            )
            tone = cache.metadata["resources"]["tone"]
            mined = mine_lexicon(
                ((row, cache.segment(f"uit:train:{i}")) for i, row in enumerate(train)),
                normalize_tone=lambda text: tone_normalize(
                    text, table_path=run_dir / Path(tone["path"]).name, expected_sha256=tone["sha256"]
                ),
            )
            verify_digest((run_dir / "lexicon_candidates.json").read_bytes(), report["candidate_sha256"])
            original = json.loads((run_dir / "lexicon_candidates.json").read_text(encoding="utf-8"))[
                "candidates"
            ]
            _require(
                [{**asdict(c), "precision": c.precision} for c in mined.candidates] == original,
                "Train mining counts or terms differ.",
            )
            ledger_path = run_dir / report["review_ledger_snapshot"]
            verify_digest(ledger_path.read_bytes(), resource["review_ledger_sha256"])
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            _require(
                ledger["source_candidate_sha256"] == report["candidate_sha256"], "Review source differs."
            )
            candidates = {(c["target"], c["term"]): c for c in original}
            decisions = ledger["decisions"]
            _require(
                len(decisions) == len(candidates)
                and len({(d["target"], d["term"]) for d in decisions}) == len(candidates),
                "Review decisions are missing or duplicated.",
            )
            for d in decisions:
                _require(
                    d["decision"] in {"keep", "drop"} and bool(d["reason"]), "Review decision incomplete."
                )
                _require(
                    all(
                        d[k] == candidates[(d["target"], d["term"])][k]
                        for k in ("inside", "total", "precision")
                    ),
                    "Review changes mining evidence.",
                )
            kept = {(d["target"], d["term"]) for d in decisions if d["decision"] == "keep"}
            actual = {(a, term) for a, terms in lexicon.aspects.items() for term in terms}
            actual |= {
                ({1: "POSITIVE", 0: "NEUTRAL", -1: "NEGATIVE"}[value], term)
                for term, value in lexicon.polarities.items()
            }
            _require(kept == actual, "Lexicon differs from recorded review decisions.")
            results["lexicon"] = {
                "status": "passed",
                "candidates": len(candidates),
                "kept": len(kept),
                "dropped": len(candidates) - len(kept),
                "review_status": resource["review_status"],
            }
        if "i0" in selected:
            payload = (run_dir / "clauses_dev.json").read_bytes()
            verify_digest(payload, report["clause_cache"]["sha256"])
            clauses = json.loads(payload)
            _require(
                clauses["resources"] == report["cache_identity"]["resources"]
                and clauses["source_hashes"] == UIT_FILES,
                "Clause cache identity differs.",
            )
            predicted = []
            evidence_count = 0
            for row in dev:
                pairs = apply_i0(lexicon, row.text, segment_clause=clauses["clauses"].__getitem__)
                _require(
                    all(0 <= p.raw_start < p.raw_end <= len(row.text) for p in pairs),
                    "I0 evidence bounds are invalid.",
                )
                evidence_count += len(pairs)
                predicted.append(frozenset(p.pair for p in pairs))
            metrics = insight_report(gold, predicted)
            _require(metrics == report["metrics"]["I0"], "I0 metrics differ.")
            results["i0"] = {
                "status": "passed",
                "pair_micro_f1": metrics["pair_micro_f1"],
                "raw_evidence_bounds_verified": evidence_count,
            }
        if "i1" in selected:
            trials = []
            probabilities = {}
            for C in config["i1"]["C"]:
                path = run_dir / f"dev_probabilities_C{C}.npy"
                verify_digest(path.read_bytes(), report["prediction_sha256_by_C"][str(C)])
                probs = np.load(path, allow_pickle=False)
                _require(probs.shape == (len(dev), 30), "I1 probability shape differs.")
                probabilities[C] = probs
                for threshold in config["i1"]["thresholds"]:
                    score = insight_report(gold, threshold_pairs(probs, threshold))["pair_micro_f1"]
                    trials.append(Trial(C, threshold, score))
            winner = select_trial(trials)
            _require(
                [asdict(t) for t in trials] == report["grid"] and asdict(winner) == report["selection"],
                "I1 grid or selected configuration differs.",
            )
            metrics = insight_report(gold, threshold_pairs(probabilities[winner.C], winner.threshold))
            _require(metrics == report["metrics"]["I1"], "I1 metrics differ.")
            _require(
                report["i1_estimator_parameters"]["C"] == winner.C, "Selected estimator metadata differs."
            )
            _require(
                all(v["converged"] for v in report["i1_convergence_by_C"].values()), "Fit was unconverged."
            )
            results["i1"] = {"status": "passed", "selection": asdict(winner), "trials_verified": len(trials)}
    return {
        "run_id": report["run_id"],
        "task": task,
        "checks": results,
        "completion_scope": "Goal 1 local verification",
    }
