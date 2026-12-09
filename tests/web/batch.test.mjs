import assert from "node:assert/strict";
import { test } from "node:test";
import {
  BATCH_CSV_COLUMNS,
  BATCH_TEMPLATE_CSV,
  exportBatchCsv,
  filterAndSortRows,
  sanitizeCsvCell,
  validateBatchResponse,
} from "../../web/js/batch-contract.mjs";

test("sanitizeCsvCell prefixes ASCII, full-width and whitespace-preceded formulas", () => {
  assert.equal(sanitizeCsvCell("r1"), "r1");
  assert.equal(sanitizeCsvCell(""), "");
  for (const dangerous of ["=CMD()", "+1", "-2", "@SUM", "\t=1", "\r+1", "  =1", "\uff1d1", "\uff0b1", "\uff0d1", "\uff201"]) {
    assert.equal(sanitizeCsvCell(dangerous), `'${dangerous}`);
  }
});

test("exportBatchCsv emits exact 12 columns with formula-safe row_id and unprefixed numbers", () => {
  const rows = [
    {
      row_number: 1, row_id: "=SUM(A1)", label: "SPAM-2", decision_state: "SPAM_TOP",
      p_no_spam: 0.1, p_spam_1: 0.05, p_spam_2: 0.8, p_spam_3: 0.05,
      spam_probability: 0.9, inference_mode: "review_only", warnings: ["CONTEXT_MISSING"], error_code: null,
    },
    {
      row_number: 2, row_id: "r2", label: null, decision_state: null,
      p_no_spam: null, p_spam_1: null, p_spam_2: null, p_spam_3: null,
      spam_probability: null, inference_mode: null, warnings: [], error_code: "EMPTY_REVIEW",
    },
  ];
  const csv = exportBatchCsv(rows);
  const lines = csv.trim().split("\r\n");
  assert.equal(lines[0], BATCH_CSV_COLUMNS.join(","));
  assert.equal(lines[1], "1,'=SUM(A1),SPAM-2,SPAM_TOP,0.1,0.05,0.8,0.05,0.9,review_only,CONTEXT_MISSING,");
  assert.equal(lines[2], "2,r2,,,,,,,,,,EMPTY_REVIEW");
  assert.ok(BATCH_TEMPLATE_CSV.startsWith("row_id,review_text,product_description,product_category\r\n"));
});

test("filterAndSortRows sorts numerically by P(spam) with errors last and filters cleanly", () => {
  const rows = [
    { row_number: 1, decision_state: "NO_SPAM_TOP", inference_mode: "review_only", spam_probability: 0.12, error_code: null },
    { row_number: 2, decision_state: null, inference_mode: null, spam_probability: null, error_code: "EMPTY_REVIEW" },
    { row_number: 3, decision_state: "SPAM_TOP", inference_mode: "review_only", spam_probability: 0.91, error_code: null },
    { row_number: 4, decision_state: "MIXED_EVIDENCE", inference_mode: "review_only", spam_probability: 0.55, error_code: null },
  ];
  assert.deepEqual(filterAndSortRows(rows, { sort: "spam_desc" }).map((r) => r.row_number), [3, 4, 1, 2]);
  assert.deepEqual(filterAndSortRows(rows, { sort: "spam_asc" }).map((r) => r.row_number), [1, 4, 3, 2]);
  assert.deepEqual(filterAndSortRows(rows, { state: "ERROR" }).map((r) => r.row_number), [2]);
  assert.deepEqual(filterAndSortRows(rows, { state: "SPAM_TOP" }).map((r) => r.row_number), [3]);
});

test("validateBatchResponse rejects malformed responses", () => {
  assert.throws(() => validateBatchResponse({}), /INVALID_RESPONSE/);
  assert.throws(() => validateBatchResponse({
    bundle_id: "b1", model_id: "M4", total_rows: 1, succeeded_rows: 1, failed_rows: 0,
    blank_lines_ignored: 0, summary: { by_inference_mode: {} },
    rows: [{ row_number: 1, warnings: [], spam_probability: Number.NaN }],
  }), /INVALID_RESPONSE/);
});
