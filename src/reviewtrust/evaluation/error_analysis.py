"""Compute E06 post-Test error analysis strictly from sealed Test-event outputs."""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import Any

import numpy as np

from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import ASPECTS, LABELS, PAIRS
from reviewtrust.data.annotation_io import load_annotation_config
from reviewtrust.data.annotations import validate_annotation
from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.data.eval_sets import load_eval_manifest, load_swap_manifest, sample_product_order
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.evaluation.endtoend import (
    EvaluationReview,
    apply_policy,
    reference_claims,
    score_product,
)
from reviewtrust.evaluation.metrics import confusion, evidence_hit, per_class_report
from reviewtrust.evaluation.test_event import EventError, fingerprint
from reviewtrust.evaluation.test_event_guard_metrics import _read_rows
from reviewtrust.evaluation.test_event_policies import (
    _A04_RECEIPT,
    _A05_RECEIPT,
    _I2_FILE,
    _adjudicated_rows,
    _calibrated_oof,
    _calibration,
    _gold_pairs,
    _unique_rows,
    load_i2_replay,
    policy_artifact_issues,
)
from reviewtrust.evaluation.test_event_stats import (
    _paths_overlap,
    assert_public_aggregate_safe,
    verify_event_receipt,
)
from reviewtrust.insight.evaluation import insight_report

ERROR_ANALYSIS_VERSION = "e06_error_analysis_v1"
PUBLIC_OUTPUT_PATH = Path("reproducibility/metrics/e06_error_analysis.json")
GUARD_MODELS: tuple[str, ...] = ("M4", "M5", "M2w")
INSIGHT_MODELS: tuple[tuple[str, str], ...] = (
    ("I2", "insight_I2_42"),
    ("I1", "insight_I1"),
    ("I0", "insight_I0"),
)
HIGH_CONFIDENCE_THRESHOLD = 0.80
MAJOR_GUARD_PAIRS: tuple[tuple[int, int], ...] = (
    (1, 0),
    (0, 1),
    (2, 0),
    (0, 2),
    (3, 0),
    (0, 3),
    (2, 3),
    (3, 2),
)
_PHONE_RE = re.compile(r"(?:\+?84|0)\d{8,10}")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\S+@\S+\.\S+")
_HANDLE_RE = re.compile(r"@[A-Za-z0-9_.-]+")


def length_bucket(length_words: int) -> str:
    """Bucket a whitespace word count using the frozen E03 thresholds."""
    if length_words <= 5:
        return "le_5"
    if length_words <= 20:
        return "6_20"
    if length_words <= 50:
        return "21_50"
    return "gt_50"


def copy_containment_bucket(value: float) -> str:
    """Bucket copy-containment into five non-overlapping diagnostic ranges."""
    if value <= 0.0:
        return "zero"
    if value <= 0.25:
        return "low_0_025"
    if value <= 0.50:
        return "mid_025_050"
    if value <= 0.80:
        return "high_050_080"
    return "very_high_gt_080"


def clause_count_bucket(count: int) -> str:
    """Bucket a review clause count into the frozen evidence-hit bins."""
    if count <= 1:
        return "1"
    if count <= 3:
        return "2_3"
    return "4_plus"


def _row_probabilities(row: Mapping[str, Any]) -> Sequence[float] | None:
    probs = row.get("calibrated_probabilities")
    if probs is None:
        probs = row.get("probabilities")
    if probs is None:
        return None
    return [float(value) for value in probs]


