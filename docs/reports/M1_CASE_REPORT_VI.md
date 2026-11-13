# VietTrust: M1 có nhạy với chữ HOA không?

> Báo cáo có ngày giữ kết quả tại thời điểm lập. [Trạng thái hiện hành](../PROJECT_STATUS.md) ghi các bước hoàn tất sau đó.

**Báo cáo gửi người kiểm thử - 11/11/2026.** Phạm vi: baseline M1 của ReviewGuard, ViSpamReviews Train. Kết quả là kiểm local, chưa phải kết quả Test hoặc bản phát hành.

> **Đề xuất:** giữ bundle M1 đã bàn giao. Bật lowercase có bằng chứng rõ về giảm nhạy case. Phương án lowercase trước chuẩn hóa dấu và tách từ là ứng viên nên ưu tiên cho bước tích hợp tiếp theo, sau khi nhóm duyệt thay đổi. Chưa có đủ bằng chứng để tuyên bố chất lượng phân loại tốt hơn một cách chắc chắn.

## 1. Bạn kiểm thử đang nói gì?

Nhận xét của bạn là một giả thuyết hợp lý: nếu chỉ đổi cách viết HOA/thường của cùng một review mà dự đoán thay đổi mạnh, mô hình có thể đang phụ thuộc quá nhiều vào kiểu viết. Đề nghị thử `lowercase=True` rồi so sánh là cách kiểm giả thuyết, chưa phải kết luận rằng đổi cờ này luôn tốt hơn.

Ý “có vài từ in hoa mới có ý nghĩa” nhắc đến trade-off: chữ HOA có thể mang thông tin về tên riêng, chữ viết tắt, nhấn mạnh hoặc mẫu spam. Gộp HOA/thường có thể giúp mô hình bớt thưa feature, nhưng cũng có thể bỏ thông tin hữu ích. Câu nói về “sản phẩm” chưa đủ rõ để xem là yêu cầu xóa một từ hay bỏ dữ liệu sản phẩm.

### Hai ảnh chưa phải một cặp kiểm soát hoa/thường

| Nội dung trong ảnh | Nhãn | Trạng thái | p(NO-SPAM) |
|---|---|---|---:|
| tôi bị ngu | NO-SPAM | NO_SPAM_TOP | 0,540443 |
| TÔI RẤT NGU | NO-SPAM | MIXED_EVIDENCE | 0,487746 |

Hai câu đổi cả **“bị” thành “rất”** và cách viết. Cả hai vẫn có cùng nhãn NO-SPAM. Trong ảnh thứ hai, NO-SPAM là lớp lớn nhất riêng lẻ, nhưng tổng xác suất ba lớp spam lớn hơn nó. Điều này giải thích trạng thái MIXED_EVIDENCE theo quy tắc của dự án. Không thể dùng hai ảnh này riêng lẻ để quy toàn bộ chênh lệch cho chữ HOA.

Đã đối chiếu local: bundle ID trong ảnh là `9c7d990c280a`, khớp tiền tố hash manifest của bundle đã bàn giao. Mô hình A refit tái hiện đúng hai giá trị p(NO-SPAM) trên. Đây là đối chiếu hẹp với ảnh và bundle local; chưa kiểm mã phục vụ hay toàn bộ ứng dụng của người nhận.

ReviewGuard học nhãn spam của ViSpamReviews. Nó không phải bộ phát hiện tục tĩu, bộ chấm lịch sự hoặc bộ phân loại cảm xúc. NO-SPAM không khẳng định câu đó lịch sự, có ích hay phù hợp với sản phẩm. Các câu tự viết trong báo cáo không có nhãn gold.

Theo bộ nhãn, SPAM-1 là review giả nhằm gây hiểu lầm; SPAM-2 chỉ nói về thương hiệu, nhà sản xuất, shop hoặc giao hàng; SPAM-3 không phải đánh giá sản phẩm. Vì vậy, “hàng giao nhanh” có thể hữu ích nhưng thuộc nhóm dịch vụ, không có nghĩa người viết gian dối. Đây là cách hiểu nhãn theo DATA_SPEC §4, chưa phải gán gold cho câu thử.

<!-- pagebreak -->

## 2. Vì sao M1 bị ảnh hưởng?

Đã đọc đường huấn luyện, export và inference trong repo. Bundle thực tế dùng **M1, C=2, seed 42**, fit trên 14.284 dòng Train. Nó chưa hiệu chỉnh xác suất (`calibration.applied=false`, T=1).

