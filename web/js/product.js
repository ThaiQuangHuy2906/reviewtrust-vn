import { buckets, parseReviewCsv } from "./product-contract.mjs";
import { errorMessage, requestJson, RequestSlot, validateIdentity, WARNINGS } from "./contract.js";
import { createEl, createSvgEl, scrollIntoViewSafely, triggerReveal } from "./ui-motion.mjs";

const get = (id) => document.getElementById(id);
const form = get("product-form");
const report = get("product-report");
const status = get("product-status");
const modelStatus = get("model-status");
const modelStatusElement = get("model-status");
const reviewsInput = get("reviews");
const reviewsCounter = get("reviews-count");
const homePrimer = get("home-primer");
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

const matchStatusLabels = {
  MATCH: "Khớp sản phẩm (MATCH)",
  MISMATCH: "Nghi khác sản phẩm (MISMATCH)",
  UNKNOWN: "Chưa đủ tín hiệu (UNKNOWN)",
  NOT_CHECKED: "Chưa kiểm tra (NOT_CHECKED)",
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

const journeyBucketNames = {
  product: "Dùng để tổng hợp",
  service: "Nói về shop / giao hàng",
  flagged: "Cần thận trọng",
  uncertain: "Chưa rõ ràng",
  context_mismatch: "Có thể khác sản phẩm",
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

function setStatus(text, kind = "") {
  status.textContent = text;
  if (kind) status.setAttribute("data-kind", kind);
  else status.removeAttribute("data-kind");
}

function updateReviewCounter() {
  if (!reviewsCounter) return;
  const csvFile = get("csv")?.files?.[0];
  if (csvFile) {
    reviewsCounter.textContent = `Tệp CSV: ${csvFile.name}`;
    reviewsCounter.removeAttribute("data-over");
    return;
  }
  const text = String(reviewsInput?.value ?? "");
  const count = text ? text.split(/\r?\n/u).filter((line) => line.trim()).length : 0;
  reviewsCounter.textContent = `${count} / 100 đánh giá`;
  if (count > 100) reviewsCounter.setAttribute("data-over", "true");
  else reviewsCounter.removeAttribute("data-over");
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

function createSection(title, extraClass = "") {
  const element = createEl("section", extraClass ? `panel ${extraClass}` : "panel");
  const heading = createEl("h2", "", title);
  element.append(heading);
  report.append(element);
  return { element, heading };
}

function appendHighlightedQuote(container, reviewId, clause, originals) {
  const original = originals.get(reviewId) ?? "";
  const position = clause ? original.indexOf(clause) : -1;
  container.append(`${reviewId}: `);
  if (!clause) {
    container.append(original);
    return;
  }
  if (position < 0 || original.indexOf(clause, position + 1) >= 0) {
    container.append(node("mark", clause));
  } else {
    container.append(
      original.slice(0, position),
      node("mark", clause),
      original.slice(position + clause.length),
    );
  }
}

const CLAIM_PERCENT_MIN_SUPPORT = 10;

function buildSupportBar(count, support, polarity) {
  const safeSupport = Number.isInteger(support) && support > 0 ? support : 0;
  const safeCount = Math.min(safeSupport, Math.max(0, Number.isInteger(count) ? count : 0));
  const isPos = polarity === "POSITIVE";

  if (safeSupport < CLAIM_PERCENT_MIN_SUPPORT) {
    const wrap = createEl("div", "claim-support-discrete");
    wrap.setAttribute("data-mode", "discrete");
    const dots = createEl("span", "claim-unit-dots");
    dots.setAttribute("aria-hidden", "true");
    for (let i = 0; i < safeSupport; i += 1) {
      const dotClass = i < safeCount
        ? (isPos ? "claim-unit-dot is-pos" : "claim-unit-dot is-neg")
        : "claim-unit-dot is-other";
      dots.append(createEl("span", dotClass));
    }
    const note = createEl(
      "span",
      "claim-support-note",
      `${safeCount}/${safeSupport} đánh giá nêu khía cạnh này (chỉ hiển thị số đếm khi dưới ${CLAIM_PERCENT_MIN_SUPPORT} đánh giá)`,
    );
    wrap.append(dots, note);
    return wrap;
  }

  const pct = Math.round((100 * safeCount) / safeSupport);
  const ratio = (100 * safeCount) / safeSupport;
  const wrap = createEl("div", "claim-support-meter");
  wrap.setAttribute("data-mode", "proportional");
  const svg = createSvgEl("svg", {
    viewBox: "0 0 100 6",
    preserveAspectRatio: "none",
    class: "claim-support-svg",
    "aria-hidden": "true",
  });
  svg.append(
    createSvgEl("rect", { x: 0, y: 0, width: 100, height: 6, rx: 3, class: "claim-support-track" }),
    createSvgEl("rect", {
      x: 0,
      y: 0,
      width: ratio,
      height: 6,
      rx: 3,
      class: isPos ? "claim-support-fill--pos" : "claim-support-fill--neg",
    }),
  );
  const caption = createEl(
    "p",
    "claim-support-caption",
    `${pct}% trong ${safeSupport} đánh giá đã gửi có nhắc khía cạnh này (tỷ lệ đề cập trong mẫu gửi vào, không phải điểm tin cậy hay độ chính xác mô hình).`,
  );
  wrap.append(svg, caption);
  return wrap;
}

function drawClaims(parent, title, tone, claims, originals, empty = "Chưa có nhận định đạt ngưỡng đồng thuận (≥ 2 đánh giá).") {
  const col = createEl("div", `claim-col claim-col--${tone}`);
  const colHead = createEl("h3", "claim-col-heading");
  const dot = createEl("span", `col-dot col-dot--${tone}`);
  dot.setAttribute("aria-hidden", "true");
  colHead.append(dot, createEl("span", "", title));
  col.append(colHead);

  for (const claim of claims) {
    const isPos = claim.polarity === "POSITIVE";
    const card = createEl("div", isPos ? "claim-card claim-pos" : "claim-card claim-neg");
    const direction = isPos ? "tích cực" : "tiêu cực";
    const count = `${claim.count}/${claim.support} review`;
    const percent = claim.support >= CLAIM_PERCENT_MIN_SUPPORT
      ? ` (${Math.round((100 * claim.count) / claim.support)}%)`
      : "";

    const claimHeading = createEl("p", "claim-heading", `${claim.aspect_vi}: ${count} có nhận xét ${direction}${percent}`);
    card.append(claimHeading, buildSupportBar(claim.count, claim.support, claim.polarity));

    const badgeTexts = [
      claim.mixed && "Ý kiến trái chiều",
      Array.isArray(claim.warnings) && claim.warnings.includes("LOW_SUPPORT") && "Ít dữ liệu",
    ].filter(Boolean);
    if (badgeTexts.length) {
      const badgeRow = createEl("div", "claim-badges");
      for (const text of badgeTexts) {
        badgeRow.append(createEl("span", "tag tag-warn", text));
      }
      card.append(badgeRow);
    }

    const evidenceItems = Array.isArray(claim.evidence) ? claim.evidence.slice(0, 3) : [];
    if (evidenceItems.length > 0) {
      const topItem = evidenceItems[0];
      const preview = createEl("blockquote", "claim-preview-quote");
      appendHighlightedQuote(preview, topItem.review_id, topItem.clause, originals);
      card.append(preview);
    }

    const details = createEl("details", "claim-evidence-details");
    details.append(node("summary", "Xem bằng chứng"));
    for (const item of evidenceItems) {
      const evidence = createEl("p", "evidence-quote");
      appendHighlightedQuote(evidence, item.review_id, item.clause, originals);
      details.append(evidence);
    }
    card.append(details);
    col.append(card);
  }

  if (!claims.length && empty) {
    col.append(createEl("p", "claim-empty", empty));
  }
  parent.append(col);
}

function buildJourneySvg(data, mismatches, onSelectBucket) {
  const valid = Math.max(1, data.counts.valid);
  const bucketKeys = Object.keys(buckets);
  const mMin = Number.isInteger(data.versions?.m_min) ? data.versions.m_min : 2;
  const totalClaims = data.strengths.length + data.weaknesses.length;
  const serviceClaims = data.service.strengths.length + data.service.weaknesses.length;
  const filteredOut = data.counts.flagged + data.counts.uncertain + data.counts.context_mismatch;
  const isServicePair = (entry) => typeof entry?.pair === "string" && entry.pair.startsWith("SER&ACC#");
  const productReviews = data.reviews.filter((item) => item.bucket === "product");
  const serviceReviews = data.reviews.filter((item) => item.bucket === "service");

  const productAspectPairCount = productReviews.reduce(
    (sum, item) => sum + (Array.isArray(item.pairs) ? item.pairs.filter((entry) => !isServicePair(entry)).length : 0),
    0,
  );
  const productSerAccPairCount = productReviews.reduce(
    (sum, item) => sum + (Array.isArray(item.pairs) ? item.pairs.filter(isServicePair).length : 0),
    0,
  );
  const serviceBucketSerAccPairCount = serviceReviews.reduce(
    (sum, item) => sum + (Array.isArray(item.pairs) ? item.pairs.filter(isServicePair).length : 0),
    0,
  );
  const totalSerAccPairCount = productSerAccPairCount + serviceBucketSerAccPairCount;

  const uniqueEvidenceReviewCount = (claimList) => new Set(
    claimList.flatMap((claim) => (Array.isArray(claim.evidence) ? claim.evidence.map((item) => item.review_id) : [])),
  ).size;
  const productEvidenceReviews = uniqueEvidenceReviewCount([...data.strengths, ...data.weaknesses]);
  const serviceEvidenceReviews = uniqueEvidenceReviewCount([...data.service.strengths, ...data.service.weaknesses]);
  const isDisplayOnly = data.versions?.relevance_mode === "display_only";

  const svg = createSvgEl("svg", {
    viewBox: "0 0 820 310",
    class: "journey-svg",
    role: "group",
    "aria-label": `Sơ đồ luồng khái niệm phân nhóm ${data.counts.valid} đánh giá hợp lệ sang bằng chứng sản phẩm, dịch vụ tách riêng (từ nhánh sản phẩm và dịch vụ) và nội dung tách lọc`,
  });

  // Column labels
  svg.append(
    createSvgEl("text", { x: 12, y: 18, class: "journey-col-title" }, "1. ĐẦU VÀO HỢP LỆ"),
    createSvgEl("text", { x: 236, y: 18, class: "journey-col-title" }, "2. PHÂN NHÓM (5 NHÁNH RỜI NHAU)"),
    createSvgEl("text", { x: 548, y: 18, class: "journey-col-title" }, "3. TỔNG HỢP BẰNG CHỨNG"),
  );

  // Column 1: Source card
  svg.append(
    createSvgEl("rect", { x: 12, y: 30, width: 152, height: 248, rx: 10, class: "journey-source-box" }),
    createSvgEl("text", { x: 26, y: 84, class: "journey-big-num" }, String(data.counts.valid)),
    createSvgEl("text", { x: 26, y: 106, class: "journey-sub-strong" }, "đánh giá hợp lệ"),
    createSvgEl("text", { x: 26, y: 126, class: "journey-sub" }, `trên ${data.counts.submitted} đã gửi`),
  );
  if (data.errors.length > 0) {
    svg.append(createSvgEl("text", { x: 26, y: 146, class: "journey-sub-warn" }, `${data.errors.length} dòng lỗi bỏ qua`));
  }
  svg.append(
    createSvgEl("line", { x1: 26, y1: 174, x2: 150, y2: 174, class: "journey-divider" }),
    createSvgEl("text", { x: 26, y: 196, class: "journey-sub-strong" }, "Phân hoạch 5 nhánh"),
    createSvgEl("text", { x: 26, y: 214, class: "journey-sub" }, `Tổng 5 nhánh = ${data.counts.valid}`),
    createSvgEl("text", { x: 26, y: 232, class: "journey-sub" }, "Mỗi bài vào đúng 1 nhánh"),
  );

  const edgesLayer = createSvgEl("g", { class: "journey-edges" });
  const cardsLayer = createSvgEl("g", { class: "journey-cards" });
  svg.append(edgesLayer, cardsLayer);

  const interactiveByBucket = new Map();
  const srcOutletYs = [98, 124, 150, 176, 202];
  const filteredTargetYs = { flagged: 224, uncertain: 238, context_mismatch: 252 };

  for (let i = 0; i < bucketKeys.length; i += 1) {
    const key = bucketKeys[i];
    const count = data.counts[key];
    const pct = Math.round((100 * count) / valid);
    const by = 30 + i * 48;
    const bCenterY = by + 20;
    const bucketEls = [];

    if (count > 0) {
      const sy = srcOutletYs[i];
      const inPath = `M 164 ${sy} C 200 ${sy}, 200 ${bCenterY}, 236 ${bCenterY}`;
      const inEdge = createSvgEl("path", {
        d: inPath,
        class: `journey-edge edge-${key}`,
        "data-flow": `source-to-${key}`,
      });
      inEdge.addEventListener("click", () => onSelectBucket(key));
      const srcDot = createSvgEl("circle", { cx: 164, cy: sy, r: 3, class: `journey-port bucket-${key}` });
      const dstDot = createSvgEl("circle", { cx: 236, cy: bCenterY, r: 3, class: `journey-port bucket-${key}` });
      edgesLayer.append(inEdge, srcDot, dstDot);
      bucketEls.push(
        { el: inEdge, baseClass: `journey-edge edge-${key}` },
        { el: srcDot, baseClass: `journey-port bucket-${key}` },
        { el: dstDot, baseClass: `journey-port bucket-${key}` },
      );
    }

    // Column 2 bucket card
    const baseGroupClass = count > 0 ? `journey-bucket-node node-${key}` : `journey-bucket-node node-${key} is-empty`;
    const bucketMetaText = data.counts.valid >= CLAIM_PERCENT_MIN_SUPPORT
      ? `${count}/${data.counts.valid} đánh giá (${pct}%)`
      : `${count}/${data.counts.valid} đánh giá`;
    const group = createSvgEl("g", {
      class: baseGroupClass,
      role: "button",
      tabindex: "0",
      "aria-label": `Lọc theo nhóm ${buckets[key]}: ${bucketMetaText}`,
    });
    group.addEventListener("click", () => onSelectBucket(key));
    group.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault?.();
        onSelectBucket(key);
      }
    });

    group.append(
      createSvgEl("rect", { x: 236, y: by, width: 224, height: 40, rx: 8, class: "journey-bucket-bg" }),
      createSvgEl("rect", { x: 236, y: by, width: 6, height: 40, rx: 3, class: `bucket-${key}` }),
      createSvgEl("text", { x: 252, y: by + 17, class: "journey-bucket-title" }, journeyBucketNames[key] ?? buckets[key]),
      createSvgEl("text", { x: 252, y: by + 32, class: "journey-bucket-meta" }, bucketMetaText),
    );
    cardsLayer.append(group);
    bucketEls.push({ el: group, baseClass: baseGroupClass });

    // Column 2 -> Column 3 conceptual flow connectors (uniform stroke, non-overlapping)
    if (count > 0) {
      if (key === "product") {
        // Product bucket -> Product claims (product aspects A_prod only)
        const prodEdge = createSvgEl("path", {
          d: "M 460 42 C 504 42, 504 60, 548 60",
          class: "journey-edge journey-edge-out edge-product",
          "data-flow": "product-to-product",
        });
        const prodOutDot = createSvgEl("circle", { cx: 548, cy: 60, r: 3, class: "journey-port bucket-product" });
        edgesLayer.append(prodEdge, prodOutDot);
        bucketEls.push(
          { el: prodEdge, baseClass: "journey-edge journey-edge-out edge-product" },
          { el: prodOutDot, baseClass: "journey-port bucket-product" },
        );

        // Product bucket -> Service claims (SER&ACC pairs from product U service, without double-counting reviews)
        const crossState = productSerAccPairCount > 0 ? "" : " is-potential";
        const crossEdgeClass = `journey-edge journey-edge-out journey-edge-cross edge-service${crossState}`;
        const crossEdge = createSvgEl("path", {
          d: "M 460 58 C 504 58, 504 138, 548 138",
          class: crossEdgeClass,
          "data-flow": "product-to-service",
          "data-ser-acc-pairs": String(productSerAccPairCount),
        });
        const crossDotClass = `journey-port bucket-service${crossState}`;
        const crossDot = createSvgEl("circle", { cx: 548, cy: 138, r: 3, class: crossDotClass });
        const crossPillClass = `journey-edge-pill${crossState}`;
        const crossPill = createSvgEl("rect", { x: 472, y: 90, width: 64, height: 16, rx: 8, class: crossPillClass });
        const crossLabelClass = `journey-edge-label${crossState}`;
        const crossLabel = createSvgEl("text", { x: 504, y: 101, "text-anchor": "middle", class: crossLabelClass }, "SER&ACC");
        edgesLayer.append(crossEdge, crossDot, crossPill, crossLabel);
        bucketEls.push(
          { el: crossEdge, baseClass: crossEdgeClass },
          { el: crossDot, baseClass: crossDotClass },
          { el: crossPill, baseClass: crossPillClass },
          { el: crossLabel, baseClass: crossLabelClass },
        );
      } else if (key === "service") {
        const svcEdge = createSvgEl("path", {
          d: "M 460 98 C 504 98, 504 160, 548 160",
          class: "journey-edge journey-edge-out edge-service",
          "data-flow": "service-to-service",
        });
        const svcDot = createSvgEl("circle", { cx: 548, cy: 160, r: 3, class: "journey-port bucket-service" });
        edgesLayer.append(svcEdge, svcDot);
        bucketEls.push(
          { el: svcEdge, baseClass: "journey-edge journey-edge-out edge-service" },
          { el: svcDot, baseClass: "journey-port bucket-service" },
        );
      } else {
        const ty = filteredTargetYs[key] ?? 238;
        const filtEdge = createSvgEl("path", {
          d: `M 460 ${bCenterY} C 504 ${bCenterY}, 504 ${ty}, 548 ${ty}`,
          class: `journey-edge journey-edge-out edge-${key}`,
          "data-flow": `${key}-to-excluded`,
        });
        const filtDot = createSvgEl("circle", { cx: 548, cy: ty, r: 3, class: `journey-port bucket-${key}` });
        edgesLayer.append(filtEdge, filtDot);
        bucketEls.push(
          { el: filtEdge, baseClass: `journey-edge journey-edge-out edge-${key}` },
          { el: filtDot, baseClass: `journey-port bucket-${key}` },
        );
      }
    }

    interactiveByBucket.set(key, bucketEls);
  }

  // Column 3: 3 Output cards (strictly separated metrics: claims, pairs, evidence reviews, MatchGate flags)
  const outProductClass = (data.counts.product > 0 || totalClaims > 0)
    ? "journey-out-box journey-out-ok"
    : "journey-out-box is-empty";
  cardsLayer.append(
    createSvgEl("rect", { x: 548, y: 30, width: 260, height: 74, rx: 10, class: outProductClass }),
    createSvgEl("text", { x: 562, y: 49, class: "journey-out-title journey-out-title--ok" }, "Bằng chứng sản phẩm"),
    createSvgEl("text", { x: 562, y: 66, class: "journey-out-stat" }, `${totalClaims} nhận định (ngưỡng ≥ ${mMin})`),
    createSvgEl("text", { x: 562, y: 81, class: "journey-sub" }, `Khía cạnh SP (nhánh SP): ${productAspectPairCount} cặp`),
    createSvgEl("text", { x: 562, y: 95, class: "journey-sub" }, `Bằng chứng được chọn: ${productEvidenceReviews} review`),
  );

  const hasServiceFlow = data.counts.service > 0 || totalSerAccPairCount > 0 || serviceClaims > 0;
  const outServiceClass = hasServiceFlow ? "journey-out-box journey-out-service" : "journey-out-box is-empty";
  cardsLayer.append(
    createSvgEl("rect", { x: 548, y: 114, width: 260, height: 76, rx: 10, class: outServiceClass }),
    createSvgEl("text", { x: 562, y: 133, class: "journey-out-title journey-out-title--service" }, "Dịch vụ tách riêng (SER&ACC)"),
    createSvgEl("text", { x: 562, y: 150, class: "journey-out-stat" }, `${serviceClaims} nhận định dịch vụ (ngưỡng ≥ ${mMin})`),
    createSvgEl("text", { x: 562, y: 165, class: "journey-sub" }, `Cặp SER&ACC (SP ∪ dịch vụ): ${totalSerAccPairCount} cặp`),
    createSvgEl("text", { x: 562, y: 179, class: "journey-sub" }, `Bằng chứng: ${serviceEvidenceReviews} review (nhánh DV: ${data.counts.service})`),
  );

  const outFilteredClass = (filteredOut > 0 || mismatches.length > 0)
    ? "journey-out-box journey-out-muted"
    : "journey-out-box is-empty";
  let thirdLineA = "Gồm nhánh cần thận trọng và chưa rõ ràng";
  let thirdLineB = "Không dùng làm bằng chứng nhận định";
  let thirdLineAClass = "journey-sub";
  if (isDisplayOnly) {
    thirdLineA = `MatchGate (display_only): ${mismatches.length} cờ tham khảo`;
    thirdLineB = mismatches.length > 0
      ? "Gắn cờ trên nhánh SP, không cộng vào tổng"
      : "Không tự loại bài hay đổi nhãn spam";
    thirdLineAClass = mismatches.length > 0 ? "journey-sub-context" : "journey-sub";
  } else if (data.counts.context_mismatch > 0) {
    thirdLineA = `Gồm ${data.counts.context_mismatch} bài lệch SP (MatchGate)`;
    thirdLineAClass = "journey-sub-context";
  }
  cardsLayer.append(
    createSvgEl("rect", { x: 548, y: 200, width: 260, height: 78, rx: 10, class: outFilteredClass }),
    createSvgEl("text", { x: 562, y: 219, class: "journey-out-title" }, "Tách lọc ngoài tổng hợp"),
    createSvgEl("text", { x: 562, y: 236, class: "journey-out-stat" }, `${filteredOut} đánh giá ngoài tổng hợp`),
    createSvgEl("text", { x: 562, y: 251, class: thirdLineAClass }, thirdLineA),
    createSvgEl("text", { x: 562, y: 265, class: "journey-sub" }, thirdLineB),
  );

  svg.append(
    createSvgEl("line", { x1: 12, y1: 288, x2: 808, y2: 288, class: "journey-divider" }),
    createSvgEl(
      "text",
      { x: 12, y: 303, class: "journey-footnote" },
      "Sơ đồ luồng khái niệm, độ rộng nhánh không hàm ý tỷ lệ định lượng.",
    ),
  );

  return { svg, interactiveByBucket };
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
    setStatus("Trình duyệt đã chặn mở tab theo dõi chi tiết.", "error");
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
  const details = createEl("details", "trace-collapsible");

  const summary = node("summary");
  const modeLabel = data.trace.execution_model === "per_review_aggregated"
    ? "tổng thời gian cộng dồn theo loại công việc"
    : "tuần tự";
  const sumText = node("span", `Nhật ký thực thi trực tiếp (${data.trace.stages.length} bước, ${modeLabel})`);
  const badge = createEl("span", "badge badge-actual mono", `${data.trace.total_ms} ms`);
  summary.append(sumText, badge);
  details.append(summary);

  const body = createEl("div", "trace-collapsible-body");
  const head = createEl("div", "trace-card-head");
  const hint = createEl(
    "span",
    "hint",
    data.trace.timing_note || "Thời gian đo thực tế cho lượt phân tích vừa chạy (không lưu văn bản gốc).",
  );
  const openBtn = createEl("button", "btn-chip", "Mở trong trình theo dõi chi tiết →");
  openBtn.type = "button";
  openBtn.addEventListener("click", () => openTraceInExplorer(data.trace, data.product.name || "Báo cáo sản phẩm"));
  head.append(hint, openBtn);
  body.append(head);

  const list = createEl("div", "trace-stage-list");
  for (const stage of data.trace.stages) {
    const item = createEl("div", "trace-stage-item");
    item.setAttribute("data-status", stage.status);
    const title = createEl("span", "trace-stage-title", stage.label);
    const statusVi = stage.status === "completed" ? "Hoàn thành" : stage.status === "skipped" ? "Bỏ qua" : stage.status;
    const meta = createEl("span", "trace-stage-meta mono", `${statusVi}, ${formatProductStageDuration(stage)}`);
    const stageSummary = createEl("span", "trace-stage-summary", stage.summary);
    item.append(title, meta, stageSummary);
    list.append(item);
  }
  body.append(list);
  details.append(body);
  parent.append(details);
}

