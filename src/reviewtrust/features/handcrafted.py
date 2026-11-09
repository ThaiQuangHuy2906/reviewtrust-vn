"""The twelve registered deterministic style features, before segmentation."""

import re
from typing import Any

import numpy as np
import regex  # type: ignore[import-untyped]
from numpy.typing import NDArray

FEATURE_NAMES = (
    "characters",
    "segmented_words",
    "unique_word_ratio",
    "emoji",
    "exclamations",
    "questions",
    "uppercase_ratio",
    "longest_repeat",
    "repeat_share",
    "digit_ratio",
    "url",
    "phone",
)


def handcrafted_features(light_text: str, segmented_text: str) -> NDArray[np.float64]:
    """Return ML_SPEC §4.2 columns; emoji count uses Unicode grapheme clusters."""
    if not isinstance(light_text, str) or not light_text.strip() or not isinstance(segmented_text, str):
        raise ValueError("Features require usable prepared text.")
    words = segmented_text.split()
    light_words = light_text.split()
    if not words:
        raise ValueError("Features require segmented word units.")
    runs = [len(match.group()) for match in re.finditer(r"(.)\1*", light_text, re.DOTALL)]
    letters = sum(char.isalpha() for char in light_text)
    emoji = sum(
        bool(regex.search(r"\p{Extended_Pictographic}|\p{Regional_Indicator}|\u20e3", cluster))
        for cluster in regex.findall(r"\X", light_text)
    )
    return np.asarray(
        [
            len(light_text),
            len(words),
            len(set(light_words)) / len(light_words),
            emoji,
            light_text.count("!"),
            light_text.count("?"),
            sum(char.isupper() for char in light_text) / letters if letters else 0.0,
            max(runs),
            sum(length for length in runs if length >= 2) / len(light_text),
            sum(char.isdigit() for char in light_text) / len(light_text),
            bool(re.search(r"(?:https?://|www\.)\S+", light_text, re.IGNORECASE)),
            bool(re.search(r"(?<!\d)(?:\+84|0)(?:[ .-]?\d){8,10}(?!\d)", light_text)),
        ],
        dtype=np.float64,
    )


def transform_handcrafted(frame: Any) -> NDArray[np.float64]:
    """Transform the two named prepared-text columns without fitting state."""
    if not {"light_text", "segmented_text"} <= set(frame.columns):
        raise ValueError("Handcrafted input columns are missing.")
    return np.vstack(
        [
            handcrafted_features(light, segmented)
            for light, segmented in zip(frame["light_text"], frame["segmented_text"], strict=True)
        ]
    )
