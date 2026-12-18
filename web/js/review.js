import { LABELS, STATES, WARNINGS, EXAMPLES, EXPLANATION_TARGETS, EXPLANATION_REASONS,
  codepoints, percent, formatExplanationWord, signedDelta, validateIdentity, validatePrediction,
  validateExplanation, requestJson, errorMessage, RequestSlot } from "./contract.js";
import { triggerReveal } from "./ui-motion.mjs";

const byId = (id) => document.getElementById(id);
const productTab = globalThis.window?.opener;
if (productTab) {
  function receiveDraft(event) {
    if (event.origin !== location.origin || event.source !== productTab ||
        event.data?.type !== "viettrust-review-draft" || typeof event.data.text !== "string") return;
    window.removeEventListener("message", receiveDraft);
    window.opener = null;
    byId("review").value = event.data.text;
    byId("review").dispatchEvent(new Event("input"));
  }
  window.addEventListener("message", receiveDraft);
  productTab.postMessage({ type: "viettrust-review-ready" }, location.origin);
}
const form = byId("review-form");
const review = byId("review");
const description = byId("description");
const category = byId("category");
const result = byId("result");
const emptyState = byId("review-empty");
const status = byId("status");
const button = byId("analyze");
const explainBtn = byId("explain-btn");
const traceToggle = byId("include-trace");
const traceWrap = byId("review-trace-wrap");
const traceStagesEl = byId("review-trace-stages");
const openTraceBtn = byId("open-review-trace");
const slot = new RequestSlot();
const explainSlot = new RequestSlot();
let modelGeneration = 0;
let lastTrace = null;

function setEmptyVisible(visible) {
  if (emptyState) emptyState.hidden = !visible;
}

function busy(value) {
  button.disabled = value;
  button.textContent = value ? "Đang phân tích…" : "Phân tích review →";
  explainBtn.disabled = value;
  byId("output").setAttribute("aria-busy", String(value));
}

function explainBusy(value) {
  explainBtn.disabled = value;
  explainBtn.textContent = value ? "Đang giải thích…" : "Giải thích dự đoán";
  byId("output").setAttribute("aria-busy", String(value));
}

function resetTrace() {
  lastTrace = null;
  if (traceWrap) traceWrap.hidden = true;
  if (traceStagesEl) traceStagesEl.replaceChildren();
}

function resetExplanation() {
  explainSlot.invalidate();
  explainBusy(false);
  byId("explain-body").hidden = true;
  byId("explain-banner").hidden = true;
  byId("explain-banner").textContent = "";
  byId("explain-visual").hidden = true;
  byId("explain-meta").textContent = "";
  byId("explain-text").replaceChildren();
  byId("explain-pos").replaceChildren();
  byId("explain-neg").replaceChildren();
  byId("explain-status").textContent = "Nhấn «Giải thích dự đoán» để che thử từng từ và đo mức thay đổi xác suất của mô hình (tối đa 128 từ).";
  byId("explain-status").dataset.kind = "idle";
}

function message(text, kind = "idle") {
  status.textContent = text;
  status.dataset.kind = kind;
}

function edited() {
  slot.invalidate();
  busy(false);
  resetExplanation();
  resetTrace();
  result.hidden = true;
  setEmptyVisible(true);
  review.removeAttribute("aria-invalid");
  byId("review-error").textContent = "";
  byId("count").textContent = `${codepoints(review.value).toLocaleString("vi-VN")} ký tự`;
  message("Nội dung đã thay đổi. Nhấn «Phân tích review» để xem kết quả mới.");
}

for (const field of [review, description, category]) field.addEventListener("input", edited);
for (const example of document.querySelectorAll("[data-example]")) {
  example.addEventListener("click", () => {
    review.value = EXAMPLES[Number(example.dataset.example)];
    edited();
    review.focus();
  });
}

if (openTraceBtn) {
  openTraceBtn.addEventListener("click", () => {
    if (!lastTrace) return;
    const tab = window.open("/explore.html", "_blank");
    if (!tab) {
      message("Trình duyệt đã chặn mở trình theo dõi luồng xử lý.", "error");
      return;
    }
    function sendTrace(event) {
      if (event.origin !== location.origin || event.source !== tab || event.data?.type !== "viettrust-explore-ready") return;
      window.removeEventListener("message", sendTrace);
      tab.postMessage({ type: "viettrust-actual-trace", trace: lastTrace, title: "Kiểm tra một đánh giá" }, location.origin);
    }
    window.addEventListener("message", sendTrace);
    window.setTimeout(() => window.removeEventListener("message", sendTrace), 10_000);
  });
}

