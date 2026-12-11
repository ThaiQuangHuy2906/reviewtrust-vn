"""Recalculate E03 and E05 aggregates from the immutable event predictions."""

import json
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from reviewtrust.constants import LABELS
from reviewtrust.evaluation.metrics import (
    average_precision_any_spam,
    binary_brier_any_spam,
    binary_log_loss_any_spam,
    brier,
    confusion,
    ece15_q,
    ece15_top,
    nll,
    per_class_report,
    roc_auc_any_spam,
)
from reviewtrust.evaluation.stats import wilson_interval
from reviewtrust.evaluation.test_event_guard import GUARD_CLASSICAL_FILES, GUARD_NEURAL_FILES
from reviewtrust.training.calibration_run import reliability_bins

_REPLICATES = 2000
_SEED = 2026
_LABELS = frozenset(range(4))
_RUNTIME = "M4.seed42.jsonl"


def _read_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [json.loads(line) for line in path.read_bytes().splitlines()]
    ids: set[str] = set()
    for row in rows:
        row_id = row["row_id"]
        gold, predicted = row["gold"], row["predicted"]
        if (
            not isinstance(row_id, str) or not row_id or row_id in ids
            or type(gold) is not int or gold not in _LABELS
            or predicted is not None and (type(predicted) is not int or predicted not in _LABELS)
            or (predicted is None) != (row.get("context_eligible") is False)
        ):
            raise ValueError("Invalid row identities, labels or eligibility in saved E03 predictions.")
        ids.add(row_id)
    if not rows:
        raise ValueError("A saved E03 prediction set is empty.")
    return rows


def _classification(rows: Sequence[dict[str, Any]], confidence: str = "probabilities") -> dict[str, Any]:
    scored = [row for row in rows if row["predicted"] is not None]
    counts = {
        "rows": len(rows),
        "scored_rows": len(scored),
        "coverage": len(scored) / len(rows) if rows else None,
    }
    if not scored:
        return {**counts, "macro_f1": None, "probability_metrics": None}
    gold = [row["gold"] for row in scored]
    labels = [row["predicted"] for row in scored]
    matrix = confusion(gold, labels)
    report = per_class_report(gold, labels)
    for i, name in enumerate(LABELS):
        support = int(matrix[i].sum())
        report["per_class"][name]["recall_ci95"] = wilson_interval(int(matrix[i, i]), support) if support else None
    report["confusion"] = matrix.tolist()
    probs = [row.get(confidence) for row in scored]
    if all(value is None for value in probs):
        probability_metrics = None
    elif any(value is None for value in probs):
        raise ValueError("The saved E03 probability field is only partially populated.")
    else:
        if not np.array_equal(np.asarray(probs).argmax(axis=1), labels):
            raise ValueError("Saved E03 probabilities and labels disagree.")
        probability_metrics = {
            "multiclass_nll": nll(gold, probs),
            "multiclass_brier": brier(gold, probs),
            "ece15_top": ece15_top(gold, probs),
            "binary_brier": binary_brier_any_spam(gold, probs),
            "binary_log_loss": binary_log_loss_any_spam(gold, probs),
            "ece15_q": ece15_q(gold, probs),
            "average_precision": average_precision_any_spam(gold, probs),
            "roc_auc": roc_auc_any_spam(gold, probs),
        }
    return {**counts, **report, "probability_metrics": probability_metrics}


