"""Aggregate validated A05/A06 annotations aligned to their original tasks."""

from collections.abc import Sequence
from typing import Any

from reviewtrust.constants import LABELS, PRODUCT_TYPES
from reviewtrust.data.annotation_io import AnnotationItem
from reviewtrust.data.annotations import MATCH_LABELS, validate_annotation
from reviewtrust.data.errors import SchemaError
from reviewtrust.evaluation.agreement import agreement_statistics

_KEY = {"aspect": "row_id", "type": "product_index", "match": "item_id", "spam": "item_id"}


def _align(
    task: str, items: Sequence[AnnotationItem], records: Sequence[dict[str, Any]], annotator: str,
) -> list[dict[str, Any]]:
    field = _KEY[task]
    indexed = {}
    for record in records:
        key = record.get(field)
        if record.get("annotator") != annotator or type(key) is not (str if task == "aspect" else int):
            raise SchemaError("Wrong annotator or invalid annotation key.")
        if key in indexed:
            raise SchemaError("Duplicate annotation key.")
        indexed[key] = record
    aligned = []
    for index, item in enumerate(items, 1):
        key = index if field == "item_id" else item.identity.get(field)
        if key not in indexed:
            raise SchemaError("Annotation coverage differs from the original tasks.")
        record = indexed.pop(key)
        validate_annotation(record, item.text, task)
        if task == "match" and any(record[key] != item.identity.get(key) for key in ("row_id", "pairing")):
            raise SchemaError("Match annotation does not belong to its original task.")
        aligned.append(record)
    if indexed:
        raise SchemaError("Annotation coverage differs from the original tasks.")
    return aligned


def _categorical(
    pairs: Sequence[tuple[dict[str, Any], dict[str, Any]]], field: str, labels: Sequence[str | int],
) -> dict[str, Any]:
    index = {label: position for position, label in enumerate(labels)}
    matrix = [[0 for _ in labels] for _ in labels]
    for left, right in pairs:
        matrix[index[left[field]]][index[right[field]]] += 1
    size = len(pairs)
    matches = sum(matrix[i][i] for i in range(len(labels)))
    sv1, sv2 = [sum(row) for row in matrix], [sum(col) for col in zip(*matrix, strict=True)]
    expected = sum(a * b for a, b in zip(sv1, sv2, strict=True))
    denominator = size * size - expected
    return {
        "support": size, "labels": list(labels), "confusion": matrix,
        "sv1_support": sv1, "sv2_support": sv2,
        "observed_agreement": matches / size if size else None,
        "kappa": (size * matches - expected) / denominator if denominator else None,
    }


def annotation_agreement(
    task: str, items: Sequence[AnnotationItem], sv1: Sequence[dict[str, Any]], sv2: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Return aggregate metrics after both sets of annotations are locked and validated."""
    if task not in _KEY or not items:
        raise SchemaError("Agreement needs a known task and its original sample.")
    left, right = _align(task, items, sv1, "SV1"), _align(task, items, sv2, "SV2")
    aligned = list(zip(left, right, strict=True))
    if task == "aspect":
        spans = [
            [{pair["pair"]: {tuple(span) for span in pair["spans"]} for pair in row["pairs"]} for row in records]
            for records in (left, right)
        ]
        sets = [[set(row) for row in rows] for rows in spans]
        return {
            **agreement_statistics(*sets), "support": len(items),
            "exact_pair_set": sum(a == b for a, b in zip(*sets, strict=True)) / len(items),
            "exact_pair_set_and_spans": sum(a == b for a, b in zip(*spans, strict=True)) / len(items),
        }
    if task == "type":
        return _categorical(aligned, "type", PRODUCT_TYPES)
    if task == "match":
        return {
            "overall": _categorical(aligned, "match", MATCH_LABELS),
            **{key: _categorical([pair for pair in aligned if pair[0]["pairing"] == pairing], "match", MATCH_LABELS)
               for key, pairing in (("natural", "own"), ("swap", "swap"))},
        }

    groups: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {"live": [], "anchor": []}
    for item, pair in zip(items, aligned, strict=True):
        if item.identity.get("source") in ("LIVE_FACTS.json", "LIVE_V3_FACTS.json"):
            groups["live"].append(pair)
        elif "source" not in item.identity and isinstance(item.identity.get("row_id"), str):
            groups["anchor"].append(pair)
        else:
            raise SchemaError("Spam task source is missing or invalid.")
    return {
        key: {**_categorical(pairs, "spam_label", range(len(LABELS))), "label_names": list(LABELS)}
        for key, pairs in groups.items()
    }
