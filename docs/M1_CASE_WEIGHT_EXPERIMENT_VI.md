# Nghiên cứu M1: vị trí lowercase và cân bằng lớp — D-81

Ngày đăng ký: 11/11/2026. Người phụ trách: Huy. Phạm vi được phép nằm trong
[prompt triển khai](CODEX_NEXT_SESSION_PROMPT_VI.md); [D-81](../reproducibility/decisions.md#d-81--strict-m1-export-and-finite-case-by-weight-study)
ghi recipe trước khi fit. Đã hoàn tất 64/64 fold fit trên ViSpamReviews Train;
không có full-Train fit thêm. [Báo cáo ngắn](reports/M1_CASE_WEIGHT_REPORT_VI.md),
[bảng đầy đủ](reports/M1_CASE_WEIGHT_TABLES_VI.md) và
[JSON aggregate](../reproducibility/metrics/m1_case_weight_v1.json) giữ kết quả.
Biên bản kiểm cuối ở [hồ sơ D-81](../reproducibility/experiments/m1_case_weight_review.md).

A_none/C_none tái lập cùng giá trị xác suất D-79, max delta=0; A_balanced khớp
metric/confusion của M1w C=2 trên hai chế độ 5-fold có đối chứng lịch sử.
C_none/C_balanced không đổi feature hoặc xác suất trong các stress đã đo. Balanced
giảm bỏ sót nhưng tăng false alarm và làm chất lượng xác suất xấu hơn; chưa chọn
production. 64 job đều hội tụ, không warning; tổng thời gian trong job là
599,667 giây, không gồm chuẩn bị view/bootstrap và không phải latency phục vụ.

## 1. Câu hỏi và hợp đồng

Đo riêng chất lượng trên review gốc, độ ổn định khi đổi case và chất lượng xác suất.
Bốn cấu hình cố định C=2, seed 42, solver lbfgs, max_iter=2000; word TF-IDF 1–2,
char_wb TF-IDF 3–5, min_df=2, sublinear_tf=True, L2 từng nhánh và sau nối.

| ID | Case policy | class_weight |
|---|---|---|
| A_none | Giữ case trước và tại TF-IDF | None |
| A_balanced | Giống A_none | balanced |
| C_none | Lowercase nhánh word sau light, trước tone/segmentation; cả hai TF-IDF lowercase | None |
| C_balanced | Giống C_none | balanced |

Đây là ID experimental. C không phải M1c; A_balanced chỉ đối chiếu với M1w khi
cùng C và manifest. M2w C=0,5 vẫn là classical winner lịch sử. LinearSVC không có
predict_proba; không chuyển margin thành xác suất giả.

Raw text → `project_light_v2` → nhánh word theo policy → tone_v1 → RDRSegmenter →
word TF-IDF. Nhánh char luôn nhận light text, sau đó vectorizer xử lý case theo
policy. Adapter giữ nguyên display_text. D-81 không đổi preprocessing của M2–M5
hoặc ReviewInsight. B chỉ có trong contract experimental để phân biệt lowercase
tại TF-IDF với C; B không là cấu hình thứ năm của nghiên cứu.

## 2. Thiết kế và phép đo

Giữ đủ 14.284 dòng và bốn manifest đã đóng băng: cv5_row, gcv5_product, cv3_row,
gcv3_product. Mỗi recipe/fold có vocabulary, IDF và LR mới, chỉ fit review gốc của
fitting partition. Balanced dùng `n_fit / (4 × n_class_fit)`. Các group dùng D-23;
runner kiểm nhóm sản phẩm không giao nhau trước fit. Tổng là 64 fold fit, không
HPO, không đổi threshold, không thêm recipe sau khi nhìn điểm.

Metric chính là Macro-F1 của OOF gộp với đủ bốn lớp, zero_division=0. Mean/SD theo
fold chỉ mô tả. Báo P/R/F1/support, confusion counts và chuẩn hóa theo hàng,
NO-SPAM bị gán spam, SPAM-1/2 bị gán NO-SPAM và nhầm subtype. NLL, Brier, ECE15
và reliability dùng xác suất LR **chưa calibration**.

Stress views giữ từ ngữ: gốc, thường, HOA, mixed theo D-79. Chỉ chấm validation
bằng model chưa fit các hàng đó. Mỗi cặp có mẫu số toàn bộ và raw thực sự thay đổi,
label flips, mean/p95/max L∞; feature differences tách word và char. So chuỗi sau
light/tone/segmentation modulo lowercase để chẩn đoán nguyên nhân trước TF-IDF.
Không suy rộng kết quả thành bất biến với mọi Unicode hoặc HTML entity.

Lát cắt được đăng ký trước: số đơn vị từ trong bản A gốc, tỷ lệ chữ HOA trong các
ký tự có case, Unicode punctuation/symbol, emoji Extended_Pictographic và OOV của
từng analyzer theo vocabulary trong fold. Ngưỡng cụ thể nằm trong
`configs/experiments/m1_case_weight_v1.yaml`. Các cột này chỉ dùng phân tích.
Ít hơn 50 dòng hoặc lớp nào dưới 20 mẫu được gắn low_support; không kết luận ưu
thế subgroup từ vài mẫu.

Paired bootstrap theo 1.637 product groups, 2.000 draws, seed 2026; ba contrast
C_none−A_none, C_balanced−A_balanced và C_balanced−C_none, cho Macro-F1 và F1
SPAM-1. Khoảng phân vị 95% có điều kiện trên OOF đã fit, mang tính exploratory,
không hiệu chỉnh nhiều so sánh. Việc dùng Train thích nghi qua nhiều nghiên cứu
hạn chế suy luận. Khoảng chứa 0 không chứng minh tương đương hay không thua kém.

Tám câu tự viết dùng model cv5 fold 0 của từng arm. Hai câu “tôi bị ngu” và “tôi rất
ngu” là hai nhóm riêng. Chúng không có gold, không tham gia metric benchmark và
không cần thêm full-Train fit. ReviewGuard không là toxicity detector.

## 3. Sửa export và giới hạn tích hợp

Regression đã tái hiện sai lệch 0,00345191435668879 khi exporter nhận TF-IDF
sublinear_tf=False nhưng loader dựng True. Exporter legacy giờ kiểm recipe đầy đủ,
cấu trúc branch/column, L2, classifier và trạng thái fitted trước tạo output.
Default và bundle A đã bàn giao giữ nguyên.

`models/m1_experimental.py` có contract `m1_experimental_arrays_v1`, ghi case policy
và vị trí áp dụng, recipe, L2, resources, labels, C, seed, class_weight và
calibration.applied=false. Loader kiểm manifest, schema/version, shape, finite;
NumPy luôn allow_pickle=False. Loader legacy từ chối bundle experimental.
`RawM1Adapter` dùng chung cho CV, kiểm export/load parity và inference experimental.
Chỉ tạo bundle synthetic trong test; chưa tạo bundle corpus toàn Train.

Chọn ứng viên cần quyết định mức false spam alarm và mức bỏ sót từng lớp chấp nhận
được. Chưa có promotion rule cho baseline mới. Trước tích hợp cần fit/export ứng
viên riêng sau quyết định, kiểm raw → API/web, bốn xác suất, nhãn, trạng thái và
display text. Mã ứng dụng của người kiểm thử không có trong checkout.

## 4. Chạy bằng Windows CMD

Cần `.venv` Python 3.11 với dependencies ghim, Java 17, resources segmentation,
corpus/cache đúng hash, bốn manifest và các artifact đối chứng D-79 cùng bundle A.
Runner kiểm nguồn trước parse Train; kiểm byte held-out không đọc nhãn held-out.
Thiếu tài nguyên thì dừng, không tạo lại fold hoặc sửa hash để vượt lỗi.

```bat
cd /d "D:\TAI_LIEU_HCMUS_K24\Năm 3 - Kì 1\Nhập môn học máy\Project-ML\reviewtrust-vn"
chcp 65001
".venv\Scripts\python.exe" -X utf8 scripts\run_m1_case_weight.py --help
".venv\Scripts\python.exe" -X utf8 scripts\run_m1_case_weight.py --output "artifacts\experiments\m1_case_weight_v1"
```

Cùng output và identity sẽ kiểm và dùng lại fold đã hoàn tất. D-81 chỉ cho phép
64 fit đã đăng ký; một run fit thêm cần quyết định và output riêng, không nằm
trong lệnh resume này. Runner từ chối nguồn/config khác, checksum sai và fold đã bắt đầu
nhưng chưa hoàn tất; giữ evidence để điều tra, không tự fit thêm vượt kế hoạch.
Một interruption giữa các job hoàn tất có thể chạy tiếp bằng chính lệnh cũ.
Chỉ dùng `summary.json` sau khi đủ 64 job và đối chứng đạt.

```bat
".venv\Scripts\python.exe" -m pytest tests\test_m1_contract.py tests\test_m1_experimental.py tests\test_case_weight.py -q
".venv\Scripts\python.exe" -m ruff check .
".venv\Scripts\python.exe" -m mypy src
".venv\Scripts\python.exe" -m pytest -q -ra
".venv\Scripts\python.exe" -I scripts\validate_docs.py .
git diff --check
```

Artifact riêng tư nằm dưới output ignored: snapshots source/config, identity,
per-fold probabilities/OOV, checksum, convergence và runtime. OOF gộp có shape
`(14284,4,4)`: dòng Train gốc × original/lower/upper/mixed × NO-SPAM/SPAM-1/SPAM-2/SPAM-3.
Không commit array, vocabulary corpus hoặc trọng số. Public JSON chỉ giữ aggregate,
hash và probes tự viết. D-78/D-79, registry lịch sử và bundle A là nguồn đối chứng
chỉ đọc; không viết lại hash cũ theo source D-81.

## 5. Ý nghĩa đối với sản phẩm và bước tiếp theo

Ổn định ReviewGuard giúp routing ít thay đổi khi người dùng đổi kiểu chữ. Nó không
bảo đảm review đúng, hữu ích hoặc khớp sản phẩm. Routing vẫn theo PROJECT_SPEC §6;
ReviewInsight nhận diện khía cạnh/cảm xúc; MatchGate kiểm ngữ cảnh sản phẩm riêng;
aggregation đếm evidence và dùng template cố định. Không thêm toxicity label,
trust/product/star score hoặc tóm tắt sinh tự do. p_NO không là xác suất khớp sản
phẩm. Missing/unusable description dùng M4 kèm cảnh báo theo SYSTEM_SPEC §3.3;
lỗi M5 vẫn là lỗi, không silent fallback.

G1 còn phần API/web/URL công khai của Minh và nghiệm thu chung Huy/Minh; A04 còn
lượt độc lập của Minh, agreement và adjudication; B06 còn xác nhận nộp. Audit mới
phát hiện score I0 cần được đối chiếu khi Minh làm runtime; không sửa lexicon hay
điểm Dev đã lưu. [Biên bản audit](../reproducibility/reviews/baseline_2026_11_11.md)
ghi rõ phát hiện ngoài phạm vi và giới hạn coverage.

Sau G1, Huy thực hiện screen ba backbone theo ML_SPEC §7.3, loss study/seed đã
đăng ký, group CV, M5 và shuffled-description control; quyết định promotion theo
§7.4 và đo CPU latency. Không chọn seed tốt nhất hoặc dùng ensemble. Minh tiếp tục
ReviewInsight và các rule theo owner hiện hành. N01/N02 mới là smoke/timing.
Quota D-75 là snapshot lịch sử; xác minh ngân sách hiện hành trước lượt neural.
G2a, G2, G3, G4 và G5 giữ nguyên thứ tự. D-81 không chạy neural, Dev/Test hoặc deploy.

## 6. Sau D-81

D-82 s?a source I0 v? th?m safety helper, n?n identity to?n source hi?n h?nh kh?c run D-81. Kh?ng ch?y resume D-81 b?ng source m?i ho?c s?a hash c?. Khi c?n replay, d?ng snapshot source D-81 trong checkout ri?ng v? gi? b?ng ch?ng g?c. [H??ng d?n D-82](M1_CANDIDATE_INTEGRATION_VI.md) ghi bundle th? t?ch h?p ri?ng; ph?n k?t qu?, s? ki?m v? pending trong h? s? D-81 v?n m? t? th?i ?i?m D-81.
