"""Annotation records of the guideline (docs/annotation/HUONG_DAN_GAN_NHAN.md §8, §11): validation, offsets,
agreement.

Offsets are Unicode code points on the raw review text, ``end`` exclusive. Browsers (Label Studio) count
UTF-16 code units, so an emoji outside the Basic Multilingual Plane takes two units; :func:`label_studio_span`
converts and then checks that the selected string is exactly ``text[start:end]``; a mismatch is an error,
never silently repaired.

Agreement follows DATA_SPEC §14.3 item 5: Cohen's κ per aspect on aspect presence, κ per ``ASPECT#POLARITY``
pair where both annotators have enough positives, and the exact-match rate of polarity sets where both marked
the aspect. κ is reported with its support; when it is undefined (one annotator constant) it is ``None`` with
the reason. Agreement describes label reliability: it is not an upper bound on any model's F1.
"""

from __future__ import annotations

import math
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from reviewtrust.constants import ASPECTS, GUIDELINE_VERSION, LABELS, MATCH_LABELS, PAIRS, PRODUCT_TYPES
from reviewtrust.data.errors import AnnotationError

MIN_POSITIVES_FOR_PAIR_KAPPA = 5
EDGE_CHARS = frozenset(" \t\n.,;:!?…-–—\"'()[]")


# ----------------------------------------------------------------------------------------------- offsets
def utf16_to_codepoint(text: str, offset: int) -> int:
    """Code-point index of a UTF-16 offset; raises if the offset splits a surrogate pair or is out of
    range."""
    units = 0
    for i, ch in enumerate(text):
        if units == offset:
            return i
        units += 2 if ord(ch) > 0xFFFF else 1
        if units > offset:
            raise AnnotationError(f"UTF-16 offset {offset} falls inside a surrogate pair")
    if units == offset:
        return len(text)
    raise AnnotationError(f"UTF-16 offset {offset} beyond the text ({units} units)")


def codepoint_to_utf16(text: str, index: int) -> int:
    """UTF-16 offset of a code-point index."""
    if not 0 <= index <= len(text):
        raise AnnotationError(f"code-point index {index} outside the text")
    return sum(2 if ord(ch) > 0xFFFF else 1 for ch in text[:index])


def label_studio_span(text: str, start_utf16: int, end_utf16: int, selected: str) -> tuple[int, int]:
    """Convert a Label Studio span to code points and check it reproduces the selected string exactly."""
    start, end = utf16_to_codepoint(text, start_utf16), utf16_to_codepoint(text, end_utf16)
    if not 0 <= start < end <= len(text):
        raise AnnotationError(f"empty or reversed span [{start}, {end})")
    if text[start:end] != selected:
        raise AnnotationError(
            "span offsets do not reproduce the selected text (normalization or offset mismatch)"
        )
    return start, end


# ----------------------------------------------------------------------------------------------- records
def _require(record: Mapping[str, Any], keys: set[str], kind: str) -> None:
    missing, extra = keys - set(record), set(record) - keys
    if missing or extra:
        raise AnnotationError(f"{kind} record: missing {sorted(missing)}, unknown {sorted(extra)}")


def _common(record: Mapping[str, Any], kind: str, version: str) -> None:
    if not isinstance(record["annotator"], str) or not record["annotator"]:
        raise AnnotationError(f"{kind} record: annotator must be a non-empty string")
    if record["guideline_version"] != version:
        raise AnnotationError(
            f"{kind} record: guideline_version {record['guideline_version']!r} != {version!r}"
        )
    if not isinstance(record["note"], str):
        raise AnnotationError(f"{kind} record: note must be a string")


@dataclass(frozen=True)
class AspectRecord:
    """One review of the aspect pass: its pairs and their code-point spans."""

    row_id: str
    annotator: str
    pairs: Mapping[str, tuple[tuple[int, int], ...]]
    warnings: tuple[str, ...]

    @property
    def pair_set(self) -> frozenset[str]:
        return frozenset(self.pairs)

    @property
    def aspects(self) -> frozenset[str]:
        return frozenset(p.split("#")[0] for p in self.pairs)


def validate_aspect_record(
    record: Mapping[str, Any], text: str, version: str = GUIDELINE_VERSION
) -> AspectRecord:
    """Validate an aspect-pass record against the raw review text; return it with style warnings (§5)."""
    _require(record, {"row_id", "annotator", "guideline_version", "pairs", "note"}, "aspect")
    _common(record, "aspect", version)
    if unicodedata.normalize("NFC", text) != text and any(unicodedata.combining(c) for c in text):
        warnings = ["text is not NFC: offsets refer to the raw (decomposed) text"]
    else:
        warnings = []
    pairs: dict[str, tuple[tuple[int, int], ...]] = {}
    for item in record["pairs"]:
        pair, spans = item.get("pair"), item.get("spans")
        if pair not in PAIRS:
            raise AnnotationError(f"{record['row_id']}: unknown pair {pair!r}")
        if pair in pairs:
            raise AnnotationError(f"{record['row_id']}: pair {pair} listed twice")
        if not spans:
            raise AnnotationError(f"{record['row_id']}: pair {pair} has no span")
        checked = []
        for span in spans:
            start, end = int(span[0]), int(span[1])
            if not 0 <= start < end <= len(text):
                raise AnnotationError(
                    f"{record['row_id']}: span [{start}, {end}) outside a text of {len(text)} chars"
                )
            if text[start] in EDGE_CHARS or text[end - 1] in EDGE_CHARS:
                warnings.append(f"{pair}: span starts or ends with punctuation or space (guideline §5)")
            checked.append((start, end))
        pairs[pair] = tuple(checked)
    return AspectRecord(str(record["row_id"]), str(record["annotator"]), pairs, tuple(warnings))


