export interface SlideMeta {
  readonly id: string;
  readonly badge: string;
  readonly variant: "main" | "example" | "appendix";
  readonly title: string;
  readonly subtitle: string;
  readonly eyebrow: string;
  readonly speaker: "Huy" | "Minh" | "Huy & Minh";
  readonly durationSec: number;
  readonly stepLabels: readonly string[];
  readonly objective: string;
  readonly takeaway: string;
  readonly evidenceRef: string;
  readonly speakerNotes: string;
}

export const MAIN_SLIDES: readonly SlideMeta[] = [
  {
    id: "s01",
    badge: "01",
    variant: "main",
    title: "VietTrust",
    subtitle: "Hệ thống lọc nhiễu và tổng hợp đánh giá sản phẩm tiếng Việt có bằng chứng",
    eyebrow: "ĐỒ ÁN MÔN NHẬP MÔN HỌC MÁY (FIT-HCMUS)",
    speaker: "Huy",
    durationSec: 25,
    stepLabels: ["Tổng quan"],
    objective: "Giới thiệu ngay giá trị thực tế của VietTrust trong 10 giây đầu mà không cần kiến thức nền về dự án.",
    takeaway: "VietTrust lọc nội dung nhiễu, tách đánh giá dịch vụ và tổng hợp điểm mạnh, điểm yếu gắn với từng câu nhận xét gốc.",
    evidenceRef: "PROJECT_SPEC §0–§1",
    speakerNotes:
      "Chào thầy. Nhóm chúng em gồm Thái Quang Huy và Nguyễn Văn Minh trình bày đề tài VietTrust: hệ thống lọc đánh giá nhiễu và tổng hợp điểm mạnh, điểm yếu của sản phẩm trên sàn thương mại điện tử Việt Nam. Trọng tâm nghiên cứu học máy của nhóm là bài toán phân loại đánh giá nhiễu tiếng Việt và kiểm chứng xem thông tin mô tả sản phẩm có thực sự giúp mô hình nhận diện tốt hơn hay không. Điểm khác biệt cốt lõi của VietTrust là mọi nhận định đều kèm câu nhận xét gốc làm bằng chứng, không chấm điểm tin cậy cảm tính và không dùng mô hình sinh văn bản tự do.",
  },
  {
    id: "s02",
    badge: "02",
    variant: "main",
    title: "Vì sao điểm sao đánh lừa người mua?",
    subtitle: "Một trang sản phẩm trộn nhận xét thật, lời khen giao hàng, quảng cáo chép mô tả và rác",
    eyebrow: "BÀI TOÁN THỰC TIỄN",
    speaker: "Huy",
    durationSec: 50,
    stepLabels: ["Bốn dạng lẫn lộn", "Phạm vi giải quyết"],
    objective: "Giúp người lần đầu tiếp xúc hiểu ngay bài toán thực tế, bốn dạng văn bản hỗn tạp và giới hạn khoa học.",
    takeaway: "Hơn 1/4 đánh giá (26,4%) không phản ánh chất lượng sản phẩm; lọc trước khi tổng hợp là bước bắt buộc.",
    evidenceRef: "DATA_SPEC §4–§5.1; PROJECT_SPEC §1, §5",
    speakerNotes:
      "Khi người mua mở một trang sản phẩm đạt 4,9 sao trên sàn thương mại điện tử Việt Nam, danh sách bình luận trộn bốn dạng văn bản rất khác nhau: nhận xét thật về chất lượng sản phẩm, quảng cáo hoặc sao chép nguyên mô tả bán hàng, lời khen chỉ nói về giao hàng và đóng gói (vẫn có ích về dịch vụ nhưng không nói lên chất lượng máy), và chuỗi emoji hay ký tự nhận xu. Trên bộ chuẩn 19.836 đánh giá thực tế từ Shopee và Tiki, có tới 26,4% rơi vào ba nhóm không đánh giá sản phẩm, trong khi 93,3% số lượng chấm tối đa 5 sao. Bước 2 xác định rõ ranh giới của VietTrust: hệ thống chỉ tổng hợp từ các nhận xét được cung cấp để hỗ trợ người đọc, tuyệt đối không chấm điểm tin cậy, không kết tội gian lận và không sinh câu tóm tắt tự do.",
  },
  {
    id: "s03",
    badge: "03",
    variant: "main",
    title: "Năm câu hỏi nghiên cứu định hướng",
    subtitle: "Mọi thiết kế mô hình và thực nghiệm đều trả lời các giả thuyết định lượng có thể kiểm chứng",
    eyebrow: "CÂU HỎI NGHIÊN CỨU",
    speaker: "Huy",
    durationSec: 45,
    stepLabels: ["Năm câu hỏi", "Khung đánh giá ba tầng"],
    objective: "Giới thiệu năm câu hỏi nghiên cứu bằng ngôn ngữ tự nhiên trước khi đi vào thiết kế hệ thống và dữ liệu.",
    takeaway: "Kết quả âm tính khi được kiểm soát chặt (ngữ cảnh trên sản phẩm mới) vẫn là đóng góp khoa học giá trị.",
    evidenceRef: "PROJECT_SPEC §4–§5",
    speakerNotes:
      "Toàn bộ nghiên cứu của nhóm xoay quanh năm câu hỏi cụ thể. Câu hỏi trung tâm là câu 1: thêm mô tả và danh mục sản phẩm có thực sự giúp bộ lọc spam tổng quát hóa sang sản phẩm mới, hay mô hình chỉ đang học thuộc sản phẩm đã thấy? Câu 2 so sánh các mô hình cổ điển với ba mô hình ngôn ngữ tiền huấn luyện tiếng Việt cùng kỹ thuật xử lý mất cân bằng lớp. Câu 3 kiểm tra độ tin cậy của xác suất, sức chịu đựng trước nhiễu tiếng Việt và đánh giá thực tế năm 2026. Câu 4 đo khả năng chuyển miền khi nhận diện khía cạnh sản phẩm. Câu 5 kiểm định xem lọc spam có thực sự làm báo cáo cuối cùng trung thực hơn so với không lọc và lọc ngẫu nhiên hay không.",
  },
  {
    id: "s04",
    badge: "04",
    variant: "main",
    title: "Quy trình xử lý có bằng chứng",
    subtitle: "Mỗi đánh giá đi qua đúng khâu cần thiết, không xóa ngầm và luôn truy ngược tới câu gốc",
    eyebrow: "GIẢI PHÁP VIETTRUST",
    speaker: "Minh",
    durationSec: 60,
    stepLabels: ["Lọc và định tuyến", "Khía cạnh và khớp SP", "Tổng hợp báo cáo"],
    objective: "Giới thiệu rõ vai trò của từng thành phần trước khi dùng tên riêng, đồng thời minh họa rõ các nhánh rẽ điều kiện.",
    takeaway: "Không xóa ngầm đánh giá: khen giao hàng sang mục Dịch vụ, ca mơ hồ vào Chưa rõ ràng, chỉ nhận định khi ≥ 2 đánh giá đồng thuận.",
    evidenceRef: "PROJECT_SPEC §6.1–§6.3; SYSTEM_SPEC §1",
    speakerNotes:
      "Đây là bức tranh tổng thể về cách VietTrust biến một danh sách đánh giá hỗn tạp thành báo cáo có bằng chứng. Đầu tiên, mọi đánh giá hợp lệ đi qua bộ lọc spam (gọi là ReviewGuard) để ước lượng xác suất 4 lớp đã hiệu chỉnh, rồi bộ định tuyến (Router) tách chúng thành từng nhóm riêng mà không xóa bỏ: nhóm nói về sản phẩm, nhóm chỉ nói về giao hàng hay người bán, nhóm spam cần thận trọng, và nhóm chưa rõ ràng khi xác suất bị phân tán. Tiếp theo, mô hình nhận diện khía cạnh và cảm xúc (ReviewInsight) chỉ chạy trên hai nhóm sản phẩm và dịch vụ, còn bộ kiểm tra khớp loại sản phẩm (MatchGate) gắn cờ tham khảo những nhận xét có dấu hiệu nói nhầm sản phẩm. Cuối cùng, bộ tổng hợp chỉ đưa một điểm mạnh hoặc điểm yếu lên báo cáo khi có ít nhất 2 đánh giá cùng nêu, kèm tối đa 3 câu trích dẫn gốc. Thầy có thể chọn từng loại đánh giá ở thanh trên để quan sát đường đi thực tế.",
  },
  {
    id: "s05",
    badge: "05",
    variant: "main",
    title: "Dữ liệu thực nghiệm và kiểm toán rò rỉ",
    subtitle: "Hai bộ chuẩn tiếng Việt công khai kết hợp ba tập đánh giá độc lập do nhóm tự xây dựng",
    eyebrow: "DỮ LIỆU VÀ KIỂM TOÁN",
    speaker: "Huy",
    durationSec: 60,
    stepLabels: ["Năm tập và lệch lớp", "Ba phát hiện rò rỉ"],
    objective: "Làm rõ dữ liệu đầu vào, độ lệch lớp 49,8 : 1 và ba phát hiện kiểm toán quyết định toàn bộ giao thức thực nghiệm.",
    takeaway: "99,3% đánh giá kiểm tra thuộc sản phẩm đã thấy khi huấn luyện, nên bắt buộc tách chéo theo nhóm sản phẩm.",
    evidenceRef: "DATA_SPEC §5–§7, §13–§16",
    speakerNotes:
      "Nhóm sử dụng hai bộ dữ liệu tiếng Việt công khai cho huấn luyện: ViSpamReviews gồm 19.836 đánh giá có nhãn spam kèm mô tả sản phẩm, và UIT-ViSD4SA gồm 11.122 bình luận điện thoại gán nhãn 10 khía cạnh × 3 sắc thái. Để đánh giá báo cáo đầu cuối sát thực tế, nhóm tự gán nhãn độc lập hai người (đối soát chéo) 386 đánh giá trên 40 sản phẩm đa dạng, tạo 386 cặp ghép chéo sai sản phẩm, và thu thập thêm đánh giá mới năm 2026 trên Tiki. Về độ khó: lớp quảng cáo/chép mô tả (SPAM-1) cực hiếm, chiếm chỉ 1,48% tập huấn luyện (tỷ lệ 49,8 : 1), và tập phát triển Dev chỉ có đúng 17 mẫu SPAM-1. Quan trọng hơn ở bước 2, kiểm toán dữ liệu phát hiện ba rủi ro rò rỉ: thứ nhất, 99,3% dòng Test thuộc sản phẩm đã thấy trong Train; thứ hai, bộ UIT-ViSFD trùng 10.093 câu với UIT-ViSD4SA nhưng chia tập khác nhau nên nhóm kiên quyết không gộp; thứ ba, cách lọc từ dừng thông thường làm trống 34 câu đánh giá ngắn như «tốt».",
  },
  {
    id: "s06",
    badge: "06",
    variant: "main",
    title: "Bẫy Accuracy và giao thức chống rò rỉ",
    subtitle: "Chọn đúng thước đo trên dữ liệu lệch lớp và niêm phong lựa chọn trước khi mở tập kiểm tra",
    eyebrow: "THƯỚC ĐO VÀ GIAO THỨC",
    speaker: "Huy",
    durationSec: 50,
    stepLabels: ["Bẫy Accuracy", "Giao thức niêm phong"],
    objective: "Giải thích trực quan trong 5 giây vì sao Macro-F1 là thước đo bắt buộc và chứng minh kết quả kiểm tra hoàn toàn sạch.",
    takeaway: "Đoán mù «bình thường» đạt 73,45% Accuracy nhưng chỉ 21,17% Macro-F1; tập kiểm tra chỉ mở đúng một lần sau khóa thiết kế.",
    evidenceRef: "ML_SPEC §1, §2, §5, §8–§10",
    speakerNotes:
      "Ở bước 1, hãy xem một phép thử rất đơn giản: nếu một mô hình không học gì cả mà luôn đoán mọi bình luận là «bình thường», nó vẫn đạt tới 73,45% Accuracy vì lớp bình thường chiếm đa số. Nhưng trên thước đo Macro-F1 (trung bình đều F1 của cả 4 lớp), mô hình đó chỉ đạt 21,17%. Vì vậy Macro-F1 là thước đo chính cho bộ lọc spam, còn phân tích khía cạnh dùng Pair Micro-F1 trên 30 cặp khía cạnh × cảm xúc. Sang bước 2, toàn bộ việc chọn đặc trưng, chọn kiến trúc, tinh chỉnh siêu tham số và chọn mô hình triển khai đều hoàn tất trên tập huấn luyện 14.284 dòng theo hai chế độ kiểm định chéo (chia theo dòng và chia theo nhóm sản phẩm). Sau khi khóa cứng mọi cấu hình và trọng số, tập Dev 1.589 dòng mới được mở đúng một lần chỉ để hiệu chỉnh xác suất, và các tập kiểm tra độc lập chỉ chạy chấm điểm đúng một lần duy nhất.",
  },
  {
    id: "s07",
    badge: "07",
    variant: "main",
    title: "Sàng lọc bộ lọc spam tiếng Việt",
    subtitle: "Pooled OOF Macro-F1 trên Train tách rõ giao thức cv3_row và cv5_row cùng thí nghiệm hàm mất mát",
    eyebrow: "CHỌN MÔ HÌNH (TRAIN CV)",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Ba mô hình ngôn ngữ", "Hàm mất mát lệch lớp"],
    objective: "Giới thiệu thang mô hình (M0 đến M4) theo đúng giao thức CV và lý do chọn PhoBERT-base cùng hàm mất mát chuẩn trước khi kiểm tra.",
    takeaway: "Cùng giao thức cv3_row (seed 42), PhoBERT-base đạt 74,84% (vượt BamiBERT 73,41%, M2w 71,58% và ViSoBERT 69,87%); Cross-Entropy chuẩn L0 giữ nguyên.",
    evidenceRef: "ML_SPEC §3, §7.2–§7.3; classical_cv.json; backbone_screen.json; loss_study.json",
    speakerNotes:
      "Biểu đồ tách rõ hai giao thức trên tập huấn luyện 14.284 dòng (đều là Pooled OOF Macro-F1 tại seed 42, không phải trung bình fold, và có selection bias vì siêu tham số chọn trên cùng Train CV). Nhóm 1 so sánh trực tiếp trên cùng cv3_row (3-fold): qua 39 lượt fit của riêng bước sàng lọc N03 trên 3 Transformer tiếng Việt (33 lượt lưới LR seed 42 và 6 lượt cho 2 seed lặp của B*), PhoBERT-base kết hợp tách từ RDRSegmenter đạt 74,84% (trung bình 3 seed 73,81%), vượt BamiBERT (73,41%), SVM cân bằng M2w (71,58%, chọn C = 0,5 từ cv5_row) và ViSoBERT (69,87%). Nhóm 2 là tham chiếu cổ điển trên cv5_row (5-fold, không gộp trực tiếp với cv3_row): M2w đạt 72,33%, M1 67,33%, LightGBM M3 51,52% và mốc đoán đa số M0 21,19%; bảng đầy đủ cả 4 chế độ CV nằm ở Phụ lục C. Sang bước 2, cả trọng số lớp cân bằng L1 (74,02%) và hiệu chỉnh logit L2 (73,74%) đều thấp hơn Cross-Entropy chuẩn L0 (74,84%) nên nhóm giữ nguyên L0 trước khi khóa thiết kế.",
  },
  {
    id: "s08",
    badge: "08",
    variant: "main",
    title: "Kiến trúc mạng nơ-ron M4 và M5",
    subtitle: "Cấu trúc tensor và cơ chế hợp nhất theo cài đặt thực tế (ví dụ tính toán tách sang slide kế)",
    eyebrow: "KIẾN TRÚC MÔ HÌNH",
    speaker: "Huy",
    durationSec: 60,
    stepLabels: ["Chỉ đọc đánh giá (M4)", "Kết hợp ngữ cảnh (M5)"],
    objective: "Trình bày chính xác kiến trúc toán học và kích thước tensor của M4 và M5, tách biệt hoàn toàn với ví dụ minh họa.",
    takeaway: "M4 dùng Masked Mean Pooling trên 256 token (135,2M tham số); M5 khởi tạo lại nhánh đánh giá từ pretrained và nối nhánh mô tả (encoder đóng băng cache 1.637 mô tả / 3.402 cửa sổ + tầng chiếu huấn luyện) qua chú ý ra vector 1.057 chiều.",
    evidenceRef: "ML_SPEC §6.1–§6.3; src/reviewtrust/models/neural.py; description_cache.json",
    speakerNotes:
      "Slide này tập trung hoàn toàn vào kiến trúc toán học của hai mô hình trọng tâm và tách riêng ví dụ tính toán sang Slide 09. Ở bước 1 là mô hình chỉ đọc nội dung đánh giá (M4): câu đánh giá sau chuẩn hóa và tách từ (tối đa 256 token) đi qua PhoBERT-base ra chuỗi vector 768 chiều. Thay vì chỉ lấy token đầu câu, nhóm dùng Masked Mean Pooling tính trung bình mọi token nội dung, sau đó chiếu qua tầng tuyến tính 768 sang 256 kèm LayerNorm, GELU, Dropout 0,2 rồi dự đoán 4 logit. Sang bước 2 là mô hình kết hợp ngữ cảnh sản phẩm (M5): nhánh đánh giá có cùng thiết kế với M4 nhưng được khởi tạo mới từ PhoBERT pretrained và fine-tune riêng trong M5 (không kế thừa trọng số M4 đã huấn luyện để tránh rò rỉ fold). Với nhánh mô tả, bộ mã hóa PhoBERT pretrained được đóng băng để mã hóa và cache sẵn 1.637 mô tả riêng biệt thành 3.402 cửa sổ (tối đa K = 4 cửa sổ 254 token), sau đó đi qua tầng chiếu mô tả có huấn luyện 768 sang 256 (LayerNorm, GELU, Dropout 0,2) tạo các vector d_j. Cơ chế chú ý theo đánh giá tính a_j = softmax_j(r ⋅ d_j / căn 256) trên các cửa sổ hợp lệ (che đệm bằng âm vô cực) để tổng hợp d = tổng a_j d_j, rồi ghép 6 khối tương tác cùng danh mục (32 chiều) và tỷ lệ chép 5-gram (1 chiều) thành vector 1.057 chiều vào đầu phân loại.",
  },
  {
    id: "s09",
    badge: "09",
    variant: "example",
    title: "Ví dụ minh họa: Luồng lọc spam",
    subtitle: "Theo dõi từng bước từ câu gốc, tách từ, điểm logit đến xác suất hiệu chỉnh và phân nhóm",
    eyebrow: "VÍ DỤ ĐỘC LẬP (MÔ PHỎNG)",
    speaker: "Huy",
    durationSec: 50,
    stepLabels: ["Nhận xét thật", "Khen giao hàng", "Ca ranh giới"],
    objective: "Cung cấp ví dụ từng bước độc lập (không trộn vào slide lý thuyết), minh họa trực tiếp hiệu ứng hiệu chỉnh nhiệt độ T.",
    takeaway: "Trong mô phỏng này, hiệu chỉnh nhiệt độ (T = 1,212) giữ nguyên nhãn cao nhất nhưng hạ xác suất bình thường dưới 50%, chuyển trạng thái định tuyến sang Chưa rõ ràng.",
    evidenceRef: "PROJECT_SPEC §6.1; ML_SPEC §8 (mô phỏng toán học minh họa, không phải tập kiểm tra)",
    speakerNotes:
      "Tách riêng khỏi phần lý thuyết, đây là mô phỏng toán học minh họa trên ba câu tự soạn với điểm logit giả lập, không có nhãn ground truth hay suy luận mô hình thật. Kịch bản 1 minh họa nhận xét rõ về pin và màn hình (NO_SPAM_TOP → nhóm sản phẩm). Kịch bản 2 minh họa bình luận chỉ nói về giao hàng (SPAM-2 → tách sang mục Dịch vụ). Kịch bản 3 minh họa cơ chế Temperature Scaling trên logit giả lập [1,30; 0,05; 0,15; 0,02]: ở T = 1,000, xác suất Bình thường là 53,16% (NO_SPAM_TOP); khi tăng T = 1,212, nhãn argmax giữ nguyên nhưng xác suất Bình thường giảm xuống 47,81% (P(spam) = 52,19% > 50%), khiến bộ định tuyến chuyển ca biên này sang trạng thái Chưa rõ ràng (MIXED_EVIDENCE).",
  },
  {
    id: "s10",
    badge: "10",
    variant: "main",
    title: "Kết quả lọc spam trên tập kiểm tra",
    subtitle: "Mô hình triển khai M4 đạt 77,18% Macro-F1 trên 3.963 đánh giá, vượt mô hình cổ điển có ý nghĩa",
    eyebrow: "KIỂM TRA ĐỘC LẬP (3.963 MẪU)",
    speaker: "Huy",
    durationSec: 60,
    stepLabels: ["Xếp hạng & Kiểm định", "Ma trận nhầm lẫn 4×4"],
    objective: "Trình bày trung thực bảng xếp hạng kiểm tra độc lập, kiểm định thống kê bootstrap và chỉ rõ nút thắt từng lớp.",
    takeaway: "M4 vượt SVM cân bằng tốt nhất +5,15 điểm phần trăm (p = 0,0020); hai lớp hiếm SPAM-1 và SPAM-2 vẫn là thách thức chính.",
    evidenceRef: "e03_guard_test.json; e04_guard_stats.json",
    speakerNotes:
      "Khi mở tập kiểm tra độc lập 3.963 đánh giá đúng một lần duy nhất, mô hình triển khai M4 (đã được chọn từ trước trên tập huấn luyện, không chọn từ tập kiểm tra) đạt 77,18% Macro-F1 và 90,99% Accuracy, với độ ổn định rất cao qua 3 hạt giống ngẫu nhiên (77,07% ± 0,36%). Kiểm định bootstrap theo cụm sản phẩm (2.000 lượt, hiệu chỉnh Holm-Bonferroni) khẳng định M4 vượt mô hình cổ điển tốt nhất là SVM cân bằng lớp M2w (72,03%) tới +5,15 điểm phần trăm (p = 0,0020). Trong khi đó, mô hình kết hợp ngữ cảnh M5 đạt 75,58%, thấp hơn M4 −1,60 điểm phần trăm và không có ý nghĩa thống kê. Sang bước 2, ma trận nhầm lẫn 4×4 chỉ rõ điểm nghẽn: hai lớp phổ biến là Bình thường (F1 94,49%) và Rác/không phải đánh giá (89,22%) đạt độ chính xác cao, nhưng lớp quảng cáo hiếm SPAM-1 (chỉ 54 mẫu, Recall 51,85%) và đánh giá giao hàng SPAM-2 (117 ca lẫn vào Bình thường) vẫn là ranh giới khó nhất.",
  },
  {
    id: "s11",
    badge: "11",
    variant: "main",
    title: "Ngữ cảnh có giúp trên sản phẩm mới?",
    subtitle: "Kiểm chứng trung thực câu hỏi nghiên cứu trung tâm bằng các phép đối chứng đăng ký trước trên Train",
    eyebrow: "KIỂM CHỨNG NGỮ CẢNH (RQ1)",
    speaker: "Huy",
    durationSec: 60,
    stepLabels: ["Các đối chứng trên Train", "Lý do chọn M4"],
    objective: "Trả lời dứt khoát và trung thực câu hỏi nghiên cứu 1 bằng đủ các phép đối chứng đăng ký trước (chia dòng, chia nhóm sản phẩm, xáo trộn mô tả và tráo ngữ cảnh).",
    takeaway: "Trên sản phẩm chưa từng thấy, M5 chỉ chênh +0,30 pp (95% CI chứa 0, p = 0,673): chưa đủ bằng chứng cải thiện tổng quát hóa, nên nhóm giữ M4 triển khai.",
    evidenceRef: "rq1_cv.json; m4_group_cv.json; context_probe.json",
    speakerNotes:
      "Đây là phát hiện học thuật trọng tâm của câu hỏi nghiên cứu 1. Trên chia theo dòng (cv3_row, nơi 99% sản phẩm xuất hiện ở cả hai phía), M5 hơn M4 +1,26 pp (p = 0,002) và hơn bản xáo mô tả +0,92 pp (p = 0,035). Tuy nhiên trên chia nhóm sản phẩm chưa từng thấy (gcv3_product, 1.637 nhóm), chênh lệch chỉ là +0,30 pp với 95% CI [−1,08; +1,71] chứa 0 (p = 0,673), tức chưa đủ bằng chứng cải thiện khả năng tổng quát hóa. Đồng thời, chênh lệch mức tăng Row − Group (+0,96 pp, 95% CI [−0,54; +2,45], p = 0,200) cũng chứa 0 nên chưa đủ để khẳng định suy giảm có ý nghĩa thống kê hay chứng minh học thuộc. Ở phép thử tráo ngữ cảnh N16 (10.507 dòng gold NO-SPAM, dự đoán OOF gcv3_product seed 42 chưa hiệu chỉnh của M5), tráo mô tả và danh mục sang sản phẩm khác danh mục chỉ làm đổi decision_state ở 60 dòng (0,571%), cho thấy độ nhạy thấp ở biến đổi này. Vì M5 không đạt điều kiện thăng hạng đăng ký trước (D-116) và giảm −7,94 pp trên Tiki ở tập Test, nhóm giữ nguyên quyết định triển khai M4.",
  },
  {
    id: "s12",
    badge: "12",
    variant: "main",
    title: "Hiệu chỉnh xác suất, nhiễu và Live 2026",
    subtitle: "Giảm 68,7% sai số độ tin cậy và chẩn đoán thẳng điểm yếu trước mất dấu và dữ liệu mới",
    eyebrow: "ĐỘ TIN CẬY VÀ CHỊU NHIỄU",
    speaker: "Huy",
    durationSec: 55,
    stepLabels: ["Hiệu chỉnh ECE", "Nhiễu và Live 2026"],
    objective: "Chứng minh xác suất hiển thị cho người dùng đáng tin cậy, đồng thời chỉ rõ rủi ro tiếng Việt không dấu và dịch chuyển thời gian.",
    takeaway: "Temperature Scaling giảm ECE cấp tập kiểm tra 68,7% mà giữ nguyên argmax; mất dấu (−32,31 pp) và các yếu tố quan sát trên Live 2026 là giới hạn trọng tâm.",
    evidenceRef: "calibration.json; e03_guard_test.json (E05, RQ3c)",
    speakerNotes:
      "Ở bước 1, Temperature Scaling (T = 1,212 khớp trên Dev) giúp giảm ECE-15 trên tập Test 68,7% (từ 0,0356 xuống 0,0112) và giảm NLL trong khi giữ nguyên argmax và Macro-F1. Lưu ý đây là chất lượng hiệu chỉnh ở cấp tập dữ liệu, không bảo đảm độ chính xác của từng dự đoán đơn lẻ. Sang bước 2, kiểm định độ vững tách rõ hai thước đo và hai tập mẫu: (a) 3 phép nhiễu đo bằng Δ Macro-F1 trên đủ 3.963 mẫu Test cho thấy bỏ dấu hoàn toàn làm M4 giảm mạnh nhất (−32,31 pp; ViSoBERT −22,11 pp), còn dấu câu (−1,24 pp) và teencode (−0,98 pp) ảnh hưởng nhẹ; (b) phép kéo dài ký tự cảm xúc được đo riêng bằng Δ NO-SPAM Recall trên 2.911 mẫu gold NO-SPAM (−0,17 pp, từ 96,05% xuống 95,88%) vì chỉ bảo toàn nhãn trên nhóm đánh giá bình thường. Về kiểm tra mô tả trên mẫu Tiki 2026 (178 dòng, Macro-F1 37,63%), nhóm trình bày cả 4 mốc dữ liệu khác nhau (Test 77,18%, Anchor nhãn corpus 76,45%, Anchor nhãn nhóm 56,69%, Live 37,63%): các chênh lệch −19,76 pp và −19,06 pp là khác biệt mô tả giữa các tập dữ liệu khác nhau, không phải phân rã nhân quả. Các yếu tố đi kèm quan sát được gồm lệch tiêu chuẩn gán nhãn trên Anchor, tỷ lệ câu ≤ 5 từ cao trên Live (67/178 dòng, 35/49 lỗi NO-SPAM → SPAM-3), vắng SPAM-1 (support = 0), chỉ một sàn Tiki và κ nội bộ thấp (0,236).",
  },
  {
    id: "s13",
    badge: "13",
    variant: "main",
    title: "Nhận diện khía cạnh và khớp sản phẩm",
    subtitle: "Đo chuyển miền mô hình trích khía cạnh sang sàn TMĐT và phân định vai trò của MatchGate",
    eyebrow: "KHÍA CẠNH VÀ MATCHGATE",
    speaker: "Minh",
    durationSec: 60,
    stepLabels: ["Chuyển miền 30 cặp", "Khớp sản phẩm (MatchGate)"],
    objective: "Thể hiện rõ hiệu quả vượt trội của mô hình học sâu I2, phân tích nguyên nhân sụt Recall khi chuyển miền, và tách bạch MatchGate khỏi bộ lọc spam.",
    takeaway: "I2 đạt 84,11% trên điện thoại và 65,78% trên sàn TMĐT (sụt chủ yếu ở Recall); MatchGate chỉ báo nhầm 1,21%.",
    evidenceRef: "e07_insight_test.json; matchgate_dev_d113_20261208.json; e09_matchgate_test.json",
    speakerNotes:
      "Bước 1 trình bày mô hình nhận diện khía cạnh và cảm xúc (ReviewInsight) trên 30 cặp gồm 10 khía cạnh × 3 sắc thái. Mô hình PhoBERT (I2) vượt xa cách tiếp cận từ điển (I0) và TF-IDF (I1) trên cả hai miền: đạt 84,11% micro-F1 trên tập kiểm tra điện thoại (UIT-ViSD4SA) và trích đúng mệnh đề bằng chứng tới 90,43%. Khi chuyển sang 214 đánh giá đa sản phẩm trên sàn TMĐT (VietTrust-Eval), F1 giảm còn 65,78%: độ chính xác Precision vẫn giữ vững ở 78,41%, nhưng độ bao phủ Recall giảm từ 81,62% xuống 56,65% vì thiếu từ vựng cho các thiết bị ngoài điện thoại như SSD hay router. Sang bước 2 là MatchGate: đây là bộ luật tất định kiểm tra khớp loại sản phẩm, hoàn toàn không phải bộ lọc spam và không sửa nhãn spam. Tại cổng chính sách N19 trên 5 sản phẩm Dev trước khi khóa G2a, Swap Recall đạt 5/13 (38,46%, đạt ngưỡng ≥ 30%), nhưng tỷ lệ báo nhầm gold-MATCH là FRR = 3/54 (5,56%, vượt ngưỡng tối đa ≤ 5%) nên nhóm chốt chế độ chỉ hiển thị cảnh báo tham khảo display_only (D-113). Tách biệt với quyết định Dev đó, kiểm tra độc lập Test E09 ghi nhận Natural FRR rất thấp 1,21% (3/247) và phát hiện 25,84% cặp ghép sai sản phẩm trong bài thử sức ép VietTrust-Swap.",
  },
  {
    id: "s14",
    badge: "14",
    variant: "example",
    title: "Ví dụ minh họa: 6 đánh giá thành báo cáo",
    subtitle: "Theo dõi phân nhóm, trích khía cạnh, cờ sai sản phẩm và ngưỡng đồng thuận tối thiểu 2 đánh giá",
    eyebrow: "VÍ DỤ ĐẦU CUỐI (MÔ PHỎNG)",
    speaker: "Minh",
    durationSec: 55,
    stepLabels: ["6 câu đầu vào", "Phân nhóm & Khía cạnh", "Báo cáo cuối"],
    objective: "Minh họa rõ cơ chế chống bịa nhận định: vì sao Pin thành Điểm mạnh, Tính năng bị giữ lại chưa lập nhận định, khen shop tách riêng và rác bị loại.",
    takeaway: "Mọi điểm mạnh, điểm yếu trên báo cáo đều cần ít nhất 2 đánh giá đồng thuận và liên kết 1-1 tới câu bằng chứng gốc.",
    evidenceRef: "PROJECT_SPEC §6.2–§6.3; SYSTEM_SPEC §4 (ví dụ tự viết)",
    speakerNotes:
      "Đây là ví dụ minh họa đầu cuối hoàn chỉnh cho một sản phẩm Tai nghe Bluetooth với 6 câu đánh giá do nhóm tự soạn. Ở bước 1, đầu vào gồm 2 đánh giá khen pin, 1 đánh giá chê micro, 1 lời khen giao hàng nhanh, 1 chuỗi emoji nhận xu và 1 nhận xét khen «màn hình 4K rất nét» (rõ ràng viết nhầm sản phẩm). Ở bước 2, bộ lọc và bộ định tuyến gửi 4 câu về sản phẩm vào nhóm tổng hợp, đưa câu khen giao hàng sang mục Dịch vụ và tách câu emoji vào nhóm Cần thận trọng; mô hình khía cạnh trích các cặp nhận xét và MatchGate gắn cờ cảnh báo cho câu nhắc màn hình 4K. Ở bước 3, khi tổng hợp với quy tắc tối thiểu 2 đánh giá đồng thuận: chỉ «Pin tốt» đủ 2/2 đánh giá để hiển thị thành Điểm mạnh kèm câu gạch chân gốc; «Micro nhỏ» chỉ có 1 người nêu nên chỉ ghi nhận trong bảng số liệu chứ không lập thành điểm yếu; lời khen giao hàng đứng riêng ở mục Dịch vụ, và câu spam không bao giờ xuất hiện làm bằng chứng.",
  },
  {
    id: "s15",
    badge: "15",
    variant: "main",
    title: "Tác động đầu cuối và truy tìm nguồn lỗi",
    subtitle: "Đánh giá trên 30 sản phẩm độc lập qua 4 chiến lược lọc và phân rã từng lỗi nhận định còn lại",
    eyebrow: "TÁC ĐỘNG ĐẦU CUỐI (RQ5)",
    speaker: "Minh",
    durationSec: 60,
    stepLabels: ["Bốn chiến lược lọc", "Nguồn gốc lỗi báo cáo"],
    objective: "Trình bày ước lượng điểm và 95% bootstrap CI theo giao thức C4 (không kiểm định giả thuyết) và phân định rõ nguồn lỗi từ thành phần nhận diện khía cạnh I2.",
    takeaway: "ReviewGuard cắt 2/3 bằng chứng nhiễm spam (13,74% → 4,59%; 95% CI [−15,02; −4,84] không chứa 0) mà giữ nguyên Recall 75,29% (lọc ngẫu nhiên tụt −10,12 pp).",
    evidenceRef: "e08_endtoend_test.json; e06_error_analysis.json",
    speakerNotes:
      "Trên 30 sản phẩm độc lập (dùng dự đoán OOF theo nhóm sản phẩm N17 để tránh rò rỉ), giao thức C4 chỉ báo cáo ước lượng điểm và khoảng tin cậy bootstrap 95% theo cụm sản phẩm, không chạy kiểm định giả thuyết vì cỡ mẫu 30 sản phẩm còn nhỏ. ReviewGuard (P1) hạ tỷ lệ bằng chứng nhiễm spam từ 13,74% (P0) xuống 4,59% (P1 − P0 = −9,15 pp, 95% CI [−15,02; −4,84] không chứa 0) và giữ nguyên Recall 75,29%, trong khi lọc ngẫu nhiên P_rand làm tụt Recall −10,12 pp [−16,50; −5,43]. Lưu ý sự khác biệt giữa hiệu Precision gộp trên 30 SP (+4,21 pp: 80,00% → 84,21%) và Precision ghép cặp trên 29 SP có ít nhất 1 nhận định (+2,16 pp, 95% CI [0,00; +5,82] chạm biên 0); khoảng tin cậy chứa 0 (như P* − P1) không được diễn giải thành bằng chứng tương đương. Sang bước 2, kiểm toán từng lỗi E06 ghi nhận 9/12 nhận định chưa đủ cơ sở và 19/21 nhận định bị sót quy về lỗi nhận diện khía cạnh của ReviewInsight (I2), bao gồm cả dịch chuyển từ vựng ngoài miền, nhầm lẫn nội miền và độ nhạy tại biên m_min = 2 (7/12 ca), không quy kết toàn bộ cho riêng domain shift; trong khi bộ lọc spam đơn lẻ không gây sót nhận định đúng nào (0/21).",
  },
  {
    id: "s16",
    badge: "16",
    variant: "main",
    title: "Hệ thống thực tế, giới hạn và kết luận",
    subtitle: "Kiến trúc vận hành trên Azure (release-3), kiểm tải 5 phút, đóng góp định lượng và giới hạn",
    eyebrow: "TRIỂN KHAI VÀ KẾT LUẬN",
    speaker: "Huy & Minh",
    durationSec: 60,
    stepLabels: ["Triển khai & Demo", "Đóng góp & Kết luận"],
    objective: "Kết nối bằng chứng khoa học với bản công khai Azure release-3 (Web App v2 + D-131), phương án rollback và tuyên bố trung thực về giới hạn.",
    takeaway: "VietTrust chứng minh hiệu quả định lượng và đáp ứng 6/6 ngưỡng tải 5 phút trên Azure release-3 (bundle 0f54d7e49fa0, 0 lỗi HTTP 5xx/timeout) cùng cam kết trung thực về giới hạn.",
    evidenceRef: "release3_azure_acceptance.json; release3_r05_load_test.json; release.md (release-3); W01",
    speakerNotes:
      "Bước 1 trình bày bản phát hành công khai hiện hành trên Azure Container Apps là release-3 (Web App v2 + D-131, bundle 0f54d7e49fa0, commit ebc7b59, M4 + I2, 2 vCPU / 4 GiB RAM, HTTPS-only, tắt import Tiki), đồng thời giữ release-2 (2377ef1b19bb) trong ACR làm rollback đã duyệt và máy local OPEN-WEB-APP.cmd làm dự phòng offline. Bảng bên phải hiển thị lượt kiểm tải R05 5 phút chính thức trên Azure release-3 (2 người dùng đồng thời: 103/124 HTTP 200, 21 HTTP 429 chống quá tải, 0 lỗi 5xx/timeout, p95 báo cáo 50 đánh giá 10,39 giây <= 20 giây, cold start từ 0 replica 26,5 giây <= 120 giây, bộ nhớ đỉnh VmHWM 2,13 GiB / cgroup 1,29 GiB <= 3,6 GiB), cùng xác minh công khai 6/6 trang Web App v2. Nhóm có thể nhấn phím L để mở ngay phiên Demo trực tiếp 5 phút. Sang bước 2, khép lại bài báo cáo với ba đóng góp định lượng rõ ràng (+5,15 pp vượt cổ điển, giảm 68,7% sai số hiệu chỉnh xác suất, cắt 2/3 bằng chứng nhiễm spam) cùng cam kết trung thực về những điều chưa được xác lập: nhánh ngữ cảnh dùng bộ mã hóa mô tả đóng băng chưa vượt mô hình chỉ đọc đánh giá trên sản phẩm mới, và hệ thống còn nhạy cảm với văn bản mất dấu cũng như bình luận siêu ngắn. Nhóm xin cảm ơn thầy đã lắng nghe và sẵn sàng trả lời câu hỏi phản biện.",
  },
];

