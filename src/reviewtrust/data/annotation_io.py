"""Label Studio import/export for the four annotation passes (IMPLEMENTATION_PLAN A02; guideline §7-§11).

Blindness by construction (guideline §1, DATA_SPEC §14.3, §15.3, §16.3):

* a task shows only ``item_id``, the review text, a product name and a category; never a row ID, spam label,
  prediction, pairing (own/swap), corpus/Live origin or the other annotator's answer;
* match items mix natural and swap pairs, spam items mix VietTrust-Live and VietTrust-Anchor, both shuffled
  with a fixed seed; the item → source map is a separate private file used only when results are computed;
* in the spam pass every item shows the same category string and every text gets the same redaction, so the
  presentation does not reveal which items are corpus rows.

Imported records follow the guideline §8/§11 formats and never contain review text.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from reviewtrust.constants import EVAL_CATEGORY, GUIDELINE_VERSION, LABELS, MATCH_LABELS, PAIRS, PRODUCT_TYPES
from reviewtrust.data.annotations import (
    label_studio_span,
    validate_aspect_record,
    validate_match_record,
    validate_product_type_record,
    validate_spam_record,
)
from reviewtrust.data.errors import AnnotationError
from reviewtrust.data.tiki import redact

CALIBRATION_SEED, CALIBRATION_SIZE = 2026, 50
MATCH_SHUFFLE_SEED, SPAM_SHUFFLE_SEED = 2029, 2030


@dataclass(frozen=True)
class Item:
    """One item to annotate: the private source key and what the tool may show."""

    source: Mapping[str, Any]
    text: str
    product_name: str
    category: str


def calibration_indices(n_train: int, k: int = CALIBRATION_SIZE, seed: int = CALIBRATION_SEED) -> list[int]:
    """Indices of the UIT-ViSD4SA Train comments of the calibration round (guideline §7), in draw order."""
    return [int(i) for i in np.random.default_rng(seed).choice(n_train, size=k, replace=False)]


def shuffled(items: Sequence[Item], seed: int) -> list[Item]:
    """Items in a fixed random order."""
    order = np.random.default_rng(seed).permutation(len(items))
    return [items[int(i)] for i in order]


def to_tasks(items: Sequence[Item]) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Label Studio tasks (shown data only) and the private ``item_id`` → source map."""
    tasks, key = [], {}
    for n, item in enumerate(items, start=1):
        item_id = f"item-{n:04d}"
        tasks.append(
            {
                "data": {
                    "item_id": item_id,
                    "text": item.text,
                    "product_name": item.product_name,
                    "category": item.category,
                }
            }
        )
        key[item_id] = dict(item.source)
    return tasks, key


def spam_pass_items(live: Sequence[Item], anchor: Sequence[Item]) -> list[Item]:
    """Mixed Live + Anchor items with identical presentation (same category, same redaction)."""
    same = [Item(i.source, redact(i.text)[0], i.product_name, EVAL_CATEGORY) for i in [*live, *anchor]]
    return shuffled(same, SPAM_SHUFFLE_SEED)


def label_config(task: str) -> str:
    """Label Studio labelling interface for ``aspect``, ``match``, ``type`` or ``spam``."""
    header = '<Header value="$product_name · $category"/>'
    note = (
        '<TextArea name="note" toName="review" rows="2" maxSubmissions="1" '
        'placeholder="Ghi chú (không chép review)"/>'
    )
    if task == "aspect":
        labels = "".join(f'<Label value="{p}"/>' for p in PAIRS)
        return (
            f'<View>{header}<Labels name="pair" toName="review" showInline="true">{labels}</Labels>'
            f'<Text name="review" value="$text" granularity="symbol"/>{note}</View>'
        )
    choices = {"match": MATCH_LABELS, "type": PRODUCT_TYPES, "spam": LABELS}.get(task)
    if choices is None:
        raise ValueError(f"unknown task {task!r}")
    options = "".join(f'<Choice value="{c}"/>' for c in choices)
    return (
        f'<View>{header}<Text name="review" value="$text"/>'
        f'<Choices name="label" toName="review" choice="single" required="true">{options}</Choices>'
        f"{note}</View>"
    )