function renderTrace(trace) {
  if (!traceWrap || !traceStagesEl || !trace || !Array.isArray(trace.stages)) {
    resetTrace();
    return;
  }
  lastTrace = trace;
  traceStagesEl.replaceChildren();
  if (trace.timing_note) {
    const note = document.createElement("p");
    note.className = "hint";
    note.textContent = trace.timing_note;
    traceStagesEl.append(note);
  }
  for (const stage of trace.stages) {
    const item = document.createElement("div");
    item.className = "trace-stage-item";
    item.setAttribute("data-status", stage.status);
    const title = document.createElement("span");
    title.className = "trace-stage-title";
    title.textContent = stage.label;
    const statusVi = stage.status === "completed" ? "Hoàn thành" : stage.status === "skipped" ? "Bỏ qua" : stage.status;
    const durText = stage.duration_ms === null || stage.duration_ms === undefined
      ? "tích hợp (không đo riêng)"
      : `${stage.duration_ms} ms`;
    const meta = document.createElement("span");
    meta.className = "trace-stage-meta mono";
    meta.textContent = `${statusVi}, ${durText}`;
    const summary = document.createElement("span");
    summary.className = "trace-stage-summary";
    summary.textContent = stage.summary;
    item.append(title, meta, summary);
    traceStagesEl.append(item);
  }
  traceWrap.hidden = false;
}

async function loadModel() {
  const generation = ++modelGeneration;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10000);
  try {
    const model = validateIdentity(await requestJson("/api/v1/model", { signal: controller.signal }));
    if (generation === modelGeneration) {
      byId("model-status").textContent = modelStatus(model);
    }
  } catch (error) {
    if (generation === modelGeneration) byId("model-status").textContent = `Trạng thái mô hình: ${errorMessage(error)}`;
  } finally { clearTimeout(timeout); }
}

function modelStatus(value) {
  const calibration = value.calibration.applied ? "đã hiệu chỉnh" : "chưa hiệu chỉnh";
  return `Mô hình ${value.model_id}, gói ${value.bundle_id} (chỉ dùng review, ${calibration})`;
}

function render(value) {
  const p = value.prediction;
  const headline = byId("headline");
  headline.textContent = STATES[p.decision_state] + (p.decision_state === "SPAM_TOP" ? LABELS[p.label][0].toLocaleLowerCase("vi") : "");
  headline.dataset.state = p.decision_state;
  const outcomeBanner = byId("outcome-banner");
  if (outcomeBanner) outcomeBanner.dataset.state = p.decision_state;
  byId("state-explanation").textContent = p.decision_state === "MIXED_EVIDENCE"
    ? "NO-SPAM là lớp đơn có xác suất cao nhất, nhưng tổng xác suất của ba loại spam lớn hơn 50%. Hãy xem toàn bộ phân phối; đây là tín hiệu hỗ trợ, không phải kết luận."
    : "Trạng thái mô tả phân bố xác suất, không phải mức tin cậy hoặc ngưỡng kiểm duyệt đã được kiểm định.";
  const predictedLabel = byId("predicted-label");
  predictedLabel.textContent = `${LABELS[p.label][0]} (${p.label})`;
  predictedLabel.dataset.label = p.label;
  byId("label-definition").textContent = LABELS[p.label][1];

  const probList = byId("probabilities");
  probList.replaceChildren();
  for (const [label, [name]] of Object.entries(LABELS)) {
    const row = document.createElement("div");
    row.className = "probability-row";
    row.dataset.top = String(label === p.label);
    const heading = document.createElement("div");
    heading.className = "bar-heading";
    const labelGroup = document.createElement("span");
    labelGroup.className = "prob-label-group";
    const caption = document.createElement("span");
    caption.className = "prob-name";
    caption.textContent = name;
    const code = document.createElement("span");
    code.className = "prob-code";
    code.textContent = label;
    labelGroup.append(caption, code);
    const number = document.createElement("strong");
    number.className = "prob-pct";
    number.textContent = percent(p.probabilities[label]);
    const bar = document.createElement("progress");
    bar.max = 1;
    bar.value = p.probabilities[label];
    bar.dataset.label = label;
    bar.setAttribute("aria-label", `${name} (${label}): ${percent(p.probabilities[label])}`);
    heading.append(labelGroup, number);
    row.append(heading, bar);
    probList.append(row);
  }

  byId("spam-probability").textContent = percent(p.spam_probability);
  byId("inference-mode").textContent = "Chế độ suy luận: chỉ dùng nội dung đánh giá.";
  byId("calibration").textContent = value.calibration.applied
    ? `Đã hiệu chỉnh xác suất trên Dev (T = ${value.calibration.temperature.toFixed(6)}).`
    : "Chưa hiệu chỉnh xác suất (M1 thử nghiệm, chưa đánh giá Test).";

  const warningsEl = byId("warnings");
  warningsEl.replaceChildren();
  for (const warning of value.warnings) {
    const item = document.createElement("li");
    item.textContent = WARNINGS[warning] || `Cảnh báo từ API: ${warning}`;
    warningsEl.append(item);
  }
  const warningsWrap = byId("warnings-wrap");
  if (warningsWrap) warningsWrap.hidden = value.warnings.length === 0;

  const techDetails = byId("tech-details");
  if (techDetails) {
    if (!value.calibration.applied) {
      techDetails.setAttribute("open", "");
    } else {
      techDetails.removeAttribute("open");
    }
  }

  byId("result-version").textContent = `${value.model_id}, bundle ${value.bundle_id}, request ${value.request_id}`;
  modelGeneration += 1;
  byId("model-status").textContent = modelStatus(value);
  setEmptyVisible(false);
  const wasHidden = result.hidden;
  result.hidden = false;
  if (wasHidden) triggerReveal(result);
  if (value.trace) renderTrace(value.trace);
}

