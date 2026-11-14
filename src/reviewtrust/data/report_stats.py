"""Aggregate-only Train statistics for the course data report, without model fits."""

import hashlib
import html
import importlib.metadata
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.feature_extraction.text import CountVectorizer

from reviewtrust.constants import LABELS
from reviewtrust.data.eda import redact_text
from reviewtrust.data.eval_sets import ProtectedRows, exclude_eval_rows
from reviewtrust.data.fingerprints import ARCHIVES, FILES, UIT_FILES
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.features.handcrafted import FEATURE_NAMES, transform_handcrafted
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter
from reviewtrust.training.classical import prepared_train


def describe(values: Any) -> dict[str, int | float]:
    """Describe a finite population with ddof=0 and linearly interpolated quartiles."""
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 1 or not len(array) or not np.isfinite(array).all():
        raise ValueError("Statistics require a nonempty finite one-dimensional population.")
    q1, median, q3 = np.quantile(array, [0.25, 0.5, 0.75], method="linear")
    iqr = q3 - q1
    return {
        "n": len(array), "mean": float(array.mean()), "median": float(median),
        "variance": float(array.var(ddof=0)), "min": float(array.min()),
        "q1": float(q1), "q3": float(q3), "iqr": float(iqr), "max": float(array.max()),
        "outside_tukey_fences": int(((array < q1 - 1.5 * iqr) | (array > q3 + 1.5 * iqr)).sum()),
    }


def cramers_v(table: Any) -> float:
    """Return uncorrected descriptive Cramer's V; empty margins are excluded."""
    counts = np.asarray(table, dtype=np.float64)
    if counts.ndim != 2 or not np.isfinite(counts).all() or (counts < 0).any():
        raise ValueError("Association requires a finite nonnegative contingency table.")
    counts = counts[counts.sum(axis=1) > 0][:, counts.sum(axis=0) > 0]
    if min(counts.shape, default=0) < 2:
        raise ValueError("Association requires two nonempty levels on each axis.")
    total = counts.sum()
    expected = np.outer(counts.sum(axis=1), counts.sum(axis=0)) / total
    return float(np.sqrt((((counts - expected) ** 2 / expected).sum() / total) / (min(counts.shape) - 1)))


def text_quality(texts: list[str]) -> dict[str, Any]:
    """Count raw Unicode properties and v2 changes; return no input strings."""
    normalized = [project_light_v2(text) for text in texts]
    special = [sum(unicodedata.category(c)[0] in "PS" for c in text) for text in texts]
    characters = sum(map(len, texts))
    counts = {
        "empty_raw": sum(not text.strip() for text in texts),
        "empty_v2": sum(not text.strip() for text in normalized),
        "not_nfc": sum(unicodedata.normalize("NFC", text) != text for text in texts),
        "changed_by_v2": sum(a != b for a, b in zip(texts, normalized, strict=True)),
        "control_c0_c1": sum(any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in t) for t in texts),
        "control_nonwhitespace": sum(any((ord(c) < 32 or 127 <= ord(c) <= 159) and not c.isspace()
                                         for c in t) for t in texts),
        "html_entity_decoded": sum(html.unescape(t) != t for t in texts),
        "no_letter_v2": sum(not any(c.isalpha() for c in t) for t in normalized),
        "special_character_present": sum(n > 0 for n in special),
    }
    keys = [" ".join(unicodedata.normalize("NFC", t).split()) for t in texts]
    multiplicities = Counter(keys)
    return {
        "rows": len(texts), "counts": counts,
        "raw_codepoints": characters, "special_codepoints": sum(special),
        "special_codepoint_share": sum(special) / characters if characters else 0.0,
        "special_share_per_row": describe([n / len(t) if t else 0.0 for n, t in zip(special, texts, strict=True)]),
        "duplicate_groups": sum(n > 1 for n in multiplicities.values()),
        "duplicate_member_rows": sum(n for n in multiplicities.values() if n > 1),
        "duplicate_excess_rows": sum(n - 1 for n in multiplicities.values()),
    }


def safe_ngrams(frame: Any, protected: ProtectedRows) -> dict[str, Any]:
    """Follow Week-6 EDA's filtered, redacted word/bigram recipe, exporting totals."""
    display = exclude_eval_rows(frame, ("dev", "test"), protected=protected)
    result: dict[str, Any] = {"rows": len(display), "by_class": {}}
    for label, name in enumerate(LABELS):
        subset = display.loc[display["label"].eq(label)]
        texts = [
            redact_text(row.segmented_text, row.product_name)
            .replace("[ĐÃ CHE]", " ").replace("[SẢN PHẨM]", " ")
            for row in subset.itertuples()
        ]
        vectorizer = CountVectorizer(ngram_range=(1, 2), min_df=5, token_pattern=r"(?u)\b[^\W\d_][\w_]+\b")
        matrix = vectorizer.fit_transform(texts)
        terms = vectorizer.get_feature_names_out()
        totals = np.asarray(matrix.sum(axis=0)).ravel()
        supports = np.asarray((matrix > 0).sum(axis=0)).ravel()
        eligible = [i for i, term in enumerate(terms) if not re.search(r"\d|@|http|www|đã che|sản phẩm", term)]
        top = sorted(eligible, key=lambda i: (-totals[i], terms[i]))[:10]
        result["by_class"][name] = {
            "rows": len(subset),
            "terms": [{"term": str(terms[i]), "occurrences": int(totals[i]), "document_count": int(supports[i])}
                      for i in top],
        }
    return result


