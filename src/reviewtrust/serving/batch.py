"""Synchronous CSV batch parsing, inference execution, and formula-safe export (SYSTEM_SPEC §3.4)."""

from __future__ import annotations

import csv
import io
import time
from dataclasses import dataclass
from typing import Any, Final, cast

from reviewtrust.constants import LABELS
from reviewtrust.explain.occlusion import PreparedReview
from reviewtrust.serving.errors import ApiError, ReviewInputError

MAX_BATCH_FILE_BYTES: Final = 1024 * 1024  # 1 MiB
MAX_BATCH_MULTIPART_BODY: Final = MAX_BATCH_FILE_BYTES + 64 * 1024
MAX_BATCH_ROWS: Final = 200
MAX_BATCH_ROW_ID_CODEPOINTS: Final = 256
BATCH_CHUNK_SIZE: Final = 16

ALLOWED_BATCH_COLUMNS: Final = frozenset({"review_text", "product_description", "product_category", "row_id"})
REQUIRED_BATCH_COLUMN: Final = "review_text"
BATCH_CSV_COLUMNS: Final = (
    "row_number",
    "row_id",
    "label",
    "decision_state",
    "p_no_spam",
    "p_spam_1",
    "p_spam_2",
    "p_spam_3",
    "spam_probability",
    "inference_mode",
    "warnings",
    "error_code",
)

# Formula triggers: ASCII + full-width equivalents (SYSTEM_SPEC §3.4, AGENTS #26).
_FORMULA_TRIGGERS: Final = frozenset({"=", "+", "-", "@", "\t", "\r", "\uff1d", "\uff0b", "\uff0d", "\uff20"})
_DECISION_STATES: Final = ("NO_SPAM_TOP", "SPAM_TOP", "MIXED_EVIDENCE")


@dataclass(frozen=True)
class ParsedBatchRow:
    """One 1-based data row parsed from the uploaded RFC 4180 CSV."""

    row_number: int
    row_id: str | None
    review_text: str
    product_description: str | None
    product_category: str | None


@dataclass(frozen=True)
class ParsedBatchCsv:
    """Validated CSV rows and ignored blank-line count."""

    rows: tuple[ParsedBatchRow, ...]
    blank_lines_ignored: int


def sanitize_csv_cell(value: str | None) -> str:
    """Prefix formula-like strings with single quote while leaving safe strings intact."""
    if not value:
        return ""
    if value[0] in _FORMULA_TRIGGERS or ord(value[0]) < 0x20:
        return f"'{value}"
    stripped = value.lstrip(" \t\r\n\x00\x0b\x0c\u00a0\u3000")
    if stripped and (stripped[0] in _FORMULA_TRIGGERS or ord(stripped[0]) < 0x20):
        return f"'{value}"
    return value


def _strict_rfc4180_rows(text: str) -> list[list[str]]:
    """Parse RFC 4180 CSV strictly, rejecting unclosed quotes and illegal quote placements."""
    if "\x00" in text:
        raise ApiError("MALFORMED_CSV")
    rows: list[list[str]] = []
    row: list[str] = []
    field: list[str] = []
    in_quotes = False
    field_started = False
    after_closing_quote = False
    i = 0
    length = len(text)

    while i < length:
        ch = text[i]
        if in_quotes:
            if ch == '"':
                if i + 1 < length and text[i + 1] == '"':
                    field.append('"')
                    i += 2
                    continue
                in_quotes = False
                after_closing_quote = True
                i += 1
                continue
            field.append(ch)
            i += 1
            continue

        if after_closing_quote:
            if ch == ",":
                row.append("".join(field))
                field = []
                field_started = False
                after_closing_quote = False
                i += 1
                continue
            if ch in ("\r", "\n"):
                row.append("".join(field))
                rows.append(row)
                row = []
                field = []
                field_started = False
                after_closing_quote = False
                i += 2 if (ch == "\r" and i + 1 < length and text[i + 1] == "\n") else 1
                continue
            raise ApiError("MALFORMED_CSV")

        if ch == '"':
            if field_started:
                raise ApiError("MALFORMED_CSV")
            in_quotes = True
            field_started = True
            i += 1
            continue
        if ch == ",":
            row.append("".join(field))
            field = []
            field_started = False
            i += 1
            continue
        if ch in ("\r", "\n"):
            if row or field_started:
                row.append("".join(field))
                rows.append(row)
            else:
                rows.append([])
            row = []
            field = []
            field_started = False
            i += 2 if (ch == "\r" and i + 1 < length and text[i + 1] == "\n") else 1
            continue
        field.append(ch)
        field_started = True
        i += 1

    if in_quotes:
        raise ApiError("MALFORMED_CSV")
    if row or field_started or after_closing_quote:
        row.append("".join(field))
        rows.append(row)
    return rows


