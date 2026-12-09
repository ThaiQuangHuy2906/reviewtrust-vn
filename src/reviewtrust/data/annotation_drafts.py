"""Convert private drafts into separate Label Studio prediction imports."""

from collections.abc import Sequence
from typing import Any

from reviewtrust.constants import LABELS, PAIRS, PRODUCT_TYPES
from reviewtrust.data.annotations import MATCH_LABELS, checked_span
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.manifests import canonical_sha256

_CHOICES = {"type": PRODUCT_TYPES, "match": MATCH_LABELS, "spam": LABELS}
_BLIND_FIELDS = {"item_id", "review", "product_name", "category"}


def _find_span(review: str, evidence: dict[str, Any]) -> tuple[int, int]:
    text = evidence.get("text")
    if set(evidence) - {"text", "occurrence"} or not isinstance(text, str) or not text:
        raise SchemaError("Invalid evidence excerpt.")
    occurrence = evidence.get("occurrence")
    if "occurrence" in evidence and (type(occurrence) is not int or occurrence < 1):
        raise SchemaError("Evidence occurrence must be a positive integer.")
    start = review.find(text)
    if occurrence is None:
        if start < 0 or review.find(text, start + 1) >= 0:
            raise SchemaError("Evidence must occur exactly once or specify its occurrence.")
    else:
        for _ in range(occurrence - 1):
            if start < 0:
                break
            start = review.find(text, start + 1)
    return checked_span(review, start, start + len(text), text, offset_unit="codepoint")


def _aspect_results(review: str, pairs: Any) -> list[dict[str, Any]]:
    if not isinstance(pairs, list):
        raise SchemaError("An aspect draft needs a pair list.")
    regions: dict[tuple[int, int], list[list[str]]] = {}
    seen = set()
    for pair in pairs:
        if not isinstance(pair, dict) or set(pair) != {"pair", "evidence"}:
            raise SchemaError("Invalid aspect pair draft.")
        tag, evidence = pair["pair"], pair["evidence"]
        if not isinstance(tag, str) or tag not in PAIRS or tag in seen:
            raise SchemaError("Unknown or duplicate pair.")
        if not isinstance(evidence, list) or not evidence or not all(isinstance(e, dict) for e in evidence):
            raise SchemaError("Each pair needs at least one evidence excerpt.")
        seen.add(tag)
        path = tag.split("#")
        for excerpt in evidence:
            positions = _find_span(review, excerpt)
            selection = regions.setdefault(positions, [])
            if path in selection:
                raise SchemaError("Duplicate evidence for one pair.")
            selection.append(path)
    results: list[dict[str, Any]] = []
    for index, ((start, end), paths) in enumerate(sorted(regions.items()), start=1):
        region = {"id": f"r{index}", "to_name": "text"}
        span = {"start": start, "end": end, "text": review[start:end]}
        results.extend((
            {**region, "from_name": "evidence", "type": "labels", "value": {**span, "labels": ["OPINION"]}},
            {**region, "from_name": "pairs", "type": "taxonomy", "value": {**span, "taxonomy": paths}},
        ))
    return results


def _draft_results(task: str, draft: dict[str, Any], review: str) -> list[dict[str, Any]]:
    if task == "aspect":
        if set(draft) != {"item_id", "pairs"}:
            raise SchemaError("Invalid aspect draft fields.")
        return _aspect_results(review, draft["pairs"])
    label = draft.get("label")
    if set(draft) != {"item_id", "label"} or not isinstance(label, str) or label not in _CHOICES[task]:
        raise SchemaError("Invalid choice draft.")
    value = str(LABELS.index(label)) if task == "spam" else label
    return [{"from_name": task, "to_name": "text", "type": "choices", "value": {"choices": [value]}}]


def prediction_tasks(
    tasks: list[dict[str, Any]], batches: Sequence[dict[str, Any]], *, task: str, model_version: str,
) -> list[dict[str, Any]]:
    """Validate binding and coverage, then emit predictions without human submissions."""
    if task not in ("aspect", *_CHOICES) or not model_version.strip() or not tasks:
        raise SchemaError("Invalid prediction import configuration.")
    by_id = {}
    for row in tasks:
        data = row.get("data") if isinstance(row, dict) else None
        if (
            not isinstance(data, dict) or set(row) != {"data"} or set(data) != _BLIND_FIELDS
            or not all(isinstance(data[key], str) for key in ("review", "product_name", "category"))
        ):
            raise SchemaError("Expected a blind task export.")
        item_id = data["item_id"]
        if type(item_id) is not int or item_id < 1 or item_id in by_id:
            raise SchemaError("Blind task IDs must be unique positive integers.")
        by_id[item_id] = data

    digest = canonical_sha256(tasks)
    predictions = {}
    for batch in batches:
        if (
            not isinstance(batch, dict) or set(batch) != {"tasks_sha256", "drafts"}
            or batch["tasks_sha256"] != digest or not isinstance(batch["drafts"], list)
        ):
            raise SchemaError("Batch does not match its blind task export.")
        for draft in batch["drafts"]:
            item_id = draft.get("item_id") if isinstance(draft, dict) else None
            if type(item_id) is not int or item_id not in by_id or item_id in predictions:
                raise SchemaError("Draft contains an unknown or duplicate task ID.")
            result = _draft_results(task, draft, by_id[item_id]["review"])
            predictions[item_id] = {"model_version": model_version, "result": result}
    if predictions.keys() != by_id.keys():
        raise SchemaError("Draft batches do not cover every task.")
    return [{"data": data, "predictions": [predictions[item_id]]} for item_id, data in by_id.items()]
