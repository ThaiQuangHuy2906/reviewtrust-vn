import { buckets, parseReviewCsv } from "./product-contract.mjs";
import { errorMessage, requestJson, RequestSlot, validateIdentity, WARNINGS } from "./contract.js";

const get = (id) => document.getElementById(id);
const form = get("product-form");
const report = get("product-report");
const status = get("product-status");
const modelStatus = get("model-status");
const modelStatusElement = get("model-status");
const button = form.querySelector("button[type=submit]");
const importPanel = get("import-panel");
const importForm = get("import-form");
const importUrl = get("import-url");
const importBtn = get("import-btn");
const importStatus = get("import-status");
const importNotice = get("import-notice");
const slot = new RequestSlot();
const importSlot = new RequestSlot();
let modelGeneration = 0;
const warningText = {
  M1_UNCALIBRATED_SMOKE: "Bản thử nghiệm dùng M1, xác suất chưa hiệu chỉnh.",
  CONTEXT_NOT_USED_M1: "M1 chỉ đọc review và bỏ qua ngữ cảnh sản phẩm.",
  CONTEXT_MISSING: "Thiếu mô tả sản phẩm. ReviewGuard chỉ đọc review.",
  CONTEXT_UNUSABLE_AFTER_PREPROCESSING: "Mô tả sản phẩm trống sau khi chuẩn hóa. ReviewGuard chỉ đọc review.",
  CONTEXT_MODEL_NOT_DEPLOYED: "ReviewGuard chạy ở chế độ chỉ đọc review.",
  FEW_USABLE_REVIEWS: "Có ít hơn 5 review dùng để tổng hợp.",
  HIGH_FILTER_SHARE: "Hơn một nửa review hợp lệ được tách khỏi phần tổng hợp.",
  ASPECT_MODEL_UNVALIDATED_CATEGORY: "Mô hình khía cạnh chưa được kiểm định cho danh mục này",
  CONTEXT_NOT_CHECKED: "Chưa kiểm tra review có khớp sản phẩm không (không nhận ra loại sản phẩm từ tên hoặc mô tả).",
  NO_CLAIMS: "Không có điểm mạnh/yếu nào được ít nhất 2 review cùng nêu",
  REVIEW_TRUNCATED: WARNINGS.REVIEW_TRUNCATED,
};
const itemErrors = {
  INVALID_TYPE: "Nội dung phải là văn bản.",
  TEXT_TOO_LONG: "Review vượt quá 3.000 ký tự sau tiền xử lý.",
  EMPTY_REVIEW: "Review trống sau tiền xử lý.",
};
const matchReasons = {
  TYPE_MENTIONED: "Có nhắc loại sản phẩm",
  COMPATIBLE_ASPECT: "Có khía cạnh phù hợp",
  OTHER_PRODUCT_TYPE: "Có nhắc loại sản phẩm khác",
  INCOMPATIBLE_ASPECT: "Có khía cạnh không phù hợp",
  NO_SIGNAL: "Chưa đủ dấu hiệu",
  PRODUCT_TYPE_UNKNOWN: "Chưa nhận ra loại sản phẩm",
};
const samples = [
  { name: "Điện thoại Mẫu A", description: "Điện thoại có pin dung lượng cao.",
    reviews: ["Pin dùng rất tốt, dùng từ sáng tới tối vẫn còn pin.", "Pin tốt và dùng thoải mái cả ngày.",
      "Pin yếu, mau hết pin sau khi sạc.", "Pin không tốt, chỉ dùng được vài tiếng.",
      "Màn hình đẹp, màu sắc rõ ràng.", "Màn hình đẹp và sắc nét khi xem phim.",
      "Màn hình không đẹp, màu bị nhạt khi nhìn nghiêng.", "Màn hình xấu và bị nhòe khi đọc chữ."] },
  { name: "Laptop Mẫu B", description: "Laptop nhỏ gọn.",
    reviews: ["Máy chạy mượt, bàn phím ổn.", "Máy chạy mượt khi làm việc.", "Shop giao hàng nhanh."] },
  { name: "Tai nghe Mẫu C", description: "Tai nghe không dây.",
    reviews: ["Pin tốt, nghe cả chiều.", "Pin tốt, ít phải sạc.", "Âm thanh chưa tốt."] },
];

const isRecord = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const isNonNegativeInt = (value) => typeof value === "number" && Number.isInteger(value) && value >= 0;

