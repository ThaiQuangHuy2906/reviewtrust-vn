"""Copy-paste signal (ML_SPEC §4.3, DATA_SPEC §8): review → description character 5-gram containment."""

from __future__ import annotations

import re

_WS = re.compile(r"\s+")


def char_ngrams(text: str, n: int = 5) -> set[str]:
    """Set of character ``n``-grams of the lowercased, whitespace-collapsed text (not stripped)."""
    s = _WS.sub(" ", text.lower())
    return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}


def copy_containment(review: str, description: str, n: int = 5) -> float:
    """Share of the review's character ``n``-grams found in the description; 0 if the review has none.

    Same definition as ``scripts/data_facts.py`` (``train_only_copy_containment``).
    """
    grams = char_ngrams(review, n)
    if not grams:
        return 0.0
    return len(grams & char_ngrams(description, n)) / len(grams)
