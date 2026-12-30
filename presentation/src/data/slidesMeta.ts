export interface SlideMeta {
  readonly id: string;
  readonly badge: string;
  readonly variant: "main" | "example" | "appendix";
  readonly title: string;
  readonly subtitle: string;
  readonly eyebrow: string;
  readonly section: string;
  readonly speaker: "Huy" | "Minh";
  readonly durationSec: number;
  readonly stepLabels: readonly string[];
  readonly objective: string;
  readonly takeaway: string;
  readonly evidenceRef: string;
  /** Layer A: Concise spoken delivery script with reveal cues (target ~1,750-1,900 whitespace units total). */
  readonly deliveryScript: string;
  /** Layer B: Technical reference (formulas, exact denominators, caveats, Q&A & Appendix links). */
  readonly presenterReference: string;
  /** What to trim if running > 30s behind without dropping scientific qualifications. */
  readonly shortPathCue: string;
  /** Brief verbal bridge to the next slide, speaker handoff, or Live Demo. */
  readonly transitionCue: string;
}

export const PRESENTATION_TIMING = {
  totalBudgetSec: 15 * 60, // 15m00s official academic presentation slot
  plannedSlidesSec: 830, // 13m50s planned delivery (Huy 385s + Minh 445s)
  reserveSec: 70, // 1m10s buffer for transitions, pacing, and emphasis
  liveDemoSec: 5 * 60, // 5m00s Live Demo owned entirely by Minh
  handoffAfterSlideId: "s08",
  speakers: {
    Huy: {
      fullName: "Thái Quang Huy",
      studentId: "24127177",
      slidesRange: "S01–S08",
      plannedSec: 385,
      focus: "Bài toán, Câu hỏi nghiên cứu, Hệ thống, Kiểm toán dữ liệu, Giao thức, Huấn luyện và Kiến trúc M4/M5",
    },
    Minh: {
      fullName: "Nguyễn Văn Minh",
      studentId: "24127205",
      slidesRange: "S09–S16 + Live Demo 5 phút",
      plannedSec: 445,
      focus: "Minh họa hiệu chỉnh/định tuyến, Kết quả ReviewGuard, RQ1 Ngữ cảnh, Độ tin cậy/Live 2026, ReviewInsight/MatchGate, Tác động đầu cuối, Kết luận và Demo trực tiếp",
    },
  },
} as const;

