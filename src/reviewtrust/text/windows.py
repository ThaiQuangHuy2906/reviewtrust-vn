"""Whole-word packing, token-ID truncation and half-up window selection."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

CountTokens = Callable[[str], int]
EncodeTokens = Callable[[str], list[int]]
PATHOLOGICAL_WORD_TRUNCATED = "PATHOLOGICAL_WORD_TRUNCATED"


def _capacity(L: int) -> None:
    if type(L) is not int or not 1 <= L <= 254:
        raise ValueError("Content capacity must be an integer in [1, 254].")


def _count(text: str, count_tokens: CountTokens) -> int:
    count = count_tokens(text)
    if type(count) is not int or count < 0:
        raise ValueError("Token count must be a nonnegative integer.")
    return count


def pack_windows(units: Sequence[str], count_tokens: CountTokens, L: int = 254) -> list[list[str]]:
    """Greedily pack units with joint candidate tokenization.

    A pathological word occupies its own window. ``encode_description`` clips
    its token IDs and records the warning. This function never slices text.
    """
    _capacity(L)
    windows: list[list[str]] = []
    current: list[str] = []
    for unit in units:
        if not unit or any(c.isspace() for c in unit):
            raise ValueError("Each word unit must be one nonempty whitespace token.")
        if current and _count(" ".join([*current, unit]), count_tokens) > L:
            windows.append(current)
            current = []
        current.append(unit)
        if len(current) == 1 and _count(unit, count_tokens) > L:
            windows.append(current)
            current = []
    if current:
        windows.append(current)
    return windows


def select_window_indices(J: int, K: int = 4) -> list[int]:
    """Select evenly spaced indices with integer half-up arithmetic."""
    if type(J) is not int or J < 0 or type(K) is not int or K < 1:
        raise ValueError("J must be nonnegative and K must be positive integers.")
    if J <= K:
        return list(range(J))
    if K == 1:
        return [0]
    return [(2 * t * (J - 1) + K - 1) // (2 * (K - 1)) for t in range(K)]


def token_coverage(
    windows: Sequence[Sequence[str]], indices: Sequence[int], count_tokens: CountTokens, L: int = 254
) -> float:
    """Divide selected encoded tokens by all packed content tokens before clipping.

    Each window is tokenized jointly without special tokens. Empty content has
    coverage zero. Pathological-word clipping also reduces coverage.
    """
    _capacity(L)
    if len(set(indices)) != len(indices) or any(i < 0 or i >= len(windows) for i in indices):
        raise ValueError("Selected window indices must be unique and in range.")
    counts = [_count(" ".join(window), count_tokens) for window in windows]
    total = sum(counts)
    return sum(min(counts[i], L) for i in indices) / total if total else 0.0


@dataclass(frozen=True)
class EncodedReview:
    """Content IDs only; the caller adds the backbone's two special tokens."""

    input_ids: tuple[int, ...]
    units: tuple[str, ...]
    total_tokens: int
    truncated: bool
    warnings: tuple[str, ...]


def encode_review(units: Sequence[str], encode: EncodeTokens, L: int = 254) -> EncodedReview:
    """Keep the longest whole-unit prefix, clipping only an oversized first word."""
    _capacity(L)
    full = encode(" ".join(units))
    if len(full) <= L:
        return EncodedReview(tuple(full), tuple(units), len(full), False, ())
    best: list[int] = []
    retained = 0
    for end in range(1, len(units) + 1):
        candidate = encode(" ".join(units[:end]))
        if len(candidate) <= L:
            best, retained = candidate, end
    if retained:
        return EncodedReview(tuple(best), tuple(units[:retained]), len(full), True, ())
    first = encode(units[0])
    return EncodedReview(tuple(first[:L]), (units[0],), len(full), True, (PATHOLOGICAL_WORD_TRUNCATED,))


@dataclass(frozen=True)
class EncodedDescription:
    """Selected content windows and diagnostics before any special tokens."""

    input_ids: tuple[tuple[int, ...], ...]
    indices: tuple[int, ...]
    windows_total: int
    windows_used: int
    token_coverage: float
    total_tokens: int
    warnings: tuple[str, ...]


def encode_description(
    units: Sequence[str], encode: EncodeTokens, L: int = 254, K: int = 4
) -> EncodedDescription:
    """Pack and select windows, retaining at most L content IDs per window."""
    windows = pack_windows(units, lambda text: len(encode(text)), L)
    ids = [encode(" ".join(window)) for window in windows]
    indices = select_window_indices(len(windows), K)
    total = sum(map(len, ids))
    used = tuple(tuple(ids[i][:L]) for i in indices)
    warnings = (PATHOLOGICAL_WORD_TRUNCATED,) if any(len(x) > L for x in ids) else ()
    return EncodedDescription(
        used,
        tuple(indices),
        len(windows),
        len(indices),
        sum(map(len, used)) / total if total else 0.0,
        total,
        warnings,
    )
