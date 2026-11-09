"""Train-only occurrence mining and the fixed D-49 clause rule."""

import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from reviewtrust.constants import ASPECTS
from reviewtrust.data.visd4sa import AspectComment
from reviewtrust.insight.text import aligned_words, segmented_clauses
from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.normalize import tone_normalize

NEGATORS = frozenset({"không", "chẳng", "chả", "chưa", "ko", "hông", "k"})


def canonical(term: str) -> str:
    """Use full-token NFC lowercase matching, preserving segmentation joins."""
    return unicodedata.normalize("NFC", term).lower()


@dataclass(frozen=True)
class Candidate:
    """Aggregate occurrence counts, never examples or row identifiers."""

    term: str
    target: str
    inside: int
    total: int

    @property
    def precision(self) -> float:
        """Divide target-contained occurrences by all Train occurrences."""
        return self.inside / self.total


@dataclass
class Lexicon:
    """Reviewed term sets and separate aggregate mining candidates."""

    aspects: dict[str, set[str]] = field(default_factory=dict)
    polarities: dict[str, int] = field(default_factory=dict)
    candidates: list[Candidate] = field(default_factory=list)
    reviewed: bool = False


def mine_lexicon(
    train_comments: Iterable[tuple[AspectComment, str]],
    *,
    normalize_tone: Callable[[str], str] = tone_normalize,
) -> Lexicon:
    """Count each word/bigram occurrence once per target, unioning overlapping spans.

    The denominator includes all occurrences, including outside annotated spans.
    A term must be wholly contained in a valid raw span. Invalid spans retain
    their comment-level labels but contribute no mining evidence.
    """
    totals: Counter[str] = Counter()
    inside: Counter[tuple[str, str]] = Counter()
    for comment, segmented in train_comments:
        words = aligned_words(comment.text, segmented, normalize_tone=normalize_tone)
        for index in range(len(words)):
            for width in (1, 2):
                chunk = words[index : index + width]
                if len(chunk) != width:
                    continue
                if any(not any(c.isalnum() for c in w.text) for w in chunk):
                    continue
                term = canonical(" ".join(w.text for w in chunk))
                totals[term] += 1
                targets = set()
                for span in comment.spans:
                    if span.valid and span.start <= chunk[0].raw_start and chunk[-1].raw_end <= span.end:
                        targets.update(span.tag.split("#"))
                inside.update((term, target) for target in targets)
    candidates = [
        Candidate(term, target, count, totals[term])
        for (term, target), count in sorted(inside.items())
        if count >= 20 and count / totals[term] >= 0.6
    ]
    # Keep editorial decisions separate from aggregate mining counts.
    return Lexicon(candidates=candidates)


@dataclass(frozen=True)
class InsightPair:
    """A predicted pair with rule score and raw evidence bounds; not calibrated."""

    pair: str
    score: float
    raw_start: int
    raw_end: int


def apply_ib(text: str) -> list[InsightPair]:
    """Always predict GENERAL#POSITIVE with the complete review as evidence."""
    return [InsightPair("GENERAL#POSITIVE", 1.0, 0, len(text))]


def _negator(tokens: list[str], index: int) -> bool:
    token = tokens[index]
    if token not in NEGATORS:
        return False
    if index + 1 < len(tokens) and (token, tokens[index + 1]) in {
        ("không", "những"),
        ("chẳng", "những"),
        ("không", "chỉ"),
    }:
        return False
    return not (token == "k" and index > 0 and tokens[index - 1][-1:].isdigit())


def clause_score(lexicon: Lexicon, words: list[str]) -> int:
    """Apply leftmost longest polarity matches and bounded negation parity."""
    tokens = [canonical(word) for word in words]
    index = previous_end = score = 0
    while index < len(tokens):
        width = next(
            (
                w
                for w in (2, 1)
                if index + w <= len(tokens) and " ".join(tokens[index : index + w]) in lexicon.polarities
            ),
            0,
        )
        if not width:
            index += 1
            continue
        window = [i for i in range(previous_end, index) if any(c.isalnum() for c in tokens[i])][-3:]
        value = lexicon.polarities[" ".join(tokens[index : index + width])]
        score += value * (-1 if sum(_negator(tokens, i) for i in window) % 2 else 1)
        index += width
        previous_end = index
    return score


def apply_i0(
    lexicon: Lexicon,
    text: str,
    *,
    segmented_text: str | None = None,
    segment_clause: Callable[[str], str] | None = None,
) -> list[InsightPair]:
    """Predict each clause's aspects with its polarity; retain first pair evidence."""
    result: dict[str, InsightPair] = {}
    if segment_clause is not None:
        clauses = [(c, segment_clause(c.text).split()) for c in clauses_v1(text)]
    elif segmented_text is not None:
        clauses = segmented_clauses(text, segmented_text)
    else:
        raise ValueError("Explicit clause segmenter or compatible cached text is required.")
    for clause, words in clauses:
        tokens = [canonical(w) for w in words]
        terms = {
            " ".join(tokens[i : i + width])
            for i in range(len(tokens))
            for width in (1, 2)
            if i + width <= len(tokens)
        }
        score = clause_score(lexicon, words)
        polarity = "POSITIVE" if score > 0 else "NEGATIVE" if score < 0 else "NEUTRAL"
        for aspect in ASPECTS:
            if terms & lexicon.aspects.get(aspect, set()):
                pair = f"{aspect}#{polarity}"
                result.setdefault(pair, InsightPair(pair, float(score), clause.raw_start, clause.raw_end))
    return list(result.values())


def validate_lexicon(lexicon: Lexicon) -> None:
    """Reject unknown aspects, malformed terms and standalone polarity negators."""
    if not set(lexicon.aspects) <= set(ASPECTS):
        raise ValueError("Unknown lexicon aspect.")
    for term in set(lexicon.polarities) | {t for terms in lexicon.aspects.values() for t in terms}:
        if (
            len(term.split()) not in (1, 2)
            or term != canonical(term)
            or term != " ".join(term.split())
            or any(not any(c.isalnum() for c in word) for word in term.split())
        ):
            raise ValueError("Lexicon terms require one or two canonical tokens.")
    if any(t in NEGATORS or type(v) is not int or v not in (-1, 0, 1) for t, v in lexicon.polarities.items()):
        raise ValueError("Invalid polarity term or value.")