export const MAIN_SLIDES: readonly SlideMeta[] = [
  {
    id: "s01",
    badge: "01",
    variant: "main",
    title: "VietTrust",
    subtitle: "Lọc nhiễu và tổng hợp đánh giá sản phẩm tiếng Việt có bằng chứng",
    eyebrow: "ĐỒ ÁN CUỐI KỲ NHẬP MÔN HỌC MÁY (FIT-HCMUS)",
    section: "Đặt vấn đề & Thiết kế",
    speaker: "Huy",
    durationSec: 30,
    stepLabels: ["Tổng quan"],
    objective: "Giới thiệu bài toán, trọng tâm nghiên cứu Học máy và hai thành viên thuyết trình trong 30 giây đầu.",
    takeaway: "VietTrust lọc đánh giá nhiễu, tách đánh giá dịch vụ và tổng hợp nhận định gắn trích dẫn gốc; trọng tâm ML là kiểm chứng vai trò ngữ cảnh sản phẩm.",
    evidenceRef: "PROJECT_SPEC §0–§1; docs/proposal/README.md",
    deliveryScript:
      "Chào thầy. Em là Thái Quang Huy, cùng Nguyễn Văn Minh trình bày VietTrust: lọc đánh giá nhiễu và tổng hợp báo cáo sản phẩm tiếng Việt có bằng chứng. Trọng tâm Học máy là phân loại 4 lớp spam và kiểm chứng vai trò ngữ cảnh trên sản phẩm mới. Em trình bày 8 slide đầu; Minh phụ trách 8 slide sau và 5 phút Demo.",
    presenterReference:
      "• Đội ngũ: Thái Quang Huy (24127177, SV1: dữ liệu nền, ReviewGuard ML & G4) và Nguyễn Văn Minh (24127205, SV2: ReviewInsight, quy tắc, Web/API & Azure).\n• GVHD: TS. Bùi Tiến Lên, Khoa CNTT, ĐH KHTN – ĐHQG-HCM, Lớp 24KHMT2.\n• Không chấm điểm tin cậy số và không dùng LLM sinh tóm tắt tự do (D-07, D-17, D-20).",
    shortPathCue: "Bỏ câu giới thiệu phân chia slide nếu hội đồng đã nắm; đi thẳng vào trọng tâm ML.",
    transitionCue: "Trước hết, vì sao điểm sao và danh sách bình luận trên sàn TMĐT Việt Nam dễ gây hiểu lầm?",
  },
  {
    id: "s02",
    badge: "02",
    variant: "main",
    title: "Vì sao điểm sao đánh lừa người mua?",
    subtitle: "Một trang sản phẩm trộn nhận xét về sản phẩm, lời khen giao hàng, quảng cáo chép mô tả và rác",
    eyebrow: "BÀI TOÁN THỰC TIỄN",
    section: "Đặt vấn đề & Thiết kế",
    speaker: "Huy",
    durationSec: 35,
    stepLabels: ["Bốn dạng đánh giá", "Phạm vi khoa học"],
    objective: "Phân biệt 4 lớp theo đúng quy ước gán nhãn với mẫu số rạch ròi và chốt ranh giới khoa học.",
    takeaway: "Trên 19.836 đánh giá ViSpamReviews, 26,4% (5.236 dòng) không nói về chất lượng sản phẩm; lọc trước khi tổng hợp là bước bắt buộc.",
    evidenceRef: "DATA_SPEC §4–§5.1; DATA_FACTS.json; PROJECT_SPEC §1, §5",
    deliveryScript:
      "[Bước 1] Trên 14.284 đánh giá Train, 93,3% chấm 5 sao. Nhưng trên đủ 19.836 mẫu ViSpamReviews, 26,4% là ba nhóm nhiễu: quảng cáo chép mô tả SPAM-1, chỉ khen shop SPAM-2, và rác nhận xu SPAM-3. NO-SPAM chỉ là quy ước nhận xét sản phẩm, không xác minh chân thực tuyệt đối. [Bước 2] Do đó VietTrust chỉ tổng hợp kèm trích dẫn gốc, không chấm điểm tin cậy và không kết tội gian lận.",
    presenterReference:
      "• Mẫu số rạch ròi (F01): 26,4% = 5.236/19.836 trên P_bench; 93,3% 5 sao = 13.322/14.284 trên Train; tỷ lệ lệch lớp 49,8 : 1 = 10.507/211 trên Train (P_bench là 51,8 : 1 = 14.600/282).\n• Nhiễm spam 13,74% thuộc E08 trên 30 sản phẩm Test, trình bày ở Slide 15.\n• Điểm tham chiếu đồng thuận ViSpamReviews: κ 4 lớp = 0,68, nhị phân = 0,72 (D-36, QA-23).",
    shortPathCue: "Ở Bước 2 chốt gọn hai ranh giới: không chấm điểm tin cậy và không kết tội gian lận.",
    transitionCue: "Từ bài toán và ranh giới này, nhóm đặt ra 5 câu hỏi nghiên cứu định lượng.",
  },
  {
    id: "s03",
    badge: "03",
    variant: "main",
    title: "Năm câu hỏi nghiên cứu định hướng",
    subtitle: "RQ1 về vai trò ngữ cảnh sản phẩm là trục học thuật trung tâm, được hỗ trợ bởi RQ2–RQ5",
    eyebrow: "CÂU HỎI NGHIÊN CỨU",
    section: "Đặt vấn đề & Thiết kế",
    speaker: "Huy",
    durationSec: 40,
    stepLabels: ["Trục RQ1 & 4 nhánh hỗ trợ", "Khung đánh giá ba tầng"],
    objective: "Đặt RQ1 làm câu hỏi trung tâm và liên kết 4 câu hỏi hỗ trợ với khung đánh giá 3 tầng.",
    takeaway: "RQ1 kiểm chứng ngữ cảnh sản phẩm trên sản phẩm chưa thấy; kết quả âm tính được kiểm soát chặt vẫn mang giá trị khoa học ngang kết quả dương tính.",
    evidenceRef: "PROJECT_SPEC §4–§5",
    deliveryScript:
      "[Bước 1] Trục học thuật trung tâm của nghiên cứu là RQ1: bổ sung mô tả và danh mục sản phẩm ở M5 có giúp lọc spam tốt hơn mô hình chỉ đọc đánh giá M4 trên sản phẩm chưa thấy hay không? Bốn câu hỏi RQ2 đến RQ5 lần lượt kiểm chứng mô hình và hàm mất mát, hiệu chỉnh và độ vững nhiễu, chuyển miền khía cạnh, và tác động đầu cuối. [Bước 2] Toàn bộ được kiểm chứng qua ba tầng độc lập; kết quả âm tính có kiểm soát vẫn là đóng góp khoa học.",
    presenterReference:
      "• RQ1 trung tâm: M4 (chỉ đọc đánh giá) vs M5 (ContextTrust: review + mô tả đóng băng cache + danh mục + copy 5-gram).\n• Ba tầng: Tầng 1 ReviewGuard (3.963 Test + 1.637 nhóm SP Train), Tầng 2 ReviewInsight (2.225 UIT + 214 Eval Primary), Tầng 3 Đầu cuối (30 SP + 302 cặp Swap).\n• Bản đồ slide: RQ1 → S11, RQ2 → S07 & S10, RQ3 → S12, RQ4 → S13, RQ5 → S15.",
    shortPathCue: "Ở Bước 2 chỉ nêu 3 tầng đánh giá: lọc từng câu → trích khía cạnh → báo cáo cuối.",
    transitionCue: "Để hiện thực hóa khung nghiên cứu này, nhóm thiết kế quy trình xử lý 6 khâu sau.",
  },
  {
    id: "s04",
    badge: "04",
    variant: "main",
    title: "Kiến trúc quy trình xử lý có bằng chứng",
    subtitle: "Tách bạch lọc spam, trích khía cạnh, kiểm tra khớp sản phẩm và tổng hợp có ngưỡng",
    eyebrow: "TỔNG QUAN HỆ THỐNG",
    section: "Đặt vấn đề & Thiết kế",
    speaker: "Huy",
    durationSec: 45,
    stepLabels: ["Lọc spam & định tuyến", "Khía cạnh & khớp SP", "Tổng hợp báo cáo"],
    objective: "Trình bày chính xác từng nhánh rẽ thực thi, phân biệt MatchGate display_only với lọc chủ động.",
    takeaway: "Không xóa ngầm đánh giá: khen giao hàng tách sang Dịch vụ, ca biên vào Chưa rõ ràng, MatchGate chỉ gắn cờ tham khảo và chỉ lập nhận định khi ≥ 2 đánh giá đồng thuận.",
    evidenceRef: "PROJECT_SPEC §6.1–§6.3; SYSTEM_SPEC §1; src/reviewtrust/aggregation/",
    deliveryScript:
      "[Bước 1] Mọi đánh giá hợp lệ đi qua ReviewGuard để xuất đúng một phân phối xác suất 4 lớp đã hiệu chỉnh, sau đó Router tất định tách thành 4 nhánh mà không xóa ngầm: Sản phẩm, Dịch vụ, Cần thận trọng và Chưa rõ ràng. [Bước 2] Mô hình đa nhãn ReviewInsight chỉ chạy trên nhánh Sản phẩm và Dịch vụ để trích khía cạnh kèm câu trích dẫn gốc. MatchGate chỉ chạy trên Sản phẩm ở chế độ display_only: gắn cờ cảnh báo, không xóa câu hay đổi nhãn spam. [Bước 3] Bộ tổng hợp chỉ lập nhận định khi có ít nhất 2 đánh giá đồng thuận.",
    presenterReference:
      "• Khớp mã nguồn `routing.py` & `aggregate.py`: `product` nạp mọi khía cạnh; `service` (SPAM-2) chỉ nạp `SER&ACC`; `flagged` và `uncertain` bỏ qua I2 và MatchGate.\n• MatchGate `display_only` không chuyển `product` sang `context_mismatch` (khác chế độ counterfactual `active` trong stress test E09).\n• Ngưỡng `m_min = 2`, tối đa 3 trích dẫn, cảnh báo `LOW_SUPPORT` khi support < 5, chỉ hiện % khi support ≥ 10.",
    shortPathCue: "Không bấm thử các nút nhánh nếu đang chậm nhịp; giải thích thẳng trên sơ đồ đầy đủ Bước 3.",
    transitionCue: "Trước khi huấn luyện mô hình, nhóm tiến hành kiểm toán toàn diện dữ liệu đầu vào.",
  },
  {
    id: "s05",
    badge: "05",
    variant: "main",
    title: "Dữ liệu thực nghiệm và kiểm toán rủi ro",
    subtitle: "Năm bộ dữ liệu tách vai trò, độ lệch lớp 49,8 : 1 trên Train và ba phát hiện định hình giao thức",
    eyebrow: "DỮ LIỆU VÀ KIỂM TOÁN",
    section: "Dữ liệu & Huấn luyện",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Năm tập & lệch lớp", "Chồng lấn, rò rỉ & tiền xử lý"],
    objective: "Làm rõ mất cân bằng lớp trên Train, phân biệt held-out Test với sản phẩm chưa thấy, công khai D-119/D-120, tách rò rỉ khỏi tiền xử lý.",
    takeaway: "99,3% dòng Test (3.935/3.963) thuộc sản phẩm đã thấy trong Train, nên đánh giá tổng quát hóa trên sản phẩm mới bắt buộc dùng Group CV trên Train.",
    evidenceRef: "DATA_SPEC §5–§7, §13–§16; DATA_FACTS.json; D-119, D-120",
    deliveryScript:
      "[Bước 1] Nhóm dùng hai tập công khai ViSpamReviews, UIT-ViSD4SA và ba tập tự gán nhãn (Dev A04 gán mù hai người; Test A05/A06 công khai có lượt rà nháp AI và thống nhất theo D-119, D-120). Trên Train 14.284 dòng, lệch lớp đạt 49,8 : 1 (SPAM-1 chỉ 1,48%), còn Dev chỉ có 17 mẫu SPAM-1. [Bước 2] Kiểm toán tách rõ ba rủi ro: 99,3% dòng Test trùng sản phẩm Train nên phải lập Group CV theo 1.637 nhóm sản phẩm; loại UIT-ViSFD do trùng 10.093 câu gây rò rỉ; và bỏ cột xóa từ dừng làm rỗng 34 câu.",
    presenterReference:
      "• Phân biệt 3 phát hiện (F04 & §6.2): (1) Chồng lấn sản phẩm Test–Train 3.935/3.963 (99,29%, 1.460/1.484 SP) là đặc tính cấu trúc split, không tự chứng minh leakage/memorization; (2) UIT-ViSFD trùng 10.093/11.122 câu (chỉ 5.398 cùng split) là rủi ro rò rỉ Test trực tiếp; (3) 34 dòng rỗng là lỗi tiền xử lý stopword (19.870 → 19.836).\n• Quy trình gán nhãn minh bạch (D-119, D-120): A04 (10 SP Dev, 84 review) gán mù 2 người; A05/A06 (30 SP Test, Swap, Live, Anchor) SV1 gán độc lập, SV2 rà nháp AI local, 570 bất đồng thống nhất từ đề xuất AI đã hai thành viên duyệt.\n• D-23: 1.684 SP Train → 1.637 nhóm (25 cụm chung mô tả). Xem Phụ lục A & B; QA-01, QA-02.",
    shortPathCue: "Ở Bước 1 lướt nhanh bảng 5 tập, dành thời gian cho 49,8 : 1 và ba phát hiện ở Bước 2.",
    transitionCue: "Từ độ lệch lớp và chồng lấn sản phẩm này, nhóm thiết kế thước đo và giao thức thực nghiệm như sau.",
  },
  {
    id: "s06",
    badge: "06",
    variant: "main",
    title: "Thước đo đánh giá và giao thức thực nghiệm",
    subtitle: "Macro-F1 xử lý lệch lớp và giao thức khóa thiết kế đúng phạm vi từng thành phần",
    eyebrow: "THƯỚC ĐO VÀ GIAO THỨC",
    section: "Dữ liệu & Huấn luyện",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Bẫy Accuracy & Macro-F1", "Phạm vi dữ liệu & Thống kê"],
    objective: "Chứng minh Macro-F1 là bắt buộc và mô tả chính xác phạm vi dùng Dev/Test cùng phương pháp thống kê cho từng nhánh.",
    takeaway: "Baseline dự đoán lớp đa số (M0) đạt 73,45% Accuracy (2.911/3.963) nhưng chỉ 21,17% Macro-F1; mỗi thành phần tuân thủ phạm vi Dev/Test riêng và khóa trước Test.",
    evidenceRef: "ML_SPEC §1–§2, §5, §8–§12; e03_guard_test.json; e04_guard_stats.json",
    deliveryScript:
      "[Bước 1] Trên 3.963 mẫu Test, baseline đa số M0 đạt 73,45% Accuracy dù bỏ sót mọi spam, nhưng Macro-F1 chỉ 21,17%. Do đó nhóm dùng Macro-F1 cho ReviewGuard, Pair Micro-F1 cho ReviewInsight, và nhiễm spam kèm Claim F1 cho báo cáo cuối. [Bước 2] Với M4 và M5, mọi lựa chọn khóa trên Train trước design-freeze; Dev mở một lần chỉ để hiệu chỉnh nhiệt độ T, Test chấm đúng một lần. Các nhánh R1, ReviewInsight và MatchGate có phạm vi Dev riêng biệt. Holm-Bonferroni chỉ áp dụng cho C1–C2; Wilson CI cho recall lớp; C4 chỉ báo khoảng tin cậy mô tả.",
    presenterReference:
      "• Tập Test (n = 3.963): NO-SPAM 2.911 (73,45%), SPAM-1 54 (1,36%), SPAM-2 309 (7,80%), SPAM-3 689 (17,39%). M0 Test: Acc 73,45%, Weighted-F1 62,21%, Macro-F1 21,17%.\n• Phạm vi Dev tách bạch (F02): M4/M5 chỉ calibration sau design-freeze (T_M4 = 1,212031, T_M5 = 1,342032); R1 ngoại lệ tái lập; ReviewInsight dùng UIT Dev (1.112) + Eval Dev (10 SP, N15); MatchGate dùng 5 SP Eval Dev (N19, D-114).\n• Thống kê (F02): Cluster Bootstrap B = 2.000 (seed 2026) + Holm chỉ cho {C1, C2} (α = 0,05); Wilson CI cho recall từng lớp; UIT-ViSD4SA dùng review-level bootstrap; C4 không chạy p-value. Xem Phụ lục H & J; QA-03, QA-08, QA-29.",
    shortPathCue: "Ở Bước 2 chốt 3 ý: M4/M5 khóa trước Dev/Test, các nhánh phụ có phạm vi Dev riêng, và Holm chỉ áp cho C1–C2.",
    transitionCue: "Áp dụng giao thức trên Train CV này, nhóm sàng lọc mô hình và theo dõi quá trình học ra sao?",
  },
  {
    id: "s07",
    badge: "07",
    variant: "main",
    title: "Phát triển mô hình, quá trình học và hàm mất mát",
    subtitle: "Sàng lọc 39 lượt trên cv3_row, đường cong học tập (final_epochs = 2) và thí nghiệm mất cân bằng lớp",
    eyebrow: "PHÁT TRIỂN MÔ HÌNH (TRAIN CV)",
    section: "Dữ liệu & Huấn luyện",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Sàng lọc & Đường cong học", "Hàm mất mát lệch lớp"],
    objective: "Trình bày sàng lọc mô hình đúng giao thức CV, trực quan hóa quá trình học/overfitting từ learning_curves.json và lý do giữ Cross-Entropy L0.",
    takeaway: "Trên cùng cv3_row (seed 42), PhoBERT-base dẫn đầu 74,84% và chạm đáy validation NLL ở epoch 2 trước khi overfit; Cross-Entropy chuẩn L0 được giữ nguyên.",
    evidenceRef: "ML_SPEC §7.1–§7.3; backbone_screen.json; learning_curves.json; loss_study.json; classical_cv.json",
    deliveryScript:
      "[Bước 1] Trên tập huấn luyện, nhóm tách bạch giao thức cv3_row và cv5_row, đồng thời lưu ý điểm CV phát triển có selection bias nhẹ vì dùng để chọn cấu hình. Qua 39 lượt sàng lọc trên cv3_row, PhoBERT-base tách từ RDRSegmenter dẫn đầu 74,84%, vượt BamiBERT, SVM cân bằng M2w và ViSoBERT. Đường cong học tập bên phải (AdamW, lr = 2e-5) cho thấy validation NLL trên 10% tập dừng nội bộ chạm đáy ở epoch 2 rồi tăng sang epoch 3–4; nhóm khóa final_epochs = 2 để chặn overfitting. [Bước 2] Trọng số cân bằng L1 (−0,82 pp) và hiệu chỉnh logit L2 (−1,10 pp) đều làm giảm Precision và tăng NLL, không đạt ngưỡng đổi +1,10 pp nên nhóm giữ Cross-Entropy chuẩn L0.",
    presenterReference:
      "• `learning_curves.json` (`M4_cv3_row`, TB 9 lượt 3 fold × 3 seed): Ep 1 (train 0,5567 / stop_nll 0,3658) → Ep 2 (0,3064 / 0,3275, đáy) → Ep 3 (0,2237 / 0,3448) → Ep 4 (0,1635 / 0,3941); chỉ 2/9 lượt chạy tới Ep 5 trước early stop nên biểu đồ giữ Ep 1–4 đủ 9 lượt tránh survivorship bias. Trung vị `best_epoch = 2` cho cả M4 và M5.\n• M3 (`handcrafted.py`) chỉ dùng 12 đặc trưng phong cách văn bản (độ dài, emoji, dấu câu, lặp ký tự, số/URL/SĐT), KHÔNG chứa `copy_containment`.\n• Quy tắc D-103: đổi L0 cần thắng > max(0,50 pp, SD_L0 = 1,10 pp). Xem Phụ lục C, D, G; QA-09, QA-12, QA-27.",
    shortPathCue: "Ở Bước 1 đọc nhanh top 3 mô hình và chỉ đường cong đáy epoch 2; chuyển ngay sang Bước 2.",
    transitionCue: "Sau khi chốt PhoBERT-base và cấu hình huấn luyện, nhóm thiết kế kiến trúc M4 và M5 cụ thể thế nào?",
  },
  {
    id: "s08",
    badge: "08",
    variant: "main",
    title: "Kiến trúc mạng nơ-ron M4 và M5",
    subtitle: "So sánh cơ chế biểu diễn của M4 (chỉ đọc đánh giá) với M5 (hợp nhất ngữ cảnh sản phẩm)",
    eyebrow: "KIẾN TRÚC MÔ HÌNH",
    section: "Dữ liệu & Huấn luyện",
    speaker: "Huy",
    durationSec: 70,
    stepLabels: ["Chỉ đọc đánh giá (M4)", "Hợp nhất ngữ cảnh (M5)"],
    objective: "Giải thích rõ kiến trúc đúng mã nguồn neural.py, sự khác biệt cơ chế giữa M4 và M5, và thực hiện chuyển giao duy nhất sang Minh.",
    takeaway: "M4 (135,20M tham số) dùng Masked Mean Pooling; M5 (135,67M huấn luyện) thêm cache mô tả đóng băng, attention và hợp nhất 1.057d.",
    evidenceRef: "ML_SPEC §6.1–§6.3; src/reviewtrust/models/neural.py; description_cache.json",
    deliveryScript:
      "[Bước 1] M4 chỉ đọc đánh giá: câu tách từ (≤ 256 token, cắt nguyên đơn vị từ) qua 12 tầng PhoBERT-base, dùng Masked Mean Pooling trung bình riêng token nội dung rồi chiếu 768 sang 256 ra 4 logit hiệu chỉnh nhiệt độ T. [Bước 2] Để kiểm chứng RQ1, M5 khởi tạo mới nhánh đánh giá từ pretrained. Nhánh mô tả đóng băng bộ mã hóa PhoBERT để cache 1.637 mô tả thành 3.402 cửa sổ cho vừa GPU 8 GiB, rồi qua tầng chiếu có huấn luyện. Chú ý scaled dot-product chọn cửa sổ liên quan nhất, ghép 6 khối tương tác cùng danh mục và tỷ lệ chép 5-gram thành vector 1.057 chiều. Liệu kiến trúc phức tạp hơn này có thắng không, em mời Minh trình bày tiếp.",
    presenterReference:
      "• Khớp tuyệt đối `src/reviewtrust/models/neural.py`: M4 `135.196.676` tham số (`Linear(768,256)→LN→GELU→Dropout(0.2)→Linear(256,4)`); M5 `135.665.828` tham số huấn luyện (`+469.152`), đầu hợp nhất `Linear(1057,256)→LN→GELU→Dropout(0.3)→Linear(256,4)`.\n• Attention M5: `scores = einsum('bd,bkd->bk', r, W) / 16.0` (√256 = 16), che padding `−∞`.\n• Đây là điểm chuyển giao duy nhất từ Huy sang Minh trong toàn bài 15 phút. Xem Phụ lục E & F; QA-10, QA-11.",
    shortPathCue: "Ở Bước 2 chỉ nêu 3 thành phần thêm mới của M5 (cache mô tả đóng băng, attention, ghép 6 khối 1.057d) rồi chuyển ngay sang Minh.",
    transitionCue: "[CHUYỂN GIAO HUY → MINH] Bạn Minh tiếp nối từ Slide 09 đến Slide 16 và toàn bộ 5 phút Live Demo.",
  },
  {
    id: "s09",
    badge: "09",
    variant: "example",
    title: "Minh họa cơ chế: Hiệu chỉnh nhiệt độ và định tuyến",
    subtitle: "Mô phỏng toán học minh họa cách chia logit cho T bảo toàn argmax nhưng thay đổi quyết định biên 50%",
    eyebrow: "VÍ DỤ MINH HỌA (MÔ PHỎNG)",
    section: "Kết quả ReviewGuard & RQ1",
    speaker: "Minh",
    durationSec: 40,
    stepLabels: ["Nhận xét sản phẩm", "Khen giao hàng", "Ca ranh giới"],
    objective: "Minh họa trực quan cơ chế Temperature Scaling bảo toàn argmax nhưng thay đổi trạng thái định tuyến MIXED_EVIDENCE.",
    takeaway: "Trong mô phỏng toán học này, nâng T từ 1,000 lên 1,212 giữ nguyên nhãn argmax NO-SPAM nhưng kéo p_NO xuống dưới 50%, chuyển trạng thái sang MIXED_EVIDENCE.",
    evidenceRef: "PROJECT_SPEC §6.1; ML_SPEC §8; web/js/sim-math.mjs (mô phỏng minh họa)",
    deliveryScript:
      "Cảm ơn Huy. Em là Nguyễn Văn Minh tiếp tục phần hai. Đây là mô phỏng toán học dùng logit giả lập, không phải suy luận thật. [Bước 1–2] Câu khen pin vào Sản phẩm, câu khen shop sang Dịch vụ; cột 2 minh họa tách đơn vị từ RDRSegmenter trước bước mã hóa BPE. [Bước 3] Ở ca ranh giới, nâng T từ 1,000 lên 1,212 giữ nguyên argmax NO-SPAM nhưng kéo p_NO từ 53,16% xuống 47,81%, chuyển trạng thái sang Chưa rõ ràng.",
    presenterReference:
      "• Ghi rõ là MÔ PHỎNG TOÁN HỌC (logit giả lập [1,30; 0,05; 0,15; 0,02]); ca MIXED_EVIDENCE thật trên M4 trình diễn ở Demo Bước 4 (03:30–04:30).\n• Tách từ vs BPE: RDRSegmenter ghép từ (`màn_hình`), sau đó PhoBERT tokenizer mới tách subword BPE (≤ 254 BPE + 2 đặc biệt = 256).\n• Quy tắc `decision.py`: `argmax != 0 → SPAM_TOP`; ngược lại `q <= 0,5 → NO_SPAM_TOP`, `q > 0,5 → MIXED_EVIDENCE`. Xem Phụ lục K, QA-13.",
    shortPathCue: "Bỏ qua Bước 1–2, nhảy thẳng sang Bước 3 Ca ranh giới để giải thích hiệu ứng T = 1,212 trong 25 giây.",
    transitionCue: "Bây giờ chúng ta xem hiệu năng thực tế của bộ lọc spam khi mở tập kiểm tra held-out.",
  },
  {
    id: "s10",
    badge: "10",
    variant: "main",
    title: "Kết quả ReviewGuard trên tập kiểm tra",
    subtitle: "Cao trào 1: M4 đạt 77,18% Macro-F1 trên 3.963 đánh giá held-out, vượt cổ điển tốt nhất +5,15 pp",
    eyebrow: "CAO TRÀO 1: KẾT QUẢ TEST",
    section: "Kết quả ReviewGuard & RQ1",
    speaker: "Minh",
    durationSec: 65,
    stepLabels: ["Xếp hạng & Kiểm định C1–C2", "Ma trận nhầm lẫn 4×4"],
    objective: "Làm nổi bật cao trào 1 (+5,15 pp có ý nghĩa thống kê), nêu rõ phạm vi 99,3% overlap và chỉ ra nút thắt ở SPAM-1 và SPAM-2.",
    takeaway: "Trên 3.963 đánh giá held-out Test (99,3% trùng sản phẩm Train), M4 đạt 77,18% Macro-F1, vượt M2w +5,15 pp (p_holm = 0,0020); SPAM-1 và SPAM-2 vẫn là điểm nghẽn.",
    evidenceRef: "e03_guard_test.json; e04_guard_stats.json; e06_error_analysis.json",
    deliveryScript:
      "[Bước 1] Cao trào thứ nhất: khi chấm một lần duy nhất trên 3.963 đánh giá held-out Test, M4 đạt 77,18% Macro-F1 và 90,99% Accuracy (trung bình 3 seed: 77,07% ± 0,36%, so với M5 75,68% ± 1,25%). Bootstrap cụm sản phẩm hiệu chỉnh Holm xác nhận M4 vượt SVM cân bằng M2w tới +5,15 pp (p_holm = 0,0020); M5 thấp hơn −1,60 pp và không có ý nghĩa (p_holm = 0,0500). Vì 99,3% dòng Test trùng sản phẩm Train, đây là kết quả trên held-out reviews, chưa phải sản phẩm mới. [Bước 2] Ma trận nhầm lẫn chỉ ra điểm nghẽn ở hai lớp hiếm: SPAM-1 (Recall 51,9%) và SPAM-2 (117/309 ca xếp vào NO-SPAM, chiếm 32,8% tổng lỗi).",
    presenterReference:
      "• KHÔNG suy diễn thành tỷ lệ bội số độ ổn định từ SD trên n = 3 seed (chỉ báo Mean ± SD: M4 77,07% ± 0,36% vs M5 75,68% ± 1,25%).\n• `e04_guard_stats.json` (B = 2.000, 1.484 cụm): C1 (M4 − M2w) = +5,15 pp [+2,22; +8,03], p_raw = 0,0010, p_holm = 0,0020; C2 (M5 − M4) = −1,60 pp [−3,51; −0,003], p_raw = p_holm = 0,0500 (không đạt p_holm < 0,05).\n• Với 117 ca SPAM-2 → NO-SPAM, E06 chỉ kiểm mẫu định tính 10 ca độ tự tin cao (nhiều ca pha trộn khen shop với nhận xét ngắn về sản phẩm/giá), không quy nạp cho toàn bộ 117 dòng. Xem Phụ lục J & O; QA-01, QA-07, QA-28.",
    shortPathCue: "Ở Bước 2 chỉ nêu Recall/Precision của SPAM-1 và cặp lỗi lớn nhất 117 ca SPAM-2 → NO-SPAM.",
    transitionCue: "Vậy trên sản phẩm chưa từng thấy thì sao, và quyết định chọn M4 thực chất dựa trên căn cứ nào trước Test?",
  },
  {
    id: "s11",
    badge: "11",
    variant: "main",
    title: "RQ1: Ngữ cảnh có giúp trên sản phẩm mới?",
    subtitle: "Cao trào 2: Chưa đủ bằng chứng M5 cải thiện tổng quát hóa theo nhóm sản phẩm; M4 chốt trước Test",
    eyebrow: "CAO TRÀO 2: KIỂM CHỨNG RQ1",
    section: "Kết quả ReviewGuard & RQ1",
    speaker: "Minh",
    durationSec: 70,
    stepLabels: ["Đối chứng Group CV & Bootstrap", "Trình tự chốt M4 (D-116)"],
    objective: "Trình bày trung thực kết quả âm tính RQ1, tách bạch 2-seed pooled bootstrap với 3-seed promotion stats và trình bày đúng trình tự thời gian D-116.",
    takeaway: "Trên 1.637 nhóm sản phẩm chưa thấy (gcv3_product), M5 chỉ chênh +0,30 pp (CI chứa 0, p = 0,673); quyết định chọn M4 hoàn tất trước Test theo tiêu chí D-116.",
    evidenceRef: "rq1_cv.json; m4_group_cv.json; context_probe.json; D-116",
    deliveryScript:
      "[Bước 1] Cao trào thứ hai trả lời RQ1 trên Train bằng bootstrap gộp xác suất 2 seed không thiên lệch {13, 2026}. Khi chia theo dòng, M5 nhỉnh hơn M4 +1,26 pp (p = 0,002) và hơn bản xáo mô tả +0,92 pp (p = 0,035). Nhưng trên 1.637 nhóm sản phẩm chưa thấy, chênh lệch chỉ +0,30 pp với khoảng tin cậy chứa 0 (p = 0,673): chưa đủ bằng chứng cải thiện tổng quát hóa, chứ không khẳng định hai mô hình tương đương. Hiệu Row trừ Group cũng chứa 0 (p = 0,200) nên nhóm không kết luận M5 học thuộc. [Bước 2] M4 được chốt triển khai TRƯỚC Test tại D-116 theo trung bình điểm 3 seed Train CV: M5 không đạt ngưỡng +1,00 pp (+0,38 pp Row, −0,93 pp Group) và làm SPAM-2 tụt −3,31 pp. Kết quả Test sau khóa thiết kế chỉ là xác nhận hậu nghiệm.",
    presenterReference:
      "• Phân biệt hai thống kê (F03): (a) Promotion 3-seed point-mean {13, 42, 2026} (dùng cho D-116): cv3_row +0,38 pp (74,19% vs 73,81%), gcv3_product −0,93 pp (72,59% vs 73,53%, M5 giảm −1,59 pp exact), SPAM-2 gcv3 −3,31 pp; (b) RQ1 inference 2-seed pooled-probability bootstrap {13, 2026} (loại seed 42 chọn LR): cv3_row +1,26 pp, gcv3_product +0,30 pp.\n• Phép thử N16 (10.507 dòng gold NO-SPAM, OOF gcv3 seed 42 chưa hiệu chỉnh): 60 dòng (0,571%) đổi decision_state.\n• Giới hạn: M5 đóng băng encoder mô tả (M5-ft chưa chạy). Xem Phụ lục F & I; QA-04, QA-05, QA-06.",
    shortPathCue: "Ở Bước 1 chốt nhanh +1,26 pp (Row) vs +0,30 pp (Group, CI chứa 0); Bước 2 nhấn rõ D-116 chốt trước Test.",
    transitionCue: "Sau khi chốt M4, nhóm kiểm tra độ tin cậy xác suất, sức chịu nhiễu và hành vi trên dữ liệu 2026.",
  },
  {
    id: "s12",
    badge: "12",
    variant: "main",
    title: "Hiệu chỉnh xác suất, độ vững nhiễu và Live 2026",
    subtitle: "Temperature Scaling cải thiện ECE/NLL cấp tập dữ liệu; mất dấu và câu siêu ngắn là điểm yếu rõ rệt",
    eyebrow: "ĐỘ TIN CẬY VÀ CHỊU NHIỄU (RQ3)",
    section: "Kết quả ReviewGuard & RQ1",
    speaker: "Minh",
    durationSec: 55,
    stepLabels: ["Hiệu chỉnh xác suất", "Nhiễu tiếng Việt & Live 2026"],
    objective: "Trình bày trung thực hiệu quả và giới hạn của calibration (Dev fit vs Test eval), tách 2 thước đo độ vững nhiễu và chẩn đoán mô tả Live 2026 không suy diễn nhân quả.",
    takeaway: "Khớp T = 1,212 trên Dev giúp giảm 68,7% Test ECE-15 (0,0356 → 0,0112) cấp tập dữ liệu mà không đổi Macro-F1; bỏ dấu tiếng Việt (−32,31 pp) và câu ≤ 5 từ trên Live 2026 là giới hạn lớn.",
    evidenceRef: "calibration.json; e03_guard_test.json (E05, RQ3c); e06_error_analysis.json",
    deliveryScript:
      "[Bước 1] Khớp T = 1,212 trên Dev rồi đánh giá độc lập trên Test: ECE-15 giảm 68,7% (0,0356 xuống 0,0112) và NLL xuống 0,2739, trong khi Macro-F1 bất biến 77,18%. Đây là hiệu chỉnh cấp tập dữ liệu, không bảo đảm mọi khoảng tin cậy hay dự đoán đơn lẻ. [Bước 2] Về độ vững nhiễu, xóa dấu làm M4 tụt −32,31 pp (ViSoBERT −22,11 pp), còn dấu câu và teencode chỉ đổi quanh 1 pp; kéo dài ký tự đo riêng bằng NO-SPAM Recall chỉ −0,17 pp. Bên phải là chẩn đoán mô tả Live Tiki 2026 (37,63%): đi kèm lệch quy chuẩn Anchor, nhiều câu ≤ 5 từ, vắng SPAM-1 và κ thấp 0,236, không suy diễn phân rã nhân quả.",
    presenterReference:
      "• Dev in-sample (ECE15_top 0,0410 → 0,0225) vs Test held-out (0,0356 → 0,0112, −68,7%; ECE15_q 0,0358 → 0,0159; NLL 0,2845 → 0,2739).\n• Anchor (167 dòng OOF): hai cột 76,45% và 56,69% là Macro-F1 có trọng số nghịch đảo xác suất lấy mẫu pool (DATA_SPEC §16.2; điểm không trọng số tương ứng là 57,46%). Trên 125/167 mẫu đồng thuận nhãn, M4 đạt Accuracy 94,40%; 37/42 bất đồng là dịch chuyển corpus SPAM-* → team NO-SPAM (kiểm mẫu định tính 10 ca SPAM-3 cho thấy mẫu đệm nhận xu/lặp ký tự).\n• Live 2026 (178 dòng, 16 SP Tiki): ≤ 5 từ (67 dòng) đạt Accuracy 44,78% vs 6–20 từ (81 dòng) đạt 92,59%; 35/49 lỗi là NO-SPAM → SPAM-3. Xem Phụ lục K & O; QA-13, QA-14, QA-15.",
    shortPathCue: "Ở Bước 2 nhấn thẳng hai điểm yếu: bỏ dấu (−32,31 pp) và câu ≤ 5 từ trên Live 2026, giữ nguyên câu rào phi nhân quả.",
    transitionCue: "Từ bài toán lọc spam 4 lớp, ta sang bài toán ML thứ hai là trích xuất khía cạnh và bộ luật MatchGate.",
  },
  {
    id: "s13",
    badge: "13",
    variant: "main",
    title: "ReviewInsight đa nhãn và bộ luật MatchGate",
    subtitle: "Chuyển miền bài toán đa nhãn 30 cặp (Sigmoid/BCE) và lý do khóa MatchGate ở display_only",
    eyebrow: "KHÍA CẠNH & KHỚP SẢN PHẨM (RQ4)",
    section: "Chuyển miền, Đầu cuối & Kết luận",
    speaker: "Minh",
    durationSec: 55,
    stepLabels: ["Đa nhãn I2 & Chuyển miền", "Luật MatchGate & Cổng N19"],
    objective: "Phân biệt công thức multi-label Sigmoid/BCE của I2 với multi-class của M4, báo cáo trung thực Precision (−8,34 pp) và Recall (−24,97 pp), tách bạch Dev N19 với Test E09 và active counterfactual.",
    takeaway: "I2 (Sigmoid/BCE 30 nhãn) đạt 84,11% trên điện thoại và 65,78% trên Eval (Precision giảm −8,34 pp, Recall sụt −24,97 pp); MatchGate khóa display_only từ Dev N19.",
    evidenceRef: "e07_insight_test.json; matchgate_dev_d113_20261208.json; e09_matchgate_test.json",
    deliveryScript:
      "[Bước 1] Khác với Softmax 4 lớp của M4, ReviewInsight I2 là mô hình đa nhãn 30 cặp dùng Sigmoid và BCEWithLogitsLoss (ngưỡng 0,50), trích trúng mệnh đề bằng chứng 90,43% trên Eval. I2 đạt 84,11% trên điện thoại UIT; sang 214 đánh giá đa loại sản phẩm trong danh mục Điện Thoai - Máy Tính, F1 còn 65,78%: Precision giảm vừa −8,34 pp (86,8% → 78,4%), còn Recall sụt −24,97 pp (81,6% → 56,7%) do thiếu từ vựng ngoài điện thoại. [Bước 2] MatchGate là bộ luật tất định. Cổng Dev N19 (D-114) có FRR 5,56% vượt trần 5% nên khóa display_only. Trên Test E09, FRR tự nhiên 1,21%, Swap Recall 25,84%; mức giảm −7,04 pp là thử nghiệm giả định active.",
    presenterReference:
      "• Kiến trúc I2 (`neural.py:InsightModel`): Masked Mean → `Dropout(0.1) → Linear(768, 30)`, `BCEWithLogitsLoss`, `lr = 5e-5`, `τ = 0,50`.\n• Độ trúng mệnh đề bằng chứng: UIT Test 95,50% (5.013/5.249); Eval Primary 90,43% (312/345).\n• Phạm vi Eval: 1 danh mục (`Điện Thoai - Máy Tính`) nhưng đa loại sản phẩm (laptop, SSD, router, phụ kiện); ngoài danh mục này UI bật `ASPECT_MODEL_UNVALIDATED_CATEGORY`.\n• Tách bạch MatchGate: Dev N19 (5 SP, D-114) khóa `display_only`; Test E09 natural FRR 1,21% (3/247), Swap Recall 25,84% (23/89), Precision 85,19%; counterfactual active `P1+R − P1 = −7,04 pp` [−10,74; −3,47]. Xem Phụ lục L & M; QA-16, QA-17.",
    shortPathCue: "Ở Bước 1 giữ chặt cặp số Precision −8,34 pp vs Recall −24,97 pp; Bước 2 chốt nhanh luật tất định, khóa D-114 và −7,04 pp là giả định active.",
    transitionCue: "Hãy xem một ví dụ minh họa cách toàn bộ các khâu này tổng hợp 6 đánh giá thành báo cáo.",
  },
  {
    id: "s14",
    badge: "14",
    variant: "example",
    title: "Minh họa đầu cuối: 6 đánh giá thành báo cáo",
    subtitle: "Quy tắc ngưỡng đồng thuận m_min = 2, tách dịch vụ, cờ MatchGate và truy vết nhiều câu hỗ trợ",
    eyebrow: "VÍ DỤ ĐẦU CUỐI (MÔ PHỎNG)",
    section: "Chuyển miền, Đầu cuối & Kết luận",
    speaker: "Minh",
    durationSec: 40,
    stepLabels: ["6 đánh giá đầu vào", "Phân nhóm & Khía cạnh", "Báo cáo tổng hợp"],
    objective: "Minh họa trực quan lý do đủ ngưỡng m_min = 2 ở Pin nhưng giữ lại Micro (1/1), gắn nhãn mô phỏng rõ và nêu đúng quan hệ provenance nhiều-1.",
    takeaway: "Mọi nhận định trên báo cáo cần ≥ 2 đánh giá đồng thuận (m_min = 2) và truy ngược tới các câu hỗ trợ (tối đa 3 trích dẫn), không đồng nghĩa kiểm định chất lượng thực tế.",
    evidenceRef: "PROJECT_SPEC §6.2–§6.3; SYSTEM_SPEC §4; src/reviewtrust/aggregation/aggregate.py",
    deliveryScript:
      "Đây là ví dụ mô phỏng tự viết cho tai nghe Bluetooth với 6 đánh giá trộn lẫn. [Bước 1–2] Router đưa 4 câu vào Sản phẩm, tách r4 sang Dịch vụ, dừng sớm rác r5, và MatchGate gắn cờ tham khảo r6 nhắc màn hình 4K. [Bước 3] Với ngưỡng m_min = 2, chỉ Pin (2/2) thành Điểm mạnh kèm trích dẫn r1 và r2; micro nhỏ (1/1) chỉ giữ ở bảng thống kê. Mỗi nhận định liên kết nhiều câu hỗ trợ, không phải kiểm định chất lượng sản phẩm thật.",
    presenterReference:
      "• Ví dụ mô phỏng giáo dục (6 câu tự viết, không phải suy luận thật).\n• Quy tắc `aggregate.py`: `m_min = 2`, hiển thị tối đa 3 trích dẫn điểm cao nhất (truy vết nhiều-1 từ mỗi nhận định tới các câu hỗ trợ); nhãn `LOW_SUPPORT` khi support < 5; chỉ hiện % khi support ≥ 10.\n• Xem Phụ lục M, QA-18.",
    shortPathCue: "Bấm thẳng sang Bước 3 chỉ đối lập giữa Pin (2/2 → lập Điểm mạnh) và Micro (1/1 → giữ bảng thống kê).",
    transitionCue: "Khi đưa toàn bộ đường ống vào đánh giá đầu cuối trên 30 sản phẩm, tác động thực tế ra sao?",
  },
  {
    id: "s15",
    badge: "15",
    variant: "main",
    title: "Tác động đầu cuối và phân rã nguồn lỗi",
    subtitle: "Cao trào 3: Cắt 2/3 bằng chứng nhiễm spam (−9,15 pp) và định vị 28/33 lỗi chỉ thuộc I2",
    eyebrow: "CAO TRÀO 3: ĐÁNH GIÁ ĐẦU CUỐI (RQ5)",
    section: "Chuyển miền, Đầu cuối & Kết luận",
    speaker: "Minh",
    durationSec: 70,
    stepLabels: ["Bốn chiến lược & Hai chuẩn", "Phân rã 33 lỗi (28 / 3 / 2)"],
    objective: "Làm nổi bật cao trào 3 (−9,15 pp nhiễm spam), gắn Recall 75,29% đúng chuẩn C* spam (đối chiếu C*_rel match) và trình bày đúng 3 nhóm nguyên nhân loại trừ nhau (28 / 3 / 2).",
    takeaway: "ReviewGuard cắt 2/3 bằng chứng nhiễm spam (13,74% → 4,59%, CI [−15,02; −4,84]) và giữ Recall 75,29% theo chuẩn C* spam; kiểm toán E06 định vị 28/33 lỗi chỉ thuộc I2.",
    evidenceRef: "e08_endtoend_test.json; e06_error_analysis.json; ML_SPEC §17",
    deliveryScript:
      "[Bước 1] Cao trào thứ ba trên 30 sản phẩm Eval Test (dự đoán OOF nhóm sản phẩm; C4 chỉ báo 95% CI mô tả, không chạy p-value). ReviewGuard P1 hạ bằng chứng nhiễm spam từ 13,74% xuống 4,59% (−9,15 pp, CI không chứa 0) và giữ Recall 75,29% theo chuẩn C* spam, còn lọc ngẫu nhiên tụt Recall −10,12 pp. Trên chuẩn độc lập C*_rel theo khớp sản phẩm (91 nhận định), P1 tăng Precision lên 88,16% và chỉ giảm Recall −1,10 pp. [Bước 2] Kiểm toán E06 phân rã 33 lỗi thành ba nhóm loại trừ nhau: 28/33 ca (84,8%) chỉ do I2, 3/33 ca (9,1%) phối hợp I2 và M4, và chỉ 2/33 ca (6,1%) do riêng M4 (0/21 ca sót do lọc quá tay). Do đó ưu tiên nâng cấp số 1 là I2.",
    presenterReference:
      "• Hai chuẩn tham chiếu E08 (F06): (a) C* spam (85 nhận định): P0 F1 77,58% (Prec 80,00%, Rec 75,29%), P_rand F1 73,07% (Rec 65,18%), P1 F1 79,50% (Prec 84,21%, Rec 75,29%), P* F1 80,25% (Prec 87,50%, Rec 74,12%); (b) C*_rel match (91 nhận định): P0 Prec 85,00% / Rec 74,73% / F1 79,53%, P1 Prec 88,16% / Rec 73,63% / F1 80,24%.\n• Aggregate Precision (+4,21 pp, 30 SP) vs Paired Precision (+2,16 pp [0,00; +5,82], 29 SP).\n• Phân rã 33 lỗi E06 (F05): 28 I2-only (7 biên + 2 sai khía cạnh + 19 sót); 3 Combined I2+M4 (1 U10 `guard_and_aspect` + 2 `both` missed); 2 M4-only (2 U02/U09 `m_min_boundary_guard` + 0 missed). Xem Phụ lục N & O; QA-19, QA-20, QA-21, QA-22, QA-31.",
    shortPathCue: "Ở Bước 1 chốt −9,15 pp nhiễm spam và giữ Recall 75,29% (chuẩn C* spam) vs P_rand −10,12 pp; Bước 2 đọc đúng bộ ba 28 / 3 / 2.",
    transitionCue: "Từ toàn bộ chuỗi bằng chứng đó, em xin tổng kết nghiên cứu và chuyển sang phần Live Demo.",
  },
  {
    id: "s16",
    badge: "16",
    variant: "main",
    title: "Kết luận nghiên cứu và chuyển sang Live Demo",
    subtitle: "Trả lời 5 câu hỏi nghiên cứu, ba đóng góp định lượng, giới hạn trọng tâm và lộ trình cải tiến",
    eyebrow: "KẾT LUẬN & CHUYỂN TIẾP DEMO",
    section: "Chuyển miền, Đầu cuối & Kết luận",
    speaker: "Minh",
    durationSec: 50,
    stepLabels: ["Trả lời RQ & Đóng góp", "Giới hạn & Live Demo"],
    objective: "Khép lại nghiên cứu học thuật súc tích bằng 3 cao trào định lượng, câu trả lời trực tiếp cho RQ1–RQ5, giới hạn trung thực, hướng cải tiến từ E06 và chuyển mượt sang 5 phút Live Demo.",
    takeaway: "VietTrust chứng minh 3 kết quả lõi (+5,15 pp vượt cổ điển; chưa đủ bằng chứng ngữ cảnh trên SP mới; cắt 2/3 nhiễm spam), công khai giới hạn và sẵn sàng Demo 5 phút.",
    evidenceRef: "e04_guard_stats.json; rq1_cv.json; e08_endtoend_test.json; e06_error_analysis.json; release3_r05_load_test.json",
    deliveryScript:
      "[Bước 1] VietTrust khép lại với ba kết luận định lượng chính: M4 vượt cổ điển mạnh nhất +5,15 pp và giảm mạnh sai số hiệu chỉnh; trên sản phẩm chưa thấy, M5 đóng băng bộ mã hóa mô tả chưa chứng minh lợi ích tổng quát hóa; và lọc spam cắt 2/3 bằng chứng nhiễm trên báo cáo đầu cuối mà vẫn giữ Recall theo chuẩn C* spam. [Bước 2] Các giới hạn chính là mất dấu tiếng Việt, câu ngắn và sụt Recall I2 ngoài điện thoại. Do đó hướng ưu tiên là mở rộng dữ liệu khía cạnh đa danh mục và tăng cường câu không dấu. Ngay sau đây em xin trình bày 5 phút Live Demo.",
    presenterReference:
      "• Thông số kỹ thuật Azure/R05 (bundle `0f54d7e49fa0`, commit `ebc7b59`, rollback `release-2`, 103/124 HTTP 200 + 21/124 HTTP 429 rate-limit, 0 lỗi 5xx/timeout, p95 báo cáo 50 đánh giá 10,39s ≤ 20s, VmHWM 2,13 GiB) lưu đầy đủ ở Phụ lục P và QA-25.\n• Live Demo 5 phút (Minh toàn quyền điều khiển & thuyết minh trên Azure release-3, dự phòng local :8000). Nhấn `L` mở checklist Demo, nhấn `V` khi vào Q&A.",
    shortPathCue: "Đọc gọn 3 kết quả (Bước 1) và 2 hướng cải tiến từ E06 (Bước 2), rồi chuyển ngay sang tab Azure Demo.",
    transitionCue: "[CHUYỂN SANG LIVE DEMO 5 PHÚT – MINH] Mở Tab 1 Azure release-3 (dự phòng Tab 2 local :8000) và bắt đầu Bước 1.",
  },
];

