"""Steps 1-3 of the ``project_light_v1`` profile (DATA_SPEC §9.1) and diacritic helpers.

Case, emoji (including zero-width-joiner sequences), punctuation, repeated characters, teencode, URLs and
numbers are kept; there is no stopword removal and no lowercasing. Tone normalization and RDRSegmenter
segmentation (step 5) belong to ROADMAP D05 and are not implemented here.
"""

from __future__ import annotations

import re
import unicodedata

PREPROCESS_VERSION = "project_light_v1"
_WHITESPACE = re.compile(r"\s+")


def project_light_v1(text: str) -> str:
    """Apply, in order: (1) NFC; (2) every Unicode whitespace run → one space, ends stripped;
    (3) remove the remaining C0/C1 control characters.

    The order is the one fixed in DATA_SPEC §9.1, so a control character between two spaces leaves two spaces.
    """
    text = unicodedata.normalize("NFC", text)
    text = _WHITESPACE.sub(" ", text).strip()
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cc")


def has_letter(text: str) -> bool:
    """True if ``text`` contains at least one letter (Unicode category L*)."""
    return any(unicodedata.category(ch).startswith("L") for ch in text)


def strip_diacritics(text: str) -> str:
    """Remove tone marks and vowel diacritics and map đ/Đ to d/D, keeping case (ML_SPEC §11 transform)."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize("NFC", "".join(ch for ch in decomposed if not unicodedata.combining(ch)))


def has_vietnamese_diacritics(text: str) -> bool:
    """True if any letter carries a diacritic or is đ/Đ."""
    return strip_diacritics(text) != unicodedata.normalize("NFC", text)