function validateProductResponse(data) {
  if (
    !isRecord(data)
    || typeof data.bundle_id !== "string" || !data.bundle_id
    || !isRecord(data.product) || !isRecord(data.versions)
    || !isRecord(data.counts) || !isNonNegativeInt(data.counts.valid) || data.counts.valid < 1
    || !isNonNegativeInt(data.counts.submitted) || data.counts.submitted < data.counts.valid
    || !Object.keys(buckets).every((key) => isNonNegativeInt(data.counts[key]))
    || !isRecord(data.guard_classes)
    || !Array.isArray(data.warnings) || !data.warnings.every((item) => typeof item === "string")
    || !Array.isArray(data.strengths) || !Array.isArray(data.weaknesses)
    || !Array.isArray(data.aspects)
    || !isRecord(data.service) || !Array.isArray(data.service.strengths) || !Array.isArray(data.service.weaknesses)
    || !Array.isArray(data.reviews) || !Array.isArray(data.errors)
  ) {
    throw new Error("INVALID_RESPONSE");
  }
  return data;
}

function modelFooterText(model) {
  const models = model.insight_model_id ? `${model.model_id} + ${model.insight_model_id}` : model.model_id;
  const calibration = model.calibration.applied ? "đã hiệu chỉnh" : "chưa hiệu chỉnh";
  return `VietTrust · ${models} · bundle ${model.bundle_id} · ${calibration}`;
}

function setFooterStatus(text) {
  if (modelStatusElement) modelStatusElement.textContent = text;
}

async function loadModel() {
  const generation = ++modelGeneration;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 10_000);
  try {
    const model = validateIdentity(await requestJson("/api/v1/model", { signal: controller.signal }));
    if (generation === modelGeneration) {
      setFooterStatus(modelFooterText(model));
      if (importPanel) importPanel.hidden = model.capabilities?.product_import !== true;
    }
  } catch (error) {
    if (generation === modelGeneration) {
      setFooterStatus(`Metadata mô hình: ${errorMessage(error)}`);
      if (importPanel) importPanel.hidden = true;
    }
  } finally {
    clearTimeout(timeout);
  }
}

function node(tag, text) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  return element;
}

function section(title) {
  const element = node("section");
  element.className = "panel";
  element.append(node("h2", title));
  report.append(element);
  return element;
}

function drawClaims(parent, title, claims, originals, empty = "Chưa có nhận định.") {
  parent.append(node("h3", title));
  for (const claim of claims) {
    const card = node("div");
    card.className = "claim-card";
    const direction = claim.polarity === "POSITIVE" ? "tích cực" : "tiêu cực";
    const count = `${claim.count}/${claim.support} review`;
    const percent = claim.support >= 10 ? ` (${Math.round(100 * claim.count / claim.support)}%)` : "";
    card.append(node("p", `${claim.aspect_vi}: ${count} có nhận xét ${direction}${percent}`));
    for (const badge of [claim.mixed && "Ý kiến trái chiều", claim.warnings.includes("LOW_SUPPORT") && "Ít dữ liệu"]) {
      if (!badge) continue;
      const element = node("span", badge);
      element.className = "claim-badge";
      card.append(element);
    }
    const details = node("details");
    details.append(node("summary", "Xem bằng chứng"));
    for (const item of claim.evidence.slice(0, 3)) {
      const original = originals.get(item.review_id) ?? "";
      const position = original.indexOf(item.clause);
      const evidence = node("p", `${item.review_id} · `);
      if (position < 0 || original.indexOf(item.clause, position + 1) >= 0) evidence.append(node("mark", item.clause));
      else evidence.append(original.slice(0, position), node("mark", item.clause), original.slice(position + item.clause.length));
      details.append(evidence);
    }
    card.append(details);
    parent.append(card);
  }
  if (!claims.length && empty) parent.append(node("p", empty));
}

function addFilter(parent, label, values, empty) {
  const input = node("select");
  input.setAttribute("aria-label", label);
  for (const [value, title] of [["", empty], ...values]) {
    const option = node("option", title);
    option.value = value;
    input.append(option);
  }
  parent.append(input);
  return input;
}

