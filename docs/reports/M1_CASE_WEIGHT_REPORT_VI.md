# VietTrust: lowercase và cân bằng lớp giúp gì cho M1?

> Báo cáo có ngày giữ kết quả tại thời điểm lập. [Trạng thái hiện hành](../PROJECT_STATUS.md) ghi các bước hoàn tất sau đó.

**Báo cáo gửi người kiểm thử — 11/11/2026, D-81.** Đã chạy đủ 64 fold fit trên
14.284 review Train, 1.637 nhóm sản phẩm, C=2 và seed 42. Không dùng Dev/Test để
lựa chọn, không fit toàn Train thêm, không thay bundle M1 đang bàn giao.

**Đề xuất:** giữ bundle hiện tại. C_none là ứng viên hợp lý cho một lượt tích hợp
experimental có kiểm soát nếu ưu tiên ổn định case và hạn chế báo spam nhầm.
C_balanced chỉ đáng cân nhắc khi nhóm chấp nhận tăng lỗi báo spam nhầm để giảm
bỏ sót SPAM-1/2. Chưa có recipe tốt nhất trên mọi lớp hoặc đủ căn cứ tự thay production.

## 1. Kết quả trên review gốc

A giữ case; C lowercase riêng nhánh word trước chuẩn hóa thanh điệu và tách từ,
đồng thời lowercase cả hai TF-IDF. `balanced` tính trọng số từ fitting partition.
Không đổi C, ngưỡng, solver hoặc thêm recipe sau khi thấy điểm.

Bảng là **Macro-F1 pooled OOF × 100**. Mean/SD theo fold chỉ để mô tả trong bảng đầy đủ.

| Recipe | cv5_row | gcv5_product | cv3_row | gcv3_product |
|---|---:|---:|---:|---:|
| A_none | 67,3294 | 67,5584 | 66,7460 | 67,2775 |
| A_balanced | 69,4379 | 69,4367 | 69,1661 | 68,7570 |
| C_none | 68,3035 | 67,8018 | 67,5288 | 68,0632 |
| C_balanced | 69,3895 | 69,2648 | 69,0850 | 68,8628 |

M2w C=0,5 vẫn là classical winner lịch sử: 72,3293 trên cv5_row và 72,1788 trên
gcv5_product. Nghiên cứu này không fit lại M2w. LinearSVC không có predict_proba;
không softmax margin để thay phân phối xác suất của LR.

## 2. Cái tăng và cái giảm

Dưới đây là gcv5_product, nơi sản phẩm ở fitting và scoring không giao nhau.
Mẫu số cố định: 10.507 NO-SPAM, 211 SPAM-1 và 1.103 SPAM-2. Các tỷ lệ là phần trăm.

| Recipe | F1 SPAM-1 ×100 | F1 SPAM-2 ×100 | NO bị gán spam | SPAM-1 bị gán NO | SPAM-2 bị gán NO |
|---|---:|---:|---:|---:|---:|
| A_none | 53,2051 | 44,6941 | 2,7030% | 50,7109% | 64,2792% |
| A_balanced | 54,0179 | 55,2223 | 14,4570% | 21,3270% | 25,3853% |
| C_none | 51,9231 | 46,4885 | 2,6173% | 49,7630% | 63,1913% |
| C_balanced | 53,2151 | 55,7260 | 14,8282% | 25,5924% | 23,9347% |

C_balanced so với C_none giảm SPAM-1 bị gán NO từ 105 xuống 54, SPAM-2 từ 697
xuống 264. Nhưng NO bị gán spam tăng từ **275 lên 1.558**, thêm 1.283 false alarm.
Precision SPAM-2 giảm từ 0,739130 xuống 0,459412 dù recall tăng từ 0,339075 lên
0,708069. Đây là đánh đổi lớn; Macro-F1 cao hơn không tự quyết định được mức lỗi
người dùng chấp nhận.

Xác suất LR **chưa calibration**. Trên gcv5_product, C_none → C_balanced làm NLL
tăng 0,358875 → 0,462773; Brier tăng 0,189147 → 0,248822; ECE15 top tăng
0,021013 → 0,066261. Không diễn giải score 0,8 thành độ đúng 80%. D-81 không mở
Dev để fit temperature hoặc đổi threshold.

## 3. Độ ổn định, lát cắt và bất định

C_none và C_balanced có **0 label flip và max absolute probability delta = 0**
trên cả bốn cặp original/lower/upper/mixed đã đo, ở cả bốn regime. Hai nhánh
feature cũng không đổi. Ví dụ gcv5_product, lower↔upper của A_none có 12.045 flip
trên 14.284 dòng; 14.227 raw input thực sự thay đổi. Cả mẫu số toàn bộ và mẫu số
đổi raw đều có trong bảng đầy đủ.

