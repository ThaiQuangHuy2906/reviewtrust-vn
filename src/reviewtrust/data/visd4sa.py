"""Hash-verified aspect comments with invalid-offset labels preserved."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from reviewtrust.constants import PAIRS
from reviewtrust.data import fingerprints
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.partitions import SPLITS, require_label_access


@dataclass(frozen=True)
class Span:
    """One original annotation; invalid offsets remain explicit."""

    start: int
    end: int
    tag: str
    valid: bool


@dataclass(frozen=True)
class AspectComment:
    """Raw comment and all original pair labels, including invalid spans' tags."""

    text: str
    pairs: frozenset[str]
    spans: list[Span]
    invalid_spans: int


def _verified(root: Path | str, split: str) -> bytes:
    if split not in SPLITS:
        raise SchemaError("Unknown UIT split.")
    path = Path(root) / "data" / f"{split}.jsonl"
    payload = path.read_bytes()
    fingerprints.verify_digest(payload, fingerprints.UIT_FILES[f"data/{split}.jsonl"])
    return payload


def verify_visd4sa(root: Path | str) -> dict[str, int]:
    """Check every file hash and count nonblank lines without inspecting labels."""
    return {
        split: sum(bool(line.strip()) for line in _verified(root, split).splitlines()) for split in SPLITS
    }


def load_visd4sa(
    root: Path | str,
    split: str,
    *,
    has_gate: Callable[[str], bool] | None = None,
) -> list[AspectComment]:
    """Load an official split; keep every comment, span and distinct pair."""
    require_label_access(split, insight=True, has_gate=has_gate)
    result = []
    for line in _verified(root, split).decode("utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            raise SchemaError("Invalid UIT JSON record.") from None
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("text"), str)
            or not isinstance(item.get("labels"), list)
        ):
            raise SchemaError("Invalid UIT comment schema.")
        spans = []
        for annotation in item["labels"]:
            if not isinstance(annotation, list) or len(annotation) != 3:
                raise SchemaError("Invalid UIT span schema.")
            start, end, tag = annotation
            if type(start) is not int or type(end) is not int or tag not in PAIRS:
                raise SchemaError("Invalid UIT span values.")
            spans.append(Span(start, end, tag, 0 <= start < end <= len(item["text"])))
        result.append(
            AspectComment(
                item["text"],
                frozenset(span.tag for span in spans),
                spans,
                sum(not span.valid for span in spans),
            )
        )
    return result
