"""Robustness transforms for RQ3b (ML_SPEC 11), frozen before Test by N18.

Each transform maps one raw review to one transformed review. A transform that
draws random positions uses a generator derived from the frozen seed and the
row identity, so a row gets the same result in every run and in any row order.
The transforms change only the review; the description, category and label stay.
"""

import csv
import io
import re
import unicodedata
from collections.abc import Callable, Mapping
from hashlib import sha256
from math import floor
from pathlib import Path
from typing import Any, cast

import numpy as np
import yaml

TRANSFORMS = ("no_diacritics", "teencode", "repeated_characters", "spacing_punctuation")
# Long character runs are a SPAM-3 cue, so this transform is scored on gold NO-SPAM rows only.
NO_SPAM_ONLY = frozenset({"repeated_characters"})
_WORD = re.compile(r"\w+")
_MARKS = range(0x0300, 0x0370)  # Latin combining diacritics: every Vietnamese tone and vowel mark
_VOWELS = frozenset("aeiouy")
_CONFIG_FIELDS = {
    "version", "status", "seed", "word_rate", "repeat_extra", "punctuation_rate", "teencode_dictionary",
    "teencode_dictionary_sha256", "spot_check_seed", "spot_check_size",
}


def row_generator(seed: int, row_id: str) -> np.random.Generator:
    """A generator that depends only on the frozen seed and the row identity."""
    digest = sha256(f"{seed}:{row_id}".encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "big"))


def _count(rate: float, total: int) -> int:
    """Round ``rate * total`` half up; a nonempty population changes at least one item."""
    return 0 if total == 0 else min(total, max(1, floor(rate * total + 0.5)))


