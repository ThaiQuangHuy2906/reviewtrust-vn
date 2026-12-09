/** Pure helpers for R10 synchronous CSV batch upload, filtering, sorting and formula-safe export. */

export const BATCH_CSV_COLUMNS = Object.freeze([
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
]);

export const BATCH_TEMPLATE_CSV = [
  "row_id,review_text,product_description,product_category",
  'r1,"Pin dùng cả ngày ổn, màn hình nhìn rõ khi học trực tuyến.","Điện thoại pin dung lượng cao, màn hình 6.5 inch.","Điện Thoai - Máy Tính"',
  'r2,"Shop giao hàng nhanh, hộp đóng gói cẩn thận.","Điện thoại pin dung lượng cao, màn hình 6.5 inch.","Điện Thoai - Máy Tính"',
  'r3,"Bàn phím gõ êm nhưng phím cách hơi cứng ở mép.","Bàn phím cơ gọn nhẹ.","Điện Thoai - Máy Tính"',
].join("\r\n") + "\r\n";

const FORMULA_TRIGGERS = new Set(["=", "+", "-", "@", "\t", "\r", "\uff1d", "\uff0b", "\uff0d", "\uff20"]);

export function sanitizeCsvCell(value) {
  if (value === null || value === undefined || value === "") return "";
  const str = String(value);
  if (FORMULA_TRIGGERS.has(str[0]) || str.charCodeAt(0) < 0x20) return `'${str}`;
  const trimmed = str.replace(/^[\s\x00-\x20\u00a0\u3000]+/u, "");
  if (trimmed.length > 0 && (FORMULA_TRIGGERS.has(trimmed[0]) || trimmed.charCodeAt(0) < 0x20)) {
    return `'${str}`;
  }
  return str;
}

export function escapeCsvField(value) {
  const str = value === null || value === undefined ? "" : String(value);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replaceAll('"', '""')}"`;
  }
  return str;
}

export function exportBatchCsv(rows) {
  const lines = [BATCH_CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const cells = [
      row.row_number,
      sanitizeCsvCell(row.row_id),
      row.label ?? "",
      row.decision_state ?? "",
      row.p_no_spam === null || row.p_no_spam === undefined ? "" : String(row.p_no_spam),
      row.p_spam_1 === null || row.p_spam_1 === undefined ? "" : String(row.p_spam_1),
      row.p_spam_2 === null || row.p_spam_2 === undefined ? "" : String(row.p_spam_2),
      row.p_spam_3 === null || row.p_spam_3 === undefined ? "" : String(row.p_spam_3),
      row.spam_probability === null || row.spam_probability === undefined ? "" : String(row.spam_probability),
      row.inference_mode ?? "",
      Array.isArray(row.warnings) ? row.warnings.join(";") : "",
      row.error_code ?? "",
    ];
    lines.push(cells.map(escapeCsvField).join(","));
  }
  return `${lines.join("\r\n")}\r\n`;
}

const isRecord = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

export function validateBatchResponse(data) {
  if (
    !isRecord(data)
    || typeof data.bundle_id !== "string" || !data.bundle_id
    || typeof data.model_id !== "string"
    || !Number.isInteger(data.total_rows) || data.total_rows < 0
    || !Number.isInteger(data.succeeded_rows) || data.succeeded_rows < 0
    || !Number.isInteger(data.failed_rows) || data.failed_rows < 0
    || !Number.isInteger(data.blank_lines_ignored) || data.blank_lines_ignored < 0
    || !isRecord(data.summary) || !isRecord(data.summary.by_inference_mode)
    || !Array.isArray(data.rows)
  ) {
    throw new Error("INVALID_RESPONSE");
  }
  for (const row of data.rows) {
    if (
      !isRecord(row)
      || !Number.isInteger(row.row_number) || row.row_number < 1
      || !Array.isArray(row.warnings)
      || (row.spam_probability !== null && (typeof row.spam_probability !== "number" || !Number.isFinite(row.spam_probability)))
    ) {
      throw new Error("INVALID_RESPONSE");
    }
  }
  return data;
}

export function filterAndSortRows(rows, { state = "", mode = "", sort = "row_asc" } = {}) {
  const filtered = rows.filter((row) => {
    if (state === "ERROR") {
      if (!row.error_code) return false;
    } else if (state && row.decision_state !== state) {
      return false;
    }
    if (mode && row.inference_mode !== mode) return false;
    return true;
  });

  const sorted = [...filtered];
  sorted.sort((a, b) => {
    if (sort === "spam_desc" || sort === "spam_asc") {
      const aNull = a.spam_probability === null || a.spam_probability === undefined;
      const bNull = b.spam_probability === null || b.spam_probability === undefined;
      if (aNull !== bNull) return aNull ? 1 : -1;
      if (!aNull && a.spam_probability !== b.spam_probability) {
        return sort === "spam_desc"
          ? b.spam_probability - a.spam_probability
          : a.spam_probability - b.spam_probability;
      }
    }
    return a.row_number - b.row_number;
  });
  return sorted;
}