Đường word hiện tại đi qua: raw text → chuẩn hóa nhẹ → chuẩn hóa dấu → RDRSegmenter → word TF-IDF. Đường char đi từ văn bản chuẩn hóa nhẹ tới char TF-IDF. Cả hai vectorizer hiện giữ case theo recipe chính thức.

- Chuẩn hóa nhẹ `project_light_v2` giữ chữ HOA. Nó giải mã HTML một lần, chuẩn hóa Unicode NFC, gộp khoảng trắng và xử lý ký tự điều khiển.
- Bảng chuẩn hóa dấu có phân biệt case: `hòa` được đổi thành `hoà`, còn `HÒA` không đi qua cùng phép thay thế.
- RDRSegmenter có thể tạo ranh giới từ khác nhau khi chữ HOA thay đổi. Word TF-IDF nhìn thấy khác biệt như `hoà_hợp` so với `HÒA HỢP`.
- Với `lowercase=False`, các biến thể còn có thể là feature riêng. Biến thể hiếm có thể bị `min_df=2` loại hoặc không có trong vocabulary. Thí nghiệm không khẳng định mọi câu toàn HOA đều có vector rỗng.

`lowercase=True` trong TF-IDF chỉ hoạt động **sau** các bước trước đó. Nó đổi chữ nhưng không sửa lại ranh giới từ hoặc vị trí dấu đã khác. Vì vậy, chỉ đổi cờ chưa bảo đảm toàn bộ dự đoán giống nhau.

### Ba phương án đã kiểm

| Phương án | TF-IDF word và char | Đầu vào word trước chuẩn hóa dấu và tách từ |
|---|---|---|
| A - baseline | lowercase=False | Giữ case như hiện tại |
| B - thử cờ TF-IDF | lowercase=True | Giữ case như A |
| C - thử vị trí lowercase | lowercase=True | Chuyển thành thường trước cả hai bước |

C chỉ thêm lowercase trên nhánh word sau chuẩn hóa nhẹ. Nhánh char vẫn nhận văn bản chuẩn hóa nhẹ như B, rồi được vectorizer lowercase. Văn bản gốc để hiển thị, hàm chuẩn hóa dùng chung và tài nguyên segmentation được giữ nguyên. C không phải mô hình context control `M1c` trong spec.

### Cách giữ phép so sánh hợp lệ

Giữ đủ 14.284 dòng, nhãn, C=2, seed 42 và các hyperparameter còn lại. Dùng bốn manifest Train đã đóng băng: `cv5_row`, `gcv5_product`, `cv3_row`, `gcv3_product`. Group folds tách sản phẩm theo D-23. Mỗi fold fit mới vocabulary, IDF và LR trên fitting partition; validation và các bản đổi case đều nằm ngoài fitting partition. Không tăng cường dữ liệu, chọn lại C, mở nhãn Dev/Test hoặc lấy metric in-sample làm bằng chứng chất lượng.

Các file nguồn được kiểm hash trước khi dùng. Segmentation trực tiếp của toàn bộ review gốc khớp cache. A/B được đối chiếu lại với OOF của thí nghiệm đầu; các xác suất phải khớp trong ngưỡng 1e-10. Fit toàn Train sau CV chỉ phục vụ câu tự viết và đối chiếu bundle.

<!-- pagebreak -->

## 3. Chất lượng phân loại trên review gốc

Macro-F1 dưới đây tính từ dự đoán OOF gộp đủ Train, theo bốn nhãn NO-SPAM, SPAM-1, SPAM-2, SPAM-3. Đây không phải trung bình F1 các fold. Row CV và product-group CV có ý nghĩa khác nhau; không gộp chúng thành một điểm.

| Manifest | A | B | C |
|---|---:|---:|---:|
| cv5_row | 0,673294 | 0,682855 | 0,683035 |
| gcv5_product | 0,675584 | 0,676697 | 0,678018 |
| cv3_row | 0,667460 | 0,673479 | 0,675288 |
| gcv3_product | 0,672775 | 0,679981 | 0,680632 |

B và C tăng Macro-F1 quan sát được so với A trong cả bốn chế độ. C chỉ nhỉnh hơn B: mức tăng từ 0,000180 đến 0,001809. Điểm cao hơn trong bảng chưa tự nó chứng minh ưu thế ngoài mẫu.

### Trade-off từng lớp: gcv5_product

