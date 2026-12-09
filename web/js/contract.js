/** Public B04 semantics. Never derive a decision state from rounded values. */
export const LABELS = Object.freeze({
  "NO-SPAM": ["Review bình thường", "Nhận xét về sản phẩm theo bộ nhãn ViSpamReviews; không xác minh người mua hay chất lượng sản phẩm."],
  "SPAM-1": ["Nội dung quảng cáo hoặc gây hiểu nhầm", "Bộ dữ liệu dùng nhãn này cho review giả nhằm đánh lừa người mua. Dự đoán không xác minh ý định của người viết."],
  "SPAM-2": ["Chỉ nói về thương hiệu, người bán hoặc giao hàng", "Review có thể trung thực và hữu ích về dịch vụ, nhưng không cung cấp nhận xét về chất lượng sản phẩm."],
  "SPAM-3": ["Không phải nội dung review có nghĩa", "Nội dung không phải review sản phẩm theo bộ nhãn, như ký tự rời rạc, chuỗi emoji hoặc quảng cáo."],
});
export const STATES = Object.freeze({
  NO_SPAM_TOP: "Mô hình nghiêng về: review bình thường",
  SPAM_TOP: "Mô hình nghiêng về: ",
  MIXED_EVIDENCE: "Kết quả chưa rõ ràng",
});
export const WARNINGS = Object.freeze({
  M1_UNCALIBRATED_SMOKE: "M1 đang ở bản thử nghiệm, chưa hiệu chỉnh xác suất và chưa đánh giá Test.",
  CONTEXT_NOT_USED_M1: "Thông tin sản phẩm đã gửi kèm không được M1 sử dụng.",
  NOT_A_G5_RELEASE_BUNDLE: "Đây chưa phải bundle phát hành G5.",
  CONTEXT_MISSING: "Thiếu mô tả sản phẩm.",
  CONTEXT_UNUSABLE_AFTER_PREPROCESSING: "Mô tả sản phẩm không có token dùng được sau tiền xử lý.",
  CONTEXT_MODEL_NOT_DEPLOYED: "ReviewGuard chỉ dùng nội dung review.",
  REVIEW_TRUNCATED: "Review vượt giới hạn token. Mô hình chỉ đọc phần đầu.",
});
export const EXPLANATION_TARGETS = Object.freeze({
  "NO-SPAM": "NO-SPAM (Review bình thường)",
  "SPAM-1": "SPAM-1 (Quảng cáo / gây hiểu nhầm)",
  "SPAM-2": "SPAM-2 (Thương hiệu / người bán / giao hàng)",
  "SPAM-3": "SPAM-3 (Không phải review có nghĩa)",
  "ANY-SPAM": "ANY-SPAM (Tổng xác suất nhóm spam)",
});
export const EXPLANATION_REASONS = Object.freeze({
  TIMEOUT: "Giải thích quá thời gian xử lý (30 giây). Kết quả dự đoán phía trên vẫn giữ nguyên giá trị.",
  UNSUPPORTED_MODEL: "Mô hình hiện tại chưa hỗ trợ giải thích theo từng từ. Kết quả dự đoán phía trên vẫn hợp lệ.",
});
export const formatExplanationWord = (word) => String(word).replaceAll("_", " ");
export const signedDelta = (delta) => `${delta >= 0 ? "+" : "−"}${Math.abs(delta).toFixed(3).replace(".", ",")}`;
export const EXAMPLES = Object.freeze([
  "Tôi dùng tai nghe để học trực tuyến, giọng nói nghe rõ nhưng đeo lâu hơi đau tai.",
  "Bưu kiện đến vào chiều nay, hộp được bọc kỹ và nhân viên giao hàng lịch sự.",
  "Bàn phím gõ êm, tuy nhiên phím cách hơi cứng khi nhấn ở cạnh bên.",
]);
export const codepoints = (text) => Array.from(text).length;
export const percent = (value) => new Intl.NumberFormat("vi-VN", {
  style: "percent", minimumFractionDigits: 2, maximumFractionDigits: 2,
}).format(value);
const probability = (value) => typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1;
const record = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const identifier = (value) => typeof value === "string" && value.length > 0 && value.length <= 200;

export function validateIdentity(value) {
  if (!record(value) || !identifier(value.bundle_id) || value.inference_mode !== "review_only"
      || !record(value.calibration)) throw new Error("INVALID_RESPONSE");
  const { applied, temperature } = value.calibration;
  const calibrated = value.model_id === "M4" && applied === true
    && typeof temperature === "number" && temperature >= 0.05 && temperature <= 20;
  const smoke = ["M1", "M1_experimental"].includes(value.model_id) && applied === false && temperature === 1;
  if (!calibrated && !smoke) {
    throw new Error("INVALID_RESPONSE");
  }
  return value;
}

