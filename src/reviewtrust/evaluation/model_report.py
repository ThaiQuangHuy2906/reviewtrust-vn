"""Generate the model report's LaTeX tables, number macros and figures from public metrics.

Every number in the generated files comes from ``reproducibility/metrics/*.json``.
The only constants are the two published reference scores of the ViSpamReviews v2
paper (ML_SPEC §12.2), which the report cites as literature values. The module
reads whitelisted aggregate keys only. It never renders per-item lists such as
case identifiers, review text, row IDs or product keys.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reviewtrust.constants import LABELS

MODEL_REPORT_VERSION = "model_report_assets_v1"

METRIC_FILES: tuple[str, ...] = (
    "backbone_screen.json", "calibration.json", "classical_cv.json", "context_probe.json",
    "e01_refit.json", "e03_guard_test.json", "e04_guard_stats.json", "e06_error_analysis.json",
    "e07_insight_test.json", "e08_endtoend_test.json", "e09_matchgate_test.json",
    "insight_i2_uit_dev_20261208.json", "learning_curves.json", "loss_study.json",
    "m4_group_cv.json", "r1_dev.json", "rq1_cv.json",
)

# Published four-class macro-F1 on the same 3,963 Test rows (ML_SPEC §12.2), cited, not measured.
LITERATURE_MACRO_F1: tuple[tuple[str, str, float], ...] = (
    ("ViSpamReviews v2 paper", "PhoBERT, review only", 0.7156),
    ("ViSpamReviews v2 paper", "PhoBERT + description (SBERT)", 0.7349),
)

GUARD_MODELS: tuple[tuple[str, str], ...] = (
    ("M0", "Majority class (NO-SPAM)"),
    ("M1", "TF-IDF + Logistic Regression"),
    ("M1w", "M1, balanced class weights"),
    ("M1c", "M1 + description copy + category"),
    ("M2", "TF-IDF + LinearSVC"),
    ("M2w", "M2, balanced class weights"),
    ("M3", "12 features + LightGBM"),
    ("M4-V", "ViSoBERT + MLP head"),
    ("M4-B", "BamiBERT + MLP head"),
    ("M4", "PhoBERT-base + MLP head"),
    ("M5", "ContextTrust (PhoBERT + context)"),
    ("R1", "Authors' PhoBERT recipe"),
)
CLASSICAL = ("M0", "M1", "M1w", "M1c", "M2", "M2w", "M3")
ROBUSTNESS = (
    ("no_diacritics", "Vietnamese diacritics removed"),
    ("teencode", "Teencode"),
    ("repeated_characters", "Repeated characters"),
    ("spacing_punctuation", "Spacing and punctuation"),
)
ROBUST_MODELS = ("M2", "M4-V", "M4-B", "M4", "M5")
INSIGHT_MODELS = (("IB", "IB"), ("I0", "I0"), ("I1", "I1"), ("I2", "I2_42"))
POLICIES = (
    ("P0", "P0: no spam filter"),
    ("P_rand", "P\\_rand: random removal, same count"),
    ("P1", "P1: ReviewGuard filter (M4)"),
    ("P*", "P*: gold-label filter (oracle)"),
)
_DIGITS = dict(zip("0123456789", ("Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven",
                                  "Eight", "Nine"), strict=True))


# ----------------------------------------------------------------------------- formatting

def tex_escape(text: str) -> str:
    """Escape the LaTeX special characters that can appear in labels and identifiers."""
    replacements = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
                    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
                    "^": r"\textasciicircum{}"}
    return "".join(replacements.get(char, char) for char in text)


def dec(value: float, digits: int = 4, *, signed: bool = False) -> str:
    """Format a number with a decimal point and a typographic minus."""
    if math.isnan(value):
        raise ValueError("Cannot format NaN.")
    text = f"{abs(value):.{digits}f}"
    if round(value, digits) < 0:
        return "−" + text
    return ("+" + text) if signed else text


def pct(value: float, digits: int = 2, *, signed: bool = False) -> str:
    """Format a proportion as a percentage number (the unit is given in the header)."""
    return dec(value * 100, digits, signed=signed)


def count(value: int) -> str:
    """Format an integer with thousands commas."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Counts must be integers.")
    return f"{value:,}"


def interval(lower: float, upper: float, formatter: Callable[[float], str]) -> str:
    """Format a confidence interval as ``[lower, upper]``."""
    return f"[{formatter(lower)}, {formatter(upper)}]"


def interval_of(bounds: Sequence[float], formatter: Callable[[float], str]) -> str:
    """Format a two-element bound list as a confidence interval."""
    if len(bounds) != 2:
        raise ValueError("An interval needs exactly two bounds.")
    return interval(bounds[0], bounds[1], formatter)


def macro_name(*parts: str) -> str:
    """Build a letters-only LaTeX command name such as ``vtMFourTestFOne``."""
    name = "vt" + "".join(
        "".join(_DIGITS.get(char, char) for char in re.sub(r"[^0-9A-Za-z]", " ", part).title().replace(" ", ""))
        for part in parts
    )
    if not re.fullmatch(r"[A-Za-z]+", name):
        raise ValueError(f"Invalid macro name {name!r}.")
    return name


# ----------------------------------------------------------------------------- inputs

