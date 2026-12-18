import {
  BATCH_TEMPLATE_CSV,
  exportBatchCsv,
  filterAndSortRows,
  validateBatchResponse,
} from "./batch-contract.mjs";
import { errorMessage, percent, requestJson, RequestSlot, validateIdentity } from "./contract.js";

const byId = (id) => document.getElementById(id);
const form = byId("batch-form");
const fileInput = byId("batch-file");
const submitBtn = byId("batch-submit");
const statusEl = byId("batch-status");
const resultsEl = byId("batch-results");
const filterState = byId("filter-state");
const filterMode = byId("filter-mode");
const sortRows = byId("sort-rows");
const slot = new RequestSlot();
let currentData = null;
let modelGeneration = 0;

function setStatus(text, kind = "idle") {
  statusEl.textContent = text;
  statusEl.dataset.kind = kind;
}

function setBusy(busy) {
  submitBtn.disabled = busy;
  submitBtn.textContent = busy ? "Đang xử lý lô CSV…" : "Phân tích lô CSV →";
}

function triggerDownload(filename, content, mimeType) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function loadModel() {
  const generation = ++modelGeneration;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10_000);
  try {
    const model = validateIdentity(await requestJson("/api/v1/model", { signal: controller.signal }));
    if (generation === modelGeneration) {
      const cal = model.calibration.applied ? "đã hiệu chỉnh" : "chưa hiệu chỉnh";
      byId("model-status").textContent = `${model.model_id}, bundle ${model.bundle_id} (${cal})`;
    }
  } catch (error) {
    if (generation === modelGeneration) {
      byId("model-status").textContent = `Metadata mô hình: ${errorMessage(error)}`;
    }
  } finally {
    clearTimeout(timeout);
  }
}

function renderStats(data) {
  const container = byId("batch-stats");
  container.replaceChildren();
  const cards = [
    ["Tổng dòng dữ liệu", String(data.total_rows)],
    ["Dự đoán thành công", String(data.succeeded_rows)],
    ["Dòng lỗi đầu vào", String(data.failed_rows)],
    ["Dòng trống bỏ qua", String(data.blank_lines_ignored)],
  ];
  for (const [label, value] of cards) {
    const card = document.createElement("div");
    card.className = "stat-card";
    const span = document.createElement("span");
    span.className = "stat-label";
    span.textContent = label;
    const strong = document.createElement("strong");
    strong.className = "stat-value";
    strong.textContent = value;
    card.append(span, strong);
    container.append(card);
  }
}

function renderFacets(data) {
  const facets = byId("batch-facets");
  facets.replaceChildren();
  const modes = Object.entries(data.summary.by_inference_mode || {});
  if (!modes.length) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "Chưa có dòng nào suy luận thành công để vẽ biểu đồ phân bố.";
    facets.append(p);
    return;
  }
  const palette = [
    ["NO_SPAM_TOP", "Nghiêng về bình thường", "#0a8465"],
    ["MIXED_EVIDENCE", "Chưa rõ ràng", "#d97706"],
    ["SPAM_TOP", "Nghiêng về spam", "#d91c48"],
  ];
  for (const [modeName, stats] of modes) {
    const box = document.createElement("div");
    box.className = "stat-card";
    const title = document.createElement("strong");
    title.textContent = `Chế độ ${modeName} (${stats.total} dòng hợp lệ)`;
    box.append(title);

    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 100 6");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("class", "facet-bar");
    svg.setAttribute("aria-hidden", "true");
    let offset = 0;
    const legend = document.createElement("p");
    legend.className = "hint";
    const parts = [];
    for (const [stateKey, labelVi, color] of palette) {
      const count = stats.decision_states?.[stateKey] ?? 0;
      const width = stats.total > 0 ? (100 * count) / stats.total : 0;
      if (width > 0) {
        const rect = document.createElementNS(svg.namespaceURI, "rect");
        rect.setAttribute("x", String(offset));
        rect.setAttribute("y", "0");
        rect.setAttribute("width", String(width));
        rect.setAttribute("height", "6");
        rect.setAttribute("fill", color);
        svg.append(rect);
        offset += width;
      }
      parts.push(`${labelVi}: ${count}`);
    }
    legend.textContent = parts.join(", ");
    const labelsLine = document.createElement("p");
    labelsLine.className = "hint";
    labelsLine.textContent = Object.entries(stats.labels || {})
      .map(([k, v]) => `${k}: ${v}`).join(", ");
    box.append(svg, legend, labelsLine);
    facets.append(box);
  }
}

