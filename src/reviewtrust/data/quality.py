"""Label-free text-quality and phenomenon flags, aggregated to counts (never rows).

Two families of flags:

* **integrity** — encoding and formatting problems (non-NFC, control or zero-width characters, HTML remnants,
  mojibake, replacement characters, empty or letter-free text after ``project_light_v1``). Safe to count on
  any split, including Dev, Test and VietTrust-Live, because they are integrity checks (IMPLEMENTATION_PLAN
  2.3 #2).
* **phenomena** — signals the preprocessing must preserve and the coverage matrix reports (negation, contrast
  words, missing diacritics, informal tokens, emoji, repeated characters, prices and units, service words,
  URLs and phone numbers). Report these on development data only (ViSpamReviews Train, UIT-ViSD4SA Train,
  candidate pools), never on held-out sets, so they cannot steer design choices.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable, Mapping

import numpy as np

from reviewtrust.text.normalize import has_letter, has_vietnamese_diacritics, project_light_v1

URL = re.compile(
    r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|vn|net|org|info|biz|me|ee|ly|io|co|gl)\b",
    re.IGNORECASE,
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w.,])(?:\+84|84|0)(?:[\s.-]?\d){8,10}(?![\w.,]?\d)")
HTML = re.compile(
    r"&(?:[a-zA-Z]{2,8}|#\d{2,5});|</?(?:br|p|div|span|b|i|strong|em|ul|li|img|a)\b[^>]*>", re.IGNORECASE
)
MOJIBAKE = re.compile("Ã[\u0080-¿]|Ä[\u0080-¿]|á»|Æ°|â€")
ZERO_WIDTH = re.compile("[​‌⁠﻿]")
NONSTANDARD_SPACE = re.compile("[   -     　]")
REPEAT_RUN = re.compile(r"(.)\1{3,}")
PRICE_UNIT = re.compile(
    r"\d+(?:[.,]\d+)*\s?(?:k|đ|đồng|vnd|vnđ|tr|triệu|nghìn|ngàn|mah|gb|tb|mb|hz|w|inch|cm|mm|kg|g|ml)(?!\w)"
)
SERVICE = re.compile(
    r"(?<!\w)(?:giao hàng|giao nhanh|ship|shipper|đóng gói|shop|người bán|nhà bán|cửa hàng)(?!\w)"
)
CONTRAST = re.compile(r"(?<!\w)(?:nhưng|tuy nhiên|song)(?!\w)")
TOKEN = re.compile(r"\w+")
NEGATORS = frozenset({"không", "chẳng", "chả", "chưa", "ko", "hông", "k"})
"""ML_SPEC §16.3 negators; ``k`` counts only as a standalone token (``500k`` is one token, not a negator)."""

INTEGRITY_FLAGS: tuple[str, ...] = (
    "not_nfc",
    "control_char",
    "zero_width",
    "nonstandard_space",
    "line_break",
    "html_remnant",
    "mojibake",
    "replacement_char",
    "empty_after_light",
    "no_letter_after_light",
)
PHENOMENON_FLAGS: tuple[str, ...] = (
    "negation",
    "contrast_word",
    "no_diacritics",
    "informal_token",
    "emoji",
    "emoji_without_letters",
    "repeat_run_4",
    "uppercase_heavy",
    "question_mark",
    "price_or_unit",
    "service_word",
    "url",
    "email",
    "phone",
)


def is_emoji(ch: str) -> bool:
    """Pictographic symbols and dingbats (enough for counting; not a full emoji grammar)."""
    cp = ord(ch)
    return (
        0x1F000 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0x2B00 <= cp <= 0x2BFF
        or unicodedata.category(ch) == "So"
    )


def text_flags(text: str, informal: frozenset[str] = frozenset()) -> dict[str, bool]:
    """All integrity and phenomenon flags of one text (``informal``: lowercase informal tokens to look
    for)."""
    light = project_light_v1(text)
    lower = light.lower()
    tokens = TOKEN.findall(lower)
    letters = [ch for ch in light if unicodedata.category(ch).startswith("L")]
    upper = sum(ch.isupper() for ch in letters)
    has_emoji = any(is_emoji(ch) for ch in light)
    return {
        "not_nfc": text != unicodedata.normalize("NFC", text),
        "control_char": any(unicodedata.category(ch) == "Cc" and ch not in "\t\n\r" for ch in text),
        "zero_width": bool(ZERO_WIDTH.search(text)),
        "nonstandard_space": bool(NONSTANDARD_SPACE.search(text)),
        "line_break": "\n" in text or "\r" in text,
        "html_remnant": bool(HTML.search(text)),
        "mojibake": bool(MOJIBAKE.search(text)),
        "replacement_char": "�" in text,
        "empty_after_light": light == "",
        "no_letter_after_light": not has_letter(light),
        "negation": any(t in NEGATORS for t in tokens),
        "contrast_word": bool(CONTRAST.search(lower)),
        "no_diacritics": len(letters) >= 8 and not has_vietnamese_diacritics(light),
        "informal_token": any(t in informal for t in tokens),
        "emoji": has_emoji,
        "emoji_without_letters": has_emoji and not letters,
        "repeat_run_4": bool(REPEAT_RUN.search(light)),
        "uppercase_heavy": len(letters) >= 8 and upper / len(letters) >= 0.7,
        "question_mark": "?" in light,
        "price_or_unit": bool(PRICE_UNIT.search(lower)),
        "service_word": bool(SERVICE.search(lower)),
        "url": bool(URL.search(light)),
        "email": bool(EMAIL.search(light)),
        "phone": bool(PHONE.search(light)),
    }


def _percentiles(values: list[int]) -> dict[str, float]:
    if not values:
        return {}
    arr = np.asarray(values)
    return {f"p{q}": float(np.percentile(arr, q)) for q in (50, 90, 99)} | {"max": float(arr.max())}


def profile(
    texts: Iterable[str], flags: Iterable[str] = INTEGRITY_FLAGS, informal: frozenset[str] = frozenset()
) -> dict[str, object]:
    """Counts of the requested flags plus length percentiles (characters and whitespace tokens after step
    3)."""
    wanted = tuple(flags)
    counts = dict.fromkeys(wanted, 0)
    chars: list[int] = []
    words: list[int] = []
    n = 0
    for text in texts:
        n += 1
        f = text_flags(text, informal)
        for name in wanted:
            counts[name] += int(f[name])
        light = project_light_v1(text)
        chars.append(len(light))
        words.append(len(light.split()))
    return {
        "n": n,
        "counts": counts,
        "shares": {k: round(v / n, 4) if n else 0.0 for k, v in counts.items()},
        "chars": _percentiles(chars),
        "words": _percentiles(words),
    }


def profile_by(
    texts: Iterable[str], keys: Iterable[object], flags: Iterable[str], informal: frozenset[str] = frozenset()
) -> Mapping[str, dict[str, object]]:
    """:func:`profile` per key (for example per Train label); keys become strings."""
    groups: dict[str, list[str]] = {}
    for text, key in zip(texts, keys, strict=True):
        groups.setdefault(str(key), []).append(text)
    wanted = tuple(flags)
    return {k: profile(v, wanted, informal) for k, v in sorted(groups.items())}
