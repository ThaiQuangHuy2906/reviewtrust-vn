"""Deterministic product matching under relevance_v1."""

import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise

from reviewtrust.insight.lexicon import InsightPair, Lexicon, canonical
from reviewtrust.text.normalize import project_light_v2

COMMON_ASPECTS = frozenset({"GENERAL", "PRICE", "DESIGN", "SER&ACC"})
_BUNDLE = re.compile(r"(?<!\w)(?:tặng|kèm|quà)(?!\w)|\+")


@dataclass(frozen=True)
class ProductType:
    """Terms, compatible aspects and related product types for one type."""

    terms: tuple[str, ...]
    aspects: frozenset[str]
    may_name: frozenset[str]


@dataclass(frozen=True)
class AspectSignal:
    """A predicted aspect and its evidence under the fixed aspect lexicon."""

    aspect: str
    clause: str
    has_lexicon_term: bool


@dataclass(frozen=True)
class Match:
    """Return the rule outcome and the selected term or evidence clause."""

    status: str
    reason: str
    evidence: str | None = None


def aspect_signals(
    review: str, pairs: Sequence[InsightPair], lexicon: Lexicon, segment: Callable[[str], str],
) -> list[AspectSignal]:
    """Test the fixed lexicon on the evidence clause of each predicted aspect."""
    result = []
    for pair in pairs:
        aspect = pair.pair.split("#")[0]
        clause = review[pair.raw_start:pair.raw_end]
        tokens = canonical(segment(project_light_v2(clause))).split()
        terms = set(tokens) | {" ".join(parts) for parts in pairwise(tokens)}
        result.append(AspectSignal(aspect, clause, bool(terms & lexicon.aspects.get(aspect, set()))))
    return result


def _strip_marks(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", text) if not unicodedata.combining(char)
    ).replace("đ", "d")


def _mentions(text: str, types: Mapping[str, ProductType]) -> list[tuple[int, str, str]]:
    unaccented = text == _strip_marks(text)
    found = []
    for name, product_type in types.items():
        for term in product_type.terms:
            term = project_light_v2(term).lower()
            if not term:
                raise ValueError("A product type term must contain text.")
            variants = {term, _strip_marks(term)} if unaccented and len(term.split()) >= 2 else {term}
            for variant in variants:
                match = re.search(rf"(?<!\w){re.escape(variant)}(?!\w)", text)
                if match:
                    found.append((match.start(), name, match.group()))
    return sorted(found, key=lambda item: (item[0], -len(item[2]), item[1]))


def target_type(
    name: str | None, description: str | None, types: Mapping[str, ProductType]
) -> str | None:
    """Use the first product noun in the name, then in the description."""
    for raw in (name, description):
        if raw:
            text = _BUNDLE.split(project_light_v2(raw).lower(), maxsplit=1)[0]
            mentions = _mentions(text, types)
            if mentions:
                first = mentions[0][0]
                if len({kind for position, kind, _ in mentions if position == first}) > 1:
                    raise ValueError("Overlapping product types share the first position.")
                return mentions[0][1]
    return None


def relevance_v1(
    target: str | None, review: str, signals: Sequence[AspectSignal], types: Mapping[str, ProductType]
) -> Match:
    """Check explicit product types before aspect compatibility."""
    if target is None:
        return Match("NOT_CHECKED", "PRODUCT_TYPE_UNKNOWN")
    config = types[target]
    mentions = _mentions(project_light_v2(review).lower(), types)
    for _, name, term in mentions:
        if name == target:
            return Match("MATCH", "TYPE_MENTIONED", term)
    for _, name, term in mentions:
        if name not in config.may_name:
            return Match("MISMATCH", "OTHER_PRODUCT_TYPE", term)
    compatible = config.aspects | COMMON_ASPECTS
    for signal in signals:
        if signal.aspect not in compatible and signal.has_lexicon_term:
            return Match("MISMATCH", "INCOMPATIBLE_ASPECT", signal.clause)
    for signal in signals:
        if signal.aspect in config.aspects - COMMON_ASPECTS:
            return Match("MATCH", "COMPATIBLE_ASPECT", signal.clause)
    return Match("UNCERTAIN", "NO_SIGNAL")
