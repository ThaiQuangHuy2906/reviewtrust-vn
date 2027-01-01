export interface SlideMeta {
  readonly id: string;
  readonly badge: string;
  readonly tier: "core" | "extended";
  readonly variant: "main" | "example" | "appendix" | "hero" | "transition" | "close";
  readonly phase: "academic" | "demo-transition" | "post-demo-qa";
  readonly title: string;
  readonly subtitle: string;
  /** Optional per-reveal-step headlines so each state communicates one focused question or takeaway. */
  readonly stepTitles?: readonly string[];
  /** Optional per-reveal-step subtitles (empty strings suppress redundant multi-step subtitles). */
  readonly stepSubtitles?: readonly string[];
  /** Optional per-reveal-step academic attribution footers (empty strings suppress redundant footers). */
  readonly stepFooters?: readonly string[];
  /** Quiet uppercase section label in the top-right v0.2 header. */
  readonly sectionLabel: string;
  /** Clean academic attribution or illustration qualifier in the bottom-left footer (ZERO repo paths or internal JSON filenames). */
  readonly footerSource: string;
  readonly section: string;
  readonly speaker: "Huy" | "Minh";
  readonly durationSec: number;
  readonly stepLabels: readonly string[];
  readonly objective: string;
  readonly takeaway: string;
  /** Internal evidence mapping strictly for Presenter Reference / Technical Appendix traceability. */
  readonly evidenceRef: string;
  /** Layer A: Concise spoken delivery script with reveal cues (explains concepts, never reads slides verbatim). */
  readonly deliveryScript: string;
  /** Layer B: Technical reference (formulas, exact denominators, internal IDs/JSON traceability, Q&A & Appendix links). */
  readonly presenterReference: string;
  /** What to trim if running > 30s behind without dropping scientific qualifications. */
  readonly shortPathCue: string;
  /** Brief verbal bridge to the next slide, speaker handoff, Live Demo, or Q&A. */
  readonly transitionCue: string;
}

export interface InternalStepSpec {
  readonly slideId: string;
  readonly step: number;
  /** Meaningful sequential explanation sub-steps inside this reveal state. */
  readonly labels: readonly string[];
  /** Complete summary sub-step rendered in concise routes (5p/10p) and Static PDF/PPTX. */
  readonly defaultSummarySubStep: number;
}

/**
 * Single Source of Truth for all multi-step scientific visualizations across the deck.
 * Free exploration controls (S06b query presets/3D orbit, S10a custom T slider, S08b/S10b
 * alternate views) stay outside this sequential contract so keyboard presentation stays fluid.
 */
export const INTERNAL_STEP_SPECS: readonly InternalStepSpec[] = [
  {
    slideId: "s05",
    step: 0,
    labels: [
      "1. Động: Row CV (chồng lấn sản phẩm)",
      "2. Động: Group CV (khóa trọn nhóm sản phẩm)",
      "3. So sánh song song tổng hợp",
    ],
    defaultSummarySubStep: 2,
  },
  {
    slideId: "s06",
    step: 0,
    labels: [
      "1. Ma trận biểu diễn H (5 token × 3 chiều minh họa)",
      "2. Áp mặt nạ m_i (loại token đặc biệt và đệm)",
      "3. Cộng từng chiều và chia 3 tạo vector h_r",
    ],
    defaultSummarySubStep: 2,
  },
  {
    slideId: "s06",
    step: 1,
    labels: [
      "1. Tính điểm tương đồng s_k (che cửa sổ đệm bằng −∞)",
      "2. Chuẩn hóa Softmax tạo trọng số α_k (tổng bằng 1)",
      "3. Tổng hợp vector ngữ cảnh d trên mặt phẳng bao lồi 3D",
    ],
    defaultSummarySubStep: 2,
  },
  {
    slideId: "s10",
    step: 0,
    labels: [
      "1. Trước hiệu chỉnh (T = 1,000 → 53,16% Sản phẩm)",
      "2. Sau hiệu chỉnh (T = 1,212031 → 47,81% Chưa rõ ràng)",
    ],
    defaultSummarySubStep: 1,
  },
];

export interface RouteStop {
  readonly slideId: string;
  readonly step: number;
  /** Optional internal visualization sub-step (defaults to 0 for single-step reveals). */
  readonly subStep?: number;
  readonly durationSec: number;
  /** Optional depth-tailored spoken script for routes or specific internal sub-steps. */
  readonly spokenCue?: string;
}

export interface AdaptiveDeliveryPath {
  readonly id: "5m" | "10m" | "15m" | "20m" | "full";
  readonly shortLabel: string;
  readonly title: string;
  readonly depthProfile: string;
  /** Reference total academic budget (plannedAcademicSec + reserveSec); null = free stopwatch (Full). Live Demo is timed separately. */
  readonly budgetSec: number | null;
  /** Sum of per-stop planned academic durations (Huy + Minh, excluding Live Demo and S18). */
  readonly plannedAcademicSec: number;
  /** Transition/pacing reserve inside budgetSec (budgetSec - plannedAcademicSec); null when budgetSec is null. */
  readonly reserveSec: number | null;
  readonly demoHint: string;
  readonly speakerSplit: string;
  readonly includedSlideIds: readonly string[];
  readonly stops: readonly RouteStop[];
  readonly skippedNote: string;
  readonly summary: string;
}

function buildAdaptivePath(
  cfg: Omit<AdaptiveDeliveryPath, "plannedAcademicSec" | "reserveSec" | "includedSlideIds">,
): AdaptiveDeliveryPath {
  const plannedAcademicSec = cfg.stops.reduce((acc, st) => acc + st.durationSec, 0);
  const reserveSec = cfg.budgetSec === null ? null : cfg.budgetSec - plannedAcademicSec;
  const includedSlideIds = Array.from(new Set(cfg.stops.map((st) => st.slideId)));
  return { ...cfg, plannedAcademicSec, reserveSec, includedSlideIds };
}

/**
 * Five state-level adaptive delivery routes on ONE canonical 18-slide deck (39 states).
 * B03/B04/B05 SSOT: plannedAcademicSec and includedSlideIds are computed directly from
 * `stops` so stop totals, route totals, and Huy/Minh splits never drift.
 * Course PDFs do NOT specify an official defense date or fixed duration;
 * these routes are preparation profiles with genuinely different content depth,
 * never official course limits. S18 always follows S17 (after Minh's Live Demo).
 */
