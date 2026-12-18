import {
  BATCH_TEMPLATE_CSV,
  exportBatchCsv,
  filterAndSortRows,
  validateBatchResponse,
} from "./batch-contract.mjs";
import { WARNINGS, errorMessage, percent, requestJson, RequestSlot, validateIdentity } from "./contract.js";
import { createEl, createSvgEl, triggerReveal } from "./ui-motion.mjs";

const byId = (id) => document.getElementById(id);
const form = byId("batch-form");
const fileInput = byId("batch-file");
const dropzone = byId("batch-dropzone");
const fileMetaEl = byId("batch-file-meta");
const submitBtn = byId("batch-submit");
const statusEl = byId("batch-status");
const resultsEl = byId("batch-results");
const filterState = byId("filter-state");
const filterMode = byId("filter-mode");
const sortRows = byId("sort-rows");
const filterCountEl = byId("batch-filter-count");
const slot = new RequestSlot();

let currentData = null;
let selectedFile = null;
let modelGeneration = 0;

const LABEL_META = Object.freeze({
  "NO-SPAM": { text: "Bình thường", tag: "tag tag-ok" },
  "SPAM-1": { text: "Quảng cáo", tag: "tag tag-context" },
  "SPAM-2": { text: "Giao hàng / Shop", tag: "tag tag-warn" },
  "SPAM-3": { text: "Rác", tag: "tag tag-flag" },
});

const STATE_META = Object.freeze({
  NO_SPAM_TOP: { text: "Nghiêng bình thường", tag: "tag tag-ok" },
  MIXED_EVIDENCE: { text: "Chưa rõ ràng", tag: "tag tag-warn" },
  SPAM_TOP: { text: "Nghiêng spam", tag: "tag tag-flag" },
});

function formatInferenceMode(mode, short = false) {
  if (!mode) return "-";
  if (mode === "review_only") {
    return short ? "Chỉ đọc đánh giá" : "Chế độ chỉ đọc nội dung đánh giá";
  }
  return mode;
}