Đây là kết quả của tập biến đổi đã kiểm. Không bảo đảm mọi Unicode hoặc HTML
entity. Regression tự viết `&eacute;` và `&EACUTE;` cho thấy đổi case trước giải mã
HTML có thể tạo khác biệt trước vị trí lowercase của C.

Các lát cắt độ dài, uppercase, ký hiệu/emoji và OOV được đăng ký trước. Ví dụ lát
emoji có 1.550 dòng nhưng chỉ 36 SPAM-1; các lát rất ngắn và uppercase cực đoan
còn ít SPAM-1 hơn. Bảng ghi support từng lớp và cờ low_support. OOV dùng vocabulary
trong fold, nên các recipe có thể có support OOV khác nhau. Không coi bảng lát cắt
là chứng minh một recipe bao quát tốt mọi subgroup.

Đủ 24 khoảng bootstrap theo nhóm sản phẩm, mỗi khoảng có 2.000 draws hợp lệ,
seed 2026. Khoảng Macro-F1 C_none−A_none dương ở hai row-CV, nhưng cả hai group-CV
vẫn chứa 0. Trên gcv5_product, khoảng đó là [-0,005358; 0,010089]. Mọi khoảng
Macro-F1 C_balanced−A_balanced, C_balanced−C_none và mọi khoảng SPAM-1 F1 đều
chứa 0. Đây là phân tích exploratory có điều kiện trên OOF đã fit, chưa hiệu chỉnh
nhiều so sánh và chịu hạn chế do dùng Train thích nghi qua các lượt nghiên cứu.
Khoảng chứa 0 không chứng minh tương đương.

Bảng Pareto mô tả dùng bốn F1 theo lớp, NLL và tỷ lệ flip lower↔upper. C_none trội
A_none ở cv5_row theo sáu chiều này; ba regime còn lại không có recipe bị trội
hoàn toàn. Không dùng bảng Pareto làm quy tắc promotion mới.

## 4. Code đã sửa và điều kiện tích hợp

Đã tái hiện lỗi exporter nhận sublinear_tf=False nhưng loader dựng True, với sai
lệch xác suất 0,00345191435668879 trên câu tự viết. Exporter nay kiểm recipe và
trạng thái fitted trước tạo output. Bundle A cũ vẫn tải được, giữ nguyên hash.
Contract experimental có schema riêng, đầy đủ case/preprocessing/resources,
thứ tự lớp, class_weight, C/seed và calibration.applied=false; raw adapter dùng
chung giữa nghiên cứu, kiểm parity và inference experimental.

Trước khi tạo bundle corpus hoặc thay API, Huy/người tích hợp cần chọn mức báo
spam nhầm và mức bỏ sót chấp nhận được từ bảng cụ thể ở trên. Sau quyết định mới
fit/export ứng viên vào đường riêng và kiểm raw → API/web cùng xác suất, nhãn,
decision state, display text. Mã API của người kiểm thử nằm ngoài checkout nên
chưa được kiểm trong lượt này. Tám probe tự viết không có gold; “tôi bị ngu” và
“tôi rất ngu” vẫn là hai nhóm từ ngữ riêng, không dùng làm benchmark toxicity.

Nhãn spam, decision state và trạng thái MatchGate giữ nghĩa riêng. Ổn định
ReviewGuard giúp routing bớt đổi theo kiểu chữ; chưa chứng minh chất lượng
ReviewInsight, MatchGate hoặc nhận định gộp. p_NO không là độ khớp sản phẩm.
G1 vẫn chờ API/web/URL của Minh và nghiệm thu nhóm; sau G1 mới đi tiếp vòng chọn
ba backbone theo ML_SPEC §7, sau khi xác minh ngân sách hiện hành.

## 5. Bằng chứng và lệnh

- [Bảng đầy đủ](M1_CASE_WEIGHT_TABLES_VI.md): per-class P/R/F1, confusion counts/
  normalized, lỗi từng lớp, stress, feature differences, fold runtime, slices,
  reliability, bootstrap, Pareto và probes tự viết.
- [JSON aggregate](../../reproducibility/metrics/m1_case_weight_v1.json): số gốc,
  nguồn/config/dependency/fold hashes và đối chứng. A_none/C_none khớp D-79 chính
  xác; A_balanced khớp M1w C=2 trên hai manifest 5-fold có đối chứng lịch sử.
- [Hướng dẫn CMD](../M1_CASE_WEIGHT_EXPERIMENT_VI.md#4-chạy-bằng-windows-cmd)
  dùng `.venv` hiện có, output riêng và resume có kiểm hash. Đã chạy `--help` qua CMD.
- [Biên bản kiểm cuối](../../reproducibility/experiments/m1_case_weight_review.md)
  ghi checks, bảo toàn bằng chứng, coverage, file đổi và việc còn chờ. Có 406 test
  qua, 3 skip do thiếu tokenizer local; kết quả local không thay CI.