def remove_diacritics(text: str) -> str:
    """Remove tone marks and vowel diacritics, map đ to d, keep case."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize("NFC", "".join(char for char in decomposed if ord(char) not in _MARKS))


def teencode(text: str, dictionary: Mapping[str, str]) -> str:
    """Replace each word that the frozen dictionary contains (case-insensitive, case kept)."""

    def swap(match: re.Match[str]) -> str:
        word = match.group(0)
        replacement = dictionary.get(word.lower())
        if replacement is None:
            return word
        if len(word) > 1 and word.isupper():
            return replacement.upper()
        return replacement[:1].upper() + replacement[1:] if word[0].isupper() else replacement

    return _WORD.sub(swap, unicodedata.normalize("NFC", text))


def _is_vowel(char: str) -> bool:
    return unicodedata.normalize("NFD", char.lower())[0] in _VOWELS


def repeat_characters(text: str, generator: np.random.Generator, *, rate: float, extra: int) -> str:
    """Lengthen the final vowel of ``rate`` of the words by ``extra`` copies of that vowel."""
    text = unicodedata.normalize("NFC", text)
    words = list(_WORD.finditer(text))
    eligible = [
        match.start() + max(index for index, char in enumerate(match.group(0)) if _is_vowel(char))
        for match in words if any(_is_vowel(char) for char in match.group(0))
    ]
    count = min(len(eligible), _count(rate, len(words)))
    if count == 0:
        return text
    chosen = sorted(eligible[int(index)] for index in generator.choice(len(eligible), size=count, replace=False))
    parts, start = [], 0
    for position in chosen:
        parts += [text[start:position + 1], text[position] * extra]
        start = position + 1
    return "".join([*parts, text[start:]])


def spacing_punctuation(text: str, generator: np.random.Generator, *, rate: float) -> str:
    """Remove horizontal spaces after punctuation, then double ``rate`` of the punctuation marks."""
    text = unicodedata.normalize("NFC", text)
    kept: list[str] = []
    after_mark = False
    for char in text:
        if after_mark and char not in "\n\r" and char.isspace():
            continue
        kept.append(char)
        after_mark = unicodedata.category(char).startswith("P")
    marks = [index for index, char in enumerate(kept) if unicodedata.category(char).startswith("P")]
    count = _count(rate, len(marks))
    chosen = {marks[int(index)] for index in generator.choice(len(marks), size=count, replace=False)} if count else set()
    return "".join(char * 2 if index in chosen else char for index, char in enumerate(kept))


def load_robustness_config(path: Path) -> dict[str, Any]:
    """Read the frozen N18 config and check the teencode dictionary hash."""
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != _CONFIG_FIELDS or cfg["version"] != "robustness_v1":
        raise ValueError("Expected the complete robustness_v1 config.")
    if cfg["status"] not in ("proposed", "frozen"):
        raise ValueError("The robustness config is proposed (spot check open) or frozen (N18 done).")
    if any(type(cfg[name]) is not int for name in ("seed", "repeat_extra", "spot_check_seed", "spot_check_size")):
        raise ValueError("Robustness seeds and counts must be integers.")
    if any(type(cfg[name]) is not float or not 0 < cfg[name] <= 1 for name in ("word_rate", "punctuation_rate")):
        raise ValueError("Robustness rates must be floats in (0, 1].")
    dictionary_path = path.parent / cfg["teencode_dictionary"]
    if sha256(dictionary_path.read_bytes()).hexdigest() != cfg["teencode_dictionary_sha256"]:
        raise ValueError("The teencode dictionary differs from its frozen hash.")
    return cast(dict[str, Any], cfg)


def load_teencode(path: Path) -> dict[str, str]:
    """Read ``standard -> teencode`` pairs; keys are lowercase NFC single words."""
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = document.get("entries") if isinstance(document, dict) else None
    if not isinstance(entries, list) or not entries:
        raise ValueError("The teencode dictionary needs a nonempty entry list.")
    pairs: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"standard", "teencode"}:
            raise ValueError("Each teencode entry has exactly a standard and a teencode word.")
        standard, informal = entry["standard"], entry["teencode"]
        for word in (standard, informal):
            if not isinstance(word, str) or word != unicodedata.normalize("NFC", word) or not _WORD.fullmatch(word):
                raise ValueError("Teencode words must be single NFC word tokens.")
        if standard != standard.lower() or standard in pairs or standard == informal:
            raise ValueError("Teencode keys must be unique lowercase words that change.")
        pairs[standard] = informal
    return pairs


def transformer(name: str, cfg: dict[str, Any], dictionary: Mapping[str, str]) -> Callable[[str, str], str]:
    """Return ``(row_id, text) -> transformed text`` for one registered transform."""
    if name == "no_diacritics":
        return lambda row_id, text: remove_diacritics(text)
    if name == "teencode":
        return lambda row_id, text: teencode(text, dictionary)
    if name == "repeated_characters":
        return lambda row_id, text: repeat_characters(
            text, row_generator(cfg["seed"], f"{name}:{row_id}"), rate=cfg["word_rate"], extra=cfg["repeat_extra"],
        )
    if name == "spacing_punctuation":
        return lambda row_id, text: spacing_punctuation(
            text, row_generator(cfg["seed"], f"{name}:{row_id}"), rate=cfg["punctuation_rate"],
        )
    raise ValueError("Unknown robustness transform.")


_SHEET = ("transform", "item", "row_id", "gold_label", "original", "transformed", "label_can_change", "note")
_FORMULA = ("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")


def spot_check_sample(frame: Any, cfg: dict[str, Any], dictionary: Mapping[str, str]) -> list[dict[str, Any]]:
    """Draw the N18 spot-check items: changed Train reviews, ``spot_check_size`` per transform.

    The caller passes a display copy without protected rows (``exclude_eval_rows``).
    One generator draws the transforms in registered order; items keep file order.
    """
    generator = np.random.default_rng(cfg["spot_check_seed"])
    items: list[dict[str, Any]] = []
    rows = list(zip(frame["row_id"], frame["label"], frame["review_text"], strict=True))
    for name in TRANSFORMS:
        apply = transformer(name, cfg, dictionary)
        changed = [(row_id, int(label), text, apply(row_id, text)) for row_id, label, text in rows
                   if name not in NO_SPAM_ONLY or int(label) == 0]
        changed = [item for item in changed if item[3] != item[2]]
        size = min(cfg["spot_check_size"], len(changed))
        picked = sorted(int(index) for index in generator.choice(len(changed), size=size, replace=False))
        for number, index in enumerate(picked, 1):
            row_id, label, text, transformed = changed[index]
            items.append({"transform": name, "item": number, "row_id": row_id, "gold_label": label,
                          "original": text, "transformed": transformed, "label_can_change": "", "note": ""})
    return items


def _cell(value: Any) -> str:
    text = str(value)
    return "'" + text if text.startswith(_FORMULA) else text


def spot_check_sheet(items: list[dict[str, Any]], labels: tuple[str, ...]) -> bytes:
    """A private tab-separated worksheet (Excel-readable) with formula prefixes."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(_SHEET)
    for item in items:
        writer.writerow([_cell(labels[item[name]] if name == "gold_label" else item[name]) for name in _SHEET])
    return stream.getvalue().encode("utf-8-sig")


def summarize_spot_check(sheet: bytes, items: list[dict[str, Any]], size: int) -> dict[str, Any]:
    """Aggregate a completed worksheet of the registered sample; any ``yes`` rejects a transform (ML_SPEC 11)."""
    rows = list(csv.DictReader(io.StringIO(sheet.decode("utf-8-sig"), newline=""), delimiter="\t"))
    if not rows or set(rows[0]) != set(_SHEET):
        raise ValueError("The spot-check sheet does not have the registered columns.")
    if [(row["transform"], row["item"], row["row_id"]) for row in rows] != [
        (item["transform"], str(item["item"]), item["row_id"]) for item in items
    ]:
        raise ValueError("The completed sheet does not hold the registered sample.")
    result: dict[str, Any] = {}
    for name in TRANSFORMS:
        answers = [row["label_can_change"].strip().lower() for row in rows if row["transform"] == name]
        if len(answers) != size or any(answer not in ("yes", "no") for answer in answers):
            raise ValueError(f"Spot check of {name} needs {size} answers, each yes or no.")
        yes = answers.count("yes")
        result[name] = {"checked": len(answers), "label_can_change": yes,
                        "decision": "rejected" if yes else "accepted"}
    return result