def _confusion_pairs(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Summarize confusion matrix, off-diagonal pairs, and calibrated confidence errors."""
    scored = [row for row in rows if row.get("predicted") is not None]
    gold = [int(row["gold"]) for row in scored]
    predicted = [int(row["predicted"]) for row in scored]
    matrix = confusion(gold, predicted)
    report = per_class_report(gold, predicted)
    total_errors = sum(1 for g, p in zip(gold, predicted, strict=True) if g != p)

    grouped: dict[tuple[int, int], list[Mapping[str, Any]]] = defaultdict(list)
    for row in scored:
        g, p = int(row["gold"]), int(row["predicted"])
        if g != p:
            grouped[(g, p)].append(row)

    off_diagonal: list[dict[str, Any]] = []
    for g_idx in range(len(LABELS)):
        gold_support = int(matrix[g_idx].sum())
        for p_idx in range(len(LABELS)):
            if g_idx == p_idx:
                continue
            subset = grouped.get((g_idx, p_idx), [])
            count = len(subset)
            max_probs: list[float] = []
            high_conf = 0
            state_counts: Counter[str] = Counter()
            for row in subset:
                probs = _row_probabilities(row)
                if probs is not None:
                    top_p = max(probs)
                    max_probs.append(top_p)
                    if top_p >= HIGH_CONFIDENCE_THRESHOLD:
                        high_conf += 1
                    state_counts[route_v1(probs).decision_state] += 1
            off_diagonal.append({
                "gold": LABELS[g_idx],
                "predicted": LABELS[p_idx],
                "count": count,
                "share_of_errors": count / total_errors if total_errors else 0.0,
                "share_of_gold_class": count / gold_support if gold_support else 0.0,
                "mean_max_prob": float(sum(max_probs) / len(max_probs)) if max_probs else None,
                "high_conf_ge_080_count": high_conf if max_probs else None,
                "routing_states": dict(sorted(state_counts.items())) if state_counts else None,
            })
    off_diagonal.sort(key=lambda item: (-int(item["count"]), str(item["gold"]), str(item["predicted"])))
    return {
        "rows": len(scored),
        "accuracy": float(report["accuracy"]),
        "macro_f1": float(report["macro_f1"]),
        "error_count": total_errors,
        "error_rate": total_errors / len(scored) if scored else 0.0,
        "confusion": matrix.tolist(),
        "per_class": report["per_class"],
        "off_diagonal": off_diagonal,
    }


def _model_disagreements(
    rows_a: Sequence[Mapping[str, Any]],
    rows_b: Sequence[Mapping[str, Any]],
    *,
    name_a: str,
    name_b: str,
) -> dict[str, Any]:
    """Compare row-aligned predictions of two models by error direction and gold class."""
    if len(rows_a) != len(rows_b) or not rows_a:
        raise ValueError("Aligned prediction sets must be nonempty and equal in length.")
    a_wins_by_gold: Counter[str] = Counter()
    b_wins_by_gold: Counter[str] = Counter()
    a_wins_b_err: Counter[str] = Counter()
    b_wins_a_err: Counter[str] = Counter()
    both_correct = 0
    both_wrong_same = 0
    both_wrong_diff = 0

    for left, right in zip(rows_a, rows_b, strict=True):
        if left["row_id"] != right["row_id"] or left["gold"] != right["gold"]:
            raise ValueError("Disagreement analysis requires identical row_id and gold alignment.")
        g = int(left["gold"])
        pa = int(left["predicted"])
        pb = int(right["predicted"])
        if pa == g and pb == g:
            both_correct += 1
        elif pa == g and pb != g:
            a_wins_by_gold[LABELS[g]] += 1
            a_wins_b_err[f"{LABELS[g]}->{LABELS[pb]}"] += 1
        elif pa != g and pb == g:
            b_wins_by_gold[LABELS[g]] += 1
            b_wins_a_err[f"{LABELS[g]}->{LABELS[pa]}"] += 1
        elif pa == pb:
            both_wrong_same += 1
        else:
            both_wrong_diff += 1

    a_wins = sum(a_wins_by_gold.values())
    b_wins = sum(b_wins_by_gold.values())
    return {
        "model_a": name_a,
        "model_b": name_b,
        "rows": len(rows_a),
        "both_correct": both_correct,
        "both_wrong_same_class": both_wrong_same,
        "both_wrong_different_class": both_wrong_diff,
        "total_disagreements": a_wins + b_wins + both_wrong_diff,
        "a_correct_b_wrong": {
            "count": a_wins,
            "by_gold": {label: a_wins_by_gold[label] for label in LABELS},
            "top_b_errors": [
                {"pair": pair, "count": count} for pair, count in a_wins_b_err.most_common(6)
            ],
        },
        "b_correct_a_wrong": {
            "count": b_wins,
            "by_gold": {label: b_wins_by_gold[label] for label in LABELS},
            "top_a_errors": [
                {"pair": pair, "count": count} for pair, count in b_wins_a_err.most_common(6)
            ],
        },
    }


def _routing_state_crosstab(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Cross-tabulate calibrated routing states and buckets against gold spam classes."""
    by_gold: dict[str, Counter[str]] = {label: Counter() for label in LABELS}
    bucket_by_gold: dict[str, Counter[str]] = {label: Counter() for label in LABELS}
    for row in rows:
        probs = _row_probabilities(row)
        if probs is None:
            continue
        decision = route_v1(probs)
        label = LABELS[int(row["gold"])]
        by_gold[label][decision.decision_state] += 1
        bucket_by_gold[label][decision.bucket] += 1
    return {
        "state_by_gold": {label: dict(sorted(counts.items())) for label, counts in by_gold.items()},
        "bucket_by_gold": {label: dict(sorted(counts.items())) for label, counts in bucket_by_gold.items()},
    }


def _slice_metrics(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    scored = [row for row in rows if row.get("predicted") is not None]
    gold = [int(row["gold"]) for row in scored]
    pred = [int(row["predicted"]) for row in scored]
    report = per_class_report(gold, pred)
    err_pairs: Counter[str] = Counter(
        f"{LABELS[g]}->{LABELS[p]}" for g, p in zip(gold, pred, strict=True) if g != p
    )
    err_count = sum(err_pairs.values())
    top_pair = err_pairs.most_common(1)[0] if err_pairs else None
    return {
        "rows": len(scored),
        "accuracy": float(report["accuracy"]),
        "macro_f1": float(report["macro_f1"]),
        "error_count": err_count,
        "error_rate": err_count / len(scored) if scored else 0.0,
        "per_class_f1": {label: float(report["per_class"][label]["f1"]) for label in LABELS},
        "per_class_recall": {label: float(report["per_class"][label]["recall"]) for label in LABELS},
        "per_class_support": {label: int(report["per_class"][label]["support"]) for label in LABELS},
        "top_confusion_pair": {"pair": top_pair[0], "count": top_pair[1]} if top_pair else None,
    }


def _slice_key(row: Mapping[str, Any], dimension: str) -> str:
    if dimension == "platform":
        return str(row["platform"])
    if dimension == "product_category":
        return str(row["product_category"])
    if dimension == "length_words":
        return length_bucket(int(row["length_words"]))
    if dimension == "rating":
        return str(row["rating"])
    if dimension == "copy_containment":
        return copy_containment_bucket(float(row["copy_containment"]))
    raise ValueError(f"Unsupported guard slice dimension: {dimension}.")


def guard_error_analysis(
    benchmark_by_model: Mapping[str, Sequence[Mapping[str, Any]]],
    anchor_rows: Sequence[Mapping[str, Any]],
    live_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compute ML_SPEC §13 ReviewGuard confusion pairs, slices, disagreements, and RQ3c errors."""
    for model in GUARD_MODELS:
        if model not in benchmark_by_model or not benchmark_by_model[model]:
            raise ValueError(f"Missing required guard benchmark predictions for {model}.")

    by_model = {model: _confusion_pairs(benchmark_by_model[model]) for model in GUARD_MODELS}
    disagreements = {
        "M4_vs_M5": _model_disagreements(
            benchmark_by_model["M4"], benchmark_by_model["M5"], name_a="M4", name_b="M5",
        ),
        "M4_vs_M2w": _model_disagreements(
            benchmark_by_model["M4"], benchmark_by_model["M2w"], name_a="M4", name_b="M2w",
        ),
    }

    dimensions = ("platform", "product_category", "length_words", "rating", "copy_containment")
    slices: dict[str, dict[str, dict[str, Any]]] = {}
    for dimension in dimensions:
        buckets: dict[str, dict[str, list[Mapping[str, Any]]]] = defaultdict(lambda: defaultdict(list))
        for model in GUARD_MODELS:
            for row in benchmark_by_model[model]:
                buckets[_slice_key(row, dimension)][model].append(row)
        slices[dimension] = {
            bucket: {model: _slice_metrics(by_m[model]) for model in GUARD_MODELS if model in by_m}
            for bucket, by_m in sorted(buckets.items())
        }

    # RQ3c Anchor & Live error breakdown (descriptive only)
    anchor_vs_corpus = _confusion_pairs([
        {**row, "gold": row["corpus_gold"]} for row in anchor_rows
    ])
    anchor_vs_team = _confusion_pairs(anchor_rows)
    team_vs_corpus = _confusion_pairs([
        {
            "gold": row["corpus_gold"],
            "predicted": row["gold"],
            "probabilities": None,
            "calibrated_probabilities": None,
        }
        for row in anchor_rows
    ])
    anchor_by_sv = {
        key: {
            "vs_team_gold": _slice_metrics(subset),
            "vs_corpus_gold": _slice_metrics([{**row, "gold": row["corpus_gold"]} for row in subset]),
        }
        for key, subset in (
            ("sv_agree", [row for row in anchor_rows if row["sv1"] == row["sv2"]]),
            ("sv_disagree", [row for row in anchor_rows if row["sv1"] != row["sv2"]]),
        )
        if subset
    }
    anchor_by_shift = {
        key: {
            "vs_team_gold": _slice_metrics(subset),
            "vs_corpus_gold": _slice_metrics([{**row, "gold": row["corpus_gold"]} for row in subset]),
        }
        for key, subset in (
            ("team_equals_corpus", [row for row in anchor_rows if row["gold"] == row["corpus_gold"]]),
            ("team_differs_corpus", [row for row in anchor_rows if row["gold"] != row["corpus_gold"]]),
        )
        if subset
    }

    def _live_summary(subset: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        by_len: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
        for row in subset:
            by_len[length_bucket(int(row["length_words"]))].append(row)
        return {
            "overall": _confusion_pairs(subset),
            "routing_states": _routing_state_crosstab(subset),
            "by_length_words": {bucket: _slice_metrics(items) for bucket, items in sorted(by_len.items())},
            "by_annotator_agreement": {
                key: _slice_metrics(items)
                for key, items in (
                    ("sv_agree", [row for row in subset if row["sv1"] == row["sv2"]]),
                    ("sv_disagree", [row for row in subset if row["sv1"] != row["sv2"]]),
                )
                if items
            },
            "by_same_name_overlap": {
                key: _slice_metrics(items)
                for key, items in (
                    ("no_overlap", [row for row in subset if not row.get("same_name_overlap")]),
                    ("same_name_overlap", [row for row in subset if row.get("same_name_overlap")]),
                )
                if items
            },
        }

    live_v1 = [row for row in live_rows if row.get("live_version") == "v1"]
    return {
        "models": list(GUARD_MODELS),
        "high_confidence_threshold": HIGH_CONFIDENCE_THRESHOLD,
        "benchmark": by_model,
        "m4_routing_states": _routing_state_crosstab(benchmark_by_model["M4"]),
        "model_disagreements": disagreements,
        "slices": slices,
        "rq3c_live_and_anchor": {
            "descriptive_only": True,
            "anchor": {
                "rows": len(anchor_rows),
                "vs_corpus_gold": anchor_vs_corpus,
                "vs_team_gold": anchor_vs_team,
                "team_vs_corpus_shift": team_vs_corpus,
                "by_annotator_agreement": anchor_by_sv,
                "by_team_corpus_agreement": anchor_by_shift,
                "routing_states_vs_team": _routing_state_crosstab(anchor_rows),
            },
            "live": {
                "primary_v1": _live_summary(live_v1) if live_v1 else None,
                "secondary_v1_v3": _live_summary(live_rows) if live_rows else None,
            },
        },
    }


def _insight_error_taxonomy(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Decompose ReviewInsight FN/FP into wrong polarity, missing aspect, and spurious aspect."""
    gold_sets = [frozenset(str(pair) for pair in row["gold_pairs"]) for row in rows]
    pred_sets = [frozenset(str(item["pair"]) for item in row["predictions"]) for row in rows]
    report = insight_report(gold_sets, pred_sets)

    wrong_pol_fn = 0
    missing_aspect_fn = 0
    wrong_pol_fp = 0
    spurious_aspect_fp = 0
    per_aspect_err: dict[str, Counter[str]] = {aspect: Counter() for aspect in ASPECTS}
    polarity_confusions: Counter[str] = Counter()
    by_clause: dict[str, dict[str, Any]] = {}

    clause_groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        clause_groups[clause_count_bucket(int(row["clause_count"]))].append(row)
        g_pairs = set(row["gold_pairs"])
        p_pairs = {item["pair"] for item in row["predictions"]}
        g_by_aspect: dict[str, set[str]] = defaultdict(set)
        p_by_aspect: dict[str, set[str]] = defaultdict(set)
        for pair in g_pairs:
            asp, pol = pair.split("#", 1)
            g_by_aspect[asp].add(pol)
        for pair in p_pairs:
            asp, pol = pair.split("#", 1)
            p_by_aspect[asp].add(pol)

        for pair in g_pairs - p_pairs:
            asp, pol = pair.split("#", 1)
            if p_by_aspect.get(asp):
                wrong_pol_fn += 1
                per_aspect_err[asp]["wrong_polarity_fn"] += 1
                for pred_pol in sorted(p_by_aspect[asp] - g_by_aspect[asp]):
                    polarity_confusions[f"{asp}:{pol}->{pred_pol}"] += 1
            else:
                missing_aspect_fn += 1
                per_aspect_err[asp]["missing_aspect_fn"] += 1

        for pair in p_pairs - g_pairs:
            asp, _ = pair.split("#", 1)
            if g_by_aspect.get(asp):
                wrong_pol_fp += 1
                per_aspect_err[asp]["wrong_polarity_fp"] += 1
            else:
                spurious_aspect_fp += 1
                per_aspect_err[asp]["spurious_aspect_fp"] += 1

    ev_total = 0
    ev_hits = 0
    ev_misses = 0
    for bucket, subset in sorted(clause_groups.items()):
        sub_gold = [frozenset(str(pair) for pair in item["gold_pairs"]) for item in subset]
        sub_pred = [frozenset(str(pair["pair"]) for pair in item["predictions"]) for item in subset]
        sub_rep = insight_report(sub_gold, sub_pred)
        b_total = 0
        b_hits = 0
        for item in subset:
            gold_spans = [
                (int(start), int(end), str(tag))
                for start, end, tag in item.get("gold_spans", [])
            ]
            text_len = int(item["text_length"])
            for pred in item["predictions"]:
                hit = evidence_hit(
                    (int(pred["raw_start"]), int(pred["raw_end"])),
                    gold_spans,
                    str(pred["pair"]),
                    text_len,
                )
                if hit is None:
                    continue
                b_total += 1
                if hit:
                    b_hits += 1
        ev_total += b_total
        ev_hits += b_hits
        ev_misses += b_total - b_hits
        by_clause[bucket] = {
            "rows": len(subset),
            "pair_micro_f1": float(sub_rep["pair_micro_f1"]),
            "evidence_matched_pairs": b_total,
            "evidence_hits": b_hits,
            "evidence_misses": b_total - b_hits,
            "evidence_hit_rate": b_hits / b_total if b_total else None,
        }

    pair_stats: dict[str, dict[str, Any]] = {}
    for pair in PAIRS:
        tp = sum(1 for g, p in zip(gold_sets, pred_sets, strict=True) if pair in g and pair in p)
        fp = sum(1 for g, p in zip(gold_sets, pred_sets, strict=True) if pair not in g and pair in p)
        fn = sum(1 for g, p in zip(gold_sets, pred_sets, strict=True) if pair in g and pair not in p)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        pair_stats[pair] = {
            "gold_support": tp + fn,
            "pred_support": tp + fp,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": prec,
            "recall": rec,
            "f1": f1,
        }

    total_tp = sum(item["tp"] for item in pair_stats.values())
    total_fp = sum(item["fp"] for item in pair_stats.values())
    total_fn = sum(item["fn"] for item in pair_stats.values())
    pair_prec = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else 0.0
    pair_rec = total_tp / (total_tp + total_fn) if (total_tp + total_fn) else 0.0

    return {
        "rows": len(rows),
        "pair_micro_f1": float(report["pair_micro_f1"]),
        "pair_macro_f1": float(report["pair_macro_f1"]),
        "aspect_f1": report["aspect_f1"],
        "pair_micro_f1_without_general": float(report["pair_micro_f1_without_general"]),
        "polarity_set_exact_match": report["polarity_set_exact_match"],
        "pair_precision": pair_prec,
        "pair_recall": pair_rec,
        "tp": total_tp,
        "fp": total_fp,
        "fn": total_fn,
        "error_taxonomy": {
            "wrong_polarity_fn": wrong_pol_fn,
            "missing_aspect_fn": missing_aspect_fn,
            "wrong_polarity_fp": wrong_pol_fp,
            "spurious_aspect_fp": spurious_aspect_fp,
            "top_polarity_confusions": [
                {"transition": key, "count": count} for key, count in polarity_confusions.most_common(12)
            ],
            "per_aspect_errors": {
                aspect: {
                    "missing_aspect_fn": per_aspect_err[aspect]["missing_aspect_fn"],
                    "spurious_aspect_fp": per_aspect_err[aspect]["spurious_aspect_fp"],
                    "wrong_polarity_fn": per_aspect_err[aspect]["wrong_polarity_fn"],
                    "wrong_polarity_fp": per_aspect_err[aspect]["wrong_polarity_fp"],
                }
                for aspect in ASPECTS
            },
        },
        "per_aspect": report["per_aspect"],
        "per_pair": pair_stats,
        "evidence": {
            "matched_pairs": ev_total,
            "hits": ev_hits,
            "misses": ev_misses,
            "hit_rate": ev_hits / ev_total if ev_total else None,
            "by_clause_count": by_clause,
        },
    }


def insight_error_analysis(
    uit_by_model: Mapping[str, Sequence[Mapping[str, Any]]],
    eval_by_model: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    """Compare ReviewInsight UIT Test vs VietTrust-Eval domain shift and error taxonomy."""
    out_models: dict[str, Any] = {}
    for model_name, _ in INSIGHT_MODELS:
        uit_rows = uit_by_model[model_name]
        eval_all = eval_by_model[model_name]
        eval_primary = [row for row in eval_all if row.get("gold_no_spam") is True]
        uit_rep = _insight_error_taxonomy(uit_rows)
        eval_rep = _insight_error_taxonomy(eval_primary)
        eval_all_rep = _insight_error_taxonomy(eval_all)

        aspect_shift = {}
        for aspect in ASPECTS:
            uit_f1 = float(uit_rep["per_aspect"][aspect]["f1"])
            eval_f1 = float(eval_rep["per_aspect"][aspect]["f1"])
            aspect_shift[aspect] = {
                "uit_f1": uit_f1,
                "uit_support": int(uit_rep["per_aspect"][aspect]["support"]),
                "viettrust_eval_primary_f1": eval_f1,
                "viettrust_eval_primary_support": int(eval_rep["per_aspect"][aspect]["support"]),
                "f1_delta": eval_f1 - uit_f1,
            }

        pair_shift = {}
        for pair in PAIRS:
            u = uit_rep["per_pair"][pair]
            e = eval_rep["per_pair"][pair]
            pair_shift[pair] = {
                "uit_f1": u["f1"],
                "uit_support": u["gold_support"],
                "viettrust_eval_primary_f1": e["f1"],
                "viettrust_eval_primary_support": e["gold_support"],
                "f1_delta": e["f1"] - u["f1"],
            }

        out_models[model_name] = {
            "uit_test": uit_rep,
            "viettrust_eval_primary_no_spam": eval_rep,
            "viettrust_eval_all": eval_all_rep,
            "domain_shift_primary_minus_uit": {
                "pair_micro_f1_delta": eval_rep["pair_micro_f1"] - uit_rep["pair_micro_f1"],
                "by_aspect": aspect_shift,
                "by_pair": pair_shift,
            },
        }
    return {"models": out_models}


def _classify_unsupported_claim(
    *,
    pair: str,
    gold_no_spam_support: int,
    p1_spam_evidence: int,
    p1_wrong_aspect_evidence: int,
    in_p_star: bool,
    in_p1_gold: bool,
) -> str:
    """Classify the root cause of a P1 unsupported claim per ML_SPEC §17.4."""
    if p1_spam_evidence > 0 and p1_wrong_aspect_evidence > 0:
        return "guard_and_aspect"
    if p1_spam_evidence > 0 and in_p1_gold and not in_p_star:
        return "m_min_boundary_guard" if gold_no_spam_support == 1 else "guard_miss"
    if p1_wrong_aspect_evidence > 0 and in_p_star and not in_p1_gold:
        return "m_min_boundary_aspect" if gold_no_spam_support == 1 else "aspect_error"
    if p1_spam_evidence > 0:
        return "m_min_boundary_guard" if gold_no_spam_support == 1 else "guard_miss"
    if p1_wrong_aspect_evidence > 0:
        return "m_min_boundary_aspect" if gold_no_spam_support == 1 else "aspect_error"
    return "other"


def endtoend_error_analysis(
    products: Mapping[str, Sequence[EvaluationReview]],
    matchgate_rows: Sequence[Mapping[str, Any]] | None = None,
    *,
    m_min: int = 2,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Audit P1 unsupported claims, missed claims, contamination, and MatchGate errors.

    Returns (public_aggregate, private_case_refs) where private_case_refs holds
    row/product references strictly for local-only inspection.
    """
    unsupported_records: list[dict[str, Any]] = []
    missed_records: list[dict[str, Any]] = []
    contaminated_records: list[dict[str, Any]] = []
    private_unsupported: list[dict[str, Any]] = []
    private_contaminated: list[dict[str, Any]] = []

    cause_counts: Counter[str] = Counter()
    pair_unsupported_counts: Counter[str] = Counter()
    missed_cause_counts: Counter[str] = Counter()
    missed_pair_counts: Counter[str] = Counter()
    contam_by_gold: Counter[str] = Counter()
    contam_by_state: Counter[str] = Counter()
    contam_p_no: list[float] = []
    contam_aspect_fp = 0
    total_ref = 0
    total_disp = 0
    total_evidence = 0

    for idx, (product_id, reviews) in enumerate(sorted(products.items(), key=lambda kv: int(kv[0])), start=1):
        anon_prod = f"P{idx:02d}"
        by_id = {row.review_id: row for row in reviews}
        ref = reference_claims(reviews, product_id=product_id, by_match=False, m_min=m_min)
        rep_p1 = apply_policy(reviews, "P1", m_min=m_min)
        rep_pstar = apply_policy(reviews, "P*", m_min=m_min)
        rep_p1_gold = apply_policy(reviews, "P1-gold", m_min=m_min)
        score_p1 = score_product(rep_p1, by_id, ref, product_id=product_id, service=False)

        p1_claims = set(score_p1.displayed)
        ref_claims = set(score_p1.reference)
        p1_product_claims = (*rep_p1.strengths, *rep_p1.weaknesses)
        pstar_claims = {claim.pair for claim in (*rep_pstar.strengths, *rep_pstar.weaknesses)}
        p1_gold_claims = {claim.pair for claim in (*rep_p1_gold.strengths, *rep_p1_gold.weaknesses)}

        total_ref += len(ref_claims)
        total_disp += len(p1_claims)

        # Gold NO-SPAM support per pair
        gold_no_spam_by_pair: Counter[str] = Counter()
        for row in reviews:
            if row.guard_gold == "NO-SPAM":
                for pair in {p.pair for p in row.gold_pairs}:
                    gold_no_spam_by_pair[pair] += 1

        claim_by_pair = {claim.pair: claim for claim in p1_product_claims}

        # Unsupported claims
        for pair in sorted(p1_claims - ref_claims):
            claim = claim_by_pair[pair]
            ev_rows = [by_id[ev.review_id] for ev in claim.evidence]
            spam_ev = [row for row in ev_rows if row.guard_gold != "NO-SPAM"]
            wrong_asp_ev = [
                row for row in ev_rows
                if row.guard_gold == "NO-SPAM" and pair not in {p.pair for p in row.gold_pairs}
            ]
            # Also count all routed reviews supporting this claim (beyond top displayed evidence)
            routed_support = [
                row for row in reviews
                if route_v1(row.probabilities).bucket == "product"
                and pair in {p.pair for p in row.predictions}
            ]
            routed_spam = [row for row in routed_support if row.guard_gold != "NO-SPAM"]
            routed_wrong_asp = [
                row for row in routed_support
                if row.guard_gold == "NO-SPAM" and pair not in {p.pair for p in row.gold_pairs}
            ]
            cause = _classify_unsupported_claim(
                pair=pair,
                gold_no_spam_support=gold_no_spam_by_pair[pair],
                p1_spam_evidence=len(routed_spam),
                p1_wrong_aspect_evidence=len(routed_wrong_asp),
                in_p_star=pair in pstar_claims,
                in_p1_gold=pair in p1_gold_claims,
            )
            cause_counts[cause] += 1
            pair_unsupported_counts[pair] += 1
            rec = {
                "claim_id": f"U{len(unsupported_records) + 1:02d}",
                "product_slot": anon_prod,
                "pair": pair,
                "root_cause": cause,
                "gold_no_spam_support": gold_no_spam_by_pair[pair],
                "p1_routed_support": len(routed_support),
                "p1_routed_spam_support": len(routed_spam),
                "p1_routed_wrong_aspect_support": len(routed_wrong_asp),
                "displayed_spam_evidence": len(spam_ev),
                "displayed_wrong_aspect_evidence": len(wrong_asp_ev),
                "in_p_star": pair in pstar_claims,
                "in_p1_gold": pair in p1_gold_claims,
            }
            unsupported_records.append(rec)
            private_unsupported.append({
                **rec,
                "product_index": int(product_id),
                "evidence_row_ids": [row.review_id for row in routed_support],
            })

        # Missed reference claims
        for pair in sorted(ref_claims - p1_claims):
            gold_rows = [
                row for row in reviews
                if row.guard_gold == "NO-SPAM" and pair in {p.pair for p in row.gold_pairs}
            ]
            guard_dropped = sum(1 for row in gold_rows if route_v1(row.probabilities).bucket != "product")
            aspect_missed = sum(1 for row in gold_rows if pair not in {p.pair for p in row.predictions})
            if guard_dropped > 0 and aspect_missed > 0:
                m_cause = "both"
            elif guard_dropped > 0:
                m_cause = "guard_overfilter"
            else:
                m_cause = "aspect_miss"
            missed_cause_counts[m_cause] += 1
            missed_pair_counts[pair] += 1
            missed_records.append({
                "product_slot": anon_prod,
                "pair": pair,
                "root_cause": m_cause,
                "gold_no_spam_support": len(gold_rows),
                "guard_dropped_count": guard_dropped,
                "aspect_missed_count": aspect_missed,
                "in_p_star": pair in pstar_claims,
                "in_p1_gold": pair in p1_gold_claims,
            })

        # Contaminated displayed product evidence
        for claim in p1_product_claims:
            for ev in claim.evidence:
                total_evidence += 1
                row = by_id[ev.review_id]
                if row.guard_gold != "NO-SPAM":
                    decision = route_v1(row.probabilities)
                    p_no = float(row.probabilities[0])
                    is_asp_fp = claim.pair not in {p.pair for p in row.gold_pairs}
                    contam_by_gold[row.guard_gold] += 1
                    contam_by_state[decision.decision_state] += 1
                    contam_p_no.append(p_no)
                    if is_asp_fp:
                        contam_aspect_fp += 1
                    c_rec = {
                        "contamination_id": f"C{len(contaminated_records) + 1:02d}",
                        "product_slot": anon_prod,
                        "pair": claim.pair,
                        "gold_spam": row.guard_gold,
                        "routing_state": decision.decision_state,
                        "calibrated_p_no": round(p_no, 4),
                        "aspect_also_false_positive": is_asp_fp,
                        "claim_unsupported": claim.pair not in ref_claims,
                    }
                    contaminated_records.append(c_rec)
                    private_contaminated.append({
                        **c_rec,
                        "product_index": int(product_id),
                        "row_id": row.review_id,
                    })

    matchgate_audit: dict[str, Any] | None = None
    if matchgate_rows is not None:
        nat_fp: Counter[str] = Counter()
        swap_fn_reason: Counter[str] = Counter()
        swap_fn_same: Counter[str] = Counter()
        swap_fp_reason: Counter[str] = Counter()
        nat_total = 0
        nat_gold_match = 0
        swap_gold_mismatch = 0
        swap_tp = 0
        for item in matchgate_rows:
            is_swap = bool(item["swap"])
            gold_m = str(item["gold"])
            pred_m = str(item["match"])
            reason = str(item["reason"])
            if not is_swap:
                nat_total += 1
                if gold_m == "MATCH":
                    nat_gold_match += 1
                    if pred_m == "MISMATCH":
                        nat_fp[f"{reason}|target={item['target_type']}"] += 1
            else:
                if gold_m == "MISMATCH":
                    swap_gold_mismatch += 1
                    if pred_m == "MISMATCH":
                        swap_tp += 1
                    else:
                        swap_fn_reason[reason] += 1
                        swap_fn_same["same_type" if item.get("same_type") else "different_type"] += 1
                elif pred_m == "MISMATCH":
                    swap_fp_reason[reason] += 1
        matchgate_audit = {
            "natural_rows": nat_total,
            "natural_gold_match": nat_gold_match,
            "natural_false_rejections": sum(nat_fp.values()),
            "natural_false_rejection_breakdown": dict(sorted(nat_fp.items())),
            "swap_gold_mismatch": swap_gold_mismatch,
            "swap_true_positives": swap_tp,
            "swap_false_negatives": sum(swap_fn_reason.values()),
            "swap_fn_by_reason": dict(sorted(swap_fn_reason.items())),
            "swap_fn_by_type_relation": dict(sorted(swap_fn_same.items())),
            "swap_false_positives": sum(swap_fp_reason.values()),
            "swap_fp_by_reason": dict(sorted(swap_fp_reason.items())),
        }

    public = {
        "m_min": m_min,
        "products": len(products),
        "p1_claim_audit": {
            "total_reference_claims": total_ref,
            "total_displayed_claims": total_disp,
            "supported_claims": total_disp - len(unsupported_records),
            "unsupported_claims_count": len(unsupported_records),
            "missed_reference_claims_count": len(missed_records),
            "unsupported_root_causes": dict(sorted(cause_counts.items())),
            "unsupported_by_pair": dict(pair_unsupported_counts.most_common()),
            "unsupported_claims": unsupported_records,
            "missed_root_causes": dict(sorted(missed_cause_counts.items())),
            "missed_by_pair": dict(missed_pair_counts.most_common()),
        },
        "p1_contamination_audit": {
            "total_displayed_product_evidence": total_evidence,
            "contaminated_count": len(contaminated_records),
            "contamination_rate": len(contaminated_records) / total_evidence if total_evidence else 0.0,
            "by_gold_spam": dict(sorted(contam_by_gold.items())),
            "by_routing_state": dict(sorted(contam_by_state.items())),
            "calibrated_p_no_summary": {
                "min": min(contam_p_no),
                "median": float(median(contam_p_no)),
                "max": max(contam_p_no),
            } if contam_p_no else None,
            "aspect_also_false_positive_count": contam_aspect_fp,
            "contaminated_items": contaminated_records,
        },
        "matchgate_error_audit": matchgate_audit,
    }
    private = {
        "unsupported_claims": private_unsupported,
        "contaminated_items": private_contaminated,
    }
    return public, private


def _redact_preview(text: str, *, max_chars: int = 240) -> str:
    """Redact obvious PII tokens before writing local-only inspection summaries."""
    cleaned = _URL_RE.sub("[URL]", text)
    cleaned = _EMAIL_RE.sub("[EMAIL]", cleaned)
    cleaned = _PHONE_RE.sub("[PHONE]", cleaned)
    cleaned = _HANDLE_RE.sub("[USER]", cleaned)
    cleaned = " ".join(cleaned.split())
    return cleaned[:max_chars] + ("..." if len(cleaned) > max_chars else "")


def _load_products_and_matchgate(
    root: Path,
    event_dir: Path,
) -> tuple[dict[str, list[EvaluationReview]], list[dict[str, Any]], dict[str, str]]:
    """Reconstruct natural products and matchgate replay rows without running Java."""
    issues = policy_artifact_issues(root)
    if issues:
        raise EventError(f"E08/E09 replay prerequisites are incomplete: {issues[0]}")
    data = root / "data"
    evaluation = load_eval_manifest(data)
    test_ids = [entry["row_id"] for entry in evaluation if entry["subset"] == "test"]
    product_order = {key: index for index, key in enumerate(sample_product_order(data))}
    train = load_benchmark(data / "raw/vispamdetection", splits=("train",), with_labels=True)
    train_by_id = train.set_index("row_id", drop=False)
    source = train_by_id.loc[test_ids]
    texts = dict(zip(test_ids, source["review_text"].to_list(), strict=True))
    i2 = load_i2_replay(event_dir / _I2_FILE, texts)
    temperature, _ = _calibration(root)
    guard = _calibrated_oof(root, [entry["row_id"] for entry in evaluation], temperature)
    aspects = _unique_rows(
        _adjudicated_rows(root, _A05_RECEIPT, "aspect", "test.adjudicated.jsonl"),
        "row_id",
        set(test_ids),
    )
    current_types = _unique_rows(
        _adjudicated_rows(root, _A05_RECEIPT, "type", "products_test.adjudicated.jsonl"),
        "product_index",
        set(range(10, 40)),
    )
    earlier_types = _unique_rows(
        _adjudicated_rows(root, _A04_RECEIPT, "type", "products_dev.adjudicated.jsonl"),
        "product_index",
        set(range(10)),
    )
    all_types = current_types | earlier_types
    for item in all_types.values():
        validate_annotation(item, "", "type")
    gold_types = {index: row["type"] for index, row in all_types.items()}

    products: dict[str, list[EvaluationReview]] = defaultdict(list)
    source_index: dict[str, int] = {}
    for row in source.itertuples():
        prod_idx = product_order[row.product_key]
        source_index[row.row_id] = prod_idx
        products[str(prod_idx)].append(
            EvaluationReview(
                row.row_id,
                row.review_text,
                guard[row.row_id],
                i2[row.row_id],
                LABELS[row.label],
                _gold_pairs(aspects[row.row_id], row.review_text),
                "",
            )
        )

    candidates = [(row_id, source_index[row_id], False) for row_id in test_ids]
    candidates.extend(
        (entry["row_id"], product_order[entry["target_product_key"]], True)
        for entry in load_swap_manifest(data)
        if entry["subset"] == "test"
    )
    config = load_annotation_config(root / "configs/annotation.yaml")
    permutation = np.random.default_rng(config["match"]["shuffle_seed"]).permutation(len(candidates))
    gold_match = _unique_rows(
        _adjudicated_rows(root, _A05_RECEIPT, "match", "match_test.adjudicated.jsonl"),
        "item_id",
        set(range(1, len(candidates) + 1)),
    )
    pred_match_rows = {
        int(row["item_id"]): row
        for row in (
            json.loads(line)
            for line in (event_dir / "e09_matchgate_predictions.jsonl").read_bytes().splitlines()
            if line.strip()
        )
    }
    matchgate_joined: list[dict[str, Any]] = []
    for item_id, index in enumerate(permutation, start=1):
        row_id, target, swap = candidates[int(index)]
        ann = gold_match[item_id]
        pred = pred_match_rows[item_id]
        src_type = gold_types[source_index[row_id]]
        tgt_type = gold_types[target]
        matchgate_joined.append({
            "item_id": item_id,
            "swap": swap,
            "gold": ann["match"],
            "match": pred["match"],
            "reason": pred["reason"],
            "target_type": pred["target_type"],
            "guard_route": pred["guard_route"],
            "same_type": src_type == tgt_type if swap else None,
        })
    return dict(products), matchgate_joined, texts


def _build_private_candidates(
    root: Path,
    event_dir: Path,
    m4_rows: Sequence[Mapping[str, Any]],
    m5_rows: Sequence[Mapping[str, Any]],
    m2w_rows: Sequence[Mapping[str, Any]],
    anchor_rows: Sequence[Mapping[str, Any]],
    i2_eval_rows: Sequence[Mapping[str, Any]],
    i2_uit_rows: Sequence[Mapping[str, Any]],
    eval_texts: Mapping[str, str],
    e2e_private: Mapping[str, Any],
    *,
    per_bucket: int = 10,
) -> dict[str, Any]:
    """Assemble local-only redacted inspection candidates (never committed)."""
    test_df = load_benchmark(root / "data/raw/vispamdetection", splits=("test",), with_labels=True).set_index("row_id")
    train_df = load_benchmark(root / "data/raw/vispamdetection", splits=("train",), with_labels=True).set_index("row_id")
    uit_test = load_visd4sa(root / "data/raw/UIT-ViSD4SA", "test", has_gate=lambda _: True)
    uit_texts = {f"uit:test:{i}": comment.text for i, comment in enumerate(uit_test)}

    m5_by_id = {row["row_id"]: row for row in m5_rows}
    m2w_by_id = {row["row_id"]: row for row in m2w_rows}

    guard_pairs: dict[str, list[dict[str, Any]]] = {}
    for g_idx, p_idx in MAJOR_GUARD_PAIRS:
        key = f"{LABELS[g_idx]}->{LABELS[p_idx]}"
        matching = [
            row for row in m4_rows if int(row["gold"]) == g_idx and int(row["predicted"]) == p_idx
        ]
        # Sort by calibrated confidence descending (most confident mistakes first)
        matching.sort(
            key=lambda row: -(max(_row_probabilities(row) or [0.0])),
        )
        chosen: list[dict[str, Any]] = []
        for row in matching[:per_bucket]:
            rid = str(row["row_id"])
            src = test_df.loc[rid]
            probs = _row_probabilities(row) or []
            chosen.append({
                "gold": LABELS[g_idx],
                "m4_pred": LABELS[p_idx],
                "m5_pred": LABELS[int(m5_by_id[rid]["predicted"])],
                "m2w_pred": LABELS[int(m2w_by_id[rid]["predicted"])],
                "m4_max_prob": round(max(probs), 4) if probs else None,
                "platform": row["platform"],
                "category": row["product_category"],
                "rating": row["rating"],
                "length_words": row["length_words"],
                "copy_containment": round(float(row["copy_containment"]), 3),
                "redacted_preview": _redact_preview(str(src["review_text"])),
                "description_preview": _redact_preview(str(src["product_description"]), max_chars=120),
            })
        guard_pairs[key] = chosen

    # Annotation-noise cases from Anchor where team_gold != corpus_gold
    noise_rows = [row for row in anchor_rows if int(row["gold"]) != int(row["corpus_gold"])]
    noise_rows.sort(key=lambda row: -(max(_row_probabilities(row) or [0.0])))
    anchor_noise: list[dict[str, Any]] = []
    for row in noise_rows[:per_bucket]:
        rid = str(row["row_id"])
        src = train_df.loc[rid]
        anchor_noise.append({
            "corpus_gold": LABELS[int(row["corpus_gold"])],
            "team_gold": LABELS[int(row["gold"])],
            "sv1": LABELS[int(row["sv1"])],
            "sv2": LABELS[int(row["sv2"])],
            "m4_pred": LABELS[int(row["predicted"])],
            "platform": row["platform"],
            "category": row["product_category"],
            "rating": row["rating"],
            "redacted_preview": _redact_preview(str(src["review_text"])),
        })

    # Insight domain-shift errors on VietTrust-Eval primary NO-SPAM
    insight_cases: list[dict[str, Any]] = []
    for row in i2_eval_rows:
        if row.get("gold_no_spam") is not True:
            continue
        g_pairs = sorted(row["gold_pairs"])
        p_pairs = sorted({item["pair"] for item in row["predictions"]})
        if g_pairs == p_pairs:
            continue
        rid = str(row["row_id"])
        src = train_df.loc[rid]
        insight_cases.append({
            "gold_pairs": g_pairs,
            "pred_pairs": p_pairs,
            "fn_pairs": sorted(set(g_pairs) - set(p_pairs)),
            "fp_pairs": sorted(set(p_pairs) - set(g_pairs)),
            "clause_count": row["clause_count"],
            "product_type_hint": _redact_preview(str(src["product_name"]), max_chars=80),
            "redacted_preview": _redact_preview(eval_texts[rid]),
        })
    insight_cases.sort(key=lambda item: -(len(item["fn_pairs"]) + len(item["fp_pairs"])))

    # UIT evidence-hit misses or polarity errors
    uit_cases: list[dict[str, Any]] = []
    for row in i2_uit_rows:
        uit_g_pairs = {str(pair) for pair in row["gold_pairs"]}
        uit_p_pairs = {str(item["pair"]) for item in row["predictions"]}
        g_aspects = {pair.split("#", 1)[0] for pair in uit_g_pairs}
        p_aspects = {pair.split("#", 1)[0] for pair in uit_p_pairs}
        if (uit_g_pairs - uit_p_pairs) and (g_aspects & p_aspects):
            uit_cases.append({
                "gold_pairs": sorted(uit_g_pairs),
                "pred_pairs": sorted(uit_p_pairs),
                "redacted_preview": _redact_preview(uit_texts[str(row["row_id"])]),
            })
        if len(uit_cases) >= per_bucket:
            break

    # Enrich unsupported claims & contaminated evidence with redacted previews
    unsupported_cases: list[dict[str, Any]] = []
    for item in e2e_private["unsupported_claims"]:
        ev_previews = []
        for rid in item["evidence_row_ids"]:
            src = train_df.loc[rid]
            ev_previews.append({
                "gold_spam": LABELS[int(src["label"])],
                "redacted_preview": _redact_preview(eval_texts[rid]),
            })
        unsupported_cases.append({
            "claim_id": item["claim_id"],
            "product_slot": item["product_slot"],
            "pair": item["pair"],
            "root_cause": item["root_cause"],
            "gold_no_spam_support": item["gold_no_spam_support"],
            "p1_routed_support": item["p1_routed_support"],
            "evidence_previews": ev_previews,
        })

    contaminated_cases: list[dict[str, Any]] = []
    for item in e2e_private["contaminated_items"]:
        rid = item["row_id"]
        contaminated_cases.append({
            "contamination_id": item["contamination_id"],
            "product_slot": item["product_slot"],
            "pair": item["pair"],
            "gold_spam": item["gold_spam"],
            "routing_state": item["routing_state"],
            "calibrated_p_no": item["calibrated_p_no"],
            "aspect_also_false_positive": item["aspect_also_false_positive"],
            "claim_unsupported": item["claim_unsupported"],
            "redacted_preview": _redact_preview(eval_texts[rid]),
        })

    return {
        "private_local_only": True,
        "do_not_commit": True,
        "guard_confusion_candidates": guard_pairs,
        "anchor_annotation_noise_candidates": anchor_noise,
        "insight_viettrust_eval_candidates": insight_cases[:25],
        "insight_uit_polarity_candidates": uit_cases,
        "e2e_unsupported_claims": unsupported_cases,
        "e2e_contaminated_evidence": contaminated_cases,
    }


def _e06_replay_receipt(path: Path) -> str:
    message = "E06 overwrite requires an existing E06 replay aggregate."
    try:
        previous = json.loads(path.read_bytes())
    except ValueError:
        raise FrozenArtifactError(message) from None
    sections = ("input_files_sha256", "guard", "insight", "endtoend")
    if (
        not isinstance(previous, dict)
        or previous.keys() != {"version", "task", "event_mode", "code_commit", "event_receipt_sha256", *sections}
        or previous["version"] != ERROR_ANALYSIS_VERSION
        or previous["task"] != "E06"
        or previous["event_mode"] not in ("test", "synthetic")
        or any(not isinstance(previous[name], dict) for name in sections)
    ):
        raise FrozenArtifactError(message)
    receipt: object = previous["event_receipt_sha256"]
    if not isinstance(receipt, str) or re.fullmatch(r"[0-9a-f]{64}", receipt) is None:
        raise FrozenArtifactError(message)
    return receipt


def _check_e06_outputs(
    root: Path, event_dir: Path, output_path: Path, private_path: Path | None, *, overwrite: bool,
) -> str | None:
    """Check destinations before the reader opens the frozen event."""
    if _paths_overlap(output_path, event_dir) or (
        private_path is not None and (
            _paths_overlap(private_path, event_dir) or _paths_overlap(private_path, output_path)
        )
    ):
        raise EventError("E06 destinations must be separate from the sealed Test event and each other.")
    if output_path.resolve() != output_path.absolute():
        raise EventError("The E06 aggregate destination must not redirect via a symlink.")
    if private_path is not None:
        private = private_path.resolve()
        if private != private_path.absolute() or not private.is_relative_to((root / "artifacts").resolve()):
            raise EventError("Private E06 candidates must stay inside artifacts/ without symlinks.")
        if private.exists():
            raise FrozenArtifactError("The E06 private candidate file already exists.")

    if not output_path.exists():
        return None
    published = (root / PUBLIC_OUTPUT_PATH.parent).resolve()
    if not overwrite or output_path.resolve().is_relative_to(published) or output_path.stat().st_nlink > 1:
        raise FrozenArtifactError("The protected E06 aggregate destination already exists.")
    if not output_path.is_file():
        raise EventError("The E06 aggregate destination must be a file.")
    return _e06_replay_receipt(output_path)


def _publish_e06_aggregate(target: Path, encoded: bytes, *, replace_replay: bool) -> None:
    if not replace_replay or not target.exists():
        write_once(target, encoded)
        return
    pending: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".e06-", suffix=".pending", delete=False) as stream:
            pending = Path(stream.name)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def run_error_analysis(
    root: Path,
    event_dir: Path,
    *,
    output_path: Path | None = None,
    private_cases_path: Path | None = None,
    allow_synthetic: bool = False,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Run full E06 error analysis from sealed Test-event artifacts and write public JSON."""
    target = output_path or (root / PUBLIC_OUTPUT_PATH)
    prior_receipt = _check_e06_outputs(root, event_dir, target, private_cases_path, overwrite=overwrite)
    receipt, receipt_sha = verify_event_receipt(event_dir, allow_synthetic=allow_synthetic)
    if prior_receipt is not None and prior_receipt != receipt_sha:
        raise FrozenArtifactError("The existing E06 replay refers to a different Test event.")
    identity = receipt["identity"]

    benchmark_by_model = {
        model: _read_rows(event_dir / f"guard-benchmark.{model}.seed42.jsonl")
        for model in GUARD_MODELS
    }
    anchor_rows = _read_rows(event_dir / "guard-anchor.M4.seed42.jsonl")
    live_rows = _read_rows(event_dir / "guard-live.M4.seed42.jsonl")

    uit_by_model: dict[str, list[dict[str, Any]]] = {}
    eval_by_model: dict[str, list[dict[str, Any]]] = {}
    for model_name, prefix in INSIGHT_MODELS:
        uit_by_model[model_name] = [
            json.loads(line)
            for line in (event_dir / f"{prefix}_uit.jsonl").read_bytes().splitlines()
            if line.strip()
        ]
        eval_by_model[model_name] = [
            json.loads(line)
            for line in (event_dir / f"{prefix}_viettrust_eval.jsonl").read_bytes().splitlines()
            if line.strip()
        ]

    guard_section = guard_error_analysis(benchmark_by_model, anchor_rows, live_rows)
    insight_section = insight_error_analysis(uit_by_model, eval_by_model)
    products, matchgate_joined, eval_texts = _load_products_and_matchgate(root, event_dir)
    e2e_public, e2e_private = endtoend_error_analysis(products, matchgate_joined)

    # Collect private row IDs and product keys to guard against any leak
    forbidden_ids: set[str] = set()
    for rows in (*benchmark_by_model.values(), anchor_rows, live_rows):
        for row in rows:
            if isinstance(row.get("row_id"), str):
                forbidden_ids.add(row["row_id"])
            if isinstance(row.get("cluster"), str):
                forbidden_ids.add(row["cluster"])
    for rows in (*uit_by_model.values(), *eval_by_model.values()):
        for row in rows:
            if isinstance(row.get("row_id"), str):
                forbidden_ids.add(row["row_id"])

    input_files = [
        *(f"guard-benchmark.{m}.seed42.jsonl" for m in GUARD_MODELS),
        "guard-anchor.M4.seed42.jsonl",
        "guard-live.M4.seed42.jsonl",
        *(f"{prefix}_{ds}.jsonl" for _, prefix in INSIGHT_MODELS for ds in ("uit", "viettrust_eval")),
        "e09_matchgate_predictions.jsonl",
    ]
    payload: dict[str, Any] = {
        "version": ERROR_ANALYSIS_VERSION,
        "task": "E06",
        "event_mode": identity["mode"],
        "code_commit": identity["code_commit"],
        "event_receipt_sha256": receipt_sha,
        "input_files_sha256": {name: fingerprint(event_dir / name) for name in sorted(input_files)},
        "guard": guard_section,
        "insight": insight_section,
        "endtoend": e2e_public,
    }
    assert_public_aggregate_safe(payload, forbidden_values=forbidden_ids)

    candidate_output: tuple[Path, bytes] | None = None
    if private_cases_path is not None:
        cases = _build_private_candidates(
            root,
            event_dir,
            benchmark_by_model["M4"],
            benchmark_by_model["M5"],
            benchmark_by_model["M2w"],
            anchor_rows,
            eval_by_model["I2"],
            uit_by_model["I2"],
            eval_texts,
            e2e_private,
        )
        candidate_output = private_cases_path, json_bytes(cases)

    _publish_e06_aggregate(target, json_bytes(payload), replace_replay=prior_receipt is not None)
    if candidate_output is not None:
        write_once(*candidate_output)

    return {
        "status": "exported",
        "output": target.as_posix(),
        "output_sha256": fingerprint(target),
        "event_receipt_sha256": receipt_sha,
        "private_cases": private_cases_path.as_posix() if private_cases_path is not None else None,
    }