def parse_batch_csv(raw_bytes: bytes) -> ParsedBatchCsv:
    """Decode UTF-8 (optional BOM), validate headers, ignore blank lines, and enforce <= 200 rows."""
    if len(raw_bytes) > MAX_BATCH_FILE_BYTES:
        raise ApiError("PAYLOAD_TOO_LARGE")
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ApiError("MALFORMED_CSV") from None
    if not text.strip():
        raise ApiError("BAD_HEADER")

    raw_rows = _strict_rfc4180_rows(text)
    header: list[str] | None = None
    blank_lines_ignored = 0
    data_rows: list[ParsedBatchRow] = []

    for raw_row in raw_rows:
        if not raw_row:
            if header is not None:
                blank_lines_ignored += 1
            continue
        if header is None:
            header = [col.strip() for col in raw_row]
            if (
                not header
                or any(not col for col in header)
                or len(set(header)) != len(header)
                or REQUIRED_BATCH_COLUMN not in header
                or not set(header).issubset(ALLOWED_BATCH_COLUMNS)
            ):
                raise ApiError("BAD_HEADER")
            continue

        if len(raw_row) != len(header):
            raise ApiError("MALFORMED_CSV")
        # Treat a line containing only whitespace across all unquoted empty columns? No:
        # Only truly empty lines (`raw_row == []`) are ignored as blank lines so rows with
        # `row_id` + empty `review_text` or `""` stay accounted for as per-row EMPTY_REVIEW!
        mapping = dict(zip(header, raw_row, strict=True))
        if len(data_rows) >= MAX_BATCH_ROWS:
            raise ApiError("TOO_MANY_ROWS")
        row_id_val = mapping.get("row_id")
        desc_val = mapping.get("product_description")
        cat_val = mapping.get("product_category")
        data_rows.append(
            ParsedBatchRow(
                row_number=len(data_rows) + 1,
                row_id=row_id_val if row_id_val else None,
                review_text=mapping["review_text"],
                product_description=desc_val if desc_val else None,
                product_category=cat_val if cat_val else None,
            )
        )

    if header is None:
        raise ApiError("BAD_HEADER")
    if not data_rows:
        raise ApiError("NO_VALID_REVIEW")
    return ParsedBatchCsv(rows=tuple(data_rows), blank_lines_ignored=blank_lines_ignored)


def _error_row(row: ParsedBatchRow, code: str, *, hide_row_id: bool = False) -> dict[str, Any]:
    return {
        "row_number": row.row_number,
        "row_id": None if hide_row_id else row.row_id,
        "label": None,
        "decision_state": None,
        "p_no_spam": None,
        "p_spam_1": None,
        "p_spam_2": None,
        "p_spam_3": None,
        "spam_probability": None,
        "inference_mode": None,
        "warnings": [],
        "error_code": code,
    }


def _success_row(row: ParsedBatchRow, prediction: dict[str, object], warnings: list[str]) -> dict[str, Any]:
    probs = cast(dict[str, float], prediction["probabilities"])
    return {
        "row_number": row.row_number,
        "row_id": row.row_id,
        "label": str(prediction["label"]),
        "decision_state": str(prediction["decision_state"]),
        "p_no_spam": float(probs["NO-SPAM"]),
        "p_spam_1": float(probs["SPAM-1"]),
        "p_spam_2": float(probs["SPAM-2"]),
        "p_spam_3": float(probs["SPAM-3"]),
        "spam_probability": float(cast(float, prediction["spam_probability"])),
        "inference_mode": "review_only",
        "warnings": warnings,
        "error_code": None,
    }


def _summarize_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_mode: dict[str, dict[str, Any]] = {}
    for row in rows:
        mode = row["inference_mode"]
        if mode is None:
            continue
        bucket = by_mode.setdefault(
            mode,
            {
                "total": 0,
                "decision_states": {state: 0 for state in _DECISION_STATES},
                "labels": {label: 0 for label in LABELS},
            },
        )
        bucket["total"] += 1
        bucket["decision_states"][row["decision_state"]] += 1
        bucket["labels"][row["label"]] += 1
    return {"by_inference_mode": by_mode}


