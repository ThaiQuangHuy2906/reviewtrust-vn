"""Informal-token lexicon derived from ViLexNorm (Nguyen, Le, Nguyen, EACL 2024; CC BY-NC-SA 4.0).

The lexicon has two uses, neither of them a model input:

1. a provenance-backed list of informal tokens (teencode, abbreviations, missing diacritics) to measure how
   often such tokens occur in each corpus (coverage matrix, ``scripts/data_audit.py``);
2. candidate standard → informal substitutions for the frozen teencode transform of the robustness study
   (ML_SPEC §11, ROADMAP N18), which the team still reviews by hand before the design freeze.

Only ViLexNorm's train split is read. Pairs are aligned token by token only when the original and
normalized comments have the same number of ``\\w+`` tokens; a token is kept when it occurs at least
``min_count`` times and annotators changed it in at least ``min_change_rate`` of those occurrences, which
drops ambiguous tokens.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import yaml

_TOKEN = re.compile(r"\w+")


def tokens(text: str) -> list[str]:
    """Lowercase NFC ``\\w+`` tokens."""
    return _TOKEN.findall(unicodedata.normalize("NFC", text).lower())


def aligned_pairs(original: str, normalized: str) -> list[tuple[str, str]]:
    """Positional (original, normalized) token pairs, or ``[]`` when the token counts differ."""
    a, b = tokens(original), tokens(normalized)
    return list(zip(a, b, strict=True)) if len(a) == len(b) else []


@dataclass(frozen=True)
class InformalEntry:
    """One informal token, its most frequent standard form and the evidence counts."""

    informal: str
    standard: str
    occurrences: int
    changed: int

    @property
    def change_rate(self) -> float:
        """Share of occurrences that annotators normalized to another token."""
        return self.changed / self.occurrences


def build_lexicon(
    comment_pairs: Iterable[tuple[str, str]], min_count: int = 5, min_change_rate: float = 0.8
) -> list[InformalEntry]:
    """Mine informal tokens from (original, normalized) comments; sorted by occurrences, then token."""
    seen: Counter[str] = Counter()
    mapped: dict[str, Counter[str]] = {}
    for original, normalized in comment_pairs:
        for src, dst in aligned_pairs(original, normalized):
            seen[src] += 1
            if src != dst:
                mapped.setdefault(src, Counter())[dst] += 1
    entries = []
    for tok, total in seen.items():
        changes = mapped.get(tok)
        if tok.isdigit() or total < min_count or not changes:
            continue
        changed = sum(changes.values())
        if changed / total >= min_change_rate:
            standard = sorted(changes.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            entries.append(InformalEntry(tok, standard, total, changed))
    return sorted(entries, key=lambda e: (-e.occurrences, e.informal))


def load_informal_tokens(path: Path) -> frozenset[str]:
    """Informal tokens of a lexicon YAML written by ``scripts/build_informal_lexicon.py``."""
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return frozenset(str(e["informal"]) for e in doc["entries"])
