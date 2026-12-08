"""Reproducible UIT Train/Dev baseline run with private candidates and models."""

import csv
import hashlib
import importlib.metadata
import io
import re
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np
import yaml

from reviewtrust.constants import PAIRS
from reviewtrust.data.fingerprints import UIT_FILES, verify_digest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.insight.evaluation import insight_report
from reviewtrust.insight.i1 import (
    Trial,
    check_train_support,
    fit_i1,
    make_i1,
    pair_matrix,
    select_trial,
    threshold_pairs,
)
from reviewtrust.insight.lexicon import Lexicon, apply_i0, apply_ib, mine_lexicon, validate_lexicon
from reviewtrust.insight.text import aligned_words, segmented_clauses
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, Segmenter, sha256_file


def _validate_config(config: dict[str, Any]) -> None:
    """Reject configuration drift before fitting under the registered protocol."""
    if (
        re.fullmatch(r"insight_baselines_v[1-9][0-9]*", config["version"]) is None
        or config["seed"] != 42
        or config["dataset"] != "UIT-ViSD4SA"
        or config["fit_split"] != "train"
        or config["selection_split"] != "dev"
        or config["preprocess_version"] != "project_light_v2"
        or config["mining"]
        != {"min_occurrences": 20, "min_precision": 0.6, "counting": "occurrence_union_per_target_v1"}
        or config["i1"]
        != {
            "C": [0.5, 1, 2],
            "thresholds": [0.3, 0.4, 0.5],
            "solver": "liblinear",
            "comparison": "greater_or_equal",
            "selection": "pair_micro_f1_then_smaller_C_then_threshold_0.5",
            "unresolved_tie": "stop",
        }
    ):
        raise ValueError("Configuration changes the registered baseline protocol.")
    pinned = config.get("lexicon_sha256")
    if pinned is not None and (not isinstance(pinned, str) or re.fullmatch(r"[0-9a-f]{64}", pinned) is None):
        raise ValueError("Invalid pinned lexicon fingerprint.")