function populateModeFilter(data) {
  filterMode.replaceChildren();
  const allOpt = document.createElement("option");
  allOpt.value = "";
  allOpt.textContent = "Tất cả chế độ";
  filterMode.append(allOpt);
  for (const mode of Object.keys(data.summary.by_inference_mode || {})) {
    const opt = document.createElement("option");
    opt.value = mode;
    opt.textContent = mode;
    filterMode.append(opt);
  }
}

function renderTable() {
  if (!currentData) return;
  const tbody = byId("batch-table-body");
  tbody.replaceChildren();
  const rows = filterAndSortRows(currentData.rows, {
    state: filterState.value,
    mode: filterMode.value,
    sort: sortRows.value,
  });
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 8;
    td.textContent = "Không có dòng nào khớp bộ lọc hiện tại.";
    tr.append(td);
    tbody.append(tr);
    return;
  }
  for (const row of rows) {
    const tr = document.createElement("tr");
    const probsText = row.error_code
      ? "-"
      : [row.p_no_spam, row.p_spam_1, row.p_spam_2, row.p_spam_3]
          .map((v) => `${(v * 100).toFixed(1)}%`)
          .join(" / ");
    const cells = [
      String(row.row_number),
      row.row_id ?? "-",
      row.label ?? "-",
      row.decision_state ?? "LỖI",
      row.spam_probability === null ? "-" : percent(row.spam_probability),
      probsText,
      row.inference_mode ?? "-",
      row.error_code ? `Lỗi: ${row.error_code}` : (row.warnings.join(", ") || "-"),
    ];
    for (const val of cells) {
      const td = document.createElement("td");
      td.textContent = val;
      tr.append(td);
    }
    tbody.append(tr);
  }
}

byId("download-template").addEventListener("click", () => {
  triggerDownload("viettrust-batch-template.csv", BATCH_TEMPLATE_CSV, "text/csv;charset=utf-8");
});

byId("download-csv").addEventListener("click", () => {
  if (!currentData) return;
  triggerDownload("viettrust-batch-results.csv", exportBatchCsv(currentData.rows), "text/csv;charset=utf-8");
});

byId("download-json").addEventListener("click", () => {
  if (!currentData) return;
  triggerDownload(
    "viettrust-batch-results.json",
    JSON.stringify(currentData, null, 2),
    "application/json;charset=utf-8",
  );
});

for (const ctrl of [filterState, filterMode, sortRows]) {
  ctrl.addEventListener("change", renderTable);
}

fileInput.addEventListener("change", () => {
  slot.invalidate();
  currentData = null;
  resultsEl.hidden = true;
  setBusy(false);
  setStatus(fileInput.files?.length ? "Đã chọn tệp CSV. Nhấn Phân tích lô CSV." : "Chọn tệp CSV để bắt đầu.");
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (slot.controller) return;
  const file = fileInput.files?.[0];
  if (!file) {
    setStatus("Hãy chọn một tệp CSV trước khi phân tích.", "error");
    return;
  }
  if (file.size > 1024 * 1024) {
    setStatus("Tệp CSV vượt quá giới hạn 1 MiB.", "error");
    return;
  }
  const ticket = slot.begin();
  setBusy(true);
  resultsEl.hidden = true;
  currentData = null;
  setStatus("Đang xử lý đồng bộ lô CSV trên máy chủ (vui lòng chờ, tối đa 120 giây)…", "loading");
  const timeout = setTimeout(() => { if (slot.current(ticket)) slot.controller?.abort(); }, 130_000);
  try {
    const formData = new FormData();
    formData.append("file", file, file.name);
    const data = validateBatchResponse(await requestJson("/api/v1/batch", {
      method: "POST",
      headers: { Accept: "application/json" },
      body: formData,
      signal: ticket.signal,
    }));
    if (!slot.current(ticket)) return;
    currentData = data;
    renderStats(data);
    renderFacets(data);
    populateModeFilter(data);
    filterState.value = "";
    sortRows.value = "row_asc";
    renderTable();
    byId("batch-version").textContent =
      `${data.model_id}, bundle ${data.bundle_id}, request ${data.request_id} (${data.timing_ms} ms)`;
    resultsEl.hidden = false;
    setStatus(`Hoàn tất: ${data.succeeded_rows}/${data.total_rows} dòng thành công, ${data.failed_rows} dòng lỗi.`, "success");
  } catch (error) {
    if (!slot.current(ticket)) return;
    setStatus(errorMessage(error), "error");
    if (error.status === 503) void loadModel();
  } finally {
    clearTimeout(timeout);
    if (slot.current(ticket)) { slot.finish(ticket); setBusy(false); }
  }
});

void loadModel();