export const ADAPTIVE_DELIVERY_PATHS: readonly AdaptiveDeliveryPath[] = [
  buildAdaptivePath({
    id: "5m",
    shortLabel: "5p",
    title: "Lộ trình 5 phút: Tổng quan nghiên cứu (tham chiếu)",
    depthProfile: "Research Overview (11 trạng thái học thuật + S18, ~26s/trạng thái)",
    budgetSec: 5 * 60,
    demoHint: "Demo nhanh 2–3 phút riêng (hoặc lồng Q&A)",
    speakerSplit: "Học thuật kế hoạch 290s = Huy 165s (6 trạng thái: S01, S02a, S03b, S05a, S08a, S09a) + Minh 125s (5 trạng thái: S12c, S15a, S16a–b, S17) | Quỹ tham chiếu 300s = 290s + 10s dự phòng | Live Demo & S18 tính riêng",
    stops: [
      {
        slideId: "s01",
        step: 0,
        durationSec: 15,
        spokenCue: "Chào thầy. Em là Huy, cùng Minh trình bày VietTrust: lọc nhiễu đánh giá tiếng Việt và tổng hợp báo cáo có trích dẫn; trọng tâm Học máy là kiểm chứng vai trò ngữ cảnh sản phẩm.",
      },
      {
        slideId: "s02",
        step: 0,
        durationSec: 30,
        spokenCue: "Bốn bình luận minh họa đều chấm 5 sao nhưng chỉ câu đầu nhận xét sản phẩm. Trên dữ liệu thật, 93,3% Train (13.322/14.284) chấm 5 sao và 26,4% toàn tập là nhiễu. VietTrust lọc công khai 4 nhóm, không chấm điểm tin cậy và không dùng LLM.",
      },
      {
        slideId: "s03",
        step: 1,
        durationSec: 25,
        spokenCue: "Bài toán Học có giám sát 4 lớp (NO-SPAM và 3 nhóm SPAM) kiểm chứng câu hỏi nghiên cứu trung tâm RQ1 bằng hai phương án trên cùng PhoBERT: M4 chỉ sử dụng nội dung đánh giá (Hướng A), và M5 bổ sung ngữ cảnh mô tả cùng danh mục sản phẩm (Hướng B) trên sản phẩm chưa từng thấy.",
      },
      {
        slideId: "s05",
        step: 0,
        subStep: 2,
        durationSec: 30,
        spokenCue: "Vì 99,3% dòng Test trùng sản phẩm đã thấy trong Train và nhiều sản phẩm dùng chung văn bản mô tả, nhóm xây dựng song song Row CV và Group CV (gom 1.684 sản phẩm thành 1.637 nhóm độc lập) và chọn Macro-F1 đánh giá bình đẳng 4 lớp.",
      },
      {
        slideId: "s08",
        step: 0,
        durationSec: 35,
        spokenCue: "Trên 3.963 đánh giá Test chấm 1 lần duy nhất, phương án chỉ đọc nội dung đánh giá M4 (PhoBERT) đạt 77,18% Macro-F1, vượt SVM cân bằng M2w +5,15 pp (p_Holm = 0,0020) và vượt bản tái lập R1 +9,34 pp; trong khi phương án thêm ngữ cảnh mô tả và danh mục M5 đạt 75,58% (−1,60 pp, không có ý nghĩa thống kê).",
      },
      {
        slideId: "s09",
        step: 0,
        durationSec: 30,
        spokenCue: "Trên Train Group CV (1.637 nhóm sản phẩm chưa thấy trong fold huấn luyện), M5 chỉ chênh +0,30 pp với 95% CI [−1,08; +1,71] (p = 0,673): chưa đủ bằng chứng ngữ cảnh cải thiện. M5 trượt 3 tiêu chí trước Test nên chốt M4.",
      },
      {
        slideId: "s12",
        step: 2,
        durationSec: 30,
        spokenCue: "Cảm ơn Huy. Đường ống ứng dụng dùng M4 đã hiệu chỉnh xác suất chia công khai 4 nhánh không xóa ngầm; nhánh Sản phẩm và Dịch vụ qua mô hình trích khía cạnh ReviewInsight I2, bộ luật MatchGate chỉ gắn cờ tham khảo và chỉ lập nhận định khi có ≥ 2 đánh giá đồng thuận.",
      },
      {
        slideId: "s15",
        step: 0,
        durationSec: 30,
        spokenCue: "Đánh giá đầu cuối trên 30 sản phẩm kiểm thử (dùng dự đoán OOF tách nhóm sản phẩm): ReviewGuard cắt bằng chứng nhiễm spam từ 13,74% xuống 4,59% (−9,15 pp), giữ nguyên Recall 75,29% và hơn lọc ngẫu nhiên +10,12 pp trên chuẩn nhãn spam.",
      },
      {
        slideId: "s16",
        step: 0,
        durationSec: 25,
        spokenCue: "Ba kết quả cốt lõi: +5,15 pp Macro-F1 trên Test, giảm 68,7% sai số hiệu chỉnh ECE-15 và giảm 9,15 pp nhiễm spam đầu cuối; đồng thời xác lập kết luận trung thực rằng chưa đủ bằng chứng ngữ cảnh giúp trên nhóm sản phẩm chưa thấy.",
      },
      {
        slideId: "s16",
        step: 1,
        durationSec: 25,
        spokenCue: "Ba giới hạn cần minh bạch là nhạy mất dấu (−32,31 pp), câu ngắn ≤ 5 từ và sụt Recall I2 khi chuyển miền ngoài điện thoại (chiếm 28/33 lỗi báo cáo); ưu tiên số một là bổ sung dữ liệu khía cạnh đa danh mục cho I2.",
      },
      {
        slideId: "s17",
        step: 0,
        durationSec: 15,
        spokenCue: "Phần tổng quan nghiên cứu kết thúc tại đây. Ngay sau đây, em mở trực tiếp ứng dụng VietTrust để trình diễn luồng xử lý thực tế.",
      },
      {
        slideId: "s18",
        step: 0,
        durationSec: 0,
      },
    ],
    skippedNote: "Lộ trình 5p đi thẳng mạch tổng quan 11 trạng thái học thuật (thời lượng học thuật kế hoạch 290s = Huy 165s + Minh 125s; quỹ tham chiếu 300s = 290s + 10s dự phòng; Live Demo tính riêng). Giới thiệu rõ M4 chỉ đọc đánh giá vs M5 thêm ngữ cảnh SP ngay tại S03b trước khi xem kết quả S08a; bỏ chi tiết kiến trúc S06, S07, S10, S11, S13, S14. Có thể mở trực tiếp slide bất kỳ khi phản biện rồi bấm Về lộ trình.",
    summary: "Research Overview cô đọng: Bài toán → RQ1 & M4 vs M5 → Group CV → Test +5,15 pp → RQ1 Group CV +0,30 pp → Đường ống 6 khâu → Đầu cuối −9,15 pp → Kết luận & Giới hạn → Demo → Q&A.",
  }),
  buildAdaptivePath({
    id: "10m",
    shortLabel: "10p",
    title: "Lộ trình 10 phút: Bảo vệ cốt lõi (tham chiếu)",
    depthProfile: "Essential Academic Defense (19 trạng thái học thuật + S18, ~29s/trạng thái)",
    budgetSec: 10 * 60,
    demoHint: "Demo nhanh 2–3 phút hoặc chuẩn tham chiếu 5 phút riêng",
    speakerSplit: "Học thuật kế hoạch 560s = Huy 310s (10 trạng thái: S01–S06b, S08a, S09a) + Minh 250s (9 trạng thái: S10a, S12c, S13a–b, S15a–b, S16a–b, S17) | Quỹ tham chiếu 600s = 560s + 40s dự phòng | Live Demo & S18 tính riêng",
    stops: [
      { slideId: "s01", step: 0, durationSec: 20, spokenCue: "Chào thầy. Em là Thái Quang Huy, cùng Nguyễn Văn Minh trình bày đồ án VietTrust: lọc nhiễu đánh giá sản phẩm tiếng Việt và tổng hợp báo cáo có trích dẫn." },
      { slideId: "s02", step: 0, durationSec: 30, spokenCue: "Bốn câu minh họa đều chấm 5 sao nhưng chỉ một câu nói về chất lượng sản phẩm. Thực tế 93,3% tập Train chấm 5 sao còn 26,4% toàn tập là nhiễu; VietTrust tách bạch công khai 4 nhóm, không chấm điểm tin cậy và không dùng LLM." },
      { slideId: "s03", step: 0, durationSec: 30, spokenCue: "Nhóm phát biểu bài toán Học có giám sát 4 lớp trả về một phân phối xác suất duy nhất trên NO-SPAM và 3 lớp SPAM, tách riêng bộ phân loại này với tầng ứng dụng phía sau." },
      { slideId: "s03", step: 1, durationSec: 25, spokenCue: "Câu hỏi trung tâm RQ1 đối chiếu hai phương án trên cùng PhoBERT: chỉ đọc nội dung đánh giá (M4) so với bổ sung ngữ cảnh mô tả và danh mục sản phẩm (M5) trên sản phẩm chưa từng thấy." },
      { slideId: "s04", step: 0, durationSec: 35, spokenCue: "Hai bộ huấn luyện chính là ViSpamReviews (19.836 dòng) và UIT-ViSD4SA (11.122 đánh giá điện thoại). Thách thức lớn là lệch lớp 49,8 : 1 trên Train (SPAM-1 chỉ 211 mẫu, Dev chỉ 17 mẫu) và 99,3% dòng Test trùng sản phẩm Train." },
      { slideId: "s05", step: 0, subStep: 2, durationSec: 35, spokenCue: "Vì chồng lấn sản phẩm và 25 cụm dùng chung mô tả, nhóm dùng song song Row CV và Group CV (1.637 nhóm độc lập), chọn Macro-F1 đánh giá bình đẳng 4 lớp và khóa thiết kế trước khi mở Dev/Test." },
      { slideId: "s06", step: 0, subStep: 2, durationSec: 35, spokenCue: "Mô hình M4 chỉ đọc đánh giá: PhoBERT-base xuất ma trận N × 768, qua Masked Mean Pooling loại token đặc biệt và đệm (m = 0), chỉ lấy trung bình các token nội dung ra vector đại diện 768 chiều." },
      { slideId: "s06", step: 1, subStep: 2, durationSec: 35, spokenCue: "Mô hình M5 bổ sung ngữ cảnh: nhánh đánh giá khởi tạo mới tạo truy vấn r, đối chiếu tối đa 4 cửa sổ mô tả qua lớp chiếu huấn luyện từ cache 768d đóng băng bằng Softmax Attention (che đệm −∞, α_4 = 0) tạo tổ hợp thuộc mặt phẳng bao lồi 3D giả lập d = Wᵀα, rồi hợp nhất 6 khối thành 1.057 chiều." },
      { slideId: "s08", step: 0, durationSec: 35, spokenCue: "Khóa 2 epoch với Cross-Entropy chuẩn L0; khi chấm 1 lần trên 3.963 mẫu Test, M4 đạt 77,18% Macro-F1, vượt SVM cân bằng M2w +5,15 pp (p_Holm = 0,0020) và R1 +9,34 pp; M5 thấp hơn −1,60 pp (không có ý nghĩa thống kê)." },
      { slideId: "s09", step: 0, durationSec: 30, spokenCue: "Trên Train Group CV (1.637 nhóm SP chưa thấy trong fold học), M5 chỉ chênh +0,30 pp với 95% CI [−1,08; +1,71] (p = 0,673). M5 trượt 3 tiêu chí thăng hạng 3 seed trước Test nên chốt M4." },
      { slideId: "s10", step: 0, subStep: 1, durationSec: 35, spokenCue: "Cảm ơn Huy. Để xử lý tự tin thái quá, Temperature Scaling khớp T = 1,212031 trên Dev: giữ bất biến 100% argmax nhưng kéo ca biên mập mờ xuống dưới 50% sang Chưa rõ ràng và giảm 68,7% sai số ECE-15 trên Test." },
      { slideId: "s12", step: 2, durationSec: 30, spokenCue: "Đường ống ứng dụng 6 khâu định tuyến công khai 4 nhánh không xóa ngầm; Sản phẩm và Dịch vụ qua ReviewInsight I2, MatchGate khóa ở chế độ chỉ gắn cờ tham khảo và chỉ lập nhận định theo mẫu cố định khi đạt ngưỡng ≥ 2." },
      { slideId: "s13", step: 0, durationSec: 30, spokenCue: "Khác với M4 dùng Softmax chuẩn hóa phân phối rồi argmax chọn 1 nhãn, câu mang hai ý trái chiều cần ReviewInsight I2 với 30 đầu ra Sigmoid dùng chung biểu diễn PhoBERT và kích hoạt theo ngưỡng τ = 0,50." },
      { slideId: "s13", step: 1, durationSec: 30, spokenCue: "I2 dẫn đầu 84,11% trên điện thoại UIT nhưng còn 65,78% trên đánh giá đa sản phẩm vì Recall sụt −24,97 pp (riêng Bộ nhớ đã 0% từ miền gốc); khác biệt từ vựng ngoài điện thoại là giả thuyết cần kiểm chứng bằng ablation riêng." },
      { slideId: "s15", step: 0, durationSec: 35, spokenCue: "Trên 30 sản phẩm kiểm thử (dùng M4 OOF tách nhóm SP), ReviewGuard cắt bằng chứng nhiễm spam từ 13,74% xuống 4,59% (−9,15 pp), giữ nguyên Recall 75,29% và hơn lọc ngẫu nhiên +10,12 pp trên chuẩn nhãn spam." },
      { slideId: "s15", step: 1, durationSec: 30, spokenCue: "Phân rã 33 lỗi báo cáo thành 3 nhóm loại trừ nhau: 28 ca (84,8%) chỉ do tầng khía cạnh I2, 3 ca phối hợp I2 + M4 và chỉ 2 ca do riêng M4 tại biên ngưỡng 2 đánh giá." },
      { slideId: "s16", step: 0, durationSec: 25, spokenCue: "Tổng kết ba đóng góp định lượng (+5,15 pp Macro-F1, −68,7% ECE-15, −9,15 pp nhiễm spam) và kết luận RQ1 tách bạch bằng chứng 2-seed Group CV với cổng chọn M4 3-seed trước Test." },
      { slideId: "s16", step: 1, durationSec: 25, spokenCue: "Ba giới hạn chính là mất dấu (−32,31 pp), câu ngắn ≤ 5 từ và chuyển miền I2 (28/33 lỗi); hai ưu tiên cải tiến là dữ liệu khía cạnh đa danh mục cho I2 và tăng cường văn bản không dấu." },
      { slideId: "s17", step: 0, durationSec: 10, spokenCue: "Phần trình bày học thuật kết thúc tại đây. Ngay sau đây em chuyển sang trình diễn trực tiếp ứng dụng VietTrust." },
      { slideId: "s18", step: 0, durationSec: 0 },
    ],
    skippedNote: "Lộ trình 10p giữ trọn mạch học thuật cốt lõi 19 trạng thái (thời lượng học thuật kế hoạch 560s = Huy 310s + Minh 250s; quỹ tham chiếu 600s = 560s + 40s dự phòng; Live Demo tính riêng; có M4/M5, Calibration, Multi-label I2, E2E & Sankey); lướt S07, S11, S14 và các trạng thái chi tiết phụ.",
    summary: "Essential Academic Defense: Bài toán → Công thức 4 lớp & RQ1 → Dữ liệu & Group CV → M4/M5 → Test & RQ1 → Calibration → Pipeline & Multi-label I2 → E2E & 33 lỗi → Kết luận → Demo.",
  }),
  buildAdaptivePath({
    id: "15m",
    shortLabel: "15p",
    title: "Lộ trình 15 phút: Bảo vệ chuẩn tham chiếu",
    depthProfile: "Standard Reference Defense (37 chặng học thuật gồm các bước giải thích trực quan trên đủ 18 slide + S18)",
    budgetSec: 15 * 60,
    demoHint: "Live Demo riêng 3–5 phút (linh hoạt theo lịch công bố)",
    speakerSplit: "Học thuật kế hoạch 820s = Huy 440s (21 chặng: S01–S09, gồm bước động S05a và chuỗi 3 bước S06a/S06b) + Minh 380s (16 chặng: S10–S17, gồm 2 bước S10a) | Quỹ tham chiếu 900s = 820s + 80s dự phòng | Live Demo & S18 tính riêng",
    stops: [
      { slideId: "s01", step: 0, durationSec: 20, spokenCue: "Chào thầy. Em là Thái Quang Huy, cùng Nguyễn Văn Minh trình bày VietTrust: lọc nhiễu đánh giá sản phẩm tiếng Việt và tổng hợp báo cáo có bằng chứng; trọng tâm Học máy là kiểm chứng vai trò ngữ cảnh sản phẩm." },
      { slideId: "s02", step: 0, durationSec: 30, spokenCue: "Bốn bình luận minh họa đều chấm 5 sao nhưng chỉ câu đầu nhận xét pin và loa; ba câu sau khen giao hàng, chép mô tả và nhận xu. Trên dữ liệu thật, 93,3% tập Train (13.322/14.284) chấm 5 sao nên điểm sao bão hòa, trong khi 26,4% toàn tập là nhiễu. VietTrust tách bạch công khai 4 nhóm, không chấm điểm tin cậy và không dùng LLM." },
      { slideId: "s03", step: 0, durationSec: 25 },
      { slideId: "s03", step: 1, durationSec: 20 },
      { slideId: "s04", step: 0, durationSec: 25 },
      { slideId: "s04", step: 1, durationSec: 25 },
      { slideId: "s05", step: 0, subStep: 0, durationSec: 15, spokenCue: "Bước 1/2 (Row CV): Xét cùng 6 đánh giá minh họa #1–#6 trong 1 fold của 3-fold CV. Khi chia ngẫu nhiên theo dòng, sản phẩm A1, sản phẩm B và văn bản mô tả chung A xuất hiện ở cả hai phía Huấn luyện và Kiểm định, tạo rủi ro học tắt." },
      { slideId: "s05", step: 0, subStep: 1, durationSec: 15, spokenCue: "Bước 2/2 (Group CV): Vẫn chính 6 đánh giá #1–#6 đó, nhưng nhóm gom 1.684 sản phẩm dùng chung mô tả thành 1.637 cụm độc lập rồi khóa trọn cụm A1 + A2 sang phía Kiểm định để đánh giá 100% trên nhóm sản phẩm mới." },
      { slideId: "s05", step: 1, durationSec: 25, spokenCue: "Về thước đo, mô hình luôn đoán NO-SPAM vẫn đạt 73,45% Accuracy dù bỏ sót toàn bộ spam; Macro-F1 đánh giá bình đẳng bốn lớp nên phơi bày ngay mức 21,17%. Toàn bộ thiết kế được khóa trên Train trước khi mở Dev hiệu chỉnh và chấm Test đúng 1 lần." },
      { slideId: "s06", step: 0, subStep: 0, durationSec: 10, spokenCue: "S06a (1/3 - Ma trận H): Kiến trúc đầu tiên là M4 chỉ đọc đánh giá. PhoBERT-base xuất ma trận biểu diễn ngữ cảnh N × 768; ở đây ta xem ví dụ thu nhỏ 5 token × 3 chiều cho đúng 1 mẫu đánh giá." },
      { slideId: "s06", step: 0, subStep: 1, durationSec: 12, spokenCue: "S06a (2/3 - Áp mặt nạ m_i): Phép Masked Mean Pooling đặt mặt nạ m_i = 0 để loại token đặc biệt <s> và token đệm <pad>, chỉ giữ lại đúng 3 token nội dung là Pin, dùng và ổn." },
      { slideId: "s06", step: 0, subStep: 2, durationSec: 13, spokenCue: "S06a (3/3 - Cộng & chia 3): Cộng 3 hàng hợp lệ theo từng chiều rồi chia cho mẫu số bằng 3 tạo vector đầu ra h_r = [+0,60; +0,40; +0,10], gom đều tín hiệu mà không bị đệm pha loãng câu ngắn." },
      { slideId: "s06", step: 1, subStep: 0, durationSec: 10, spokenCue: "S06b (1/3 - Điểm tương đồng s_k): Kiến trúc M5 bổ sung ngữ cảnh bằng truy vấn r khởi tạo mới đối chiếu tối đa 4 cửa sổ mô tả đã chiếu huấn luyện từ cache 768d đóng băng. Trong không gian 3 trục giả lập (M5 thật là 256 chiều ẩn), ta tính tích vô hướng chia căn ba và che cửa sổ đệm W4 bằng âm vô cực." },
      { slideId: "s06", step: 1, subStep: 1, durationSec: 12, spokenCue: "S06b (2/3 - Trọng số Softmax α_k): Chuẩn hóa Softmax biến điểm tương đồng thành phân phối trọng số không âm có tổng bằng 1 (0,51; 0,27; 0,22), đồng thời khóa chặt trọng số cửa sổ đệm α_4 = 0,00." },
      { slideId: "s06", step: 1, subStep: 2, durationSec: 13, spokenCue: "S06b (3/3 - Tổng hợp vector d): Nhân trọng số α_k với từng cửa sổ tạo vector ngữ cảnh d = [+0,79; +0,53; +0,39] nằm ngay trên mặt phẳng tam giác bao lồi của 3 cửa sổ hợp lệ, khác hẳn chọn cứng một cửa sổ và không phải giải thích nhân quả." },
      { slideId: "s06", step: 2, durationSec: 25 },
      { slideId: "s07", step: 0, durationSec: 30, spokenCue: "Trên đường cong trung bình đủ 9 lượt huấn luyện M4 bằng AdamW (dừng sớm nội bộ 10%, không chạm Dev), Train loss giảm đều từ 0,557 xuống 0,163 nhưng Validation NLL chạm đáy 0,327 ở Epoch 2 (7/9 lượt M4 đạt đáy Ep 2) rồi bật tăng lên 0,394, cho thấy dấu hiệu overfitting nên khóa cố định 2 epoch." },
      { slideId: "s07", step: 2, durationSec: 25, spokenCue: "Trong thí nghiệm hàm mất mát trên PhoBERT-base (xương sống dẫn đầu 3-fold CV ở 74,84%), cả trọng số lớp cân bằng L1 (−0,82 pp; NLL 0,333) lẫn hiệu chỉnh logit L2 (−1,10 pp; NLL 0,398) đều có Macro-F1 thấp hơn và NLL cao hơn Cross-Entropy chuẩn L0 (NLL 0,299), nên nhóm giữ L0." },
      { slideId: "s08", step: 0, durationSec: 35, spokenCue: "Khi chấm một lần duy nhất trên 3.963 đánh giá Test, M4 đạt 77,18% Macro-F1 và 90,99% Accuracy (trung bình 3 seed 77,07% ± 0,36%). Kiểm định bootstrap cụm sản phẩm hiệu chỉnh Holm xác nhận M4 vượt SVM cân bằng M2w +5,15 pp (p_Holm = 0,0020) và bản tái lập bài báo gốc R1 +9,34 pp; M5 thấp hơn −1,60 pp và không có ý nghĩa thống kê. Lưu ý 99,3% dòng Test thuộc sản phẩm đã thấy trong Train." },
      { slideId: "s09", step: 0, durationSec: 30 },
      { slideId: "s09", step: 1, durationSec: 25 },
      { slideId: "s10", step: 0, subStep: 0, durationSec: 18, spokenCue: "Cảm ơn Huy. Em là Minh tiếp tục phần hai. Bước 1/2 (Trước hiệu chỉnh, T = 1,000): Trên mô phỏng logit giả lập z = [+1,30; +0,05; +0,15; +0,02], xác suất NO-SPAM ở mức 53,16%, vượt ngưỡng 50% nên đi thẳng vào nhánh Sản phẩm." },
      { slideId: "s10", step: 0, subStep: 1, durationSec: 22, spokenCue: "Bước 2/2 (Sau hiệu chỉnh, T = 1,212031 khớp 1 lần trên Dev): Chia logit cho T giữ nguyên 100% nhãn cao nhất NO-SPAM nhưng kéo xác suất xuống 47,81% dưới ngưỡng 50%, chuyển ca biên mập mờ sang nhánh Chưa rõ ràng; trên Test độc lập, hiệu chỉnh giảm 68,7% sai số ECE-15 mà không đổi Macro-F1." },
      { slideId: "s11", step: 0, durationSec: 30, spokenCue: "Kiểm tra độ vững M4 trên bốn dạng nhiễu tách hai thang đo: dấu câu và teencode chỉ đổi quanh 1 điểm, kéo dài ký tự đo riêng bằng NO-SPAM Recall gần như bất biến (−0,17 pp), nhưng xóa dấu làm M4 tụt 32,31 pp do phần lớn SPAM-1 và SPAM-2 rơi sang NO-SPAM (ViSoBERT −22,11 pp). Giả thuyết liên quan đến tách từ có dấu chưa có ablation tách riêng." },
      { slideId: "s12", step: 0, durationSec: 20 },
      { slideId: "s12", step: 1, durationSec: 20 },
      { slideId: "s12", step: 2, durationSec: 20 },
      { slideId: "s13", step: 0, durationSec: 30, spokenCue: "Khác với M4 dùng Softmax chuẩn hóa phân phối rồi argmax chọn 1 nhãn, câu “Pin bền nhưng loa nhỏ” mang hai ý trái chiều: ReviewInsight I2 dùng 30 đầu ra Sigmoid (10 khía cạnh × 3 sắc thái dùng chung biểu diễn PhoBERT) và kích hoạt đồng thời các cặp vượt ngưỡng τ = 0,50." },
      { slideId: "s13", step: 1, durationSec: 30, spokenCue: "Thực nghiệm cho thấy I2 dẫn đầu 84,11% trên điện thoại UIT nhưng còn 65,78% trên 214 đánh giá đa sản phẩm: Precision giảm −8,35 pp còn Recall sụt mạnh −24,97 pp (riêng Bộ nhớ đã 0% từ miền gốc); khác biệt từ vựng ngoài điện thoại là giả thuyết cần kiểm chứng riêng. MatchGate bị khóa chỉ gắn cờ từ Dev (FRR 5,56% > 5%)." },
      { slideId: "s14", step: 0, durationSec: 20 },
      { slideId: "s14", step: 1, durationSec: 20 },
      { slideId: "s14", step: 2, durationSec: 20 },
      { slideId: "s15", step: 0, durationSec: 35 },
      { slideId: "s15", step: 1, durationSec: 30 },
      { slideId: "s16", step: 0, durationSec: 25 },
      { slideId: "s16", step: 1, durationSec: 25 },
      { slideId: "s17", step: 0, durationSec: 15 },
      { slideId: "s18", step: 0, durationSec: 0 },
    ],
    skippedNote: "Đi đủ cả 18 slide với 37 chặng học thuật (bao gồm bước chuyển động S05a, 3 bước giải thích Masked Mean Pooling S06a, 3 bước Softmax Attention 3D S06b và 2 bước Temperature Scaling S10a; thời lượng học thuật kế hoạch 820s = Huy 440s + Minh 380s; quỹ tham chiếu 900s = 820s + 80s dự phòng chuyển tiếp; Live Demo tính riêng); lướt 7 trạng thái phụ (S02b, S05c, S07b, S08b, S10b, S11b, S13c) và sẵn sàng mở ngay khi phản biện.",
    summary: "Kịch bản bảo vệ chuẩn tham chiếu đi đủ 18 slide với điều hướng bàn phím tuần tự qua mọi bước trực quan hóa S05a/S06a/S06b/S10a, Overfitting, Loss Study, Robustness, 3 khâu S12, I2, 3 bước tích lũy S14 và Đánh giá đầu cuối.",
  }),
  buildAdaptivePath({
    id: "20m",
    shortLabel: "20p",
    title: "Lộ trình 20 phút: Giải thích học thuật mở rộng (tham chiếu)",
    depthProfile: "Extended Scientific Explanation (42 chặng học thuật gồm đầy đủ bước giải thích S05a/S06a/S06b/S10a + S18)",
    budgetSec: 20 * 60,
    demoHint: "Live Demo chuẩn 5 phút hoặc mở rộng 7 phút riêng",
    speakerSplit: "Học thuật kế hoạch 1.120s = Huy 610s (24 chặng, đầy đủ 3 bước S05a/S06a/S06b) + Minh 510s (18 chặng, đầy đủ 2 bước S10a) | Quỹ tham chiếu 1.200s = 1.120s + 80s dự phòng | Live Demo & S18 tính riêng",
    stops: [
      { slideId: "s01", step: 0, durationSec: 25 },
      { slideId: "s02", step: 0, durationSec: 30, spokenCue: "Bốn bình luận minh họa đều chấm 5 sao nhưng chỉ câu đầu nhận xét pin và loa; ba câu sau khen giao hàng, chép mô tả và nhận xu. Thực tế 93,3% Train (13.322/14.284) chấm 5 sao và 26,4% toàn tập là nhiễu. VietTrust tách bạch công khai 4 nhóm, không chấm điểm tin cậy và không dùng LLM." },
      { slideId: "s03", step: 0, durationSec: 30 },
      { slideId: "s03", step: 1, durationSec: 25 },
      { slideId: "s04", step: 0, durationSec: 30 },
      { slideId: "s04", step: 1, durationSec: 30 },
      { slideId: "s05", step: 0, subStep: 0, durationSec: 15, spokenCue: "S05a (1/3 - Row CV): Xem 6 đánh giá minh họa #1–#6 trong 1 fold của 3-fold CV. Chia theo dòng để cùng sản phẩm A1, B và văn bản mô tả chung A xuất hiện ở cả hai phía Huấn luyện và Kiểm định." },
      { slideId: "s05", step: 0, subStep: 1, durationSec: 15, spokenCue: "S05a (2/3 - Group CV): Cùng 6 đánh giá #1–#6 tái phân nhóm: gom 1.684 sản phẩm thành 1.637 cụm độc lập, khóa trọn cụm chung mô tả A1 + A2 sang phía Kiểm định." },
      { slideId: "s05", step: 0, subStep: 2, durationSec: 15, spokenCue: "S05a (3/3 - Tổng hợp song song): Đối chiếu trực diện hai cách chia; xoay vòng 3 fold giúp mọi nhóm sản phẩm đều được đánh giá như sản phẩm mới mà không đồng nhất chồng lấn với rò rỉ nhãn." },
      { slideId: "s05", step: 1, durationSec: 25 },
      { slideId: "s05", step: 2, durationSec: 30 },
      { slideId: "s06", step: 0, subStep: 0, durationSec: 15, spokenCue: "S06a (1/3 - Ma trận H): PhoBERT-base tạo ma trận ngữ cảnh N × 768 cho mỗi đánh giá; minh họa thu nhỏ 5 token × 3 chiều biểu diễn trọn một mẫu đầu vào." },
      { slideId: "s06", step: 0, subStep: 1, durationSec: 17, spokenCue: "S06a (2/3 - Áp mặt nạ m_i): Mặt nạ m_i = a_i(1 − s_i) đặt bằng 0 cho token đặc biệt <s> và đệm <pad>, chỉ giữ lại 3 hàng nội dung Pin, dùng, ổn." },
      { slideId: "s06", step: 0, subStep: 2, durationSec: 18, spokenCue: "S06a (3/3 - Cộng & chia 3): Cộng theo từng chiều được [+1,80; +1,20; +0,30] rồi chia cho mẫu số 3 ra vector h_r = [+0,60; +0,40; +0,10], gom đều tín hiệu mà không pha loãng câu ngắn." },
      { slideId: "s06", step: 1, subStep: 0, durationSec: 15, spokenCue: "S06b (1/3 - Điểm tương đồng s_k): M5 tạo truy vấn r khởi tạo mới đối chiếu 4 cửa sổ mô tả đã chiếu huấn luyện từ cache 768d đóng băng. Trên 3 trục giả lập (minh họa cho 256 chiều ẩn), tính tích vô hướng chia √3 và che W4 bằng −∞." },
      { slideId: "s06", step: 1, subStep: 1, durationSec: 17, spokenCue: "S06b (2/3 - Trọng số Softmax α_k): Softmax biến s_k thành phân phối trọng số [0,51; 0,27; 0,22; 0,00] cộng bằng 1; cửa sổ đệm W4 luôn bằng 0." },
      { slideId: "s06", step: 1, subStep: 2, durationSec: 18, spokenCue: "S06b (3/3 - Tổng hợp vector d): Tổng có trọng số d = [+0,79; +0,53; +0,39] nằm trên mặt phẳng tam giác bao lồi của 3 cửa sổ hợp lệ; có thể đổi truy vấn hoặc xoay góc nhìn từ Presenter Console nếu cần." },
      { slideId: "s06", step: 2, durationSec: 30 },
      { slideId: "s07", step: 0, durationSec: 35, spokenCue: "Trên đường cong trung bình đủ 9 lượt huấn luyện M4 bằng AdamW (dừng sớm nội bộ 10%, không chạm Dev), Train loss giảm đều từ 0,557 xuống 0,163 nhưng Validation NLL chạm đáy 0,327 ở Epoch 2 (7/9 lượt M4 đạt đáy ở Ep 2, 2/9 ở Ep 3) rồi bật tăng lên 0,394, cho thấy dấu hiệu overfitting nên khóa cố định 2 epoch." },
      { slideId: "s07", step: 2, durationSec: 30, spokenCue: "Trên PhoBERT-base (xương sống dẫn đầu 39 lượt sàng lọc 3-fold CV ở 74,84%), cả trọng số lớp cân bằng L1 (−0,82 pp; NLL 0,333) lẫn hiệu chỉnh logit L2 (−1,10 pp; NLL 0,398) đều có Macro-F1 thấp hơn và NLL cao hơn Cross-Entropy chuẩn L0 (74,84%; NLL 0,299), nên nhóm giữ L0." },
      { slideId: "s08", step: 0, durationSec: 40 },
      { slideId: "s08", step: 1, durationSec: 30 },
      { slideId: "s09", step: 0, durationSec: 40 },
      { slideId: "s09", step: 1, durationSec: 35 },
      { slideId: "s10", step: 0, subStep: 0, durationSec: 20, spokenCue: "S10a (1/2 - Trước hiệu chỉnh, T = 1,000): Trên logit giả lập z = [+1,30; +0,05; +0,15; +0,02], xác suất NO-SPAM ở 53,16% ≥ 50% nên giữ ở nhánh Sản phẩm." },
      { slideId: "s10", step: 0, subStep: 1, durationSec: 25, spokenCue: "S10a (2/2 - Sau hiệu chỉnh, T = 1,212031 khớp 1 lần trên Dev): Nhãn argmax giữ nguyên NO-SPAM nhưng xác suất giảm xuống 47,81% < 50%, chuyển ca biên mập mờ sang Chưa rõ ràng." },
      { slideId: "s10", step: 1, durationSec: 30 },
      { slideId: "s11", step: 0, durationSec: 35, spokenCue: "Kiểm tra độ vững M4 trên bốn dạng nhiễu tách hai thang đo: dấu câu và teencode chỉ đổi quanh 1 điểm, kéo dài ký tự đo riêng bằng NO-SPAM Recall gần như bất biến (−0,17 pp), nhưng xóa dấu làm M4 tụt 32,31 pp do phần lớn SPAM-1 và SPAM-2 rơi sang NO-SPAM (ViSoBERT −22,11 pp). Giả thuyết liên quan đến tách từ có dấu chưa có ablation tách riêng." },
      { slideId: "s12", step: 0, durationSec: 25 },
      { slideId: "s12", step: 1, durationSec: 25 },
      { slideId: "s12", step: 2, durationSec: 25 },
      { slideId: "s13", step: 0, durationSec: 35 },
      { slideId: "s13", step: 1, durationSec: 35 },
      { slideId: "s13", step: 2, durationSec: 35 },
      { slideId: "s14", step: 0, durationSec: 25 },
      { slideId: "s14", step: 1, durationSec: 25 },
      { slideId: "s14", step: 2, durationSec: 25 },
      { slideId: "s15", step: 0, durationSec: 40 },
      { slideId: "s15", step: 1, durationSec: 35 },
      { slideId: "s16", step: 0, durationSec: 30 },
      { slideId: "s16", step: 1, durationSec: 25 },
      { slideId: "s17", step: 0, durationSec: 15 },
      { slideId: "s18", step: 0, durationSec: 0 },
    ],
    skippedNote: "42 chặng học thuật trên đủ 18 slide (thời lượng học thuật kế hoạch 1.120s = Huy 610s + Minh 510s; quỹ tham chiếu 1.200s = 1.120s + 80s dự phòng chuyển tiếp; Live Demo tính riêng); đi trọn các bước giải thích nội bộ S05a/S06a/S06b/S10a, quy trình niêm phong (S05c), ma trận nhầm lẫn 4×4 (S08b), biểu đồ tin cậy Test (S10b), MatchGate (S13c) và đủ 3 khâu S12; chỉ lược 3 trạng thái phụ (S02b, S07b, S11b).",
    summary: "Trình diễn sâu tuần tự bằng bàn phím toàn bộ cơ chế toán học S05a/S06a/S06b/S10a, phân tích lỗi 4×4 và trình bày đầy đủ MatchGate trước khi bước vào Live Demo.",
  }),
  buildAdaptivePath({
    id: "full",
    shortLabel: "Full",
    title: "Trình bày Kỹ thuật Toàn diện (không giới hạn cứng)",
    depthProfile: "Full Technical Presentation (đủ 45 chặng học thuật gồm toàn bộ bước giải thích + S18 + 17 Phụ lục A–Q)",
    budgetSec: null,
    demoHint: "Live Demo mở rộng (5–7+ phút) kèm Execution Trace & Q&A sâu",
    speakerSplit: "Học thuật kế hoạch 1.285s = Huy 695s (26 chặng S01–S09 + Phụ lục A–J) + Minh 590s (19 chặng S10–S17 + Phụ lục K–Q) | Không giới hạn quỹ cứng | Live Demo & S18 tính riêng",
    stops: [
      { slideId: "s01", step: 0, durationSec: 25 },
      { slideId: "s02", step: 0, durationSec: 30 },
      { slideId: "s02", step: 1, durationSec: 25 },
      { slideId: "s03", step: 0, durationSec: 30 },
      { slideId: "s03", step: 1, durationSec: 25 },
      { slideId: "s04", step: 0, durationSec: 35 },
      { slideId: "s04", step: 1, durationSec: 35 },
      { slideId: "s05", step: 0, subStep: 0, durationSec: 15, spokenCue: "S05a (1/3 - Row CV): Xem 6 đánh giá minh họa #1–#6 trong 1 fold của 3-fold CV. Chia theo dòng để cùng sản phẩm A1, B và văn bản mô tả chung A xuất hiện ở cả hai phía Huấn luyện và Kiểm định." },
      { slideId: "s05", step: 0, subStep: 1, durationSec: 15, spokenCue: "S05a (2/3 - Group CV): Cùng 6 đánh giá #1–#6 tái phân nhóm: gom 1.684 sản phẩm thành 1.637 cụm độc lập, khóa trọn cụm chung mô tả A1 + A2 sang phía Kiểm định." },
      { slideId: "s05", step: 0, subStep: 2, durationSec: 15, spokenCue: "S05a (3/3 - Tổng hợp song song): Đối chiếu trực diện hai cách chia; xoay vòng 3 fold giúp mọi nhóm sản phẩm đều được đánh giá như sản phẩm mới mà không đồng nhất chồng lấn với rò rỉ nhãn." },
      { slideId: "s05", step: 1, durationSec: 30 },
      { slideId: "s05", step: 2, durationSec: 30 },
      { slideId: "s06", step: 0, subStep: 0, durationSec: 15, spokenCue: "S06a (1/3 - Ma trận H): PhoBERT-base tạo ma trận ngữ cảnh N × 768 cho mỗi đánh giá; minh họa thu nhỏ 5 token × 3 chiều biểu diễn trọn một mẫu đầu vào." },
      { slideId: "s06", step: 0, subStep: 1, durationSec: 15, spokenCue: "S06a (2/3 - Áp mặt nạ m_i): Mặt nạ m_i = a_i(1 − s_i) đặt bằng 0 cho token đặc biệt <s> và đệm <pad>, chỉ giữ lại 3 hàng nội dung Pin, dùng, ổn." },
      { slideId: "s06", step: 0, subStep: 2, durationSec: 15, spokenCue: "S06a (3/3 - Cộng & chia 3): Cộng theo từng chiều được [+1,80; +1,20; +0,30] rồi chia cho mẫu số 3 ra vector h_r = [+0,60; +0,40; +0,10], gom đều tín hiệu mà không pha loãng câu ngắn." },
      { slideId: "s06", step: 1, subStep: 0, durationSec: 15, spokenCue: "S06b (1/3 - Điểm tương đồng s_k): M5 tạo truy vấn r khởi tạo mới đối chiếu 4 cửa sổ mô tả đã chiếu huấn luyện từ cache 768d đóng băng. Trên 3 trục giả lập (minh họa cho 256 chiều ẩn), tính tích vô hướng chia √3 và che W4 bằng −∞." },
      { slideId: "s06", step: 1, subStep: 1, durationSec: 15, spokenCue: "S06b (2/3 - Trọng số Softmax α_k): Softmax biến s_k thành phân phối trọng số [0,51; 0,27; 0,22; 0,00] cộng bằng 1; cửa sổ đệm W4 luôn bằng 0." },
      { slideId: "s06", step: 1, subStep: 2, durationSec: 15, spokenCue: "S06b (3/3 - Tổng hợp vector d): Tổng có trọng số d = [+0,79; +0,53; +0,39] nằm trên mặt phẳng tam giác bao lồi của 3 cửa sổ hợp lệ; có thể mở thanh tương tác hoặc Presenter Console để thử thêm 3 truy vấn và góc nhìn 3D." },
      { slideId: "s06", step: 2, durationSec: 35 },
      { slideId: "s07", step: 0, durationSec: 40 },
      { slideId: "s07", step: 1, durationSec: 30 },
      { slideId: "s07", step: 2, durationSec: 35 },
      { slideId: "s08", step: 0, durationSec: 40 },
      { slideId: "s08", step: 1, durationSec: 35 },
      { slideId: "s09", step: 0, durationSec: 45 },
      { slideId: "s09", step: 1, durationSec: 35 },
      { slideId: "s10", step: 0, subStep: 0, durationSec: 20, spokenCue: "S10a (1/2 - Trước hiệu chỉnh, T = 1,000): Trên logit giả lập z = [+1,30; +0,05; +0,15; +0,02], xác suất NO-SPAM ở 53,16% ≥ 50% nên giữ ở nhánh Sản phẩm." },
      { slideId: "s10", step: 0, subStep: 1, durationSec: 25, spokenCue: "S10a (2/2 - Sau hiệu chỉnh, T = 1,212031 khớp 1 lần trên Dev): Nhãn argmax giữ nguyên NO-SPAM nhưng xác suất giảm xuống 47,81% < 50%, chuyển ca biên mập mờ sang Chưa rõ ràng." },
      { slideId: "s10", step: 1, durationSec: 35 },
      { slideId: "s11", step: 0, durationSec: 35 },
      { slideId: "s11", step: 1, durationSec: 35 },
      { slideId: "s12", step: 0, durationSec: 30 },
      { slideId: "s12", step: 1, durationSec: 30 },
      { slideId: "s12", step: 2, durationSec: 30 },
      { slideId: "s13", step: 0, durationSec: 40 },
      { slideId: "s13", step: 1, durationSec: 35 },
      { slideId: "s13", step: 2, durationSec: 35 },
      { slideId: "s14", step: 0, durationSec: 25 },
      { slideId: "s14", step: 1, durationSec: 25 },
      { slideId: "s14", step: 2, durationSec: 25 },
      { slideId: "s15", step: 0, durationSec: 45 },
      { slideId: "s15", step: 1, durationSec: 40 },
      { slideId: "s16", step: 0, durationSec: 35 },
      { slideId: "s16", step: 1, durationSec: 30 },
      { slideId: "s17", step: 0, durationSec: 15 },
      { slideId: "s18", step: 0, durationSec: 0 },
    ],
    skippedNote: "Đi đầy đủ 100% 46 chặng của bộ slide chính (39 trạng thái reveal mở rộng trọn bộ các bước giải thích nội bộ trên S05a/S06a/S06b/S10a; thời lượng học thuật kế hoạch 1.285s = Huy 695s + Minh 590s; không giới hạn quỹ cứng; Live Demo tính riêng); đồng hồ đếm tiến tự do và sẵn sàng mở 17 Phụ lục A–Q theo phản biện.",
    summary: "Dành cho buổi bảo vệ chuyên sâu hoặc seminar nghiên cứu không bị giới hạn thời gian cố định.",
  }),
];

