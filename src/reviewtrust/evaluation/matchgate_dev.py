"""Summarize MatchGate Dev results for the registered target groups."""

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from reviewtrust.aggregation.relevance import Match
from reviewtrust.data.adjudicated_dev import DevReview
from reviewtrust.data.annotations import validate_annotation
from reviewtrust.evaluation.endtoend import (
    MatchItem,
    matchgate_dev_mode,
    matchgate_metrics,
    target_type_metrics,
)


def evaluate_matchgate_dev(
    reviews: Mapping[str, DevReview],
    tasks: Sequence[tuple[str, int, bool]],
    match_bytes: bytes,
    type_bytes: bytes,
    detected_types: Mapping[int, str | None],
    predict: Callable[[DevReview, str | None], Match],
    *,
    policy: bool,
) -> dict[str, Any]:
    """Filter by target and limit type gold during the first-five review."""
    targets = range(5, 10) if policy else range(5)
    allowed_types = range(10) if policy else targets
    gold_types: dict[int, str] = {}
    for line in type_bytes.splitlines():
        info = json.loads(line)
        index = info["product_index"]
        if index in allowed_types:
            validate_annotation(info, "", "type")
            if info["annotator"] != "adjudicated" or index in gold_types:
                raise ValueError("Invalid adjudicated Dev product types.")
            gold_types[index] = info["type"]
    if set(gold_types) != set(allowed_types):
        raise ValueError("Adjudicated product types do not cover the allowed indices.")

    matches = [json.loads(line) for line in match_bytes.splitlines() if line.strip()]
    by_item = {row["item_id"]: row for row in matches}
    if len(by_item) != len(matches) or set(by_item) != set(range(1, len(tasks) + 1)):
        raise ValueError("Adjudicated match data does not cover the Dev tasks.")
    items = []
    for item_id, (row_id, target, is_swap) in enumerate(tasks, start=1):
        if target not in targets:
            continue
        annotation = by_item[item_id]
        review = reviews[row_id]
        validate_annotation(annotation, review.text, "match")
        if (
            annotation["annotator"] != "adjudicated" or annotation["row_id"] != row_id
            or annotation["pairing"] != ("swap" if is_swap else "own")
        ):
            raise ValueError("Adjudicated match data disagrees with the Dev pairing.")
        same_type = gold_types[target] == gold_types[review.product_index] if policy and is_swap else None
        items.append(MatchItem(annotation["match"], predict(review, detected_types[target]), is_swap, same_type))

    return {
        "type_metrics": target_type_metrics([gold_types[i] for i in targets], [detected_types[i] for i in targets]),
        "items": len(items),
        "detection": matchgate_metrics(items, include_type_breakdown=policy),
        "rule_counts": {
            "gold_match": sum(item.gold == "MATCH" for item in items),
            "gold_match_rejected": sum(item.gold == "MATCH" and item.match.status == "MISMATCH" for item in items),
            "swap_gold_mismatch": sum(item.swap and item.gold == "MISMATCH" for item in items),
            "swap_gold_mismatch_detected": sum(
                item.swap and item.gold == "MISMATCH" and item.match.status == "MISMATCH" for item in items
            ),
        },
        "candidate_mode": matchgate_dev_mode(items) if policy else None,
    }