def _results(task: Mapping[str, Any]) -> list[dict[str, Any]]:
    annotations = [a for a in task.get("annotations") or [] if not a.get("was_cancelled")]
    if len(annotations) != 1:
        raise AnnotationError(
            f"{task['data']['item_id']}: expected exactly one annotation, got {len(annotations)}"
        )
    results: list[dict[str, Any]] = annotations[0].get("result") or []
    return results


def _note(results: list[dict[str, Any]]) -> str:
    texts = [t for r in results if r.get("type") == "textarea" for t in r["value"].get("text", [])]
    return " ".join(texts)


def _choice(results: list[dict[str, Any]], item_id: str) -> str:
    picked = [c for r in results if r.get("type") == "choices" for c in r["value"].get("choices", [])]
    if len(picked) != 1:
        raise AnnotationError(f"{item_id}: expected one choice, got {len(picked)}")
    return str(picked[0])


def import_aspect(
    export: Sequence[Mapping[str, Any]],
    key: Mapping[str, Mapping[str, Any]],
    texts: Mapping[str, str],
    annotator: str,
) -> list[dict[str, Any]]:
    """Guideline §8 aspect records from a Label Studio export; ``texts`` maps row IDs to raw review texts."""
    out = []
    for task in export:
        item_id = task["data"]["item_id"]
        row_id = str(key[item_id]["row_id"])
        text = texts[row_id]
        if task["data"]["text"] != text:
            raise AnnotationError(f"{item_id}: the tool text differs from the source text")
        results = _results(task)
        spans: dict[str, list[list[int]]] = {}
        for r in results:
            if r.get("type") != "labels":
                continue
            v = r["value"]
            start, end = label_studio_span(text, int(v["start"]), int(v["end"]), str(v["text"]))
            for label in v["labels"]:
                spans.setdefault(str(label), []).append([start, end])
        record = {
            "row_id": row_id,
            "annotator": annotator,
            "guideline_version": GUIDELINE_VERSION,
            "pairs": [{"pair": p, "spans": sorted(s)} for p, s in sorted(spans.items())],
            "note": _note(results),
        }
        validate_aspect_record(record, text)
        out.append(record)
    return out


def import_match(
    export: Sequence[Mapping[str, Any]], key: Mapping[str, Mapping[str, Any]], annotator: str
) -> list[dict[str, Any]]:
    """Guideline §8 match records; ``pairing`` comes from the private key, not from the tool."""
    out = []
    for task in export:
        item_id = task["data"]["item_id"]
        results = _results(task)
        record = {
            "item_id": item_id,
            "row_id": key[item_id]["row_id"],
            "pairing": key[item_id]["pairing"],
            "annotator": annotator,
            "guideline_version": GUIDELINE_VERSION,
            "match": _choice(results, item_id),
            "note": _note(results),
        }
        out.append(validate_match_record(record))
    return out


def import_type(
    export: Sequence[Mapping[str, Any]], key: Mapping[str, Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Guideline §8 product-type records ``{"product_index", "type"}``."""
    out = []
    for task in export:
        item_id = task["data"]["item_id"]
        record = {
            "product_index": int(key[item_id]["product_index"]),
            "type": _choice(_results(task), item_id),
        }
        out.append(validate_product_type_record(record))
    return out


def import_spam(export: Sequence[Mapping[str, Any]], annotator: str) -> list[dict[str, Any]]:
    """Guideline §11 spam records keyed by ``item_id`` only (the Live/Anchor map stays private)."""
    out = []
    for task in export:
        item_id = task["data"]["item_id"]
        results = _results(task)
        record = {
            "item_id": item_id,
            "annotator": annotator,
            "guideline_version": GUIDELINE_VERSION,
            "spam_label": _choice(results, item_id),
            "note": _note(results),
        }
        out.append(validate_spam_record(record))
    return out


def annotation_seconds(export: Sequence[Mapping[str, Any]]) -> dict[str, float | int]:
    """Measured time per item from Label Studio's ``lead_time`` (seconds); used to plan annotation effort."""
    times = sorted(
        float(a["lead_time"])
        for t in export
        for a in t.get("annotations") or []
        if not a.get("was_cancelled") and a.get("lead_time") is not None
    )
    if not times:
        return {"items_timed": 0}
    return {
        "items_timed": len(times),
        "median": times[len(times) // 2],
        "p90": times[min(len(times) - 1, int(0.9 * len(times)))],
        "total_hours": round(sum(times) / 3600, 2),
    }
