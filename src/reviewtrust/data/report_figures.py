"""Render course-report figures from public aggregate statistics only."""

import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from reviewtrust.constants import ASPECTS, LABELS
from reviewtrust.data.storage import json_bytes, write_once


def render_report_figures(statistics: Path, destination: Path) -> dict[str, Any]:
    """Create four vector figures with an installed Times New Roman font, without corpus access."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.ticker import FuncFormatter

    names = ("lengths", "categories", "aspect_polarity", "ngrams")
    if any((destination / f"{name}.pdf").exists() for name in names):
        raise FileExistsError("Select a new directory; existing report figures are preserved.")
    if (destination / "figure_provenance.json").exists():
        raise FileExistsError("Existing figure provenance is preserved.")
    font_path = font_manager.findfont("Times New Roman", fallback_to_default=False)
    plt.rcParams.update({
        "font.family": "Times New Roman", "font.size": 12, "pdf.fonttype": 42,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelcolor": "#17324D", "text.color": "#17324D",
        "xtick.color": "#17324D", "ytick.color": "#17324D",
    })
    stats = json.loads(statistics.read_text(encoding="utf-8"))
    vsp = stats["vispam"]
    colors = ["#246C78", "#B45739", "#C99535", "#6C629D"]
    output: dict[str, Any] = {
        "source_sha256": hashlib.sha256(statistics.read_bytes()).hexdigest(),
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "matplotlib_version": matplotlib.__version__, "font_family": "Times New Roman",
        "language": "en", "term_language": "vi",
        "font_file_sha256": hashlib.sha256(Path(font_path).read_bytes()).hexdigest(),
        "figures": {},
    }

    def save(fig: Any, name: str, population: str) -> None:
        buffer = io.BytesIO()
        fig.savefig(buffer, format="pdf", bbox_inches="tight", metadata={
            "Title": f"VietTrust: {name}", "Author": "VietTrust",
            "Subject": population,
            "CreationDate": datetime(2026, 11, 13, tzinfo=UTC),
        })
        content = buffer.getvalue()
        write_once(destination / f"{name}.pdf", content)
        output["figures"][f"{name}.pdf"] = {
            "sha256": hashlib.sha256(content).hexdigest(), "population": population,
        }
        plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(6.3, 5.8), layout="constrained")
    for ax, column, title in zip(axes, ("review_raw_chars", "description_raw_chars"),
                                 ("Raw review", "Raw description, weighted by review row"), strict=True):
        hist = vsp["length_histograms"][column]
        edges = np.asarray(hist["edges"])
        for label, color in zip(LABELS, colors, strict=True):
            counts = np.asarray(hist["by_class"][label])
            ax.stairs(counts / sum(counts) * 100, edges, label=label, color=color, linewidth=1.5)
        ax.set_title(title, fontsize=13, loc="left")
        ax.set(xlabel="Length (Unicode code points)", ylabel="Reviews within class (%)")
        ax.set_yscale("symlog", linthresh=0.1)
        ax.set_yticks([0, 0.1, 1, 10, 100], ["0", "0.1", "1", "10", "100"])
        ax.grid(axis="y", alpha=0.18)
    axes[0].legend(ncol=2, frameon=False, loc="upper right", fontsize=11)
    save(fig, "lengths", "ViSpamReviews P_bench Train: 14,284 rows; per-class denominator")

    table = vsp["platform_category_class_counts"]["product_category"]
    ordered = sorted(table, key=lambda key: -sum(table[key]))
    counts = np.asarray([table[key] for key in ordered])
    totals = counts.sum(axis=1)
    fig, ax = plt.subplots(figsize=(6.3, 4.6), layout="constrained")
    left = np.zeros(len(ordered))
    for i, color in enumerate(colors):
        share = counts[:, i] / totals * 100
        ax.barh(np.arange(len(ordered)), share, left=left, color=color, label=LABELS[i], height=0.7)
        left += share
    category_labels = {
        "Thời Trang": "Fashion", "Điện Tử": "Electronics",
        "Điện Thoai - Máy Tính": "Phones - Computers", "Nhà Cửa - Đời Sống": "Home - Living",
        "Giày Dép": "Footwear", "Khác": "Other", "Máy Ảnh": "Cameras",
        "Phương Tiện": "Vehicles", "Sách": "Books", "Sắc Đẹp": "Beauty",
        "Thể Thao": "Sports", "Đồ Chơi": "Toys",
    }
    labels = [category_labels[key] for key in ordered]
    output["category_display_labels"] = category_labels
    ax.set_yticks(np.arange(len(ordered)), [f"{label} ({n:,})"
                                          for label, n in zip(labels, totals, strict=True)])
    ax.invert_yaxis()
    ax.set(xlim=(0, 100), xlabel="Reviews within category (%)")
    ax.legend(ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.02), loc="lower center", fontsize=11)
    save(fig, "categories", "ViSpamReviews P_bench Train: 14,284 rows; per-category denominator")

    pairs = stats["uit"]["pairs"]
    polarities = ("POSITIVE", "NEGATIVE", "NEUTRAL")
    matrix = np.asarray([[pairs[f"{aspect}#{polarity}"] for polarity in polarities] for aspect in ASPECTS])
    fig, ax = plt.subplots(figsize=(6.3, 5.0), layout="constrained")
    ax.imshow(matrix, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(3), ["Positive", "Negative", "Neutral"])
    ax.set_yticks(range(len(ASPECTS)), ASPECTS)
    ax.tick_params(length=0)
    for (row, col), value in np.ndenumerate(matrix):
        count = f"{value:,}"
        percentage = f"{value / stats['uit']['rows'] * 100:.2f}"
        ax.text(col, row, f"{count} ({percentage}%)", ha="center", va="center",
                color="white" if value > 0.52 * matrix.max() else "#17324D", fontsize=11)
    save(fig, "aspect_polarity", "UIT-ViSD4SA Train: 7,785 comments; unique pair per comment")

    fig, axes = plt.subplots(2, 2, figsize=(6.3, 5.3), layout="constrained")
    for ax, label, color in zip(axes.flat, LABELS, colors, strict=True):
        data = vsp["ngrams"]["by_class"][label]
        terms = data["terms"][:5]
        positions = np.arange(len(terms))
        values = [term["document_count"] / data["rows"] * 100 for term in terms]
        ax.barh(positions, values, color=color)
        ax.set_yticks(positions, [term["term"] for term in terms])
        ax.invert_yaxis()
        ax.set_title(f"{label}; n = {data['rows']:,}", fontsize=12, loc="left")
        ax.set(xlim=(0, 75), xlabel="Reviews with term (%)")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, pos: f"{value:g}"))
        for y, value in zip(positions, values, strict=True):
            ax.text(value + 1, y, f"{value:.1f}", va="center", fontsize=11)
    save(fig, "ngrams", "ViSpamReviews Train display subset: 13,731 rows; excludes Eval and Anchor")
    write_once(destination / "figure_provenance.json", json_bytes(output))
    return output