/**
 * Reference timing breakdown for the 15-minute academic scenario (NOT an official course constraint).
 * Official defense date and time limit remain unconfirmed by course documents; adapt via ADAPTIVE_DELIVERY_PATHS.
 */
export const PRESENTATION_TIMING = {
  totalBudgetSec: 15 * 60, // 15m00s reference academic preparation scenario (not an official course limit)
  plannedSlidesSec: 820, // 13m40s reference delivery across S01-S17 (Huy 440s + Minh 380s)
  reserveSec: 80, // 1m20s pacing buffer in the 15m reference path
  liveDemoSec: 5 * 60, // 5m00s reference standard demo path (flexible: 2-3m / 5m / 7m)
  handoffAfterSlideId: "s09",
  demoTransitionSlideId: "s17",
  thankYouSlideId: "s18",
  speakers: {
    Huy: {
      fullName: "Thái Quang Huy",
      studentId: "24127177",
      slidesRange: "S01–S09",
      plannedSec: 440,
      focus: "Bài toán, Công thức hóa Học máy, Dữ liệu, Phương pháp chia & thước đo, Kiến trúc M4/M5, Huấn luyện/Overfitting, Kết quả ReviewGuard & RQ1",
    },
    Minh: {
      fullName: "Nguyễn Văn Minh",
      studentId: "24127205",
      slidesRange: "S10–S17 + Live Demo (rồi S18 Q&A)",
      plannedSec: 380,
      focus: "Hiệu chỉnh xác suất, Độ vững nhiễu tiếng Việt & Live 2026, Kiến trúc ứng dụng, ReviewInsight đa nhãn & MatchGate, Ví dụ đầu cuối, Đánh giá 30 SP & 33 lỗi, Kết luận và toàn bộ phần Live Demo",
    },
  },
} as const;