def guard_saved_reliability(path: Path, registered: dict[str, Any]) -> dict[str, Any]:
    """Build aggregate diagrams from saved E03 rows after checking the published scores."""
    rows = _read_rows(path)
    scored = [row for row in rows if row["predicted"] is not None]
    gold = np.asarray([row["gold"] for row in scored], dtype=np.int64)
    result: dict[str, Any] = {}
    for branch, field in (("raw", "probabilities"), ("calibrated", "calibrated_probabilities")):
        observed = _classification(rows, field)
        recorded = registered[branch]
        metrics = observed["probability_metrics"]
        if (
            metrics is None
            or observed["rows"] != recorded["rows"]
            or observed["scored_rows"] != recorded["scored_rows"]
            or any(not np.isclose(metrics[key], recorded["probability_metrics"][key], rtol=0, atol=1e-12)
                   for key in ("ece15_top", "ece15_q"))
        ):
            raise ValueError("Saved probability rows disagree with registered ECE or support.")
        probabilities = np.asarray([row[field] for row in scored], dtype=np.float64)
        result[branch] = {
            "scored_rows": len(scored),
            "ece15_top": metrics["ece15_top"],
            "ece15_q": metrics["ece15_q"],
            "top_class": reliability_bins(probabilities.max(axis=1), probabilities.argmax(axis=1) == gold),
            "any_spam_q": reliability_bins(1 - probabilities[:, 0], gold != 0),
        }
    return result


def _length_bucket(length: int) -> str:
    return "le_5" if length <= 5 else "6_20" if length <= 20 else "21_50" if length <= 50 else "gt_50"


def _slices(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, dict[str, list[dict[str, Any]]]] = {
        field: defaultdict(list) for field in ("platform", "product_category", "length_words", "train_unseen")
    }
    for row in rows:
        groups["platform"][row["platform"]].append(row)
        groups["product_category"][row["product_category"]].append(row)
        groups["length_words"][_length_bucket(row["length_words"])].append(row)
        groups["train_unseen"][str(row["train_unseen"]).lower()].append(row)
    output = {
        field: {value: _classification(subset) for value, subset in by_value.items()}
        for field, by_value in groups.items()
    }
    unseen = output["train_unseen"].get("true")
    if unseen is not None:
        unseen["descriptive_only"] = True
    return output


def _per_class_f1(counts: NDArray[np.float64]) -> NDArray[np.float64]:
    diagonal = np.diagonal(counts, axis1=-2, axis2=-1)
    total = counts.sum(axis=-2) + counts.sum(axis=-1)
    return np.asarray(np.divide(2 * diagonal, total, out=np.zeros_like(diagonal), where=total > 0), dtype=np.float64)


def _cluster_counts(
    rows: Sequence[dict[str, Any]], target: str, *, weighted: bool, prediction: str = "predicted",
) -> NDArray[np.float64]:
    products: dict[str, NDArray[np.float64]] = {}
    for row in rows:
        cluster = row["cluster"]
        gold, predicted = row[target], row[prediction]
        weight = float(row["sample_weight"]) if weighted else 1.0
        if cluster is None or gold not in _LABELS or predicted not in _LABELS or not np.isfinite(weight) or weight <= 0:
            raise ValueError("Invalid product cluster, labels or sample weights in saved RQ3c rows.")
        if cluster not in products:
            products[cluster] = np.zeros((4, 4), dtype=np.float64)
        products[cluster][gold, predicted] += weight
    if not products:
        raise ValueError("A registered RQ3c population has no products.")
    return np.stack(list(products.values()))


def _draw_counts(rng: np.random.Generator, clusters: int) -> NDArray[np.int64]:
    return rng.multinomial(clusters, np.full(clusters, 1 / clusters), size=_REPLICATES)


def _bootstrap_f1(counts: NDArray[np.float64], draws: NDArray[np.int64]) -> NDArray[np.float64]:
    confusion_draws = (draws @ counts.reshape(-1, 16)).reshape(-1, 4, 4)
    return _per_class_f1(confusion_draws)


def _bounds(values: NDArray[np.float64]) -> list[float]:
    lower, upper = np.quantile(values, [0.025, 0.975], method="linear")
    return [float(lower), float(upper)]