export interface StaticSubmissionPage {
  readonly slideId: string;
  readonly step: number;
  readonly staticVariant?: "unified";
  readonly pageLabel: string;
}

/**
 * Complete static submission deck manifest (VT-07):
 * - Single-view / unified static compositions for progressive or scenario slides (S01, S02, S03, S04, S09, S14).
 * - Paired a/b static pages for dual-evidence scientific slides (S05, S06, S07, S08, S10, S11, S12, S13, S15, S16)
 *   so PDF/PPTX submissions preserve 100% of scientific tables, diagrams, and findings without animation or hidden steps.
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
  s09: 2, s10: 0, s11: 0, s12: 0, s13: 0, s14: 2, s15: 0, s16: 1,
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
    title: "Kiểm toán dữ liệu và rò rỉ (Dataset Audit)",
    subtitle: "Chi tiết 5 bộ dữ liệu, SHA-256, 19.836 vs 19.870, chồng lấn 99,3% sản phẩm và 10.093 câu UIT-ViSFD",
    group: "Data & NLP",
    defendsQuestion: "Vì sao không trộn UIT-ViSFD, vì sao bỏ cột clean_*, và 99,3% overlap ảnh hưởng gì?",
    evidenceRef: "DATA_SPEC §2–§7, §13–§16; DATA_FACTS.json",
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
    subtitle: "Kết quả đầy đủ 39 lượt sàng lọc trên cv3_row, quy tắc biên 0,005 và lý do không dùng mô hình lớn hoặc LLM",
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
    defendsQuestion: "Vì sao Accuracy 73,45% ở M0 vô nghĩa? Công thức Macro-F1 trong code tác giả khác phương trình bài báo thế nào?",
    evidenceRef: "ML_SPEC §1.1–§1.3; e03_guard_test.json",
  },
  {
    id: "aI",
    code: "I",
    title: "Chia theo dòng (Row CV) vs Chia theo nhóm sản phẩm (Group CV)",
    subtitle: "Thành phần liên thông theo mô tả chung (1.684 SP thành 1.637 nhóm), so sánh M4/M5 trên hai chế độ và mô tả xáo",
    group: "Evaluation & Stats",
    defendsQuestion: "Gom nhóm theo sản phẩm thôi có đủ không? Vì sao phải tính lại copy_containment khi xáo mô tả?",
    evidenceRef: "ML_SPEC §5, §7.6; m4_group_cv.json; rq1_cv.json",
  },
  {
    id: "aJ",
    code: "J",
    title: "Bootstrap cụm sản phẩm và kiểm định thống kê",
    subtitle: "Lấy mẫu lại theo cụm sản phẩm (B = 2.000, seed 2026), p-value hai phía, Holm-Bonferroni và khoảng tin cậy",
    group: "Evaluation & Stats",
    defendsQuestion: "Vì sao không dùng paired t-test trên các fold CV? Vì sao C2 có p_holm = 0,0500 được kết luận không có ý nghĩa?",
    evidenceRef: "ML_SPEC §12.1; e04_guard_stats.json; rq1_cv.json",
  },
  {
    id: "aK",
    code: "K",
    title: "Hiệu chỉnh xác suất tương tác (Temperature Scaling Lab)",
    subtitle: "Thử kéo nhiệt độ T trực tiếp trên logit minh họa, kiểm chứng bất biến argmax và xem biểu đồ Reliability Dev vs Test",
    group: "Evaluation & Stats",
    defendsQuestion: "Temperature scaling sửa được gì và không sửa được gì? Vì sao vẫn có thể làm đổi trạng thái MIXED_EVIDENCE?",
    evidenceRef: "ML_SPEC §8; calibration.json; e03_guard_test.json",
  },
  {
    id: "aL",
    code: "L",
    title: "ReviewInsight đa nhãn và dịch chuyển 10 khía cạnh",
    subtitle: "So sánh IB, I0, I1, I2, luật phủ định I0, chọn mệnh đề raw-logit và bảng dịch chuyển đủ 10 khía cạnh",
    group: "Pipeline & System",
    defendsQuestion: "Vì sao Recall của I2 giảm từ 81,62% xuống 56,65% trên VietTrust-Eval? Độ trúng mệnh đề bằng chứng đạt bao nhiêu?",
    evidenceRef: "ML_SPEC §16; e07_insight_test.json; e06_error_analysis.json",
  },
  {
    id: "aM",
    code: "M",
    title: "Quy tắc định tuyến, MatchGate và Tổng hợp (m_min = 2)",
    subtitle: "Chuỗi ưu tiên 4 bước của relevance_v1, quy tắc cổng display_only và kết quả stress test VietTrust-Swap",
    group: "Pipeline & System",
    defendsQuestion: "Vì sao MatchGate không chạy active mode? Tỷ lệ phát hiện khác loại và tác động stress test là bao nhiêu?",
    evidenceRef: "PROJECT_SPEC §6.2–§6.3; ML_SPEC §17.7; e09_matchgate_test.json",
  },
  {
    id: "aN",
    code: "N",
    title: "Đánh giá đầu cuối: Bốn chiến lược lọc và hai chuẩn tham chiếu",
    subtitle: "Chi tiết chuẩn spam vs chuẩn khớp, phân biệt chênh lệch Precision tổng hợp (+4,21 pp) với chênh lệch cặp (+2,16 pp)",
    group: "Pipeline & System",
    defendsQuestion: "Oracle P* có phải trần tuyệt đối không? Vì sao Precision của lọc ngẫu nhiên gần bằng P1 nhưng Recall lại giảm mạnh?",
    evidenceRef: "ML_SPEC §17.1–§17.4; e08_endtoend_test.json",
  },
  {
    id: "aO",
    code: "O",
    title: "Phân tích lỗi chi tiết theo 5 lát cắt và độ vững nhiễu",
    subtitle: "Nền tảng (Shopee vs Tiki), độ dài review, số sao, tỷ lệ chép mô tả, danh mục và bảng đủ 4 phép nhiễu × 4 mô hình",
    group: "Evaluation & Stats",
    defendsQuestion: "Tại sao Live 2026 giảm mạnh ở review ≤ 5 từ? Tại sao M5 thua M4 nặng nhất trên Tiki?",
    evidenceRef: "e06_error_analysis.json; e03_guard_test.json",
  },
  {
    id: "aP",
    code: "P",
    title: "Hệ thống, bảo mật và vận hành trên Azure",
    subtitle: "Chuỗi xác minh SHA-256 bundle, bảo mật container, chính sách CSP, quyền riêng tư và kết quả kiểm tải",
    group: "Pipeline & System",
    defendsQuestion: "Hệ thống thực tế khác mô hình thực nghiệm ở điểm nào? Xử lý bảo mật, giới hạn tải và XSS ra sao?",
    evidenceRef: "SYSTEM_SPEC §2, §6–§7; Dockerfile; release3_azure_acceptance.json; release3_r05_load_test.json",
  },
];
