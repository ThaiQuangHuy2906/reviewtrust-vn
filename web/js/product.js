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
const demoBtn = get("load-defense-demo");
const traceToggle = get("include-trace");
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
const guardClassLabels = {
  "NO-SPAM": "Bình thường",
  "SPAM-1": "Quảng cáo / gây hiểu nhầm",
  "SPAM-2": "Giao hàng / người bán",
  "SPAM-3": "Không phải đánh giá",
};
const stateLabelsVi = {
  NO_SPAM_TOP: "Nghiêng về bình thường",
  MIXED_EVIDENCE: "Chưa rõ ràng",
  SPAM_TOP: "Nghiêng về spam",
};
const samples = [
  {
    name: "Điện thoại SmartX Pro 5G (Bộ mẫu đầy đủ, 12 đánh giá)",
    category: "Điện Thoai - Máy Tính",
    description: "Điện thoại thông minh màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP chống rung quang học OIS, chip xử lý 8 nhân tối ưu đa nhiệm.",
    reviews: [
      "Pin trâu thật sự, dùng cả ngày lướt web và xem video tối về vẫn còn hơn 30% pin, sạc nhanh rất tiện.",
      "Màn hình AMOLED sáng đẹp, cuộn 120Hz mượt mắt, pin dùng thoải mái từ sáng tới tối không phải sạc giữa chừng.",
      "Chơi game nặng máy nóng ran và giật lag rất khó chịu, camera chụp đêm mờ nhòe nhiều nhiễu.",
      "Máy chơi game hay bị nóng và tụt khung hình giật lag, chụp ảnh ban đêm khá mờ kém chi tiết.",
      "Pin ổn áp, dùng văn phòng hai ngày mới phải cắm sạc, giá tầm trung như vậy là hợp lý.",
      "Shop đóng gói cực kỳ cẩn thận, giao hàng siêu nhanh trong 1 ngày, nhân viên tư vấn rất nhiệt tình!",
      "Shop giao hàng rất nhanh, đóng gói chống sốc kỹ lưỡng, chăm sóc khách hàng chu đáo lắm ạ!",
      "Okok nhận hàng 5 sao lấy xu shopee nha 😍😍😍😍😍 asdfghjkl",
      "Điện thoại thông minh màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP chống rung quang học OIS.",
      "Máy in in rất rõ nét, kết nối wifi nhanh, khay giấy chắc chắn không bị kẹt mực.",
      "Màn hình hiển thị màu đẹp nhưng loa ngoài hơi nhỏ nếu ngồi quán cà phê đông người.",
      "Hàng dùng tạm ổn, giao nhanh, tạm cho 4 sao thôi chứ chưa thấy nổi bật lắm.",
    ],
  },
  {
    name: "Điện thoại Mẫu A (8 đánh giá trái chiều)",
    category: "Điện Thoai - Máy Tính",
    description: "Điện thoại có pin dung lượng cao.",
    reviews: [
      "Pin dùng rất tốt, dùng từ sáng tới tối vẫn còn pin.",
      "Pin tốt và dùng thoải mái cả ngày.",
      "Pin yếu, mau hết pin sau khi sạc.",
      "Pin không tốt, chỉ dùng được vài tiếng.",
      "Màn hình đẹp, màu sắc rõ ràng.",
      "Màn hình đẹp và sắc nét khi xem phim.",
      "Màn hình không đẹp, màu bị nhạt khi nhìn nghiêng.",
      "Màn hình xấu và bị nhòe khi đọc chữ.",
    ],
  },
  {
    name: "Laptop Mẫu B (3 đánh giá ngắn)",
    category: "Điện Thoai - Máy Tính",
    description: "Laptop nhỏ gọn.",
    reviews: ["Máy chạy mượt, bàn phím ổn.", "Máy chạy mượt khi làm việc.", "Shop giao hàng nhanh."],
  },
  {
    name: "Tai nghe Mẫu C (3 đánh giá)",
    category: "Điện Tử",
    description: "Tai nghe không dây.",
    reviews: ["Pin tốt, nghe cả chiều.", "Pin tốt, ít phải sạc.", "Âm thanh chưa tốt."],
  },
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
  return `VietTrust - ${models}, bundle ${model.bundle_id} (${calibration})`;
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

function section(title, extraClass = "") {
  const element = node("section");
  element.className = extraClass ? `panel ${extraClass}` : "panel";
  element.append(node("h2", title));
  report.append(element);
  return element;
}

function drawClaims(parent, title, claims, originals, empty = "Chưa có nhận định đạt ngưỡng đồng thuận (≥ 2 đánh giá).") {
  const col = node("div");
  col.className = "claim-col";
  col.append(node("h3", title));
  for (const claim of claims) {
    const card = node("div");
    card.className = claim.polarity === "POSITIVE" ? "claim-card claim-pos" : "claim-card claim-neg";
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
      const evidence = node("p", `${item.review_id}: `);
      if (position < 0 || original.indexOf(item.clause, position + 1) >= 0) evidence.append(node("mark", item.clause));
      else evidence.append(original.slice(0, position), node("mark", item.clause), original.slice(position + item.clause.length));
      details.append(evidence);
    }
    card.append(details);
    col.append(card);
  }
  if (!claims.length && empty) col.append(node("p", empty));
  parent.append(col);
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

function openTraceInExplorer(tracePayload, titleText) {
  const tab = window.open("/explore.html", "_blank");
  if (!tab) {
    status.textContent = "Trình duyệt đã chặn mở tab theo dõi chi tiết.";
    return;
  }
  function sendTrace(event) {
    if (event.origin !== location.origin || event.source !== tab || event.data?.type !== "viettrust-explore-ready") return;
    window.removeEventListener("message", sendTrace);
    tab.postMessage({ type: "viettrust-actual-trace", trace: tracePayload, title: titleText }, location.origin);
  }
  window.addEventListener("message", sendTrace);
  window.setTimeout(() => window.removeEventListener("message", sendTrace), 10_000);
}

function formatProductStageDuration(stage) {
  if (stage.duration_ms === null || stage.duration_ms === undefined) {
    return "tích hợp (không đo riêng)";
  }
  if (stage.timing_scope === "aggregated_per_review") {
    return `cộng dồn nhiều review: ${stage.duration_ms} ms`;
  }
  if (stage.timing_scope === "skipped" || stage.status === "skipped") {
    return `bỏ qua (${stage.duration_ms} ms)`;
  }
  return `${stage.duration_ms} ms`;
}

function appendEmbeddedTrace(parent, data) {
  if (!isRecord(data.trace) || !Array.isArray(data.trace.stages)) return;
  const details = node("details");
  details.className = "trace-collapsible";

  const summary = node("summary");
  const modeLabel = data.trace.execution_model === "per_review_aggregated"
    ? "tổng thời gian cộng dồn theo loại công việc"
    : "tuần tự";
  const sumText = node("span", `Nhật ký thực thi trực tiếp (${data.trace.stages.length} bước, ${modeLabel})`);
  const badge = node("span", `THỰC THI TRỰC TIẾP: ${data.trace.total_ms} ms`);
  badge.className = "badge badge-actual mono";
  summary.append(sumText, badge);
  details.append(summary);

  const body = node("div");
  body.className = "trace-collapsible-body";
  const head = node("div");
  head.className = "trace-card-head";
  const hint = node(
    "span",
    data.trace.timing_note || "Thời gian đo thực tế cho lượt phân tích vừa chạy (không lưu văn bản gốc).",
  );
  hint.className = "hint";
  const openBtn = node("button", "Mở trong trình theo dõi chi tiết →");
  openBtn.type = "button";
  openBtn.addEventListener("click", () => openTraceInExplorer(data.trace, data.product.name || "Báo cáo sản phẩm"));
  head.append(hint, openBtn);
  body.append(head);

  const list = node("div");
  list.className = "trace-stage-list";
  for (const stage of data.trace.stages) {
    const item = node("div");
    item.className = "trace-stage-item";
    item.setAttribute("data-status", stage.status);
    const title = node("span", stage.label);
    title.className = "trace-stage-title";
    const statusVi = stage.status === "completed" ? "Hoàn thành" : stage.status === "skipped" ? "Bỏ qua" : stage.status;
    const meta = node("span", `${statusVi}, ${formatProductStageDuration(stage)}`);
    meta.className = "trace-stage-meta mono";
    const stageSummary = node("span", stage.summary);
    stageSummary.className = "trace-stage-summary";
    item.append(title, meta, stageSummary);
    list.append(item);
  }
  body.append(list);
  details.append(body);
  parent.append(details);
}

function render(data, rows) {
  if (modelStatus) {
    modelStatus.textContent = `${data.versions.guard_model_id} + ${data.versions.insight_model_id}, bundle ${data.bundle_id}`;
  }
  const originals = new Map(rows.map((row, i) => [row.review_id ?? `r${i + 1}`, row.text]));
  report.replaceChildren();
  report.hidden = false;

  // 1. Report Summary Header (clean, user-first; internal IDs moved to Technical Details below)
  const header = section(data.product.name || "Báo cáo sản phẩm", "panel-report-hero");
  const headerHeading = header.querySelector?.("h2");
  if (headerHeading) headerHeading.setAttribute("tabindex", "-1");

  const metaRow = node("div");
  metaRow.className = "report-meta-row";
  const catPill = node("span", `Danh mục: ${data.product.category}`);
  catPill.className = "report-meta-pill";
  const countPill = node("span", `${data.counts.valid} hợp lệ / ${data.counts.submitted} đã gửi`);
  countPill.className = "report-meta-pill report-meta-pill--emerald";
  metaRow.append(catPill, countPill);
  header.append(metaRow);

  const kpiStrip = node("div");
  kpiStrip.className = "report-kpi-strip";
  const totalClaims = data.strengths.length + data.weaknesses.length;
  const filteredOut = data.counts.flagged + data.counts.uncertain + data.counts.context_mismatch;
  for (const [kLabel, kVal, kMod] of [
    ["Đánh giá sản phẩm dùng tổng hợp", String(data.counts.product), "kpi-emerald"],
    ["Nhận xét dịch vụ / giao hàng", String(data.counts.service), "kpi-brand"],
    ["Tách riêng (rác / chưa rõ)", String(filteredOut), "kpi-rose"],
    ["Nhận định đạt ngưỡng ≥ 2", String(totalClaims), "kpi-violet"],
  ]) {
    const box = node("div");
    box.className = `report-kpi-box ${kMod}`;
    box.append(node("span", kLabel), node("strong", kVal));
    kpiStrip.append(box);
  }
  header.append(kpiStrip);

  const activeWarnings = data.warnings.filter((item) => item !== "NO_CLAIMS");
  if (activeWarnings.length) {
    const warnWrap = node("div");
    warnWrap.className = "report-warnings-wrap";
    for (const warning of activeWarnings) {
      const warnP = node("p", warningText[warning] ?? warning);
      warnP.className = "warning-line";
      warnWrap.append(warnP);
    }
    header.append(warnWrap);
  }

  // 2. Primary Results FIRST: Product Strengths & Weaknesses with verbatim evidence
  const claims = section("Điểm mạnh & điểm yếu về sản phẩm", "panel-claims-primary");
  const noClaims = data.warnings.includes("NO_CLAIMS");
  if (noClaims) {
    claims.append(node("p", warningText.NO_CLAIMS));
  } else {
    const cols = node("div");
    cols.className = "claims-columns";
    drawClaims(cols, "Điểm mạnh nổi bật", data.strengths, originals);
    drawClaims(cols, "Điểm yếu cần lưu ý", data.weaknesses, originals);
    claims.append(cols);
  }

  // 3. Quality Source Bar, Interactive Filter & Clear MatchGate Explanation
  const quality = section("Chất lượng nguồn đánh giá & cờ khớp sản phẩm");
  const bar = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  bar.setAttribute("viewBox", "0 0 100 5");
  bar.setAttribute("preserveAspectRatio", "none");
  bar.setAttribute("class", "quality-bar-svg");
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", "Thanh phân bố tỷ lệ nhóm đánh giá");
  let offset = 0;
  const legend = node("ul");
  legend.className = "quality-legend";
  const qualityButtons = new Map();
  const qualitySegments = new Map();
  let applyBucketQuickFilter = () => {};
  for (const [bucketKey, labelText] of Object.entries(buckets)) {
    const count = data.counts[bucketKey];
    const width = 100 * count / data.counts.valid;
    const segment = document.createElementNS(bar.namespaceURI, "rect");
    segment.setAttribute("x", String(offset));
    segment.setAttribute("width", String(width));
    segment.setAttribute("height", "5");
    segment.setAttribute("class", `bucket-${bucketKey} quality-bar-seg`);
    segment.addEventListener("click", () => applyBucketQuickFilter(bucketKey));
    bar.append(segment);
    qualitySegments.set(bucketKey, segment);
    offset += width;

    const li = node("li");
    const pillBtn = node("button");
    pillBtn.type = "button";
    pillBtn.className = "quality-pill";
    pillBtn.setAttribute("aria-pressed", "false");
    const swatch = node("span");
    swatch.className = `quality-swatch swatch-${bucketKey}`;
    swatch.setAttribute("aria-hidden", "true");
    pillBtn.append(swatch, node("span", `${labelText}: ${count}`));
    pillBtn.addEventListener("click", () => applyBucketQuickFilter(bucketKey));
    qualityButtons.set(bucketKey, pillBtn);
    li.append(pillBtn);
    legend.append(li);
  }
  const filterHint = node("p", "Nhấn vào một nhóm trên thanh chất lượng để lọc nhanh danh sách đánh giá bên dưới.");
  filterHint.className = "quality-filter-hint";
  quality.append(bar, legend, filterHint);

  const mismatches = data.reviews.filter((review) => review.match?.status === "MISMATCH");
  if (data.versions.relevance_mode === "display_only") {
    const clarify = node(
      "p",
      mismatches.length
        ? `Phân biệt số liệu MatchGate (chế độ chỉ gắn cờ tham khảo): nhóm tách riêng «Có thể nói về sản phẩm khác» trên thanh chất lượng giữ ở mức ${data.counts.context_mismatch} vì hệ thống không tự loại bài viết; có ${mismatches.length} đánh giá được MatchGate gắn cờ tham khảo bên dưới và vẫn nằm trong nhóm đánh giá sản phẩm.`
        : "Kiểm tra khớp sản phẩm (MatchGate) đang chạy ở chế độ chỉ gắn cờ tham khảo: nhóm tách riêng «Có thể nói về sản phẩm khác» luôn bằng 0, mọi cờ nghi sai sản phẩm (nếu có) sẽ hiển thị riêng để bạn tự đối chiếu.",
    );
    clarify.className = "matchgate-clarification";
    quality.append(clarify);
  }
  if (mismatches.length) {
    const details = node("details");
    details.className = "mismatch-callout";
    details.append(node("summary", `Cờ tham khảo từ MatchGate: ${mismatches.length} đánh giá nghi nói về sản phẩm khác (không đổi nhãn spam)`));
    details.append(node("p", "Đây là kiểm tra tự động theo loại sản phẩm, không phải kết luận review gian lận và không thay đổi nhãn lọc spam."));
    for (const review of mismatches) {
      const item = node("p", `${review.review_id}: ${matchReasons[review.match.reason]} `);
      if (review.match.evidence) item.append(node("mark", review.match.evidence));
      details.append(item);
    }
    quality.append(details);
  }

  const disclaimer = node("p", "Phạm vi đọc báo cáo: kết quả tổng hợp tự động từ các đánh giá bạn cung cấp sau khi lọc nhiễu và trích khía cạnh. Đây không phải điểm tin cậy, không phải kiểm định chất lượng hàng hóa hay xác minh người mua; mỗi nhận định đều gắn câu gốc để bạn tự đối chiếu.");
  disclaimer.className = "report-disclaimer-box";
  quality.append(disclaimer);

  // 4. Service & Seller Separation + Aspect Breakdown Table
  const service = section("Dịch vụ và người bán (tách riêng khỏi chất lượng sản phẩm)", "panel-service");
  service.append(node("p", `${data.service.reviews} đánh giá về shop & giao hàng (${data.service.ser_acc_positive} tích cực, ${data.service.ser_acc_negative} tiêu cực)`));
  const svcCols = node("div");
  svcCols.className = "claims-columns";
  drawClaims(svcCols, "Điểm mạnh dịch vụ", data.service.strengths, originals);
  drawClaims(svcCols, "Điểm yếu dịch vụ", data.service.weaknesses, originals);
  service.append(svcCols);

  const aspects = section("Thống kê theo từng khía cạnh");
  const tableWrapper = node("div");
  tableWrapper.className = "aspect-table";
  const table = node("table");
  const headings = node("tr");
  for (const heading of ["Khía cạnh", "Tích cực", "Trung tính", "Tiêu cực", "Tổng đánh giá", "Tỷ lệ đếm"]) headings.append(node("th", heading));
  table.append(headings);
  for (const aspect of data.aspects) {
    const row = node("tr");
    row.append(node("th", aspect.aspect_vi));
    for (const key of ["positive", "neutral", "negative"]) {
      const percent = aspect.support >= 10 ? ` (${Math.round(100 * aspect[key] / aspect.support)}%)` : "";
      row.append(node("td", `${aspect[key]}${percent}`));
    }
    row.append(node("td", aspect.support));
    const barCell = node("td");
    const miniSvg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    miniSvg.setAttribute("viewBox", "0 0 100 10");
    miniSvg.setAttribute("class", "aspect-mini-bar");
    miniSvg.setAttribute("aria-hidden", "true");
    const denom = Math.max(1, aspect.positive + aspect.neutral + aspect.negative);
    let xPos = 0;
    for (const [k, cls] of [["positive", "aspect-bar-pos"], ["neutral", "aspect-bar-neu"], ["negative", "aspect-bar-neg"]]) {
      const w = (100 * aspect[k]) / denom;
      if (w > 0) {
        const rect = document.createElementNS(miniSvg.namespaceURI, "rect");
        rect.setAttribute("x", String(xPos));
        rect.setAttribute("y", "0");
        rect.setAttribute("width", String(w));
        rect.setAttribute("height", "10");
        rect.setAttribute("class", cls);
        miniSvg.append(rect);
        xPos += w;
      }
    }
    barCell.append(miniSvg);
    row.append(barCell);
    table.append(row);
  }
  tableWrapper.append(table);
  aspects.append(tableWrapper);

  // 5. Full Review Explorer (keeps .product-filters as first <select> elements inside #product-report)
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
  list.className = "review-explorer-list";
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
      const clsVi = guardClassLabels[review.label] ?? review.label;
      const stVi = stateLabelsVi[review.decision_state] ?? review.decision_state;
      const rawText = String(originals.get(review.review_id) ?? "").trim();
      const snippet = rawText.length > 76 ? `${rawText.slice(0, 76)}…` : rawText;
      const previewPart = snippet ? ` | “${snippet}”` : "";
      excerpt.append(node("summary", `${review.review_id}: ${buckets[review.bucket]} (${clsVi}, ${stVi})${previewPart}`));
      excerpt.append(node("p", originals.get(review.review_id)));
      if (review.match) excerpt.append(node("p", `Kiểm tra khớp sản phẩm (${review.match.status}): ${matchReasons[review.match.reason]}`));
      for (const pairItem of review.pairs) excerpt.append(node("p", `Khía cạnh ${pairItem.pair}: ${pairItem.clause}`));
      const open = node("button", "Kiểm tra chi tiết & giải thích từng từ →");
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
        list.append(node("li", `${error.review_id}: ${itemErrors[error.code] ?? error.code}`));
      }
    }
  }
  function syncQualityFilterUi() {
    const selected = bucket.value;
    for (const [bucketKey, btn] of qualityButtons.entries()) {
      btn.setAttribute("aria-pressed", String(selected === bucketKey));
    }
    for (const [bucketKey, seg] of qualitySegments.entries()) {
      const cls = selected && selected !== bucketKey
        ? `bucket-${bucketKey} quality-bar-seg is-dimmed`
        : `bucket-${bucketKey} quality-bar-seg`;
      seg.setAttribute("class", cls);
    }
    filterHint.textContent = selected
      ? `Đang lọc danh sách đánh giá theo nhóm: ${buckets[selected] ?? selected} (nhấn lại để xem tất cả).`
      : "Nhấn vào một nhóm trên thanh chất lượng để lọc nhanh danh sách đánh giá bên dưới.";
  }
  applyBucketQuickFilter = (bucketKey) => {
    bucket.value = bucket.value === bucketKey ? "" : bucketKey;
    syncQualityFilterUi();
    drawReviews();
    if (bucket.value) all.scrollIntoView?.({ behavior: "smooth", block: "nearest" });
  };
  filters.addEventListener("change", () => {
    syncQualityFilterUi();
    drawReviews();
  });
  syncQualityFilterUi();
  drawReviews();
  all.append(filters, list);

  // 6. Collapsible Technical Details & Execution Trace (internal IDs, 4-class guard distribution, live trace)
  const techSec = section("Chi tiết kỹ thuật & Nhật ký thực thi", "panel-tech-details");
  const techDetails = node("details");
  techDetails.className = "tech-collapsible";
  techDetails.append(node("summary", "Phiên bản mô hình, phân bố 4 lớp ReviewGuard & định danh kỹ thuật"));
  const techBody = node("div");
  techBody.className = "trace-collapsible-body";
  const guardSummary = node(
    "p",
    `Phân bố 4 nhãn bộ lọc: ${Object.entries(data.guard_classes).map(([key, count]) => `${guardClassLabels[key] ?? key} (${key}): ${count}`).join(", ")}`,
  );
  guardSummary.className = "guard-class-line";
  const techLine = node("p", `Phiên bản kỹ thuật: ${Object.values(data.versions).join(", ")}, bundle ${data.bundle_id}`);
  techLine.className = "report-tech-line mono";
  techBody.append(guardSummary, techLine);
  techDetails.append(techBody);
  techSec.append(techDetails);
  appendEmbeddedTrace(techSec, data);

  if (headerHeading) headerHeading.focus?.();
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

function applySample(sample) {
  resetReport();
  cancelImport();
  get("name").value = sample.name;
  get("description").value = sample.description;
  get("category").value = sample.category || "Điện Thoai - Máy Tính";
  get("reviews").value = sample.reviews.join("\n");
  get("csv").value = "";
  clearImportNotice();
}

form.addEventListener("input", (event) => {
  if (event.target === traceToggle) return;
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

if (demoBtn) {
  demoBtn.addEventListener("click", () => {
    applySample(samples[0]);
    status.textContent = "Đã nạp 12 đánh giá mẫu (SmartX Pro 5G). Nhấn nút Phân tích bên dưới để chạy mô hình.";
  });
}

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
  applySample(samples[Number(event.target.value)]);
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
    const url = traceToggle?.checked === true ? "/api/v1/product/analyze?include_trace=1" : "/api/v1/product/analyze";
    const data = validateProductResponse(await requestJson(url, {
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
    setFooterStatus(`VietTrust - ${models}, bundle ${data.bundle_id}`);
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