function render(data, rows) {
  if (modelStatus) {
    modelStatus.textContent = `${data.versions.guard_model_id} + ${data.versions.insight_model_id} · bundle ${data.bundle_id}`;
  }
  const originals = new Map(rows.map((row, i) => [row.review_id ?? `r${i + 1}`, row.text]));
  report.replaceChildren();
  report.hidden = false;
  const header = section(data.product.name || "Báo cáo sản phẩm");
  header.append(node("p", `${data.product.category} · ${data.counts.valid} hợp lệ / ${data.counts.submitted} đã gửi`));
  header.append(node("small", `${Object.values(data.versions).join(" · ")} · ${data.bundle_id}`));
  header.append(node("p", "Báo cáo tổng hợp từ các review bạn cung cấp, sau khi mô hình học máy phân loại và phân tích từng review. Đây không phải kiểm định chất lượng sản phẩm hay xác minh người mua; mỗi nhận định đều kèm review làm bằng chứng để bạn tự kiểm tra."));
  const quality = section("Chất lượng review");
  const bar = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  bar.setAttribute("viewBox", "0 0 100 4");
  bar.setAttribute("aria-hidden", "true");
  let offset = 0;
  const legend = node("ul");
  for (const [bucket, label] of Object.entries(buckets)) {
    const count = data.counts[bucket];
    const width = 100 * count / data.counts.valid;
    const segment = document.createElementNS(bar.namespaceURI, "rect");
    segment.setAttribute("x", String(offset));
    segment.setAttribute("width", String(width));
    segment.setAttribute("height", "4");
    segment.setAttribute("class", `bucket-${bucket}`);
    bar.append(segment);
    offset += width;
    legend.append(node("li", `${label} · ${count}`));
  }
  quality.append(bar, legend);
  quality.append(node("p", Object.entries(data.guard_classes).map(([key, count]) => `${key} · ${count}`).join(" | ")));
  for (const warning of data.warnings.filter((item) => item !== "NO_CLAIMS")) {
    quality.append(node("p", warningText[warning] ?? warning));
  }
  if (data.versions.relevance_mode === "display_only") {
    quality.append(node("p", "MatchGate chỉ hiển thị cờ tham khảo. Review có cờ vẫn giữ nguyên nhóm."));
  }
  const mismatches = data.reviews.filter((review) => review.match?.status === "MISMATCH");
  if (mismatches.length) {
    const details = node("details");
    details.append(node("summary", "Có thể nói về sản phẩm khác"));
    details.append(node("p", "Đây là kiểm tra tự động theo loại sản phẩm, không phải kết luận review gian lận"));
    for (const review of mismatches) {
      const item = node("p", `${review.review_id} · ${matchReasons[review.match.reason]} `);
      if (review.match.evidence) item.append(node("mark", review.match.evidence));
      details.append(item);
    }
    quality.append(details);
  }
  const claims = section("Nhận định về sản phẩm");
  const noClaims = data.warnings.includes("NO_CLAIMS");
  if (noClaims) claims.append(node("p", warningText.NO_CLAIMS));
  else {
    drawClaims(claims, "Điểm mạnh", data.strengths, originals);
    drawClaims(claims, "Điểm yếu", data.weaknesses, originals);
  }
  const aspects = section("Theo khía cạnh");
  const tableWrapper = node("div");
  tableWrapper.className = "aspect-table";
  const table = node("table");
  const headings = node("tr");
  for (const heading of ["Khía cạnh", "Tích cực", "Trung tính", "Tiêu cực", "Review"]) headings.append(node("th", heading));
  table.append(headings);
  for (const aspect of data.aspects) {
    const row = node("tr");
    row.append(node("th", aspect.aspect_vi));
    for (const key of ["positive", "neutral", "negative"]) {
      const percent = aspect.support >= 10 ? ` (${Math.round(100 * aspect[key] / aspect.support)}%)` : "";
      row.append(node("td", `${aspect[key]}${percent}`));
    }
    row.append(node("td", aspect.support));
    table.append(row);
  }
  tableWrapper.append(table);
  aspects.append(tableWrapper);
  const service = section("Dịch vụ và người bán");
  service.append(node("p", `${data.service.reviews} review · ${data.service.ser_acc_positive} tích cực · ${data.service.ser_acc_negative} tiêu cực`));
  drawClaims(service, "Điểm mạnh", data.service.strengths, originals);
  drawClaims(service, "Điểm yếu", data.service.weaknesses, originals);
  const all = section("Tất cả review");
  const filters = node("div");
  filters.className = "product-filters";
  const codes = (values) => [...new Set(values.filter(Boolean))].sort().map((value) => [value, value]);
  const bucket = addFilter(filters, "Lọc theo nhóm review", Object.entries(buckets), "Tất cả nhóm");
  const label = addFilter(filters, "Lọc theo nhãn", codes(data.reviews.map((r) => r.label)), "Tất cả nhãn");
  const state = addFilter(filters, "Lọc theo trạng thái", codes(data.reviews.map((r) => r.decision_state)), "Tất cả trạng thái");
  const match = addFilter(filters, "Lọc theo MatchGate", codes(data.reviews.map((r) => r.match?.status)), "Tất cả cờ MatchGate");
  const pair = addFilter(filters, "Lọc theo cặp khía cạnh và sắc thái",
    codes(data.reviews.flatMap((r) => r.pairs.map((item) => item.pair))), "Tất cả cặp khía cạnh");
  const list = node("ul");
  function drawReviews() {
    list.replaceChildren();
    for (const review of data.reviews.filter((item) =>
      (!bucket.value || item.bucket === bucket.value) &&
      (!label.value || item.label === label.value) &&
      (!state.value || item.decision_state === state.value) &&
      (!match.value || item.match?.status === match.value) &&
      (!pair.value || item.pairs.some((entry) => entry.pair === pair.value)))) {
      const item = node("li");
      const excerpt = node("details");
      excerpt.append(node("summary", `${review.review_id} · ${buckets[review.bucket]} · ${review.label} · ${review.decision_state}`));
      excerpt.append(node("p", originals.get(review.review_id)));
      if (review.match) excerpt.append(node("p", `${review.match.status} · ${matchReasons[review.match.reason]}`));
      for (const pair of review.pairs) excerpt.append(node("p", `${pair.pair} · ${pair.clause}`));
      const open = node("button", "Mở trong trang kiểm tra review");
      open.type = "button";
      open.addEventListener("click", () => {
        const tab = window.open("/review.html", "_blank");
        if (!tab) {
          status.textContent = "Trình duyệt đã chặn mở trang kiểm tra review.";
          return;
        }
        function sendDraft(event) {
          if (event.origin !== location.origin || event.source !== tab ||
              event.data?.type !== "viettrust-review-ready") return;
          window.removeEventListener("message", sendDraft);
          tab.postMessage({ type: "viettrust-review-draft", text: originals.get(review.review_id) }, location.origin);
        }
        window.addEventListener("message", sendDraft);
        window.setTimeout(() => window.removeEventListener("message", sendDraft), 10_000);
      });
      excerpt.append(open);
      item.append(excerpt);
      list.append(item);
    }
    if (!list.childElementCount) list.append(node("li", "Không có review khớp bộ lọc."));
    if (!Array.from(filters.children).some((filter) => filter.value)) {
      for (const error of data.errors) {
        list.append(node("li", `${error.review_id} · ${itemErrors[error.code] ?? error.code}`));
      }
    }
  }
  filters.addEventListener("change", drawReviews);
  drawReviews();
  all.append(filters, list);
}

