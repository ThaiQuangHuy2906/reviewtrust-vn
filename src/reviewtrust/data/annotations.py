"""Validate private annotation records and browser text offsets."""

from typing import Any

from reviewtrust.constants import PAIRS, PRODUCT_TYPES
from reviewtrust.data.errors import SchemaError

GUIDELINE_VERSION = "3.3.0"
MATCH_LABELS = ("MATCH", "MISMATCH", "NONE")


def utf16_to_codepoint(text: str, offset: int) -> int:
    """Convert a UTF-16 boundary, rejecting half-surrogates and invalid offsets."""
    if type(offset) is not int or offset < 0:
        raise SchemaError("Offset must be a nonnegative integer.")
    units = 0
    for index, char in enumerate(text):
        if units == offset:
            return index
        units += 2 if ord(char) > 0xFFFF else 1
        if units > offset:
            raise SchemaError("Offset splits a UTF-16 surrogate pair.")
    if units == offset:
        return len(text)
    raise SchemaError("Offset exceeds the text length.")


def checked_span(
    text: str, start: int, end: int, selected: str, *, offset_unit: str = "utf16"
) -> tuple[int, int]:
    """Check the declared offset unit exactly; never infer, normalize or repair."""
    if offset_unit == "utf16":
        left, right = utf16_to_codepoint(text, start), utf16_to_codepoint(text, end)
    elif offset_unit == "codepoint":
        if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
            raise SchemaError("Code-point span is outside the text.")
        left, right = start, end
    else:
        raise SchemaError("Unknown source offset unit.")
    if left >= right or text[left:right] != selected:
        raise SchemaError("Selected text does not match the raw span.")
    return left, right


def validate_annotation(record: dict[str, Any], text: str, task: str) -> None:
    """Validate a stored record without including private values in errors."""
    if record.get("annotator") not in ("SV1", "SV2", "adjudicated"):
        raise SchemaError("Unknown annotator.")
    if record.get("guideline_version") != GUIDELINE_VERSION:
        raise SchemaError("Guideline version does not match.")
    base = {"annotator", "guideline_version", "note"}
    fields = {
        "aspect": base | {"row_id", "pairs"},
        "match": base | {"item_id", "row_id", "pairing", "match"},
        "type": base | {"product_index", "type"},
        "spam": base | {"item_id", "spam_label"},
    }
    if task not in fields or set(record) != fields[task]:
        raise SchemaError("Unexpected or missing annotation fields.")
    if not isinstance(record["note"], str):
        raise SchemaError("Note must be a string.")
    if task == "aspect":
        if not isinstance(record["row_id"], str) or not isinstance(record["pairs"], list):
            raise SchemaError("Invalid aspect record.")
        seen: set[str] = set()
        for pair in record["pairs"]:
            if not isinstance(pair, dict) or set(pair) != {"pair", "spans"}:
                raise SchemaError("Invalid pair record.")
            tag = pair["pair"]
            if not isinstance(tag, str) or tag not in PAIRS or tag in seen:
                raise SchemaError("Unknown or duplicate pair.")
            seen.add(tag)
            spans = pair["spans"]
            if not isinstance(spans, list) or not spans:
                raise SchemaError("Each pair needs an evidence span.")
            for span in spans:
                if not isinstance(span, list) or len(span) != 2:
                    raise SchemaError("Invalid stored span.")
                start, end = span
                if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
                    raise SchemaError("Stored span is outside the text.")
    elif task == "match":
        if record["match"] not in MATCH_LABELS or record["pairing"] not in ("own", "swap"):
            raise SchemaError("Invalid match record.")
    elif task == "type":
        if record["type"] not in PRODUCT_TYPES or type(record["product_index"]) is not int:
            raise SchemaError("Invalid product-type record.")
        if not 0 <= record["product_index"] < 40:
            raise SchemaError("Invalid product index.")
    elif type(record["spam_label"]) is not int or record["spam_label"] not in range(4):
        raise SchemaError("Invalid spam label.")