def validate_match_record(record: Mapping[str, Any], version: str = GUIDELINE_VERSION) -> dict[str, Any]:
    """Validate a match-pass record (guideline §8, §10)."""
    _require(
        record, {"item_id", "row_id", "pairing", "annotator", "guideline_version", "match", "note"}, "match"
    )
    _common(record, "match", version)
    if record["pairing"] not in ("own", "swap"):
        raise AnnotationError("match record: pairing must be own or swap")
    if record["match"] not in MATCH_LABELS:
        raise AnnotationError(f"match record: match must be one of {MATCH_LABELS}")
    return dict(record)


def validate_product_type_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a product-type record ``{"product_index", "type"}`` (guideline §8, §10)."""
    _require(record, {"product_index", "type"}, "product type")
    if not isinstance(record["product_index"], int) or not 0 <= record["product_index"] < 40:
        raise AnnotationError("product type record: product_index must be 0-39")
    if record["type"] not in PRODUCT_TYPES:
        raise AnnotationError(f"product type record: unknown type {record['type']!r}")
    return dict(record)


def validate_spam_record(record: Mapping[str, Any], version: str = GUIDELINE_VERSION) -> dict[str, Any]:
    """Validate a VietTrust-Live / Anchor spam-pass record (guideline §11)."""
    _require(record, {"item_id", "annotator", "guideline_version", "spam_label", "note"}, "spam")
    _common(record, "spam", version)
    if record["spam_label"] not in LABELS:
        raise AnnotationError(f"spam record: spam_label must be one of {LABELS}")
    return dict(record)


# ----------------------------------------------------------------------------------------------- agreement
def cohen_kappa(a: Sequence[object], b: Sequence[object]) -> float | None:
    """Cohen's κ for two nominal label sequences; ``None`` when chance agreement is 1 (κ undefined)."""
    if len(a) != len(b) or not a:
        raise ValueError("kappa needs two non-empty sequences of equal length")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    cats = set(a) | set(b)
    expected = sum((sum(x == c for x in a) / n) * (sum(y == c for y in b) / n) for c in cats)
    if math.isclose(expected, 1.0):
        return None
    return (observed - expected) / (1 - expected)


def aspect_agreement(
    first: Mapping[str, AspectRecord],
    second: Mapping[str, AspectRecord],
    min_positives: int = MIN_POSITIVES_FOR_PAIR_KAPPA,
) -> dict[str, Any]:
    """Agreement of two annotators on the same reviews (keys = row IDs), before adjudication."""
    ids = sorted(set(first) & set(second))
    if set(first) != set(second):
        raise AnnotationError("both annotators must label the same items")
    out: dict[str, Any] = {"items": len(ids), "aspect_presence": {}, "pairs": {}}
    for aspect in ASPECTS:
        x = [aspect in first[i].aspects for i in ids]
        y = [aspect in second[i].aspects for i in ids]
        both = [i for i in ids if aspect in first[i].aspects and aspect in second[i].aspects]
        pol_a = [{p for p in first[i].pair_set if p.startswith(aspect + "#")} for i in both]
        pol_b = [{p for p in second[i].pair_set if p.startswith(aspect + "#")} for i in both]
        out["aspect_presence"][aspect] = {
            "kappa": cohen_kappa(x, y),
            "positives": [sum(x), sum(y)],
            "both_marked": len(both),
            "polarity_set_exact_match": (
                sum(p == q for p, q in zip(pol_a, pol_b, strict=True)) / len(both) if both else None
            ),
        }
    for pair in PAIRS:
        x = [pair in first[i].pair_set for i in ids]
        y = [pair in second[i].pair_set for i in ids]
        enough = min(sum(x), sum(y)) >= min_positives
        out["pairs"][pair] = {
            "positives": [sum(x), sum(y)],
            "kappa": cohen_kappa(x, y) if enough else None,
            "reason": None if enough else f"fewer than {min_positives} positives",
        }
    return out


def pair_micro_f1(
    gold: Mapping[str, Iterable[str]], pred: Mapping[str, Iterable[str]]
) -> dict[str, float | int]:
    """Pair micro-F1 over the 30 labels of predicted pair sets against gold sets (same item keys)."""
    if set(gold) != set(pred):
        raise AnnotationError("gold and prediction must cover the same items")
    tp = fp = fn = 0
    for key in gold:
        g, p = set(gold[key]), set(pred[key])
        tp, fp, fn = tp + len(g & p), fp + len(p - g), fn + len(g - p)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "items": len(gold),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }
