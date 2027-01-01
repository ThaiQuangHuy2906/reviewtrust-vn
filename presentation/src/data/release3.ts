// Verified public Azure Container Apps release-3 evidence.
// Cross-checked automatically by presentation/tests/math.test.mjs against
// reproducibility/release/release3_azure_acceptance.json and
// reproducibility/release/release3_r05_load_test.json.
// Kept outside web/js/evidence-data.mjs so tracked_app_sources() (181/181
// source_sha256) remains byte-identical to deployed release-3 (ebc7b59).

export const RELEASE3_DEPLOYED = {
  tag: "release-3",
  sourceCommit: "ebc7b5979eafa77324a8608d9baf5c323a80b736",
  shortCommit: "ebc7b59",
  bundleId: "0f54d7e49fa0",
  ociIndexDigest: "sha256:be8c04c54540e17435a67f4fd051ff95a75258be704ac8369e9c64c539e022ea",
  publicUrl: "https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io",
  guardModel: "M4 (vinai/phobert-base, MIT, seed 42, T = 1,212031)",
  insightModel: "I2 (vinai/phobert-base, MIT, seed 42, tau = 0,50)",
  matchgateMode: "display_only",
  productImportFlag: false,
  hosting: "Azure Container Apps (Malaysia West, 2 vCPU / 4 GiB, min 0 / max 2)",
  rollback: {
    tag: "release-2",
    bundleId: "2377ef1b19bb",
    ociIndexDigest: "sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea",
  },
  audit: {
    appFilesAllowed: 230,
    layersScanned: 14,
    layerFilesScanned: 47147,
    credentialMatchesOutsideHfXet: 0,
    pagesVerified: 6,
  },
  coldStartS: 26.462,
  coldStartBudgetS: 120.0,
  memory: {
    cgroupPeakGiB: 1.2862,
    procSumVmHwmGiB: 2.1321,
    budgetGiB: 3.6,
  },
  r05: {
    durationS: 312.0,
    concurrentUsers: 2,
    totalRequests: 124,
    http200: 103,
    http429: 21,
    http5xx: 0,
    endpoints: {
      analyze: { p50s: 0.1245, p95s: 0.9816, maxS: 9.2108, budgetS: 1.5 },
      explain: { p50s: 0.5169, p95s: 1.858, maxS: 2.0618, budgetS: 10.0 },
      product50: { p50s: 6.726, p95s: 10.3853, maxS: 16.229, budgetS: 20.0 },
      batch200: { p50s: 2.8894, p95s: 2.941, maxS: 2.9468, budgetS: 60.0 },
    },
  },
} as const;

export interface LiveDemoStep {
  readonly stepNumber: number;
  readonly window: string;
  readonly shortTitle: string;
  readonly slideSummary: string;
  readonly modalDetail: string;
}

export interface AdaptiveDemoPath {
  readonly id: "quick" | "standard" | "extended";
  readonly label: string;
  readonly durationHint: string;
  readonly steps: readonly number[];
  readonly summary: string;
}

/**
 * Reference Live Demo paths for Nguyễn Văn Minh (adaptable to actual announced time slot;
 * 5 minutes is a preparation reference, NOT an official course constraint).
 */
export const ADAPTIVE_DEMO_PATHS: readonly AdaptiveDemoPath[] = [
  {
    id: "quick",
    label: "Nhanh (2–3 phút)",
    durationHint: "2–3 phút tham chiếu",
    steps: [2, 3, 4],
    summary: "Chạy ngay 12 đánh giá mẫu (định tuyến 4 nhóm + trích dẫn m_min = 2) và 1 ca biên MIXED_EVIDENCE trên /review.html.",
  },
  {
    id: "standard",
    label: "Chuẩn tham chiếu (5 phút)",
    durationHint: "5 phút tham chiếu",
    steps: [1, 2, 3, 4, 5],
    summary: "Đủ 5 bước B1–B5: xác nhận release-3 → 12 đánh giá mẫu → Execution Trace → ca biên MIXED_EVIDENCE & Occlusion → /model.html & Q&A.",
  },
  {
    id: "extended",
    label: "Mở rộng (7+ phút / Q&A)",
    durationHint: "7+ phút tham chiếu",
    steps: [1, 2, 3, 4, 5],
    summary: "Đủ B1–B5 cộng thêm nhập thử câu đánh giá trực tiếp từ giảng viên, kiểm tra cờ MatchGate và thử so sánh câu mất dấu tiếng Việt.",
  },
] as const;