def _population(
    rows: Sequence[dict[str, Any]], counts: NDArray[np.float64], draws: NDArray[np.int64], target: str,
) -> tuple[dict[str, Any], NDArray[np.float64]]:
    f1 = _per_class_f1(counts.sum(axis=0))
    boot = _bootstrap_f1(counts, draws)
    supports = np.bincount([row[target] for row in rows], minlength=4)
    return {
        "rows": len(rows),
        "products": len(counts),
        "macro_f1": float(f1.mean()),
        "per_class": {
            name: {"f1": float(f1[i]), "support": int(supports[i]), "ci95": _bounds(boot[:, i]) if supports[i] else None}
            for i, name in enumerate(LABELS)
        },
        "bootstrap": {"replicates": _REPLICATES, "seed": _SEED, "ci95": _bounds(boot.mean(axis=1))},
    }, boot.mean(axis=1)


def _delta(a: dict[str, Any], b: dict[str, Any], x: NDArray[np.float64], y: NDArray[np.float64]) -> dict[str, Any]:
    return {"macro_f1_delta": a["macro_f1"] - b["macro_f1"], "ci95": _bounds(x - y)}


def _kappa(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    matrix = confusion([row["sv1"] for row in rows], [row["sv2"] for row in rows])
    observed = float(np.trace(matrix) / len(rows))
    expected = float(np.dot(matrix.sum(axis=0), matrix.sum(axis=1)) / len(rows) ** 2)
    return {"support": len(rows), "observed_agreement": observed,
            "kappa": (observed - expected) / (1 - expected) if expected < 1 else None}


def _anchor_agreement(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    matrix = confusion([row["corpus_gold"] for row in rows], [row["gold"] for row in rows])
    weighted = _cluster_counts(rows, "corpus_gold", weighted=True, prediction="gold")
    per_class = {}
    for index, name in enumerate(LABELS):
        support = int(matrix[index].sum())
        correct = int(matrix[index, index])
        per_class[name] = {
            "support": support, "agreed": correct, "agreement": correct / support if support else None,
            "ci95": wilson_interval(correct, support) if support else None,
        }
    return {
        "confusion": matrix.tolist(), "per_class": per_class,
        "weighted_macro_f1": float(_per_class_f1(weighted.sum(axis=0)).mean()),
    }


def _rq3c(
    test: list[dict[str, Any]], anchor: list[dict[str, Any]], live: list[dict[str, Any]],
) -> dict[str, Any]:
    rng = np.random.default_rng(_SEED)
    test_counts = _cluster_counts(test, "gold", weighted=False)
    anchor_gold = _cluster_counts(anchor, "corpus_gold", weighted=True)
    anchor_team = _cluster_counts(anchor, "gold", weighted=True)
    a, draw_a = _population(test, test_counts, _draw_counts(rng, len(test_counts)), "gold")
    paired = _draw_counts(rng, len(anchor_gold))
    b, draw_b = _population(anchor, anchor_gold, paired, "corpus_gold")
    c, draw_c = _population(anchor, anchor_team, paired, "gold")
    primary = [row for row in live if row["live_version"] == "v1"]
    versions = {
        "primary_v1": primary, "secondary_v1_v3": live,
        "primary_v1_no_name_overlap": [row for row in primary if not row["same_name_overlap"]],
        "secondary_v1_v3_no_name_overlap": [row for row in live if not row["same_name_overlap"]],
    }
    by_variant = {}
    for name, subset in versions.items():
        counts = _cluster_counts(subset, "gold", weighted=False)
        d, draw_d = _population(subset, counts, _draw_counts(rng, len(counts)), "gold")
        by_variant[name] = {**d, "d_minus_c": _delta(d, c, draw_d, draw_c), "d_minus_a": _delta(d, a, draw_d, draw_a)}
    platforms = {row["platform"] for row in live}
    platform_context = None
    if len(platforms) == 1:
        platform = next(iter(platforms))
        on_test = [row for row in test if row["platform"] == platform]
        on_anchor = [row for row in anchor if row["platform"] == platform]
        test_only = _cluster_counts(on_test, "gold", weighted=False)
        anchor_gold_only = _cluster_counts(on_anchor, "corpus_gold", weighted=True)
        anchor_team_only = _cluster_counts(on_anchor, "gold", weighted=True)
        shared = _draw_counts(rng, len(anchor_gold_only))
        platform_b, boot_b = _population(on_anchor, anchor_gold_only, shared, "corpus_gold")
        platform_c, boot_c = _population(on_anchor, anchor_team_only, shared, "gold")
        platform_context = {
            "platform": platform,
            "a_test": _population(on_test, test_only, _draw_counts(rng, len(test_only)), "gold")[0],
            "b_anchor_corpus": platform_b,
            "c_anchor_team": platform_c,
            "c_minus_b": _delta(platform_c, platform_b, boot_c, boot_b),
        }
    return {
        "descriptive_only": True,
        "method": "Product bootstrap. Four fixed labels, with zero F1 if absent. No significance test.",
        "anchor_weight_source": "DATA_SPEC §16.2, corpus-label pool count divided by sample count.",
        "a_test": a, "b_anchor_corpus": b, "c_anchor_team": c, "d_live": by_variant,
        "c_minus_b": _delta(c, b, draw_c, draw_b), "live_platform_context": platform_context,
        "anchor_team_vs_corpus": _anchor_agreement(anchor),
        "annotation_kappa": {
            "live_primary_v1": _kappa(primary), "live_secondary_v1_v3": _kappa(live), "anchor": _kappa(anchor),
        },
    }


def _robustness(
    original: list[dict[str, Any]], altered: list[dict[str, Any]], *, repeated_only: bool,
) -> dict[str, Any]:
    expected = [row for row in original if row["gold"] == 0] if repeated_only else original
    if [(r["row_id"], r["gold"]) for r in expected] != [(r["row_id"], r["gold"]) for r in altered]:
        raise ValueError("Robustness rows do not match the registered benchmark subset.")
    pairs = [(left, right) for left, right in zip(expected, altered, strict=True)
             if left["predicted"] is not None and right["predicted"] is not None]
    baseline = _classification([left for left, _ in pairs])
    variation = _classification([right for _, right in pairs])
    if repeated_only:
        metric = "NO-SPAM recall"
        raw = baseline.get("per_class", {}).get("NO-SPAM", {}).get("recall")
        shifted = variation.get("per_class", {}).get("NO-SPAM", {}).get("recall")
    else:
        metric = "macro_f1"
        raw, shifted = baseline["macro_f1"], variation["macro_f1"]
    return {
        "metric": metric, "rows": len(expected), "paired_scored_rows": len(pairs), "benchmark": raw,
        "perturbed": shifted, "delta": shifted - raw if shifted is not None and raw is not None else None,
    }


def guard_saved_report(predictions: Path) -> dict[str, Any]:
    """Compute aggregate E03, E05 and RQ3c results without reopening corpus data."""
    rows = {name: _read_rows(predictions / name) for name in GUARD_CLASSICAL_FILES + GUARD_NEURAL_FILES}
    registry = {}
    robustness = {}
    for name, records in rows.items():
        if name.startswith("guard-robustness-"):
            model = name.split(".", maxsplit=1)[1]
            robustness[name] = _robustness(
                rows[f"guard-benchmark.{model}"], records,
                repeated_only=name.startswith("guard-robustness-repeated_characters."),
            )
        report = {"raw": _classification(records)}
        if any("calibrated_probabilities" in row for row in records):
            report["calibrated"] = _classification(records, "calibrated_probabilities")
        if name.startswith("guard-benchmark."):
            report["slices"] = _slices(records)
        registry[name] = report
    return {
        "version": "e03_guard_metrics_v1",
        "registry": registry,
        "length_bins": "Segmented review words, thresholds 5, 20 and 50 from the existing descriptive slices.",
        "robustness_delta": "Perturbed metric minus benchmark metric on the same scored rows.",
        "raw_only_r1": "R1 uses the author's tokenized benchmark column. The 11 exclusions have no registered R1 input.",
        "robustness": robustness,
        "rq3c": _rq3c(
            rows[f"guard-benchmark.{_RUNTIME}"], rows[f"guard-anchor.{_RUNTIME}"], rows[f"guard-live.{_RUNTIME}"],
        ),
    }