export const MAIN_SLIDES: readonly SlideMeta[] = [
  {
    id: "s01",
    badge: "01",
    tier: "core",
    variant: "hero",
    phase: "academic",
    title: "VietTrust",
    subtitle: "Lọc nhiễu đánh giá sản phẩm tiếng Việt và tổng hợp báo cáo có bằng chứng.",
    sectionLabel: "Đồ án cuối kỳ",
    footerSource: "VietTrust / Bảo vệ Đồ án Nhập môn Học máy",
    section: "Bài toán & Thiết kế Học máy",
    speaker: "Huy",
    durationSec: 25,
    stepLabels: ["Mở đầu"],
    objective: "Giới thiệu rõ bài toán, câu hỏi nghiên cứu trung tâm bằng ngôn ngữ dễ hiểu và phân công hai người trình bày.",
    takeaway: "VietTrust lọc nhiễu đánh giá tiếng Việt, tách riêng phản hồi dịch vụ và tổng hợp nhận định gắn trích dẫn gốc; trọng tâm Học máy là kiểm chứng vai trò ngữ cảnh sản phẩm.",
    evidenceRef: "PROJECT_SPEC §0–§1; docs/proposal/README.md",
    deliveryScript:
      "Chào thầy. Em là Thái Quang Huy, cùng Nguyễn Văn Minh trình bày VietTrust: lọc nhiễu đánh giá tiếng Việt và tổng hợp báo cáo có bằng chứng. Trọng tâm Học máy là kiểm chứng vai trò ngữ cảnh sản phẩm. Em trình bày phần đầu; Minh tiếp nối phần sau và phụ trách Live Demo.",
    presenterReference:
      "• Đội ngũ: Thái Quang Huy (24127177, SV1: dữ liệu nền, ReviewGuard ML, thực nghiệm kiểm định) và Nguyễn Văn Minh (24127205, SV2: ReviewInsight đa nhãn, luật MatchGate, Web/API & Azure).\n• GVHD: TS. Bùi Tiến Lên, Khoa CNTT, Trường ĐH KHTN – ĐHQG-HCM, Lớp 24KHMT2.\n• Không chấm điểm tin cậy số và không dùng LLM sinh tóm tắt tự do (D-07, D-17, D-20).",
    shortPathCue: "Bỏ câu giới thiệu phân chia slide nếu hội đồng đã nắm; đi thẳng vào ví dụ thực tế ở Slide 02.",
    transitionCue: "Trước hết, vì sao điểm sao và danh sách bình luận trên sàn thương mại điện tử lại dễ đánh lừa người mua?",
  },
  {
    id: "s02",
    badge: "02",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Cùng 5 sao, nhưng chỉ 1 câu nói về chất lượng sản phẩm",
    subtitle: "",
    stepTitles: [
      "Cùng 5 sao, nhưng chỉ 1 câu nói về chất lượng sản phẩm",
      "Ranh giới khoa học của VietTrust",
    ],
    stepSubtitles: ["", ""],
    stepFooters: ["Dữ liệu: ViSpamReviews (Dinh et al., 2022)", ""],
    sectionLabel: "Đặt vấn đề",
    footerSource: "Dữ liệu: ViSpamReviews (Dinh et al., 2022)",
    section: "Bài toán & Thiết kế Học máy",
    speaker: "Huy",
    durationSec: 40,
    stepLabels: ["Ví dụ 4 đánh giá cùng 5 sao", "Ranh giới khoa học"],
    objective: "Giúp người nghe lần đầu hiểu bài toán qua 4 ví dụ đánh giá cùng 5 sao trước khi đưa số liệu bão hòa 5 sao trên Train (93,3% = 13.322/14.284) và tỷ lệ nhiễu (26,4%), sau đó chốt ranh giới khoa học.",
    takeaway: "Bốn đánh giá đều chấm 5 sao nhưng chỉ một câu nhận xét chất lượng sản phẩm; 93,3% Train (13.322/14.284) chấm 5 sao còn 26,4% (5.236/19.836) là nhiễu; VietTrust tách bạch công khai và gắn trích dẫn gốc.",
    evidenceRef: "DATA_SPEC §4–§5.1; DATA_FACTS.json; PROJECT_SPEC §1, §5",
    deliveryScript:
      "[Bước 1] Nhìn bốn bình luận minh họa: cả bốn đều chấm 5 sao, nhưng chỉ câu đầu nhận xét pin và loa; ba câu sau khen giao hàng, chép mô tả và nhận xu. Số liệu thực tế khẳng định điều đó: 93,3% tập huấn luyện (13.322 trên 14.284 dòng) chấm 5 sao nên điểm sao bị bão hòa, trong khi 26,4% toàn tập là nhiễu. [Bước 2] VietTrust tách bạch công khai bốn nhóm gắn trích dẫn gốc, không chấm điểm tin cậy, không kết tội gian lận và không dùng LLM tóm tắt tự do.",
    presenterReference:
      "• Mẫu số rạch ròi (F01, F15): 93,3% chấm 5 sao = 13.322/14.284 dòng trên ViSpamReviews Train; 26,4% nhiễu = 5.236/19.836 dòng trên toàn bộ tập chuẩn P_bench (NO-SPAM 73,6%, SPAM-3 17,3%, SPAM-2 7,7%, SPAM-1 1,4%).\n• Quy ước nhãn: NO-SPAM chỉ có nghĩa là nhận xét về sản phẩm theo quy ước tập dữ liệu (đồng thuận tác giả κ = 0,68 cho 4 lớp, 0,72 nhị phân), không xác minh chân thực giao dịch; ứng dụng xử lý tức thời, không lưu PII (QA-23).\n• Bốn ví dụ trên màn chiếu là ví dụ minh họa tổng hợp bám sát bốn định nghĩa nhãn chính thức (không trích nguyên văn dòng dữ liệu thô).",
    shortPathCue: "Ở Bước 2 chốt gọn hai ranh giới chính: không chấm điểm tin cậy và không kết tội gian lận.",
    transitionCue: "Để máy tính tự động nhận diện bốn dạng nội dung này, nhóm phát biểu bài toán Học máy như thế nào?",
  },
  {
    id: "s03",
    badge: "03",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Phát biểu bài toán Học có giám sát 4 lớp",
    subtitle: "",
    stepTitles: [
      "Phát biểu bài toán Học có giám sát 4 lớp",
      "Câu hỏi nghiên cứu trung tâm và Ba trục kiểm chứng",
    ],
    stepSubtitles: ["", ""],
    stepFooters: ["", ""],
    sectionLabel: "Bài toán Học máy",
    footerSource: "",
    section: "Bài toán & Thiết kế Học máy",
    speaker: "Huy",
    durationSec: 40,
    stepLabels: ["Công thức hóa Supervised Learning", "Câu hỏi nghiên cứu trung tâm"],
    objective: "Cung cấp nền tảng ML rõ ràng (Input, Output 4 lớp, lý do là Supervised Learning, phân biệt bộ phân loại với tầng ứng dụng) rồi mới đặt câu hỏi nghiên cứu bằng ngôn ngữ thuần túy, chưa dùng mã mô hình nội bộ.",
    takeaway: "Bộ lọc spam là bài toán phân loại đa lớp có giám sát trả về một phân phối xác suất 4 lớp duy nhất; câu hỏi trung tâm kiểm chứng xem thêm mô tả và danh mục sản phẩm có giúp tổng quát hóa sang sản phẩm mới không.",
    evidenceRef: "PROJECT_SPEC §4–§6.1; ML_SPEC §1–§3",
    deliveryScript:
      "[Bước 1] Bộ lọc spam là bài toán Học có giám sát bốn lớp: đầu vào là văn bản đánh giá (và ngữ cảnh tùy chọn); đầu ra là một phân phối xác suất trên NO-SPAM, SPAM-1, SPAM-2 và SPAM-3. Ta tách bạch bộ phân loại này khỏi tầng ứng dụng tổng hợp báo cáo phía sau. [Bước 2] Câu hỏi trung tâm là: bổ sung mô tả và danh mục sản phẩm có giúp lọc spam tốt hơn trên sản phẩm mới so với chỉ đọc đánh giá hay không?",
    presenterReference:
      "• Lý do Supervised Learning: học ánh xạ f_θ(x) → Δ^3 từ các cặp (đánh giá, nhãn 4 lớp) đã gán nhãn sẵn bằng tối thiểu hóa Cross-Entropy; không dùng mô hình nhị phân thứ hai (spam_probability q = 1 − p_NO).\n• Năm RQ trong PROJECT_SPEC §4 gom thành 1 trục trung tâm (RQ1: ngữ cảnh trên sản phẩm mới) + 3 cụm hỗ trợ: RQ2 (mô hình & loss), RQ3 (hiệu chỉnh, nhiễu TV, Live 2026), RQ4–RQ5 (trích khía cạnh & tác động đầu cuối).\n• Cố ý KHÔNG dùng ký hiệu nội bộ M4/M5/I2 ở đây để đảm bảo pre-training trước khi định nghĩa kiến trúc tại Slide 06 và Slide 13.",
    shortPathCue: "Ở Bước 2 nhấn thẳng vào đối sánh Chỉ đọc đánh giá vs Thêm ngữ cảnh sản phẩm rồi đi sang dữ liệu.",
    transitionCue: "Để kiểm chứng câu hỏi này một cách công bằng, nhóm sử dụng những bộ dữ liệu nào và dữ liệu thực tế có thách thức gì?",
  },
  {
    id: "s04",
    badge: "04",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Hai bộ dữ liệu huấn luyện và Lệch lớp 49,8 : 1",
    subtitle: "",
    stepTitles: [
      "Hai bộ dữ liệu huấn luyện và Lệch lớp 49,8 : 1",
      "99,3% dòng Test trùng sản phẩm Train và Lỗi xóa từ dừng",
    ],
    stepSubtitles: ["", ""],
    stepFooters: [
      "ViSpamReviews (Dinh et al., 2022) / UIT-ViSD4SA (Kim Nguyen et al., 2021)",
      "ViSpamReviews (Dinh et al., 2022)",
    ],
    sectionLabel: "Dữ liệu",
    footerSource: "ViSpamReviews (Dinh et al., 2022) / UIT-ViSD4SA (Kim Nguyen et al., 2021)",
    section: "Dữ liệu & Phương pháp",
    speaker: "Huy",
    durationSec: 45,
    stepLabels: ["Dữ liệu huấn luyện & Lệch lớp 49,8 : 1", "Chồng lấn 99,3% sản phẩm & Tiền xử lý"],
    objective: "Giới thiệu đúng 2 bộ dữ liệu huấn luyện chính và 2 thách thức thực sự chi phối phương pháp (lệch lớp 49,8 : 1 trên Train, chồng lấn 99,3% sản phẩm trên Test & lỗi xóa từ dừng); các tập kiểm định bổ sung để xuất hiện đúng lúc ở S11, S13 và S15.",
    takeaway: "SPAM-1 chỉ chiếm 1,48% tập Train (và 17 mẫu trên Dev), đồng thời 99,3% dòng Test thuộc sản phẩm đã xuất hiện trong Train nên tập Test gốc không đo được sản phẩm hoàn toàn mới.",
    evidenceRef: "DATA_SPEC §5–§16; DATA_FACTS.json; Phụ lục A & B",
    deliveryScript:
      "[Bước 1] Hai bộ dữ liệu huấn luyện chính là ViSpamReviews gần 20 nghìn đánh giá để lọc spam 4 lớp và UIT-ViSD4SA hơn 11 nghìn đánh giá điện thoại cho khía cạnh; các tập kiểm định bổ sung sẽ được giới thiệu đúng tại thí nghiệm liên quan. Thách thức đầu tiên là lệch lớp 49,8 trên 1 trên Train: SPAM-1 chỉ có 211 mẫu, còn Dev chỉ 17 mẫu nên quá mỏng để chỉnh tham số. [Bước 2] Thứ hai, 99,3% dòng Test thuộc sản phẩm đã thấy nên không đo được sản phẩm mới. Nhóm bỏ bản xóa từ dừng vì làm rỗng 34 dòng và xóa từ phủ định.",
    presenterReference:
      "• Hai bộ dữ liệu chính: ViSpamReviews P_bench = 19.836 (Train 14.284 / Dev 1.589 / Test 3.963; gốc 19.870 có 34 dòng rỗng do stopword); UIT-ViSD4SA = 11.122 (7.785 / 1.112 / 2.225).\n• Các tập kiểm định bổ sung giới thiệu đúng lúc ở phần sau: Live Tiki 2026 (178 v1 + 37 v3) & Tập neo 167 OOF tại S11; VietTrust-Eval (386 dòng: 10 SP Dev / 30 SP Test) & Swap 386 cặp tại S13 và S15.\n• Kiểm toán loại trừ bổ sung (Phụ lục A): cấm dùng UIT-ViSFD vì trùng 10.093/11.122 câu với UIT-ViSD4SA nhưng chỉ 5.398 câu cùng tập chia; tín hiệu chép mô tả Train: 10,4% SPAM-1 chép > 80% cụm 5 ký tự vs 0,02% ở NO-SPAM. Xem Phụ lục A, B; QA-01.",
    shortPathCue: "Ở Bước 1 nêu gọn 2 bộ dữ liệu huấn luyện và 49,8 : 1; dành trọng tâm cho lưới 150 chấm 99,3% ở Bước 2.",
    transitionCue: "Từ hai thách thức lệch lớp và chồng lấn sản phẩm này, nhóm thiết kế cách chia dữ liệu, thước đo và quy trình đánh giá ra sao?",
  },
  {
    id: "s05",
    badge: "05",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Row CV vs Group CV: Vì sao phải tách nhóm sản phẩm?",
    subtitle: "",
    stepTitles: [
      "Row CV vs Group CV: Vì sao phải tách nhóm sản phẩm?",
      "Vì sao chọn Macro-F1 làm thước đo chính?",
      "Quy trình niêm phong và Kiểm định cụm sản phẩm",
    ],
    stepSubtitles: ["", "", ""],
    stepFooters: ["", "", "Bootstrap (Efron & Tibshirani, 1993) / Holm (1979)"],
    sectionLabel: "Phương pháp thực nghiệm",
    footerSource: "Bootstrap (Efron & Tibshirani, 1993) / Holm (1979)",
    section: "Dữ liệu & Phương pháp",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Row CV vs Product-Group CV", "Vì sao chọn Macro-F1", "Quy trình niêm phong & Thống kê"],
    objective: "Trực quan hóa cùng một tập 6 đánh giá minh họa khi chia theo dòng vs chia theo nhóm sản phẩm (1 fold trong 3-fold CV), chứng minh bẫy Accuracy (73,45% vs 21,17% Macro-F1 đánh giá bình đẳng 4 lớp), và trình bày quy trình Train/Dev/Test niêm phong.",
    takeaway: "Group CV gom 1.684 sản phẩm dùng chung mô tả thành 1.637 nhóm độc lập để mô phỏng sản phẩm mới; Macro-F1 đánh giá bình đẳng 4 lớp; mọi lựa chọn mô hình khóa trước khi mở Dev/Test.",
    evidenceRef: "ML_SPEC §1–§2, §5, §8–§12; e03_guard_test.json; e04_guard_stats.json; Phụ lục H, I, J",
    deliveryScript:
      "[Bước 1] Để đo tổng quát hóa sang sản phẩm mới ngay trên Train, hãy xem cùng một tập sáu đánh giá minh họa trong một fold của 3-fold CV: chia theo dòng để cùng mô tả sản phẩm A xuất hiện ở cả hai phía, còn chia theo nhóm gom 1.684 sản phẩm dùng chung mô tả thành 1.637 cụm độc lập đưa trọn sang một phía. [Bước 2] Về thước đo, mô hình luôn đoán NO-SPAM vẫn đạt 73,45% Accuracy dù bỏ sót toàn bộ spam; Macro-F1 đánh giá bình đẳng bốn lớp nên phơi bày ngay mức 21,17%. [Bước 3] Mọi lựa chọn khóa trên Train trước khi mở Dev 1 lần hiệu chỉnh nhiệt độ T và chấm Test đúng 1 lần bằng bootstrap cụm sản phẩm kèm Holm.",
    presenterReference:
      "• F16 lưu ý chuẩn học thuật: Macro-F1 đánh giá bình đẳng 4 lớp (trọng số 1/4 mỗi lớp), KHÔNG tự xử lý mất cân bằng lớp trong huấn luyện.\n• Số liệu bẫy Accuracy trên Test (n = 3.963): M0 đoán toàn NO-SPAM đạt Acc 73,45% (2.911/3.963), Weighted-F1 62,21%, Macro-F1 21,17% (F1 4 lớp: 84,7% / 0% / 0% / 0%).\n• Phạm vi Dev tách bạch cho từng thành phần (F02, lưu giữ cho Q&A): ReviewGuard chính (M4/M5) chỉ dùng Dev để calibration sau design-freeze (T_M4 = 1,212031, T_M5 = 1,342032); R1 là ngoại lệ tái lập bài báo gốc; ReviewInsight I2 dùng UIT Dev (1.112) & Eval Dev (10 SP); MatchGate dùng 5 SP Eval Dev.\n• Kiểm định thống kê: Paired product-cluster bootstrap (B = 2.000, seed 2026) + Holm–Bonferroni cho {C1, C2} tại α = 0,05; Wilson 95% CI cho recall từng lớp; đầu cuối 30 SP chỉ báo 95% CI mô tả. Xem Phụ lục H, I, J; QA-02, QA-03, QA-08, QA-29.",
    shortPathCue: "Đi nhanh qua Bước 2 (73,45% vs 21,17%) và chốt gọn 3 mốc Train → Khóa thiết kế/Dev → Test 1 lần ở Bước 3.",
    transitionCue: "Với phương pháp đánh giá đã thiết lập chặt chẽ, nhóm thiết kế kiến trúc hai mô hình lọc spam như thế nào?",
  },
  {
    id: "s06",
    badge: "06",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "M4: PhoBERT và Phép tính Masked Mean Pooling",
    subtitle: "",
    stepTitles: [
      "M4: PhoBERT và Phép tính Masked Mean Pooling",
      "M5: Cơ chế Softmax Attention trên cửa sổ mô tả",
      "M5: Hợp nhất 6 khối (1.057 chiều) và Đối chiếu M4",
    ],
    stepSubtitles: ["", "", ""],
    stepFooters: [
      "PhoBERT (Nguyen & Nguyen, 2020) / Ma trận 5×3 là ví dụ toán học thu nhỏ cho 1 đánh giá",
      "PhoBERT (Nguyen & Nguyen, 2020) / Không gian 3 trục giả lập chỉ minh họa tổng hợp trọng số (M5 thật: 256 chiều ẩn; không phải giải thích nhân quả)",
      "Sơ đồ kiến trúc theo mã nguồn VietTrust",
    ],
    sectionLabel: "Kiến trúc mô hình",
    footerSource: "PhoBERT (Nguyen & Nguyen, 2020)",
    section: "Mô hình & Huấn luyện",
    speaker: "Huy",
    durationSec: 70,
    stepLabels: ["M4 & Masked Mean Pooling", "M5 & Softmax Attention (3D)", "M5: Hợp nhất 6 khối (1.057d)"],
    objective: "Giới thiệu lần đầu ký hiệu M4 và M5 kèm minh họa toán học tính trực tiếp từ công thức thật: Masked Mean Pooling (ma trận 5×3 cho 1 mẫu thu nhỏ thay cho N×768), M5 Softmax Attention trong không gian 3D trực giao (tính điểm, che −∞, chuẩn hóa α và tổ hợp lồi d nằm trên mặt phẳng tam giác của 3 cửa sổ hợp lệ) và hợp nhất 6 khối 1.057d (ghi rõ sơ đồ khái quát không theo tỷ lệ).",
    takeaway: "M4 (135,20M tham số) trung bình chỉ các token nội dung qua Masked Mean Pooling; M5 (135,67M huấn luyện) thêm cache mô tả đóng băng, tổng hợp có trọng số Softmax Attention và ghép 6 khối thành 1.057 chiều.",
    evidenceRef: "ML_SPEC §6.1–§6.3; src/reviewtrust/models/neural.py; description_cache.json; Phụ lục E & F",
    deliveryScript:
      "[Bước 1] Kiến trúc đầu tiên là M4 chỉ đọc đánh giá: PhoBERT-base tạo ma trận N × 768. Xem ví dụ thu nhỏ 3 chiều: mặt nạ loại token đặc biệt và đệm (m = 0), chỉ trung bình ba token nội dung Pin, dùng, ổn ra vector kết quả rồi qua đầu phân loại 4 lớp. [Bước 2] Kiến trúc M5 thêm ngữ cảnh: nhánh đánh giá khởi tạo mới tạo truy vấn r đối chiếu tối đa 4 cửa sổ mô tả đã chiếu huấn luyện từ cache 768d đóng băng. Mô phỏng trên 3 trục giả lập (M5 thật là 256 chiều ẩn) tính điểm chia căn ba, che đệm âm vô cực, Softmax ra trọng số tổng bằng 1 tạo vector d nằm trên mặt phẳng bao lồi, không chọn cứng và không phải giải thích nhân quả. [Bước 3] Cuối cùng, M5 ghép 6 khối gồm đánh giá r, mô tả d, hai tương tác độ lệch và tích phần tử, danh mục và tỷ lệ chép 5-gram thành 1.057 chiều; tổng 135,67M tham số so với 135,20M của M4.",
    presenterReference:
      "• Khớp tuyệt đối mã nguồn `src/reviewtrust/models/neural.py` và kiểm chứng bằng `presentation/src/lib/math.ts` + `proj3d.ts`:\n  - Bước 1 (`computeMaskedMeanPooling`): ma trận 2D cho 1 đánh giá (5 token × 3 chiều giả lập, thực tế N × 768), `m = [0, 1, 1, 1, 0]` → `h_r = [+0,60; +0,40; +0,10]`. `M4Model`: 135.196.676 tham số; `768 → 256 (LN, GELU, Drop 0,2) → 4`.\n  - Bước 2 (`computeScaledDotAttention` + `project3D`): không gian 3D giả lập trên 3 trục minh họa `e_1 (Pin)`, `e_2 (Chống ồn)`, `e_3 (Bảo hành)` (M5 thật là 256 chiều ẩn không có trục gán nhãn ngữ nghĩa cố định), 4 cửa sổ (3 hợp lệ + 1 `<pad>` che `−∞`) × 3 chiều chia √3 (thực tế d_a = 256, chia √256 = 16). Đầu vào 1 chữ số thập phân chính xác (truy vấn mặc định `r = [+1,2; +0,3; +0,1]` → `s = [+1,01; +0,39; +0,18; −∞]`, `α = [0,51; 0,27; 0,22; 0,00]`, `d = [+0,79; +0,53; +0,39]`), không làm tròn trung gian. Chứng minh toán học `d = Σ α_k w_k` thuộc mặt phẳng tam giác bao lồi `conv(w_1, w_2, w_3)` trong R³, KHÔNG chọn cứng 1 cửa sổ và KHÔNG phải giải thích nhân quả (F08, F31). Bộ mã hóa mô tả đóng băng hoàn toàn (0 gradient), cache 1.637 mô tả / 3.402 cửa sổ vừa GPU 8 GiB.\n  - Bước 3 (F17): `[r (256), d (256), |r−d| (256), r⊙d (256), c (32), s (1)]` = 1.057d → `1.057 → 256 (LN, GELU, Drop 0,3) → 4`; ghi rõ độ rộng khối không vẽ theo tỷ lệ chiều thực. M5 có 135.665.828 tham số huấn luyện (+469.152). Xem Phụ lục E & F; QA-10, QA-11.",
    shortPathCue: "Ở Bước 1 chỉ nhanh 2 hàng bị gạch bỏ và phép chia 3; Bước 2 chỉ tổng hợp có trọng số d ≠ W1; Bước 3 chốt 6 khối = 1.057 chiều.",
    transitionCue: "Sau khi có kiến trúc M4 và M5, quá trình huấn luyện diễn ra ra sao và vì sao nhóm chọn PhoBERT làm xương sống?",
  },
  {
    id: "s07",
    badge: "07",
    tier: "extended",
    variant: "main",
    phase: "academic",
    title: "Vì sao dừng huấn luyện ở Epoch 2?",
    subtitle: "",
    stepTitles: [
      "Vì sao dừng huấn luyện ở Epoch 2?",
      "Vì sao chọn PhoBERT-base?",
      "Vì sao giữ Cross-Entropy chuẩn?",
    ],
    stepSubtitles: ["", "", ""],
    stepFooters: [
      "Tối ưu: AdamW (Loshchilov & Hutter, 2019)",
      "Pretrained: PhoBERT / BamiBERT / ViSoBERT",
      "Logit Adjustment (Menon et al., 2021)",
    ],
    sectionLabel: "Huấn luyện & sàng lọc",
    footerSource: "AdamW (Loshchilov & Hutter, 2019) / Logit Adjustment (Menon et al., 2021)",
    section: "Mô hình & Huấn luyện",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Đường cong học & Overfitting", "Sàng lọc xương sống", "Vì sao giữ Cross-Entropy chuẩn"],
    objective: "Biến dữ liệu huấn luyện thành 3 câu chuyện thị giác tập trung: (1) Learning curve chủ đạo phát hiện overfitting sau Epoch 2, (2) Sàng lọc PhoBERT trên 3-fold CV, (3) DeltaDotPlot thí nghiệm hàm mất mát lớp hiếm (đẩy chi tiết optimizer & bảng 3×6 sang Phụ lục D/G).",
    takeaway: "Validation NLL trung bình 9 lượt của M4 chạm đáy 0,327 ở Epoch 2 (7/9 lượt M4 đạt đáy ở Ep 2) rồi bật tăng nên khóa 2 epoch; PhoBERT dẫn đầu 74,84% trên 3-fold CV; Cross-Entropy chuẩn vượt cả trọng số cân bằng và hiệu chỉnh logit.",
    evidenceRef: "ML_SPEC §7.1–§7.3; learning_curves.json; backbone_screen.json; loss_study.json; classical_cv.json; Phụ lục C, D, G",
    deliveryScript:
      "[Bước 1] Trên đường cong trung bình đủ 9 lượt huấn luyện M4 bằng AdamW (dừng sớm nội bộ 10%, không chạm Dev), Train loss giảm đều từ 0,557 xuống 0,163 nhưng Validation NLL chạm đáy 0,327 ở Epoch 2 (7/9 lượt M4 đạt đáy Ep 2, 2/9 ở Ep 3) rồi bật tăng lên 0,394, cho thấy dấu hiệu overfitting nên nhóm khóa 2 epoch. [Bước 2] Qua 39 lượt sàng lọc 3-fold CV, PhoBERT-base dẫn đầu 74,84%, vượt BamiBERT, SVM cân bằng M2w và ViSoBERT với giấy phép MIT. [Bước 3] Cả trọng số cân bằng L1 (−0,82 pp; NLL 0,333) lẫn hiệu chỉnh logit L2 (−1,10 pp; NLL 0,398) đều có Macro-F1 thấp hơn và NLL cao hơn Cross-Entropy chuẩn L0 (74,84%; NLL 0,299), nên giữ L0.",
    presenterReference:
      "• Cấu hình chi tiết (chuyển khỏi màn chiếu chính sang Phụ lục G): AdamW (`lr = 2e-5`, weight decay `0,01`), warmup tuyến tính `10%`, batch `16`, patience `2`, trích `10%` nội bộ mỗi fold để không chạm Dev.\n• `learning_curves.json` (`M4_cv3_row`, đủ 9/9 lượt ở Ep 1–4 tránh survivorship bias vì Ep 5 còn 2/9 lượt): Ep 1 (0,5567 / 0,3658) → Ep 2 (0,3064 / 0,3275, đáy) → Ep 3 (0,2237 / 0,3448) → Ep 4 (0,1635 / 0,3941). Phân bố `best_epochs`: M4 có 7/9 lượt tối ưu ở Ep 2 và 2/9 ở Ep 3 (`[2,2,3,2,2,2,2,2,3]`); M5 có 6/9 ở Ep 2 và 3/9 ở Ep 3; trung vị đều bằng 2. (F18: dùng 'dấu hiệu overfitting').\n• Sàng lọc `cv3_row` (seed 42): PhoBERT M4 74,84% (3-seed TB 73,81% ± 1,10%), BamiBERT 73,41%, SVM cân bằng M2w 71,58% (5-fold CV: 72,33%; M1 67,33%, M3 51,52%, M0 21,19%), ViSoBERT 69,87%.\n• Thí nghiệm hàm mất mát (D-103, F29, bảng chi tiết tại Phụ lục G): `NLL = -(1/N) Σ log p_θ(y_i | x_i)`. NLL thấp hơn thể hiện chất lượng dự đoán nhãn đúng tốt hơn xét theo log-loss trung bình trên tập đánh giá. L0 74,84% (NLL 0,2994) vs L1 trọng số lớp cân bằng 74,02% (−0,82 pp, NLL 0,3334) vs L2 Logit Adjustment τ=1 73,74% (−1,10 pp, NLL 0,3977); ngưỡng đổi = +1,10 pp (= SD_L0). L1 và L2 đều có Macro-F1 thấp hơn và NLL cao hơn L0. Xem Phụ lục C, D, G; QA-09, QA-12, QA-27.",
    shortPathCue: "Bước 1 chỉ thẳng đáy Epoch 2 và vùng overfitting; Bước 2 lướt 4 thanh 3-fold CV; Bước 3 chốt giữ Cross-Entropy chuẩn.",
    transitionCue: "Bây giờ hãy xem các mô hình này đạt hiệu năng thực tế ra sao khi chấm một lần duy nhất trên tập kiểm tra độc lập.",
  },
  {
    id: "s08",
    badge: "08",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "M4 vượt SVM cân bằng +5,15 pp trên tập Test",
    subtitle: "",
    stepTitles: [
      "M4 vượt SVM cân bằng +5,15 pp trên tập Test",
      "Hai điểm nghẽn lớp hiếm trong ma trận 4×4",
    ],
    stepSubtitles: ["", ""],
    stepFooters: ["ViSpamReviews Test (n = 3.963)", ""],
    sectionLabel: "Kết quả ReviewGuard",
    footerSource: "ViSpamReviews Test (n = 3.963)",
    section: "Kết quả Thực nghiệm & RQ1",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Bảng xếp hạng & Kiểm định", "Phân tích lỗi 4×4"],
    objective: "Trình bày rõ kết quả Test (77,18% Macro-F1, +5,15 pp vs M2w, p_Holm = 0,0020), giới hạn 99,3% sản phẩm quen mặt và phân tích ma trận nhầm lẫn 4×4.",
    takeaway: "Trên 3.963 đánh giá Test, M4 đạt 77,18% Macro-F1, vượt SVM cân bằng M2w +5,15 pp (p_Holm = 0,0020) và bản tái lập bài báo gốc R1 +9,34 pp; hai điểm nghẽn còn lại là SPAM-2 lọt vào NO-SPAM (117 ca) và Recall SPAM-1 (51,9%).",
    evidenceRef: "e03_guard_test.json; e04_guard_stats.json; e06_error_analysis.json; Phụ lục J & O",
    deliveryScript:
      "[Bước 1] Khi chấm một lần duy nhất trên 3.963 đánh giá Test, M4 đạt 77,18% Macro-F1 và 90,99% Accuracy (trung bình 3 seed đạt 77,07% ± 0,36%). Kiểm định bootstrap cụm sản phẩm hiệu chỉnh Holm xác nhận M4 vượt SVM cân bằng M2w +5,15 pp (p_Holm = 0,0020) và vượt bản tái lập bài báo gốc R1 +9,34 pp; M5 thấp hơn −1,60 pp và không có ý nghĩa thống kê. Lưu ý 99,3% dòng Test thuộc sản phẩm đã thấy trong Train. [Bước 2] Ma trận 4×4 lộ hai điểm nghẽn lớp hiếm: 117 ca SPAM-2 lọt vào NO-SPAM (câu ngắn trộn khen shop với nhận xét giá) và Recall SPAM-1 mới đạt 51,9%.",
    presenterReference:
      "• Số liệu Test đầy đủ (seed 42, n = 3.963): M4 77,18% (Acc 90,99%; 3-seed 77,07% ± 0,36%), M4-B BamiBERT 76,53%, M5 ContextTrust 75,58% (3-seed 75,68% ± 1,25%), M4-V ViSoBERT 73,37%, M2w SVM cân bằng 72,03%, R1 tái lập bài báo gốc 67,84% (3-seed 68,35% ± 0,55%), M0 đa số 21,17%.\n• Kiểm định chính `e04_guard_stats.json` (B = 2.000, 1.484 cụm SP): C1 (M4 − M2w) = +5,15 pp [+2,22; +8,03], p_raw = 0,0010, p_Holm = 0,0020 (có ý nghĩa); C2 (M5 − M4, seed 42) = −1,5975 pp → −1,60 pp [−3,51; −0,003], p_raw = p_Holm = 0,0500 (không đạt p_Holm < 0,05).\n• Chỉ báo Mean ± SD trên n = 3 seed (M4 77,07% ± 0,36% vs M5 75,68% ± 1,25%). Với 117 ca SPAM-2 → NO-SPAM, kiểm mẫu định tính 10 ca tự tin cao (E06) ghi nhận câu trộn khen shop và giá/sản phẩm. Xem Phụ lục J, O; QA-01, QA-07, QA-28.",
    shortPathCue: "Ở Bước 2 chỉ thẳng hai điểm nghẽn: 117 ca SPAM-2 → NO-SPAM và Recall 51,9% của SPAM-1.",
    transitionCue: "Vậy trên sản phẩm hoàn toàn mới thì sao, và liệu ngữ cảnh sản phẩm ở M5 có thực sự hữu ích như giả thuyết ban đầu?",
  },
  {
    id: "s09",
    badge: "09",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Ngữ cảnh có giúp trên nhóm SP chưa thấy (Train Group CV)?",
    subtitle: "",
    stepTitles: [
      "Ngữ cảnh có giúp trên nhóm SP chưa thấy (Train Group CV)?",
      "Vì sao chốt M4 trước khi mở tập Test?",
    ],
    stepSubtitles: ["", ""],
    stepFooters: ["", ""],
    sectionLabel: "Kiểm chứng RQ1",
    footerSource: "",
    section: "Kết quả Thực nghiệm & RQ1",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Group CV & Bất định thống kê", "Vì sao chốt M4 trước Test"],
    objective: "Trả lời trung thực hai câu hỏi cốt lõi: (1) Ngữ cảnh có giúp trên 1.637 nhóm SP chưa thấy trong fold huấn luyện của Train Group CV không (phóng lớn +0,30 pp & 95% CI [−1,08; +1,71], giữ F19 phân biệt tập seed và phương pháp tổng hợp), (2) Vì sao chốt M4 trước Test, rồi chuyển giao sang Minh.",
    takeaway: "Trong Train Group CV (1.637 nhóm SP chưa xuất hiện trong fold huấn luyện), M5 chỉ chênh +0,30 pp với 95% CI [−1,08; +1,71] phủ rộng quanh 0 (p = 0,673); M4 được chốt trước Test vì M5 trượt 3 tiêu chí thăng hạng đăng ký trước.",
    evidenceRef: "rq1_cv.json; m4_group_cv.json; e04_guard_stats.json; D-116; Phụ lục F, I, J",
    deliveryScript:
      "[Bước 1] Trả lời RQ1 bằng bootstrap cụm sản phẩm trên OOF gộp 2 seed {13, 2026} (tách seed 42 đã dùng chọn tốc độ học): ở chia dòng, M5 hơn M4 +1,26 pp và hơn mô tả xáo trên chia dòng +0,92 pp. Nhưng trên Train Group CV (1.637 nhóm SP chưa thấy trong fold học), chênh lệch còn +0,30 pp với 95% CI [−1,08; +1,71] (p = 0,673): chưa đủ bằng chứng cải thiện, còn hiệu Row trừ Group chứa 0. [Bước 2] Trên cổng thăng hạng 3 seed đăng ký trước Test (gồm cả seed 42), M5 trượt cả ba tiêu chí (+0,38; −0,93; −3,31 pp) nên chốt M4 trước Test; kết quả Test hậu nghiệm đồng thuận. Em mời Minh tiếp tục.",
    presenterReference:
      "• Phân biệt chặt hai thống kê (F03, F09, F19): (a) Suy luận RQ1 dùng bootstrap trên xác suất OOF gộp 2 seed {13, 2026} (tách seed 42 chọn LR): Row +1,26 pp (p = 0,002), Group +0,30 pp [−1,08; +1,71] (p = 0,673), Shuffled +0,92 pp (p = 0,035), Row−Group +0,96 pp [−0,54; +2,45] (p = 0,200); (b) Tiêu chí thăng hạng D-116 dùng trung bình điểm Macro-F1 trên 3 seed {13, 42, 2026}: Row +0,38 pp, Group −0,93 pp, SPAM-2 Group −3,31 pp (M5 drop Row→Group = −1,59 pp từ −1,5920 pp). Hai thống kê KHÁC NHAU CẢ TẬP SEED LẪN PHƯƠNG PHÁP TỔNG HỢP nên không quy toàn bộ chênh lệch riêng cho seed 42.\n• Chi tiết chuyển xuống Phụ lục I & O: Test 3-seed SD (M4 77,07% ± 0,36% vs M5 75,68% ± 1,25%), lát cắt sàn Tiki (63,66% vs 55,72%, +7,94 pp), phép thử tráo ngữ cảnh N16 (0,57% đổi state).\n• Phạm vi M5: bộ mã hóa mô tả đóng băng vừa GPU 8 GiB; biến thể mở khóa hai encoder (M5-ft) chưa chạy.\n• [ĐIỂM CHUYỂN GIAO DUY NHẤT HUY → MINH]. Xem QA-04, QA-05, QA-06.",
    shortPathCue: "Bước 1 chốt +1,26 pp (dòng) vs +0,30 pp (nhóm SP, CI chứa 0); Bước 2 nhấn M4 chốt trước Test rồi trao lời sang Minh.",
    transitionCue: "[CHUYỂN GIAO HUY → MINH] M4 đã được chọn triển khai; Minh tiếp nối từ hiệu chỉnh xác suất (Slide 10) đến hết bài và phần Live Demo.",
  },
  {
    id: "s10",
    badge: "10",
    tier: "core",
    variant: "example",
    phase: "academic",
    title: "Temperature Scaling: Giữ argmax, đổi định tuyến ca biên",
    subtitle: "",
    stepTitles: [
      "Temperature Scaling: Giữ argmax, đổi định tuyến ca biên",
      "Hiệu chỉnh giảm 68,7% sai số ECE-15 trên Test",
    ],
    stepSubtitles: ["", ""],
    stepFooters: [
      "Guo et al. (2017)",
      "Guo et al. (2017) / ViSpamReviews Test (n = 3.963)",
    ],
    sectionLabel: "Hiệu chỉnh xác suất",
    footerSource: "Guo et al. (2017)",
    section: "Độ tin cậy & Hệ thống Ứng dụng",
    speaker: "Minh",
    durationSec: 55,
    stepLabels: ["Mô phỏng vượt ngưỡng 50%", "Biểu đồ độ tin cậy trên Test"],
    objective: "Tách minh bạch giữa Mô phỏng toán học trên logit giả lập (Bước 1: argmax bất biến nhưng routing đổi sang MIXED_EVIDENCE) và Dữ liệu thực nghiệm trên 3.963 mẫu Test (Bước 2: giảm 68,7% ECE-15).",
    takeaway: "Temperature Scaling (T = 1,212 khớp 1 lần trên Dev) bảo toàn 100% argmax nhưng chuyển ca biên mập mờ sang Chưa rõ ràng và giảm 68,7% Test ECE-15 (0,0356 → 0,0112).",
    evidenceRef: "PROJECT_SPEC §6.1; ML_SPEC §8; calibration.json; e03_guard_test.json; web/js/sim-math.mjs; Phụ lục K",
    deliveryScript:
      "Cảm ơn Huy. Em là Minh tiếp tục phần hai. [Bước 1] Mạng nơ-ron hay tự tin thái quá nên ta chia logit cho T = 1,212 (tối ưu NLL 1 lần trên Dev). Trong mô phỏng logit giả lập (không phải suy luận thật): tại T = 1, P(NO-SPAM) 53,16% vào Sản phẩm; chia T = 1,212 giữ nguyên argmax NO-SPAM nhưng hạ xuống 47,81% dưới ngưỡng 50% để chuyển sang Chưa rõ ràng. [Bước 2] Trên Test độc lập: giảm 68,7% sai số ECE-15 (0,0356 → 0,0112), Macro-F1 bất biến 77,18%; hiệu chỉnh hoạt động ở cấp tập dữ liệu.",
    presenterReference:
      "• Bước 1 là MÔ PHỎNG TOÁN HỌC trên logit giả lập z = [+1,30; +0,05; +0,15; +0,02]: T = 1,000 → p_NO = 53,16% (NO_SPAM_TOP); T = 1,212031 → p_NO = 47,81% (q = 52,19% > 50% → MIXED_EVIDENCE). Ca MIXED_EVIDENCE thật trên M4 trình diễn ở Live Demo Bước 4.\n• Quy tắc `decision.py`: tính trên xác suất hiệu chỉnh chưa làm tròn; trên Dev thực đo có 2 dòng đổi từ NO_SPAM_TOP sang MIXED_EVIDENCE.\n• Bước 2 là DỮ LIỆU THỰC NGHIỆM Test (n = 3.963): ECE15_top 0,0356 → 0,0112 (−68,7%), ECE15_q 0,0358 → 0,0159, NLL 0,2845 → 0,2739; Dev in-sample: ECE15_top 0,0410 → 0,0225. Xem Phụ lục K; QA-13.",
    shortPathCue: "Ở Bước 1 bấm nhanh T = 1,000 → 1,212 chỉ 53,16% → 47,81%; Bước 2 chốt −68,7% ECE-15 và giới hạn cấp tập dữ liệu.",
    transitionCue: "Xác suất của M4 đã hiệu chỉnh tốt trên dữ liệu chuẩn, nhưng khi gặp nhiễu tiếng Việt đời thực và dữ liệu sàn năm 2026 thì mô hình chịu đựng ra sao?",
  },
  {
    id: "s11",
    badge: "11",
    tier: "extended",
    variant: "main",
    phase: "academic",
    title: "Mất dấu tiếng Việt làm M4 tụt 32,31 pp",
    subtitle: "",
    stepTitles: [
      "Mất dấu tiếng Việt làm M4 tụt 32,31 pp",
      "Chẩn đoán mô tả trên dữ liệu Live Tiki 2026",
    ],
    stepSubtitles: ["", ""],
    stepFooters: ["", ""],
    sectionLabel: "Độ vững & dữ liệu mới",
    footerSource: "",
    section: "Độ tin cậy & Hệ thống Ứng dụng",
    speaker: "Minh",
    durationSec: 50,
    stepLabels: ["Bốn dạng nhiễu tiếng Việt", "Chẩn đoán mô tả Live Tiki 2026"],
    objective: "Báo cáo trung thực hai thước đo độ vững tách bạch, nêu giả thuyết giải thích về mất dấu/tokenizer một cách chuẩn học thuật (F20: chưa có ablation tách riêng), và giới thiệu tập neo (167 OOF) + Live Tiki 2026 (178 mẫu) đúng tại Bước 2.",
    takeaway: "M4 vững trước lỗi dấu câu (−1,24 pp), teencode (−0,98 pp) và kéo dài ký tự (−0,17 pp Recall) nhưng nhạy mất dấu (−32,31 pp); Live 2026 giảm còn 37,63% đi kèm lệch quy chuẩn gán nhãn và câu ≤ 5 từ.",
    evidenceRef: "e03_guard_test.json (E05, RQ3c); e06_error_analysis.json; Phụ lục O",
    deliveryScript:
      "[Bước 1] Kiểm tra độ vững M4 trên bốn dạng nhiễu tách hai thang đo: dấu câu và teencode chỉ đổi quanh 1 điểm, kéo dài ký tự đo riêng bằng NO-SPAM Recall gần như bất biến (−0,17 pp), nhưng xóa dấu làm M4 tụt 32,31 pp do phần lớn SPAM-1 và SPAM-2 rơi sang NO-SPAM (ViSoBERT −22,11 pp). Giả thuyết về tách từ có dấu chưa có ablation tách riêng. [Bước 2] Trên 167 mẫu neo OOF kiểm tra lệch quy chuẩn và 178 mẫu Live Tiki 2026: Live 2026 còn 37,63% (trần ≤ 75% do vắng SPAM-1), Accuracy chỉ 44,8% trên 67 câu ≤ 5 từ và κ = 0,236.",
    presenterReference:
      "• Thang đo tách bạch (VT-09 / E05): Khối 1 Δ Macro-F1 (n = 3.963, mốc M4 77,18%): xóa dấu −32,31 pp (44,87%; M4-V −22,11 pp → 51,26%; M4-B −27,41 pp), dấu câu −1,24 pp, teencode −0,98 pp. Khối 2 Δ NO-SPAM Recall (n = 2.911 gold NO-SPAM): kéo dài ký tự −0,17 pp (96,05% → 95,88%).\n• Chuyển dịch thực đo từ ma trận nhầm lẫn E05 (`e03_guard_test.json`, xóa dấu): SPAM-1 F1 tụt về 0% (40/54 → NO-SPAM), SPAM-2 tụt về 13,3% (263/309 → NO-SPAM), chiếm 86,4% mức sụt Macro-F1; đồng thời 219/2.911 NO-SPAM bị đẩy sang SPAM-3. F20: liên hệ với RDRSegmenter/từ vựng có dấu là GIẢ THUYẾT GIẢI THÍCH (chưa chạy ablation tách riêng tokenizer với trọng số backbone).\n• Chẩn đoán mô tả 4 mốc (RQ3c, không phân rã nhân quả): a. Test 2021 (77,18%; riêng sàn Tiki 63,66%), b. Tập neo 167 OOF nhãn gốc (76,45%), c. Tập neo 167 OOF nhãn nhóm (56,69%, c−b = −19,76 pp), d. Live Tiki 2026 (37,63%, 178 mẫu / 16 SP, d−c = −19,06 pp; vắng SPAM-1 nên trần Macro-F1 ≤ 75%). Câu ≤ 5 từ (67/178): Acc 44,78% vs 6–20 từ (81/178): 92,59%; 35/49 lỗi là NO-SPAM → SPAM-3; κ = 0,236. Xem Phụ lục O; QA-14, QA-15.",
    shortPathCue: "Bước 1 nhấn mất dấu (−32,31 pp, giả thuyết tokenizer); Bước 2 chốt câu ≤ 5 từ và chẩn đoán mô tả phi nhân quả.",
    transitionCue: "Từ nền tảng bộ lọc spam đã hiệu chỉnh và kiểm tra độ vững, toàn bộ hệ thống ứng dụng VietTrust hoạt động như thế nào?",
  },
  {
    id: "s12",
    badge: "12",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Đường ống ứng dụng VietTrust từ đánh giá đến báo cáo",
    subtitle: "",
    stepTitles: [
      "Bước 1: Lọc spam hiệu chỉnh và Định tuyến công khai",
      "Bước 2: Trích khía cạnh và Gắn cờ khớp sản phẩm",
      "Bước 3: Tổng hợp nhận định khi đạt ngưỡng ≥ 2",
    ],
    stepSubtitles: ["", "", ""],
    stepFooters: ["", "", ""],
    sectionLabel: "Hệ thống ứng dụng",
    footerSource: "",
    section: "Độ tin cậy & Hệ thống Ứng dụng",
    speaker: "Minh",
    durationSec: 50,
    stepLabels: ["Lọc spam & Định tuyến công khai", "Khía cạnh & Khớp sản phẩm", "Tổng hợp báo cáo có ngưỡng"],
    objective: "Dẫn dắt 6 khâu bằng ánh đèn tập trung (guided spotlight) theo đúng 3 bước để người nghe không phải đọc đồng thời cả 6 khối; nhấn mạnh không xóa ngầm, MatchGate chỉ gắn cờ và ngưỡng m_min = 2.",
    takeaway: "Mọi đánh giá đều được công khai trong 4 nhánh định tuyến; chỉ nhánh Sản phẩm và Dịch vụ đi qua trích xuất khía cạnh; MatchGate chỉ gắn cờ tham khảo; báo cáo chỉ lập nhận định khi có từ 2 đánh giá đồng thuận.",
    evidenceRef: "PROJECT_SPEC §6.1–§6.3; SYSTEM_SPEC §1; src/reviewtrust/aggregation/; Phụ lục M",
    deliveryScript:
      "[Bước 1] Trong hệ thống ứng dụng, đánh giá qua M4 hiệu chỉnh rồi được bộ định tuyến chia công khai bốn nhóm mà không xóa ngầm: Sản phẩm, Dịch vụ tách riêng, Cần thận trọng và Chưa rõ ràng. [Bước 2] Hai nhóm sau dừng sớm. Sản phẩm và Dịch vụ đi qua ReviewInsight I2 trích khía cạnh; nhánh Sản phẩm đi thêm MatchGate chỉ gắn cờ tham khảo, không xóa hay đổi nhãn spam. [Bước 3] Bộ tổng hợp chỉ lập nhận định khi có từ 2 đánh giá đồng thuận kèm trích dẫn gốc, không dùng LLM.",
    presenterReference:
      "• Khớp tuyệt đối mã nguồn `routing.py` & `aggregate.py`: `product` nạp đủ 10 khía cạnh; `service` (SPAM-2) chỉ nạp khía cạnh `SER&ACC`; `flagged` (SPAM-1/3) và `uncertain` (MIXED_EVIDENCE) bỏ qua I2 và MatchGate.\n• MatchGate chạy chế độ `display_only`: không đổi `product` sang `context_mismatch` (chế độ `active` chỉ dùng trong phép thử giả định stress test).\n• Ngưỡng `m_min = 2`, tối đa 3 trích dẫn điểm cao nhất, cảnh báo `LOW_SUPPORT` khi support < 5, chỉ hiện tỷ lệ % khi support ≥ 10. Xem Phụ lục M; QA-17, QA-18.",
    shortPathCue: "Bấm nhịp nhàng qua 3 bước spotlight: không xóa ngầm → MatchGate chỉ gắn cờ → ngưỡng ≥ 2.",
    transitionCue: "Hãy xem kỹ hơn hai khối ứng dụng cốt lõi này: mô hình đa nhãn ReviewInsight khác M4 ở đâu, và vì sao MatchGate chỉ gắn cờ tham khảo?",
  },
  {
    id: "s13",
    badge: "13",
    tier: "extended",
    variant: "main",
    phase: "academic",
    title: "Đơn nhãn 4 lớp (M4) vs Đa nhãn 30 cặp (I2)",
    subtitle: "",
    stepTitles: [
      "Đơn nhãn 4 lớp (M4) vs Đa nhãn 30 cặp (I2)",
      "Hiệu năng ReviewInsight I2 và Chuyển miền đa sản phẩm",
      "MatchGate: Luật tất định khóa ở chế độ chỉ gắn cờ",
    ],
    stepSubtitles: ["", "", ""],
    stepFooters: [
      "Ví dụ minh họa cơ chế Softmax vs 30 Sigmoid (không phải suy luận thật)",
      "UIT-ViSD4SA (Kim Nguyen et al., 2021)",
      "",
    ],
    sectionLabel: "Khía cạnh & khớp sản phẩm",
    footerSource: "UIT-ViSD4SA (Kim Nguyen et al., 2021)",
    section: "Độ tin cậy & Hệ thống Ứng dụng",
    speaker: "Minh",
    durationSec: 65,
    stepLabels: ["Đơn nhãn 4 lớp vs Đa nhãn 30 cặp", "Hiệu năng I2 & Chuyển miền", "Luật tất định MatchGate"],
    objective: "Tách bạch 3 bước học thuật rõ ràng: (1) Hiểu cơ chế Multi-class Softmax vs Multi-label 30 Sigmoid trên lưới 10×3 trước khi xem số liệu, (2) Hiệu năng 4 mô hình & chuyển miền Precision (−8,35 pp) vs Recall (−24,97 pp) phân tách rõ bằng chứng thực đo với giả thuyết từ vựng chưa qua ablation, (3) MatchGate tất định tách cổng Dev (FRR 5,56%) với kiểm chứng Test E09.",
    takeaway: "ReviewInsight I2 (30 đầu ra Sigmoid/BCE dùng chung biểu diễn PhoBERT) đạt 84,11% trên điện thoại nhưng còn 65,78% trên đa sản phẩm do Recall sụt −24,97 pp; MatchGate bị khóa chỉ gắn cờ vì tỷ lệ báo nhầm trên tập phát triển (5,56%) vượt trần 5%.",
    evidenceRef: "src/reviewtrust/models/neural.py (InsightModel); e07_insight_test.json; matchgate_dev_d113_20261208.json; e09_matchgate_test.json; Phụ lục L & M",
    deliveryScript:
      "[Bước 1] Khác với M4 dùng Softmax chuẩn hóa phân phối rồi argmax chọn một nhãn dự đoán, một câu như “Pin bền nhưng loa nhỏ” mang hai ý trái chiều: ReviewInsight I2 dùng 30 đầu ra Sigmoid (10 khía cạnh nhân 3 sắc thái, dùng chung biểu diễn PhoBERT) sinh điểm xác suất riêng từng đầu ra và dùng ngưỡng τ = 0,50 để kích hoạt đồng thời nhiều nhãn. [Bước 2] Thực nghiệm cho thấy I2 dẫn đầu 84,11% trên điện thoại UIT nhưng còn 65,78% trên 214 đánh giá đa sản phẩm: Precision giảm −8,35 pp còn Recall sụt mạnh −24,97 pp; khác biệt từ vựng ngoài điện thoại là giả thuyết hợp lý cần kiểm chứng riêng. [Bước 3] MatchGate là luật tất định: trên 5 SP phát triển, báo nhầm 5,56% vượt trần 5% nên khóa chỉ gắn cờ; kiểm chứng độc lập Test ghi nhận báo nhầm tự nhiên 1,21%, bắt 25,84% ca tráo và thử nghiệm giả định active giảm −7,04 pp.",
    presenterReference:
      "• Kiến trúc I2 (`neural.py:InsightModel`): PhoBERT-base → Masked Mean Pooling → `Dropout(0.1) → Linear(768, 30)`, `BCEWithLogitsLoss`, `lr = 5e-5`, ngưỡng `τ = 0,50`. 30 đầu ra dùng chung biểu diễn PhoBERT nên KHÔNG giả định độc lập thống kê (F28).\n• F21 (chuyển sang Phụ lục L): tỷ lệ trùng khớp mệnh đề bằng chứng (evidence span hit rate, D-113): UIT Test 95,50% (5.013/5.249), VietTrust-Eval Primary 90,43% (312/345).\n• Chuyển miền I2 (F11 & S13a/b): Bằng chứng thực đo E06/E07 là Precision 86,75% → 78,41% (−8,35 pp từ số gốc), Recall 81,62% → 56,65% (−24,97 pp), tụt sâu ở FEATURES (−36,71 pp) và PERFORMANCE (−31,71 pp); riêng lớp hiếm STORAGE đã đạt 0% ngay từ miền gốc UIT Test (n = 34, 3/3 seed; cực hiếm 92/7.785 trên Train nên xác suất không vượt ngưỡng τ = 0,50, chưa có ablation tách ngưỡng). Giả thuyết cần kiểm chứng (chưa có ablation tách riêng): khác biệt từ vựng và cách diễn đạt khía cạnh ngoài miền điện thoại.\n• MatchGate tách Dev vs Test: Dev N19 (5 SP, D-114) FRR 5,56% (3/54) > 5% → khóa `display_only`. Test độc lập E09: Natural FRR 1,21% (3/247), Swap Recall 25,84% (23/89 ca tráo trên 302 cặp; Precision 85,2%), counterfactual active giảm tỷ lệ bằng chứng sai SP −7,04 pp (29,71% → 22,67%, 95% CI [−10,74; −3,47]). Xem Phụ lục L & M; QA-16, QA-17.",
    shortPathCue: "Bước 1 chỉ nhanh lưới 10×3 bật đồng thời 2 ô; Bước 2 chốt Precision −8,35 / Recall −24,97 pp (tách giả thuyết); Bước 3 chốt khóa chỉ gắn cờ từ Dev.",
    transitionCue: "Để thấy các thành phần này tích lũy từng đánh giá thành nhận định cụ thể ra sao, hãy theo dõi một ví dụ minh họa đầu cuối.",
  },
  {
    id: "s14",
    badge: "14",
    tier: "extended",
    variant: "example",
    phase: "academic",
    title: "Ví dụ minh họa: Tích lũy bằng chứng từ 6 đánh giá",
    subtitle: "",
    stepTitles: [
      "Câu 01 đưa hỗ trợ Pin từ 0 → 1 (chưa lập nhận định)",
      "Câu 02 chạm ngưỡng 2/2 lập nhận định; Câu 03 dừng ở 1/2",
      "Xử lý Dịch vụ, dừng sớm và cờ MatchGate tham khảo",
    ],
    stepSubtitles: ["", "", ""],
    stepFooters: ["", "", ""],
    sectionLabel: "Ví dụ đầu cuối",
    footerSource: "",
    section: "Độ tin cậy & Hệ thống Ứng dụng",
    speaker: "Minh",
    durationSec: 50,
    stepLabels: ["Câu 01: Pin 0 → 1 (chưa lập)", "Câu 02–03: Pin 1 → 2 (lập) & Micro 0 → 1", "Câu 04–06: Dịch vụ, dừng sớm & cờ MatchGate"],
    objective: "Thể hiện đúng quá trình tích lũy bằng chứng tuần tự 0 → 1 → 2 theo từng đánh giá mà không lộ đáp án trước; ghi rõ ngưỡng hỗ trợ không phải tỷ lệ đồng thuận của toàn bộ dữ liệu.",
    takeaway: "Chỉ khi đánh giá 02 đẩy hỗ trợ Pin từ 1 lên 2 mới lập nhận định theo mẫu cố định; ý kiến đơn lẻ (Micro 1/2) giữ ở bảng chi tiết; câu 04 sang Dịch vụ, 05 dừng sớm, 06 giữ ở Sản phẩm kèm cờ MatchGate tham khảo.",
    evidenceRef: "PROJECT_SPEC §6.2–§6.3; SYSTEM_SPEC §4; src/reviewtrust/aggregation/aggregate.py; Phụ lục M",
    deliveryScript:
      "Đây là ví dụ minh họa tự viết cho tai nghe Bluetooth, không phải suy luận thật. [Bước 1] Khi mới có Câu 01 khen pin, hỗ trợ Pin tăng từ 0 lên 1 trên ngưỡng 2 nên báo cáo chưa lập nhận định. [Bước 2] Câu 02 tiếp tục khen pin, đẩy hỗ trợ từ 1 lên 2 và lập ngay Điểm mạnh Pin theo mẫu cố định; ngược lại Câu 03 chê micro mới đạt 1/2 nên chưa lập Điểm yếu. [Bước 3] Câu 04 tách sang Dịch vụ, 05 dừng sớm vẫn đếm, còn 06 giữ ở Sản phẩm kèm cờ MatchGate tham khảo. Lưu ý số hỗ trợ không phải tỷ lệ đồng thuận toàn dữ liệu.",
    presenterReference:
      "• Ghi rõ là VÍ DỤ MINH HỌA TỔNG HỢP (6 câu tự viết, không phải suy luận thật từ mô hình).\n• Quy tắc `aggregate.py`: `m_min = 2`, hiển thị tối đa 3 trích dẫn điểm cao nhất; cảnh báo `LOW_SUPPORT` khi support < 5; chỉ hiện % khi support ≥ 10; số hỗ trợ / ngưỡng tối thiểu KHÔNG phải tỷ lệ đồng thuận trên toàn bộ dữ liệu hay bằng chứng chất lượng thực tế.\n• Xem Phụ lục M; QA-18.",
    shortPathCue: "Bấm nhanh qua Bước 1 (0 → 1) và Bước 2 (1 → 2 lập nhận định vs 1/2 chặn) rồi chốt gọn 3 câu phụ trợ ở Bước 3.",
    transitionCue: "Trên ví dụ minh họa thì quy trình rất mạch lạc, vậy khi đo lường toàn hệ thống trên 30 sản phẩm thực tế, bộ lọc spam mang lại giá trị cụ thể gì?",
  },
  {
    id: "s15",
    badge: "15",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Lọc spam giảm 9,15 pp bằng chứng nhiễm trên 30 sản phẩm",
    subtitle: "",
    stepTitles: [
      "Lọc spam giảm 9,15 pp bằng chứng nhiễm trên 30 sản phẩm",
      "28 / 33 lỗi báo cáo (84,8%) chỉ thuộc mô hình khía cạnh I2",
    ],
    stepSubtitles: ["", ""],
    stepFooters: ["", ""],
    sectionLabel: "Đánh giá đầu cuối",
    footerSource: "",
    section: "Đánh giá Đầu cuối & Kết luận",
    speaker: "Minh",
    durationSec: 55,
    stepLabels: ["Tác động lọc spam trên 30 sản phẩm", "Phân rã 33 lỗi báo cáo (28 / 3 / 2)"],
    objective: "Làm nổi bật một kết quả chính mỗi bước: (1) Giảm nhiễm spam 13,74% → 4,59% và so sánh Recall với lọc ngẫu nhiên trên 30 sản phẩm (dùng M4 OOF tách nhóm SP, giữ đủ 2 chuẩn tham chiếu & paired/aggregate CI), (2) Phân rã 33 lỗi thành 28 / 3 / 2.",
    takeaway: "ReviewGuard cắt bằng chứng nhiễm spam từ 13,74% xuống 4,59% (−9,15 pp) và giữ vững Recall 75,29% so với lọc ngẫu nhiên; trong 33 lỗi báo cáo, 28 chỉ do I2, 3 phối hợp I2+M4 và chỉ 2 do riêng M4.",
    evidenceRef: "e08_endtoend_test.json; e06_error_analysis.json; ML_SPEC §17; Phụ lục N & O",
    deliveryScript:
      "[Bước 1] Trên 30 sản phẩm kiểm thử (dùng M4 OOF tách nhóm SP), ReviewGuard cắt bằng chứng nhiễm spam từ 13,74% xuống 4,59% (−9,15 pp, 95% CI mô tả không chứa 0). Đối chiếu hai chuẩn: trên chuẩn chỉ tính nhãn spam (85 nhận định), ReviewGuard giữ nguyên Recall 75,29% trong khi lọc ngẫu nhiên tụt −10,12 pp (Oracle cùng I2 đạt 74,12%); trên chuẩn tính thêm khớp sản phẩm (91 nhận định), Precision lên 88,16% với Recall giảm nhẹ −1,10 pp. [Bước 2] Trong 33 lỗi báo cáo: 28 ca (84,8%) chỉ do I2, 3 ca phối hợp I2 và M4 (gồm 2 ca sót), và chỉ 2 ca do riêng M4 tại biên ngưỡng 2.",
    presenterReference:
      "• Hai chuẩn tham chiếu E08 (F06): (a) Chuẩn nhãn spam C* (85 nhận định): Không lọc P0 F1 77,58% (Prec 80,00%, Rec 75,29%), Lọc ngẫu nhiên P_rand F1 73,07% (Rec 65,18%, −10,12 pp), ReviewGuard P1 F1 79,50% (Prec 84,21%, Rec 75,29%), Oracle P* F1 80,25% (Prec 87,50%, Rec 74,12%); (b) Chuẩn khớp sản phẩm độc lập C*_rel (91 nhận định): P0 Prec 85,00% / Rec 74,73% / F1 79,53% → P1 Prec 88,16% / Rec 73,63% (−1,10 pp) / F1 80,24%.\n• Giao thức C4: mẫu nhỏ 30 SP chỉ báo ước lượng điểm & 95% CI bootstrap mô tả, không chạy p-value; Aggregate Precision (+4,21 pp, 30 SP) vs Paired Precision micro-pooled (+2,16 pp = 64/76 − 64/78 [0,00; +5,82] gộp trên 29 SP chung đều có nhận định, `endtoend.py:228-231, 244-248`).\n• Phân rã 33 lỗi E06 (F05 & F12): 28 chỉ do I2 (9 sai = 7 biên + 2 sai khía cạnh; 19 sót), 3 phối hợp I2+M4 (1 sai U10 + 2 sót `both`), 2 chỉ do M4 (2 sai U02/U09 tại biên m_min = 2; 0 sót riêng). Xem Phụ lục N & O; QA-19, QA-20, QA-21, QA-22, QA-31.",
    shortPathCue: "Bước 1 chốt −9,15 pp nhiễm spam và so với lọc ngẫu nhiên; Bước 2 đọc gọn 28 / 3 / 2 kèm ghi chú 2 ca sót phối hợp.",
    transitionCue: "Từ toàn bộ chuỗi bằng chứng đó, em xin tổng kết đóng góp chính, câu trả lời nghiên cứu và các giới hạn cần cải tiến.",
  },
  {
    id: "s16",
    badge: "16",
    tier: "core",
    variant: "main",
    phase: "academic",
    title: "Ba kết quả chính và Câu trả lời về ngữ cảnh sản phẩm",
    subtitle: "",
    stepTitles: [
      "Ba kết quả chính và Câu trả lời về ngữ cảnh sản phẩm",
      "Ba giới hạn trọng tâm và Hai ưu tiên cải tiến",
    ],
    stepSubtitles: ["", ""],
    stepFooters: [
      "",
      "",
    ],
    sectionLabel: "Kết luận",
    footerSource: "",
    section: "Đánh giá Đầu cuối & Kết luận",
    speaker: "Minh",
    durationSec: 45,
    stepLabels: ["Kết quả lõi & Câu trả lời RQ1", "Giới hạn & Hướng cải tiến"],
    objective: "Tổng hợp gọn ghẽ 3 kết quả định lượng (F22: tách rạch ròi Recall không đổi vs không lọc và cao hơn lọc ngẫu nhiên), câu trả lời RQ1, 3 giới hạn trung thực và 2 hướng cải tiến có căn cứ.",
    takeaway: "M4 vượt SVM cân bằng +5,15 pp, Temperature Scaling giảm 68,7% ECE-15, lọc spam giảm 9,15 pp bằng chứng nhiễm (giữ Recall 75,29% so với không lọc và hơn lọc ngẫu nhiên +10,12 pp trên chuẩn nhãn spam); chưa đủ bằng chứng ngữ cảnh giúp trên sản phẩm mới; ưu tiên số 1 là dữ liệu đa danh mục cho I2.",
    evidenceRef: "e04_guard_stats.json; rq1_cv.json; e08_endtoend_test.json; e06_error_analysis.json; Phụ lục P & Q",
    deliveryScript:
      "[Bước 1] Ba kết quả chính: M4 vượt SVM +5,15 pp; hiệu chỉnh giảm 68,7% ECE-15; lọc spam giảm 9,15 pp nhiễm spam, giữ Recall 75,29% và hơn lọc ngẫu nhiên +10,12 pp trên chuẩn spam. Về ngữ cảnh: bootstrap 2 seed Train Group CV chưa đủ chứng minh M5 tốt hơn (+0,30 pp, p = 0,673); độc lập đó, cổng 3 seed trước Test chốt M4. [Bước 2] Ba giới hạn là chuyển miền I2, mất dấu và câu ngắn, cùng M5 đóng băng do GPU 8 GiB; hai ưu tiên là dữ liệu đa danh mục cho I2, tăng cường không dấu và thử mở khóa M5.",
    presenterReference:
      "• F22 phân biệt Recall: trên chuẩn nhãn spam (85 nhận định), ReviewGuard giữ nguyên Recall 75,29% so với không lọc (75,29%) và cao hơn lọc ngẫu nhiên +10,12 pp (65,18%); trên chuẩn khớp sản phẩm độc lập (91 nhận định), Recall giảm nhẹ −1,10 pp (74,73% → 73,63%).\n• S16a tách rõ hai thống kê: (1) Suy luận RQ1 dùng bootstrap OOF gộp 2 seed {13, 2026} trên Train Group CV (+0,30 pp, 95% CI [−1,08; +1,71], p = 0,673); (2) Căn cứ chọn mô hình trước khi mở Test (D-116) là cổng thăng hạng 3 seed {13, 42, 2026} (Row +0,38; Group −0,93; SPAM-2 −3,31 pp) nên chốt M4 trước Test. KHÔNG nối trực tiếp 2-seed bootstrap bằng mũi tên sang quyết định chốt M4.\n• Tổng hợp 5 RQ cho Q&A: RQ1 (+0,30 pp, p = 0,673; D-116 chốt M4 trước Test), RQ2 (M4 +5,15 pp vs M2w, giữ L0), RQ3 (−68,7% ECE-15; mất dấu −32,31 pp; Live 2026 câu ≤ 5 từ), RQ4 (I2 84,11% → 65,78%; MatchGate display_only), RQ5 (−9,15 pp nhiễm spam; 28/33 lỗi thuộc I2).\n• Hồ sơ đóng băng, triển khai Azure release-3 (`0f54d7e49fa0`, R05) và danh mục trích dẫn học thuật nằm ở Phụ lục P, Phụ lục Q và QA-25.",
    shortPathCue: "Đọc gọn 3 con số lớn + hai ý RQ1/chọn M4 ở Bước 1, chốt 2 hướng cải tiến ở Bước 2 rồi sang Slide 17.",
    transitionCue: "Phần trình bày nghiên cứu kết thúc tại đây. Ngay sau đây, em xin chuyển sang phần trình diễn trực tiếp ứng dụng VietTrust.",
  },
  {
    id: "s17",
    badge: "17",
    tier: "core",
    variant: "transition",
    phase: "demo-transition",
    title: "Demo trực tiếp",
    subtitle: "Từ đánh giá đầu vào đến báo cáo có bằng chứng.",
    sectionLabel: "Trình diễn hệ thống",
    footerSource: "VietTrust / Chuyển tiếp trình diễn hệ thống",
    section: "Trình diễn & Phản biện",
    speaker: "Minh",
    durationSec: 10,
    stepLabels: ["Chuyển sang Demo"],
    objective: "Tạo nhịp chuyển tối giản, trang trọng từ phần thuyết trình học thuật sang phần Live Demo do Nguyễn Văn Minh phụ trách mà không lộ ghi chú vận hành.",
    takeaway: "Kết thúc phần trình bày học thuật và chuyển sang phần Live Demo trực tiếp do Nguyễn Văn Minh phụ trách linh hoạt theo thời lượng công bố.",
    evidenceRef: "SYSTEM_SPEC §3–§7; Phụ lục P; tab Live Demo trong Presenter Console",
    deliveryScript:
      "Phần trình bày học thuật kết thúc tại đây. Tiếp theo, em mở trực tiếp ứng dụng VietTrust để trình diễn luồng xử lý thực tế.",
    presenterReference:
      "• [MINH PHỤ TRÁCH TOÀN BỘ LIVE DEMO] Chọn lộ trình Demo phù hợp thời lượng giảng viên công bố (Nhanh 2–3 phút / Chuẩn tham chiếu 5 phút / Mở rộng 7 phút) trong Tab `Live Demo (Minh)` trên Presenter Console (`?mode=presenter`, phím `P`). Trên màn chiếu Audience mặc định, các phím `L`/`V`/`N` bị khóa; chỉ bật dự phòng 1 màn hình bằng `Alt+Shift+P` khi không có màn hình phụ.\n• Luồng chính: Azure `release-3` (`0f54d7e49fa0`); dự phòng cục bộ `OPEN-WEB-APP.cmd` (`127.0.0.1:8000`) hoặc bản ghi `/explore.html` (công khai rõ nếu dùng dự phòng).\n• Xong Live Demo, nhấn phím `→` sang Slide 18 (Xin cảm ơn & Q&A).",
    shortPathCue: "Chuyển thẳng sang cửa sổ trình duyệt Demo đã mở sẵn.",
    transitionCue: "[BẮT ĐẦU LIVE DEMO - NGUYỄN VĂN MINH] Xong Demo quay về nhấn → sang Slide 18 (Q&A).",
  },
  {
    id: "s18",
    badge: "18",
    tier: "core",
    variant: "close",
    phase: "post-demo-qa",
    title: "Xin cảm ơn!",
    subtitle: "Q&A",
    sectionLabel: "FIT-HCMUS / Nhập môn Học máy",
    footerSource: "VietTrust / Bảo vệ Đồ án Nhập môn Học máy",
    section: "Trình diễn & Phản biện",
    speaker: "Minh",
    durationSec: 0,
    stepLabels: ["Cảm ơn & Phản biện"],
    objective: "Slide kết thúc độc lập xuất hiện sau khi Minh hoàn tất phần trình bày và Live Demo, mở phiên hỏi đáp phản biện cùng hội đồng.",
    takeaway: "Cảm ơn hội đồng và sẵn sàng giải đáp phản biện cùng 17 Phụ lục kỹ thuật A–Q.",
    evidenceRef: "31 câu hỏi phản biện trên Presenter Console và 17 Phụ lục A–Q (phím O)",
    deliveryScript:
      "Em và Huy xin cảm ơn thầy đã theo dõi phần trình bày học thuật và trình diễn ứng dụng VietTrust. Nhóm rất mong nhận được câu hỏi phản biện và góp ý từ thầy.",
    presenterReference:
      "• Hiển thị slide này SAU KHI kết thúc phần trình bày và Live Demo.\n• Tìm nhanh 31 câu hỏi phản biện trên tab `31 Q&A` của Presenter Console (`?mode=presenter`) để đồng bộ nhảy thẳng tới Slide hoặc Phụ lục A–Q trên màn chiếu chính; nhấn `Backspace` (hoặc nút `← Về slide chính`) để quay về Slide 18.\n• Nếu trình chiếu trên 1 màn hình duy nhất, nhấn `Alt+Shift+P` để bật/tắt dự phòng cục bộ.",
    shortPathCue: "Mời hội đồng đặt câu hỏi ngay.",
    transitionCue: "Sẵn sàng Q&A; dùng Backspace quay lại sau mỗi lần mở Phụ lục A–Q.",
  },
];

