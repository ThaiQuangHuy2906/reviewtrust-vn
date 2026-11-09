"""Project cached words onto D05 raw-offset provenance without moving gold spans."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from reviewtrust.text.clauses import Clause, clauses_v1
from reviewtrust.text.normalize import normalize_with_offsets, tone_normalize


@dataclass(frozen=True)
class Word:
    """A cached segmented token and its normalized and raw bounds."""

    text: str
    start: int
    end: int
    raw_start: int
    raw_end: int


def aligned_words(
    raw: str,
    segmented: str,
    *,
    normalize_tone: Callable[[str], str] = tone_normalize,
) -> list[Word]:
    """Align losslessly; reject transformed content rather than guessing offsets."""
    view = normalize_with_offsets(raw)
    tone = normalize_tone(view.text)
    if len(tone) != len(view.text):
        raise ValueError("Tone normalization changed offset lengths.")
    cursor = 0
    words = []
    for match in re.finditer(r"\S+", segmented):
        positions = []
        for char in match.group():
            if char == "_" and (cursor >= len(tone) or tone[cursor] != "_"):
                while cursor < len(tone) and tone[cursor].isspace():
                    cursor += 1
                if cursor >= len(tone) or tone[cursor] != "_":
                    continue
            # RDR treats source underscores as word separators as well as
            # inserting underscores for joins. Neither is a lexical character.
            while cursor < len(tone) and (tone[cursor].isspace() or (tone[cursor] == "_" and char != "_")):
                cursor += 1
            if cursor >= len(tone) or tone[cursor] != char:
                raise ValueError("Cached segmentation cannot be aligned losslessly.")
            positions.append(cursor)
            cursor += 1
        if not positions:
            raise ValueError("Segmented token has no source characters.")
        start, end = positions[0], positions[-1] + 1
        provenance = view.raw_spans[start:end]
        words.append(
            Word(match.group(), start, end, min(x[0] for x in provenance), max(x[1] for x in provenance))
        )
    if tone[cursor:].replace("_", "").strip():
        raise ValueError("Cached segmentation omitted source characters.")
    return words


def segmented_clauses(
    raw: str,
    segmented: str,
    *,
    normalize_tone: Callable[[str], str] = tone_normalize,
) -> list[tuple[Clause, list[str]]]:
    """Reuse clauses_v1 and verified cached word boundaries for I0."""
    words = aligned_words(raw, segmented, normalize_tone=normalize_tone)
    result = []
    for clause in clauses_v1(raw):
        selected = [w for w in words if w.start < clause.end and w.end > clause.start]
        if any(w.start < clause.start or w.end > clause.end for w in selected):
            raise ValueError("A cached token crosses a clause boundary.")
        result.append((clause, [w.text for w in selected]))
    return result
