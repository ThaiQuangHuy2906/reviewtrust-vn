# Thí nghiệm M1 về chữ HOA và chữ thường — D-78

Ngày thực hiện: 11/11/2026. Người phụ trách thí nghiệm: Huy. Trạng thái hiện tại của dự án nằm ở [PROJECT_STATUS](PROJECT_STATUS.md). Quy trình ML gốc nằm ở [ML_SPEC §4–§5](ML_SPEC.md#4-classical-models). [D-78](../reproducibility/decisions.md#d-78--controlled-m1-lowercase-experiment) đăng ký phạm vi khác biệt trước khi chạy.

Mục 1–6 giữ báo cáo A/B của D-78. Mục 7 ghi nghiên cứu C được cho phép sau đó theo D-79 và hướng tiếp theo hiện hành. [Bản gửi người kiểm thử](reports/M1_CASE_REPORT_VI.md) tổng hợp hai lượt nghiên cứu, hai ảnh và lệnh CMD mới. Số test ở mục 5 là snapshot D-78; kiểm cuối D-79 nằm trong hồ sơ riêng.

**Bước tiếp theo đã thực hiện:** [D-81 — case × class weight](M1_CASE_WEIGHT_EXPERIMENT_VI.md)
tiếp nối hướng đề xuất của D-79, với hợp đồng export và nghiên cứu bốn recipe.
Các số và lệnh A/B/C bên dưới giữ phạm vi D-78/D-79; không dùng chúng thay kết quả D-81.

## 1. Câu hỏi và phạm vi

Thí nghiệm kiểm tra hai đại lượng riêng: chất lượng phân loại review gốc và độ ổn định khi chỉ đổi hoa/thường. Không giả định hai đại lượng cùng tăng.

- A: M1 với `lowercase=False` ở cả word và char TF-IDF.
- B: cùng M1, chỉ đổi hai cờ thành `lowercase=True`.

`models/baseline_m1_week6/card.json` thực tế ghi `C=2`, seed 42, 14.284 dòng Train, `T=1` và `calibration.applied=false`. Runner kiểm manifest và các tệp bundle trước khi đọc metadata. Đây là bundle tạm bàn giao G1, chưa phải mô hình phát hành G5. Thí nghiệm không đổi bundle, registry lịch sử, API/web hoặc cấu hình `classical_v1.yaml`.

## 2. Nguyên nhân có thể gây khác biệt

Đường word: raw → `project_light_v2` → bảng `tone_v1` → RDRSegmenter → word TF-IDF (1–2). Đường char: raw → `project_light_v2` → char_wb TF-IDF (3–5). Hai nhánh dùng `min_df=2`, `sublinear_tf=True`, chuẩn hóa L2 từng nhánh rồi L2 sau nối, sau đó Logistic Regression `lbfgs`, `max_iter=2000`, `class_weight=None`.

`project_light_v2` giải mã HTML một lần, NFC, gộp whitespace và xóa C0/C1. Hàm giữ chữ HOA. Bảng thanh điệu thay chuỗi có phân biệt hoa/thường: `hòa` → `hoà`, nhưng không có phép tương ứng cho `HÒA`. RDRSegmenter có thể đặt ranh giới từ khác nhau khi đổi cách viết. Dấu `_` trong từ đã tách vẫn là một phần token của word TF-IDF.

Với A, `sản_phẩm` và `SẢN_PHẨM` có thể thành hai feature khác nhau. `min_df=2` còn có thể loại riêng biến thể hiếm. Văn bản toàn HOA có thể làm nhiều feature không thuộc vocabulary, khiến intercept và những feature còn lại chi phối dự đoán. Đây là giả thuyết cơ chế, không phải kết luận rằng mọi câu toàn HOA đều có vector rỗng.

Lowercase của TF-IDF chạy sau segmentation. Vì vậy, B không ghép lại được `SẢN PHẨM` thành `sản_phẩm` và không sửa được khác biệt thanh điệu đã tạo trước đó. Tham số này chỉ đổi chữ trong đầu vào từng vectorizer, theo [tài liệu scikit-learn 1.9.1](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html). RDRSegmenter dùng kiểm chữ HOA/thường trong bước tách từ ban đầu, theo [code tại commit đã ghim](https://github.com/vncorenlp/VnCoreNLP/blob/62bbc58fe5d113c898eae112656be97dcf50b3a0/src/main/java/vn/corenlp/wordsegmenter/WordSegmenter.java#L102). Raw HTML entity có tên phân biệt hoa/thường cũng có thể tạo khác biệt khi đổi raw case. Runner đo mức bằng nhau ở các bước để phân biệt các nguyên nhân.

## 3. Cách kiểm soát thí nghiệm

Runner kiểm 12 hash nguồn của DATA_SPEC §2/§13.1 trước khi nạp Train. Kiểm byte Dev/Test không phân tích nhãn, không chạy mô hình trên các tập đó. Runner giữ đủ 14.284 dòng benchmark, đọc bằng loader `keep_default_na=False`, lấy raw `comment`, không dùng `clean_*`.

Mỗi cấu hình chạy `cv5_row`, `gcv5_product`, `cv3_row`, `gcv3_product` đã đóng băng. Các group dùng thành phần liên thông sản phẩm chung mô tả theo D-23. Runner kiểm group không giao nhau. Mỗi fold fit vocabulary, IDF và LR mới trên đúng fitting partition, với cùng `C=2`, seed 42 và hai CPU thread. Không dùng hệ số hoặc vocabulary A để tạo B. Không chạy tìm C, chọn seed hoặc calibration.

Raw review tạo ba view `original`, `lower`, `upper`. Mỗi view đi lại toàn bộ đường tiền xử lý. View gốc phải khớp toàn bộ cache đã kiểm hash trước khi fit. Chỉ view gốc của fitting partition được dùng để huấn luyện. Mọi phép đo chất lượng và ổn định trên corpus đều dùng validation OOF của fold tương ứng. Metric trên view biến đổi dùng nhãn corpus gốc và là phép đo stress, không phải một bộ gold mới.

Macro-F1 dùng đủ bốn nhãn và `zero_division=0`. JSON giữ Precision/Recall/F1/support từng lớp, confusion counts và row-normalized, macro P/R, accuracy, weighted F1 và các metric xác suất đã đăng ký. Xác suất M1 chưa hiệu chỉnh. Khoảng cách giữa hai phân phối không phải độ tin cậy đã hiệu chuẩn.

Mỗi cặp đo tỷ lệ đổi argmax, trung bình/p95/tối đa `L∞ = max_k |p_k(x)-p_k(x')|`, mean total variation và chênh lệch tuyệt đối từng lớp. Báo cáo có cả mẫu số toàn bộ Train và mẫu số các raw input thực sự thay đổi. Review chỉ có ký tự không mang case có thể thuộc nhóm không thay đổi.

Có 32 fit CV, rồi hai fit toàn Train A/B chỉ để thử câu tự viết và đối chiếu A với bundle đã bàn giao. Không báo chất lượng in-sample từ hai fit cuối. Không xem dự đoán corpus trong lúc gán nhãn Eval/Anchor. Ví dụ công khai chỉ dùng sáu câu tự viết trong YAML.

## 4. Chạy lại bằng CMD trên Windows

Chạy từ thư mục gốc repo trong Command Prompt. Dùng Python 3.11 và môi trường đúng pin theo [CONTRIBUTING](../CONTRIBUTING.md#1-cài-đặt-lần-đầu). Máy cần Java 17, corpus riêng tư đúng hash, bốn manifest gốc, cache v2 đúng hash, `models/vncorenlp/`, và bundle M1 đã bàn giao. Không tạo lại manifest hoặc ghi đè cache để vượt lỗi hash.

```bat
chcp 65001
.venv\Scripts\python.exe -X utf8 scripts\run_m1_lowercase.py --output artifacts\experiments\m1_lowercase_rerun_01
```

Tên thư mục output là định danh lượt chạy. Nếu tên đã tồn tại, chọn tên mới. Runner từ chối ghi đè và yêu cầu output nằm dưới `artifacts/experiments/`. Runner dừng khi thiếu dữ liệu, hash sai, môi trường khác bundle, segmentation gốc lệch cache hoặc LR không hội tụ. Lỗi từ thư viện chỉ in tên loại exception để tránh lộ review. Nếu lượt chạy dừng, giữ các file đã có để kiểm tra; không dùng summary của lượt chưa hoàn tất.

Runner chỉ in số tổng hợp. `summary.json` chứa báo cáo cuối. `config.json`, YAML thí nghiệm, cấu hình segmenter và bảng thanh điệu giữ cấu hình thực tế, source hashes, lock, commit/dirty status và phiên bản thư viện. JSON của mỗi manifest giữ kết quả đã hoàn tất. Các mảng `private/<manifest>/A.npy` và `B.npy` có shape `(14284, 3, 4)`, theo thứ tự dòng Train gốc, thứ tự view `original/lower/upper`, thứ tự lớp `NO-SPAM/SPAM-1/SPAM-2/SPAM-3`. Chỉ nạp bằng `np.load(..., allow_pickle=False)` và kiểm hash trong JSON tương ứng. Các mảng này ở đường dẫn bị Git bỏ qua, không đưa lên GitHub.

```bat
.venv\Scripts\python.exe -m pytest tests\test_m1_lowercase.py tests\test_classical.py tests\test_classical_bundle.py -q
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -I scripts\validate_docs.py .
```

Phân tích khoảng tin cậy dùng lại đúng snapshot OOF gốc đã kiểm, không huấn luyện lại. Để tính lại với output mới:

```bat
.venv\Scripts\python.exe -X utf8 scripts\analyze_m1_lowercase.py --output artifacts\experiments\m1_lowercase_bootstrap_rerun_01.json
```

Lệnh này cần giữ `artifacts/experiments/m1_lowercase_v1/` của lượt gốc. Nó kiểm hash summary và tám mảng OOF trước khi tính. Một lượt huấn luyện lại với summary khác cần được xác minh và ghi nhận riêng; không sửa snapshot kiểm gốc để ép runner nhận.

## 5. Kết quả và quyết định

Đã chạy local đủ 34 fit ngày 11/11/2026: 32 fit CV và hai fit toàn Train cho câu tự viết. Số đo lấy từ [JSON tổng hợp](../reproducibility/metrics/m1_lowercase_v1.json). OOF riêng tư và snapshot cấu hình ở `artifacts/experiments/m1_lowercase_v1/`. A khớp chính xác hai Macro-F1 lịch sử trên manifest năm fold. A refit khớp xác suất bundle trên cả 18 view câu tự viết, sai lệch tuyệt đối tối đa 0. Bundle và manifest không đổi. Mọi view gốc khớp cache. Không thiếu điều kiện chạy trên máy này.

### 5.1 Chất lượng trên review gốc

Macro-F1 dưới đây tính trên OOF gộp đủ 14.284 dòng, không phải trung bình các fold.

| Manifest | A | B | B − A |
|---|---:|---:|---:|
| `cv5_row` | 0.673294 | 0.682855 | +0.009561 |
| `gcv5_product` | 0.675584 | 0.676697 | +0.001113 |
| `cv3_row` | 0.667460 | 0.673479 | +0.006018 |
| `gcv3_product` | 0.672775 | 0.679981 | +0.007206 |

### 5.2 Precision, Recall, F1 và support

| Manifest | Mô hình | Lớp | Precision | Recall | F1 | Support |
|---|---|---|---:|---:|---:|---:|
| `cv5_row` | A | NO-SPAM | 0.875932 | 0.972970 | 0.921905 | 10507 |
| `cv5_row` | A | SPAM-1 | 0.782178 | 0.374408 | 0.506410 | 211 |
| `cv5_row` | A | SPAM-2 | 0.727096 | 0.338169 | 0.461634 | 1103 |
| `cv5_row` | A | SPAM-3 | 0.896448 | 0.727568 | 0.803227 | 2463 |
| `cv5_row` | B | NO-SPAM | 0.877208 | 0.973637 | 0.922910 | 10507 |
| `cv5_row` | B | SPAM-1 | 0.788462 | 0.388626 | 0.520635 | 211 |
| `cv5_row` | B | SPAM-2 | 0.744802 | 0.357208 | 0.482843 | 1103 |
| `cv5_row` | B | SPAM-3 | 0.900955 | 0.727568 | 0.805031 | 2463 |
| `gcv5_product` | A | NO-SPAM | 0.874807 | 0.972970 | 0.921281 | 10507 |
| `gcv5_product` | A | SPAM-1 | 0.821782 | 0.393365 | 0.532051 | 211 |
| `gcv5_product` | A | SPAM-2 | 0.717435 | 0.324569 | 0.446941 | 1103 |
| `gcv5_product` | A | SPAM-3 | 0.895395 | 0.726350 | 0.802062 | 2463 |
| `gcv5_product` | B | NO-SPAM | 0.876296 | 0.973541 | 0.922362 | 10507 |
| `gcv5_product` | B | SPAM-1 | 0.800000 | 0.379147 | 0.514469 | 211 |
| `gcv5_product` | B | SPAM-2 | 0.739645 | 0.339982 | 0.465839 | 1103 |
| `gcv5_product` | B | SPAM-3 | 0.896208 | 0.729192 | 0.804119 | 2463 |
| `cv3_row` | A | NO-SPAM | 0.872398 | 0.973446 | 0.920157 | 10507 |
| `cv3_row` | A | SPAM-1 | 0.812500 | 0.369668 | 0.508143 | 211 |
| `cv3_row` | A | SPAM-2 | 0.724638 | 0.317316 | 0.441362 | 1103 |
| `cv3_row` | A | SPAM-3 | 0.897527 | 0.721884 | 0.800180 | 2463 |
| `cv3_row` | B | NO-SPAM | 0.874220 | 0.973732 | 0.921297 | 10507 |
| `cv3_row` | B | SPAM-1 | 0.787879 | 0.369668 | 0.503226 | 211 |
| `cv3_row` | B | SPAM-2 | 0.731286 | 0.345422 | 0.469212 | 1103 |
| `cv3_row` | B | SPAM-3 | 0.902601 | 0.718636 | 0.800181 | 2463 |
| `gcv3_product` | A | NO-SPAM | 0.871184 | 0.975159 | 0.920244 | 10507 |
| `gcv3_product` | A | SPAM-1 | 0.805825 | 0.393365 | 0.528662 | 211 |
| `gcv3_product` | A | SPAM-2 | 0.751592 | 0.320943 | 0.449809 | 1103 |
| `gcv3_product` | A | SPAM-3 | 0.896870 | 0.709704 | 0.792384 | 2463 |
| `gcv3_product` | B | NO-SPAM | 0.874446 | 0.975730 | 0.922316 | 10507 |
| `gcv3_product` | B | SPAM-1 | 0.798077 | 0.393365 | 0.526984 | 211 |
| `gcv3_product` | B | SPAM-2 | 0.775000 | 0.337262 | 0.469994 | 1103 |
| `gcv3_product` | B | SPAM-3 | 0.899291 | 0.721478 | 0.800631 | 2463 |

### 5.3 Confusion matrix

Hàng là nhãn thật, cột là nhãn dự đoán. Cả hai cùng thứ tự NO-SPAM, SPAM-1, SPAM-2, SPAM-3. Bản chuẩn hóa theo hàng và các metric phụ nằm trong JSON.

`cv5_row`, A:

```text
10223    16   118   150
  107    79     0    25
  698     0   373    32
  643     6    22  1792
```

`cv5_row`, B:

```text
10230    15   117   145
  106    82     1    22
  679     0   394    30
  647     7    17  1792
```

`gcv5_product`, A:

```text
10223    11   121   152
  107    83     0    21
  709     0   358    36
  647     7    20  1789
```

`gcv5_product`, B:

```text
10229    13   112   153
  106    80     1    24
  697     0   375    31
  641     7    19  1796
```

`cv3_row`, A:

```text
10228    12   114   153
  112    78     0    21
  724     0   350    29
  660     6    19  1778
```

`cv3_row`, B:

```text
10231    15   120   141
  112    78     1    20
  692     0   381    30
  668     6    19  1770
```

`gcv3_product`, A:

```text
10246    14    97   150
  107    83     0    21
  719     0   354    30
  689     6    20  1748
```

`gcv3_product`, B:

```text
10252    15    90   150
  109    83     0    19
  701     0   372    30
  662     6    18  1777
```

### 5.4 Độ ổn định của raw lower so với raw upper

Tỷ lệ dùng mẫu số toàn bộ 14.284 dòng. Có 14.227 dòng thực sự đổi raw text. JSON có tỷ lệ và mean L∞ trên riêng mẫu số đó, cùng hai cặp original/lower và original/upper. Đây là stress test với biến đổi có kiểm soát, không phải tỷ lệ lỗi triển khai hoặc tần suất input viết HOA trong thực tế.

| Manifest | Mô hình | Đổi nhãn | Tỷ lệ | Mean L∞ | p95 L∞ | Max L∞ |
|---|---|---:|---:|---:|---:|---:|
| `cv5_row` | A | 12027 | 84.1991% | 0.599823 | 0.844149 | 0.946160 |
| `cv5_row` | B | 5 | 0.0350% | 0.000293 | 0.000000 | 0.135523 |
| `gcv5_product` | A | 12045 | 84.3251% | 0.598913 | 0.840184 | 0.944072 |
| `gcv5_product` | B | 3 | 0.0210% | 0.000286 | 0.000000 | 0.109221 |
| `cv3_row` | A | 12099 | 84.7032% | 0.601421 | 0.842643 | 0.947613 |
| `cv3_row` | B | 3 | 0.0210% | 0.000276 | 0.000000 | 0.130748 |
| `gcv3_product` | A | 11958 | 83.7160% | 0.598305 | 0.841891 | 0.953421 |
| `gcv3_product` | B | 1 | 0.0070% | 0.000290 | 0.000000 | 0.085778 |

Cặp lower/upper khớp modulo lowercase sau light normalization ở 14.284/14.284 dòng, sau tone normalization ở 14.029 dòng và sau segmentation ở 13.414 dòng. Như vậy có 255 dòng khác sau bước tone và 870 dòng khác sau segmentation. Các tập khác biệt có thể chồng lấn. Trên `cv5_row`, B có 400 dòng khác feature word và 0 dòng khác feature char. Không phải mọi khác biệt chuỗi đều đổi feature, và không phải mọi khác biệt feature đều đổi argmax. p95 L∞ của B bằng 0 không có nghĩa mọi cặp đều giống nhau.

### 5.5 Câu tự viết

Mỗi hàng so đúng một câu viết thường với chính câu đó viết HOA toàn bộ. Mô hình fit toàn Train chỉ phục vụ minh họa và kiểm đường inference. Các câu không có nhãn gold; không dùng chúng để chấm chất lượng hoặc chọn cấu hình.

| Câu viết thường | A: thường → HOA | B: thường → HOA | L∞ A | L∞ B |
|---|---|---|---:|---:|
| sản phẩm rất tốt | NO-SPAM → NO-SPAM | NO-SPAM → NO-SPAM | 0.462141 | 0.000000 |
| tôi bị ngu | NO-SPAM → SPAM-3 | SPAM-3 → SPAM-3 | 0.369656 | 0.000000 |
| hàng giao nhanh | SPAM-2 → SPAM-3 | SPAM-2 → SPAM-2 | 0.797739 | 0.000000 |
| máy dùng rất tệ | NO-SPAM → SPAM-3 | NO-SPAM → NO-SPAM | 0.551849 | 0.000000 |
| điện thoại có màn hình đẹp | NO-SPAM → SPAM-3 | NO-SPAM → NO-SPAM | 0.742191 | 0.000000 |
| hòa hợp và ủy quyền | SPAM-3 → SPAM-3 | SPAM-3 → SPAM-3 | 0.265847 | 0.192728 |

B cho phân phối giống hệt giữa lower/upper ở năm câu đầu. Với “hòa hợp và ủy quyền”, segmentation là `hoà_hợp và uỷ_quyền` so với `HÒA HỢP VÀ ỦY QUYỀN`. Lowercase tại TF-IDF vẫn để lại khác biệt cả thanh điệu lẫn ranh giới từ. Hai view cùng dự đoán SPAM-3, nhưng L∞ là 0,192728. Bản JSON giữ đủ bốn xác suất của mỗi view, chưa hiệu chỉnh.

### 5.6 Trade-off và kết luận

B làm giảm mạnh thay đổi dự đoán do case và tăng Macro-F1 quan sát được ở cả bốn manifest. Gộp feature hoa/thường có thể giảm độ thưa và tránh mất feature do min_df. Đổi lại, B bỏ tín hiệu kiểu viết có thể phân biệt nhấn mạnh, chữ viết tắt, tên riêng hoặc template spam. Thí nghiệm này không tách từng cơ chế đó để định lượng riêng.

Trên `gcv5_product`, mức tăng Macro-F1 chỉ 0,001113, tương đương 0,1113 điểm phần trăm. F1 SPAM-1 giảm 0,017582, từ 0,532051 xuống 0,514469 (support 211). B sửa đúng 176 lỗi của A nhưng làm sai 149 dòng A đã đúng. Trên `cv5_row`, hai số lần lượt là 181 và 150. Vì vậy, ổn định hơn không đồng nghĩa từng lớp hoặc từng review đều tốt hơn.

Kết luận hiện tại: giữ baseline A đã bàn giao và giữ B như ứng viên experimental có bằng chứng về độ ổn định. Phân tích khoảng tin cậy bổ sung ở mục 5.7 chưa cho cơ sở rõ về mức tăng Macro-F1 trên sản phẩm chưa gặp. Nếu tiếp tục kiểm độ nhạy case, nên đăng ký thí nghiệm riêng về lowercase trước tone normalization và segmentation, giữ nguyên C và folds. Không chỉ thêm `text.lower()` vào đường inference của A: thay vị trí tiền xử lý cần fit lại và đánh giá cả đường Train/inference tương ứng. Các fold tương quan, không phải mẫu độc lập, và C=2 đã được chọn cho A trong nghiên cứu trước. Không dùng kết quả này để tuyên bố ưu thế trên Test hoặc chọn lại theo Dev/Test.

Kiểm local: Ruff đạt, mypy đạt với 64 source files, 350 test qua và 3 bỏ qua. Bộ tập trung có 18 test qua. PyJNIus in diagnostic Windows `access violation` khi khởi tạo JVM trong pytest, giống hiện tượng đã ghi ở D05; suite kết thúc exit 0. [Hồ sơ rà soát](../reproducibility/experiments/m1_lowercase_review.md) và [kiểm OOF đã lưu](../reproducibility/experiments/m1_lowercase_validation.json) ghi đối chiếu cuối. Chưa chạy CI, commit, push, merge hoặc triển khai từ lượt này.

### 5.7 Khoảng tin cậy bổ sung từ OOF đã lưu

Đã tính paired product-group bootstrap với 1.637 cụm D-23, 2.000 lần lấy mẫu và seed 2026. Cùng mỗi lần lấy mẫu, giữ nguyên các dòng của cụm và dùng chúng cho cả A/B. Chiều chênh lệch là B − A. Recipe được ghi trước khi tính trong D-78; [kết quả riêng](../reproducibility/metrics/m1_lowercase_bootstrap_v1.json) giữ hash snapshot nguồn và code phân tích. Cả tám khoảng đều có đủ 2.000 mẫu bootstrap hợp lệ. Không refit mô hình hoặc đổi dự đoán.

| Manifest | Δ Macro-F1 | Khoảng phân vị 95% | Δ F1 SPAM-1 | Khoảng phân vị 95% |
|---|---:|---|---:|---|
| `cv5_row` | +0,009561 | [+0,001730; +0,018419] | +0,014225 | [−0,012013; +0,042527] |
| `gcv5_product` | +0,001113 | [−0,007037; +0,009294] | −0,017582 | [−0,044272; +0,007464] |
| `cv3_row` | +0,006018 | [−0,001199; +0,013071] | −0,004918 | [−0,025821; +0,015518] |
| `gcv3_product` | +0,007206 | [−0,001022; +0,015865] | −0,001678 | [−0,027417; +0,024405] |

Chỉ khoảng Macro-F1 của `cv5_row` nằm hoàn toàn trên 0. Hai chế độ product-group đều còn chứa 0. Các khoảng SPAM-1 cũng chứa 0, nên chưa phân biệt rõ mức giảm quan sát được với dao động lấy mẫu. Điều này không chứng minh A/B tương đương hoặc B không làm giảm chất lượng SPAM-1.

Đây là phân tích exploratory có điều kiện trên mô hình OOF đã fit, chưa điều chỉnh nhiều so sánh. Khoảng không bao gồm bất định do fit lại, chọn C hoặc thay fold. Không áp dụng nó như kiểm định ưu thế xác nhận theo ML_SPEC §12, hoặc bằng chứng cho Test. Khuyến nghị giữ baseline và không mở thêm HPO M1 chỉ để tìm một kết quả dương. Nếu độ ổn định case là yêu cầu tiếp theo, đăng ký riêng thay đổi tiền xử lý rồi đánh giá trên cùng Train folds trước khi đề xuất bundle mới.

## 6. Các tệp triển khai

- `configs/experiments/m1_lowercase_v1.yaml`: recipe cố định.
- `src/reviewtrust/features/tfidf.py`: cờ `lowercase=False` mặc định cho cả hai giao diện đầu vào.
- `src/reviewtrust/models/classical.py`: tùy chọn experimental chỉ cho M1, không mở cho mô hình khác.
- `src/reviewtrust/models/classical_bundle.py`: từ chối export B qua định dạng legacy cố định lowercase False.
- `src/reviewtrust/training/lowercase.py`: chuẩn bị raw case views, paired OOF, metric, chẩn đoán feature và lưu artifact tách biệt.
- `scripts/run_m1_lowercase.py`: CLI chỉ in số tổng hợp.
- `scripts/analyze_m1_lowercase.py` và `configs/experiments/m1_lowercase_bootstrap_v1.yaml`: phân tích bất định từ snapshot OOF đã kiểm, không fit lại.
- `tests/test_m1_lowercase.py`: regression về mặc định, fit theo fold, segmentation, xác suất và export.

Định dạng export experimental mới và thay thế bundle không thuộc lượt này. Nếu nhóm chọn B sau khi rà bằng chứng, cần một thay đổi được phép riêng để phiên bản hóa metadata vectorizer và kiểm round-trip/inference trước khi tích hợp.

## 7. Bổ sung D-79: lowercase trước chuẩn hóa dấu và segmentation

Ngày 11/11/2026, Huy cho phép thực hiện hướng kiểm tiếp theo và yêu cầu báo cáo gửi người kiểm thử. [Bản giải thích để chia sẻ](reports/M1_CASE_REPORT_VI.md) tách ý nghĩa hai ảnh khỏi phép đo case-only. Hai ảnh đổi từ ‘bị’ thành ‘rất’, cùng nhãn NO-SPAM nhưng khác trạng thái. A local tái hiện đúng p(NO-SPAM) 0,5404429609299237 và 0,48774616389097547; chưa kiểm toàn bộ mã phục vụ bên nhận.

C giữ recipe B nhưng lowercase đầu vào word ngay sau bước chuẩn hóa nhẹ, trước cả tone table và RDRSegmenter. Nhánh char giữ light text như B. Không đổi hàm dùng chung, tài nguyên, cache, raw/display text, C=2 hoặc seed 42. C không phải model M1c. [D-79](../reproducibility/decisions.md#d-79--m1-lowercase-before-segmentation-and-a-shareable-case-report) ghi phạm vi trước khi chạy. C cần fit mới vocabulary/IDF/LR, không dùng trực tiếp artifact A/B.

A/B/C được refit cùng bốn manifests, mỗi fold chỉ fit view gốc. Có 48 fit CV và ba fit toàn Train cho bảy câu tự viết trong mỗi lượt hoàn chỉnh. Thêm view mixed: uppercase từ whitespace ở vị trí chẵn, lowercase từ ở vị trí lẻ, giữ whitespace và thứ tự. Không dùng corpus in-sample làm metric. Các view gốc/lower/upper của A/B khớp chính xác D-78 (max absolute difference bằng 0 ở cả tám đối chiếu).

### 7.1 Macro-F1 gộp trên review gốc

| Manifest | A | B | C | C − B |
|---|---:|---:|---:|---:|
| `cv5_row` | 0.673294 | 0.682855 | 0.683035 | +0.000180 |
| `gcv5_product` | 0.675584 | 0.676697 | 0.678018 | +0.001321 |
| `cv3_row` | 0.667460 | 0.673479 | 0.675288 | +0.001809 |
| `gcv3_product` | 0.672775 | 0.679981 | 0.680632 | +0.000651 |

### 7.2 Precision/Recall/F1 của C

A/B giữ đúng kết quả mục 5.2. Support là tổng validation OOF, mỗi dòng chỉ được chấm một lần cho mỗi manifest.

| Manifest | Lớp | Precision | Recall | F1 | Support |
|---|---|---:|---:|---:|---:|
| `cv5_row` | NO-SPAM | 0.877639 | 0.973446 | 0.923063 | 10507 |
| `cv5_row` | SPAM-1 | 0.788462 | 0.388626 | 0.520635 | 211 |
| `cv5_row` | SPAM-2 | 0.741996 | 0.357208 | 0.482252 | 1103 |
| `cv5_row` | SPAM-3 | 0.900752 | 0.729598 | 0.806191 | 2463 |
| `gcv5_product` | NO-SPAM | 0.876628 | 0.973827 | 0.922675 | 10507 |
| `gcv5_product` | SPAM-1 | 0.801980 | 0.383886 | 0.519231 | 211 |
| `gcv5_product` | SPAM-2 | 0.739130 | 0.339075 | 0.464885 | 1103 |
| `gcv5_product` | SPAM-3 | 0.897257 | 0.730410 | 0.805282 | 2463 |
| `cv3_row` | NO-SPAM | 0.874498 | 0.973541 | 0.921366 | 10507 |
| `cv3_row` | SPAM-1 | 0.790000 | 0.374408 | 0.508039 | 211 |
| `cv3_row` | SPAM-2 | 0.733716 | 0.347235 | 0.471385 | 1103 |
| `cv3_row` | SPAM-3 | 0.901781 | 0.719448 | 0.800361 | 2463 |
| `gcv3_product` | NO-SPAM | 0.874808 | 0.975635 | 0.922475 | 10507 |
| `gcv3_product` | SPAM-1 | 0.798077 | 0.393365 | 0.526984 | 211 |
| `gcv3_product` | SPAM-2 | 0.774327 | 0.339075 | 0.471627 | 1103 |
| `gcv3_product` | SPAM-3 | 0.899444 | 0.722696 | 0.801441 | 2463 |

### 7.3 Confusion matrix của C

Hàng là gold, cột là dự đoán; thứ tự cùng là NO-SPAM, SPAM-1, SPAM-2, SPAM-3. A/B giữ các matrix ở mục 5.3.

`cv5_row`, C:

```text
10228    15   119   145
  105    82     1    23
  679     0   394    30
  642     7    17  1797
```

`gcv5_product`, C:

```text
10232    13   112   150
  105    81     1    24
  697     0   374    32
  638     7    19  1799
```

`cv3_row`, C:

```text
10229    15   119   144
  111    79     1    20
  691     0   383    29
  666     6    19  1772
```

`gcv3_product`, C:

```text
10251    15    91   150
  109    83     0    19
  699     0   374    30
  659     6    18  1780
```

### 7.4 Stress OOF: HOA xen kẽ và thường/HOA

Mẫu số tỷ lệ là đủ 14.284 dòng. 14.215 dòng đổi raw input ở gốc/mixed; 14.227 dòng đổi ở lower/upper. JSON giữ các mẫu số riêng và cả hai cặp original/lower, original/upper.

| Manifest | Arm | Gốc/mixed: đổi nhãn | Mean L∞ | Lower/upper: đổi nhãn | Mean L∞ |
|---|---|---:|---:|---:|---:|
| `cv5_row` | A | 2928 (20.4985%) | 0.261200 | 12027 (84.1991%) | 0.599823 |
| `cv5_row` | B | 155 (1.0851%) | 0.013344 | 5 (0.0350%) | 0.000293 |
| `cv5_row` | C | 0 (0.0000%) | 0.000000 | 0 (0.0000%) | 0.000000 |
| `gcv5_product` | A | 2858 (20.0084%) | 0.259792 | 12045 (84.3251%) | 0.598913 |
| `gcv5_product` | B | 140 (0.9801%) | 0.013314 | 3 (0.0210%) | 0.000286 |
| `gcv5_product` | C | 0 (0.0000%) | 0.000000 | 0 (0.0000%) | 0.000000 |
| `cv3_row` | A | 2780 (19.4623%) | 0.255733 | 12099 (84.7032%) | 0.601421 |
| `cv3_row` | B | 140 (0.9801%) | 0.013196 | 3 (0.0210%) | 0.000276 |
| `cv3_row` | C | 0 (0.0000%) | 0.000000 | 0 (0.0000%) | 0.000000 |
| `gcv3_product` | A | 2850 (19.9524%) | 0.255762 | 11958 (83.7160%) | 0.598305 |
| `gcv3_product` | B | 157 (1.0991%) | 0.013922 | 1 (0.0070%) | 0.000290 |
| `gcv3_product` | C | 0 (0.0000%) | 0.000000 | 0 (0.0000%) | 0.000000 |

C có 0 dòng khác feature word hoặc char ở lower/upper trong cả bốn manifest; max L∞ bằng 0 ở cả bốn cặp raw views. Đây là phạm vi stress test đã chạy, không bảo đảm cho mọi HTML entity/Unicode. B vẫn có 394–400 dòng khác feature word ở lower/upper; riêng cv5_row original/mixed đổi 155 nhãn.

### 7.5 Bootstrap C − B và trade-off

Paired product-group bootstrap, 1.637 cụm D-23, 2.000 lần, seed 2026; tám khoảng đều đủ mẫu hợp lệ. Diễn giải exploratory và giới hạn giống mục 5.7. Không dùng các khoảng như một kiểm định ưu thế xác nhận.

| Manifest | Δ Macro-F1 | Khoảng 95% | Δ F1 SPAM-1 | Khoảng 95% |
|---|---:|---|---:|---|
| `cv5_row` | +0.000180 | [-0.001038; +0.001322] | +0.000000 | [+0.000000; +0.000000] |
| `gcv5_product` | +0.001321 | [-0.001145; +0.004661] | +0.004761 | [-0.003411; +0.017975] |
| `cv3_row` | +0.001809 | [-0.000128; +0.004891] | +0.004813 | [+0.000000; +0.015998] |
| `gcv3_product` | +0.000651 | [-0.000695; +0.002038] | +0.000000 | [+0.000000; +0.000000] |

Tất cả khoảng Macro-F1 C−B chứa 0. Khoảng [0; 0] của một số F1 SPAM-1 chỉ phản ánh không có thay đổi confusion contribution liên quan trong các dự đoán OOF đang giữ; không chứng minh hai mô hình tương đương hoặc không còn bất định. Trên gcv5_product, SPAM-1 F1 A/B/C là 0,532051/0,514469/0,519231. C khôi phục một phần so với B nhưng vẫn thấp hơn A.

### 7.6 Artifact, chạy lại và kết luận

[JSON A/B/C công khai](../reproducibility/metrics/m1_case_position_v1.json) chứa mọi metric, phân phối của bảy câu tự viết và hash. OOF có shape `(14284, 4, 4)`, thứ tự view `original/lower/upper/mixed`, thứ tự lớp như mục 7.3; chỉ ở ignored artifacts, nạp allow_pickle=False. Lượt xác minh cuối ở `artifacts/experiments/m1_case_position_verified_v1/`. Không tạo trọng số hoặc bundle mới.

Lệnh CMD chạy mới cả A/B rồi A/B/C, yêu cầu môi trường và xử lý output đã tồn tại nằm ở [báo cáo gửi người kiểm thử, mục 6](reports/M1_CASE_REPORT_VI.md#6-chạy-lại-và-hồ-sơ-bàn-giao). Có thể truyền `--control` để nhận một lượt A/B mới. Runner đối chiếu metric gốc, source/dependency identity, manifest, hash private arrays và tái hiện trực tiếp A/B; không đòi summary có thời gian chạy hoặc Git commit trùng lượt trước. Snapshot D-78 và hash kiểm gốc được giữ nguyên.

Kết luận: giữ bundle A, ưu tiên C làm ứng viên cho thay đổi riêng tiếp theo nếu nhóm chấp nhận chính sách case và trade-off từng lớp. C xử lý nguyên nhân trước TF-IDF và ổn định trên stress test hiện có; chưa có bằng chứng chắc về tăng chất lượng ngoài mẫu. Bundle mới cần metadata preprocessing/vectorizer có phiên bản và kiểm round-trip/raw-to-API trước tích hợp. Không dùng text.lower() riêng ở inference A. [Hồ sơ rà soát D-79](../reproducibility/experiments/m1_case_position_review.md) ghi toàn bộ tệp, kiểm cuối và các lần chạy local. Không mở Dev/Test, không thay việc Minh hoặc gate.