def execute_batch(
    parsed: ParsedBatchCsv,
    service: Any,
    *,
    model_id: str,
    deadline: float | None = None,
    chunk_size: int = BATCH_CHUNK_SIZE,
) -> dict[str, Any]:
    """Run synchronous M4 (or legacy M1) batch scoring in bounded CPU chunks."""
    started = time.perf_counter()
    results: list[dict[str, Any] | None] = [None] * len(parsed.rows)
    context_cache: dict[str | None, str] = {}

    def _check_deadline() -> None:
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError("Batch deadline exceeded.")

    if model_id == "M4":
        valid_items: list[tuple[int, ParsedBatchRow, PreparedReview, str]] = []
        for idx, row in enumerate(parsed.rows):
            _check_deadline()
            if row.row_id is not None and len(row.row_id) > MAX_BATCH_ROW_ID_CODEPOINTS:
                results[idx] = _error_row(row, "BAD_REVIEW_ID", hide_row_id=True)
                continue
            if row.product_description is not None and len(row.product_description) > 20_000:
                results[idx] = _error_row(row, "TEXT_TOO_LONG")
                continue
            if row.product_category is not None and len(row.product_category) > 100:
                results[idx] = _error_row(row, "TEXT_TOO_LONG")
                continue
            try:
                prepared = service.prepare_review(row.review_text)
            except ReviewInputError as exc:
                results[idx] = _error_row(row, exc.code)
                continue
            desc = row.product_description
            if desc not in context_cache:
                context_cache[desc] = service.context_warning(desc)
            valid_items.append((idx, row, prepared, context_cache[desc]))

        for start in range(0, len(valid_items), chunk_size):
            _check_deadline()
            chunk = valid_items[start : start + chunk_size]
            preds = service.predict_batch_prepared([item[2] for item in chunk], batch_size=chunk_size)
            _check_deadline()
            for (idx, row, _, ctx_warn), pred in zip(chunk, preds, strict=True):
                warnings = [ctx_warn, *cast(list[str], pred["warnings"])]
                results[idx] = _success_row(row, pred, warnings)
    else:
        for idx, row in enumerate(parsed.rows):
            _check_deadline()
            if row.row_id is not None and len(row.row_id) > MAX_BATCH_ROW_ID_CODEPOINTS:
                results[idx] = _error_row(row, "BAD_REVIEW_ID", hide_row_id=True)
                continue
            if row.product_description is not None and len(row.product_description) > 20_000:
                results[idx] = _error_row(row, "TEXT_TOO_LONG")
                continue
            if row.product_category is not None and len(row.product_category) > 100:
                results[idx] = _error_row(row, "TEXT_TOO_LONG")
                continue
            context_supplied = row.product_description is not None or row.product_category is not None
            try:
                pred = service.predict(row.review_text, context_supplied=context_supplied)
            except ReviewInputError as exc:
                results[idx] = _error_row(row, exc.code)
                continue
            results[idx] = _success_row(row, pred, cast(list[str], pred["warnings"]))

    final_rows = [item for item in results if item is not None]
    succeeded = sum(1 for item in final_rows if item["error_code"] is None)
    failed = len(final_rows) - succeeded
    return {
        "total_rows": len(final_rows),
        "succeeded_rows": succeeded,
        "failed_rows": failed,
        "blank_lines_ignored": parsed.blank_lines_ignored,
        "summary": _summarize_rows(final_rows),
        "rows": final_rows,
        "timing_ms": round((time.perf_counter() - started) * 1000),
    }


def render_batch_csv(rows: list[dict[str, Any]]) -> str:
    """Serialize batch results to RFC 4180 CSV with formula-injection protection on row_id."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(BATCH_CSV_COLUMNS)
    for row in rows:
        writer.writerow([
            row["row_number"],
            sanitize_csv_cell(row["row_id"]),
            row["label"] or "",
            row["decision_state"] or "",
            "" if row["p_no_spam"] is None else repr(row["p_no_spam"]),
            "" if row["p_spam_1"] is None else repr(row["p_spam_1"]),
            "" if row["p_spam_2"] is None else repr(row["p_spam_2"]),
            "" if row["p_spam_3"] is None else repr(row["p_spam_3"]),
            "" if row["spam_probability"] is None else repr(row["spam_probability"]),
            row["inference_mode"] or "",
            ";".join(row["warnings"]),
            row["error_code"] or "",
        ])
    return buf.getvalue()