/**
 * Single Source of Truth for Minh's reference 5-step Live Demo flow, shared by
 * PresenterConsole.tsx and LiveDemoModal (Overlays.tsx).
 */
export const LIVE_DEMO_5MIN_STEPS: readonly LiveDemoStep[] = [
  {
    stepNumber: 1,
    window: "00:00 – 00:30",
    shortTitle: "Mở đầu & sẵn sàng",
    slideSummary: "Mở Azure release-3 (2 vCPU / 4 GiB, /readyz 200), không gọi API ngoài, không lưu PII.",
    modalDetail: "Mở / trên Azure release-3, xác nhận trạng thái sẵn sàng (2 vCPU / 4 GiB), không gọi API ngoài và không lưu hay ghi log bình luận.",
  },
  {
    stepNumber: 2,
    window: "00:30 – 02:00",
    shortTitle: "Phân loại & định tuyến",
    slideSummary: "Chạy 12 đánh giá mẫu: thanh phân bố các nhóm công khai (Sản phẩm, Dịch vụ, Thận trọng, Chưa rõ).",
    modalDetail: "Bấm “Thử 12 đánh giá mẫu” → “Phân tích” → chỉ ra thanh phân bố nhóm công khai (Sản phẩm, Dịch vụ tách riêng, Cần thận trọng, Chưa rõ ràng), không xóa ngầm.",
  },
  {
    stepNumber: 3,
    window: "02:00 – 03:30",
    shortTitle: "Khía cạnh, MatchGate & Trace",
    slideSummary: "Điểm mạnh/yếu kèm câu gốc (m_min = 2), cờ MatchGate display_only và Execution Trace đo thật.",
    modalDetail: "Chỉ ra Điểm mạnh/yếu kèm câu trích dẫn gốc (m_min = 2), cờ MatchGate display_only; bấm “Mở trong trình theo dõi chi tiết” (/explore.html) tua từng bước ?include_trace=1 với độ trễ đo thật.",
  },
  {
    stepNumber: 4,
    window: "03:30 – 04:30",
    shortTitle: "Ca biên MIXED_EVIDENCE & Occlusion",
    slideSummary: "Chạy ca MIXED_EVIDENCE thật trên /review.html và Giải thích độ nhạy theo từ (phi nhân quả).",
    modalDetail: "Mở /review.html, dán câu đã kiểm chứng: “Mới khui hộp thấy giống ảnh, giao hàng nhanh đóng gói kỹ, chưa test pin, 5 sao lấy xu.” (M4 thật: NO-SPAM 49,15%, SPAM-2 48,83%, q = 50,85% → MIXED_EVIDENCE); bấm “Giải thích dự đoán” và đọc câu rào phi nhân quả.",
  },
  {
    stepNumber: 5,
    window: "04:30 – 05:00",
    shortTitle: "Tổng kết & Phản biện",
    slideSummary: "Chốt ranh giới hỗ trợ đối chiếu, kiểm tra /model.html và mở phiên Q&A.",
    modalDetail: "Đối chiếu nhanh /model.html (bundle 0f54d7e49fa0, D-131 FRR 5,56%), chốt ranh giới hỗ trợ đối chiếu (không chấm điểm tin cậy, không kết tội gian lận) và mời hội đồng đặt câu hỏi phản biện.",
  },
] as const;