def load_metrics(metrics_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    """Load the registered metrics files and their SHA-256 values."""
    documents: dict[str, Any] = {}
    hashes: dict[str, str] = {}
    for name in METRIC_FILES:
        content = (metrics_dir / name).read_bytes()
        documents[name] = json.loads(content.decode("utf-8"))
        hashes[name] = hashlib.sha256(content).hexdigest()
    return documents, hashes


def _robustness_metric(robustness: Mapping[str, Any], transform: str) -> tuple[str, int]:
    """Return the metric name and scored row count that all models share for one robustness transform.

    Raises:
        ValueError: If the models of the transform use different metrics or row counts.
    """
    found = {(str(entry["metric"]), int(entry["rows"]))
             for model in ROBUST_MODELS
             for entry in [robustness[f"guard-robustness-{transform}.{model}.seed42.jsonl"]]}
    if len(found) != 1:
        raise ValueError(f"robustness transform {transform} mixes metrics or row counts: {sorted(found)}")
    return found.pop()


def _registry(m: Mapping[str, Any], model: str, seed: int = 42, view: str = "raw",
              population: str = "benchmark") -> dict[str, Any]:
    entry = m["e03_guard_test.json"]["metrics"]["registry"][f"guard-{population}.{model}.seed{seed}.jsonl"]
    return dict(entry[view])


def _classical_pooled(m: Mapping[str, Any], model: str, manifest: str) -> dict[str, Any]:
    cv = m["classical_cv.json"]
    selected = cv["selected_C"].get(model, cv["selected_C"]["M1"] if model == "M1c" else None)
    matches = [item for item in cv["results"]
               if item["model_id"] == model and item["manifest"] == manifest and item["C"] == selected]
    if len(matches) != 1:
        raise ValueError(f"Expected one classical CV result for {model} on {manifest}.")
    return dict(matches[0]["pooled"])


def _neural_refit(m: Mapping[str, Any], model: str, seed: int = 42) -> dict[str, Any]:
    matches = [item for item in m["e01_refit.json"]["neural"].values()
               if item["model_id"] == model and item["seed"] == seed]
    if len(matches) != 1:
        raise ValueError(f"Expected one E01 refit for {model} seed {seed}.")
    return dict(matches[0])


def _mean(values: Sequence[float]) -> float:
    if not values:
        raise ValueError("Cannot average an empty sequence.")
    return sum(values) / len(values)


def epoch_means(runs: Sequence[Mapping[str, Any]], key: str) -> list[tuple[int, float, int]]:
    """Return (epoch, mean value, number of runs) for each epoch that at least one run reached."""
    longest = max(len(run["history"]) for run in runs)
    result = []
    for epoch in range(1, longest + 1):
        values = [run["history"][epoch - 1][key] for run in runs if len(run["history"]) >= epoch]
        result.append((epoch, _mean(values), len(values)))
    return result


# ----------------------------------------------------------------------------- LaTeX helpers

def latex_table(caption: str, label: str, colspec: str, header: Sequence[str],
                rows: Iterable[Sequence[str] | str], note: str | None = None) -> str:
    """Render one booktabs ``tabularx`` table with its caption above and an optional note."""
    lines = [
        "% Generated by scripts/model_report_assets.py from reproducibility/metrics. Do not edit.",
        r"\begin{table}[H]", r"\centering", rf"\caption{{{caption}}}", rf"\label{{{label}}}",
        r"{\small", rf"\begin{{tabularx}}{{\linewidth}}{{{colspec}}}", r"\toprule",
        " & ".join(header) + r"\\", r"\midrule",
    ]
    for row in rows:
        lines.append(row if isinstance(row, str) else " & ".join(row) + r"\\")
    lines += [r"\bottomrule", r"\end{tabularx}}"]
    if note:
        lines.append(rf"\tablenote{{{note}}}")
    lines.append(r"\end{table}")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------- macros

def build_macros(m: Mapping[str, Any]) -> dict[str, str]:
    """Collect every number that the report prose cites, already formatted."""
    out: dict[str, str] = {}

    def put(value: str, *parts: str) -> None:
        name = macro_name(*parts)
        if name in out:
            raise ValueError(f"Duplicate macro {name}.")
        out[name] = value

    # Data split.
    train = _classical_pooled(m, "M0", "cv5_row")
    train_counts = [sum(row) for row in train["confusion_counts"]]
    dev_counts = [int(m["calibration.json"]["dev_class_counts"][str(i)]) for i in range(4)]
    test_m4 = _registry(m, "M4", view="calibrated")
    test_counts = [int(test_m4["per_class"][label]["support"]) for label in LABELS]
    total = sum(train_counts) + sum(dev_counts) + sum(test_counts)
    for name, counts in (("Train", train_counts), ("Dev", dev_counts), ("Test", test_counts)):
        put(count(sum(counts)), name, "rows")
        put(pct(sum(counts) / total, 1), name, "share")
        for label, value in zip(LABELS, counts, strict=True):
            put(count(value), name, label)
            put(pct(value / sum(counts)), name, label, "share")
    put(count(total), "all", "rows")
    put(dec(train_counts[0] / train_counts[1], 1), "imbalance", "ratio")

    # Test metrics of every registered model.
    for model, _ in GUARD_MODELS:
        raw = _registry(m, model)
        for key in ("accuracy", "macro_f1", "macro_precision", "macro_recall", "weighted_f1"):
            put(pct(raw[key]), model, "test", key)
        for label in LABELS:
            put(pct(raw["per_class"][label]["f1"]), model, "test", label, "f1")
    for label in LABELS:
        detail = test_m4["per_class"][label]
        put(pct(detail["recall"]), "M4", "test", label, "recall")
        put(pct(detail["precision"]), "M4", "test", label, "precision")
        put(interval_of(detail["recall_ci95"], pct), "M4", "test", label, "recall", "ci")
    a_test = m["e03_guard_test.json"]["metrics"]["rq3c"]["a_test"]
    put(interval_of(a_test["bootstrap"]["ci95"], pct), "M4", "test", "macro", "ci")
    put(count(int(a_test["products"])), "test", "products")

    # Primary comparisons.
    stats = m["e04_guard_stats.json"]
    for cid, comparison in stats["primary_comparisons"].items():
        put(pct(comparison["estimate"], signed=True), cid, "estimate")
        put(interval(comparison["ci95_lower"], comparison["ci95_upper"],
                     lambda v: pct(v, 3, signed=True)), cid, "ci")
        put(dec(comparison["p_value"]), cid, "p")
        put(dec(comparison["p_value_holm"]), cid, "p", "holm")
        put(count(int(comparison["clusters"])), cid, "clusters")
    put(count(int(stats["bootstrap"]["replicates"])), "bootstrap", "replicates")
    put(dec(stats["alpha"], 2), "alpha")
    for model in ("M4", "M5", "R1"):
        summary = stats["seed_summaries"][model]
        put(pct(summary["macro_f1"]["mean"]), model, "seed", "mean")
        put(pct(summary["macro_f1"]["sd"]), model, "seed", "sd")
        put(pct(summary["macro_f1"]["min"]), model, "seed", "min")
        put(pct(summary["macro_f1"]["max"]), model, "seed", "max")

    # Selection and CV.
    screen = m["backbone_screen.json"]
    put(dec(screen["result"]["L0_macro_f1_mean_3_seeds"] * 100, 2), "M4", "cv", "row", "mean")
    put(dec(screen["result"]["SD_L0"] * 100, 2), "M4", "cv", "row", "sd")
    put(str(screen["execution"]["total_fits"]), "screen", "fits")
    put(dec(screen["execution"]["fit_runtime_hours"], 2), "screen", "hours")
    group = m["m4_group_cv.json"]["comparison"]["gcv3_product"]
    put(pct(group["macro_f1_mean"]), "M4", "cv", "group", "mean")
    put(pct(group["macro_f1_sd"]), "M4", "cv", "group", "sd")
    rq1 = m["rq1_cv.json"]
    for key, entry in rq1["rq1_bootstrap"].items():
        if isinstance(entry, dict) and "estimate" in entry:
            put(pct(entry["estimate"], signed=True), "rq", key, "estimate")
            put(interval(entry["ci_lower"], entry["ci_upper"], lambda v: pct(v, 2, signed=True)),
                "rq", key, "ci")
            put(dec(entry["p_value"], 3), "rq", key, "p")
    loss = m["loss_study.json"]
    put(pct(loss["baseline"]["L0_seed42"]["macro_f1"]), "loss", "L0")
    for key in ("L1", "L2"):
        put(pct(loss["candidates"][key]["pooled"]["macro_f1"]), "loss", key)
    put(pct(loss["decision_detail"]["margin"]), "loss", "margin")

    # Training and learning curves.
    refit = _neural_refit(m, "M4")
    put(count(int(refit["parameter_count"])), "M4", "params")
    put(count(int(_neural_refit(m, "M5")["parameter_count"])), "M5", "params")
    put(count(int(refit["total_optimizer_steps"])), "M4", "refit", "steps")
    put(dec(refit["history"][-1]["train_loss"]), "M4", "refit", "final", "loss")
    put(dec(refit["history"][0]["train_loss"]), "M4", "refit", "first", "loss")
    put(dec(refit["runtime_seconds"] / 60, 1), "M4", "refit", "minutes")
    put(str(refit["final_epochs"]), "M4", "final", "epochs")
    fold_fit_rows = int(m["learning_curves.json"]["groups"]["M4_cv3_row"]["runs"][0]["fit_rows"])
    put(dec(int(refit["train_rows"]) / fold_fit_rows, 1), "M4", "refit", "step", "ratio")
    curves = m["learning_curves.json"]["groups"]
    for key, groupdoc in curves.items():
        runs = groupdoc["runs"]
        train_means = epoch_means(runs, "train_loss")
        stop_means = epoch_means(runs, "stop_nll")
        put(str(len(runs)), key, "runs")
        put(count(int(runs[0]["stop_rows"])), key, "stop", "rows")
        put(count(int(runs[0]["fit_rows"])), key, "fit", "rows")
        for epoch, value, _ in train_means[:4]:
            put(dec(value), key, "train", f"e{epoch}")
        for epoch, value, _ in stop_means[:4]:
            put(dec(value), key, "stop", f"e{epoch}")
        best = [run["best_epoch"] for run in runs]
        argmin = min(stop_means, key=lambda item: item[1])[0]
        put(str(argmin), key, "stop", "argmin")
        put(dec(min(value for _, value, _ in stop_means)), key, "stop", "min")
        put(str(sum(1 for value in best if value == argmin)), key, "best", "at", "argmin")
        put(str(max(len(run["history"]) for run in runs)), key, "max", "epochs")
    r1 = m["r1_dev.json"]
    put(pct(r1["dev_macro_f1_mean"]), "R1", "dev", "mean")
    put(pct(r1["dev_macro_f1_sd"]), "R1", "dev", "sd")
    best_r1 = sorted({int(seed["best_epoch"]) for seed in r1["seeds"].values()})
    put(", ".join(map(str, best_r1)), "R1", "best", "epochs")
    put(str(r1["recipe"]["early_stopping_patience"]), "R1", "patience")
    put(str(r1["recipe"]["max_length"]), "R1", "max", "length")
    r1_42 = r1["seeds"]["42"]["history"]
    put(dec(r1_42[0]["dev_weighted_loss"]), "R1", "dev", "loss", "first")
    put(dec(r1_42[-1]["dev_weighted_loss"]), "R1", "dev", "loss", "last")
    put(pct(r1_42[0]["dev_macro_f1"]), "R1", "dev", "f1", "first")
    put(pct(r1_42[-1]["dev_macro_f1"]), "R1", "dev", "f1", "last")
    put(pct(r1_42[-1]["train_macro_f1"]), "R1", "train", "f1", "last")
    put(dec(r1_42[-1]["train_loss"]), "R1", "train", "loss", "last")
    put(str(len(r1_42)), "R1", "epochs", "run")
    dev_f1 = [item["dev_macro_f1"] for seed in r1["seeds"].values() for item in seed["history"]]
    put(pct(min(dev_f1)), "R1", "dev", "f1", "min")
    put(pct(max(dev_f1)), "R1", "dev", "f1", "max")

    # Overfitting evidence: final train loss vs Test NLL.
    for model in ("M4", "M5"):
        raw = _registry(m, model)
        put(dec(raw["probability_metrics"]["multiclass_nll"]), model, "test", "nll")
        put(dec(_neural_refit(m, model)["history"][-1]["train_loss"]), model, "train", "loss", "final")

    # Calibration.
    for model in ("M4", "M5"):
        cal = m["calibration.json"]["models"][model]["calibration"]
        put(dec(cal["T"], 4), model, "temperature")
        put(dec(cal["ECE15_top_before"]), model, "ece", "before")
        put(dec(cal["ECE15_top_after"]), model, "ece", "after")
        put(dec(cal["nll_before"]), model, "nll", "before")
        put(dec(cal["nll_after"]), model, "nll", "after")
    raw_m4 = _registry(m, "M4")["probability_metrics"]
    cal_m4 = test_m4["probability_metrics"]
    put(dec(raw_m4["ece15_top"]), "M4", "test", "ece", "raw")
    put(dec(cal_m4["ece15_top"]), "M4", "test", "ece", "calibrated")
    put(dec(raw_m4["multiclass_nll"]), "M4", "test", "nll", "raw")
    put(dec(cal_m4["multiclass_nll"]), "M4", "test", "nll", "calibrated")
    states = m["calibration.json"]["models"]["M4"]["calibrated"]["decision_states"]
    put(count(int(states["MIXED_EVIDENCE"])), "M4", "dev", "mixed")
    put(count(int(m["calibration.json"]["models"]["M4"]["changed_state_rows"])), "M4", "dev", "changed")

    # Robustness.
    robustness = m["e03_guard_test.json"]["metrics"]["robustness"]
    for transform, _ in ROBUSTNESS:
        for model in ROBUST_MODELS:
            entry = robustness[f"guard-robustness-{transform}.{model}.seed42.jsonl"]
            put(pct(entry["delta"], signed=True), "rob", transform, model)

    minor = [abs(robustness[f"guard-robustness-{transform}.{model}.seed42.jsonl"]["delta"])
             for transform, _ in ROBUSTNESS
             if transform != "no_diacritics" and _robustness_metric(robustness, transform)[0] == "macro_f1"
             for model in ROBUST_MODELS]
    put(pct(max(minor)), "rob", "minor", "max")
    put(count(_robustness_metric(robustness, "repeated_characters")[1]), "rob", "repeated", "rows")
    put(pct(max(abs(robustness[f"guard-robustness-repeated_characters.{model}.seed42.jsonl"]["delta"])
                for model in ROBUST_MODELS)), "rob", "repeated", "max")

    # Error analysis aggregates.
    bench = m["e06_error_analysis.json"]["guard"]["benchmark"]
    for model in ("M4", "M5", "M2w"):
        put(count(int(bench[model]["error_count"])), model, "errors")
        put(pct(bench[model]["error_rate"]), model, "error", "rate")
    for pair in bench["M4"]["off_diagonal"][:5]:
        key = f"{pair['gold']}to{pair['predicted']}"
        put(count(int(pair["count"])), "M4", "pair", key)
        put(pct(pair["share_of_errors"], 1), "M4", "pair", key, "share")
        put(pct(pair["share_of_gold_class"], 1), "M4", "pair", key, "gold")
    disagreement = m["e06_error_analysis.json"]["guard"]["model_disagreements"]
    for name, doc in disagreement.items():
        for key in ("a_correct_b_wrong", "b_correct_a_wrong"):
            put(count(int(doc[key]["count"])), "dis", name, key)

    # Other system components.
    insight = m["e07_insight_test.json"]["metrics"]
    for model, key in INSIGHT_MODELS:
        put(pct(insight[f"insight_{key}_uit.jsonl"]["all"]["pair_micro_f1"]), "ins", model, "uit")
        put(pct(insight[f"insight_{key}_viettrust_eval.jsonl"]["gold_no_spam"]["pair_micro_f1"]),
            "ins", model, "eval")
    refs = m["e08_endtoend_test.json"]["metrics"]["references"]["spam"]["product"]
    for policy, _ in POLICIES:
        for key in ("precision", "recall", "f1", "contamination"):
            put(pct(refs[policy][key]), "pol", policy.replace("*", "star"), key)
    put(count(int(m["e08_endtoend_test.json"]["metrics"]["natural_products"])), "eval", "products")
    swap = m["e09_matchgate_test.json"]["metrics"]["detection"]["swap"]
    natural = m["e09_matchgate_test.json"]["metrics"]["detection"]["natural"]
    put(pct(swap["recall"]), "mg", "swap", "recall")
    put(pct(swap["precision"]), "mg", "swap", "precision")
    put(pct(natural["false_rejection"]), "mg", "natural", "false", "rejection")
    rq3c = m["e03_guard_test.json"]["metrics"]["rq3c"]
    put(pct(rq3c["d_live"]["primary_v1"]["macro_f1"]), "live", "macro")
    put(pct(rq3c["b_anchor_corpus"]["macro_f1"]), "anchor", "corpus", "macro")
    put(pct(rq3c["c_anchor_team"]["macro_f1"]), "anchor", "team", "macro")
    return out


def render_macros(macros: Mapping[str, str]) -> str:
    """Write the macros as ``\\newcommand`` lines in a stable order."""
    lines = ["% Generated by scripts/model_report_assets.py from reproducibility/metrics. Do not edit."]
    lines += [rf"\newcommand{{\{name}}}{{{value}}}" for name, value in sorted(macros.items())]
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------- tables

def build_tables(m: Mapping[str, Any]) -> dict[str, str]:
    """Render each report table as one LaTeX file body."""
    tables: dict[str, str] = {}
    labels_tex = [tex_escape(label) for label in LABELS]

    # Data split.
    train = _classical_pooled(m, "M0", "cv5_row")
    splits = (
        ("Train", [sum(row) for row in train["confusion_counts"]]),
        ("Dev", [int(m["calibration.json"]["dev_class_counts"][str(i)]) for i in range(4)]),
        ("Test", [int(_registry(m, "M4")["per_class"][label]["support"]) for label in LABELS]),
    )
    total = sum(sum(counts) for _, counts in splits)
    rows: list[Sequence[str] | str] = []
    for name, counts in splits:
        rows.append([name, count(sum(counts)), pct(sum(counts) / total, 1)]
                    + [f"{count(c)} ({pct(c / sum(counts), 1)})" for c in counts])
    tables["split"] = latex_table(
        "ViSpamReviews splits (\\bench{}) and class distribution. Unit: reviews; percentages of the split in parentheses.",
        "tab:split", "Yrr" + "r" * 4,
        ["Split", "Reviews", "\\%"] + labels_tex, rows,
        "Roles: Train is used for 3- and 5-fold CV and for the final refit. Dev is used for temperature scaling, and "
        "R1 alone uses it for early stopping, as in the authors' recipe. "
        "Test is evaluated once. Train counts come from the M0 OOF record on \\code{cv5_row}, Dev counts from the "
        "calibration record and Test counts from the Test event.")

    # Model inventory and parameter counts.
    e01 = m["e01_refit.json"]
    rows = []
    for model in ("M1", "M1w", "M1c", "M2", "M2w"):
        card = e01["classical"][model]["card_summary"]
        features = int(card["word_vocab_size"]) + int(card["char_vocab_size"])
        extra = ""
        if model == "M1c":
            features += int(card["category_count"]) + 1
            extra = " (incl. 12 category columns and 1 description-copy column)"
        rows.append([model, f"{count(features)} TF-IDF features{extra}",
                     count(4 * features + 4), f"C = {dec(float(e01['classical'][model]['C']), 1)}"])
    m3 = e01["classical"]["M3"]["card_summary"]
    rows.append(["M3", f"{count(int(m3['num_features']))} hand-crafted features",
                 f"{count(int(m3['num_trees']))} trees", "LightGBM, fixed parameters"])
    for model in ("M4-V", "M4-B", "M4", "M5"):
        refit = _neural_refit(m, model)
        rows.append([model, f"{tex_escape(refit['backbone_hf_id'])}",
                     count(int(refit["parameter_count"])),
                     f"lr = {refit['learning_rate']:.0e}".replace("e-0", "e−"),
                     ])
    tables["params"] = latex_table(
        "Size of the models refitted on the full Train split. A linear model has 4 × (features + 1) coefficients. "
        "For a neural model, all trainable parameters are counted.",
        "tab:params", "lYrl", ["Model", "Input or backbone", "Parameters", "Main hyperparameter"], rows)

    # Classical C selection on cv5_row.
    cv = m["classical_cv.json"]
    rows = []
    for model in ("M1", "M1w", "M2", "M2w"):
        values = {item["C"]: item["pooled"]["macro_f1"] for item in cv["results"]
                  if item["model_id"] == model and item["manifest"] == "cv5_row"}
        selected = cv["selected_C"][model]
        rows.append([model] + [
            (r"\textbf{" + pct(values[c]) + "}") if c == selected else pct(values[c]) for c in (0.5, 1.0, 2.0)
        ])
    tables["classical_c"] = latex_table(
        "Grid search of the regularization constant C of the classical models on \\code{cv5_row}. "
        "Values are pooled OOF macro-F1 (\\%). Bold marks the selected C.",
        "tab:classicalc", "Yrrr", ["Model", "C = 0.5", "C = 1", "C = 2"], rows)

    # Backbone screen.
    screen = m["backbone_screen.json"]
    names = {"phobert": "PhoBERT-base", "visobert": "ViSoBERT", "bamibert": "BamiBERT"}
    rates = sorted({c["learning_rate"] for doc in screen["screen"].values() for c in doc["candidates"]})
    rows = []
    for backbone, doc in screen["screen"].items():
        values = {c["learning_rate"]: c["pooled"]["macro_f1"] for c in doc["candidates"]}
        cells = []
        for rate in rates:
            if rate not in values:
                cells.append("—")
            elif rate == doc["selected_learning_rate"]:
                cells.append(r"\textbf{" + pct(values[rate]) + "}")
            else:
                cells.append(pct(values[rate]))
        rows.append([names[backbone] + (" ($B^*$)" if backbone == screen["result"]["B_star"] else "")] + cells)
    tables["backbone_screen"] = latex_table(
        "Backbone and learning-rate screen for M4 (\\code{cv3_row}, seed 42, loss L0). Values are pooled OOF "
        "macro-F1 (\\%). Bold marks the learning rate selected for each backbone.",
        "tab:screen", "Y" + "r" * len(rates),
        ["Backbone"] + [f"lr = {r:.0e}".replace("e-0", "e−") for r in rates], rows,
        "Empty cell: learning rate not run (the edge rule adds 5e−6 only when the best rate is at the lower edge).")

    # Loss study.
    loss = m["loss_study.json"]
    names_loss = {"L0": "L0: cross-entropy", "L1": "L1: CE + balanced class weights",
                  "L2": "L2: logit adjustment ($\\tau=1$)"}
    rows = []
    for key in ("L0", "L1", "L2"):
        doc = loss["baseline"]["L0_seed42"] if key == "L0" else loss["candidates"][key]["pooled"]
        rows.append([names_loss[key], pct(doc["macro_f1"]), pct(doc["per_class_f1"]["SPAM-1"]),
                     pct(doc["per_class_f1"]["SPAM-2"]), dec(doc["nll"]), dec(doc["ECE15_top"]),
                     "kept" if key == loss["selected_loss"] else "rejected"])
    tables["loss_study"] = latex_table(
        "Loss study for M4 (PhoBERT, \\code{cv3_row}, seed 42). F1 in \\%. NLL and ECE have no unit.",
        "tab:loss", "Yrrrrrl", ["Loss", "Macro-F1", "F1 SPAM-1", "F1 SPAM-2", "NLL", "ECE", "Decision"], rows,
        f"A candidate replaces L0 only when its macro-F1 is higher by more than {pct(loss['decision_detail']['margin'])} "
        "percentage points ($\\max(0.005, SD_{L0})$).")

    # CV vs Test (generalization) table.
    rows = []
    for model in ("M0", "M1", "M1w", "M2", "M2w", "M3"):
        row_cv = _classical_pooled(m, model, "cv5_row")["macro_f1"]
        group_cv = _classical_pooled(m, model, "gcv5_product")["macro_f1"]
        test = _registry(m, model)["macro_f1"]
        rows.append([model, "5 fold", pct(row_cv), pct(group_cv), pct(test), pct(test - row_cv, signed=True)])
    for model in ("M1c",):
        row_cv = _classical_pooled(m, model, "cv3_row")["macro_f1"]
        group_cv = _classical_pooled(m, model, "gcv3_product")["macro_f1"]
        test = _registry(m, model)["macro_f1"]
        rows.append([model, "3 fold", pct(row_cv), pct(group_cv), pct(test), pct(test - row_cv, signed=True)])
    for model, backbone in (("M4-V", "visobert"), ("M4-B", "bamibert")):
        doc = screen["screen"][backbone]
        row_cv = next(c["pooled"]["macro_f1"] for c in doc["candidates"]
                      if c["learning_rate"] == doc["selected_learning_rate"])
        test = _registry(m, model)["macro_f1"]
        rows.append([model, "3 fold, s42", pct(row_cv), "—", pct(test), pct(test - row_cv, signed=True)])
    group = m["m4_group_cv.json"]["comparison"]
    stats = m["e04_guard_stats.json"]["seed_summaries"]
    tables_rq1 = m["rq1_cv.json"]["tables"]
    for model, row_doc, group_doc in (
        ("M4", group["cv3_row"], group["gcv3_product"]),
        ("M5", tables_rq1["M5"]["cv3_row"], tables_rq1["M5"]["gcv3_product"]),
    ):
        test_mean = stats[model]["macro_f1"]["mean"]
        rows.append([model, "3 fold, 3 seed",
                     f"{pct(row_doc['macro_f1_mean'])} ± {pct(row_doc['macro_f1_sd'])}",
                     f"{pct(group_doc['macro_f1_mean'])} ± {pct(group_doc['macro_f1_sd'])}",
                     f"{pct(test_mean)} ± {pct(stats[model]['macro_f1']['sd'])}",
                     pct(test_mean - row_doc["macro_f1_mean"], signed=True)])
    tables["cv_vs_test"] = latex_table(
        "Macro-F1 (\\%) in row-level CV, product-group CV and on Test. The last column is Test minus row CV "
        "(percentage points).",
        "tab:cvtest", "lYrrrr", ["Model", "CV", "Row CV", "Group CV", "Test", "Gap"], rows,
        "M4, M5: mean ± standard deviation (ddof = 1) over seeds 13, 42 and 2026. CV estimates have a selection "
        "bias, because hyperparameters were selected on the same folds (ML\\_SPEC §5.5).")

    # Main Test table.
    rows = []
    for model, description in GUARD_MODELS:
        raw = _registry(m, model)
        cells = [pct(raw[k]) for k in ("accuracy", "macro_precision", "macro_recall", "macro_f1", "weighted_f1")]
        if model == "M4":
            cells = [r"\textbf{" + c + "}" for c in cells]
        rows.append([model, description] + cells)
        if model == "M3":
            rows.append(r"\midrule")
    tables["test_main"] = latex_table(
        f"Results on ViSpamReviews Test ({count(int(_registry(m, 'M4')['rows']))} reviews, seed 42, unit \\%). "
        "The bold row is M4, the deployed model. Bold does not mark the column maximum.",
        "tab:testmain", "lYrrrrr",
        ["Model", "Description", "Accuracy", "Precision", "Recall", "Macro-F1", "Weighted-F1"], rows,
        "Precision and Recall are macro averages over the 4 classes. Temperature scaling does not change the argmax, "
        "so the classification metrics of M4 are the same before and after calibration. R1 uses the authors' "
        "cleaned text column.")

    # Per-class F1 for selected models.
    rows = []
    for model in ("M2w", "M4-V", "M4-B", "M4", "M5", "R1"):
        raw = _registry(m, model)
        rows.append([model] + [pct(raw["per_class"][label]["f1"]) for label in LABELS])
    tables["per_class_f1"] = latex_table(
        "Per-class F1 on Test (\\%, seed 42).", "tab:perclassf1", "Yrrrr", ["Model"] + labels_tex, rows)

    # M4 per-class detail with Wilson intervals.
    cal = _registry(m, "M4", view="calibrated")
    rows = []
    for label in LABELS:
        detail = cal["per_class"][label]
        rows.append([tex_escape(label), count(int(detail["support"])), pct(detail["precision"]),
                     pct(detail["recall"]), interval_of(detail["recall_ci95"], pct), pct(detail["f1"])])
    tables["m4_per_class"] = latex_table(
        "Per-class metrics of M4 (seed 42) on Test, unit \\%. The 95\\% confidence interval of Recall uses the Wilson method.",
        "tab:m4perclass", "lrrrYr", ["Class", "Support", "Precision", "Recall", "95\\% CI of Recall", "F1"], rows)

    # Seed variation.
    rows = []
    for model in ("M4", "M5", "R1"):
        doc = stats[model]
        rows.append([model, f"{pct(doc['macro_f1']['mean'])} ± {pct(doc['macro_f1']['sd'])}",
                     pct(doc["macro_f1"]["min"]), pct(doc["macro_f1"]["max"]),
                     f"{pct(doc['accuracy']['mean'])} ± {pct(doc['accuracy']['sd'])}"])
    tables["seeds"] = latex_table(
        "Seed variation on Test (seeds 13, 42 and 2026; \\%; standard deviation with ddof = 1). This is a secondary "
        "measure. The deployed seed is 42; the best seed was not selected.",
        "tab:seeds", "lYrrY", ["Model", "Macro-F1", "Minimum", "Maximum", "Accuracy"], rows)

    # Hypothesis tests C1, C2.
    rows = []
    for cid in ("C1", "C2"):
        c = m["e04_guard_stats.json"]["primary_comparisons"][cid]
        rows.append([cid, f"{tex_escape(c['model_a'])} − {tex_escape(c['model_b'])}",
                     pct(c["estimate"], signed=True),
                     interval(c["ci95_lower"], c["ci95_upper"], lambda v: pct(v, 3, signed=True)),
                     dec(c["p_value"]), dec(c["p_value_holm"]), "yes" if c["significant"] else "no"])
    boot = m["e04_guard_stats.json"]["bootstrap"]
    tables["hypothesis"] = latex_table(
        "The two preregistered primary comparisons on Test: macro-F1 difference (percentage points), paired "
        "product-cluster bootstrap and Holm correction.",
        "tab:hypothesis", "lYrrrrl",
        ["ID", "Comparison", "Difference", "95\\% CI", "$p$", "$p_{Holm}$", "Significant"], rows,
        f"{count(int(boot['replicates']))} replicates, seed {boot['seed']}, "
        f"{count(int(m['e04_guard_stats.json']['primary_comparisons']['C1']['clusters']))} product clusters. "
        "Rule: significant when $p_{Holm} < \\alpha = 0.05$.")

    # RQ1 CV bootstrap.
    labels_rq = {
        "m5_minus_m4_cv3_row": "M5 − M4, row CV",
        "m5_minus_m4_gcv3_product": "M5 − M4, group CV",
        "m5_minus_m5_shuffled_cv3_row": "M5 − M5 with shuffled descriptions, row CV",
        "row_gain_minus_group_gain": "(row gain) − (group gain)",
    }
    rows = []
    for key, text in labels_rq.items():
        entry = m["rq1_cv.json"]["rq1_bootstrap"][key]
        rows.append([text, pct(entry["estimate"], signed=True),
                     interval(entry["ci_lower"], entry["ci_upper"], lambda v: pct(v, 2, signed=True)),
                     dec(entry["p_value"], 3)])
    tables["context_cv"] = latex_table(
        "Tests of the role of context in Train CV (OOF, mean probabilities of seeds 13 and 2026, product-group "
        "bootstrap). Macro-F1 differences in percentage points.",
        "tab:contextcv", "Yrrr", ["Comparison", "Difference", "95\\% CI", "$p$"], rows,
        "These are development estimates on Train, not conclusions on Test.")

    # Literature comparison.
    rows = [[source, model, pct(score), "1 seed, early stopping on Dev, max length 100"]
            for source, model, score in LITERATURE_MACRO_F1]
    r1_stats = stats["R1"]["macro_f1"]
    rows.append(["Team (R1, extension)", "Authors' recipe, 3 seeds",
                 f"{pct(r1_stats['mean'])} ± {pct(r1_stats['sd'])}", "authors' notebook"])
    rows.append(["Team (M4)", "PhoBERT + MLP head, seed 42", pct(_registry(m, "M4")["macro_f1"]),
                 "CV on Train, Dev for calibration only"])
    rows.append(["Team (M5)", "ContextTrust, seed 42", pct(_registry(m, "M5")["macro_f1"]),
                 "as M4, plus description and category"])
    tables["literature"] = latex_table(
        "Comparison with published scores on the same 3,963 Test reviews and the same four-class macro-F1 (\\%). "
        "The protocols differ, so this is not a controlled comparison.",
        "tab:literature", "YYrY", ["Source", "Model", "Macro-F1", "Protocol"], rows)

    # Calibration.
    rows = []
    for model in ("M4", "M5"):
        doc = m["calibration.json"]["models"][model]["calibration"]
        rows.append([model, dec(doc["T"]), f"{dec(doc['nll_before'])} → {dec(doc['nll_after'])}",
                     f"{dec(doc['ECE15_top_before'])} → {dec(doc['ECE15_top_after'])}",
                     f"{dec(doc['brier_before'])} → {dec(doc['brier_after'])}"])
    raw_m4 = _registry(m, "M4")["probability_metrics"]
    rows.append(r"\midrule")
    rows.append(["M4 (Test)", dec(m["calibration.json"]["models"]["M4"]["calibration"]["T"]),
                 f"{dec(raw_m4['multiclass_nll'])} → {dec(cal['probability_metrics']['multiclass_nll'])}",
                 f"{dec(raw_m4['ece15_top'])} → {dec(cal['probability_metrics']['ece15_top'])}",
                 f"{dec(raw_m4['multiclass_brier'])} → {dec(cal['probability_metrics']['multiclass_brier'])}"])
    tables["calibration"] = latex_table(
        "Temperature scaling: T is fitted once on Dev "
        f"({count(int(m['calibration.json']['dev_rows']))} reviews). Values before → after. "
        "No unit.",
        "tab:calibration", "lrYYY", ["Model", "T", "NLL", "ECE (15 bins)", "Brier"], rows,
        "The first two rows are measured on the Dev split that fitted T (in-sample). The Test row is measured on data not used to fit T.")

    # Robustness.
    robustness = m["e03_guard_test.json"]["metrics"]["robustness"]
    rows = []
    macro_rows = set()
    for transform, text in ROBUSTNESS:
        metric, rows_scored = _robustness_metric(robustness, transform)
        if metric == "macro_f1":
            macro_rows.add(rows_scored)
        label = text if metric == "macro_f1" else f"{text} ({metric})"
        rows.append([label] + [pct(robustness[f"guard-robustness-{transform}.{model}.seed42.jsonl"]["delta"],
                                   signed=True) for model in ROBUST_MODELS])
    if len(macro_rows) != 1:
        raise ValueError(f"macro-F1 robustness transforms must share one row count: {sorted(macro_rows)}")
    repeated_metric, repeated_rows = _robustness_metric(robustness, "repeated_characters")
    tables["robustness"] = latex_table(
        "Robustness to text noise on Test: metric after the transformation minus the original metric "
        "(percentage points, seed 42).",
        "tab:robustness", "Y" + "r" * len(ROBUST_MODELS), ["Transformation"] + list(ROBUST_MODELS), rows,
        f"Macro-F1 rows use all {count(macro_rows.pop())} Test reviews. The repeated-characters transformation is "
        f"applied only to the {count(repeated_rows)} gold NO-SPAM reviews, and its row gives the change of "
        f"{repeated_metric}, because long character runs are a SPAM-3 signal (ML\\_SPEC §11).")

    # Overfitting evidence.
    rows = []
    for model in ("M4", "M5"):
        key = f"{model}_cv3_row"
        runs = m["learning_curves.json"]["groups"][key]["runs"]
        best_stop = _mean([run["history"][run["best_epoch"] - 1]["stop_nll"] for run in runs])
        best_train = _mean([run["history"][run["best_epoch"] - 1]["train_loss"] for run in runs])
        refit = _neural_refit(m, model)
        raw = _registry(m, model)
        rows.append([model, dec(best_train), dec(best_stop), dec(refit["history"][-1]["train_loss"]),
                     dec(raw["probability_metrics"]["multiclass_nll"])])
    tables["overfit"] = latex_table(
        "Training loss compared with loss on unseen data (cross-entropy, no unit).",
        "tab:overfit", "lYYYY",
        ["Model", "Train loss at best epoch (CV)", "Stop-set NLL at best epoch (CV)",
         "Train loss, last epoch (full Train)", "NLL on Test (seed 42)"], rows,
        "The two CV columns are means of 9 runs (3 seeds × 3 folds, \\code{cv3_row}). Train loss is the mean over "
        "the epoch in training mode (dropout on), so only its trend is comparable with the evaluation NLL.")

    # Error pairs.
    bench = m["e06_error_analysis.json"]["guard"]["benchmark"]

    def pair_count(model: str, gold: str, predicted: str) -> int:
        for pair in bench[model]["off_diagonal"]:
            if pair["gold"] == gold and pair["predicted"] == predicted:
                return int(pair["count"])
        return 0

    rows = []
    for pair in bench["M4"]["off_diagonal"][:8]:
        rows.append([f"{tex_escape(pair['gold'])} → {tex_escape(pair['predicted'])}", count(int(pair["count"])),
                     pct(pair["share_of_errors"], 1), pct(pair["share_of_gold_class"], 1),
                     count(int(pair["high_conf_ge_080_count"])),
                     count(pair_count("M5", pair["gold"], pair["predicted"])),
                     count(pair_count("M2w", pair["gold"], pair["predicted"]))])
    rows.append(r"\midrule")
    rows.append(["Total errors", count(int(bench["M4"]["error_count"])), "100.0", "—", "—",
                 count(int(bench["M5"]["error_count"])), count(int(bench["M2w"]["error_count"]))])
    tables["error_pairs"] = latex_table(
        "The eight most frequent confusion pairs of M4 on Test (gold label → prediction). Unit: reviews or \\%.",
        "tab:errorpairs", "lrZZZrr",
        ["Pair", "M4", "\\% of M4 errors", "\\% of gold class", "M4 conf. $\\geq 0.8$", "M5", "M2w"], rows)

    # Slices from the error analysis (platform and length).
    slices = m["e06_error_analysis.json"]["guard"]["slices"]
    rows = []
    order = {"platform": ("shopee", "tiki"), "length_words": ("le_5", "6_20", "21_50", "gt_50")}
    names_bucket = {"shopee": "Shopee", "tiki": "Tiki", "le_5": "≤ 5", "6_20": "6–20", "21_50": "21–50",
                    "gt_50": "> 50"}
    for dimension, text in (("platform", "Platform"), ("length_words", "Length (words)")):
        for bucket in order[dimension]:
            doc = slices[dimension][bucket]
            rows.append([text, names_bucket[bucket], count(int(doc["M4"]["rows"])),
                         pct(doc["M4"]["macro_f1"]), pct(doc["M5"]["macro_f1"]), pct(doc["M2w"]["macro_f1"])])
            text = ""
    tables["slices"] = latex_table(
        "Macro-F1 (\\%) on Test by platform and by review length (words after segmentation).",
        "tab:slices", "llrrrr", ["Dimension", "Group", "Reviews", "M4", "M5", "M2w"], rows,
        "A small group can miss some classes. The F1 of an absent class is 0, so macro-F1 varies strongly.")

    # ReviewInsight.
    insight = m["e07_insight_test.json"]["metrics"]
    rows = []
    for model, key in INSIGHT_MODELS:
        uit = insight[f"insight_{key}_uit.jsonl"]["all"]
        ev = insight[f"insight_{key}_viettrust_eval.jsonl"]["gold_no_spam"]
        rows.append([model, pct(uit["pair_micro_f1"]),
                     interval_of(uit["bootstrap_intervals"]["pair_micro_f1"], pct),
                     pct(ev["pair_micro_f1"]),
                     interval_of(ev["bootstrap_intervals"]["pair_micro_f1"], pct)])
    uit_comments = insight["insight_I2_42_uit.jsonl"]["all"]["comments"]
    eval_comments = insight["insight_I2_42_viettrust_eval.jsonl"]["gold_no_spam"]["comments"]
    tables["insight"] = latex_table(
        "ReviewInsight: pair micro-F1 on the 30 aspect\\#polarity labels (\\%), with 95\\% bootstrap CIs.",
        "tab:insight", "lrYrY",
        ["Model", f"UIT Test ({count(int(uit_comments))})", "95\\% CI",
         f"VietTrust-Eval ({count(int(eval_comments))})", "95\\% CI"], rows,
        "VietTrust-Eval: the reviews with gold label NO-SPAM in the team's test split. I2 is seed 42.")

    # End-to-end.
    e08 = m["e08_endtoend_test.json"]["metrics"]
    refs = e08["references"]["spam"]["product"]
    ints = e08["policy_intervals"]["spam"]["product"]
    rows = []
    for policy, text in POLICIES:
        cells = [text]
        for key in ("precision", "recall", "f1", "contamination"):
            cells.append(f"{pct(refs[policy][key], 1)} {interval(ints[policy][key]['lower'], ints[policy][key]['upper'], lambda v: pct(v, 1))}")
        rows.append(cells)
    tables["endtoend"] = latex_table(
        f"End-to-end evaluation on {count(int(e08['natural_products']))} products of VietTrust-Eval test "
        "(product claims, \\%; 95\\% product bootstrap CIs).",
        "tab:endtoend", "Yrrrr", ["Policy", "Precision", "Recall", "F1", "Contamination"], rows,
        "Contamination: share of displayed evidence that comes from reviews with a gold spam label.")
    paired = e08["paired_intervals"]["spam"]["product"]
    rows = []
    for key, text in (("P1-P0", "P1 − P0"), ("P1-P_rand", "P1 − P\\_rand"), ("P*-P1", "P* − P1")):
        cells = [text]
        for metric in ("precision", "contamination"):
            doc = paired[key][metric]
            cells.append(f"{pct(doc['estimate'], 1, signed=True)} "
                         f"{interval(doc['lower'], doc['upper'], lambda v: pct(v, 1, signed=True))}")
        rows.append(cells)
    tables["endtoend_paired"] = latex_table(
        "Paired differences between policies (percentage points, 95\\% paired product bootstrap CIs). "
        "This is a descriptive comparison without a hypothesis test.",
        "tab:endtoendpaired", "Yrr", ["Comparison", "Precision", "Contamination"], rows)

    # MatchGate stress test.
    detection = m["e09_matchgate_test.json"]["metrics"]["detection"]
    rows = []
    for key, text in (("natural", "Natural pairs"), ("swap", "Swapped pairs (VietTrust-Swap)")):
        doc = detection[key]
        rows.append([text, count(int(doc["items"])), count(int(doc["gold_mismatch"])),
                     "—" if doc["recall"] is None else pct(doc["recall"]),
                     "—" if doc["precision"] is None else pct(doc["precision"]),
                     pct(doc["false_rejection"]), pct(doc["coverage"])])
    tables["matchgate"] = latex_table(
        "MatchGate on VietTrust-Eval test: a controlled stress test, not a real-world frequency. "
        "Unit: items or \\%.",
        "tab:matchgate", "Yrrrrrr",
        ["Set", "Items", "Gold MISMATCH", "Recall", "Precision", "False removal", "Coverage"], rows,
        f"Recall on different-type pairs: {pct(detection['swap']['different_type_recall'])}\\%. "
        f"Same-type pairs: {pct(detection['swap']['same_type_recall'])}\\%.")

    # RQ3c (descriptive).
    rq3c = m["e03_guard_test.json"]["metrics"]["rq3c"]
    rows = []
    for key, text, doc in (
        ("a", "(a) ViSpamReviews Test, corpus labels", rq3c["a_test"]),
        ("b", "(b) VietTrust-Anchor, corpus labels", rq3c["b_anchor_corpus"]),
        ("c", "(c) VietTrust-Anchor, team labels", rq3c["c_anchor_team"]),
        ("d", "(d) VietTrust-Live 2025–2026, team labels", rq3c["d_live"]["primary_v1"]),
    ):
        rows.append([text, count(int(doc["rows"])), count(int(doc["products"])), pct(doc["macro_f1"]),
                     interval_of(doc["bootstrap"]["ci95"], pct)])
    tables["rq3c"] = latex_table(
        "M4 on new reviews (RQ3c, descriptive only): macro-F1 (\\%) with 95\\% product bootstrap CIs.",
        "tab:rqthreec", "Yrrrr", ["Set and label source", "Reviews", "Products", "Macro-F1", "95\\% CI"], rows,
        f"κ between the independent first pass and the AI-assisted second pass (Appendix~\\ref{{app:ai}}): "
        f"Anchor {dec(rq3c['annotation_kappa']['anchor']['kappa'], 2)}, Live v1 "
        f"{dec(rq3c['annotation_kappa']['live_primary_v1']['kappa'], 2)}. No hypothesis test.")
    return tables


# ----------------------------------------------------------------------------- figures

def render_figures(m: Mapping[str, Any], destination: Path, font_family: str = "Times New Roman") -> dict[str, str]:
    """Render the report figures as vector PDFs and return their SHA-256 values."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    plt.rcParams.update({
        "font.family": font_family, "font.size": 10, "pdf.fonttype": 42,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelcolor": "#17324D", "text.color": "#17324D",
        "xtick.color": "#17324D", "ytick.color": "#17324D",
        "axes.formatter.use_locale": False,
    })
    destination.mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}
    blue, orange, green, purple = "#246C78", "#B45739", "#C99535", "#6C629D"

    def tick(value: float, _: Any = None) -> str:
        return f"{value:g}"

    def save(fig: Any, name: str) -> None:
        buffer = io.BytesIO()
        fig.savefig(buffer, format="pdf", bbox_inches="tight", metadata={
            "Title": f"VietTrust model report: {name}", "Author": "VietTrust",
            "CreationDate": datetime(2026, 12, 10, tzinfo=UTC),
        })
        content = buffer.getvalue()
        (destination / f"{name}.pdf").write_bytes(content)
        hashes[f"{name}.pdf"] = hashlib.sha256(content).hexdigest()
        plt.close(fig)

    from matplotlib.ticker import FuncFormatter, MaxNLocator

    # Learning curves of the CV fits.
    curves = m["learning_curves.json"]["groups"]
    panels = (("M4_cv3_row", "M4, row CV (cv3_row)"), ("M4_gcv3_product", "M4, group CV (gcv3_product)"),
              ("M5_cv3_row", "M5, row CV (cv3_row)"))
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7), sharey=True, layout="constrained")
    for ax, (key, title) in zip(axes, panels, strict=True):
        runs = curves[key]["runs"]
        for run in runs:
            epochs = [item["epoch"] for item in run["history"]]
            ax.plot(epochs, [item["train_loss"] for item in run["history"]], color=blue, alpha=0.25, lw=0.8)
            ax.plot(epochs, [item["stop_nll"] for item in run["history"]], color=orange, alpha=0.25, lw=0.8)
            best = run["best_epoch"]
            ax.plot([best], [run["history"][best - 1]["stop_nll"]], marker="o", ms=3, color=orange, alpha=0.6)
        for series, color, label in (("train_loss", blue, "Train loss"), ("stop_nll", orange, "Validation NLL")):
            means = [(e, v) for e, v, n in epoch_means(runs, series) if n >= 3]
            ax.plot([e for e, _ in means], [v for _, v in means], color=color, lw=2.2, label=label)
        ax.set_title(title, fontsize=10, loc="left")
        ax.set_xlabel("Epoch")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.yaxis.set_major_formatter(FuncFormatter(tick))
        ax.grid(alpha=0.18)
    axes[0].set_ylabel("Cross-entropy")
    axes[0].legend(frameon=False, fontsize=9)
    save(fig, "curves_reviewguard")

    # R1 curves: loss and metrics on Train and Dev.
    r1 = m["r1_dev.json"]["seeds"]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), layout="constrained")
    for index, (seed, doc) in enumerate(sorted(r1.items())):
        history = doc["history"]
        epochs = [item["epoch"] for item in history]
        style = ("-", "--", ":")[index]
        axes[0].plot(epochs, [item["train_loss"] for item in history], color=blue, ls=style,
                     label=f"Train, seed {seed}")
        axes[0].plot(epochs, [item["dev_weighted_loss"] for item in history], color=orange, ls=style,
                     label=f"Dev, seed {seed}")
        axes[1].plot(epochs, [item["train_macro_f1"] * 100 for item in history], color=blue, ls=style)
        axes[1].plot(epochs, [item["dev_macro_f1"] * 100 for item in history], color=orange, ls=style)
        axes[1].plot(epochs, [item["dev_accuracy"] * 100 for item in history], color=green, ls=style)
        best = int(doc["best_epoch"])
        axes[0].plot([best], [history[best - 1]["dev_weighted_loss"]], marker="o", ms=4, color=orange)
    axes[0].set(xlabel="Epoch", ylabel="Class-weighted cross-entropy")
    axes[1].set(xlabel="Epoch", ylabel="%")
    axes[1].plot([], [], color=blue, label="Train macro-F1")
    axes[1].plot([], [], color=orange, label="Dev macro-F1")
    axes[1].plot([], [], color=green, label="Dev accuracy")
    axes[0].legend(frameon=False, fontsize=7, ncol=2)
    axes[1].legend(frameon=False, fontsize=8)
    for ax in axes:
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.yaxis.set_major_formatter(FuncFormatter(tick))
        ax.grid(alpha=0.18)
    save(fig, "curves_r1")

    # I2 curves (UIT Dev).
    runs = [run for run in m["insight_i2_uit_dev_20261208.json"]["runs"]
            if run["backbone"] == "phobert" and run["learning_rate"] == m["insight_i2_uit_dev_20261208.json"]
            ["selected"]["rate"]]
    fig, ax = plt.subplots(figsize=(4.6, 2.6), layout="constrained")
    for index, run in enumerate(sorted(runs, key=lambda item: item["seed"])):
        epochs = [item["epoch"] for item in run["history"]]
        style = ("-", "--", ":")[index % 3]
        ax.plot(epochs, [item["train_loss"] for item in run["history"]], color=blue, ls=style,
                label=f"Train, seed {run['seed']}")
        ax.plot(epochs, [item["stop_nll"] for item in run["history"]], color=orange, ls=style,
                label=f"UIT Dev, seed {run['seed']}")
        best = int(run["best_epoch"])
        ax.plot([best], [run["history"][best - 1]["stop_nll"]], marker="o", ms=4, color=orange)
    ax.set(xlabel="Epoch", ylabel="Binary cross-entropy")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.yaxis.set_major_formatter(FuncFormatter(tick))
    ax.legend(frameon=False, fontsize=7, ncol=2)
    ax.grid(alpha=0.18)
    save(fig, "curves_i2")

    # Confusion matrices on Test.
    models = ("M2w", "M4", "M5")
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.7), layout="constrained")
    short = ["NO", "S-1", "S-2", "S-3"]
    for ax, model in zip(axes, models, strict=True):
        matrix = np.asarray(_registry(m, model)["confusion"], dtype=float)
        normalized = matrix / matrix.sum(axis=1, keepdims=True)
        ax.imshow(normalized, cmap="Blues", vmin=0, vmax=1)
        for i in range(4):
            for j in range(4):
                ax.text(j, i, f"{count(int(matrix[i, j]))}\n{dec(normalized[i, j] * 100, 1)}%",
                        ha="center", va="center", fontsize=7,
                        color="white" if normalized[i, j] > 0.6 else "#17324D")
        ax.set_xticks(range(4), short)
        ax.set_yticks(range(4), short)
        ax.set_title(model, fontsize=10)
        ax.set_xlabel("Predicted")
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].set_ylabel("Gold label")
    save(fig, "confusion_test")

    # Reliability diagram on Dev after temperature scaling (in-sample).
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.9), sharey=True, layout="constrained")
    for ax, model in zip(axes, ("M4", "M5"), strict=True):
        bins = [b for b in m["calibration.json"]["models"][model]["calibrated"]["reliability_diagram"]["top_class"]
                if b["count"] > 0]
        ax.plot([0, 1], [0, 1], color="#999999", lw=0.8, ls="--")
        ax.plot([b["mean_confidence"] for b in bins], [b["mean_observed"] for b in bins], marker="o",
                color=purple, ms=3.5)
        for b in bins:
            ax.annotate(str(b["count"]), (b["mean_confidence"], b["mean_observed"]), fontsize=6,
                        textcoords="offset points", xytext=(2, -8))
        cal = m["calibration.json"]["models"][model]["calibration"]
        ax.set_title(f"{model}, T = {cal['T']:.3f}", fontsize=10, loc="left")
        ax.set(xlabel="Mean confidence (predicted class)", xlim=(0.2, 1.0), ylim=(0.0, 1.0))
        ax.xaxis.set_major_formatter(FuncFormatter(tick))
        ax.yaxis.set_major_formatter(FuncFormatter(tick))
        ax.grid(alpha=0.18)
    axes[0].set_ylabel("Observed accuracy")
    save(fig, "reliability_dev")

    # Per-class F1 comparison on Test.
    compare = ("M2w", "M4-V", "M4-B", "M4", "M5", "R1")
    colors = ("#9AA5B1", "#C99535", "#6C629D", "#246C78", "#B45739", "#5B8C5A")
    fig, ax = plt.subplots(figsize=(7.0, 2.8), layout="constrained")
    groups = list(LABELS) + ["Macro-F1"]
    width = 0.13
    for index, (model, color) in enumerate(zip(compare, colors, strict=True)):
        raw = _registry(m, model)
        values = [raw["per_class"][label]["f1"] * 100 for label in LABELS] + [raw["macro_f1"] * 100]
        positions = [g + (index - (len(compare) - 1) / 2) * width for g in range(len(groups))]
        ax.bar(positions, values, width=width, color=color, label=model)
    ax.set_xticks(range(len(groups)), groups)
    ax.set_ylabel("F1 on Test (%)")
    ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(FuncFormatter(tick))
    ax.legend(frameon=False, fontsize=8, ncol=6, loc="upper center", bbox_to_anchor=(0.5, 1.15))
    ax.grid(axis="y", alpha=0.18)
    save(fig, "test_f1")
    return hashes


# ----------------------------------------------------------------------------- orchestration

_FORBIDDEN = re.compile(r"row_id|product_key|\"text\"|review_text|contaminated_items|case_id", re.IGNORECASE)


def check_public_output(text: str) -> None:
    """Reject generated text that names row-level identifiers or per-item fields."""
    match = _FORBIDDEN.search(text)
    if match:
        raise ValueError(f"Generated output contains a forbidden field name: {match.group(0)!r}.")


def generate_text_assets(metrics_dir: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Return generated LaTeX files (relative path → content) and the input hashes."""
    metrics, hashes = load_metrics(metrics_dir)
    files = {f"tables/{name}.tex": body for name, body in build_tables(metrics).items()}
    files["generated/numbers.tex"] = render_macros(build_macros(metrics))
    for content in files.values():
        check_public_output(content)
    return files, hashes


def write_assets(metrics_dir: Path, report_dir: Path, *, figures: bool = True,
                 font_family: str = "Times New Roman") -> dict[str, Any]:
    """Write tables, macros, figures and provenance into the report directory."""
    files, hashes = generate_text_assets(metrics_dir)
    for relative, content in files.items():
        path = report_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    provenance: dict[str, Any] = {
        "version": MODEL_REPORT_VERSION,
        "inputs_sha256": {f"reproducibility/metrics/{name}": value for name, value in sorted(hashes.items())},
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "text_outputs_sha256": {relative: hashlib.sha256(content.encode("utf-8")).hexdigest()
                                for relative, content in sorted(files.items())},
    }
    if figures:
        metrics, _ = load_metrics(metrics_dir)
        import matplotlib

        provenance["figures_sha256"] = render_figures(metrics, report_dir / "figures", font_family)
        provenance["matplotlib_version"] = matplotlib.__version__
        provenance["font_family"] = font_family
    (report_dir / "generated" / "provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return provenance
