"""Versioned light normalization with source code-point provenance."""

import html
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from reviewtrust.data.fingerprints import verify_digest

PREPROCESS_VERSION = "project_light_v2"
_ENTITY = re.compile(r"&(?:#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[^\t\n\f <&#;]{1,32};?)")
_BREAKS = frozenset("\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029")
_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class NormalizedText:
    """Step-3 text, raw half-open spans and normalized line-break positions."""

    text: str
    raw_spans: tuple[tuple[int, int], ...]
    line_breaks: frozenset[int]


def _decoded(raw: str) -> list[tuple[str, int, int]]:
    # Decode disjoint original spans once. Never decode a replacement again.
    result: list[tuple[str, int, int]] = []
    cursor = 0
    for match in _ENTITY.finditer(raw):
        result.extend((raw[i], i, i + 1) for i in range(cursor, match.start()))
        source = match.group()
        replacement = html.unescape(source)
        if replacement == source:
            result.extend((raw[i], i, i + 1) for i in range(match.start(), match.end()))
        else:
            consumed = len(source)
            # HTML accepts some named references without a semicolon. Keep
            # the unmatched suffix's original offsets (e.g. &ampXYZ).
            if not source.startswith("&#"):
                from html.entities import html5

                consumed = next(i + 1 for i in range(len(source) - 1, 0, -1) if source[1 : i + 1] in html5)
            suffix = source[consumed:]
            decoded_length = len(replacement) - len(suffix)
            result.extend((c, match.start(), match.start() + consumed) for c in replacement[:decoded_length])
            result.extend((raw[i], i, i + 1) for i in range(match.start() + consumed, match.end()))
        cursor = match.end()
    result.extend((raw[i], i, i + 1) for i in range(cursor, len(raw)))
    return result


def _nfc(chars: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Decompose, order and compose while keeping each character's source span."""
    ordered: list[tuple[str, int, int]] = []
    for char, start, end in chars:
        for part in unicodedata.normalize("NFD", char):
            item = (part, start, end)
            ccc = unicodedata.combining(part)
            pos = len(ordered)
            if ccc:
                while pos and unicodedata.combining(ordered[pos - 1][0]) > ccc:
                    pos -= 1
            ordered.insert(pos, item)
    result: list[tuple[str, int, int]] = []
    starter = -1
    last_ccc = 0
    for char, start, end in ordered:
        ccc = unicodedata.combining(char)
        if starter >= 0 and (last_ccc < ccc or last_ccc == 0):
            old, left, right = result[starter]
            composed = unicodedata.normalize("NFC", old + char)
            if len(composed) == 1:
                result[starter] = (composed, min(left, start), max(right, end))
                continue
        if ccc == 0:
            starter = len(result)
        result.append((char, start, end))
        last_ccc = ccc
    return result


def normalize_with_offsets(raw: str) -> NormalizedText:
    """Apply v2 in order, preserving entity ranges and line-break provenance."""
    chars = _nfc(_decoded(raw))
    collapsed: list[tuple[str, int, int, bool]] = []
    for char, start, end in chars:
        if char.isspace():
            if collapsed and collapsed[-1][0] == " ":
                _, left, right, line_break = collapsed[-1]
                collapsed[-1] = (" ", min(left, start), max(right, end), line_break or char in _BREAKS)
            else:
                collapsed.append((" ", start, end, char in _BREAKS))
        else:
            collapsed.append((char, start, end, False))
    if collapsed and collapsed[0][0] == " ":
        collapsed.pop(0)
    if collapsed and collapsed[-1][0] == " ":
        collapsed.pop()
    # Do not collapse again: control deletion is step 3, after whitespace.
    kept = [item for item in collapsed if not (ord(item[0]) < 32 or 127 <= ord(item[0]) <= 159)]
    return NormalizedText(
        "".join(item[0] for item in kept),
        tuple((item[1], item[2]) for item in kept),
        frozenset(i for i, item in enumerate(kept) if item[3]),
    )


def project_light_v2(text: str) -> str:
    """Decode HTML once, then apply NFC, whitespace and C0/C1 removal."""
    # The fast path and provenance path implement the same transformation.
    text = unicodedata.normalize("NFC", html.unescape(text))
    text = " ".join(text.split())
    return "".join(c for c in text if not (ord(c) < 32 or 127 <= ord(c) <= 159))


def has_letter(text: str) -> bool:
    """Return whether the text contains a Unicode letter."""
    return any(char.isalpha() for char in text)


@lru_cache(maxsize=8)
def _tone_table(payload: bytes) -> tuple[tuple[str, str], ...]:
    config = yaml.safe_load(payload.decode("utf-8"))
    if (
        not isinstance(config, dict)
        or config.get("version") != "tone_v1"
        or not isinstance(config.get("replacements"), dict)
        or not config["replacements"]
        or any(
            not isinstance(a, str) or not a or not isinstance(b, str) or not b
            for a, b in config["replacements"].items()
        )
    ):
        raise ValueError("Unsupported tone table version.")
    return tuple(config["replacements"].items())


def tone_normalize(text: str, *, table_path: Path | None = None, expected_sha256: str | None = None) -> str:
    """Apply the pinned RDRSegmenter tone table to step-3 text only."""
    payload = (table_path or _ROOT / "configs/text/tone_v1.yaml").read_bytes()
    if expected_sha256 is not None:
        verify_digest(payload, expected_sha256)
    for source, target in _tone_table(payload):
        text = text.replace(source, target)
    return text
