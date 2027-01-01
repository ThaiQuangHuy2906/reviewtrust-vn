export interface DefenseQaItem {
  readonly id: string;
  readonly category:
    | "Ngữ cảnh & Tổng quát hóa"
    | "Độ đo & Thống kê"
    | "Mô hình & Huấn luyện"
    | "Hiệu chỉnh & Độ vững"
    | "ReviewInsight & MatchGate"
    | "Đánh giá đầu cuối"
    | "Hệ thống, Đạo đức & Nhóm";
  readonly question: string;
  readonly keywords: readonly string[];
  readonly shortAnswer: string;
  readonly detailedAnswer: string;
  readonly evidence: string;
  readonly formula?: string;
  readonly jumpId: string;
  readonly jumpStep?: number;
  readonly appendixId?: string;
  readonly limitation: string;
}

export const DEFENSE_QA: readonly DefenseQaItem[] = [
  {
    id: "qa-01",
    category: "Ngữ cảnh & Tổng quát hóa",
    question: "Tại sao có thể tin kết quả Test 77,18% khi 99,3% dòng Test thuộc sản phẩm từng xuất hiện trong Train?",
    keywords: ["99.3%", "overlap", "chồng lấn", "held-out", "unseen product", "sản phẩm mới", "Test", "Row", "Group"],
    shortAnswer:
      "Kết quả Test 77,18% đáng tin cho mục tiêu đánh giá held-out reviews độc lập (mở 1 lần sau design-freeze), nhưng KHÔNG được diễn giải là hiệu năng trên sản phẩm hoàn toàn mới; tổng quát hóa sản phẩm mới được đánh giá bằng Group CV trên Train.",
    detailedAnswer:
      "Kiểm toán dữ liệu phát hiện 3.935/3.963 dòng Test (99,29%, 1.460/1.484 sản phẩm) dùng chung mã sản phẩm với Train (vì ViSpamReviews chia theo dòng bình luận). Nhóm tách bạch hai khái niệm: (1) tính độc lập khỏi chọn mô hình được bảo đảm bằng việc khóa cứng thiết kế tại design-freeze trước khi mở Test một lần duy nhất; (2) tính tổng quát hóa sang sản phẩm chưa thấy được đo riêng bằng gcv3_product trên 1.637 nhóm sản phẩm độc lập (M4 đạt 73,53% ± 1,91%, chỉ chênh −0,28 pp so với Row CV 73,81%).",
    evidence: "DATA_FACTS.json (overlap_with_train); rq1_cv.json; m4_group_cv.json; e03_guard_test.json",
    jumpId: "s04",
    jumpStep: 1,
    appendixId: "aA",
    limitation: "Vì không thay đổi split gốc của benchmark ViSpamReviews (DATA_SPEC §4), Test chính thức không đo trực tiếp unseen-product generalization.",
  },
  {
    id: "qa-02",
    category: "Ngữ cảnh & Tổng quát hóa",
    question: "Sự khác biệt giữa Row holdout và Product-Group holdout là gì? Có bằng chứng label leakage hay model memorization không?",
    keywords: ["row cv", "group cv", "product group", "memorization", "học thuộc", "leakage", "D-23", "N16"],
    shortAnswer:
      "Row holdout cho phép review của cùng một sản phẩm nằm ở cả Train và Val, còn Product-Group holdout (D-23) tách trọn cụm sản phẩm dùng chung mô tả sang một phía. Chồng lấn sản phẩm KHÔNG tự chứng minh label leakage hay memorization; bằng chứng Row − Group (+0,96 pp, p = 0,200) chưa đủ để khẳng định M5 học thuộc.",
    detailedAnswer:
      "Trong Train có 1.684 sản phẩm nhưng 25 cụm dùng chung văn bản mô tả mẫu (tối đa 19 sản phẩm/mô tả), nên nhóm gom thành phần liên thông D-23 ra 1.637 nhóm độc lập trước khi chia gcv3_product. Trên hai seed {13, 2026}, M5 − M4 đạt +1,26 pp [0,48; 2,01] (p = 0,002) ở cv3_row và +0,30 pp [−1,08; +1,71] (p = 0,673) ở gcv3_product; hiệu difference-of-gains (Row − Group) là +0,96 pp [−0,54; +2,45] (p = 0,200, CI chứa 0). Ngoài ra, phép thử tráo ngữ cảnh N16 (10.507 dòng gold NO-SPAM, OOF gcv3_product seed 42) chỉ đổi decision_state ở 60 dòng (0,571%), phản ánh độ nhạy thấp trước phép tráo này chứ không chứng minh rò rỉ nhãn.",
    evidence: "ML_SPEC §5, §7.6; D-23; rq1_cv.json; context_probe.json",
    jumpId: "s05",
    jumpStep: 0,
    appendixId: "aI",
    limitation: "Mô tả ViSpamReviews được thu thập sau khi review được viết (DATA_SPEC §7) và không có mốc thời gian từng review trong corpus gốc.",
  },
  {
    id: "qa-03",
    category: "Độ đo & Thống kê",
    question: "Vì sao Macro-F1 là độ đo chính của ReviewGuard mà không dùng Accuracy hay Weighted-F1?",
    keywords: ["accuracy", "weighted-f1", "macro-f1", "mất cân bằng", "M0", "imbalance", "SPAM-1"],
    shortAnswer:
      "Dữ liệu lệch lớp nặng (trên Test: 73,45% NO-SPAM, chỉ 1,36% SPAM-1; trên Train: 73,56% NO-SPAM, 1,48% SPAM-1). Baseline lớp đa số M0 đạt 73,45% Accuracy và 62,21% Weighted-F1 dù bỏ sót 100% spam, còn Macro-F1 phơi bày ngay ở 21,17%.",
    detailedAnswer:
      "Accuracy và Weighted-F1 đều gán trọng số theo tần suất lớp nên bị lớp đa số NO-SPAM (2.911/3.963 mẫu Test) chi phối. Macro-F1 lấy trung bình đều F1 của cả 4 lớp (trọng số 1/4 mỗi lớp), buộc mô hình phải xử lý tốt cả lớp hiếm SPAM-1 (54 mẫu Test) và SPAM-2 (309 mẫu Test). Nhóm cũng đối chiếu mã nguồn notebook của tác giả ViSpamReviews và xác nhận kết quả công bố dùng đúng sklearn f1_score(labels=[0,1,2,3], average='macro').",
    evidence: "ML_SPEC §1.1–§1.3; DATA_FACTS.json; e03_guard_test.json (M0 Acc 73,45%, Weighted-F1 62,21%, Macro-F1 21,17%)",
    formula: "\\text{Macro-F1} = \\frac{1}{4}\\sum_{c=0}^{3}\\frac{2\\,\\text{TP}_c}{2\\,\\text{TP}_c + \\text{FP}_c + \\text{FN}_c}",
    jumpId: "s05",
    jumpStep: 1,
    appendixId: "aH",
    limitation: "Do Test chỉ có 54 mẫu SPAM-1, mỗi 1 ca dự đoán lệch làm Recall SPAM-1 thay đổi tới 1,85 điểm phần trăm và làm khoảng tin cậy Wilson rộng.",
  },
  {
    id: "qa-04",
    category: "Ngữ cảnh & Tổng quát hóa",
    question: "Vì sao chọn M4 triển khai thay vì M5? Quyết định này diễn ra trước hay sau khi mở tập Test?",
    keywords: ["M4", "M5", "promote", "D-116", "chronology", "trước test", "sau test", "chọn mô hình"],
    shortAnswer:
      "M4 được chọn triển khai TRƯỚC khi mở Dev và Test tại quyết định D-116 (Gate G2) vì M5 không đạt tiêu chí thăng hạng đăng ký trước trên Train CV (ML_SPEC §7.4). Kết quả Test (M4 77,18% vs M5 75,58%) chỉ là xác nhận hậu nghiệm sau design-freeze.",
    detailedAnswer:
      "Tiêu chí thăng hạng D-116 đòi hỏi M5 phải vượt M4 ≥ +1,00 pp Macro-F1 trên cả cv3_row lẫn gcv3_product (trung bình 3 seed) và không làm giảm quá 3,00 pp F1 ở SPAM-1 hay SPAM-2. Thực đo trên Train CV 3 seed trước Test: M5 chỉ nhỉnh +0,38 pp trên cv3_row (< +1,00 pp), giảm −0,93 pp trên gcv3_product (< +1,00 pp), và SPAM-2 trên gcv3_product giảm −3,31 pp (vượt biên bảo vệ −3,00 pp). Đồng thời M4 + I2 đáp ứng ngân sách CPU Linux 2 vCPU / 4 GiB (p95 13,60 s ≤ 20 s, peak RSS 2,73 GiB ≤ 3,6 GiB). M5 vẫn được giữ trong Test registry duy nhất để đối chứng RQ1.",
    evidence: "rq1_cv.json (promotion_cv_inputs); D-116; insight_runtime_cpu_d113_20261208.json; e03_guard_test.json",
    jumpId: "s09",
    jumpStep: 1,
    appendixId: "aI",
    limitation: "Kết luận áp dụng cho M5 với bộ mã hóa mô tả đóng băng cache; biến thể fine-tune đồng thời hai encoder (M5-ft) vượt ngân sách GPU học kỳ.",
  },
  {
    id: "qa-05",
    category: "Ngữ cảnh & Tổng quát hóa",
    question: "Thống kê 3-seed dùng cho promotion (+0,38 pp / −0,93 pp) khác gì với bootstrap 2-seed (+1,26 pp / +0,30 pp)?",
    keywords: ["0.38", "-0.93", "1.26", "0.30", "promotion", "pooled", "bootstrap", "seed 42", "2 seed", "3 seed"],
    shortAnswer:
      "Hai con số dùng hai cách tổng hợp khác nhau cho hai mục đích khác nhau: promotion (D-116) lấy trung bình điểm Macro-F1 của 3 seed {13, 42, 2026}, còn kiểm định RQ1 gộp xác suất OOF của 2 seed {13, 2026} (tách seed 42 từng dùng chọn LR) rồi mới argmax và chạy product-cluster bootstrap.",
    detailedAnswer:
      "Trên Train CV, seed 42 được dùng để chọn learning rate của M4 và M5 nên có selection bias (ở seed 42, M4 đạt 74,84% / 75,11%, cao hơn M5 73,92% / 72,09%). Vì vậy: (1) Quy tắc promotion D-116 dùng trung bình điểm 3 seed: M5 − M4 = +0,38 pp (cv3_row) và −0,93 pp (gcv3_product); độ giảm của M5 từ cv3_row sang gcv3_product trên trung bình 3 seed là 0,725939 − 0,741859 = −0,015920 (−1,5920 pp → làm tròn −1,59 pp); (2) Kiểm định suy luận RQ1 tách seed 42 và gộp xác suất OOF của 2 seed {13, 2026} trước khi argmax và chạy product-cluster bootstrap (không khẳng định là ước lượng unbiased tuyệt đối vì thiết kế tổng thể vẫn phát triển trên cùng Train): M5 − M4 = +1,26 pp (cv3_row, p = 0,002) và +0,30 pp (gcv3_product, p = 0,673). (Phụ lục kiểm tra thêm 3-seed pooled bootstrap cho +0,23 pp p = 0,574 và −0,86 pp p = 0,101.) Hai con số không được dùng thay thế cho nhau.",
    evidence: "rq1_cv.json (promotion_cv_inputs vs rq1_bootstrap & secondary_three_seed); ML_SPEC §7.4–§7.5",
    jumpId: "s09",
    jumpStep: 0,
    appendixId: "aI",
    limitation: "Cả hai cách tính đều cho cùng hướng kết luận trên Group CV: không có bằng chứng M5 vượt M4 trên sản phẩm chưa thấy.",
  },
  {
    id: "qa-06",
    category: "Ngữ cảnh & Tổng quát hóa",
    question: "Vì sao Group CV có khoảng tin cậy chứa 0? Không có ý nghĩa thống kê có chứng minh M4 và M5 tương đương không?",
    keywords: ["CI chứa 0", "tương đương", "equivalence", "non-significant", "0.673", "power", "gcv3_product"],
    shortAnswer:
      "Tuyệt đối KHÔNG. Khoảng tin cậy chứa 0 ([−1,08; +1,71] pp, p = 0,673) chỉ nói rằng chưa đủ bằng chứng để bác bỏ giả thuyết không khác biệt trên 1.637 nhóm sản phẩm, KHÔNG chứng minh M4 và M5 tương đương nhau.",
    detailedAnswer:
      "Khi tách cụm theo nhóm sản phẩm, phương sai liên cụm lớn hơn chia dòng và hiệu ứng ngữ cảnh bị nhiễu bởi mô tả dài/không đồng nhất giữa các sản phẩm mới (đặc biệt trên Tiki), làm khoảng tin cậy mở rộng tới [−1,08; +1,71] pp. Để chứng minh tương đương cần thiết kế kiểm định tương đương (TOST) với biên tương đương định trước; trong nghiên cứu này nhóm chỉ kết luận đúng phạm vi bằng chứng là chưa chứng minh được lợi ích tổng quát hóa của M5.",
    evidence: "rq1_cv.json (m5_minus_m4_gcv3_product); ML_SPEC §7.5, §12.1",
    jumpId: "s09",
    jumpStep: 0,
    appendixId: "aI",
    limitation: "Lớp hiếm SPAM-1 (211 dòng Train) góp phần lớn vào độ rộng khoảng tin cậy của Macro-F1 khi tái lấy mẫu theo cụm sản phẩm.",
  },
  {
    id: "qa-07",
    category: "Độ đo & Thống kê",
    question: "Vì sao ở kiểm định C2 (M5 − M4 trên Test), cận trên 95% CI hơi âm (−0,0027 pp) nhưng p_holm = 0,0500 vẫn kết luận không có ý nghĩa?",
    keywords: ["C2", "0.0500", "p_holm", "CI", "sát 0", "quantile", "bootstrap", "significant"],
    shortAnswer:
      "Do quy tắc quyết định nghiêm ngặt đăng ký trước là p_holm < 0,05 (0,0500 không nhỏ hơn 0,05), còn cận trên CI hơi âm (−0,0027 pp, làm tròn −0,00 pp) xuất phát từ nội suy tuyến tính phân vị 97,5% trên đúng 50/2.000 lượt bootstrap ≥ 0.",
    detailedAnswer:
      "Trong e04_guard_stats.json (B = 2.000 lượt bootstrap), hiệu quan sát chưa làm tròn C2 (M5 − M4, seed 42 Test) = 0,75582606 − 0,77180109 = −0,01597503 (−1,5975 pp → làm tròn chuẩn −1,60 pp; khác với độ giảm Train CV 3 seed của M5 là −1,5920 pp → −1,59 pp). Có đúng 50/2.000 lượt bootstrap cho hiệu ≥ 0, nên p_raw = 2 × (50 / 2.000) = 0,0500 và sau Holm (so với C1 p = 0,0010) giữ p_holm = 0,0500. Với np.quantile(..., 0.975, method='linear') trên 2.000 điểm, vị trí phân vị 97,5% nằm giữa điểm thứ 1.950 (âm nhẹ) và 1.951 (≥ 0), tạo cận trên −0,0000265 (−0,0027 pp). Quy tắc chính thức trong code là p_value_holm < 0,05 nên significant = false. Quan trọng hơn, ước lượng nằm âm (ngược chiều giả thuyết M5 tốt hơn M4).",
    evidence: "e04_guard_stats.json (primary_comparisons.C2); src/reviewtrust/evaluation/bootstrap.py",
    jumpId: "aJ",
    appendixId: "aJ",
    limitation: "Nằm đúng biên 0,0500 cho thấy độ nhạy nhỏ với kích thước B = 2.000; nhưng về hướng hiệu ứng, dữ liệu Test hoàn toàn không ủng hộ M5 > M4.",
  },
  {
    id: "qa-08",
    category: "Độ đo & Thống kê",
    question: "Model selection bias trong nghiên cứu là gì? Phạm vi dùng tập Dev khác nhau thế nào giữa M4/M5, R1, ReviewInsight và MatchGate?",
    keywords: ["selection bias", "Dev", "Test", "R1", "MatchGate", "ReviewInsight", "design-freeze", "protocol"],
    shortAnswer:
      "Chọn siêu tham số (C, LR, backbone B*, hàm loss) trên cùng outer folds Train CV tạo thiên lệch lạc quan nhẹ (selection bias) trên điểm CV; ước lượng sạch nằm ở tập Test mở một lần sau freeze. Mỗi nhánh có giao thức Dev tách biệt và ghi nhận tường minh.",
    detailedAnswer:
      "Cụ thể: (1) ReviewGuard chính (M4/M5) chỉ phát triển trên Train CV (inner 10% early stopping); ViSpamReviews Dev (1.589 dòng, chỉ có 17 SPAM-1) mở đúng 1 lần sau design-freeze để fit nhiệt độ T; (2) Ngoại lệ duy nhất là R1 tái lập công thức early stopping trên Dev của tác giả nhưng bị cấm tham gia mọi quyết định thiết kế; (3) ReviewInsight I2 chọn LR/τ trên UIT-ViSD4SA Dev (1.112 dòng) và chọn runtime I2 trên VietTrust-Eval Dev (10 SP, N15); (4) MatchGate chốt chính sách display_only trên 5 SP Eval Dev (N19) trước insight-freeze.",
    evidence: "ML_SPEC §2, §5.4, §8–§10, §16–§17; reproducibility/freeze.md; AGENTS.md quy tắc 9–11",
    jumpId: "s05",
    jumpStep: 2,
    appendixId: "aJ",
    limitation: "Nested CV đầy đủ cho toàn bộ 39 lượt sàng lọc Transformer vượt ngân sách GPU, nên nhóm ghi nhận tường minh selection bias ở CV và kiểm chứng độc lập trên Test.",
  },
  {
    id: "qa-09",
    category: "Mô hình & Huấn luyện",
    question: "Vì sao giữ Cross-Entropy chuẩn (L0) mà không chọn trọng số cân bằng (L1) hay hiệu chỉnh logit (L2)?",
    keywords: ["Cross-Entropy", "L0", "L1", "L2", "class weight", "logit adjustment", "imbalance", "D-103"],
    shortAnswer:
      "Trên cùng cv3_row (PhoBERT-base), cả L1 (74,02%, −0,82 pp) và L2 (73,74%, −1,10 pp) đều thấp hơn plain Cross-Entropy L0 (74,84%), làm giảm cả F1 của SPAM-1 lẫn SPAM-2 và tăng NLL.",
    detailedAnswer:
      "Trên tập Train cv3_row (seed 42), cả trọng số lớp cân bằng L1 (Macro-F1 74,02%, NLL 0,3334, Accuracy 89,11%) lẫn hiệu chỉnh logit L2 với τ = 1 (Macro-F1 73,74%, NLL 0,3977, Accuracy 89,05%) đều có Macro-F1 và Accuracy thấp hơn, NLL cao hơn L0 (Macro-F1 74,84%, NLL 0,2994, Accuracy 90,14%), đồng thời giảm F1 của cả NO-SPAM, SPAM-1 và SPAM-2. Theo quy tắc D-103 đã đăng ký trước, ứng viên muốn thay L0 phải thắng lớn hơn max(0,50 pp, SD_L0 = 1,10 pp). Không ứng viên nào đạt nên nhóm giữ L0 và áp dụng Temperature Scaling sau freeze để hiệu chỉnh xác suất.",
    evidence: "loss_study.json (N04, D-103); ML_SPEC §7.2–§7.3",
    formula: "L_2(z, y) = -\\log\\frac{\\exp(z_y + \\tau\\log\\pi_y)}{\\sum_k \\exp(z_k + \\tau\\log\\pi_k)},\\quad \\tau = 1",
    jumpId: "s07",
    jumpStep: 2,
    appendixId: "aG",
    limitation: "Hai hàm loss mở rộng L3 (Focal) và L4 (bounded sqrt weights) thuộc bậc Extension và chưa chạy trong ngân sách GPU học kỳ.",
  },
  {
    id: "qa-10",
    category: "Mô hình & Huấn luyện",
    question: "PhoBERT biểu diễn review tiếng Việt như thế nào? Masked Mean Pooling có vai trò gì so với CLS/pooler_output?",
    keywords: ["PhoBERT", "RDRSegmenter", "Masked Mean Pooling", "CLS", "pooler_output", "whole-word", "token"],
    shortAnswer:
      "Văn bản chuẩn hóa project_light_v2 được tách từ ghép tiếng Việt bằng RDRSegmenter (ví dụ 'màn_hình'), cắt nguyên đơn vị từ trong giới hạn 256 token BPE rồi đi qua 12 tầng PhoBERT-base. Masked Mean Pooling lấy trung bình các token nội dung (bỏ <s>, </s>, <pad>) để tổng hợp tín hiệu đều trên toàn câu.",
    detailedAnswer:
      "Khác với R1 (dùng pooler_output tại token <s> và giới hạn 100 token trên văn bản đã xóa stopword), M4 giữ nguyên dấu câu, từ phủ định và emoji trong giới hạn 256 token, không cắt ngang từ ghép khi gặp giới hạn độ dài, rồi dùng Masked Mean Pooling trên content_mask m_i = a_i ∧ ¬s_i. Vector 768 chiều sau đó đi qua tầng chiếu Linear(768→256) → LayerNorm → GELU → Dropout(0,2) → Linear(256→4) (tổng 135.196.676 tham số).",
    evidence: "src/reviewtrust/models/neural.py (masked_mean, M4Model); ML_SPEC §6.1",
    formula: "h_r = \\frac{\\sum_{i=1}^{N} m_i H_i}{\\max(1, \\sum_{i=1}^{N} m_i)},\\quad m_i = a_i \\land \\neg s_i",
    jumpId: "s06",
    jumpStep: 0,
    appendixId: "aE",
    limitation: "Phụ thuộc vào bộ tách từ Java VnCoreNLP RDRSegmenter nên nhạy hơn với văn bản tiếng Việt mất dấu hoàn toàn.",
  },
  {
    id: "qa-11",
    category: "Mô hình & Huấn luyện",
    question: "Cơ chế hợp nhất ngữ cảnh (context fusion) trong M5 hoạt động chính xác như thế nào?",
    keywords: ["M5", "ContextTrust", "attention", "fusion", "1057", "frozen", "cache", "window", "copy_containment"],
    shortAnswer:
      "M5 khởi tạo mới hoàn toàn nhánh review từ PhoBERT pretrained, đóng băng encoder mô tả để cache sẵn tối đa K = 4 cửa sổ 254 token, chiếu cả hai sang 256 chiều, dùng softmax scaled dot-product attention (chia √256 = 16) tạo tổ hợp có trọng số d = D^T α thuộc bao lồi các cửa sổ hợp lệ (α_k ≥ 0, Σ α_k = 1), rồi ghép 6 khối thành vector 1.057 chiều.",
    detailedAnswer:
      "Cụ thể trong src/reviewtrust/models/neural.py: (1) nhánh review tạo r ∈ ℝ^256 (huấn luyện đầy đủ); (2) 1.637 mô tả Train được mã hóa sẵn bằng PhoBERT pretrained đóng băng thành 3.402 cửa sổ (chính sách half-up khi J > 4) rồi qua tầng chiếu mô tả có huấn luyện thành d_j ∈ ℝ^256; (3) trọng số chú ý α = softmax(D r / 16) với padding che bằng −∞ cho d = D^T α ∈ ℝ^256; (4) ghép [r; d; |r − d|; r ⊙ d; c ∈ ℝ^32; s ∈ ℝ^1] ∈ ℝ^1057 qua Linear(1057→256) → LN → GELU → Dropout(0,3) → Linear(256→4) (135.665.828 tham số huấn luyện).",
    evidence: "src/reviewtrust/models/neural.py (M5Model); ML_SPEC §6.2–§6.3; description_cache.json",
    formula: "z_{\\text{fuse}} = [r;\\; d;\\; |r - d|;\\; r \\odot d;\\; c;\\; s] \\in \\mathbb{R}^{1057}",
    jumpId: "s06",
    jumpStep: 2,
    appendixId: "aF",
    limitation: "Encoder mô tả bị đóng băng để vừa GPU 8 GiB nên không thể thích nghi ngữ nghĩa miền cho các mô tả thông số kỹ thuật dài trên Tiki.",
  },
  {
    id: "qa-12",
    category: "Mô hình & Huấn luyện",
    question: "Early stopping dựa trên metric nào? Vì sao final refit dùng final_epochs = 2 và learning curves cho thấy overfitting ra sao?",
    keywords: ["early stopping", "stop_nll", "final_epochs", "epoch 2", "overfitting", "learning curve", "AdamW", "warmup"],
    shortAnswer:
      "Early stopping theo dõi stop_nll trên tập con 10% tách nội bộ từ từng train-fold (patience = 2, không chạm Dev). Đường trung bình 9 lượt cv3_row của M4 và M5 chạm đáy tại epoch 2 (7/9 lượt M4 và 6/9 lượt M5 đạt đáy ở ep 2, số còn lại ở ep 3) rồi bật tăng ở ep 3–4 khi train loss vẫn giảm, nên trung vị khóa final_epochs = 2.",
    detailedAnswer:
      "Theo learning_curves.json (M4_cv3_row, trung bình 9 lượt 3 fold × 3 seed, AdamW lr = 2e-5, weight decay 0,01, linear warmup 10%, effective batch 16): train loss giảm đều 0,5567 → 0,3064 → 0,2237 → 0,1635, nhưng inner stop_nll đạt đáy 0,3275 ở epoch 2 rồi tăng lên 0,3448 (epoch 3) và 0,3941 (epoch 4), cho thấy dấu hiệu overfitting rõ rệt (Ep 5 chỉ còn 2/9 lượt M4 và 3/9 lượt M5 sống sót sau patience = 2 nên biểu đồ lọc theo Ep 1–4 cân bằng tránh survivorship bias). Trung vị 9 giá trị best_epoch của M4 là 2 ([2,2,2,2,2,2,2,3,3]) và của M5 cũng là 2 ([2,2,2,2,2,2,3,3,3]), nên refit trên toàn bộ 14.284 dòng Train chạy cố định 2 epoch không cần mở Dev.",
    evidence: "learning_curves.json; ML_SPEC §7.1, §7.3; e01_refit.json",
    jumpId: "s07",
    jumpStep: 0,
    appendixId: "aG",
    limitation: "Refit toàn Train chạy cố định 2 epoch dựa trên trung vị CV nên không có tập dừng riêng khi refit (đổi lại giữ Dev sạch tuyệt đối cho calibration).",
  },
  {
    id: "qa-13",
    category: "Hiệu chỉnh & Độ vững",
    question: "Temperature Scaling có đổi argmax không? Vì sao lại đổi routing? Giảm ECE có bảo đảm từng dự đoán đều đáng tin không?",
    keywords: ["temperature", "calibration", "ECE", "NLL", "argmax", "routing", "MIXED_EVIDENCE", "Dev", "Test"],
    shortAnswer:
      "Với T > 0, chia logit cho T bảo toàn 100% argmax (Macro-F1 giữ nguyên 77,18%), nhưng T = 1,212031 làm mềm phân phối nên có thể kéo p_NO qua ranh giới 50% và chuyển routing sang MIXED_EVIDENCE. Giảm ECE là cải thiện cấp tập dữ liệu, KHÔNG bảo đảm từng dự đoán đơn lẻ hay dưới domain shift.",
    detailedAnswer:
      "Khớp một tham số vô hướng T = 1,212031 trên Dev (1.589 dòng, fp32) giúp giảm Test ECE15_top 68,7% (0,0356 → 0,0112), ECE15_q (0,0358 → 0,0159) và NLL (0,2845 → 0,2739). Vì routing_v1 kiểm tra điều kiện q = 1 − p_NO > 0,50 khi argmax = NO-SPAM, làm mềm xác suất đã chuyển 2 dòng biên trên Dev từ NO_SPAM_TOP sang MIXED_EVIDENCE. Tuy nhiên biểu đồ trên Dev là in-sample, một số bin thưa ở dải trung gian trên Test vẫn có độ lệch, và chất lượng calibration sẽ suy giảm khi chuyển sang miền hoặc thời điểm khác (như Live 2026).",
    evidence: "calibration.json (E02); e03_guard_test.json (M4 raw vs calibrated); ML_SPEC §8",
    formula: "p_k(x) = \\frac{\\exp(z_k / T)}{\\sum_{j=0}^{3} \\exp(z_j / T)},\\quad T = 1{,}212031 > 0",
    jumpId: "s10",
    jumpStep: 1,
    appendixId: "aK",
    limitation: "Temperature Scaling dùng một tham số chung nên không sửa được lệch hiệu chỉnh cục bộ theo từng lớp hiếm SPAM-1/SPAM-2.",
  },
  {
    id: "qa-14",
    category: "Hiệu chỉnh & Độ vững",
    question: "Vì sao văn bản tiếng Việt không dấu làm M4 giảm tới −32,31 điểm phần trăm và làm sao khắc phục?",
    keywords: ["không dấu", "diacritics", "E05", "robustness", "ViSoBERT", "RDRSegmenter", "nhiễu"],
    shortAnswer:
      "Thực đo ma trận nhầm lẫn E05 cho thấy 86,4% mức sụt −32,31 pp đến từ SPAM-1 về 0% (40/54 → NO-SPAM) và SPAM-2 còn 13,3% (263/309 → NO-SPAM), cùng 219 dòng NO-SPAM bị đẩy sang SPAM-3. Giả thuyết giải thích (chưa chạy ablation tách riêng) là PhoBERT phụ thuộc mạnh vào từ vựng và tách từ có dấu RDRSegmenter; ViSoBERT giảm ít hơn (−22,11 pp).",
    detailedAnswer:
      "Trong kiểm định độ vững E05 (tách hai thước đo): trên đủ 3.963 mẫu Test (Δ Macro-F1), xóa toàn bộ dấu làm M4 giảm từ 77,18% xuống 44,87% (−32,31 pp), BamiBERT −27,41 pp, còn ViSoBERT −22,11 pp (đạt 51,26%). Trong khi đó, lỗi dấu câu/khoảng trắng (−1,24 pp) và teencode (−0,98 pp) ảnh hưởng nhẹ; phép kéo dài ký tự đo riêng bằng Δ NO-SPAM Recall trên 2.911 mẫu chỉ giảm −0,17 pp. Hướng khắc phục ưu tiên từ E06 là tăng cường dữ liệu bỏ dấu có kiểm soát khi huấn luyện hoặc tích hợp bộ khôi phục dấu có kiểm chứng.",
    evidence: "e03_guard_test.json (robustness); ML_SPEC §11; E06_ERROR_ANALYSIS_VI.md",
    jumpId: "s11",
    jumpStep: 0,
    appendixId: "aO",
    limitation: "Phép biến đổi E05 bỏ dấu 100% toàn bộ văn bản là kịch bản cực đoan, nặng hơn tỷ lệ thiếu dấu từng phần trong thực tế.",
  },
  {
    id: "qa-15",
    category: "Hiệu chỉnh & Độ vững",
    question: "Vì sao kết quả trên VietTrust-Live 2026 (37,63%) thấp hơn nhiều so với Test chính thức (77,18%)?",
    keywords: ["VietTrust-Live", "RQ3c", "Anchor", "2026", "domain shift", "temporal shift", "ngắn", "kappa"],
    shortAnswer:
      "Live 2026 là đánh giá chẩn đoán mô tả trên 178 dòng Tiki mới, bị tác động đồng thời bởi nhiều yếu tố: lệch quy chuẩn gán nhãn trên tập neo Anchor, tỷ lệ câu siêu ngắn ≤ 5 từ cao (67/178, acc 44,78%), vắng SPAM-1 (support = 0), chỉ một sàn Tiki và κ nội bộ thấp (0,236), nên không phân rã thành tỷ trọng nhân quả.",
    detailedAnswer:
      "Nhóm đối chiếu 4 mốc dữ liệu khác nhau: Test 2021 (77,18%), Anchor nhãn corpus (76,45%), Anchor nhãn nhóm (56,69%) và Live Tiki 2026 (37,63%). Lưu ý minh bạch quy trình gán nhãn A06 (D-119, D-120): SV1 gán độc lập, SV2 rà nháp AI local, và các bất đồng được thống nhất từ đề xuất AI đã hai thành viên duyệt. Trên 125/167 mẫu Anchor đồng thuận với corpus, M4 đạt Accuracy 94,40%; trong 42 ca bất đồng có 37 ca dịch chuyển corpus SPAM-1/2/3 → team NO-SPAM (kiểm mẫu định tính 10 ca SPAM-3 độ tự tin cao cho thấy 6/10 có đệm nhận xu và 3/10 lặp ký tự). Trên Live v1, 35/49 lỗi là NO-SPAM bị xếp SPAM-3, tập trung ở câu ≤ 5 từ (44,78% vs 92,59% ở câu 6–20 từ).",
    evidence: "DATA_SPEC §15–§16; e03_guard_test.json (rq3c); e06_error_analysis.json",
    jumpId: "s11",
    jumpStep: 1,
    appendixId: "aO",
    limitation: "Cỡ mẫu nhỏ (178 dòng, 16 SP Tiki) và κ nội bộ thấp (0,236) nên RQ3c chỉ dùng chẩn đoán mô tả, không chạy kiểm định giả thuyết.",
  },
  {
    id: "qa-16",
    category: "ReviewInsight & MatchGate",
    question: "ReviewInsight (I2) khác ReviewGuard (M4) ở công thức bài toán và hàm mục tiêu nào? Giới hạn chuyển miền của I2 ra sao?",
    keywords: ["ReviewInsight", "I2", "multi-label", "multi-class", "Sigmoid", "BCE", "domain shift", "chuyển miền", "Precision", "Recall"],
    shortAnswer:
      "ReviewGuard dùng Softmax chuyển logits thành phân bố xác suất tổng bằng 1 rồi dùng argmax chọn 1 nhãn dự đoán (Cross-Entropy), còn ReviewInsight I2 dùng 30 đầu ra Sigmoid sinh điểm xác suất từng cặp rồi áp ngưỡng τ = 0,50 để kích hoạt (BCEWithLogitsLoss trên cùng biểu diễn PhoBERT). Khi chuyển từ điện thoại sang sàn TMĐT, Precision giảm −8,35 pp (86,75% → 78,41%, tính từ số gốc) còn Recall sụt −24,97 pp (81,62% → 56,65%).",
    detailedAnswer:
      "UIT-ViSD4SA có tới 515 dòng Train mang ≥ 2 cực tính trên cùng một khía cạnh (ví dụ vừa khen vừa chê pin), nên nhóm mô hình hóa bằng 30 đầu ra Sigmoid nhị phân dùng chung biểu diễn PhoBERT (PhoBERT-base → Masked Mean Pooling → Dropout(0,1) → Linear(768, 30), BCEWithLogitsLoss, lr = 5e-5, kích hoạt mọi cặp có p ≥ τ = 0,50 trên UIT Dev; không giả định các nhãn độc lập về mặt thống kê). Trên sàn TMĐT đa sản phẩm (214 review gold NO-SPAM), bằng chứng định lượng E06/E07 cho thấy SER&ACC (85,60%), DESIGN (79,77%) và PRICE (75,00%) chuyển miền tốt, còn FEATURES (−36,71 pp), PERFORMANCE (−31,71 pp) và lớp hiếm STORAGE (0%) tụt mạnh. Giả thuyết cần kiểm chứng (chưa có ablation tách riêng từ vựng và cấu trúc câu): do I2 chỉ học từ điện thoại nên gặp khác biệt từ vựng và cách diễn đạt khía cạnh ngoài miền điện thoại. Ngoài danh mục 'Điện Thoai - Máy Tính', UI luôn bật cảnh báo ASPECT_MODEL_UNVALIDATED_CATEGORY.",
    evidence: "src/reviewtrust/models/neural.py (InsightModel); e07_insight_test.json; e06_error_analysis.json; D-21",
    formula: "\\mathcal{L}_{\\text{I2}} = -\\frac{1}{30}\\sum_{j=1}^{30}\\big[y_j\\log\\sigma(z_j) + (1-y_j)\\log(1-\\sigma(z_j))\\big]",
    jumpId: "s13",
    jumpStep: 0,
    appendixId: "aL",
    limitation: "I2 chỉ được huấn luyện trên dữ liệu smartphone UIT-ViSD4SA và chưa kiểm định định lượng ngoài danh mục Điện Thoai - Máy Tính.",
  },
  {
    id: "qa-17",
    category: "ReviewInsight & MatchGate",
    question: "MatchGate có phải mô hình ML không? Vì sao khóa ở display_only và khác gì với kết quả lọc chủ động −7,04 pp?",
    keywords: ["MatchGate", "relevance_v1", "display_only", "active", "counterfactual", "N19", "E09", "FRR", "Swap"],
    shortAnswer:
      "Không, MatchGate là bộ luật tất định theo danh sách loại sản phẩm (product_types_v1.yaml). Nhóm khóa display_only tại cổng Dev N19 vì tỷ lệ báo nhầm FRR = 5,56% (3/54) vượt trần ≤ 5% dù Swap Recall đạt 38,46%. Con số −7,04 pp ở E09 là thí nghiệm giả định (counterfactual active mode), không phải hành vi runtime.",
    detailedAnswer:
      "MatchGate nhận diện loại sản phẩm mục tiêu từ tên/mô tả (loại cụm quà tặng 'tặng', 'kèm', 'quà', '+') rồi kiểm tra mâu thuẫn loại sản phẩm khác hoặc khía cạnh bất khả thi (ví dụ màn hình 4K trên tai nghe). Cổng N19 trên 5 sản phẩm Dev (78 mục) yêu cầu đồng thời FRR ≤ 5% và Swap Recall ≥ 30% để bật active; do FRR = 5,56% vượt trần nên khóa display_only (D-114). Tách biệt với quyết định Dev đó, kiểm tra độc lập Test E09 ghi nhận Natural FRR 1,21% (3/247), Swap Precision 85,19%, Swap Recall 25,84% (23/89), và trong kịch bản giả định bật active (P1+R vs P1 trên bộ chèn 89 ca tráo), tỷ lệ bằng chứng sai sản phẩm giảm −7,04 pp [−10,74; −3,47].",
    evidence: "PROJECT_SPEC §6.2; ML_SPEC §17.7; D-113, D-114; matchgate_dev_d113_20261208.json; e09_matchgate_test.json",
    jumpId: "s13",
    jumpStep: 2,
    appendixId: "aM",
    limitation: "66/89 ca tráo trên VietTrust-Swap bị bỏ sót chủ yếu do không nêu tên loại SP hay khía cạnh mâu thuẫn (37 NO_SIGNAL, 15 COMPATIBLE_ASPECT).",
  },
  {
    id: "qa-18",
    category: "Đánh giá đầu cuối",
    question: "Hai review ủng hộ (m_min = 2) có chứng minh chất lượng thực tế của sản phẩm không? Vì sao chọn m_min = 2?",
    keywords: ["m_min", "2 đánh giá", "support", "chất lượng", "LOW_SUPPORT", "aggregate_v1", "ngưỡng"],
    shortAnswer:
      "Không. Số review ủng hộ chỉ cho biết có ít nhất 2 đánh giá trong tập đầu vào cùng nêu một khía cạnh, KHÔNG phải bằng chứng thống kê về chất lượng thực tế của sản phẩm. Ngưỡng m_min = 2 là sàn tối thiểu tránh biến một ý kiến đơn lẻ thành kết luận đại diện.",
    detailedAnswer:
      "Theo aggregate_v1 (PROJECT_SPEC §6.3), nếu dùng m_min = 1 thì một câu nhận xét đơn lẻ (hoặc một lỗi nhận diện đơn lẻ của I2) lập tức trở thành Điểm mạnh/Điểm yếu (độ nhạy trong e08_endtoend_test.json cho thấy m_min = 1 tăng mạnh số claim hiển thị nhưng giảm độ tin cậy); ngược lại m_min = 3 làm bỏ trống quá nhiều sản phẩm cỡ nhỏ (như bộ 10–15 review). Do đó m_min = 2 cân bằng Precision và Abstention, đồng thời hệ thống tự gắn nhãn LOW_SUPPORT khi tổng support < 5 và chỉ hiện tỷ lệ phần trăm khi support ≥ 10.",
    evidence: "PROJECT_SPEC §6.3; src/reviewtrust/aggregation/aggregate.py; e08_endtoend_test.json (support_sensitivity)",
    jumpId: "s14",
    jumpStep: 1,
    appendixId: "aM",
    limitation: "Kiểm toán E06 ghi nhận 9/12 nhận định chưa đủ cơ sở của P1 xảy ra ngay tại ranh giới m_min = 2 (khi 1 câu sai đẩy đếm từ 1 lên 2).",
  },
  {
    id: "qa-19",
    category: "Đánh giá đầu cuối",
    question: "Vì sao đánh giá đầu cuối E08 dùng hai chuẩn tham chiếu (C* spam và C*_rel match)? Kết quả Recall khác nhau ra sao?",
    keywords: ["C*", "C*_rel", "reference", "chuẩn tham chiếu", "spam", "match", "75.29", "73.63", "E08"],
    shortAnswer:
      "Chuẩn C* (85 nhận định) xây từ các review gold NO-SPAM; chuẩn C*_rel (91 nhận định) là chuẩn độc lập xây từ các review gold khớp sản phẩm (match). Giữ nguyên Recall 75,29% chỉ đúng theo chuẩn C* spam; theo chuẩn C*_rel match, P1 giảm nhẹ Recall −1,10 pp (74,73% → 73,63%) nhưng tăng Precision 85,00% → 88,16% và F1 79,53% → 80,24%.",
    detailedAnswer:
      "Vì nhãn spam của corpus gốc có độ đồng thuận κ = 0,68 và khác với tiêu chí 'khớp sản phẩm' do nhóm tự gán nhãn độc lập, ML_SPEC §17.3 đăng ký song song cả hai chuẩn để tránh thiên lệch vòng tròn (đặc biệt khi so với Oracle P* dùng chính nhãn spam vàng). Trên cả hai chuẩn, P1 đều giảm bằng chứng nhiễm spam từ 13,74% xuống 4,59% (−9,15 pp, CI [−15,02; −4,84]) và vượt trội rõ rệt so với lọc ngẫu nhiên P_rand về Claim F1 (+6,43 pp ở C* spam và +7,16 pp ở C*_rel match).",
    evidence: "ML_SPEC §17.3; e08_endtoend_test.json (references.spam & references.match)",
    jumpId: "s15",
    jumpStep: 0,
    appendixId: "aN",
    limitation: "Cả hai chuẩn đều đo trên 30 sản phẩm Test của VietTrust-Eval nên giao thức C4 chỉ báo khoảng tin cậy mô tả, không chạy p-value.",
  },
  {
    id: "qa-20",
    category: "Đánh giá đầu cuối",
    question: "Baseline lọc ngẫu nhiên (P_rand) có ý nghĩa gì trong đánh giá đầu cuối?",
    keywords: ["P_rand", "random filter", "ngẫu nhiên", "contamination", "recall", "m_min", "P1"],
    shortAnswer:
      "P_rand loại ngẫu nhiên đúng cùng tỷ lệ review như M4 (trung bình 20 seed) để chứng minh lợi ích của ReviewGuard đến từ lọc ĐÚNG spam chứ không phải do giảm ngẫu nhiên số lượng đánh giá.",
    detailedAnswer:
      "Nếu một bộ lọc chỉ bỏ bớt review ngẫu nhiên, số nhận định đạt ngưỡng m_min = 2 giảm mạnh (từ 80 xuống trung bình 66,55) khiến Recall sụt sâu −10,12 pp (75,29% → 65,18%, CI P1 − P_rand = [+5,43; +16,50]), abstention tăng lên 7,50%, trong khi bằng chứng nhiễm spam vẫn cao tới 10,46% (gấp 2,3 lần P1). Ngược lại, ReviewGuard (P1) cắt nhiễm spam còn 4,59% (P1 − P_rand = −5,87 pp [−10,78; −1,86]) mà giữ nguyên Recall 75,29% theo chuẩn C* spam.",
    evidence: "e08_endtoend_test.json (C4: P1 vs P_rand, 20 seeds); ML_SPEC §17.1",
    jumpId: "s15",
    jumpStep: 0,
    appendixId: "aN",
    limitation: "P_rand chỉ phản ánh đối chứng loại ngẫu nhiên cùng tỷ lệ bỏ; không thay thế đối chứng với các bộ lọc heuristic khác.",
  },
  {
    id: "qa-21",
    category: "Đánh giá đầu cuối",
    question: "Vì sao Oracle (P*) chỉ đạt Claim F1 80,25% (chênh +0,75 pp so với P1) và P* có phải trần tuyệt đối không?",
    keywords: ["Oracle", "P*", "80.25", "79.50", "upper bound", "trần", "P1"],
    shortAnswer:
      "P* dùng nhãn spam vàng nhưng vẫn chạy qua chính mô hình khía cạnh I2, nên lỗi của I2 chặn F1 của P* ở 80,25% (và chỉ 77,30% ở chuẩn C*_rel match). P* là điểm tham chiếu tách lỗi Guard khỏi lỗi I2, không phải trần tuyệt đối.",
    detailedAnswer:
      "Trên chuẩn C* spam, hiệu P* − P1 là +0,75 pp với 95% CI [−1,73; +3,77] chứa 0 (theo C4 không chạy kiểm định và CI chứa 0 không phải bằng chứng tương đương). Trên chuẩn C*_rel match, P* thậm chí có Recall thấp hơn P1 (69,23% vs 73,63%) vì một số review bị corpus gán spam nhưng lại chứa nhận xét khớp sản phẩm. Kiểm toán E06 xác nhận nút thắt lớn nhất nằm ở I2 chứ không phải M4.",
    evidence: "e08_endtoend_test.json; e06_error_analysis.json; ML_SPEC §17.1 (D-36)",
    jumpId: "s15",
    jumpStep: 0,
    appendixId: "aN",
    limitation: "Với chỉ 30 sản phẩm Test, khoảng tin cậy của P* − P1 khá rộng ([−1,73; +3,77] pp).",
  },
  {
    id: "qa-22",
    category: "Đánh giá đầu cuối",
    question: "Nguồn lỗi chủ yếu của báo cáo đầu cuối (33 lỗi trong E06) phân bố chính xác như thế nào?",
    keywords: ["33 lỗi", "28", "3", "2", "E06", "attribution", "nguyên nhân", "unsupported", "missed", "I2"],
    shortAnswer:
      "Trong 33 lỗi nhận định của P1 trên 30 sản phẩm Test theo chuẩn C* spam (12 chưa đủ cơ sở + 21 bị sót), có đúng 3 nhóm loại trừ nhau: 28/33 (84,8%) chỉ do ReviewInsight I2, 3/33 (9,1%) do phối hợp cả I2 và M4 (gồm 2/21 ca sót), và 2/33 (6,1%) do riêng M4 (0/21 ca sót chỉ do M4). Không suy diễn rộng rằng M4 không ảnh hưởng độ bao phủ.",
    detailedAnswer:
      "Chi tiết từng nhóm trong e06_error_analysis.json (p1_claim_audit, chuẩn C* spam 85 nhận định): (1) Chỉ do I2 (28 ca): 9 nhận định chưa đủ cơ sở (7 biên m_min_boundary_aspect + 2 aspect_error) và 19 nhận định bị sót (aspect_miss); (2) Phối hợp I2 + M4 (3 ca): 1 nhận định chưa đủ cơ sở (U10: guard_and_aspect) và 2 nhận định bị sót (both: có đóng góp của cả lọc quá tay M4 lẫn I2 miss); (3) Chỉ do M4 (2 ca): 2 nhận định chưa đủ cơ sở (U02, U09: m_min_boundary_guard do lọt spam tại biên m_min = 2) và 0/21 ca sót do riêng M4. Trên chuẩn độc lập C*_rel (91 nhận định), Recall của P1 giảm nhẹ −1,10 pp (74,73% → 73,63%). Do đó kết luận chính xác là I2 là nút thắt lớn nhất trong mẫu đánh giá này, không phải M4 không làm mất độ bao phủ.",
    evidence: "e06_error_analysis.json (endtoend.p1_claim_audit); E06_ERROR_ANALYSIS_VI.md",
    jumpId: "s15",
    jumpStep: 1,
    appendixId: "aO",
    limitation: "Phân tích lỗi E06 thực hiện trên 30 sản phẩm Test của danh mục Điện Thoai - Máy Tính.",
  },
  {
    id: "qa-23",
    category: "Hệ thống, Đạo đức & Nhóm",
    question: "Hệ thống có phát hiện review giả mạo (fake review / seeding) không? Vì sao không chấm điểm tin cậy hay dùng LLM tóm tắt?",
    keywords: ["giả mạo", "fake", "gian lận", "trust score", "điểm tin cậy", "LLM", "đạo đức", "kappa"],
    shortAnswer:
      "Không. VietTrust chỉ lọc 4 dạng nhiễu văn bản theo bộ nhãn ViSpamReviews (κ = 0,68), không có dữ liệu đơn hàng hay hành vi tài khoản để kết luận gian lận. Nhóm cũng không chấm điểm tin cậy số (không có nhãn chuẩn) và không dùng LLM tóm tắt tự do (tránh bịa thông tin).",
    detailedAnswer:
      "Một review SPAM-2 (chỉ khen giao hàng) vẫn có thể hoàn toàn trung thực nên hệ thống tách riêng sang mục Dịch vụ thay vì xóa. Với tỷ lệ lỗi 9,01% trên Test và điểm tham chiếu đồng thuận người gán nhãn κ = 0,68 (D-36), đầu ra của ReviewGuard chỉ là tín hiệu hỗ trợ người mua đối chiếu. Theo D-07, D-17 và D-20, báo cáo chỉ dùng mẫu câu cố định gắn tỷ số đếm và trích dẫn nguyên văn tối đa 3 câu hỗ trợ, không tạo cảm giác chính xác giả tạo.",
    evidence: "PROJECT_SPEC §3.2, §5, §6.3 (D-07, D-17, D-20); DATA_SPEC §4; SYSTEM_SPEC §5.2",
    jumpId: "s02",
    jumpStep: 1,
    appendixId: "aA",
    limitation: "Mẫu câu cố định ít linh hoạt về văn phong hơn tóm tắt sinh bởi LLM, nhưng bảo toàn truy vết và kiểm chứng được.",
  },
  {
    id: "qa-24",
    category: "Hệ thống, Đạo đức & Nhóm",
    question: "Hướng cải tiến nào mang lại lợi ích lớn nhất, và nếu có thêm thời gian nhóm sẽ thiết kế thí nghiệm tiếp theo thế nào?",
    keywords: ["cải tiến", "future work", "thí nghiệm tiếp theo", "E06", "I2", "không dấu", "M5-ft"],
    shortAnswer:
      "Theo phân tích lỗi E06, ưu tiên số 1 là mở rộng dữ liệu gán nhãn khía cạnh đa danh mục cho I2 (đang chiếm 28/33 lỗi đầu cuối); ưu tiên số 2 là tăng cường dữ liệu bỏ dấu tiếng Việt và câu ≤ 5 từ cho M4; ưu tiên nghiên cứu là thử nghiệm M5-ft (mở khóa tinh chỉnh đồng thời nhánh mô tả) với Group CV.",
    detailedAnswer:
      "Kế hoạch thí nghiệm kế tiếp được thiết kế có thể bác bỏ: (1) Thu và gán nhãn khía cạnh đa ngành hàng (dựa trên kho không nhãn VietTrust-Extra D14 theo D-39), kiểm định mức tăng Recall của I2 trên các khía cạnh yếu (FEATURES, PERFORMANCE, STORAGE); (2) Huấn luyện có kiểm soát data augmentation bỏ dấu từng phần/toàn phần + câu ngắn ≤ 5 từ, kiểm chứng xem có làm giảm Macro-F1 trên văn bản có dấu sạch hay không; (3) Trên GPU đủ VRAM, so sánh M5-ft (fine-tune cả encoder mô tả hoặc dùng cross-encoder) với M4 trên đúng gcv3_product để kết luận liệu nút thắt RQ1 nằm ở việc đóng băng encoder hay ở bản chất dữ liệu mô tả.",
    evidence: "e06_error_analysis.json; E06_ERROR_ANALYSIS_VI.md; D-39; DATA_SPEC §15",
    jumpId: "s16",
    jumpStep: 1,
    appendixId: "aO",
    limitation: "Các hướng trên là đề xuất nghiên cứu có căn cứ từ E06 và chưa được triển khai trong phiên bản đã đóng băng hiện tại.",
  },
  {
    id: "qa-25",
    category: "Hệ thống, Đạo đức & Nhóm",
    question: "Bằng chứng triển khai và kiểm tải R05 trên Azure release-3 chứng minh được điều gì và chưa chứng minh được điều gì?",
    keywords: ["Azure", "release-3", "R05", "429", "rate limit", "parity", "deployment", "load test", "security"],
    shortAnswer:
      "Bộ kiểm định vận hành release-3 tách 3 phép đo độc lập: R03 Docker cục bộ 60s (VmHWM 2,13 GiB ≤ 3,6 GiB), R04 Cold-start Azure (26,46s ≤ 120s), và R05 tải 2 người dùng trong 5 phút trên Azure (p95 báo cáo 50 review 10,39s ≤ 20s; 103/124 HTTP 200, 21/124 HTTP 429 rate-limit, 0 lỗi 5xx/timeout; parity ≤ 2,41e-8). Nó CHƯA chứng minh khả năng chịu tải thương mại lớn.",
    detailedAnswer:
      "Cần diễn giải trung thực 124 yêu cầu trong R05: 103 yêu cầu trả HTTP 200 và 21 yêu cầu trả HTTP 429 đúng thiết kế rate-limiting bảo vệ container 2 vCPU / 4 GiB (không phải tất cả 124 yêu cầu đều trả 200, nhưng 0 lỗi 5xx/timeout). Hệ thống dùng trọng số safetensors kiểm SHA-256 trước /readyz, non-root UID 10001, CSP chặt (0 CDN, không innerHTML), không lưu database hay log văn bản người dùng, và tắt import Tiki trên cloud để tránh SSRF. Khác biệt duy nhất so với G4 là bản vá bảo mật Log4j/Guava của JAR tách từ (D-129), đã xác minh khớp 100% đầu ra trên 60 review.",
    evidence: "release3_azure_acceptance.json; release3_r05_load_test.json; D-128, D-129, D-132; SYSTEM_SPEC §6–§7",
    jumpId: "aP",
    appendixId: "aP",
    limitation: "Kiểm tải chỉ mô phỏng 2 người dùng đồng thời trong 5 phút; 3 cảnh báo nền OS Debian (GLib, SQLite, MiniZip) được ghi nhận trong Audit Ledger.",
  },
  {
    id: "qa-26",
    category: "Hệ thống, Đạo đức & Nhóm",
    question: "Mức đóng góp thực tế của từng thành viên (Huy và Minh) trong đồ án là gì?",
    keywords: ["đóng góp", "phân công", "Huy", "Minh", "SV1", "SV2", "ROADMAP", "thành viên"],
    shortAnswer:
      "Theo docs/ROADMAP.md, cả hai cùng thiết kế đề cương, viết báo cáo và thống nhất nhãn; Huy (SV1) phụ trách dữ liệu nền, toàn bộ nhánh ReviewGuard ML (M0–M5, R1) và sự kiện Test G4; Minh (SV2) phụ trách ReviewInsight (IB–I2), quy tắc định tuyến/MatchGate/tổng hợp, dữ liệu Live/Eval và hệ thống Web/API/Azure.",
    detailedAnswer:
      "Phân chia công việc cụ thể qua các PR và gate: Thái Quang Huy (24127177, SV1) phụ trách D01/D03/D04/D06/D07/D13/D14, B01–B03 (metrics, bootstrap, classical baselines), toàn bộ mốc M3 (N01–N09, N16–N18: PhoBERT/BamiBERT/ViSoBERT, loss study, M5 ContextTrust, R1, robustness), và sự kiện Test E01–E05 + R06. Nguyễn Văn Minh (24127205, SV2) phụ trách D02/D05/D08–D11 (package, project_light_v2, UIT/Eval/Live), A02 (công cụ gán nhãn), B04–B05/B07–B11 (ReviewInsight IB–I2, routing/MatchGate/aggregate), N13–N15/N19, E07/E09 và toàn bộ đóng gói/triển khai Web App v2 trên Azure (R01–R05, R08–R10). Về gán nhãn: A04 (10 SP Dev) hai người gán mù độc lập; A05/A06 SV1 gán độc lập, SV2 rà duyệt bản nháp AI local và hai thành viên duyệt đề xuất thống nhất 570 bất đồng (D-119, D-120).",
    evidence: "docs/ROADMAP.md (Bảng giai đoạn và phân công); reproducibility/agreement.md",
    jumpId: "s01",
    jumpStep: 0,
    limitation: "Trong buổi bảo vệ, hai thành viên chia mạch học thuật nối tiếp (Huy S01–S09, Minh S10–S17 + Live Demo linh hoạt, rồi S18 Q&A) để cả hai đều trình bày sâu về ML và cùng trả lời phản biện đúng phần sở hữu.",
  },
  {
    id: "qa-27",
    category: "Mô hình & Huấn luyện",
    question: "Vì sao PhoBERT thắng ViSoBERT trong thí nghiệm nhóm dù bài báo ViSoBERT công bố 79,06 trên ViSpamReviews?",
    keywords: ["PhoBERT", "ViSoBERT", "BamiBERT", "79.06", "backbone screen", "N03", "MIT"],
    shortAnswer:
      "Con số 79,06 của bài báo ViSoBERT (EMNLP 2023) dùng giao thức và cách chia dữ liệu riêng không khẳng định trùng P_bench. Trong cùng giao thức kiểm soát của nhóm trên cv3_row, PhoBERT-base đạt 74,84% (Test 77,18%), vượt BamiBERT (73,41%, Test 76,53%) và ViSoBERT (69,87%, Test 73,37%).",
    detailedAnswer:
      "Nhóm đưa ViSoBERT vào sàng lọc N03 (39 lượt fit trên 3 backbone) chính vì kết quả công bố đó, nhưng không xếp con số ngoại lai cạnh bảng Test của nhóm. Trong cùng điều kiện tiền xử lý project_light_v2 và lưới LR, PhoBERT-base tách từ VnCoreNLP dẫn đầu rõ biên 0,50 pp và có giấy phép MIT mở. Ngược lại, ViSoBERT lại vượt PhoBERT ở kịch bản bỏ dấu 100% E05 (51,26% vs 44,87%).",
    evidence: "backbone_screen.json (N03, 39 fits); e03_guard_test.json; ML_SPEC §12.2",
    jumpId: "s07",
    jumpStep: 1,
    appendixId: "aD",
    limitation: "ViSoBERT không công bố giấy phép thương mại rõ ràng trên model card (chỉ nghiên cứu), còn PhoBERT dùng MIT.",
  },
  {
    id: "qa-28",
    category: "Mô hình & Huấn luyện",
    question: "Vì sao tái lập công thức tác giả R1 chỉ đạt 68,35% ± 0,55% so với 71,56% trong bài báo gốc?",
    keywords: ["R1", "71.56", "73.49", "reproduction", "tác giả", "N09", "68.35"],
    shortAnswer:
      "Cả 3 seed R1 đều dừng sớm ngay ở best_epoch = 1 theo weighted Dev loss (chỉ có 17 SPAM-1) trên môi trường transformers 5.5.0 thay vì 4.27.3 cũ, và 71,56% trong bài báo chỉ là một lần chạy đơn lẻ.",
    detailedAnswer:
      "R1 bám sát mã nguồn notebook của tác giả (clean_tokenized_comment đã xóa stopword, max_length = 100, pooler_output, Dropout 0,3, balanced CE, early stopping patience 3 trên Dev). Kết hợp weighted loss với 17 mẫu SPAM-1 trên Dev làm validation loss dao động sớm. Kết quả này củng cố lý do quy trình của VietTrust (văn bản thô giữ stopword, 256 token, masked mean pooling, Train-only selection) đạt cao hơn rõ rệt ở 77,18%.",
    evidence: "ML_SPEC §4.4, §12.2; r1_dev.json; e03_guard_test.json; e04_guard_stats.json",
    jumpId: "s08",
    jumpStep: 0,
    appendixId: "aE",
    limitation: "Không tái lập trên đúng phiên bản transformers 4.27.3 và phần cứng GPU cũ của nhóm tác giả nên sai khác vi mô tối ưu hóa vẫn tồn tại.",
  },
  {
    id: "qa-29",
    category: "Độ đo & Thống kê",
    question: "Vì sao không dùng paired t-test trên các fold CV mà dùng Product-Cluster Bootstrap? Công thức p-value cài đặt chính xác thế nào?",
    keywords: ["bootstrap", "t-test", "cluster", "Holm", "Bonferroni", "p-value", "bootstrap.py"],
    shortAnswer:
      "Các fold CV chồng lấn 66,7% dữ liệu huấn luyện nên vi phạm giả định độc lập của t-test, còn review cùng sản phẩm có tương quan nội cụm. Nhóm dùng paired product-cluster bootstrap (B = 2.000, seed 2026) với p-value hai phía p = min(1, 2 × mean(opposite_tail)) đúng như bootstrap.py.",
    detailedAnswer:
      "Trên Test (3.963 review thuộc 1.484 cụm sản phẩm), mỗi lượt lấy mẫu lại nguyên cụm 1.484 sản phẩm có hoàn lại, tính hiệu Δ^(b) = M_A − M_B nếu đủ cả 4 lớp (yêu cầu ≥ 1.900/2.000 lượt hợp lệ), lấy phân vị [2,5%; 97,5%] tuyến tính cho 95% CI, tính p_raw = min(1, 2 × mean(Δ^(b) ≤ 0)) khi Δ_obs > 0 (hoặc ≥ 0 khi Δ_obs < 0), không cộng +1/(B+1), rồi áp dụng Holm–Bonferroni cho đúng họ {C1, C2} tại α = 0,05.",
    evidence: "src/reviewtrust/evaluation/bootstrap.py; ML_SPEC §12.1; e04_guard_stats.json",
    formula: "p_{\\text{2-sided}} = \\min\\!\\Big(1,\\; 2\\cdot\\frac{1}{B_{\\text{valid}}}\\sum_{b=1}^{B_{\\text{valid}}} \\mathbb{I}\\!\\left[\\text{sign}(\\Delta_{\\text{obs}})\\,\\Delta^{(b)} \\le 0\\right]\\Big)",
    jumpId: "aJ",
    appendixId: "aJ",
    limitation: "Với mẫu cụm nhỏ (như 30 sản phẩm Eval ở C4), khoảng tin cậy phân vị bootstrap rộng nên nhóm không báo cáo p-value cho C4.",
  },
  {
    id: "qa-30",
    category: "Hệ thống, Đạo đức & Nhóm",
    question: "Giải thích theo từng từ (/explain) khác gì với câu bằng chứng trên Báo cáo sản phẩm?",
    keywords: ["explain", "occlusion", "bằng chứng", "clause", "word_mask_occlusion_v1", "causal", "nhân quả"],
    shortAnswer:
      "Giải thích theo từ là độ nhạy xác suất bậc một của ReviewGuard khi che từng đơn vị từ bằng <mask> (không phải quan hệ nhân quả); còn câu bằng chứng là mệnh đề văn bản mà ReviewInsight trích ra làm căn cứ cho nhận định khía cạnh.",
    detailedAnswer:
      "Hai cơ chế thuộc hai mô hình khác nhau và không bao giờ hoán đổi cho nhau trên UI. word_mask_occlusion_v1 thay lần lượt từng đơn vị từ (tối đa 128 từ trên display_text, cùng T = 1,212031) để tính s_j = p(x) − p(x_{\\setminus j}). Ngược lại, clauses_v1 tách câu theo dấu câu/liên từ ('nhưng', 'tuy nhiên', 'mà', 'song'), chấm raw logit I2 cho từng mệnh đề (D-113) để chọn mệnh đề đại diện (trúng span vàng 90,43% trên Eval Primary, 95,9% ở câu 2–3 mệnh đề).",
    evidence: "ML_SPEC §14, §16.4; SYSTEM_SPEC §3.2, §3.8",
    formula: "s_j = p_{c^*}(x) - p_{c^*}(x_{\\setminus j})",
    jumpId: "aE",
    appendixId: "aE",
    limitation: "Occlusion bỏ qua tương tác đa từ và dấu gạch dưới tách từ của PhoBERT được hiển thị lại thành khoảng trắng trên UI.",
  },
  {
    id: "qa-31",
    category: "Đánh giá đầu cuối",
    question: "Vì sao hiệu Precision tổng hợp (P1 − P0) là +4,21 pp nhưng chênh lệch ghép cặp trên Forest Plot lại ghi +2,16 pp?",
    keywords: ["4.21", "2.16", "paired", "aggregate", "precision", "abstention", "29 SP", "E08"],
    shortAnswer:
      "+4,21 pp (64/76 − 64/80 = 84,21% − 80,00%) là hiệu Precision gộp trên toàn bộ 30 sản phẩm, còn +2,16 pp [0,00; +5,82] là hiệu Precision gộp (micro-pooled: 64/76 − 64/78 = 84,21% − 82,05%) trên đúng tập giao 29 sản phẩm mà cả P1 và P0 đều có ít nhất 1 nhận định (không phải trung bình macro từng sản phẩm).",
    detailedAnswer:
      "Theo ML_SPEC §17.4, ở P1 có 1/30 sản phẩm (abstention 3,33%) không còn nhận định nào đạt m_min = 2 sau khi lọc spam, nên precision ở sản phẩm đó không xác định. Phép bootstrap ghép cặp chỉ tính trên tập giao 29 sản phẩm có nhận định ở cả hai chính sách để tránh trộn tác động của abstention vào hiệu precision. Hai chỉ số khác mẫu số luôn được ghi nhãn riêng biệt.",
    evidence: "ML_SPEC §17.4; e08_endtoend_test.json (paired_intervals.spam.product.P1-P0.precision, products=29)",
    jumpId: "s15",
    jumpStep: 0,
    appendixId: "aN",
    limitation: "Mọi so sánh Precision đầu cuối phải đọc kèm tỷ lệ abstention (P0: 0%, P1: 3,33%, P*: 6,67%, P_rand: 7,50%).",
  },
];
