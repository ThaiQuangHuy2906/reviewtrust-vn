"""Deterministic evidence clauses with normalized and original offsets."""

import re
from dataclasses import dataclass
from itertools import pairwise

from reviewtrust.text.normalize import has_letter, normalize_with_offsets

_CONNECTORS = re.compile(r"(?<!\w)(?:nhưng|tuy nhiên|mà|song)(?!\w)", re.IGNORECASE)


@dataclass(frozen=True)
class Clause:
    """One clause with half-open Python code-point offsets in both views."""

    text: str
    start: int
    end: int
    raw_start: int
    raw_end: int


def clauses_v1(raw_text: str) -> list[Clause]:
    """Split after punctuation, at source line breaks and before connectors."""
    view = normalize_with_offsets(raw_text)
    boundaries = {0, len(view.text)}
    boundaries.update(i + 1 for i, c in enumerate(view.text) if c in ".!?;,")
    boundaries.update(view.line_breaks)
    boundaries.update(i + 1 for i in view.line_breaks)
    boundaries.update(match.start() for match in _CONNECTORS.finditer(view.text))
    positions = sorted(boundaries)
    result = []
    for start, end in pairwise(positions):
        while start < end and view.text[start].isspace():
            start += 1
        while end > start and view.text[end - 1].isspace():
            end -= 1
        text = view.text[start:end]
        if has_letter(text):
            spans = view.raw_spans[start:end]
            result.append(Clause(text, start, end, min(s[0] for s in spans), max(s[1] for s in spans)))
    return result