function formatFileSize(bytes) {
  if (typeof bytes !== "number" || !Number.isFinite(bytes)) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} KB`;
  }
  return `${(bytes / (1024 * 1024)).toLocaleString("vi-VN", { maximumFractionDigits: 2 })} MiB`;
}

function setStatus(text, kind = "idle") {
  statusEl.textContent = text;
  statusEl.dataset.kind = kind;
}

function setBusy(busy) {
  submitBtn.disabled = busy;
  submitBtn.textContent = busy ? "Đang xử lý lô CSV…" : "Phân tích lô CSV →";
}

function updateSelectedFile(file) {
  selectedFile = file || null;
  if (dropzone) dropzone.dataset.hasFile = selectedFile ? "true" : "false";
  if (fileMetaEl) {
    if (selectedFile) {
      fileMetaEl.textContent = `${selectedFile.name} (${formatFileSize(selectedFile.size)})`;
      fileMetaEl.hidden = false;
    } else {
      fileMetaEl.textContent = "";
      fileMetaEl.hidden = true;
    }
  }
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
      byId("model-status").textContent = `Mô hình ${model.model_id}, gói ${model.bundle_id} (${cal})`;
    }
  } catch (error) {
    if (generation === modelGeneration) {
      byId("model-status").textContent = `Trạng thái mô hình: ${errorMessage(error)}`;
    }
  } finally {
    clearTimeout(timeout);
  }
}

function renderStats(data) {
  const container = byId("batch-stats");
  container.replaceChildren();
  const cells = [
    ["Tổng dòng dữ liệu", String(data.total_rows), "Số dòng đọc từ tệp", "ledger-cell"],
    ["Dự đoán thành công", String(data.succeeded_rows), "Đã phân loại 4 nhóm", "ledger-cell ledger-cell--ok"],
    [
      "Dòng lỗi đầu vào",
      String(data.failed_rows),
      "Không đủ điều kiện xử lý",
      data.failed_rows > 0 ? "ledger-cell ledger-cell--flag" : "ledger-cell",
    ],
    ["Dòng trống bỏ qua", String(data.blank_lines_ignored), "Tự động loại bỏ", "ledger-cell"],
  ];
  for (const [label, value, sub, className] of cells) {
    const cell = createEl("div", className);
    cell.append(
      createEl("span", "ledger-label", label),
      createEl("strong", "ledger-value", value),
      createEl("span", "ledger-sub", sub),
    );
    container.append(cell);
  }
}

function renderFacets(data) {
  const facets = byId("batch-facets");
  facets.replaceChildren();
  const modes = Object.entries(data.summary.by_inference_mode || {});
  if (!modes.length) {
    facets.append(createEl("p", "hint", "Chưa có dòng nào suy luận thành công để hiển thị phân bố."));
    return;
  }
  const palette = [
    ["NO_SPAM_TOP", "Nghiêng bình thường", "#0E5A4C", "facet-dot facet-dot--ok"],
    ["MIXED_EVIDENCE", "Chưa rõ ràng", "#C2651C", "facet-dot facet-dot--warn"],
    ["SPAM_TOP", "Nghiêng spam", "#B83A4B", "facet-dot facet-dot--flag"],
  ];

  for (const [modeName, stats] of modes) {
    const card = createEl("div", "facet-card");
    const head = createEl("div", "facet-card-head");
    head.append(
      createEl("span", "facet-title", formatInferenceMode(modeName)),
      createEl("span", "facet-total", `${stats.total.toLocaleString("vi-VN")} dòng hợp lệ`),
    );
    card.append(head);

    const svg = createSvgEl("svg", {
      viewBox: "0 0 100 10",
      preserveAspectRatio: "none",
      class: "facet-bar",
      "aria-hidden": "true",
    });

    let offset = 0;
    const legend = createEl("ul", "facet-legend");
    for (const [stateKey, labelVi, color, dotClass] of palette) {
      const count = stats.decision_states?.[stateKey] ?? 0;
      const ratio = stats.total > 0 ? count / stats.total : 0;
      const width = ratio * 100;
      if (width > 0) {
        svg.append(createSvgEl("rect", {
          x: offset,
          y: 0,
          width,
          height: 10,
          fill: color,
        }));
        offset += width;
      }
      const item = createEl("li", "facet-legend-item");
      item.append(
        createEl("span", dotClass),
        createEl("span", "", `${labelVi}: ${count.toLocaleString("vi-VN")} (${(ratio * 100).toFixed(1)}%)`),
      );
      legend.append(item);
    }

    const classRow = createEl("div", "facet-classes");
    const classEntries = Object.entries(stats.labels || {});
    for (const [labelCode, count] of classEntries) {
      const meta = LABEL_META[labelCode] || { text: labelCode, tag: "tag tag-muted" };
      const pill = createEl("span", meta.tag, `${meta.text}: ${count.toLocaleString("vi-VN")}`);
      pill.setAttribute("title", labelCode);
      classRow.append(pill);
    }

    card.append(svg, legend);
    if (classEntries.length) card.append(classRow);
    facets.append(card);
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
    opt.textContent = formatInferenceMode(mode, true);
    filterMode.append(opt);
  }
}

function buildTagCell(meta, fallbackText, titleText = "") {
  const td = document.createElement("td");
  if (!meta) {
    td.className = "cell-muted";
    td.textContent = fallbackText;
    return td;
  }
  const tag = createEl("span", meta.tag, meta.text);
  if (titleText) tag.setAttribute("title", titleText);
  td.append(tag);
  return td;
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
  if (filterCountEl) {
    filterCountEl.textContent = `Hiển thị ${rows.length.toLocaleString("vi-VN")} / ${currentData.rows.length.toLocaleString("vi-VN")} dòng`;
  }
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 8;
    td.className = "cell-muted";
    td.textContent = "Không có dòng nào khớp bộ lọc hiện tại.";
    tr.append(td);
    tbody.append(tr);
    return;
  }

  for (const row of rows) {
    const tr = document.createElement("tr");

    const numTd = createEl("td", "num-cell", String(row.row_number));
    const idTd = createEl("td", row.row_id ? "mono" : "cell-muted", row.row_id ?? "-");

    const labelMeta = row.label ? (LABEL_META[row.label] || { text: row.label, tag: "tag tag-muted" }) : null;
    const labelTd = buildTagCell(labelMeta, "-", row.label || "");

    const stateMeta = row.error_code
      ? { text: "Lỗi", tag: "tag tag-flag" }
      : (row.decision_state ? (STATE_META[row.decision_state] || { text: row.decision_state, tag: "tag tag-muted" }) : { text: "Lỗi", tag: "tag tag-flag" });
    const stateTd = buildTagCell(stateMeta, "Lỗi", row.decision_state || row.error_code || "");

    const spamTd = createEl(
      "td",
      row.spam_probability === null ? "cell-muted" : "num-cell",
      row.spam_probability === null ? "-" : percent(row.spam_probability),
    );

    const probsText = row.error_code
      ? "-"
      : [row.p_no_spam, row.p_spam_1, row.p_spam_2, row.p_spam_3]
          .map((v) => `${(v * 100).toFixed(1)}%`)
          .join(" / ");
    const probsTd = createEl("td", row.error_code ? "cell-muted" : "probs-cell", probsText);

    const modeTd = createEl("td", "cell-muted", formatInferenceMode(row.inference_mode, true));

    const noteTd = document.createElement("td");
    if (row.error_code) {
      noteTd.className = "cell-error";
      noteTd.textContent = `Lỗi: ${row.error_code}`;
    } else if (row.warnings.length) {
      noteTd.className = "cell-muted";
      noteTd.textContent = row.warnings.map((w) => WARNINGS[w] || w).join("; ");
    } else {
      noteTd.className = "cell-muted";
      noteTd.textContent = "-";
    }

    tr.append(numTd, idTd, labelTd, stateTd, spamTd, probsTd, modeTd, noteTd);
    tbody.append(tr);
  }
}

function handleFilePicked(file) {
  slot.invalidate();
  currentData = null;
  resultsEl.hidden = true;
  setBusy(false);
  updateSelectedFile(file);
  if (file) {
    setStatus(`Đã chọn tệp ${file.name} (${formatFileSize(file.size)}). Nhấn «Phân tích lô CSV» để tiếp tục.`);
  } else {
    setStatus("Chọn tệp CSV để bắt đầu.");
  }
}

if (dropzone) {
  dropzone.addEventListener("dragenter", (event) => {
    event.preventDefault();
    dropzone.dataset.dragging = "true";
  });
  dropzone.addEventListener("dragover", (event) => {
    event.preventDefault();
    dropzone.dataset.dragging = "true";
  });
  dropzone.addEventListener("dragleave", (event) => {
    if (!event.relatedTarget || !dropzone.contains(event.relatedTarget)) {
      dropzone.dataset.dragging = "false";
    }
  });
  dropzone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropzone.dataset.dragging = "false";
    const file = event.dataTransfer?.files?.[0] || null;
    if (!file) return;
    try {
      const dt = new DataTransfer();
      dt.items.add(file);
      fileInput.files = dt.files;
    } catch {
      // Fallback relies on selectedFile state when fileInput.files is read-only.
    }
    handleFilePicked(file);
  });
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
  handleFilePicked(fileInput.files?.[0] || null);
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (slot.controller) return;
  const file = fileInput.files?.[0] || selectedFile;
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
    triggerReveal(resultsEl);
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
