"""Train-only EDA figures for the report (ROADMAP D06, DATA_SPEC §8, §13.2).

Usage:
    python -X utf8 -I scripts/eda_train.py data docs/figures

Reads ``P_bench`` Train and UIT-ViSD4SA Train (hash-checked) and ``reproducibility/DATA_AUDIT.json``; writes PNG
figures and ``eda_summary.json`` (the numbers behind every figure, i.e. its table view) into the output folder.
No figure shows a review: the only text is category names, aspect names and, in the n-gram panel, single words
or word pairs, computed after redacting phone numbers, emails and URLs, dropping tokens with digits and
excluding every VietTrust-Eval and VietTrust-Anchor row (AGENTS rule 7). Dev and Test are not read.
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from reviewtrust.constants import ASPECTS, LABELS, POLARITIES
from reviewtrust.data.eval_sets import ProtectedRows, exclude_eval_rows
from reviewtrust.data.groups import product_groups
from reviewtrust.data.storage import atomic_write, json_bytes
from reviewtrust.data.tiki import redact
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.text.normalize import project_light_v1

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
CLASS_COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]  # validated: adjacent CVD ΔE ≥ 9.1 (light)
ACCENT = "#2a78d6"
SEQ = matplotlib.colors.LinearSegmentedColormap.from_list("seq", ["#f4f8fd", "#86b6ef", "#2a78d6", "#0d366b"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.titlesize": 10, "axes.titleweight": "bold",
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "axes.grid": False,
    "axes.spines.top": False, "axes.spines.right": False,
})


def _grid(ax: Any, axis: str = "x") -> None:
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _save(fig: Any, out: Path, name: str) -> None:
    fig.savefig(out / name, dpi=200, bbox_inches="tight")
    plt.close(fig)


def fig_class_distribution(train: pd.DataFrame, out: Path) -> dict[str, int]:
    counts = train["label"].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(6, 2.2))
    bars = ax.barh(LABELS[::-1], counts.values[::-1], height=0.55, color=ACCENT)
    for bar, n in zip(bars, counts.values[::-1], strict=True):
        ax.text(bar.get_width() + 120, bar.get_y() + bar.get_height() / 2,
                f"{n:,} ({100 * n / len(train):.1f}%)", va="center", color=INK2)
    ax.set_xlim(0, counts.max() * 1.3)
    ax.set_title("ViSpamReviews Train: class distribution (n = 14,284)", loc="left")
    _grid(ax)
    _save(fig, out, "eda01_class_distribution.png")
    return {LABELS[i]: int(counts[i]) for i in range(4)}


def fig_length_by_class(train: pd.DataFrame, out: Path) -> dict[str, dict[str, float]]:
    lengths = train["review_text"].map(lambda t: len(project_light_v1(t)))
    bins = np.logspace(0, math.log10(1200), 35)
    fig, axes = plt.subplots(1, 4, figsize=(10, 2.4), sharey=False)
    summary = {}
    for k, ax in enumerate(axes):
        x = lengths[train["label"] == k]
        ax.hist(x, bins=bins, color=ACCENT, edgecolor=SURFACE, linewidth=0.6)
        ax.set_xscale("log")
        med = float(np.median(x))
        ax.axvline(med, color=INK, linewidth=1)
        ax.text(med * 1.1, ax.get_ylim()[1] * 0.9, f"median {med:.0f}", color=INK2, fontsize=8)
        ax.set_title(f"{LABELS[k]} (n = {len(x):,})", loc="left")
        ax.set_xlabel("characters (log scale)")
        _grid(ax, "y")
        summary[LABELS[k]] = {"median": med, "p90": float(np.percentile(x, 90))}
    fig.suptitle("Review length by class (Train, after project_light_v1 steps 1-3)", x=0.01, ha="left",
                 fontweight="bold")
    fig.tight_layout()
    _save(fig, out, "eda02_length_by_class.png")
    return summary


def _stacked(ax: Any, table: pd.DataFrame, title: str) -> None:
    left = np.zeros(len(table))
    for k in range(4):
        share = table[k].to_numpy()
        ax.barh(table.index, share, left=left, height=0.6, color=CLASS_COLORS[k], edgecolor=SURFACE,
                linewidth=1.5, label=LABELS[k])
        for y, (s, x0) in enumerate(zip(share, left, strict=True)):
            if s >= 0.07:
                ax.text(x0 + s / 2, y, f"{100 * s:.0f}%", ha="center", va="center", fontsize=7,
                        color="#ffffff" if k == 0 else INK)
        left += share
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_title(title, loc="left")
    ax.invert_yaxis()


def fig_platform_category(train: pd.DataFrame, out: Path) -> dict[str, Any]:
    plat = pd.crosstab(train["platform"], train["label"], normalize="index")
    cat = pd.crosstab(train["product_category"], train["label"], normalize="index")
    cat = cat.loc[cat[0].sort_values().index]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.5, 6.2), gridspec_kw={"height_ratios": [2, 12]})
    _stacked(a1, plat, "Class shares by platform (Train)")
    _stacked(a2, cat, "Class shares by category (Train), most spam first")
    a1.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.25), frameon=False)
    fig.tight_layout()
    _save(fig, out, "eda03_platform_category_by_class.png")
    rows = {"platform": plat.round(4).to_dict(orient="index"), "category": cat.round(4).to_dict(orient="index")}
    return json.loads(json.dumps(rows, default=str))


def fig_copy_containment(train: pd.DataFrame, out: Path) -> dict[str, dict[str, float]]:
    cont = np.array([copy_containment(project_light_v1(r), project_light_v1(d))
                     for r, d in zip(train["review_text"], train["product_description"], strict=True)])
    fig, axes = plt.subplots(1, 4, figsize=(10, 2.3), sharex=True)
    summary = {}
    for k, ax in enumerate(axes):
        x = cont[train["label"].to_numpy() == k]
        ax.hist(x, bins=np.linspace(0, 1, 21), color=ACCENT, edgecolor=SURFACE, linewidth=0.6,
                weights=np.full(len(x), 1 / len(x)))
        share = float((x > 0.8).mean())
        ax.set_title(f"{LABELS[k]}: mean {x.mean():.3f}", loc="left")
        ax.text(0.98, 0.9, f">0.8: {100 * share:.1f}%", transform=ax.transAxes, ha="right", color=INK2, fontsize=8)
        ax.set_xlabel("review 5-grams found in description")
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
        _grid(ax, "y")
        summary[LABELS[k]] = {"mean": round(float(x.mean()), 4), "share_gt_0_8": round(share, 4)}
    fig.suptitle("Copy-paste signal by class (share of reviews per bin, Train)", x=0.01, ha="left",
                 fontweight="bold")
    fig.tight_layout()
    _save(fig, out, "eda04_copy_containment_by_class.png")
    return summary


def fig_reviews_per_product(train: pd.DataFrame, out: Path) -> dict[str, Any]:
    per_product = train.groupby("product_key").size()
    groups = product_groups(train)
    per_group = pd.Series(train["product_key"].to_numpy()).groupby(groups.to_numpy()).nunique()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 2.4))
    a1.hist(per_product, bins=np.arange(0.5, per_product.max() + 1.5), color=ACCENT, edgecolor=SURFACE)
    a1.set_title(f"Train rows per product ({per_product.size:,} products)", loc="left")
    a1.set_xlabel("rows")
    _grid(a1, "y")
    sizes = per_group.value_counts().sort_index()
    a2.bar(sizes.index.astype(str), sizes.values, color=ACCENT, width=0.6)
    a2.set_yscale("log")
    a2.set_title(f"Products per product group ({per_group.size:,} groups, D-23)", loc="left")
    a2.set_xlabel("products sharing one description")
    _grid(a2, "y")
    fig.tight_layout()
    _save(fig, out, "eda05_products_and_groups.png")
    return {"rows_per_product": {"median": float(per_product.median()), "max": int(per_product.max())},
            "products_per_group": {str(k): int(v) for k, v in sizes.items()}}


def fig_phenomena(audit: dict[str, Any], out: Path) -> dict[str, Any]:
    by_label = audit["coverage_development_only"]["vispam_train_by_label"]
    flags = ["negation", "contrast_word", "no_diacritics", "informal_token", "emoji", "repeat_run_4",
             "price_or_unit", "service_word", "url", "phone"]
    mat = np.array([[by_label[str(k)]["shares"][f] for k in range(4)] for f in flags])
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    ax.imshow(mat, cmap=SEQ, vmin=0, vmax=max(0.8, float(mat.max())), aspect="auto")
    for i in range(len(flags)):
        for j in range(4):
            ax.text(j, i, f"{100 * mat[i, j]:.1f}%", ha="center", va="center", fontsize=8,
                    color="#ffffff" if mat[i, j] > 0.45 else INK)
    ax.set_xticks(range(4), LABELS)
    ax.set_yticks(range(len(flags)), [f.replace("_", " ") for f in flags])
    ax.set_title("Share of Train reviews with each signal, by class", loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    _save(fig, out, "eda06_signals_by_class.png")
    return {f: [round(float(v), 4) for v in row] for f, row in zip(flags, mat, strict=True)}


TOKEN = re.compile(r"\w+")


def _ngrams(text: str) -> set[str]:
    clean = redact(project_light_v1(text))[0].lower()
    toks = [t for t in TOKEN.findall(clean) if not any(ch.isdigit() for ch in t) and t not in ("phone", "url", "email")]
    return set(toks) | {f"{a} {b}" for a, b in pairwise(toks)}


def fig_top_ngrams(train: pd.DataFrame, protected: ProtectedRows, out: Path, k: int = 10) -> dict[str, Any]:
    shown = exclude_eval_rows(train, protected)
    docs = [_ngrams(t) for t in shown["review_text"]]
    labels = shown["label"].to_numpy()
    df_class = [Counter() for _ in range(4)]
    for grams, y in zip(docs, labels, strict=True):
        df_class[y].update(grams)
    totals = np.bincount(labels, minlength=4)
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.2))
    summary = {}
    for c, ax in enumerate(axes):
        rest_total = len(docs) - totals[c]
        scored = []
        for g, n in df_class[c].items():
            if n < 15:
                continue
            rest = sum(df_class[o][g] for o in range(4) if o != c)
            lift = ((n + 1) / (totals[c] + 2)) / ((rest + 1) / (rest_total + 2))
            scored.append((lift, n, g))
        top = sorted(scored, reverse=True)[:k]
        ax.barh([g for _, _, g in top][::-1], [lift for lift, _, _ in top][::-1], color=ACCENT, height=0.55)
        ax.set_title(f"{LABELS[c]}", loc="left")
        ax.set_xlabel("lift vs other classes")
        _grid(ax)
        summary[LABELS[c]] = [{"ngram": g, "lift": round(lift, 2), "reviews": n} for lift, n, g in top]
    fig.suptitle("Most class-specific words and word pairs (Train without VietTrust-Eval/Anchor rows, "
                 "≥ 15 reviews, PII redacted)", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    _save(fig, out, "eda07_top_ngrams_by_class.png")
    return {"rows_used": len(shown), "top": summary}


def fig_visd4sa(uit_train: list[Any], out: Path) -> dict[str, Any]:
    counts = Counter(p for c in uit_train for p in c.pairs)
    mat = np.array([[counts[f"{a}#{p}"] for p in POLARITIES] for a in ASPECTS])
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.imshow(mat, cmap=SEQ, aspect="auto")
    for i in range(len(ASPECTS)):
        for j in range(3):
            ax.text(j, i, f"{mat[i, j]:,}", ha="center", va="center", fontsize=8,
                    color="#ffffff" if mat[i, j] > 0.55 * mat.max() else INK)
    ax.set_xticks(range(3), [p.lower() for p in POLARITIES])
    ax.set_yticks(range(len(ASPECTS)), ASPECTS)
    ax.set_title("UIT-ViSD4SA Train: comments per aspect × polarity", loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    fig.tight_layout()
    _save(fig, out, "eda08_visd4sa_aspect_polarity.png")
    return {f"{a}#{p}": int(mat[i, j]) for i, a in enumerate(ASPECTS) for j, p in enumerate(POLARITIES)}


def fig_domain_shift(audit: dict[str, Any], out: Path) -> dict[str, Any]:
    cov = audit["coverage_development_only"]
    flags = ["service_word", "informal_token", "negation", "contrast_word", "price_or_unit", "emoji", "no_diacritics"]
    a = [cov["vispam_train"]["shares"][f] for f in flags]
    b = [cov["visd4sa_train"]["shares"][f] for f in flags]
    y = np.arange(len(flags))
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    ax.barh(y - 0.18, a, height=0.34, color=CLASS_COLORS[0], label="ViSpamReviews Train (marketplace)")
    ax.barh(y + 0.18, b, height=0.34, color=CLASS_COLORS[1], label="UIT-ViSD4SA Train (smartphone retailer)")
    for yy, va, vb in zip(y, a, b, strict=True):
        ax.text(va + 0.01, yy - 0.18, f"{100 * va:.0f}%", va="center", fontsize=7, color=INK2)
        ax.text(vb + 0.01, yy + 0.18, f"{100 * vb:.0f}%", va="center", fontsize=7, color=INK2)
    ax.set_yticks(y, [f.replace("_", " ") for f in flags])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlim(0, 0.7)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Domain gap for ReviewInsight: share of texts with each signal", loc="left")
    _grid(ax)
    fig.tight_layout()
    _save(fig, out, "eda09_domain_gap_signals.png")
    return {f: {"vispam_train": round(x, 4), "visd4sa_train": round(z, 4)} for f, x, z in zip(flags, a, b, strict=True)}


def main(data: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    audit = json.loads((root / "reproducibility" / "DATA_AUDIT.json").read_text(encoding="utf-8"))
    train = load_benchmark(data / "raw" / "vispamdetection")
    protected = ProtectedRows.from_manifests(data / "manifests")
    uit_train = load_visd4sa(data / "raw" / "UIT-ViSD4SA", "train")
    summary = {
        "generator": "scripts/eda_train.py (VietTrust)", "population": "P_bench Train and UIT-ViSD4SA Train only",
        "eda01_class_distribution": fig_class_distribution(train, out),
        "eda02_length_by_class": fig_length_by_class(train, out),
        "eda03_platform_category_by_class": fig_platform_category(train, out),
        "eda04_copy_containment_by_class": fig_copy_containment(train, out),
        "eda05_products_and_groups": fig_reviews_per_product(train, out),
        "eda06_signals_by_class": fig_phenomena(audit, out),
        "eda07_top_ngrams_by_class": fig_top_ngrams(train, protected, out),
        "eda08_visd4sa_aspect_polarity": fig_visd4sa(uit_train, out),
        "eda09_domain_gap_signals": fig_domain_shift(audit, out),
    }
    atomic_write(out / "eda_summary.json", json_bytes(summary))
    print(json.dumps({k: (v if k.startswith("eda01") else "ok") for k, v in summary.items()}, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
