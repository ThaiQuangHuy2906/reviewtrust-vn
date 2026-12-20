export interface DefenseQaItem {
  readonly id: string;
  readonly category:
    | "Mô hình & Chọn B*"
    | "Ngữ cảnh (RQ1)"
    | "Độ đo & Thống kê"
    | "Hiệu chỉnh & Độ vững"
    | "ReviewInsight & MatchGate"
    | "Đánh giá đầu cuối"
    | "Hệ thống & Đạo đức";
  readonly question: string;
  readonly keywords: readonly string[];
  readonly shortAnswer: string;
  readonly detailedAnswer: string;
  readonly evidence: string;
  readonly formula?: string;
  readonly jumpId: string;
  readonly jumpStep?: number;
  readonly limitation: string;
}

export const DEFENSE_QA: readonly DefenseQaItem[] = [
  {
    id: "qa-01",
    category: "Ngữ cảnh (RQ1)",
    question: "Vì sao M4 được chọn triển khai thay vì M5 dù M5 là nhánh nghiên cứu ngữ cảnh chính (ContextTrust)?",
    keywords: ["M4", "M5", "promote", "D-116", "runtime", "chọn mô hình"],
    shortAnswer:
      "M5 không đạt cả hai điều kiện thăng hạng đã đăng ký trước trên Train CV (ML_SPEC §7.4) trước khi mở Dev và Test, và sau đó trên Test cũng thấp hơn M4 −1,60 pp.",
    detailedAnswer:
      "Tại mốc G2 (quyết định D-116), điều kiện promote M5 đòi hỏi vượt M4 ≥ +1,0 pp Macro-F1 trên cả cv3_row lẫn gcv3_product và không giảm quá 3,0 pp trên SPAM-1 hoặc SPAM-2. Thực đo CV 3 seed: M5 chỉ hơn +0,38 pp trên cv3_row, giảm −0,93 pp trên gcv3_product, và SPAM-2 trên gcv3_product giảm −3,31 pp (> 3,0 pp). Nhóm giữ đúng quy tắc: triển khai M4 và giữ M5 làm đối chứng RQ1 trên Test (M5 đạt 75,58% so với M4 77,18%).",
    evidence: "rq1_cv.json (promotion_cv_inputs); D-116; e03_guard_test.json; e04_guard_stats.json (C2)",
    jumpId: "s11",
    jumpStep: 1,
    limitation: "Kết quả chỉ kết luận cho kiến trúc M5 dùng bộ mã hóa mô tả pretrained đóng băng (kèm tầng chiếu mô tả và đầu hợp nhất được huấn luyện); nhánh fine-tune đồng thời cả hai encoder (M5-ft) nằm ngoài ngân sách học kỳ.",
  },
  {
    id: "qa-02",
    category: "Ngữ cảnh (RQ1)",
    question: "Ngữ cảnh sản phẩm có thực sự hữu ích không, hay M5 chỉ đang học thuộc sản phẩm (product memorization)?",
    keywords: ["context", "memorization", "học thuộc", "group cv", "shuffled", "N16"],
    shortAnswer:
      "Trên cùng sản phẩm đã thấy (cv3_row), M5 nhỉnh hơn +1,26 pp; trên sản phẩm chưa từng thấy (gcv3_product), chênh lệch là +0,30 pp với 95% CI chứa 0 (p = 0,673), nên chưa đủ bằng chứng cải thiện khả năng tổng quát hóa. Chênh lệch mức tăng Row − Group (+0,96 pp, p = 0,200) cũng chưa đủ để khẳng định hiện tượng học thuộc đã được chứng minh.",
    detailedAnswer:
      "Trên hai seed không thiên lệch {13, 2026}, M5 − M4 đạt +1,26 pp [0,48; 2,01] (p = 0,002) trên cv3_row và hơn M5 mô tả xáo +0,92 pp [0,09; 1,70] (p = 0,035). Trên gcv3_product (1.637 nhóm sản phẩm tách theo mô tả chung D-23), chênh lệch là +0,30 pp [−1,08; +1,71] (p = 0,673), còn difference-of-gains (Row − Group) là +0,96 pp [−0,54; +2,45] (p = 0,200, CI chứa 0). Ở phép thử N16 trên 10.507 review gold NO-SPAM bằng dự đoán OOF gcv3_product seed 42 chưa hiệu chỉnh của M5, tráo mô tả và danh mục sang sản phẩm ngẫu nhiên khác danh mục làm đổi decision_state ở 60 dòng (0,571%) và đổi nhãn argmax ở 50 dòng (0,476%), phản ánh độ nhạy thấp của M5 dưới biến đổi này nhưng không đồng nghĩa mô hình bỏ qua hoàn toàn ngữ cảnh.",
    evidence: "rq1_cv.json; context_probe.json; e06_error_analysis.json (Tiki M5 55,72% vs M4 63,66%)",
    jumpId: "aI",
    limitation: "Mô tả trong ViSpamReviews được thu thập hậu kiểm sau khi review được viết (DATA_SPEC §7) và có 30 mô tả vượt 4 cửa sổ.",
  },
  {
    id: "qa-03",
    category: "Độ đo & Thống kê",
    question: "Vì sao Accuracy không phải độ đo chính của ReviewGuard?",
    keywords: ["accuracy", "macro-f1", "mất cân bằng", "M0", "imbalance"],
    shortAnswer:
      "Tập dữ liệu mất cân bằng nặng (73,45% NO-SPAM, chỉ 1,48% SPAM-1): mô hình tầm thường M0 luôn đoán NO-SPAM vẫn đạt 73,45% Accuracy nhưng chỉ 21,17% Macro-F1.",
    detailedAnswer:
      "Macro-F1 tính trung bình không trọng số F1 của cả 4 lớp (NO-SPAM, SPAM-1, SPAM-2, SPAM-3), buộc mô hình phải xử lý tốt cả lớp hiếm SPAM-1 và SPAM-2. Hơn nữa, kiểm tra mã nguồn notebook của tác giả ViSpamReviews xác nhận các con số công bố 71,56 và 73,49 cũng là standard macro-F1 (không phải trung bình điều hòa của macro-P và macro-R như in nhầm trong phương trình bài báo v2).",
    evidence: "ML_SPEC §1.1–§1.3; DATA_SPEC §5.1; e03_guard_test.json (M0 Acc 73,45%, Macro-F1 21,17%)",
    formula: "\\text{Macro-F1} = \\frac{1}{4}\\sum_{c=0}^{3}\\frac{2\\,\\text{TP}_c}{2\\,\\text{TP}_c + \\text{FP}_c + \\text{FN}_c}",
    jumpId: "aH",
    limitation: "Vì Test chỉ có 54 dòng SPAM-1, mỗi một dòng dự đoán đúng hoặc sai làm thay đổi Recall của SPAM-1 tới 1,85 điểm phần trăm.",
  },
  {
    id: "qa-04",
    category: "Độ đo & Thống kê",
    question: "Vì sao không dùng tập Dev để early stopping hoặc dùng Test để chọn mô hình?",
    keywords: ["Dev", "Test", "leakage", "early stopping", "17 SPAM-1", "design-freeze"],
    shortAnswer:
      "Dev chỉ có đúng 17 dòng SPAM-1 nên tinh chỉnh trên Dev gây overfit nặng; Test bị niêm phong để chạy một lần duy nhất sau freeze nhằm ước lượng không thiên lệch.",
    detailedAnswer:
      "Nhóm giữ toàn bộ phát triển (chọn C, chọn backbone B*, chọn learning rate, chọn hàm loss, quyết định D-116 không promote M5) thuần trên Train CV (inner 10% early stopping). Dev chỉ chạy một lần duy nhất sau tag `design-freeze` để khớp scalar temperature T. Ngoại lệ duy nhất được đăng ký trước là R1 nhằm tái lập công thức early stopping trên Dev của tác giả, và R1 không tác động tới bất kỳ quyết định thiết kế nào.",
    evidence: "DATA_SPEC §5.1; ML_SPEC §2, §5.4, §9–§10; reproducibility/freeze.md",
    jumpId: "s06",
    jumpStep: 1,
    limitation: "Chọn siêu tham số trên cùng outer folds CV vẫn có selection bias nhẹ; chỉ số trên Test mới là ước lượng held-out sạch.",
  },
  {
    id: "qa-05",
    category: "Mô hình & Chọn B*",
    question: "Vì sao PhoBERT thắng ViSoBERT dù bài báo ViSoBERT công bố 79,06 trên ViSpamReviews?",
    keywords: ["PhoBERT", "ViSoBERT", "BamiBERT", "79.06", "backbone screen", "N03"],
    shortAnswer:
      "Trên cùng fold cv3_row, cùng tiền xử lý project_light_v2 và lưới learning rate, PhoBERT-base đạt 74,84% (Test 77,18%), vượt BamiBERT (73,41%, Test 76,53%) và ViSoBERT (69,87%, Test 73,37%).",
    detailedAnswer:
      "Con số 79,06 của bài báo ViSoBERT (EMNLP 2023) dùng giao thức và cách chia dữ liệu riêng (không khẳng định là P_bench), nên chỉ dùng làm căn cứ đưa ViSoBERT vào vòng sàng lọc chứ không xếp cạnh bảng Test của nhóm. Trong thí nghiệm có kiểm soát N03, tách từ VnCoreNLP kết hợp PhoBERT đạt cân bằng tốt nhất giữa dữ liệu sạch và giấy phép MIT; tuy nhiên trên kiểm tra độ vững bỏ dấu E05, ViSoBERT chịu nhiễu tốt hơn (−22,11 pp so với −32,31 pp của PhoBERT).",
    evidence: "backbone_screen.json (N03, 39 fits); e03_guard_test.json (M4 vs M4-V vs M4-B); ML_SPEC §12.2",
    jumpId: "aD",
    limitation: "ViSoBERT không ghi rõ giấy phép thương mại trên model card (chỉ nêu nghiên cứu), còn PhoBERT-base dùng giấy phép MIT.",
  },
  {
    id: "qa-06",
    category: "Mô hình & Chọn B*",
    question: "Mất cân bằng lớp (SPAM-1 = 1,48%) ảnh hưởng ra sao và tại sao không dùng class weighting (L1) hay logit adjustment (L2)?",
    keywords: ["imbalance", "L0", "L1", "L2", "class weight", "logit adjustment", "N04"],
    shortAnswer:
      "Cả L1 (74,02%) và L2 (73,74%) đều đạt Macro-F1 thấp hơn plain CE L0 (74,84%) trên cv3_row và làm giảm F1 của chính SPAM-1 và SPAM-2.",
    detailedAnswer:
      "Mặc dù balanced class weights (w_k = N/(4 n_k)) tăng tỷ lệ gọi nhớ thô, nó đẩy nhiều ca biên của NO-SPAM sang SPAM-1 và SPAM-2 làm giảm Precision và kéo cả NLL lẫn Macro-F1 xấu đi (NLL L0 0,2994 vs L1 0,3334 vs L2 0,3977). Quy tắc chọn đăng ký trước yêu cầu ứng viên phải vượt L0 lớn hơn max(0,005, SD_L0 = 0,0110), nên L0 được giữ nguyên (D-103).",
    evidence: "loss_study.json (N04, D-103); ML_SPEC §7.2–§7.3",
    formula: "L_2(z,y) = -\\log\\frac{\\exp(z_y + \\tau\\log\\pi_y)}{\\sum_k \\exp(z_k + \\tau\\log\\pi_k)},\\quad \\tau=1",
    jumpId: "aG",
    limitation: "Do giới hạn thời gian GPU, hai hàm loss mở rộng L3 (Focal) và L4 (bounded sqrt weights) được xếp hạng Extension và chưa chạy.",
  },
  {
    id: "qa-07",
    category: "Hiệu chỉnh & Độ vững",
    question: "Temperature scaling cải thiện điều gì và có giới hạn gì?",
    keywords: ["temperature", "calibration", "ECE", "NLL", "argmax", "MIXED_EVIDENCE"],
    shortAnswer:
      "Khớp một tham số T = 1,212031 trên Dev giúp giảm Test ECE15_top 68,7% (0,0356 xuống 0,0112) và NLL (0,2845 xuống 0,2739) trong khi giữ nguyên argmax.",
    detailedAnswer:
      "Với T > 0, chia toàn bộ logit cho T là phép biến đổi đơn điệu nên không bao giờ đổi nhãn argmax, tức Macro-F1 và Accuracy giữ nguyên tuyệt đối. Tuy nhiên T > 1 làm mềm phân phối bớt tự tin thái quá, qua đó thay đổi q = 1 − p_NO và có thể chuyển các ca biên giữa NO_SPAM_TOP và MIXED_EVIDENCE (2 dòng trên Dev). Temperature scaling không sửa được thiên lệch theo từng lớp cụ thể và không tự hiệu chỉnh khi miền dữ liệu dịch chuyển sang sàn hoặc năm mới.",
    evidence: "calibration.json (E02); e03_guard_test.json (M4 raw vs calibrated); ML_SPEC §8",
    formula: "\\hat{p}_k = \\frac{\\exp(z_k / T)}{\\sum_{j=0}^{3} \\exp(z_j / T)},\\quad T = \\exp(t) > 0",
    jumpId: "aK",
    limitation: "Reliability diagram trên Dev là đánh giá in-sample sau khi khớp T; chỉ biểu đồ trên Test (3.963 dòng) mới đánh giá tổng quát hóa hiệu chỉnh.",
  },
  {
    id: "qa-08",
    category: "Hệ thống & Đạo đức",
    question: "Vì sao VietTrust không đưa ra 'Điểm tin cậy' (như 8,9/10) hay tóm tắt bằng LLM?",
    keywords: ["trust score", "điểm tin cậy", "LLM", "generative", "hallucination", "D-07", "D-17", "D-20"],
    shortAnswer:
      "Không tồn tại ground truth để kiểm chứng một điểm tin cậy đơn lẻ, và câu văn sinh tự do từ LLM dễ bịa chi tiết không có trong review.",
    detailedAnswer:
      "Theo D-07, D-17 và D-20, mỗi nhận định của VietTrust bắt buộc dùng mẫu câu cố định kèm tỷ số đếm (ví dụ 'Pin: 3/4 review có nhận xét tích cực') và tối đa 3 câu bằng chứng trích trực tiếp từ review hợp lệ. Cách làm này giúp người mua tự kiểm tra toàn bộ căn cứ, tránh ảo giác số liệu (pseudo-precision) và tránh gửi văn bản người dùng sang API LLM bên thứ ba.",
    evidence: "PROJECT_SPEC §3.2, §6.3, §12 (D-07, D-17, D-20); SYSTEM_SPEC §5.4",
    jumpId: "s02",
    jumpStep: 1,
    limitation: "Mẫu câu cố định ít tự nhiên hơn văn phong LLM, nhưng giữ được tính truy vết và khả năng kiểm chứng từng câu bằng chứng.",
  },
  {
    id: "qa-09",
    category: "Hệ thống & Đạo đức",
    question: "Mô hình ReviewGuard có chứng minh được người viết đang gian lận hay nói dối không?",
    keywords: ["gian lận", "fraud", "nói dối", "ethics", "kappa", "đạo đức"],
    shortAnswer:
      "Không. ReviewGuard chỉ dự đoán phân phối xác suất theo quy ước bộ nhãn ViSpamReviews (độ đồng thuận nội tại κ = 0,68).",
    detailedAnswer:
      "Một review bị dự đoán SPAM-2 (chỉ nói về giao hàng) vẫn có thể hoàn toàn trung thực và hữu ích, nên hệ thống không xóa mà tách sang mục Dịch vụ và người bán. Ngay cả với SPAM-1 và SPAM-3, tỷ lệ lỗi 9,01% trên Test và nhiễu nhãn gốc κ = 0,68 cho thấy đầu ra chỉ là tín hiệu hỗ trợ đọc hiểu, không phải bằng chứng để xử phạt người dùng hay người bán.",
    evidence: "DATA_SPEC §4; PROJECT_SPEC §5 (Non-goals), §6.1; SYSTEM_SPEC §5.2",
    jumpId: "s16",
    jumpStep: 1,
    limitation: "Khung đánh giá chỉ dựa trên văn bản công khai, không có dữ liệu đơn hàng hay tín hiệu hành vi tài khoản.",
  },
  {
    id: "qa-10",
    category: "ReviewInsight & MatchGate",
    question: "ReviewInsight (I2) học trên smartphone có tổng quát hóa sang các danh mục khác không?",
    keywords: ["ReviewInsight", "I2", "generalize", "domain shift", "chuyển miền", "UIT-ViSD4SA"],
    shortAnswer:
      "Đo định lượng trên danh mục gần nhất ('Điện Thoai - Máy Tính', 214 review NO-SPAM) cho thấy Pair Micro-F1 giảm từ 84,11% xuống 65,78% chủ yếu do sụt Recall (81,62% xuống 56,65%).",
    detailedAnswer:
      "Precision vẫn giữ tương đối ổn (78,41%), các khía cạnh chung như SER&ACC (85,60%), DESIGN (79,77%) và PRICE (75,00%) chuyển miền tốt, nhưng các khía cạnh đặc thù phần cứng như FEATURES (−36,71 pp), PERFORMANCE (−31,71 pp) và STORAGE (0%) giảm mạnh trên phụ kiện và máy tính. Ngoài danh mục 'Điện Thoai - Máy Tính', hệ thống chưa kiểm định định lượng và luôn bật cảnh báo `ASPECT_MODEL_UNVALIDATED_CATEGORY`.",
    evidence: "e07_insight_test.json; e06_error_analysis.json (Mục 4); PROJECT_SPEC §6.3 (D-21)",
    jumpId: "aL",
    limitation: "Cần bộ dữ liệu gán nhãn khía cạnh đa danh mục (như đề xuất D-39) để mở rộng phạm vi kiểm định.",
  },
  {
    id: "qa-11",
    category: "Đánh giá đầu cuối",
    question: "Lọc spam (P1) làm báo cáo tốt hơn thật sự hay chỉ nhờ loại bớt số lượng review?",
    keywords: ["P_rand", "random filter", "P1", "P0", "contamination", "m_min"],
    shortAnswer:
      "Theo giao thức C4 (chỉ báo ước lượng điểm và 95% bootstrap CI, không kiểm định giả thuyết), so với P_rand (bỏ ngẫu nhiên cùng tỷ lệ qua 20 seed), P1 giảm nhiễm spam −5,87 pp [−10,78; −1,86] và giữ Recall cao hơn +10,12 pp [+5,43; +16,50] (cả hai 95% CI không chứa 0).",
    detailedAnswer:
      "Với ngưỡng m_min = 2, việc bỏ ngẫu nhiên làm tăng tỷ lệ bỏ trống sản phẩm (7,50%) và khiến Recall giảm từ 75,29% xuống 65,18% trong khi nhiễm spam vẫn tới 10,46%. Với P1, tỷ lệ nhiễm spam hạ từ 13,74% (P0) xuống 4,59% (P1 − P0 = −9,15 pp [−15,02; −4,84], 95% CI không chứa 0) và giữ nguyên Recall 75,29%. Lưu ý hiệu Precision gộp 30 SP là +4,21 pp (80,00% → 84,21%), còn Precision ghép cặp trên 29 SP có ≥ 1 nhận định ở cả hai chính sách là +2,16 pp [0,00; +5,82] (chạm biên 0).",
    evidence: "e08_endtoend_test.json (C4: P1 vs P0 và P1 vs P_rand); ML_SPEC §17.1, §17.4",
    jumpId: "aN",
    limitation: "30 sản phẩm test cho khoảng tin cậy tương đối rộng, nên C4 chỉ báo khoảng tin cậy và không chạy kiểm định p-value.",
  },
  {
    id: "qa-12",
    category: "Đánh giá đầu cuối",
    question: "So sánh với Oracle (P*) có ý nghĩa gì và P* có phải giới hạn trên tuyệt đối không?",
    keywords: ["Oracle", "P*", "upper bound", "P1", "spam oracle"],
    shortAnswer:
      "P* dùng nhãn spam vàng của corpus để tách lỗi ReviewGuard khỏi lỗi ReviewInsight; P* là điểm tham chiếu, không phải trần tuyệt đối của Precision hay F1.",
    detailedAnswer:
      "Trên 30 sản phẩm test, P1 đạt Claim F1 79,50% và P* đạt 80,25% (P* − P1 = +0,75 pp, 95% CI [−1,73; +3,77] chứa 0; dưới C4 không kiểm định giả thuyết và CI chứa 0 không phải bằng chứng tương đương). Quan trọng hơn, kiểm toán từng lỗi trong E06 cho thấy 9/12 nhận định sai của P1 và 19/21 nhận định bị sót đều gắn với lỗi nhận diện khía cạnh của ReviewInsight (I2), không phải do riêng bộ lọc M4.",
    evidence: "e08_endtoend_test.json; e06_error_analysis.json (Mục 5); ML_SPEC §17.1 (D-36)",
    jumpId: "aN",
    limitation: "P* có contamination = 0% theo định nghĩa tham chiếu C*, nên nhóm đồng thời báo cáo tham chiếu độc lập C*_rel theo nhãn khớp sản phẩm.",
  },
  {
    id: "qa-13",
    category: "ReviewInsight & MatchGate",
    question: "MatchGate hoạt động thế nào, có hạn chế gì và vì sao chạy ở chế độ display_only?",
    keywords: ["MatchGate", "relevance_v1", "display_only", "VietTrust-Swap", "sai sản phẩm", "FRR", "D-113"],
    shortAnswer:
      "MatchGate là bộ luật tất định theo danh sách loại sản phẩm (`product_types_v1.yaml`), bị khóa ở display_only tại cổng N19 trên 5 sản phẩm Dev vì tỷ lệ báo nhầm FRR = 3/54 (5,56%) vượt ngưỡng ≤ 5%, dù Swap Recall đạt 5/13 (38,46% ≥ 30%).",
    detailedAnswer:
      "MatchGate xác định loại sản phẩm mục tiêu τ từ tên và mô tả (bỏ phần sau dấu hiệu tặng kèm 'tặng', 'kèm', '+'), rồi kiểm tra review có nêu loại sản phẩm xung đột ngoài O(τ) hoặc khía cạnh bất tương thích ngoài A(τ) hay không. Tại cổng chính sách N19 trước G2a (5 sản phẩm Dev giữ lại, 78 mục, D-113), điều kiện bật active đòi hỏi đồng thời FRR ≤ 5%, ≥ 10 cặp swap và Swap Recall ≥ 30%: thực đo Dev cho Swap Recall = 5/13 (38,46%, đạt) nhưng FRR trên gold-MATCH = 3/54 (5,56%; natural 2/37 = 5,41%, swap 1/17 = 5,88%, vượt ngưỡng ≤ 5%) nên khóa display_only. Tách biệt với quyết định Dev này, kiểm tra độc lập Test E09 ghi nhận Natural FRR rất thấp 1,21% (3/247), Swap Precision 85,19% và Swap Recall 25,84% (23/89; 66/89 ca sót chủ yếu do 37 ca NO_SIGNAL và 15 ca trùng khía cạnh tương thích).",
    evidence: "PROJECT_SPEC §6.2; ML_SPEC §17.7; D-113; matchgate_dev_d113_20261208.json; e09_matchgate_test.json; e06_error_analysis.json",
    jumpId: "aM",
    limitation: "VietTrust-Swap là stress test có kiểm soát với tỷ lệ ghép lệch nhân tạo, không phản ánh tần suất review sai sản phẩm ngoài thực tế.",
  },
  {
    id: "qa-14",
    category: "Hiệu chỉnh & Độ vững",
    question: "Kết quả thấp trên VietTrust-Live 2026 (37,63%) nói lên điều gì?",
    keywords: ["VietTrust-Live", "RQ3c", "Anchor", "2026", "temporal shift", "ngắn"],
    shortAnswer:
      "Trên mẫu mô tả Tiki 2026 (37,63%), ta quan sát hai chênh lệch mô tả giữa các tập dữ liệu khác nhau (không phải phân rã nhân quả): Anchor nhãn nhóm thấp hơn Anchor nhãn corpus −19,76 pp, và Live 2026 thấp hơn Anchor nhãn nhóm −19,06 pp.",
    detailedAnswer:
      "Thiết kế đối chứng mù VietTrust-Anchor (167 dòng Train gán nhãn lại) cho thấy trên 125/167 dòng nhóm đồng thuận với corpus, M4 đạt accuracy 94,40%; trên 42 dòng bất đồng, 37 dòng là review ngắn có nội dung kèm đệm nhận xu (corpus gán spam, nhóm giữ NO-SPAM). Còn trên Live v1 (178 dòng Tiki 2025–2026), các yếu tố quan sát được đi kèm gồm tỷ lệ câu rất ngắn ≤ 5 từ tăng cao (67/178 dòng, accuracy 44,78% so với 92,59% ở câu 6–20 từ; 35/49 lỗi là NO-SPAM → SPAM-3), không có mẫu SPAM-1 (support = 0 kéo Macro-F1 giảm), chỉ thu trên một sàn Tiki và κ nội bộ thấp (0,236). Vì so sánh giữa các mẫu khác nhau với cỡ nhỏ, không thể quy kết thành tỷ trọng nhân quả cố định.",
    evidence: "DATA_SPEC §15–§16; e03_guard_test.json (rq3c); e06_error_analysis.json (Mục 2.3)",
    jumpId: "s12",
    jumpStep: 1,
    limitation: "Live v1 chỉ có 178 dòng trên 16 sản phẩm Tiki với κ nội bộ thấp (0,236), nên RQ3c mang tính mô tả chẩn đoán, không chạy kiểm định suy luận.",
  },
  {
    id: "qa-15",
    category: "Hệ thống & Đạo đức",
    question: "Hệ thống triển khai thực tế khác mô hình thực nghiệm ở những điểm nào?",
    keywords: ["serving", "deployment", "release-3", "release-2", "Java", "parity", "D-129", "fp32"],
    shortAnswer:
      "Trọng số M4 và I2, nhiệt độ T = 1,212031 và tiền xử lý giống hệt bản đánh giá G4 (chạy CPU fp32, parity sai lệch ≤ 2,41e-8); chỉ thay thư viện Java phục vụ tách từ đã vá lỗ hổng bảo mật (D-129) và tắt tính năng import Tiki mặc định.",
    detailedAnswer:
      "Mọi trọng số `.safetensors` và tệp cấu hình đều đóng gói thành bundle bất biến (`0f54d7e49fa0` trên bản Azure công khai `release-3`, commit `ebc7b59`, kèm Web App v2, Execution Trace `?include_trace=1` và đính chính D-131), xác minh SHA-256 trước khi `/readyz` trả 200 (tamper 1 byte fail-closed). Khác biệt duy nhất ở runtime so với đánh giá G4 được ghi nhận qua D-128 và D-129 là tách JAR phục vụ tách từ với Log4j và Guava cập nhật sau khi kiểm định khớp 100% đầu ra tách từ và điểm số trên 60 review hợp lệ, đồng thời giữ nguyên 67/67 hash đóng băng nghiên cứu và giữ `release-2` (`2377ef1b19bb`) trong ACR làm rollback đã duyệt. Các mô hình thực nghiệm như M5, M4-V, M4-B, R1 không có mặt trong container triển khai.",
    evidence: "SYSTEM_SPEC §2, §7; D-128, D-129, D-132; reproducibility/release.md; release3_azure_acceptance.json; release3_r05_load_test.json",
    jumpId: "aP",
    limitation: "Một số cảnh báo quét container cấp hệ điều hành (3 Critical mức nền Debian GLib, SQLite, MiniZip) được ghi nhận rủi ro kèm biện pháp kiểm soát trong Audit Ledger.",
  },
  {
    id: "qa-16",
    category: "Hiệu chỉnh & Độ vững",
    question: "Tại sao bỏ dấu tiếng Việt làm M4 giảm tới −32,31 điểm phần trăm và làm sao khắc phục?",
    keywords: ["không dấu", "diacritics", "E05", "robustness", "ViSoBERT", "RDRSegmenter"],
    shortAnswer:
      "PhoBERT phụ thuộc mạnh vào bộ tách từ RDRSegmenter và từ vựng có dấu; khi mất toàn bộ dấu, từ ghép vỡ nghĩa và nhiều câu thật bị đẩy sang SPAM-3.",
    detailedAnswer:
      "Kiểm tra E05 tách rõ hai thước đo: trên đủ 3.963 review Test (Δ Macro-F1), bỏ dấu kéo M4 từ 77,18% xuống 44,87% (−32,31 pp), trong khi BamiBERT giảm −27,41 pp và ViSoBERT (học trên văn bản mạng xã hội không cần tách từ) chỉ giảm −22,11 pp (đạt 51,26%, cao hơn M4 khi mất dấu); còn lỗi dấu câu (−1,24 pp) và teencode (−0,98 pp) ảnh hưởng nhẹ. Riêng phép kéo dài ký tự cảm xúc được đo bằng Δ NO-SPAM Recall trên 2.911 mẫu gold NO-SPAM (−0,17 pp: 96,05% xuống 95,88%) vì chỉ bảo toàn nhãn trên đánh giá bình thường. Hướng khắc phục đã xác định: tăng cường dữ liệu bỏ dấu có kiểm soát khi huấn luyện hoặc tiền xử lý khôi phục dấu tiếng Việt.",
    evidence: "e03_guard_test.json (robustness); ML_SPEC §11; E06 report",
    jumpId: "aO",
    limitation: "Phép biến đổi E05 bỏ dấu toàn bộ 100% ký tự là kịch bản khắc nghiệt cực đại, nặng hơn tỷ lệ mất dấu từng phần ngoài thực tế.",
  },
  {
    id: "qa-17",
    category: "Mô hình & Chọn B*",
    question: "Vì sao tái lập công thức tác giả R1 chỉ đạt 68,35% ± 0,55% so với 71,56% trong bài báo?",
    keywords: ["R1", "71.56", "73.49", "reproduction", "tác giả", "N09"],
    shortAnswer:
      "Cả 3 seed R1 đều dừng rất sớm ở epoch 4 (best_epoch = 1 theo weighted Dev loss trên 17 SPAM-1) trên phiên bản transformers 5.5.0 thay vì 4.27.3 cũ, và con số 71,56% của bài báo chỉ là một lần chạy đơn lẻ.",
    detailedAnswer:
      "R1 bám sát mã nguồn notebook của tác giả (`clean_tokenized_comment`, max_length = 100, `pooler_output`, Dropout 0.3, balanced CE, early stopping patience 3 trên Dev). Việc Dev chỉ có 17 SPAM-1 kết hợp weighted loss khiến validation loss dao động sớm ngay từ epoch 1–2. Kết quả này củng cố lý do giao thức của VietTrust (giữ nguyên văn bản đầy đủ 256 token, masked mean pooling, không bỏ stopword, không tune trên Dev) đạt cao hơn rõ rệt ở 77,18%.",
    evidence: "ML_SPEC §4.4, §12.2; r1_dev.json; e03_guard_test.json; e04_guard_stats.json",
    jumpId: "s10",
    jumpStep: 1,
    limitation: "Không tái lập trên đúng phiên bản transformers 4.27.3 và phần cứng GPU cũ của tác giả nên khác biệt tối ưu hóa vi mô vẫn tồn tại.",
  },
  {
    id: "qa-18",
    category: "Độ đo & Thống kê",
    question: "Vì sao không dùng paired t-test trên các fold CV mà phải dùng Product-Cluster Bootstrap?",
    keywords: ["bootstrap", "t-test", "cluster", "Holm", "Bonferroni", "thống kê"],
    shortAnswer:
      "Các fold CV dùng chung dữ liệu huấn luyện nên không độc lập (vi phạm giả định t-test), còn các review cùng một sản phẩm có tương quan nên phải lấy mẫu lại theo cụm sản phẩm.",
    detailedAnswer:
      "Trên Test (3.963 review thuộc 1.484 sản phẩm), nhóm dùng paired product-cluster bootstrap 2.000 lượt với seed cố định 2026: mỗi lượt lấy mẫu lại nguyên cụm 1.484 sản phẩm có hoàn lại, tính hiệu ΔMacro-F1 trên cả hai mô hình cùng mẫu, lấy khoảng tin cậy phân vị 95% và p-value hai phía, sau đó hiệu chỉnh đa kiểm định Holm–Bonferroni cho cặp C1 và C2 ở mức α = 0,05.",
    evidence: "ML_SPEC §12.1; e04_guard_stats.json; src/reviewtrust/evaluation/bootstrap.py",
    formula: "p_{\\text{two-sided}} = 2 \\cdot \\min\\!\\big(P^*(\\Delta^* \\le 0),\\; P^*(\\Delta^* \\ge 0)\\big)",
    jumpId: "aJ",
    limitation: "Với các lát cắt rất nhỏ (như SPAM-1 n = 54 hoặc 30 sản phẩm Eval), khoảng tin cậy phân vị bootstrap có thể rộng và bất đối xứng.",
  },
  {
    id: "qa-19",
    category: "Hệ thống & Đạo đức",
    question: "Giải thích theo từng từ (/explain) khác gì với câu bằng chứng trên Báo cáo sản phẩm?",
    keywords: ["explain", "occlusion", "bằng chứng", "clause", "word_mask_occlusion_v1", "causal"],
    shortAnswer:
      "Giải thích theo từ đo độ nhạy xác suất của ReviewGuard khi che từng từ bằng [MASK] (không phải nhân quả); còn câu bằng chứng là mệnh đề văn bản mà ReviewInsight trích ra để làm căn cứ cho nhận định khía cạnh.",
    detailedAnswer:
      "Hai cơ chế phục vụ hai mô hình khác nhau và giao diện không bao giờ gộp chung. `word_mask_occlusion_v1` che từng đơn vị từ (tối đa 128 từ, cùng nhiệt độ T = 1,212031) để tính Δ = p(x) − p(x_{-w}) trên xác suất mục tiêu. Ngược lại, `clauses_v1` tách câu theo dấu câu và liên từ ('nhưng', 'tuy nhiên', 'mà', 'song'), chấm raw logit I2 cho từng mệnh đề (D-113) để chọn mệnh đề tiêu biểu nhất (tỷ lệ trúng span vàng 95,9% ở review 2–3 mệnh đề).",
    evidence: "ML_SPEC §14, §16.4; SYSTEM_SPEC §3.2, §3.8",
    formula: "\\Delta_w = p_{\\text{cal}}(y^* \\mid x) - p_{\\text{cal}}(y^* \\mid x_{\\text{mask}(w)})",
    jumpId: "aE",
    limitation: "Với PhoBERT, dấu gạch dưới tách từ được hiển thị thành khoảng trắng nên không phân biệt được dấu gạch dưới do người dùng tự gõ.",
  },
  {
    id: "qa-20",
    category: "Đánh giá đầu cuối",
    question: "Tại sao trong bảng E08 hiệu Precision tổng hợp (P1 − P0) là +4,21 pp nhưng khoảng tin cậy cặp lại ghi +2,16 pp?",
    keywords: ["4.21", "2.16", "paired", "precision", "abstention", "E08"],
    shortAnswer:
      "84,21% − 80,00% = +4,21 pp là hiệu của hai điểm ước lượng trên toàn bộ 30 sản phẩm, còn +2,16 pp [0,00; +5,82] là chênh lệch cặp tính đúng trên 29 sản phẩm mà cả P1 và P0 đều đưa ra ít nhất một nhận định.",
    detailedAnswer:
      "Theo ML_SPEC §17.4, khi một chính sách lọc bỏ bớt review dẫn tới abstention (1/30 sản phẩm ở P1 không còn nhận định nào đạt m_min = 2), tỷ số precision cho sản phẩm đó không xác định. Do vậy paired bootstrap chỉ ghép cặp trên tập giao 29 sản phẩm mà cả hai chính sách đều có nhận định, tránh cộng nhầm khác biệt do abstention vào chênh lệch precision.",
    evidence: "ML_SPEC §17.4; e08_endtoend_test.json (paired_intervals.spam.product.P1-P0.precision, products=29)",
    jumpId: "aN",
    limitation: "Mọi so sánh Precision đầu cuối phải đọc kèm tỷ lệ abstention (P0: 0%, P1: 3,33%, P*: 6,67%, P_rand: 7,50%).",
  },
];