export function validatePrediction(value) {
  validateIdentity(value);
  const p = value.prediction;
  if (!record(p) || !Object.hasOwn(LABELS, p.label) || !Object.hasOwn(STATES, p.decision_state)
      || !record(p.probabilities) || Object.keys(p.probabilities).length !== 4
      || !Object.keys(LABELS).every((label) => probability(p.probabilities[label]))
      || Math.abs(Object.values(p.probabilities).reduce((a, b) => a + b, 0) - 1) > 1e-6
      || !probability(p.spam_probability) || Math.abs(p.spam_probability - (1 - p.probabilities["NO-SPAM"])) > 1e-6
      || !Array.isArray(value.warnings) || !value.warnings.every((item) => typeof item === "string")) {
    throw new Error("INVALID_RESPONSE");
  }
  return value;
}

const VALID_EXPLANATION_STATUS = new Set(["complete", "partial", "unavailable"]);
const validAttribution = (item) => record(item)
  && Number.isInteger(item.word_index) && item.word_index >= 0
  && typeof item.word === "string"
  && typeof item.delta === "number" && Number.isFinite(item.delta);

export function validateExplanation(value) {
  validatePrediction(value);
  const exp = value.explanation;
  if (!record(exp) || !VALID_EXPLANATION_STATUS.has(exp.status)
      || exp.method !== "word_mask_occlusion_v1"
      || !Object.hasOwn(EXPLANATION_TARGETS, exp.target)
      || !probability(exp.baseline_probability)
      || (exp.display_text !== null && typeof exp.display_text !== "string")
      || (exp.reason !== null && exp.reason !== undefined && typeof exp.reason !== "string")
      || !Number.isInteger(exp.evaluated_words) || exp.evaluated_words < 0
      || !Number.isInteger(exp.eligible_words) || exp.eligible_words < 0
      || !Array.isArray(exp.top_positive) || !exp.top_positive.every(validAttribution)
      || !Array.isArray(exp.top_negative) || !exp.top_negative.every(validAttribution)) {
    throw new Error("INVALID_RESPONSE");
  }
  return value;
}

export function retrySeconds(header, now = Date.now()) {
  if (!header) return null;
  const value = /^\d+$/.test(header) ? Number(header) : Math.ceil((Date.parse(header) - now) / 1000);
  return Number.isFinite(value) && value >= 0 ? value : null;
}

export class RequestError extends Error {
  constructor(status, message, retryAfter = null) {
    super(message);
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

export async function requestJson(url, options = {}, fetcher = fetch) {
  const response = await fetcher(url, { ...options, cache: "no-store", credentials: "same-origin" });
  let value;
  try {
    if (!response.headers.get("content-type")?.includes("application/json")) throw new Error();
    value = await response.json();
  } catch {
    if (response.ok) throw new Error("INVALID_RESPONSE");
  }
  if (!response.ok) {
    const message = typeof value?.message === "string" ? value.message : "API trả về lỗi không đúng định dạng.";
    throw new RequestError(response.status, message, retrySeconds(response.headers.get("retry-after")));
  }
  return value;
}

export function errorMessage(error) {
  if (!(error instanceof RequestError)) {
    return error?.message === "INVALID_RESPONSE"
      ? "Phản hồi API không hợp lệ. Chưa thể hiển thị kết quả; hãy thử lại."
      : "Không kết nối được API hoặc yêu cầu đã hết thời gian. Nội dung vẫn được giữ để bạn thử lại.";
  }
  const prefix = ({
    413: "Nội dung yêu cầu quá lớn.",
    422: "Hãy kiểm tra lại nội dung nhập.",
    429: "Đã đạt giới hạn yêu cầu.",
    503: "Dịch vụ chưa sẵn sàng. Hãy thử lại sau.",
    504: "Yêu cầu đã hết thời gian. Hãy thử lại.",
  })[error.status] || "Chưa thể hoàn tất phân tích.";
  const retry = error.status === 429 && error.retryAfter !== null
    ? ` Thử lại sau ${error.retryAfter} giây.` : "";
  return `${prefix}${retry} ${error.message}`;
}

/** Superseded requests cannot publish, even when abort is ignored by transport. */
export class RequestSlot {
  generation = 0;
  controller = null;
  begin() {
    if (this.controller) return null;
    this.controller = new AbortController();
    return { generation: ++this.generation, signal: this.controller.signal };
  }
  current(ticket) { return ticket.generation === this.generation; }
  finish(ticket) { if (this.current(ticket)) this.controller = null; }
  invalidate() {
    this.generation += 1;
    this.controller?.abort();
    this.controller = null;
  }
}