function render(data, rows) {
  if (modelStatus) {
    const models = data.versions.guard_model_id && data.versions.insight_model_id
      ? `${data.versions.guard_model_id} + ${data.versions.insight_model_id}`
      : (data.versions.guard_model_id || "VietTrust");
    modelStatus.textContent = `VietTrust - ${models}, bundle ${data.bundle_id}`;
  }
  const originals = new Map(rows.map((row, i) => [row.review_id ?? `r${i + 1}`, row.text]));
  report.replaceChildren();
  report.hidden = false;
  report.className = "report-shell";
  if (homePrimer) homePrimer.hidden = true;

  const totalClaims = data.strengths.length + data.weaknesses.length;
  const filteredOut = data.counts.flagged + data.counts.uncertain + data.counts.context_mismatch;
  const mismatches = data.reviews.filter((review) => review.match?.status === "MISMATCH");

  // 1. Editorial Report Header & 4-Cell Hairline Ledger
  const header = createEl("section", "panel panel-report-hero");
  header.append(createEl("p", "eyebrow", "Báo cáo tổng hợp đánh giá"));
  const headerHeading = createEl("h2", "report-title", data.product.name || "Báo cáo sản phẩm");
  headerHeading.setAttribute("tabindex", "-1");
  header.append(headerHeading);
  report.append(header);

  const metaRow = createEl("div", "report-meta-row");
  metaRow.append(
    createEl("span", "tag tag-muted", `Danh mục: ${data.product.category}`),
    createEl("span", "tag tag-ok", `${data.counts.valid} hợp lệ / ${data.counts.submitted} đã gửi`),
  );
  if (data.errors.length > 0) {
    metaRow.append(createEl("span", "tag tag-warn", `${data.errors.length} dòng bỏ qua`));
  }
  header.append(metaRow);

  const ledger = createEl("div", "ledger-strip");
  const ledgerItems = [
    ["Dùng tổng hợp sản phẩm", String(data.counts.product), `trên ${data.counts.valid} đánh giá hợp lệ`, "ledger-cell--ok"],
    ["Tách riêng dịch vụ", String(data.counts.service), "giao hàng & người bán", "ledger-cell--service"],
    ["Nội dung cần lưu ý", String(filteredOut), "nhiễu, chưa rõ hoặc cờ khác", "ledger-cell--flag"],
    ["Nhận định đủ ngưỡng", String(totalClaims), `${data.strengths.length} điểm mạnh, ${data.weaknesses.length} điểm yếu`, "ledger-cell--context"],
  ];
  for (const [kLabel, kVal, kSub, kMod] of ledgerItems) {
    const cell = createEl("div", `ledger-cell ${kMod}`);
    cell.append(
      createEl("span", "ledger-label", kLabel),
      createEl("span", "ledger-value", kVal),
      createEl("span", "ledger-sub", kSub),
    );
    ledger.append(cell);
  }
  header.append(ledger);

  const activeWarnings = data.warnings.filter((item) => item !== "NO_CLAIMS");
  if (activeWarnings.length) {
    const warnWrap = createEl("div", "report-warnings-wrap");
    for (const warning of activeWarnings) {
      warnWrap.append(createEl("p", "warning-line", warningText[warning] ?? warning));
    }
    header.append(warnWrap);
  }

  // 2. Primary Results FIRST: Product Strengths & Weaknesses with verbatim evidence
  const { element: claims } = createSection("Điểm mạnh & điểm yếu về sản phẩm", "panel-claims-primary");
  const noClaims = data.warnings.includes("NO_CLAIMS");
  if (noClaims) {
    claims.append(createEl("p", "empty-claims-notice", warningText.NO_CLAIMS));
  } else {
    claims.append(createEl(
      "p",
      "section-sub",
      "Mỗi nhận định chỉ được tổng hợp khi có ít nhất 2 đánh giá riêng biệt cùng hỗ trợ một khía cạnh và sắc thái, luôn gắn trực tiếp về câu gốc.",
    ));
    const cols = createEl("div", "claims-columns");
    drawClaims(cols, "Điểm mạnh nổi bật", "pos", data.strengths, originals);
    drawClaims(cols, "Điểm yếu cần lưu ý", "neg", data.weaknesses, originals);
    claims.append(cols);
  }

  // 3. Signature Experience: Review-to-Evidence Journey SVG + Interactive Quality Filter + MatchGate
  const { element: quality } = createSection("Hành trình từ đánh giá đến bằng chứng", "panel-journey");
  quality.append(createEl(
    "p",
    "section-sub",
    `Theo dõi cách ${data.counts.valid} đánh giá hợp lệ được phân nhóm, tách dịch vụ và hình thành nhận định có trích dẫn. Chọn một nhóm để lọc nhanh danh sách bên dưới.`,
  ));

  let applyBucketQuickFilter = () => {};
  const journeyWrap = createEl("div", "journey-svg-wrap");
  const { svg: journeySvg, interactiveByBucket } = buildJourneySvg(data, mismatches, (key) => applyBucketQuickFilter(key));
  const mMin = Number.isInteger(data.versions?.m_min) ? data.versions.m_min : 2;
  const journeyNote = createEl(
    "p",
    "journey-diagram-note",
    `Lưu ý phân tách đơn vị: cột 2 đếm số đánh giá theo 5 nhánh rời nhau; cột 3 tách rõ số nhận định (ngưỡng m_min = ${mMin}), số cặp khía cạnh dự đoán và số đánh giá được trích dẫn. Khía cạnh Dịch vụ & phụ kiện (SER&ACC) tổng hợp từ cả nhánh sản phẩm và nhánh dịch vụ mà không đếm trùng đánh giá.`,
  );
  journeyWrap.append(journeySvg, journeyNote);
  quality.append(journeyWrap);

  const bar = createSvgEl("svg", {
    viewBox: "0 0 100 5",
    preserveAspectRatio: "none",
    class: "quality-bar-svg",
    role: "img",
    "aria-label": "Thanh phân bố tỷ lệ nhóm đánh giá",
  });
  let offset = 0;
  const legend = createEl("ul", "quality-legend");
  const qualityButtons = new Map();
  const qualitySegments = new Map();
  for (const [bucketKey, labelText] of Object.entries(buckets)) {
    const count = data.counts[bucketKey];
    const width = (100 * count) / data.counts.valid;
    const segment = createSvgEl("rect", {
      x: offset,
      width,
      height: 5,
      class: `bucket-${bucketKey} quality-bar-seg`,
    });
    segment.addEventListener("click", () => applyBucketQuickFilter(bucketKey));
    bar.append(segment);
    qualitySegments.set(bucketKey, segment);
    offset += width;

    const li = node("li");
    const pillBtn = createEl("button", "quality-pill");
    pillBtn.type = "button";
    pillBtn.setAttribute("aria-pressed", "false");
    const swatch = createEl("span", `quality-swatch swatch-${bucketKey}`);
    swatch.setAttribute("aria-hidden", "true");
    pillBtn.append(swatch, node("span", `${labelText}: ${count}`));
    pillBtn.addEventListener("click", () => applyBucketQuickFilter(bucketKey));
    qualityButtons.set(bucketKey, pillBtn);
    li.append(pillBtn);
    legend.append(li);
  }
  const filterHint = createEl("p", "quality-filter-hint", "Nhấn vào một nhóm trên sơ đồ hoặc thanh lọc để xem ngay các đánh giá tương ứng bên dưới.");
  quality.append(bar, legend, filterHint);

  if (data.versions.relevance_mode === "display_only") {
    const clarify = createEl(
      "p",
      "matchgate-clarification",
      mismatches.length
        ? `Kiểm tra độ khớp sản phẩm đang ở chế độ gắn cờ tham khảo: nhóm «Có thể nói về sản phẩm khác» trên biểu đồ vẫn giữ mức ${data.counts.context_mismatch} để không tự ý loại bài viết; ${mismatches.length} đánh giá nghi lệch sản phẩm được liệt kê riêng bên dưới.`
        : "Kiểm tra độ khớp sản phẩm đang ở chế độ gắn cờ tham khảo: hệ thống không tự loại đánh giá mà chỉ gắn cờ riêng nếu phát hiện dấu hiệu nói về loại sản phẩm khác.",
    );
    quality.append(clarify);
  }

  if (mismatches.length) {
    const details = createEl("details", "mismatch-callout");
    details.append(node("summary", `Có thể nói về sản phẩm khác: ${mismatches.length} đánh giá được gắn cờ tham khảo (không đổi nhãn spam)`));
    details.append(node("p", "Đây là kiểm tra tự động theo loại sản phẩm, không phải kết luận gian lận và không thay đổi nhãn lọc nội dung."));
    for (const review of mismatches) {
      const item = createEl("p", "mismatch-item", `${review.review_id}: ${matchReasons[review.match.reason] ?? review.match.reason} `);
      if (review.match.evidence) item.append(node("mark", review.match.evidence));
      details.append(item);
    }
    quality.append(details);
  }

  quality.append(createEl(
    "p",
    "report-disclaimer-box callout-quiet",
    "Phạm vi đọc báo cáo: kết quả tổng hợp tự động từ các đánh giá bạn cung cấp sau khi lọc nhiễu và trích khía cạnh. VietTrust không chấm điểm sao, không đánh giá chất lượng thực tế hay xác minh người mua; mỗi nhận định đều gắn câu trích dẫn gốc để bạn tự đối chiếu.",
  ));

  // 4a. Service & Seller Separation
  const { element: service } = createSection("Dịch vụ và người bán (tách riêng khỏi chất lượng sản phẩm)", "panel-service");
  service.append(createEl(
    "p",
    "section-sub",
    `${data.service.reviews} đánh giá thuộc nhánh dịch vụ; khía cạnh Dịch vụ & phụ kiện (SER&ACC) tổng hợp trên cả nhánh sản phẩm và nhánh dịch vụ: ${data.service.ser_acc_positive} nhận xét tích cực, ${data.service.ser_acc_negative} nhận xét tiêu cực.`,
  ));
  const svcCols = createEl("div", "claims-columns");
  drawClaims(svcCols, "Điểm mạnh dịch vụ", "pos", data.service.strengths, originals);
  drawClaims(svcCols, "Điểm yếu dịch vụ", "neg", data.service.weaknesses, originals);
  service.append(svcCols);

  // 4b. Aspect Breakdown Table
  const { element: aspects } = createSection("Thống kê theo từng khía cạnh", "panel-aspects");
  if (!data.aspects.length) {
    aspects.append(createEl("p", "hint", "Chưa có khía cạnh nào được trích xuất từ nhóm đánh giá dùng tổng hợp."));
  } else {
    const tableWrapper = createEl("div", "table-wrap aspect-table");
    const table = createEl("table", "data-table");
    const thead = node("thead");
    const headings = node("tr");
    for (const heading of ["Khía cạnh", "Tích cực", "Trung tính", "Tiêu cực", "Tổng đánh giá", "Tỷ lệ đếm"]) {
      headings.append(node("th", heading));
    }
    thead.append(headings);
    table.append(thead);
    const tbody = node("tbody");
    for (const aspect of data.aspects) {
      const row = node("tr");
      row.append(node("th", aspect.aspect_vi));
      for (const key of ["positive", "neutral", "negative"]) {
        const percent = aspect.support >= 10 ? ` (${Math.round((100 * aspect[key]) / aspect.support)}%)` : "";
        row.append(node("td", `${aspect[key]}${percent}`));
      }
      row.append(node("td", String(aspect.support)));
      const barCell = node("td");
      const miniSvg = createSvgEl("svg", {
        viewBox: "0 0 100 10",
        class: "aspect-mini-bar",
        "aria-hidden": "true",
      });
      const denom = Math.max(1, aspect.positive + aspect.neutral + aspect.negative);
      let xPos = 0;
      for (const [k, cls] of [["positive", "aspect-bar-pos"], ["neutral", "aspect-bar-neu"], ["negative", "aspect-bar-neg"]]) {
        const w = (100 * aspect[k]) / denom;
        if (w > 0) {
          miniSvg.append(createSvgEl("rect", { x: xPos, y: 0, width: w, height: 10, class: cls }));
          xPos += w;
        }
      }
      barCell.append(miniSvg);
      row.append(barCell);
      tbody.append(row);
    }
    table.append(tbody);
    tableWrapper.append(table);
    aspects.append(tableWrapper);
  }

  // 5. Full Review Explorer (MUST be the last <section> inside #product-report, with .product-filters as first <select> group)
  const { element: all } = createSection("Tất cả review", "panel-explorer");
  const explorerBar = createEl("div", "explorer-header-bar");
  const explorerCount = createEl("p", "explorer-count hint");
  const clearFiltersBtn = createEl("button", "btn-chip", "Xóa bộ lọc");
  clearFiltersBtn.type = "button";
  clearFiltersBtn.hidden = true;
  explorerBar.append(explorerCount, clearFiltersBtn);

  const filters = createEl("div", "product-filters");
  const uniqueSorted = (values) => [...new Set(values.filter(Boolean))].sort();
  const bucket = addFilter(filters, "Lọc theo nhóm review", Object.entries(buckets), "Tất cả nhóm");
  const label = addFilter(
    filters,
    "Lọc theo nhãn",
    uniqueSorted(data.reviews.map((r) => r.label)).map((v) => [v, `${guardClassLabels[v] ?? v} (${v})`]),
    "Tất cả nhãn",
  );
  const state = addFilter(
    filters,
    "Lọc theo trạng thái",
    uniqueSorted(data.reviews.map((r) => r.decision_state)).map((v) => [v, stateLabelsVi[v] ?? v]),
    "Tất cả trạng thái",
  );
  const match = addFilter(
    filters,
    "Lọc theo MatchGate",
    uniqueSorted(data.reviews.map((r) => r.match?.status)).map((v) => [v, matchStatusLabels[v] ?? v]),
    "Tất cả cờ MatchGate",
  );
  const pair = addFilter(
    filters,
    "Lọc theo cặp khía cạnh và sắc thái",
    uniqueSorted(data.reviews.flatMap((r) => r.pairs.map((item) => item.pair))).map((v) => [v, v]),
    "Tất cả cặp khía cạnh",
  );

  const list = createEl("ul", "review-explorer-list");
  function drawReviews() {
    list.replaceChildren();
    const matched = data.reviews.filter((item) =>
      (!bucket.value || item.bucket === bucket.value)
      && (!label.value || item.label === label.value)
      && (!state.value || item.decision_state === state.value)
      && (!match.value || item.match?.status === match.value)
      && (!pair.value || item.pairs.some((entry) => entry.pair === pair.value)));

    const hasActiveFilter = [bucket, label, state, match, pair].some((el) => Boolean(el.value));
    clearFiltersBtn.hidden = !hasActiveFilter;
    explorerCount.textContent = hasActiveFilter
      ? `Đang hiển thị ${matched.length} / ${data.reviews.length} đánh giá khớp bộ lọc`
      : `Tổng cộng ${data.reviews.length} đánh giá hợp lệ`;

    for (const review of matched) {
      const item = createEl("li", `review-item review-item--${review.bucket}`);
      const excerpt = node("details");
      const clsVi = guardClassLabels[review.label] ?? review.label;
      const stVi = stateLabelsVi[review.decision_state] ?? review.decision_state;
      const rawText = String(originals.get(review.review_id) ?? "").trim();
      const snippet = rawText.length > 76 ? `${rawText.slice(0, 76)}…` : rawText;
      const previewPart = snippet ? ` - "${snippet}"` : "";
      excerpt.append(node("summary", `${review.review_id}: ${buckets[review.bucket]} (${clsVi}, ${stVi})${previewPart}`));

      const detailBody = createEl("div", "review-detail-body");
      detailBody.append(createEl("blockquote", "review-full-text", originals.get(review.review_id)));
      if (review.match) {
        detailBody.append(createEl(
          "p",
          "review-meta-line",
          `Kiểm tra khớp sản phẩm (${review.match.status}): ${matchReasons[review.match.reason] ?? review.match.reason}`,
        ));
      }
      if (Array.isArray(review.pairs) && review.pairs.length) {
        const pairsList = createEl("div", "review-pairs-list");
        for (const pairItem of review.pairs) {
          pairsList.append(createEl("p", "review-pair-chip", `Khía cạnh ${pairItem.pair}: ${pairItem.clause}`));
        }
        detailBody.append(pairsList);
      }

      const open = createEl("button", "btn-chip review-inspect-btn", "Kiểm tra chi tiết & giải thích từng từ →");
      open.type = "button";
      open.addEventListener("click", () => {
        const tab = window.open("/review.html", "_blank");
        if (!tab) {
          setStatus("Trình duyệt đã chặn mở trang kiểm tra review.", "error");
          return;
        }
        function sendDraft(event) {
          if (event.origin !== location.origin || event.source !== tab
              || event.data?.type !== "viettrust-review-ready") return;
          window.removeEventListener("message", sendDraft);
          tab.postMessage({ type: "viettrust-review-draft", text: originals.get(review.review_id) }, location.origin);
        }
        window.addEventListener("message", sendDraft);
        window.setTimeout(() => window.removeEventListener("message", sendDraft), 10_000);
      });
      detailBody.append(open);
      excerpt.append(detailBody);
      item.append(excerpt);
      list.append(item);
    }

    if (!list.childElementCount) {
      list.append(createEl("li", "review-empty", "Không có review khớp bộ lọc."));
    }
    if (!hasActiveFilter) {
      for (const error of data.errors) {
        list.append(createEl("li", "review-error-item", `${error.review_id}: ${itemErrors[error.code] ?? error.code}`));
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
    for (const [bucketKey, entries] of interactiveByBucket.entries()) {
      for (const { el, baseClass } of entries) {
        if (!selected) el.setAttribute("class", baseClass);
        else if (selected === bucketKey) el.setAttribute("class", `${baseClass} is-active`);
        else el.setAttribute("class", `${baseClass} is-dimmed`);
      }
    }
    filterHint.textContent = selected
      ? `Đang lọc danh sách đánh giá theo nhóm: ${buckets[selected] ?? selected} (nhấn lại để xem tất cả).`
      : "Nhấn vào một nhóm trên sơ đồ hoặc thanh lọc để xem ngay các đánh giá tương ứng bên dưới.";
  }

  applyBucketQuickFilter = (bucketKey) => {
    bucket.value = bucket.value === bucketKey ? "" : bucketKey;
    syncQualityFilterUi();
    drawReviews();
    if (bucket.value) scrollIntoViewSafely(all, "nearest");
  };

  clearFiltersBtn.addEventListener("click", () => {
    bucket.value = "";
    label.value = "";
    state.value = "";
    match.value = "";
    pair.value = "";
    syncQualityFilterUi();
    drawReviews();
  });

  filters.addEventListener("change", () => {
    syncQualityFilterUi();
    drawReviews();
  });
  syncQualityFilterUi();
  drawReviews();
  all.append(explorerBar, filters, list);

  // 6. Collapsible Technical Details & Execution Trace (<aside> keeps Section 5 as the last <section> in #product-report)
  const techSec = createEl("aside", "panel panel-tech-details");
  techSec.setAttribute("aria-label", "Chi tiết kỹ thuật và nhật ký thực thi");
  techSec.append(createEl("h3", "tech-section-heading", "Chi tiết kỹ thuật & Nhật ký thực thi"));
  const techDetails = createEl("details", "tech-collapsible");
  const techSummary = node("summary");
  techSummary.append(
    node("span", "Phiên bản mô hình, phân bố 4 lớp & định danh kỹ thuật"),
    createEl("span", "tech-summary-meta mono", `bundle ${data.bundle_id}`),
  );
  techDetails.append(techSummary);

  const techBody = createEl("div", "trace-collapsible-body");
  const guardSummary = createEl(
    "p",
    "guard-class-line",
    `Phân bố 4 nhãn bộ lọc: ${Object.entries(data.guard_classes).map(([key, count]) => `${guardClassLabels[key] ?? key} (${key}): ${count}`).join(", ")}`,
  );
  const techLine = createEl(
    "p",
    "report-tech-line mono",
    `Phiên bản kỹ thuật: ${Object.values(data.versions).join(", ")}`,
  );
  techBody.append(guardSummary, techLine);
  techDetails.append(techBody);
  techSec.append(techDetails);
  appendEmbeddedTrace(techSec, data);
  report.append(techSec);

  triggerReveal(report);
  scrollIntoViewSafely(header, "start");
  headerHeading.focus?.({ preventScroll: true });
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
  if (homePrimer) homePrimer.hidden = false;
  setStatus("");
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
  updateReviewCounter();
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
  updateReviewCounter();
});

if (demoBtn) {
  demoBtn.addEventListener("click", () => {
    applySample(samples[0]);
    setStatus("Đã nạp 12 đánh giá mẫu (SmartX Pro 5G). Nhấn nút Phân tích để xem báo cáo có bằng chứng.", "success");
    scrollIntoViewSafely(form, "nearest");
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
      updateReviewCounter();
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
  setStatus("Đang phân tích…", "loading");
  const timeout = setTimeout(() => {
    if (!slot.current(ticket)) return;
    resetReport();
    setStatus("Yêu cầu đã hết thời gian. Hãy thử phân tích lại.", "error");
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
      setStatus(error.message, "error");
      slot.finish(ticket);
      button.disabled = false;
      report.removeAttribute("aria-busy");
      if (homePrimer) homePrimer.hidden = false;
    }
    clearTimeout(timeout);
    return;
  }
  try {
    if (!slot.current(ticket)) return;
    const url = traceToggle?.checked === true ? "/api/v1/product/analyze?include_trace=1" : "/api/v1/product/analyze";
    const data = validateProductResponse(await requestJson(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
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
    setStatus("Đã phân tích xong.", "success");
  } catch (error) {
    if (slot.current(ticket)) {
      report.hidden = true;
      report.replaceChildren();
      if (homePrimer) homePrimer.hidden = false;
      setStatus(errorMessage(error), "error");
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

updateReviewCounter();
void loadModel();
