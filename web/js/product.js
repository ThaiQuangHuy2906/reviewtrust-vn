import { buckets, parseReviewCsv } from "./product-contract.mjs";

const get = (id) => document.getElementById(id);
const form = get("product-form");
const report = get("product-report");
const status = get("product-status");
const warningText = {
  M1_UNCALIBRATED_SMOKE: "Bản thử nghiệm dùng M1, xác suất chưa hiệu chỉnh.",
  CONTEXT_NOT_USED_M1: "M1 chỉ đọc review và bỏ qua ngữ cảnh sản phẩm.",
  CONTEXT_MISSING: "Thiếu mô tả sản phẩm. ReviewGuard chỉ đọc review.",
  CONTEXT_UNUSABLE_AFTER_PREPROCESSING: "Mô tả sản phẩm trống sau khi chuẩn hóa. ReviewGuard chỉ đọc review.",
  CONTEXT_MODEL_NOT_DEPLOYED: "ReviewGuard chạy ở chế độ chỉ đọc review.",
  FEW_USABLE_REVIEWS: "Có ít hơn 5 review dùng để tổng hợp.",
  HIGH_FILTER_SHARE: "Hơn một nửa review hợp lệ được tách khỏi phần tổng hợp.",
  ASPECT_MODEL_UNVALIDATED_CATEGORY: "Mô hình khía cạnh chưa được kiểm định cho danh mục này.",
  CONTEXT_NOT_CHECKED: "Chưa kiểm tra review có khớp sản phẩm không (không nhận ra loại sản phẩm từ tên hoặc mô tả).",
  NO_CLAIMS: "Không có điểm mạnh/yếu nào được ít nhất 2 review cùng nêu",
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

function drawClaims(parent, title, claims, originals) {
  parent.append(node("h3", title));
  for (const claim of claims) {
    const direction = claim.polarity === "POSITIVE" ? "tích cực" : "tiêu cực";
    const count = `${claim.count}/${claim.support} review`;
    const percent = claim.support >= 10 ? ` (${Math.round(100 * claim.count / claim.support)}%)` : "";
    parent.append(node("p", `${claim.aspect_vi}: ${count} có nhận xét ${direction}${percent}`));
    if (claim.mixed) parent.append(node("span", "Ý kiến trái chiều "));
    if (claim.warnings.includes("LOW_SUPPORT")) parent.append(node("span", "Ít dữ liệu"));
    const details = node("details");
    details.append(node("summary", "Xem bằng chứng"));
    for (const item of claim.evidence) {
      const original = originals.get(item.review_id) ?? "";
      const position = original.indexOf(item.clause);
      const evidence = node("p", `${item.review_id} · `);
      if (position < 0) evidence.append(node("mark", item.clause));
      else evidence.append(original.slice(0, position), node("mark", item.clause), original.slice(position + item.clause.length));
      details.append(evidence);
    }
    parent.append(details);
  }
  if (!claims.length) parent.append(node("p", "Chưa có nhận định."));
}

function render(data, rows) {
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
  for (const warning of data.warnings) quality.append(node("p", warningText[warning] ?? warning));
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
  drawClaims(claims, "Điểm mạnh", data.strengths, originals);
  drawClaims(claims, "Điểm yếu", data.weaknesses, originals);
  const aspects = section("Theo khía cạnh");
  const table = node("table");
  const headings = node("tr");
  for (const heading of ["Khía cạnh", "Tích cực", "Trung tính", "Tiêu cực", "Review"]) headings.append(node("th", heading));
  table.append(headings);
  for (const aspect of data.aspects) {
    const row = node("tr");
    for (const key of ["aspect_vi", "positive", "neutral", "negative", "support"]) row.append(node("td", aspect[key]));
    table.append(row);
  }
  aspects.append(table);
  const service = section("Dịch vụ và người bán");
  service.append(node("p", `${data.service.reviews} review · ${data.service.ser_acc_positive} tích cực · ${data.service.ser_acc_negative} tiêu cực`));
  drawClaims(service, "Điểm mạnh", data.service.strengths, originals);
  drawClaims(service, "Điểm yếu", data.service.weaknesses, originals);
  const all = section("Tất cả review");
  const filter = node("select");
  filter.setAttribute("aria-label", "Lọc theo nhóm review");
  filter.append(node("option", "Tất cả nhóm"));
  filter.firstChild.value = "";
  for (const [bucket, label] of Object.entries(buckets)) {
    const option = node("option", label);
    option.value = bucket;
    filter.append(option);
  }
  const list = node("ul");
  function drawReviews() {
    list.replaceChildren();
    for (const review of data.reviews.filter((item) => !filter.value || item.bucket === filter.value)) {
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
    if (!filter.value) {
      for (const error of data.errors) list.append(node("li", `${error.review_id} · ${error.code}`));
    }
  }
  filter.addEventListener("change", drawReviews);
  drawReviews();
  all.append(filter, list);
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
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  report.hidden = true;
  status.textContent = "Đang phân tích…";
  try {
    const csv = get("csv").files[0];
    if (csv?.size > 1024 * 1024) throw new Error("Tệp CSV vượt quá 1 MiB.");
    const rows = csv ? parseReviewCsv(await csv.text()) :
      get("reviews").value.split(/\r?\n/u).filter((line) => line.trim()).map((text) => ({ text }));
    if (!rows.length) throw new Error("Nhập ít nhất một review.");
    const response = await fetch("/api/v1/product/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        product: Object.fromEntries(["name", "category", "description"].map((key) => [key, get(key).value || null])),
        reviews: rows,
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message ?? "Không thể phân tích yêu cầu.");
    render(data, rows);
    status.textContent = "Đã phân tích xong.";
  } catch (error) {
    status.textContent = error.message || "Không thể phân tích yêu cầu.";
  } finally {
    button.disabled = false;
  }
});