export interface StaticSubmissionPage {
  readonly slideId: string;
  readonly step: number;
  readonly staticVariant?: "unified";
  readonly pageLabel: string;
}

/**
 * Complete static submission deck manifest (34 content-complete 16:9 pages):
 * - Unified static layouts for S01, S02, S12 (full pipeline), S14 (worked example), S17, S18.
 * - Multi-page static splits for every multi-state teaching slide so PDF/PPTX deliverables
 *   retain 100% of diagrams, 2D/3D architecture stages, charts, formulas, and explanations cleanly.
 */
export const STATIC_SUBMISSION_PAGES: readonly StaticSubmissionPage[] = [
  { slideId: "s01", step: 0, pageLabel: "01" },
  { slideId: "s02", step: 0, staticVariant: "unified", pageLabel: "02" },
  { slideId: "s03", step: 0, pageLabel: "03a" },
  { slideId: "s03", step: 1, pageLabel: "03b" },
  { slideId: "s04", step: 0, pageLabel: "04a" },
  { slideId: "s04", step: 1, pageLabel: "04b" },
  { slideId: "s05", step: 0, pageLabel: "05a" },
  { slideId: "s05", step: 1, pageLabel: "05b" },
  { slideId: "s05", step: 2, pageLabel: "05c" },
  { slideId: "s06", step: 0, pageLabel: "06a" },
  { slideId: "s06", step: 1, pageLabel: "06b" },
  { slideId: "s06", step: 2, pageLabel: "06c" },
  { slideId: "s07", step: 0, pageLabel: "07a" },
  { slideId: "s07", step: 1, pageLabel: "07b" },
  { slideId: "s07", step: 2, pageLabel: "07c" },
  { slideId: "s08", step: 0, pageLabel: "08a" },
  { slideId: "s08", step: 1, pageLabel: "08b" },
  { slideId: "s09", step: 0, pageLabel: "09a" },
  { slideId: "s09", step: 1, pageLabel: "09b" },
  { slideId: "s10", step: 0, pageLabel: "10a" },
  { slideId: "s10", step: 1, pageLabel: "10b" },
  { slideId: "s11", step: 0, pageLabel: "11a" },
  { slideId: "s11", step: 1, pageLabel: "11b" },
  { slideId: "s12", step: 2, staticVariant: "unified", pageLabel: "12" },
  { slideId: "s13", step: 0, pageLabel: "13a" },
  { slideId: "s13", step: 1, pageLabel: "13b" },
  { slideId: "s13", step: 2, pageLabel: "13c" },
  { slideId: "s14", step: 2, staticVariant: "unified", pageLabel: "14" },
  { slideId: "s15", step: 0, pageLabel: "15a" },
  { slideId: "s15", step: 1, pageLabel: "15b" },
  { slideId: "s16", step: 0, pageLabel: "16a" },
  { slideId: "s16", step: 1, pageLabel: "16b" },
  { slideId: "s17", step: 0, pageLabel: "17" },
  { slideId: "s18", step: 0, pageLabel: "18" },
];