def _review_table(candidates: list[Any]) -> bytes:
    """Prepare a private owner worksheet with spreadsheet formula prefixes."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(["term", "target", "inside", "total", "precision", "decision", "reason"])
    for candidate in candidates:
        term = candidate.term
        if term.startswith(("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")):
            term = "'" + term
        writer.writerow(
            [term, candidate.target, candidate.inside, candidate.total, candidate.precision, "candidate", ""]
        )
    return stream.getvalue().encode("utf-8-sig")


def load_reviewed_lexicon(path: Path) -> Lexicon | None:
    """Load the reviewed I0 resource after checking its provenance and hash."""
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if config["status"] == "draft":
        return None
    if (
        config["status"] != "reviewed"
        or config.get("review_status") != "complete"
        or not config.get("reviewed_by")
        or config.get("preprocess_version") != "project_light_v2"
        or config.get("source") != "UIT-ViSD4SA/train"
    ):
        raise ValueError("A reviewed lexicon requires owner and source provenance.")
    if config.get("source_sha256") != UIT_FILES["data/train.jsonl"]:
        raise ValueError("Lexicon source fingerprint is not UIT Train.")
    aspects, polarities = config.get("aspects"), config.get("polarities")
    if (
        not isinstance(aspects, dict)
        or not isinstance(polarities, dict)
        or any(
            not isinstance(a, str)
            or not isinstance(terms, list)
            or any(not isinstance(t, str) for t in terms)
            or len(set(terms)) != len(terms)
            for a, terms in aspects.items()
        )
        or any(not isinstance(t, str) or type(v) is not int for t, v in polarities.items())
    ):
        raise ValueError("Invalid lexicon collection schema.")
    verify_digest(
        path.read_bytes(), path.with_suffix(path.suffix + ".sha256").read_text(encoding="ascii").strip()
    )
    lexicon = Lexicon({a: set(terms) for a, terms in aspects.items()}, polarities, reviewed=True)
    validate_lexicon(lexicon)
    return lexicon


_load_reviewed = load_reviewed_lexicon


def run_baselines(
    root: Path,
    private_run: Path,
    report_path: Path,
    *,
    config_path: Path = Path("configs/insight/baselines_v4.yaml"),
) -> dict[str, Any]:
    """Use Train for fitting and Dev for joint selection; never parse a Test record."""
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    _validate_config(config)
    if private_run.exists() or report_path.exists():
        raise FileExistsError("Keep prior run artifacts; use a new run/report path.")
    ignored = subprocess.run(["git", "check-ignore", "--quiet", str(private_run)], check=False)
    if ignored.returncode != 0:
        raise ValueError("Private run directory must be ignored by Git.")
    if config.get("lexicon_sha256") is not None:
        verify_digest(Path(config["lexicon"]).read_bytes(), config["lexicon_sha256"])
    # Verify all three byte fingerprints before parsing either permitted split.
    uit = root / "raw/UIT-ViSD4SA"
    for name, digest in UIT_FILES.items():
        verify_digest((uit / name).read_bytes(), digest)
    cache = CachedSegmenter(Path(config["cache"]), config_path=Path(config["segmenter_config"]))
    segmenter = Segmenter(Path(config["segmenter_config"]))
    if any(cache.metadata["source_hashes"].get(name) != digest for name, digest in UIT_FILES.items()):
        raise ValueError("Cache source identity does not match UIT hashes.")
    comments = {split: load_visd4sa(uit, split) for split in ("train", "dev")}
    segmented = {
        split: [cache.segment(f"uit:{split}:{i}") for i in range(len(rows))]
        for split, rows in comments.items()
    }
    private_run.mkdir(parents=True)
    source_paths = [
        *sorted(Path("src/reviewtrust").rglob("*.py")),
        Path("scripts/run_insight_baselines.py"),
        Path("scripts/check_insight_goal1.py"),
    ]
    for source in source_paths:
        write_once(private_run / "code" / source, source.read_bytes())
    write_once(private_run / "config.yaml", config_path.read_bytes())
    snapshot_files = [Path(config["segmenter_config"]), segmenter.tone_table_path, Path(config["lexicon"])]
    snapshot_files.extend([Path("requirements.lock"), Path("pyproject.toml")])
    review_ledger = Path(config["review_ledger"]) if config.get("review_ledger") else None
    if review_ledger is not None:
        expected_ledger = yaml.safe_load(Path(config["lexicon"]).read_text(encoding="utf-8"))[
            "review_ledger_sha256"
        ]
        verify_digest(review_ledger.read_bytes(), expected_ledger)
        snapshot_files.append(review_ledger)
    lexicon_sidecar = Path(config["lexicon"]).with_suffix(Path(config["lexicon"]).suffix + ".sha256")
    if lexicon_sidecar.exists():
        snapshot_files.append(lexicon_sidecar)
    for file in snapshot_files:
        write_once(private_run / file.name, file.read_bytes())
    # Fail closed on any alignment issue; aggregate counts carry no source text.
    alignment: dict[str, Any] = {}
    for split, rows in comments.items():
        word_failures = clause_failures = 0
        for row, text in zip(rows, segmented[split], strict=True):
            try:
                aligned_words(row.text, text, normalize_tone=segmenter.normalize_tone)
            except ValueError:
                word_failures += 1
                continue
            try:
                segmented_clauses(row.text, text, normalize_tone=segmenter.normalize_tone)
            except ValueError:
                clause_failures += 1
        alignment[split] = {
            "comments": len(rows),
            "word_failures": word_failures,
            "clause_failures": clause_failures,
        }
    write_once(private_run / "alignment.json", json_bytes(alignment))
    if any(v["word_failures"] for v in alignment.values()):
        raise ValueError("Lossless cached alignment failed; inspect aggregate alignment evidence.")
    mined = mine_lexicon(
        zip(comments["train"], segmented["train"], strict=True), normalize_tone=segmenter.normalize_tone
    )
    write_once(
        private_run / "lexicon_candidates.json",
        json_bytes(
            {
                "status": "mined",
                "source": "UIT-ViSD4SA/train",
                "candidates": [{**asdict(c), "precision": c.precision} for c in mined.candidates],
            }
        ),
    )
    write_once(private_run / "lexicon_candidates.tsv", _review_table(mined.candidates))
    features = {
        split: np.asarray(
            [[text, project_light_v2(row.text)] for row, text in zip(rows, segmented[split], strict=True)],
            dtype=object,
        )
        for split, rows in comments.items()
    }
    gold = {split: [row.pairs for row in rows] for split, rows in comments.items()}
    train_y = pair_matrix(gold["train"])
    check_train_support(train_y)
    reports = {
        "IB": insight_report(
            gold["dev"], [frozenset(p.pair for p in apply_ib(row.text)) for row in comments["dev"]]
        )
    }
    lexicon_path = Path(config["lexicon"])
    lexicon = load_reviewed_lexicon(lexicon_path)
    if lexicon is None:
        raise ValueError("Goal 1 requires a completed itemwise lexicon review.")
    lexicon_record = yaml.safe_load(lexicon_path.read_text(encoding="utf-8"))
    if lexicon is not None and lexicon_record.get("candidate_sha256") != sha256_file(
        private_run / "lexicon_candidates.json"
    ):
        raise ValueError("Reviewed lexicon candidate fingerprint differs from Train mining.")
    # Explicit additional cache: full-review tokens are not segmented clauses.
    from reviewtrust.text.clauses import clauses_v1

    clause_cache = {
        c.text: segmenter.segment(segmenter.normalize_tone(c.text))
        for row in comments["dev"]
        for c in clauses_v1(row.text)
    }
    write_once(
        private_run / "clauses_dev.json",
        json_bytes(
            {
                "version": "insight_clause_cache_v1",
                "resources": cache.metadata["resources"],
                "source_hashes": UIT_FILES,
                "clauses": clause_cache,
            }
        ),
    )
    reports["I0"] = insight_report(
        gold["dev"],
        [
            frozenset(p.pair for p in apply_i0(lexicon, row.text, segment_clause=clause_cache.__getitem__))
            for row in comments["dev"]
        ],
    )
    trials = []
    probabilities = {}
    timings = {}
    convergence = {}
    parameters = {}
    started = perf_counter()
    for C in config["i1"]["C"]:
        model = make_i1(C)
        fit_start = perf_counter()
        convergence[str(C)] = fit_i1(model, features["train"], train_y)
        parameters[str(C)] = model.named_steps["classifier"].estimator.get_params()
        timings[str(C)] = perf_counter() - fit_start
        probs = model.predict_proba(features["dev"])
        probabilities[C] = probs
        # Predictions stay private; this is not a serving bundle.
        np.save(private_run / f"dev_probabilities_C{C}.npy", probs, allow_pickle=False)
        for threshold in config["i1"]["thresholds"]:
            score = insight_report(gold["dev"], threshold_pairs(probs, threshold))["pair_micro_f1"]
            trials.append(Trial(C, threshold, score))
    write_once(private_run / "grid.json", json_bytes([asdict(t) for t in trials]))
    winner = select_trial(trials)
    reports["I1"] = insight_report(gold["dev"], threshold_pairs(probabilities[winner.C], winner.threshold))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    diff = subprocess.check_output(["git", "status", "--porcelain"], text=True)
    result = {
        "version": config["version"],
        "run_id": private_run.name,
        "code_commit": commit,
        "working_tree_dirty": bool(diff),
        "seed": config["seed"],
        "labels": list(PAIRS),
        "source_code_hashes": {str(p): sha256_file(p) for p in sorted(Path("src/reviewtrust").rglob("*.py"))},
        "runner_sha256": sha256_file(Path("scripts/run_insight_baselines.py")),
        "checker_sha256": sha256_file(Path("scripts/check_insight_goal1.py")),
        "requirements_lock_sha256": sha256_file(Path("requirements.lock")),
        "device": "CPU",
        "python_version": sys.version,
        "dataset_hashes": UIT_FILES,
        "parsed_splits": ["train", "dev"],
        "test_access": "byte hash only; no record parsing, fitting or prediction",
        "cache_sha256": sha256_file(Path(config["cache"])),
        "cache_identity": cache.metadata,
        "config_sha256": sha256_file(config_path),
        "snapshot_sha256": {file.name: sha256_file(private_run / file.name) for file in snapshot_files},
        "review_ledger_snapshot": review_ledger.name if review_ledger else None,
        "prediction_sha256_by_C": {
            str(C): sha256_file(private_run / f"dev_probabilities_C{C}.npy") for C in config["i1"]["C"]
        },
        "lexicon_sha256": sha256_file(lexicon_path),
        "lexicon_status": "reviewed",
        "lexicon_review": {
            key: lexicon_record.get(key)
            for key in (
                "version",
                "reviewed_by",
                "review_method",
                "review_status",
                "review_date",
                "candidate_sha256",
                "review_ledger_sha256",
                "acceptance_policy",
            )
        },
        "candidate_count": len(mined.candidates),
        "alignment": alignment,
        "candidate_sha256": sha256_file(private_run / "lexicon_candidates.json"),
        "clause_cache": {
            "version": "insight_clause_cache_v1",
            "unique_clauses": len(clause_cache),
            "sha256": sha256_file(private_run / "clauses_dev.json"),
        },
        "train_positive_supports": dict(zip(PAIRS, train_y.sum(0).astype(int).tolist(), strict=True)),
        "train_negative_supports": dict(
            zip(PAIRS, (len(train_y) - train_y.sum(0)).astype(int).tolist(), strict=True)
        ),
        "versions": {
            p: importlib.metadata.version(p)
            for p in ("numpy", "scipy", "scikit-learn", "pandas", "pyarrow", "pyyaml", "py_vncorenlp")
        },
        "grid": [asdict(t) for t in trials],
        "selection": asdict(winner),
        "selection_rule": config["i1"]["selection"],
        "fit_seconds": timings,
        "i1_estimator_parameters": parameters[str(winner.C)],
        "i1_convergence_by_C": convergence,
        "config": config,
        "lexicon_file_sha256": hashlib.sha256(lexicon_path.read_bytes()).hexdigest(),
        "grid_seconds": perf_counter() - started,
        "metrics": reports,
        "model_persistence": "not_implemented; deterministic refit from recorded configuration",
        "completion": {"B07": "complete", "B08": "complete", "Goal1": "complete"},
        "completion_scope": "local implementation, itemwise review and UIT Dev; decision D-70",
    }
    write_once(private_run / "report.json", json_bytes(result))
    write_once(report_path, json_bytes(result))
    return result