function validateImportResponse(data) {
  if (
    !isRecord(data)
    || !isRecord(data.product)
    || !Array.isArray(data.reviews) || !data.reviews.length
    || !data.reviews.every((item) => isRecord(item) && typeof item.text === "string")
    || typeof data.notice !== "string"
  ) {
    throw new Error("INVALID_RESPONSE");
  }
  return data;
}

function resetReport() {
  slot.invalidate();
  button.disabled = false;
  report.replaceChildren();
  report.hidden = true;
  report.removeAttribute("aria-busy");
  status.textContent = "";
}

function cancelImport() {
  if (importSlot.controller && importStatus) importStatus.textContent = "";
  importSlot.invalidate();
  if (importBtn) {
    importBtn.disabled = false;
    importBtn.textContent = "Nhập từ Tiki";
  }
}

function clearImportNotice() {
  if (importNotice) {
    importNotice.textContent = "";
    importNotice.hidden = true;
  }
  if (importStatus) importStatus.textContent = "";
}

form.addEventListener("input", (event) => {
  resetReport();
  cancelImport();
  const csv = get("csv");
  if (event.target === get("reviews")) {
    clearImportNotice();
  } else if (event.target === csv && importNotice && importStatus) {
    importNotice.hidden = csv.files.length > 0 || !importNotice.textContent;
    importStatus.textContent = "";
  }
});