function renderAttributionList(targetEl, items, emptyText) {
  targetEl.replaceChildren();
  if (!items.length) {
    const empty = document.createElement("li");
    empty.className = "hint";
    empty.textContent = emptyText;
    targetEl.append(empty);
    return;
  }
  for (const item of items) {
    const row = document.createElement("li");
    const word = document.createElement("span");
    word.className = "attr-word";
    word.textContent = formatExplanationWord(item.word);
    const delta = document.createElement("strong");
    delta.className = item.delta >= 0 ? "delta-pos" : "delta-neg";
    delta.textContent = signedDelta(item.delta);
    row.append(word, " ", delta);
    targetEl.append(row);
  }
}

function renderExplanation(exp) {
  const targetName = EXPLANATION_TARGETS[exp.target] || exp.target;
  byId("explain-meta").textContent =
    `Mục tiêu: ${targetName}. Xác suất nền: ${percent(exp.baseline_probability)}. Đã đánh giá ${exp.evaluated_words}/${exp.eligible_words} từ.`;
  const banner = byId("explain-banner");
  const visual = byId("explain-visual");
  const explainBody = byId("explain-body");
  if (exp.status === "unavailable") {
    banner.textContent = EXPLANATION_REASONS[exp.reason]
      || `Giải thích tạm thời không khả dụng (${exp.reason || "không rõ lý do"}). Kết quả dự đoán phía trên vẫn hợp lệ.`;
    banner.hidden = false;
    visual.hidden = true;
    explainBody.hidden = false;
    triggerReveal(explainBody);
    byId("explain-status").textContent = "Giải thích không khả dụng cho lượt này; kết quả dự đoán vẫn giữ nguyên.";
    byId("explain-status").dataset.kind = "idle";
    return;
  }
  if (exp.status === "partial") {
    banner.textContent = `Đánh giá dài hơn giới hạn 128 từ. Chỉ ${exp.evaluated_words}/${exp.eligible_words} từ đầu tiên được đánh giá.`;
    banner.hidden = false;
  } else {
    banner.hidden = true;
    banner.textContent = "";
  }

  const byIndex = new Map();
  let maxAbs = 0;
  for (const item of [...exp.top_positive, ...exp.top_negative]) {
    byIndex.set(item.word_index, item);
    if (Math.abs(item.delta) > maxAbs) maxAbs = Math.abs(item.delta);
  }
  const textEl = byId("explain-text");
  textEl.replaceChildren();
  const units = exp.display_text ? exp.display_text.split(/\s+/).filter(Boolean) : [];
  for (let i = 0; i < units.length; i += 1) {
    if (i > 0) textEl.append(" ");
    const span = document.createElement("span");
    const displayWord = formatExplanationWord(units[i]);
    const hit = byIndex.get(i);
    if (hit) {
      const positive = hit.delta >= 0;
      const ratio = maxAbs > 0 ? Math.abs(hit.delta) / maxAbs : 0;
      const level = ratio >= 0.67 ? "3" : ratio >= 0.34 ? "2" : "1";
      span.className = positive ? "tok tok-pos" : "tok tok-neg";
      span.dataset.level = level;
      const sign = document.createElement("span");
      sign.className = "tok-sign";
      sign.setAttribute("aria-hidden", "true");
      sign.textContent = positive ? "+" : "−";
      const label = document.createElement("span");
      label.textContent = displayWord;
      span.append(sign, label);
      span.setAttribute("title", `${displayWord}: ${signedDelta(hit.delta)}`);
      span.setAttribute("aria-label", `${displayWord}, ảnh hưởng ${signedDelta(hit.delta)}`);
    } else {
      span.className = "tok";
      span.textContent = displayWord;
    }
    textEl.append(span);
  }
  renderAttributionList(byId("explain-pos"), exp.top_positive, "Không có từ làm tăng xác suất mục tiêu.");
  renderAttributionList(byId("explain-neg"), exp.top_negative, "Không có từ làm giảm xác suất mục tiêu.");
  visual.hidden = false;
  explainBody.hidden = false;
  triggerReveal(explainBody);
  byId("explain-status").textContent = exp.status === "partial"
    ? "Đã hoàn tất giải thích một phần (128 từ đầu)."
    : "Đã hoàn tất giải thích theo từng từ.";
  byId("explain-status").dataset.kind = "success";
}

