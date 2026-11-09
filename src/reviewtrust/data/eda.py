"""Train-only aggregate figures and protected, redacted private example views."""

import io
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from reviewtrust.constants import ASPECTS, LABELS, PAIRS
from reviewtrust.data.eval_sets import exclude_eval_rows
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.training.classical import prepared_train


def redact_text(text: str, product_name: str = "") -> str:
    """Mask identifying patterns for an unsaved, local EDA view."""
    result = text.replace(product_name, "[SẢN PHẨM]") if product_name else text
    for pattern in (r"https?://\S+|www\.\S+", r"\b[^\s@]+@[^\s@]+\b", r"\d[\d .+-]{4,}\d"):
        result = re.sub(pattern, "[ĐÃ CHE]", result, flags=re.IGNORECASE)
    return result


def preview_examples(frame: Any) -> list[dict[str, str]]:
    """Return at most one safe example per class; never call from an export/log job."""
    safe = exclude_eval_rows(frame, ("dev", "test"))
    examples = []
    for label, name in enumerate(LABELS):
        candidates = safe.loc[safe["label"].eq(label)]
        if len(candidates):
            row = candidates.iloc[0]
            examples.append(
                {"label": name, "redacted_review": redact_text(row["review_text"], row["product_name"])}
            )
    return examples


def generate_train_eda(
    data_dir: Path,
    *,
    figures: Path = Path("docs/figures"),
    summary: Path = Path("reproducibility/week6/eda_summary.json"),
) -> dict[str, Any]:
    """Write aggregate-only PNGs for both Train corpora; preserve existing outputs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.feature_extraction.text import CountVectorizer

    if summary.exists():
        raise FileExistsError("EDA evidence already exists; preserve its recorded identity.")
    frame = prepared_train(data_dir)
    comments = load_visd4sa(data_dir / "raw/UIT-ViSD4SA", "train")
    paths: list[str] = []

    def save(fig: Any, name: str) -> None:
        fig.tight_layout()
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=160, bbox_inches="tight", metadata={"Software": "VietTrust aggregate Train EDA"})
        path = figures / name
        write_once(path, buffer.getvalue())
        plt.close(fig)
        paths.append(str(path).replace("\\", "/"))

    counts = frame["label"].value_counts().reindex(range(4), fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(LABELS, counts, color=["#246c78", "#b45739", "#c99535", "#6c629d"])
    ax.set(title="ViSpamReviews Train — phân bố bốn lớp", ylabel="Số review")
    for i, count in enumerate(counts):
        ax.text(i, count, f"{count:,}", ha="center", va="bottom")
    save(fig, "train_class_distribution.png")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for label, name in enumerate(LABELS):
        subset = frame.loc[frame["label"].eq(label)]
        axes[0].hist(subset["review_text"].str.len(), bins=35, histtype="step", label=name)
        axes[1].hist(subset["product_description"].str.len(), bins=35, histtype="step", label=name)
    for ax, title in zip(axes, ("Độ dài review", "Độ dài mô tả"), strict=True):
        ax.set(title=title, xlabel="Số code point", ylabel="Số dòng (log)", yscale="log")
        ax.legend(fontsize=8)
    save(fig, "train_lengths_by_class.png")

    for column, title, name in (
        ("platform", "Nền tảng × lớp — Train", "train_platform_class.png"),
        ("product_category", "Danh mục × lớp — Train", "train_category_class.png"),
    ):
        table = (
            frame.groupby([column, "label"])
            .size()
            .unstack(fill_value=0)
            .reindex(columns=range(4), fill_value=0)
        )
        fig, ax = plt.subplots(figsize=(10, 5))
        table.rename(columns=dict(enumerate(LABELS))).plot.barh(ax=ax, stacked=True)
        ax.set(title=title, xlabel="Số review", ylabel="")
        save(fig, name)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.boxplot([frame.loc[frame["label"].eq(i), "copy_containment"] for i in range(4)], tick_labels=LABELS)
    ax.set(title="Copy containment × lớp — Train", ylabel="Tỉ lệ character 5-gram chung", ylim=(-0.02, 1.02))
    save(fig, "train_copy_containment.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(frame.groupby("product_key").size(), bins=35, color="#246c78")
    ax.set(
        title="Số review mỗi sản phẩm — Train", xlabel="Review / sản phẩm", ylabel="Số sản phẩm", yscale="log"
    )
    save(fig, "train_reviews_per_product.png")

    pair_counts = Counter(pair for comment in comments for pair in comment.pairs)
    pair_matrix = np.asarray(
        [
            [pair_counts[f"{aspect}#{polarity}"] for polarity in ("POSITIVE", "NEUTRAL", "NEGATIVE")]
            for aspect in ASPECTS
        ]
    )
    fig, ax = plt.subplots(figsize=(10, 4))
    offsets = np.arange(len(ASPECTS))
    for i, polarity in enumerate(("POSITIVE", "NEUTRAL", "NEGATIVE")):
        ax.bar(offsets + (i - 1) * 0.25, pair_matrix[:, i], width=0.25, label=polarity)
    ax.set_xticks(offsets, ASPECTS, rotation=25)
    ax.set(title="UIT-ViSD4SA Train — cặp khía cạnh/cảm xúc", ylabel="Số bình luận có cặp")
    ax.legend()
    save(fig, "uit_train_aspect_polarity.png")

    # Display-only filtering never changes any official fitting population.
    display = exclude_eval_rows(frame, ("dev", "test"))
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for label, ax in enumerate(axes.flat):
        texts = [
            redact_text(row.segmented_text, row.product_name).replace("[ĐÃ CHE]", " ").replace("[SẢN PHẨM]", " ")
            for row in display.loc[display["label"].eq(label)].itertuples()
        ]
        vectorizer = CountVectorizer(ngram_range=(1, 2), min_df=5, token_pattern=r"(?u)\b[^\W\d_][\w_]+\b")
        matrix = vectorizer.fit_transform(texts)
        terms = vectorizer.get_feature_names_out()
        totals = np.asarray(matrix.sum(axis=0)).ravel()
        eligible = [
            i for i, term in enumerate(terms) if not re.search(r"\d|@|http|www|đã che|sản phẩm", term)
        ]
        top = sorted(eligible, key=lambda i: (-totals[i], terms[i]))[:10][::-1]
        ax.barh([terms[i] for i in top], [totals[i] for i in top], color="#246c78")
        ax.set(title=LABELS[label], xlabel="Tần suất n-gram; tối thiểu 5 dòng")
    fig.suptitle("N-gram tổng hợp — đã loại dòng Eval/Anchor và che mẫu nhận diện", y=1.02)
    save(fig, "train_ngrams_by_class.png")

    document = {
        "version": "eda_train_v1",
        "vispam_rows": len(frame),
        "uit_rows": len(comments),
        "class_counts": {LABELS[i]: int(counts[i]) for i in range(4)},
        "products": int(frame["product_key"].nunique()),
        "product_groups": int(frame["product_group"].nunique()),
        "pair_counts": {pair: pair_counts[pair] for pair in PAIRS},
        "display_only_rows": len(display),
        "figures": paths,
        "matplotlib": matplotlib.__version__,
        "raw_examples_exported": False,
        "held_out_used": False,
        "example_view": "preview_examples is private, filtered and redacted; notebook outputs must stay empty",
    }
    write_once(summary, json_bytes(document))
    return document