| Lớp | F1 A | F1 B | F1 C | Support |
|---|---:|---:|---:|---:|
| NO-SPAM | 0,921281 | 0,922362 | 0,922675 | 10507 |
| SPAM-1 | 0,532051 | 0,514469 | 0,519231 | 211 |
| SPAM-2 | 0,446941 | 0,465839 | 0,464885 | 1103 |
| SPAM-3 | 0,802062 | 0,804119 | 0,805282 | 2463 |

SPAM-1 chỉ có 211 mẫu. B và C đều có F1 lớp này thấp hơn A trên gcv5_product. C tăng nhẹ so với B, nhưng không khôi phục mức A. Không nên đánh đổi lớp ít mẫu chỉ vì một điểm Macro-F1 chung tăng.

### Bất định của mức tăng

Đã dùng paired bootstrap theo 1.637 product groups, 2.000 lần, seed 2026, trên OOF đã lưu. Chiều chênh lệch là phương án sau trừ phương án trước.

| Product-group CV | Khoảng 95% của B - A | Khoảng 95% của C - B |
|---|---|---|
| gcv5_product | [-0,007037; +0,009294] | [-0,001145; +0,004661] |
| gcv3_product | [-0,001022; +0,015865] | [-0,000695; +0,002038] |

Các khoảng trên đều chứa 0. Cả bốn khoảng Macro-F1 của C - B đều chứa 0. Vì vậy, bằng chứng mạnh nhất hiện tại là **ổn định trước đổi case**, chưa phải cải thiện chắc chắn chất lượng trên sản phẩm chưa gặp.

Đây là khoảng exploratory có điều kiện trên các mô hình OOF đã fit, chưa hiệu chỉnh nhiều so sánh. Nó không đo hết bất định do fit lại, chọn C hay thay fold; không chứng minh tương đương hoặc không thua kém. Precision/Recall/F1 từng lớp, confusion matrix và khoảng đầy đủ nằm trong báo cáo kỹ thuật và JSON đi kèm.

<!-- pagebreak -->

## 4. Khi chỉ thay hoa/thường thì sao?

Đã tạo bốn view từ đúng một raw review: gốc, thường, HOA toàn bộ và HOA xen kẽ theo từ cách nhau bằng whitespace. View xen kẽ viết HOA từ ở vị trí chẵn, viết thường từ ở vị trí lẻ, giữ khoảng trắng và thứ tự từ. Không thêm, bớt hoặc thay từ ngữ.

### Tỷ lệ đổi nhãn trên cv5_row

| Cặp view | A | B | C |
|---|---:|---:|---:|
| Gốc / thường | 2,3943% | 0,0070% | 0% |
| Gốc / HOA | 83,1420% | 0,0420% | 0% |
| Gốc / xen kẽ | 20,4985% | 1,0851% | 0% |
| Thường / HOA | 84,1991% | 0,0350% | 0% |

Mẫu số là toàn bộ 14.284 dòng. Theo đúng thứ tự bảng, số raw input thực sự thay đổi là 11.936, 14.202, 14.215 và 14.227. JSON có cả tỷ lệ theo mẫu số đó. Đây là stress test, không phải tỷ lệ lỗi thực tế của API hoặc tần suất input HOA ngoài đời.

Với cặp thường/HOA trên cv5_row, trung bình L∞ của chênh lệch bốn xác suất là **A: 0,599823; B: 0,000293; C: 0**. Giá trị lớn nhất của B vẫn là 0,135523. Với gốc/xen kẽ, B còn đổi nhãn 155 dòng và có mean L∞ 0,013344. Như vậy, phép thử HOA xen kẽ phát hiện vấn đề mà chỉ nhìn HOA toàn bộ có thể bỏ sót.

C không đổi nhãn hoặc xác suất trên cả bốn cặp, trong cả bốn manifest của tập kiểm hiện có. Đây là kết quả quan sát trên dữ liệu và phép biến đổi này, không phải bảo đảm cho mọi Unicode, HTML entity hoặc mọi input tương lai. Lowercase sau giải mã HTML không thể bảo đảm các raw entity đổi case vẫn được giải mã giống nhau.

### Câu tự viết: nhãn thường / HOA

| Câu viết thường | A | B | C |
|---|---|---|---|
| sản phẩm rất tốt | NO / NO | NO / NO | NO / NO |
| tôi bị ngu | NO / S3 | S3 / S3 | S3 / S3 |
| tôi rất ngu | NO / NO | S3 / S3 | S3 / S3 |
| hàng giao nhanh | S2 / S3 | S2 / S2 | S2 / S2 |
| máy dùng rất tệ | NO / S3 | NO / NO | NO / NO |
| điện thoại có màn hình đẹp | NO / S3 | NO / NO | NO / NO |
| hòa hợp và ủy quyền | S3 / S3 | S3 / S3 | S3 / S3 |