function buildPayload() {
  if (!review.value.trim()) {
    review.setAttribute("aria-invalid", "true");
    byId("review-error").textContent = "Hãy nhập nội dung đánh giá.";
    message("Chưa có nội dung để phân tích.", "error");
    review.focus();
    return null;
  }
  if (codepoints(description.value) > 20000) {
    message("Mô tả vượt quá 20.000 Unicode code point. Hãy rút ngắn mô tả.", "error");
    description.focus();
    return null;
  }
  return {
    review_text: review.value,
    product_description: description.value || null,
    product_category: category.value || null,
  };
}

explainBtn.addEventListener("click", async () => {
  if (explainSlot.controller || slot.controller) return;
  const payload = buildPayload();
  if (!payload) return;
  const ticket = explainSlot.begin();
  explainBusy(true);
  byId("explain-status").textContent = "Đang tính giải thích theo từng từ (có thể mất vài giây)…";
  byId("explain-status").dataset.kind = "loading";
  const timeout = setTimeout(() => { if (explainSlot.current(ticket)) explainSlot.controller?.abort(); }, 35000);
  try {
    const value = validateExplanation(await requestJson("/api/v1/explain", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), signal: ticket.signal,
    }));
    if (!explainSlot.current(ticket)) return;
    render(value);
    renderExplanation(value.explanation);
  } catch (error) {
    if (!explainSlot.current(ticket)) return;
    byId("explain-status").textContent = `Không thể tạo giải thích: ${errorMessage(error)}`;
    byId("explain-status").dataset.kind = "error";
    if (error.status === 503) void loadModel();
  } finally {
    clearTimeout(timeout);
    if (explainSlot.current(ticket)) { explainSlot.finish(ticket); explainBusy(false); }
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (slot.controller) return;
  resetExplanation();
  resetTrace();
  result.hidden = true;
  setEmptyVisible(true);
  const payload = buildPayload();
  if (!payload) return;
  const ticket = slot.begin();
  busy(true);
  message("Đang phân tích bằng mô hình. Vui lòng chờ…", "loading");
  const timeout = setTimeout(() => { if (slot.current(ticket)) slot.controller?.abort(); }, 40000);
  try {
    const url = traceToggle?.checked === true ? "/api/v1/analyze?include_trace=1" : "/api/v1/analyze";
    const value = validatePrediction(await requestJson(url, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), signal: ticket.signal,
    }));
    if (!slot.current(ticket)) return;
    render(value);
    message("Đã phân tích. Hãy đọc cả bốn xác suất và lưu ý bên dưới.", "success");
    byId("headline").focus();
  } catch (error) {
    if (!slot.current(ticket)) return;
    message(errorMessage(error), "error");
    if (error.status === 503) void loadModel();
  } finally {
    clearTimeout(timeout);
    if (slot.current(ticket)) { slot.finish(ticket); busy(false); }
  }
});

void loadModel();