export const CANONICAL_EXPORT_STEP: Readonly<Record<string, number>> = {
  s01: 0, s02: 0, s03: 0, s04: 0, s05: 0, s06: 0, s07: 0, s08: 0,
  s09: 0, s10: 0, s11: 0, s12: 2, s13: 0, s14: 2, s15: 0, s16: 0,
  s17: 0, s18: 0,
};

export interface AppendixMeta {
  readonly id: string;
  readonly code: string;
  readonly title: string;
  readonly subtitle: string;
  readonly group: "Data & NLP" | "Models & Training" | "Evaluation & Stats" | "Pipeline & System" | "References";
  readonly defendsQuestion: string;
  readonly evidenceRef: string;
}

export const APPENDICES: readonly AppendixMeta[] = [
  {
    id: "aA",
    code: "A",
    title: "Kiểm toán dữ liệu và rủi ro (Dataset Audit)",
    subtitle: "Chi tiết 5 bộ dữ liệu, 19.836 vs 19.870, chồng lấn 99,3% sản phẩm, 10.093 câu UIT-ViSFD và D-119/D-120",
    group: "Data & NLP",
    defendsQuestion: "Vì sao không trộn UIT-ViSFD, vì sao bỏ cột clean_*, và 99,3% overlap ảnh hưởng gì?",
    evidenceRef: "DATA_SPEC §2–§7, §13–§16; DATA_FACTS.json; D-119, D-120",
  },
  {
    id: "aB",
    code: "B",
    title: "Tiền xử lý tiếng Việt và tách từ (project_light_v2)",
    subtitle: "Chuỗi 5 bước tất định, giải mã HTML một lượt, lý do giữ stopword và tách từ cho PhoBERT",
    group: "Data & NLP",
    defendsQuestion: "Vì sao không xóa stopword, không lowercase, và xử lý khác nhau giữa 3 backbone ra sao?",
    evidenceRef: "DATA_SPEC §9; src/reviewtrust/text/normalize.py",
  },
  {
    id: "aC",
    code: "C",
    title: "TF-IDF và mô hình cổ điển (M0–M3, M1c)",
    subtitle: "So sánh kiểm định chéo theo dòng, theo nhóm sản phẩm và tập kiểm tra cho toàn bộ nhánh cổ điển",
    group: "Models & Training",
    defendsQuestion: "Nhánh cổ điển được tinh chỉnh công bằng thế nào trước khi so với M4?",
    evidenceRef: "ML_SPEC §4; classical_cv.json; e03_guard_test.json",
  },
  {
    id: "aD",
    code: "D",
    title: "So sánh 3 xương sống Transformer (PhoBERT, ViSoBERT, BamiBERT)",
    subtitle: "Kết quả đầy đủ 39 lượt sàng lọc trên cv3_row, quy tắc biên 0,50 pp và lý do không dùng LLM",
    group: "Models & Training",
    defendsQuestion: "Vì sao PhoBERT thắng ViSoBERT dù bài báo ViSoBERT công bố 79,06? Vì sao không dùng LLM?",
    evidenceRef: "ML_SPEC §3, §6.0, §7.3; backbone_screen.json",
  },
  {
    id: "aE",
    code: "E",
    title: "Phân tích sâu kiến trúc M4 và giải thích theo từ (Occlusion)",
    subtitle: "Masked mean pooling, chính sách cắt độ dài L=254 theo đơn vị từ và cơ chế word_mask_occlusion_v1",
    group: "Models & Training",
    defendsQuestion: "Masked mean pooling khác CLS/pooler_output của tác giả (R1) thế nào? Occlusion có phải nhân quả?",
    evidenceRef: "ML_SPEC §6.1, §14; src/reviewtrust/models/neural.py",
  },
  {
    id: "aF",
    code: "F",
    title: "Phân tích sâu M5 ContextTrust và bộ tính cửa sổ tương tác",
    subtitle: "Cache 1.637 mô tả (3.402 cửa sổ), công thức chỉ số cửa sổ, attention và 3 đối chứng ngữ cảnh",
    group: "Models & Training",
    defendsQuestion: "Cửa sổ mô tả chọn thế nào khi J > 4? Nhánh nào trong M5 gây nhiễu trên Tiki?",
    evidenceRef: "ML_SPEC §6.2–§6.3; description_cache.json; context_probe.json",
  },
  {
    id: "aG",
    code: "G",
    title: "Huấn luyện, hàm mất mát (L0–L2) và đường cong học tập",
    subtitle: "AdamW, 10% warmup, early stopping 10% nội bộ, final_epochs = 2 và đường cong loss thực đo từ fold",
    group: "Models & Training",
    defendsQuestion: "Có bị overfitting không? Vì sao L1 (balanced weights) và L2 (logit adjustment) không thắng L0?",
    evidenceRef: "ML_SPEC §7.1–§7.3; loss_study.json; learning_curves.json",
  },
  {
    id: "aH",
    code: "H",
    title: "Độ đo đánh giá và phòng thí nghiệm Macro-F1 tương tác",
    subtitle: "Vì sao chọn Macro-F1 làm thước đo chính, công thức chuẩn đối chiếu bài báo gốc và tính thử từ ma trận",
    group: "Evaluation & Stats",
    defendsQuestion: "Vì sao Accuracy 73,45% ở M0 không đủ? Công thức Macro-F1 trong code tác giả khác phương trình bài báo thế nào?",
    evidenceRef: "ML_SPEC §1.1–§1.3; e03_guard_test.json",
  },
  {
    id: "aI",
    code: "I",
    title: "Chia theo dòng (Row CV) vs Chia theo nhóm sản phẩm (Group CV)",
    subtitle: "Thành phần liên thông D-23 (1.684 SP thành 1.637 nhóm), tách biệt 2-seed bootstrap và 3-seed promotion",
    group: "Evaluation & Stats",
    defendsQuestion: "Gom nhóm theo sản phẩm thôi có đủ không? Promotion 3 seed khác pooled bootstrap 2 seed ra sao?",
    evidenceRef: "ML_SPEC §5, §7.4–§7.6; m4_group_cv.json; rq1_cv.json",
  },
  {
    id: "aJ",
    code: "J",
    title: "Bootstrap cụm sản phẩm và kiểm định thống kê",
    subtitle: "Lấy mẫu lại theo cụm sản phẩm (B = 2.000, seed 2026), công thức p-value khớp bootstrap.py, Holm và Wilson CI",
    group: "Evaluation & Stats",
    defendsQuestion: "Vì sao không dùng paired t-test trên CV? Vì sao C2 có CI sát 0 nhưng p_holm = 0,0500 không có ý nghĩa?",
    evidenceRef: "ML_SPEC §12.1; src/reviewtrust/evaluation/bootstrap.py; e04_guard_stats.json",
  },
  {
    id: "aK",
    code: "K",
    title: "Hiệu chỉnh xác suất tương tác (Temperature Scaling Lab)",
    subtitle: "Thử kéo nhiệt độ T trực tiếp trên logit minh họa, kiểm chứng bất biến argmax và so sánh Dev (in-sample) vs Test",
    group: "Evaluation & Stats",
    defendsQuestion: "Temperature scaling sửa được gì và không sửa được gì? Vì sao vẫn đổi trạng thái MIXED_EVIDENCE?",
    evidenceRef: "ML_SPEC §8; calibration.json; e03_guard_test.json",
  },
  {
    id: "aL",
    code: "L",
    title: "ReviewInsight đa nhãn (Sigmoid/BCE) và dịch chuyển 10 khía cạnh",
    subtitle: "So sánh IB, I0, I1, I2 trên 2 miền, phân rã Precision (−8,35 pp từ số gốc) vs Recall (−24,97 pp) và bảng 10 khía cạnh",
    group: "Pipeline & System",
    defendsQuestion: "ReviewInsight khác ReviewGuard ở formulation nào? Vì sao Recall I2 giảm từ 81,62% xuống 56,65%?",
    evidenceRef: "ML_SPEC §16; e07_insight_test.json; e06_error_analysis.json",
  },
  {
    id: "aM",
    code: "M",
    title: "Quy tắc định tuyến, MatchGate và Tổng hợp (m_min = 2)",
    subtitle: "Chuỗi ưu tiên 4 bước của relevance_v1, cổng Dev N19 (display_only, D-114), Test E09 và counterfactual P1+R",
    group: "Pipeline & System",
    defendsQuestion: "Vì sao MatchGate không chạy active mode? Khác nhau giữa display_only và counterfactual P1+R là gì?",
    evidenceRef: "PROJECT_SPEC §6.2–§6.3; ML_SPEC §17.7; D-114; e09_matchgate_test.json",
  },
  {
    id: "aN",
    code: "N",
    title: "Đánh giá đầu cuối: Bốn chiến lược và hai chuẩn",
    subtitle: "Đầy đủ cả chuẩn C* spam (85 nhận định) lẫn C*_rel match (91 nhận định) và tách Aggregate Δ vs Paired Δ",
    group: "Pipeline & System",
    defendsQuestion: "Kết quả thay đổi thế nào giữa chuẩn C* spam và C*_rel match? Vì sao Oracle P* không phải trần tuyệt đối?",
    evidenceRef: "ML_SPEC §17.1–§17.4; e08_endtoend_test.json",
  },
  {
    id: "aO",
    code: "O",
    title: "Phân tích lỗi chi tiết (E06) và độ vững nhiễu (E05)",
    subtitle: "Bảng đủ 4 phép nhiễu × 4 mô hình, phân rã 33 lỗi đầu cuối (28/3/2), lát cắt sàn Tiki/Shopee và Live 2026",
    group: "Evaluation & Stats",
    defendsQuestion: "Nguồn lỗi đầu cuối chia thế nào? Tại sao Live 2026 giảm mạnh ở câu ≤ 5 từ và M5 giảm trên Tiki?",
    evidenceRef: "e06_error_analysis.json; e03_guard_test.json",
  },
  {
    id: "aP",
    code: "P",
    title: "Hệ thống, bảo mật và vận hành trên Azure (release-3)",
    subtitle: "Chuỗi xác minh SHA-256 bundle, bảo mật container, CSP chặt, quyền riêng tư và kiểm tải R05 (103/124 + 21 HTTP 429)",
    group: "Pipeline & System",
    defendsQuestion: "Hệ thống thực tế khác mô hình nghiên cứu ở đâu? Bằng chứng kiểm tải R05 chứng minh được gì và chưa chứng minh gì?",
    evidenceRef: "SYSTEM_SPEC §2, §6–§7; Dockerfile; release3_azure_acceptance.json; release3_r05_load_test.json",
  },
  {
    id: "aQ",
    code: "Q",
    title: "Tài liệu tham khảo học thuật (References)",
    subtitle: "Danh mục trích dẫn chính thức cho bộ dữ liệu, mô hình ngôn ngữ, phương pháp huấn luyện và kiểm định thống kê",
    group: "References",
    defendsQuestion: "Nguồn học thuật của các bộ dữ liệu, mô hình pretrained và phương pháp thống kê sử dụng trong đồ án là gì?",
    evidenceRef: "docs/reports/model_report/references.bib",
  },
];