NO = NO-SPAM; S2/S3 = SPAM-2/SPAM-3. Không có gold cho các câu này. Với “hòa hợp và ủy quyền”, B giữ nhãn nhưng chênh lệch xác suất lớn nhất vẫn là 0,192728; C bằng 0. Với “tôi rất ngu”, A giữ nhãn NO nhưng đổi trạng thái khi viết HOA. Nhãn giống nhau không đồng nghĩa phân phối hoặc trạng thái giống nhau; ổn định cũng không chứng minh nhãn đúng.

<!-- pagebreak -->

## 5. Nên làm tiếp điều gì, và vì sao?

**Giữ bản đã bàn giao và ưu tiên C làm ứng viên cho thay đổi tiếp theo.** B xác nhận đề xuất của người kiểm thử có cơ sở, nhưng C xử lý đúng vị trí còn gây khác biệt trước TF-IDF. C ổn định hơn trong phép thử đã chạy và Macro-F1 quan sát không giảm so với B. Chưa có bằng chứng chắc chắn để tự thay bundle, cũng chưa có cơ sở mở thêm HPO chỉ nhằm tìm điểm tăng.

1. Huy và người tích hợp xem báo cáo, đặc biệt trade-off SPAM-1. Quyết định chính sách case dựa trên mục tiêu sản phẩm: mức ổn định cần có và mức sai lệch từng lớp chấp nhận được. Không đặt ngưỡng sau khi nhìn số để tuyên bố đã đạt một kiểm định định trước.
2. Nếu duyệt C, phiên bản hóa metadata preprocessing và vectorizer trong định dạng bundle mới. Fit lại cùng đường xử lý Train/inference, kiểm export/load round-trip và kiểm raw text tới API/web. Không chỉ gọi `text.lower()` trước bundle A, không đổi hằng số loader của bundle cũ.
3. Người tích hợp dùng các cặp giống hệt từ ngữ: `tôi bị ngu` / `TÔI BỊ NGU`, `tôi rất ngu` / `TÔI RẤT NGU`, cùng các cặp trong YAML. Kiểm riêng label, bốn xác suất, trạng thái và preprocessing. Lưu văn bản hiển thị gốc.
4. Giữ lịch, thiết kế và gates của dự án. Dev chỉ dùng theo điều kiện design freeze; Test chỉ dùng trong sự kiện đã đăng ký. Không mở Dev/Test để lựa giữa A/B/C ở lượt này. Không thay M2-M5 hay ReviewInsight từ kết quả M1.

### Phạm vi bằng chứng và giới hạn

- M1 chưa calibration. p(NO-SPAM)=0,54 không có nghĩa xác suất đúng đã được kiểm chứng là 54%. Ngưỡng trạng thái áp dụng lên raw probability trong kiểm này chỉ để giải thích ảnh, không xác nhận độ tin cậy.
- C=2 từng được chọn cho A. Đây là đối chiếu cố định theo artifact, chưa phải tối ưu độc lập cho từng biểu diễn.
- Không xem hoặc công bố ví dụ corpus và dự đoán từng dòng vì Eval/Anchor còn điều kiện làm mù. Các ví dụ công khai đều là câu tự viết. OOF riêng tư nằm dưới thư mục Git bỏ qua.
- Link GitHub người dùng gửi trả về 404 với công cụ đọc web trong lượt kiểm; link Drive không truy cập được. Không suy ra repo là riêng tư và không khẳng định đã xem nội dung Drive. Kiểm chứng dựa trên repo, bundle local và hai ảnh được cung cấp.
- Chưa tạo bundle B/C, chưa đổi API/web, chưa commit, push hoặc triển khai. Không thay dữ liệu, manifest, registry hoặc artifact đã đóng băng. Chưa có CI của lượt này.

> Có thể nhắn bạn kiểm thử: “Mình đã thử đúng gợi ý của bạn, giữ C=2 và folds Train. Lowercase giảm mạnh nhạy case. Mình còn tìm thấy bước chuẩn hóa dấu và tách từ gây khác biệt trước TF-IDF; đưa lowercase lên trước hai bước đó cho 0 đổi nhãn trong stress test hiện có. Điểm phân loại tăng nhẹ nhưng product-group CV chưa đủ chắc và SPAM-1 còn trade-off, nên mình giữ bundle cũ, chuẩn bị ứng viên C để hai bên duyệt trước khi tích hợp. Hai ảnh ban đầu đổi cả từ ‘bị/rất’, nên mình đã thử lại các cặp cùng từ ngữ.”

