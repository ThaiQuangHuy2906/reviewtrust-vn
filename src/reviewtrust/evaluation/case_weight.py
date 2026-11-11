"""Registered descriptive slices and case contrasts for the D-81 Train study."""

from typing import Any

import numpy as np
import regex  # type: ignore[import-untyped]

from reviewtrust.training.case_position import PAIRS, VIEWS
from reviewtrust.training.cv import score_predictions
from reviewtrust.training.lowercase import case_stability


def stability(left: Any, right: Any, changed: Any) -> dict[str, Any]:
    """Include both all-row and changed-raw probability-distance denominators."""
    result = case_stability(left, right, changed)
    delta = np.max(np.abs(left - right), axis=1)
    selected = delta[np.asarray(changed, dtype=bool)]
    result["changed_raw_p95_linf"] = float(np.quantile(selected, 0.95)) if len(selected) else None
    result["changed_raw_max_linf"] = float(selected.max()) if len(selected) else None
    return result


def reliability(y: Any, p: Any) -> dict[str, Any]:
    """Return fixed ECE15 bins with null values for empty bins, without calibration."""
    outputs = {}
    for name, confidence, observed in (
        ("top", p.max(axis=1), p.argmax(axis=1) == y),
        ("q", 1 - p[:, 0], y != 0),
    ):
        bins = np.minimum(np.searchsorted(np.arange(16) / 15, confidence, side="right") - 1, 14)
        outputs[name] = [
            {"lower": i / 15, "upper": (i + 1) / 15, "count": int((bins == i).sum()),
             "confidence_mean": float(confidence[bins == i].mean()) if (bins == i).any() else None,
             "observed_rate": float(observed[bins == i].mean()) if (bins == i).any() else None}
            for i in range(15)
        ]
    return outputs


def error_rates(y: Any, prediction: Any) -> dict[str, Any]:
    """Describe false spam alarms and both binary and subtype misses with explicit support."""
    result = {}
    for name, mask, error in (
        ("NO_to_spam", y == 0, prediction != 0),
        ("SPAM1_to_NO", y == 1, prediction == 0),
        ("SPAM2_to_NO", y == 2, prediction == 0),
        ("SPAM1_wrong_class", y == 1, prediction != 1),
        ("SPAM2_wrong_class", y == 2, prediction != 2),
    ):
        support = int(mask.sum())
        result[name] = {"count": int((mask & error).sum()), "support": support,
                        "rate": float(error[mask].mean()) if support else None}
    return result


def feature_diagnostics(model: Any, views: dict[str, Any]) -> tuple[dict[str, Any], Any]:
    """Compare fitted features and count original OOV occurrences in fitting vocabularies."""
    branches = model.named_steps["features"].named_steps["branches"].named_transformers_
    differences: dict[str, Any] = {}
    oov = np.zeros((len(views["original"]), 2))
    for column_index, (branch, column) in enumerate((("word", "segmented_text"), ("char", "light_text"))):
        vector = branches[branch]
        matrices = {v: vector.transform(views[v][column]) for v in VIEWS}
        for i, j in PAIRS:
            key = f"{VIEWS[i]}_vs_{VIEWS[j]}"
            delta = (matrices[VIEWS[i]] - matrices[VIEWS[j]]).tocsr()
            delta.eliminate_zeros()
            differences.setdefault(key, {})[branch] = {
                "different_rows": int(np.count_nonzero(np.diff(delta.indptr))),
                "max_abs": float(np.abs(delta.data).max()) if delta.nnz else 0.0,
            }
        analyzer = vector.build_analyzer()
        for row, text in enumerate(views["original"][column]):
            tokens = analyzer(text)
            oov[row, column_index] = sum(t not in vector.vocabulary_ for t in tokens) / len(tokens) if tokens else 0.0
    return differences, oov


def slice_masks(frame: Any, oov: Any) -> dict[str, Any]:
    """Use pre-registered bins; these columns are analysis metadata, never model features."""
    lengths = np.asarray([len(text.split()) for text in frame.segmented_text])
    values = []
    for text in frame.review_text:
        cased = [c for c in text if c.lower() != c.upper()]
        values.append(sum(c.isupper() for c in cased) / len(cased) if cased else 0.0)
    ratios = np.asarray(values)
    masks = {
        "length:le_5": lengths <= 5, "length:6_20": (lengths > 5) & (lengths <= 20),
        "length:21_50": (lengths > 20) & (lengths <= 50), "length:gt_50": lengths > 50,
        "uppercase:zero": ratios == 0, "uppercase:0_0.5": (ratios > 0) & (ratios <= 0.5),
        "uppercase:gt_0.5": ratios > 0.5,
    }
    for name, pattern in (("symbols", r"[\p{P}\p{S}]"), ("emoji", r"\p{Extended_Pictographic}")):
        present = np.asarray([bool(regex.search(pattern, text)) for text in frame.review_text])
        masks[f"{name}:present"], masks[f"{name}:absent"] = present, ~present
    for index, name in enumerate(("word_oov", "char_oov")):
        ratio = oov[:, index]
        masks[f"{name}:zero"] = ratio == 0
        masks[f"{name}:0_0.25"] = (ratio > 0) & (ratio <= 0.25)
        masks[f"{name}:gt_0.25"] = ratio > 0.25
    return masks


def summarize(frame: Any, p: Any, oov: Any, raw: dict[str, list[str]]) -> dict[str, Any]:
    """Produce only aggregate quality, robustness and support-aware subgroup reports."""
    y = frame.label.to_numpy(dtype=np.int64)
    result: dict[str, Any] = {
        "original": score_predictions(y, p[:, 0].argmax(axis=1), p[:, 0]),
        "error_rates": error_rates(y, p[:, 0].argmax(axis=1)),
        "reliability": reliability(y, p[:, 0]), "calibration_applied": False,
        "perturbed_quality": {v: score_predictions(y, p[:, i].argmax(axis=1), p[:, i])
                              for i, v in enumerate(VIEWS) if i},
        "stability": {}, "slices": {},
    }
    for i, j in PAIRS:
        changed = np.asarray([a != b for a, b in zip(raw[VIEWS[i]], raw[VIEWS[j]], strict=True)])
        result["stability"][f"{VIEWS[i]}_vs_{VIEWS[j]}"] = stability(p[:, i], p[:, j], changed)
    for name, mask in slice_masks(frame, oov).items():
        rows = int(mask.sum())
        supports = np.bincount(y[mask], minlength=4)
        result["slices"][name] = {
            "rows": rows, "class_support": supports.tolist(),
            "low_support": rows < 50 or bool(np.any(supports < 20)),
            "metrics": score_predictions(y[mask], p[mask, 0].argmax(axis=1), p[mask, 0]) if rows else None,
        }
    return result