if (importForm && importUrl && importBtn && importStatus && importNotice) {
  importUrl.addEventListener("input", () => {
    cancelImport();
    importStatus.textContent = "";
  });
  importForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const rawUrl = importUrl.value.trim();
    if (!rawUrl) {
      importStatus.textContent = "Hãy dán liên kết sản phẩm Tiki (https://tiki.vn/...).";
      return;
    }
    const ticket = importSlot.begin();
    if (!ticket) return;
    importBtn.disabled = true;
    importBtn.textContent = "Đang nhập…";
    importStatus.textContent = "Đang lấy thông tin sản phẩm và review từ Tiki…";
    const timeout = setTimeout(() => { if (importSlot.current(ticket)) importSlot.controller?.abort(); }, 30_000);
    try {
      const data = validateImportResponse(await requestJson("/api/v1/product/import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_url: rawUrl }),
        signal: ticket.signal,
      }));
      if (!importSlot.current(ticket)) return;
      resetReport();
      get("name").value = typeof data.product.name === "string" ? data.product.name : "";
      get("description").value = typeof data.product.description === "string" ? data.product.description : "";
      const categorySelect = get("category");
      const targetCat = typeof data.product.category === "string" ? data.product.category : "";
      const options = Array.from(categorySelect.options || []);
      categorySelect.value = options.some((opt) => opt.value === targetCat || opt.textContent === targetCat) ? targetCat : "";
      get("reviews").value = data.reviews.map((item) => item.text.replace(/\r?\n/g, " ")).join("\n");
      get("csv").value = "";
      importNotice.textContent = data.notice;
      importNotice.hidden = false;
      importStatus.textContent = `Đã nhập ${data.reviews.length} review mới nhất từ Tiki. Hãy kiểm tra rồi nhấn Phân tích.`;
    } catch (error) {
      if (!importSlot.current(ticket)) return;
      importStatus.textContent = `Không thể nhập từ link: ${errorMessage(error)} Bạn vẫn có thể dán review hoặc chọn tệp CSV.`;
    } finally {
      clearTimeout(timeout);
      if (importSlot.current(ticket)) {
        importSlot.finish(ticket);
        importBtn.disabled = false;
        importBtn.textContent = "Nhập từ Tiki";
      }
    }
  });
}

for (const [index, sample] of samples.entries()) {
  const option = node("option", sample.name);
  option.value = index;
  get("sample").append(option);
}
get("sample").addEventListener("change", (event) => {
  if (event.target.value === "") return;
  const sample = samples[Number(event.target.value)];
  get("name").value = sample.name;
  get("description").value = sample.description;
  get("category").value = "Điện Thoai - Máy Tính";
  get("reviews").value = sample.reviews.join("\n");
  get("csv").value = "";
  clearImportNotice();
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const ticket = slot.begin();
  if (!ticket) return;
  button.disabled = true;
  report.replaceChildren();
  report.hidden = true;
  report.setAttribute("aria-busy", "true");
  status.textContent = "Đang phân tích…";
  const timeout = setTimeout(() => {
    if (!slot.current(ticket)) return;
    resetReport();
    status.textContent = "Yêu cầu đã hết thời gian. Hãy thử phân tích lại.";
  }, 100_000);
  let rows;
  try {
    const csv = get("csv").files[0];
    if (csv?.size > 1024 * 1024) throw new Error("Tệp CSV vượt quá 1 MiB.");
    rows = csv ? parseReviewCsv(await csv.text()) :
      get("reviews").value.split(/\r?\n/u).filter((line) => line.trim()).map((text) => ({ text }));
    if (!rows.length) throw new Error("Nhập ít nhất một review.");
  } catch (error) {
    if (slot.current(ticket)) {
      status.textContent = error.message;
      slot.finish(ticket);
      button.disabled = false;
      report.removeAttribute("aria-busy");
    }
    clearTimeout(timeout);
    return;
  }
  try {
    if (!slot.current(ticket)) return;
    const data = validateProductResponse(await requestJson("/api/v1/product/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" },
      signal: ticket.signal,
      body: JSON.stringify({
        product: Object.fromEntries(["name", "category", "description"].map((key) => [key, get(key).value || null])),
        reviews: rows,
      }),
    }));
    if (!slot.current(ticket)) return;
    render(data, rows);
    modelGeneration += 1;
    const models = data.versions.guard_model_id && data.versions.insight_model_id
      ? `${data.versions.guard_model_id} + ${data.versions.insight_model_id}`
      : (data.versions.guard_model_id || "VietTrust");
    setFooterStatus(`VietTrust · ${models} · bundle ${data.bundle_id}`);
    status.textContent = "Đã phân tích xong.";
  } catch (error) {
    if (slot.current(ticket)) {
      report.hidden = true;
      report.replaceChildren();
      status.textContent = errorMessage(error);
      if (error.status === 503) void loadModel();
    }
  } finally {
    clearTimeout(timeout);
    if (slot.current(ticket)) {
      slot.finish(ticket);
      button.disabled = false;
      report.removeAttribute("aria-busy");
    }
  }
});
void loadModel();
