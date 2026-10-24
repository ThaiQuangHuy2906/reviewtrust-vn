"""UIT-ViSD4SA loader (DATA_SPEC §13): JSON Lines with character spans tagged ``ASPECT#POLARITY``.

The official split assignment is kept. Comment-level gold is the set of span tags. Spans whose offsets are
invalid (``end > len(text)`` or ``start >= end``; 122 in the corpus) keep their tag for comment-level labels and
are excluded from span-level evidence scoring (DATA_SPEC §13.4); they are never repaired by guessing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from reviewtrust.constants import PAIRS
from reviewtrust.data.errors import SchemaError
from reviewtrust.data.fingerprints import VISD4SA_FILES, check_digest, sha256_bytes

SPLITS: tuple[str, ...] = ("train", "dev", "test")


@dataclass(frozen=True)
class Span:
    """A gold span in Unicode code points, ``end`` exclusive; ``valid`` is False for the corpus's bad offsets."""

    start: int
    end: int
    pair: str
    valid: bool


@dataclass(frozen=True)
class AspectComment:
    """One UIT-ViSD4SA comment with comment-level pairs and its spans."""

    comment_id: str
    split: str
    text: str
    pairs: frozenset[str]
    spans: tuple[Span, ...]

    @property
    def invalid_spans(self) -> int:
        """Number of spans with invalid offsets (kept for labels, excluded from evidence scoring)."""
        return sum(not s.valid for s in self.spans)


def parse_record(record: dict[str, object], split: str, index: int) -> AspectComment:
    """Validate one JSON object (fields ``text`` and ``labels``) and convert it to :class:`AspectComment`."""
    text = record.get("text")
    labels = record.get("labels")
    if not isinstance(text, str) or not isinstance(labels, list):
        raise SchemaError(f"{split}:{index}: expected 'text' (str) and 'labels' (list)")
    spans = []
    for item in labels:
        if not (isinstance(item, list) and len(item) == 3):
            raise SchemaError(f"{split}:{index}: label item must be [start, end, tag]")
        start, end, tag = item
        if not isinstance(start, int) or not isinstance(end, int) or not isinstance(tag, str):
            raise SchemaError(f"{split}:{index}: label item types must be int, int, str")
        if tag not in PAIRS:
            raise SchemaError(f"{split}:{index}: unknown tag {tag!r}")
        spans.append(Span(start, end, tag, 0 <= start < end <= len(text)))
    return AspectComment(f"visd4sa-{split}:{index}", split, text,
                         frozenset(s.pair for s in spans), tuple(spans))


def load_visd4sa(root: Path, split: str, verify: bool = True) -> list[AspectComment]:
    """Load one split from a UIT-ViSD4SA clone (``<root>/data/<split>.jsonl``) after checking its SHA-256."""
    if split not in SPLITS:
        raise ValueError(f"split must be one of {SPLITS}")
    data = (Path(root) / "data" / f"{split}.jsonl").read_bytes()
    if verify:
        check_digest(f"UIT-ViSD4SA {split}.jsonl", sha256_bytes(data), VISD4SA_FILES[split])
    lines = [line for line in data.decode("utf-8").split("\n") if line.strip()]
    return [parse_record(json.loads(line), split, i) for i, line in enumerate(lines)]