export interface StaticSubmissionPage {
  readonly slideId: string;
  readonly step: number;
  readonly staticVariant?: "unified";
  readonly pageLabel: string;
}

/**
 * Complete static submission deck manifest (26 content-complete pages):
 * - Unified static layouts for S01, S02, S03, S04, S09, S14.
 * - Paired a/b static pages for dual-evidence scientific slides S05, S06, S07, S08, S10, S11, S12, S13, S15, S16
 *   so PDF/PPTX deliverables retain 100% of data, charts, diagrams, and conclusions without animation.
 */
export const STATIC_SUBMISSION_PAGES: readonly StaticSubmissionPage[] = [
  { slideId: "s01", step: 0, pageLabel: "01" },
  { slideId: "s02", step: 0, staticVariant: "unified", pageLabel: "02" },
  { slideId: "s03", step: 0, staticVariant: "unified", pageLabel: "03" },
  { slideId: "s04", step: 2, pageLabel: "04" },
  { slideId: "s05", step: 0, pageLabel: "05a" },
  { slideId: "s05", step: 1, pageLabel: "05b" },
  { slideId: "s06", step: 0, pageLabel: "06a" },
  { slideId: "s06", step: 1, pageLabel: "06b" },
  { slideId: "s07", step: 0, pageLabel: "07a" },
  { slideId: "s07", step: 1, pageLabel: "07b" },
  { slideId: "s08", step: 0, pageLabel: "08a" },
  { slideId: "s08", step: 1, pageLabel: "08b" },
  { slideId: "s09", step: 2, staticVariant: "unified", pageLabel: "09" },
  { slideId: "s10", step: 0, pageLabel: "10a" },
  { slideId: "s10", step: 1, pageLabel: "10b" },
  { slideId: "s11", step: 0, pageLabel: "11a" },
  { slideId: "s11", step: 1, pageLabel: "11b" },
  { slideId: "s12", step: 0, pageLabel: "12a" },
  { slideId: "s12", step: 1, pageLabel: "12b" },
  { slideId: "s13", step: 0, pageLabel: "13a" },
  { slideId: "s13", step: 1, pageLabel: "13b" },
  { slideId: "s14", step: 2, staticVariant: "unified", pageLabel: "14" },
  { slideId: "s15", step: 0, pageLabel: "15a" },
  { slideId: "s15", step: 1, pageLabel: "15b" },
  { slideId: "s16", step: 0, pageLabel: "16a" },
  { slideId: "s16", step: 1, pageLabel: "16b" },
];

export const CANONICAL_EXPORT_STEP: Readonly<Record<string, number>> = {
  s01: 0, s02: 0, s03: 0, s04: 2, s05: 0, s06: 0, s07: 0, s08: 0,
  s09: 2, s10: 0, s11: 0, s12: 0, s13: 0, s14: 2, s15: 0, s16: 0,
};

export interface AppendixMeta {
  readonly id: string;
  readonly code: string;
  readonly title: string;
  readonly subtitle: string;
  readonly group: "Data & NLP" | "Models & Training" | "Evaluation & Stats" | "Pipeline & System";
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
    subtitle: "Vì sao Macro-F1 bắt buộc thay Accuracy, công thức chuẩn đối chiếu bài báo gốc và tính thử từ ma trận",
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
    subtitle: "So sánh IB, I0, I1, I2 trên 2 miền, phân rã Precision (−8,34 pp) vs Recall (−24,97 pp) và bảng 10 khía cạnh",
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
];