<!-- pagebreak -->

## 6. Chạy lại và hồ sơ bàn giao

Các lệnh sau chạy trong **CMD tại thư mục gốc repo**. Cần Python 3.11 và ML dependencies đúng pin của bundle, Java 17, `models/vncorenlp/`, corpus đúng hash, bốn manifest Train, `data/interim/segmented_v2.parquet` và bundle `models/baseline_m1_week6/`. Thiếu tài nguyên hoặc sai hash thì dừng, không tạo lại dữ liệu hoặc manifest để bỏ qua kiểm tra.

```bat
chcp 65001
.venv\Scripts\python.exe -X utf8 scripts\run_m1_lowercase.py ^
  --output artifacts\experiments\m1_ab_replay_01
.venv\Scripts\python.exe -X utf8 scripts\run_m1_case_position.py ^
  --control artifacts\experiments\m1_ab_replay_01 ^
  --output artifacts\experiments\m1_abc_replay_01
```

Chọn tên output mới nếu đã tồn tại. Lệnh hai nhận cả một lượt A/B mới, kiểm identity khoa học với tham chiếu công khai rồi tái hiện trực tiếp xác suất A/B từ private OOF của lượt đó. Thời gian chạy và commit có thể khác; không sửa hash snapshot cũ. Chỉ dùng kết quả khi có `summary.json` hoàn chỉnh. Mỗi lượt A/B/C có 48 fit CV và ba fit toàn Train cho câu tự viết; không lưu trọng số mới.

```bat
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -I scripts\validate_docs.py .
```

### File để người kỹ thuật đọc tiếp

Kiểm local cuối: Ruff đạt, mypy đạt với 65 source files, pytest 355 passed và 3 skipped; bộ tập trung 23 passed. Ba test tokenizer bị bỏ qua do thiếu cache riêng. JVM có diagnostic Windows đã ghi từ D05, nhưng pytest kết thúc exit 0. Chưa có CI. Các đường dẫn dưới thuộc checkout kèm thí nghiệm; các thay đổi chưa được đưa lên GitHub.

- [docs/M1_LOWERCASE_EXPERIMENT_VI.md](../M1_LOWERCASE_EXPERIMENT_VI.md): A/B đầy đủ, bổ sung C, từng lớp và confusion matrix.
- `configs/experiments/m1_lowercase_v1.yaml` và `m1_case_position_v1.yaml`: recipe cố định.
- `src/reviewtrust/training/lowercase.py` và `case_position.py`: pipeline thực nghiệm; `scripts/run_m1_lowercase.py` và `run_m1_case_position.py`: CLI.
- `tests/test_m1_lowercase.py` và `test_case_position.py`: mặc định, fit trong fold, tách từ, serialization và kiểm replay.
- [JSON A/B](../../reproducibility/metrics/m1_lowercase_v1.json), [bootstrap A/B](../../reproducibility/metrics/m1_lowercase_bootstrap_v1.json), [JSON A/B/C](../../reproducibility/metrics/m1_case_position_v1.json): số tổng hợp, cấu hình, source hashes. Không có review corpus hay dự đoán từng dòng.
- [Hồ sơ rà soát và danh sách thay đổi](../../reproducibility/experiments/m1_case_position_review.md): checks cuối, giới hạn, các lượt chạy và file inventory. [D-78/D-79](../../reproducibility/decisions.md) ghi phạm vi trước thực nghiệm.

### Nguồn quyết định

[ML_SPEC](../ML_SPEC.md) điều khiển protocol và metric; [PREPROCESSING_VI](../PREPROCESSING_VI.md) mô tả pipeline; [PROJECT_SPEC §6](../PROJECT_SPEC.md) điều khiển ý nghĩa nhãn và trạng thái. Tham khảo thêm [TfidfVectorizer của scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) và [code RDRSegmenter tại commit ghim](https://github.com/vncorenlp/VnCoreNLP/blob/62bbc58fe5d113c898eae112656be97dcf50b3a0/src/main/java/vn/corenlp/wordsegmenter/WordSegmenter.java).

Đây là báo cáo thực nghiệm của M1. Nó không đổi hợp đồng phát hành, lịch sử baseline, việc của thành viên khác hoặc trạng thái gate nhóm.