def build_report_statistics(data_dir: Path, output: Path, config_path: Path) -> dict[str, Any]:
    """Verify sources, use existing Train loaders/cache, and write a new aggregate file."""
    if output.exists():
        raise FileExistsError("Preserve the earlier report statistics; select a new output path.")
    expected = {
        "version": "data_report_v1", "evidence_date": "2026-11-13", "population": "Train only",
        "variance_ddof": 0, "quantile_method": "linear", "outlier_iqr_multiplier": 1.5,
        "ngram_min_df": 5, "ngram_top_k": 10,
        "protected_subsets": ["eval_dev", "eval_test", "anchor"],
    }
    if yaml.safe_load(config_path.read_text(encoding="utf-8")) != expected:
        raise ValueError("Report configuration does not match the registered descriptive method.")
    # prepared_train verifies every source hash before parsing and only loads Train labels.
    frame = prepared_train(data_dir)
    comments = load_visd4sa(data_dir / "raw/UIT-ViSD4SA", "train")
    cache = CachedSegmenter(data_dir / "interim/segmented_v2.parquet")
    lengths = pd.DataFrame({
        "review_raw_chars": frame.review_text.map(len),
        "review_raw_whitespace_units": frame.review_text.map(lambda t: len(t.split())),
        "description_raw_chars": frame.product_description.map(len),
        "description_raw_whitespace_units": frame.product_description.map(lambda t: len(t.split())),
        "review_v2_chars": frame.light_text.map(len),
        "review_segmented_units": frame.segmented_text.map(lambda t: len(t.split())),
        "description_segmented_units": [len(cache.segment(r, "description").split()) for r in frame.row_id],
    })
    uit_texts = [c.text for c in comments]
    uit_lengths = {
        "review_raw_chars": list(map(len, uit_texts)),
        "review_raw_whitespace_units": [len(t.split()) for t in uit_texts],
        "review_segmented_units": [len(cache.segment(f"uit:train:{i}").split()) for i in range(len(comments))],
        "pairs_per_comment": [len(c.pairs) for c in comments],
        "valid_span_chars": [s.end - s.start for c in comments for s in c.spans if s.valid],
    }
    metadata: dict[str, Any] = {}
    for column in ("rating", "num_sold", "num_review"):
        values = pd.to_numeric(frame[column], errors="coerce")
        valid = values.notna() & np.isfinite(values) & values.ge(0) & values.eq(np.floor(values))
        if column == "rating":
            valid &= values.between(1, 5)
        metadata[column] = {"invalid": int((~valid).sum()), "statistics": describe(values[valid])}
    numeric = lengths[["review_raw_chars", "review_raw_whitespace_units",
                       "description_raw_chars", "description_raw_whitespace_units"]].copy()
    log_lengths = np.log1p(numeric.to_numpy(dtype=float))
    vif = np.diag(np.linalg.inv(np.corrcoef(log_lengths, rowvar=False)))
    numeric["copy_containment_v2"] = frame.copy_containment
    features = transform_handcrafted(frame)
    style = {name: describe(features[:, i]) for i, name in enumerate(FEATURE_NAMES)}
    style_present = {name: int((features[:, FEATURE_NAMES.index(name)] > 0).sum())
                     for name in ("emoji", "url", "phone", "exclamations", "questions")}
    tables: dict[str, Any] = {}
    associations: dict[str, float] = {}
    for column in ("platform", "product_category"):
        table = pd.crosstab(frame[column], frame.label).reindex(columns=range(4), fill_value=0)
        tables[column] = {str(k): [int(n) for n in row] for k, row in zip(table.index, table.values, strict=True)}
        associations[column] = cramers_v(table.values)
    train_keys = frame.review_text.map(lambda t: " ".join(unicodedata.normalize("NFC", t).split()))
    conflict = frame.groupby(train_keys).label.nunique()
    histograms: dict[str, Any] = {}
    for column in ("review_raw_chars", "description_raw_chars"):
        edges = np.linspace(0, float(lengths[column].max()), 31)
        histograms[column] = {
            "edges": edges.tolist(),
            "by_class": {LABELS[i]: np.histogram(lengths.loc[frame.label.eq(i), column], bins=edges)[0].tolist()
                         for i in range(4)},
        }
    # Reproduce the historical raw-text definition exactly; NFC changes many descriptions.
    def legacy_copy(review: str, description: str) -> float:
        def grams(text: str) -> set[str]:
            text = re.sub(r"\s+", " ", text.lower())
            return {text[j:j + 5] for j in range(max(0, len(text) - 4))}
        source = grams(review)
        return len(source & grams(description)) / len(source) if source else 0.0

    copy_views: dict[str, Any] = {}
    for view, transform in (("legacy_raw", lambda t: t), ("nfc_raw", lambda t: unicodedata.normalize("NFC", t))):
        values = pd.Series([legacy_copy(transform(r), transform(d)) for r, d in
                            zip(frame.review_text, frame.product_description, strict=True)])
        copy_views[view] = {
            LABELS[i]: {"mean": float(values[frame.label.eq(i)].mean()),
                        "share_gt_0_8": float(values[frame.label.eq(i)].gt(0.8).mean())}
            for i in range(4)
        }
    source_paths = [
        "src/reviewtrust/data/report_stats.py", "src/reviewtrust/data/eda.py",
        "src/reviewtrust/data/vispam.py", "src/reviewtrust/data/visd4sa.py",
        "src/reviewtrust/data/eval_sets.py", "src/reviewtrust/data/groups.py",
        "src/reviewtrust/data/fingerprints.py", "src/reviewtrust/training/classical.py",
        "src/reviewtrust/features/handcrafted.py", "src/reviewtrust/text/normalize.py",
        "src/reviewtrust/text/segment.py", "src/reviewtrust/text/copy_signal.py",
        "configs/text/segmenter.yaml", "configs/text/tone_v1.yaml", str(config_path),
    ]
    document = {
        "method": expected, "held_out_labels_loaded": False, "model_fits": 0,
        "corpus_hashes": {**ARCHIVES, **FILES, **{f"uit:{k}": v for k, v in UIT_FILES.items()}},
        "source_sha256": {p.replace("\\", "/"): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in source_paths},
        "cache_sha256": hashlib.sha256((data_dir / "interim/segmented_v2.parquet").read_bytes()).hexdigest(),
        "versions": {p: importlib.metadata.version(p) for p in ("numpy", "pandas", "scipy", "scikit-learn", "pyarrow", "regex")},
        "vispam": {
            "rows": len(frame), "source_columns": 17, "raw_columns": 11,
            "class_counts": {LABELS[i]: int(frame.label.eq(i).sum()) for i in range(4)},
            "required_empty": {c: int(frame[c].map(lambda t: not t.strip()).sum()) for c in
                               ("review_text", "product_description", "product_category", "product_name")},
            "lengths": {column: describe(lengths[column]) for column in lengths},
            "metadata": metadata, "quality": text_quality(frame.review_text.tolist()),
            "description_quality_row_weighted": text_quality(frame.product_description.tolist()),
            "duplicate_conflicting_label_groups": int(conflict.gt(1).sum()),
            "length_histograms": histograms,
            "reviews_per_product_frequency": {str(k): int(v) for k, v in
                                               frame.groupby("product_key").size().value_counts().sort_index().items()},
            "copy_views": copy_views,
            "products": int(frame.product_key.nunique()), "groups": int(frame.product_group.nunique()),
            "reviews_per_product": describe(frame.groupby("product_key").size()),
            "platform_category_class_counts": tables, "cramers_v": associations,
            "spearman": numeric.corr(method="spearman").to_dict(),
            "vif_log1p_four_raw_lengths": dict(zip(lengths.columns[:4], map(float, vif), strict=True)),
            "style": style, "style_present": style_present,
            "rating_counts": {str(k): int(v) for k, v in frame.rating.value_counts().sort_index().items()},
            "copy_v2_by_class": {LABELS[i]: describe(frame.loc[frame.label.eq(i), "copy_containment"]) for i in range(4)},
            "ngrams": safe_ngrams(frame, ProtectedRows.from_manifests(data_dir)),
        },
        "uit": {
            "rows": len(comments), "source_fields": 2,
            "lengths": {k: describe(v) for k, v in uit_lengths.items()},
            "quality": text_quality(uit_texts),
            "spans": sum(len(c.spans) for c in comments),
            "invalid_spans": sum(c.invalid_spans for c in comments),
            "empty_pair_sets": sum(not c.pairs for c in comments),
            "pair_assignments": sum(len(c.pairs) for c in comments),
            "pairs": dict(sorted(Counter(p for c in comments for p in c.pairs).items())),
        },
    }
    write_once(output, json_bytes(document))
    return document
