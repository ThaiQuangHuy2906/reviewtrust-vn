# Rà soát kiến trúc và hướng nâng cấp baseline VietTrust

> **Lưu trữ D-84 (13/11/2026):** tài liệu có ngày giữ nguyên phạm vi lịch sử.
> Xem [trạng thái hiện hành](../PROJECT_STATUS.md) và [hướng dẫn Week 7](../WEEK7_HUY_VI.md).

**Ngày:** 11/11/2026 · **Phạm vi:** checkout local `experiment/m1-lowercase`, gồm công việc D-78/D-79 chưa commit · **Quyết định:** D-80.

**Cập nhật sau snapshot:** [D-81](../M1_CASE_WEIGHT_EXPERIMENT_VI.md) thực hiện phạm vi
được cho phép trong prompt. Kết quả sửa export và nghiên cứu case/weight theo
liên kết đó. Nội dung bên dưới giữ đánh giá và đề xuất tại thời điểm D-80.

## 1. Đề xuất chính

Giữ bundle M1 đã bàn giao. Dùng kết quả M2w làm mốc so sánh chất lượng. Ưu tiên một thí nghiệm nhỏ để đo tác động kết hợp của chuẩn hóa case và cân bằng lớp, rồi kiểm hợp đồng export/inference trước khi tạo bundle experimental. Tiếp tục lộ trình M4/M5 khi đủ gate và ngân sách. Không có bằng chứng hiện tại cho một mô hình vừa tốt nhất trên mọi lớp, vừa bất biến với mọi biến đổi, vừa sẵn sàng thay vào API.

“Bao quát nhiều trường hợp” cần được đo bằng lỗi từng lớp, lỗi trên sản phẩm chưa thấy, độ ổn định, chất lượng xác suất và chi phí phục vụ. Một câu chửi, một câu ngoài miền sản phẩm hoặc một biến đổi làm mất dấu không tự tạo ra nhãn spam đúng. Hệ thống học bốn loại review của ViSpamReviews; nó không phải bộ phát hiện độc hại tổng quát.

Prompt triển khai cho phiên Codex mới nằm ở [CODEX_NEXT_SESSION_PROMPT_VI](CODEX_NEXT_SESSION_PROMPT_VI.md). Prompt có phạm vi hữu hạn, điều kiện nghiệm thu và giới hạn khoa học; nó không bảo đảm mô hình hoặc code không còn lỗi.

## 2. Bằng chứng chất lượng đã có

Các số dưới đây là **Macro-F1 pooled OOF × 100**, dùng 14.284 dòng Train và các fold đã đóng băng. Đây là số từ artifact có sẵn, không phải thí nghiệm mới của lượt audit. Chênh lệch giữa hai cột điểm được diễn đạt bằng điểm phần trăm, không phải phần trăm tăng tương đối.

| Recipe | C | cv5_row | gcv5_product | Ý nghĩa hiện tại |
|---|---:|---:|---:|---|
| M1 / A, giữ case | 2 | 67,3294 | 67,5584 | Bundle G1 đã bàn giao; chưa calibration |
| M1w, giữ case, balanced | 2 | 69,4379 | 69,4367 | Comparator đã chạy; có trade-off lớn ở NO-SPAM |
| M2w, LinearSVC balanced | 0,5 | **72,3293** | **72,1788** | Baseline cổ điển thắng theo ML_SPEC §7.3 |
| M1 / C, lowercase trước tone/segmentation nhánh word | 2 | 68,3035 | 67,8018 | Experimental D-79; chưa có serving bundle |

Nguồn: [classical_cv.json](../../reproducibility/metrics/classical_cv.json), [m1_case_position_v1.json](../../reproducibility/metrics/m1_case_position_v1.json). C là tên biến thể của thí nghiệm; **không phải M1c**, vốn là baseline có context trong đặc tả. Các số không chứng minh ưu thế thống kê của mọi cặp.

Để thấy trade-off, xem recall từng lớp trên **cùng gcv5_product**. Support toàn Train theo thứ tự bảng là 10.507 / 211 / 1.103 / 2.463:

| Recipe | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 |
|---|---:|---:|---:|---:|
| M1 | 97,30% | 39,34% | 32,46% | 72,63% |
| M1w | 85,54% | 57,35% | 69,27% | 83,80% |
| M2w | 93,21% | 53,55% | 53,67% | 79,66% |

M1w bắt được nhiều SPAM-1/2 hơn M1, đồng thời giảm recall NO-SPAM khoảng 11,76 điểm phần trăm. Không thể gọi đây là “ít trade-off” chỉ vì Macro-F1 tăng. M2w có cân bằng khác; case stability của M2w chưa được đo trong D-78/D-79. Điểm tốt hơn không chứng minh nó giải quyết lỗi case.

M2w dùng `LinearSVC`; đầu ra margin không phải phân phối bốn lớp đã hiệu chỉnh. API hiện được thiết kế dùng một phân phối bốn lớp để tính `spam_probability` và decision state. Không tự thêm softmax lên margin rồi gọi đó là xác suất đã calibration. Xem [mã estimator](../../src/reviewtrust/models/classical.py), [tài liệu LinearSVC](https://scikit-learn.org/stable/modules/generated/sklearn.svm.LinearSVC.html) và [calibration của scikit-learn](https://scikit-learn.org/stable/modules/calibration.html). Calibration riêng cho SVC sẽ là thay đổi protocol cần quyết định riêng; ML_SPEC hiện quy định calibration Dev cho M4/M5 sau freeze.

D-79 cho thấy C ổn định hơn B trên stress case đã đo. C không đổi nhãn hoặc xác suất giữa bốn cặp view trong cả bốn manifest. Tuy nhiên, mọi khoảng bất định Macro-F1 C−B đều chứa 0. F1 SPAM-1 trên gcv5_product của A/B/C là 0,532051 / 0,514469 / 0,519231. Vì vậy, C là ứng viên về độ ổn định; chưa đủ căn cứ tuyên bố C tốt hơn toàn diện. Chi tiết ở [báo cáo kỹ thuật](../M1_LOWERCASE_EXPERIMENT_VI.md).

## 3. Kiến trúc thực tế và các ranh giới cần giữ

```mermaid
flowchart TD
    R[Raw review] --> L[project_light_v2: HTML, NFC, whitespace]
    L --> T[Tone normalization và RDRSegmenter]
    T --> W[Word TF-IDF]
    L --> C[Char TF-IDF]
    W --> N[Ghép đặc trưng và L2]
    C --> N
    N --> M[LR hoặc LinearSVC]
    M --> E[OOF metrics trên frozen folds]
    M --> B[M1 arrays: prepared-text inference]
    B -. tích hợp còn cần kiểm .-> A[Raw-text API và UI]
```

- `data/` kiểm hash, schema, fold và nhóm sản phẩm; `training/cv.py` fit riêng mỗi partition. Đây là ranh giới chống leakage cần giữ.
- `text/normalize.py`, `text/segment.py`, `features/tfidf.py` quyết định biểu diễn văn bản. B chỉ lowercase tại TF-IDF; khác biệt do tone/segmentation đã xảy ra trước đó vẫn có thể còn. C đặt lowercase trước hai bước này **chỉ trên nhánh word M1 experimental**. Không đổi preprocessing chung của ReviewInsight hoặc các backbone.
- `M1Arrays.predict_proba` nhận `light_text` và `segmented_text` đã chuẩn bị. Loader này chưa phải adapter raw text hoàn chỉnh. Kiểm array parity không thay được kiểm raw text → preprocessing → export/load → API.
- `insight/` đã có IB/I0/I1 và đánh giá UIT Dev. B08 hoàn thành không đồng nghĩa estimator phục vụ, evidence selection N14 hoặc runtime selection đã xong.
- Trong checkout này, `serving/`, `product/`, `aggregation/`, `explain/` mới có package dành chỗ. SYSTEM_SPEC mô tả hệ thống đích. Không kết luận code API của bạn kiểm thử đã được kiểm chỉ từ ảnh; nhánh/repo của ứng dụng đó chưa có trong phạm vi audit.
- `training/neural.py` có vòng fit và resume; `neural_runner.py` phục vụ smoke/timing với phạm vi hẹp. Điều đó chưa chứng minh đã có toàn bộ bộ điều phối screen, loss study, promotion, calibration và Test event.

Các phần đã có nhiều giá trị cần giữ: hash nguồn và manifest, cache segmentation có danh tính, fit trong fold, array không pickle, resume có kiểm danh tính, bằng chứng thí nghiệm bất biến và kiểm bảo vệ Eval/Anchor. Chưa có căn cứ để thay framework, chia microservice hoặc viết lại toàn bộ các phần này.

## 4. Phát hiện kỹ thuật đã tái hiện

**F1 — P2, độ chắc chắn cao: exporter chưa kiểm đầy đủ recipe mà loader tái dựng.**

Vị trí: [`export_m1` và `load_m1`](../../src/reviewtrust/models/classical_bundle.py). Exporter chặn `lowercase=True`, nhưng vẫn nhận pipeline có `sublinear_tf=False`. Loader hardcode `sublinear_tf=True`. Với 16 dòng tự viết, bốn lớp và C=2, export/load thành công nhưng chênh lệch xác suất lớn nhất là **0,00345191435668879**. Đây là sai khác serialization, không phải điểm chất lượng trên dữ liệu thật.

Đường lỗi: người phát triển đổi một tham số feature để thử nâng cấp → exporter chấp nhận → loader dùng recipe khác → suy luận không còn khớp mô hình đã fit. Bundle chuẩn hiện tại dùng recipe đúng và có bằng chứng parity; không suy diễn rằng bundle đó đã hỏng.

Cách sửa nhỏ nhất ở phiên triển khai: exporter legacy từ chối mọi recipe không biểu diễn được; kiểm các tham số ảnh hưởng transform, thứ tự nhánh, L2 và classifier. Với ứng viên mới, dùng định dạng có phiên bản và metadata preprocessing đầy đủ. Loader phải từ chối phiên bản hoặc cấu hình không hỗ trợ. Thêm regression có biến thể không hợp lệ và kiểm cả raw-text round-trip, prepared-text parity, hash, class order, shape và giá trị hữu hạn. Không sửa artifact legacy để làm test qua.

Lượt audit này lưu phát hiện và phép tái hiện; chưa sửa hành vi exporter. [Hồ sơ kiểm kê](../../reproducibility/reviews/architecture_2026_11_11.json) giữ số đo và hash trước thay đổi.

## 5. Thứ tự làm tiếp theo

| Ưu tiên | Việc | Lợi ích cần kiểm | Giới hạn / điều kiện |
|---|---|---|---|
| 1 | Kiểm hợp đồng export và adapter preprocessing bằng synthetic tests | Chặn sai khác giữa mô hình được đo và mô hình được dùng | Giữ bundle A và mặc định; không deploy |
| 2 | Một nghiên cứu 2×2: case A/C × class_weight None/balanced | Đo riêng tác động của ổn định case, cân bằng lớp và tương tác của chúng | C=2, seed 42, bốn manifest Train; tối đa 64 fold fits; không mở thêm lưới sau khi xem điểm |
| 3 | Phân tích lỗi theo lát cắt đã định nghĩa trước | Biết mô hình yếu ở review ngắn, nhiều ký hiệu, OOV hoặc sản phẩm chưa thấy | Dùng OOF và aggregate; support nhỏ phải ghi; không gán nhãn mới hoặc xem hàng được bảo vệ |
| 4 | Nối một đường phục vụ hoàn chỉnh theo SYSTEM_SPEC và fixture | Kiểm trạng thái, cảnh báo và bằng chứng mà người dùng thực sự nhận | Phối hợp chủ sở hữu ứng dụng; cần checkout ứng dụng thật nếu nằm ngoài repo |
| 5 | Hoàn thiện điều phối M4/M5 theo ML_SPEC | Kiểm khả năng mô hình hóa ngữ nghĩa và lợi ích context | Gate trước, quota hiện hành, screen/promotion/shuffled control đúng quy định |

Nghiên cứu 2×2 là **đề xuất chưa chạy**. Tên recipe phải riêng biệt; không đổi tên hoặc kết quả M1w đã đăng ký. M2w là mốc tham khảo giữ nguyên. Chưa có quy tắc promotion cho một baseline classical mới, nên kết quả là bảng trade-off và đề xuất cho chủ dự án, không phải tự chọn mô hình production bằng một tổng điểm mới.

Phân biệt hai loại đánh giá:

1. **Chất lượng trên review gốc:** pooled OOF Macro-F1, Precision/Recall/F1/support từng lớp, confusion matrix, lỗi NO-SPAM bị gán spam, NLL/Brier/ECE với LR. Các metric xác suất không tự chứng minh calibration.
2. **Độ ổn định trên biến đổi:** label flip, chênh lệch xác suất và feature theo view original/lower/upper/mixed. Không fit trên các view stress. Không coi mất dấu, sửa phủ định hoặc thay từ là biến đổi chắc chắn giữ nguyên nhãn.

Đối với “tổng quát”, group CV đáng quan tâm vì tách nhóm sản phẩm; nó vẫn chỉ đo trên population Train của ViSpamReviews. Không suy ra chất lượng trên mọi nền tảng, ngôn ngữ, loại hàng hoặc ý định người viết. SPAM-1 chỉ có 211 mẫu, nên thay đổi ở lớp này cần báo support và bất định.

Các hướng tạm hoãn: augmentation tùy tiện, feature chữ HOA mới, tune vô hạn C/threshold, ensemble, thêm LLM và calibration SVC. Chúng chưa có bằng chứng đủ để ưu tiên hơn kiểm recipe, thí nghiệm hữu hạn và hoàn thiện sản phẩm theo kế hoạch. Nếu sau này mở, phải đăng ký câu hỏi và đối chứng trước.

## 6. Phạm vi rà soát và giới hạn

Kiểm kê AST/import và hash gồm **65 file source Python (7.783 dòng), 31 file test (4.466 dòng), 21 script (2.615 dòng)**. Có 49 Markdown trước khi thêm báo cáo và prompt này. Inventory đọc nội dung để đếm/hash/phân tích cấu trúc; việc đó không đồng nghĩa đã thẩm định ngữ nghĩa từng dòng.

Rà sâu tập trung vào đường dữ liệu/fold → chuẩn hóa/tách từ → feature → classical CV → export/load, thí nghiệm case, các ranh giới neural training/selection và hợp đồng ReviewInsight. Đối chiếu caller, test và bằng chứng metric cho các nhận định chính. Markdown được đối chiếu trạng thái, liên kết và hợp đồng liên quan; tài liệu lịch sử giữ ngày và ý nghĩa gốc.

**Chưa hoàn tất audit ngữ nghĩa từng dòng của toàn bộ 117 file Python.** Các CLI thu thập/gán nhãn, mọi nhánh lỗi của ReviewInsight, toàn bộ notebook và mọi ca biên API ngoài checkout chưa được thẩm định độc lập toàn bộ. Không có audit production trực tiếp, đo latency triển khai mới, full GPU study hoặc kiểm mọi tài nguyên tokenizer. Prompt tiếp theo yêu cầu lập coverage theo file và tiếp tục phần code first-party chưa rà. Không ghi “đã kiểm hết, không còn lỗi”.

## 7. Dọn file và đồng bộ tài liệu

Chỉ mục chi tiết trước/sau nằm trong [hồ sơ audit](../../reproducibility/reviews/architecture_2026_11_11.json). Phạm vi dọn gồm môi trường `tmp/pdf-env`, hai script một lần đã hoàn tất và ba log pytest của D-79. Giữ `tmp/pdfs/build_case_report.py`, bản Markdown và PDF đã giao. Các kết quả kiểm cũ vẫn nằm trong hồ sơ D-79.

Đã xóa **2.254 file, 53.780.250 byte**. Lệnh batch đầu bị duyệt tự động chặn với `blocked by policy`; các lệnh dùng đường dẫn literal cụ thể, không dùng Force và không xóa toàn bộ tmp đã thành công. Kiểm lại 68 hash được bảo vệ đều không đổi. Không còn yêu cầu người dùng dọn thủ công các mục này.

Bốn đường `build`, `.playwright-cli`, `.cache/week5-checks`, `.cache/week6-final-wheel` đã vắng mặt khi kiểm. Không tính chúng là dữ liệu được xóa trong lượt này. Không xóa cả `tmp`, không xóa cache segmentation, `.venv`, `.venv-ls`, model, OOF hoặc wheel đã làm bằng chứng. Không xóa config/hồ sơ chỉ vì tên có phiên bản cũ; chúng có thể là đầu vào của snapshot đã đóng băng.

Tài liệu hiện hành được dẫn về báo cáo và prompt này. Hướng dẫn xóa toàn bộ `tmp` trong hồ sơ Week 6 được thay bằng liên kết tới phạm vi hiện tại. Giữ nguyên sự kiện xóa bị chặn ngày 10/11. Sửa ngày cập nhật của kế hoạch và mô tả cũ trong docstring validator rằng chưa có phần mềm. Không đổi contract khoa học, chủ sở hữu hoặc trạng thái gate.

File thuộc riêng lượt D-80:

- Tạo: `docs/REVIEW_AND_UPGRADE_PLAN_VI.md`, `docs/CODEX_NEXT_SESSION_PROMPT_VI.md`, `reproducibility/reviews/architecture_2026_11_11.json`.
- Đồng bộ: `README.md`, `CHANGELOG.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/WEEK6_HUY_VI.md`, `docs/writing/STE_AUDIT.md`, `models/README.md`, `reproducibility/README.md`, `reproducibility/decisions.md`, `reproducibility/week6/DOC_REVIEW.md`.
- Sửa mô tả, không sửa logic: `scripts/validate_docs.py`.
- Xóa: `tmp/pdf-env/`, `tmp/pdfs/append_case_technical.py`, `tmp/pdfs/validate_case_handoff.py`, `tmp/m1_case_final_pytest.log`, `tmp/m1_case_pytest.log`, `tmp/m1_case_verified_pytest.log`.

Các thay đổi source/config/tests khác xuất hiện trong `git status` đã có từ D-78/D-79. Lượt audit giữ nguyên byte của source, tests và configs đã kiểm kê; không nhận các thay đổi đó là code mới của D-80.

## 8. Kiểm tra và bàn giao

Kết quả kiểm sau thay đổi được ghi trong `verification` của hồ sơ audit. Chạy lại từ **CMD tại gốc repository**, dùng môi trường đã có:

| Kiểm local ngày 11/11 | Kết quả |
|---|---|
| Ruff | Qua |
| mypy src | Qua, 65 source file |
| pytest -q -ra | 355 qua, 3 bỏ qua; 96,45 giây; exit 0 |
| Validator tài liệu | 787 qua, 0 lỗi |
| git diff --check | Qua |
| Hash được bảo vệ | 68/68 không đổi |

Ba test tokenizer bỏ qua vì thiếu pinned resources trong cache D05. Diagnostic `Windows fatal exception: access violation` xuất hiện khi PyJNIus khởi tạo Java, tương tự hồ sơ trước; tiến trình tiếp tục và kết thúc exit 0. Không ghi đây là lỗi đã sửa hoặc kiểm tài nguyên tokenizer đã qua. Lượt này không đổi behavior ML nên không thêm test chỉ để kiểm một sửa docstring; synthetic probe F1 là bằng chứng bug còn mở.

```bat
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q -ra
.venv\Scripts\python.exe -I scripts\validate_docs.py .
git diff --check
```

Không dùng số smoke một fold 0,737693 của M4 để so trực tiếp với pooled OOF đầy đủ. Quota GPU lịch sử D-75 cũng không phải quota còn lại hiện nay. CI của commit cũ không đại diện checkout đang dirty. Lượt này không commit, push hoặc đổi deployment.

Đoạn gửi bạn kiểm thử:

> Điểm M1 tăng nhẹ sau chuẩn hóa case, nhưng chưa có bằng chứng nó tốt hơn toàn diện. Biến thể lowercase trước tách từ đã ổn định trên các phép thử case của Train. Tuy nhiên, SPAM-1 vẫn có trade-off. M2w hiện đạt Macro-F1 cao nhất trong các baseline đã chạy, khoảng 72,33% row CV và 72,18% group CV, nhưng chưa thể thay trực tiếp bundle M1 vì khác hợp đồng xác suất. Bước tiếp theo là so case policy kết hợp cân bằng lớp trên cùng folds, kiểm từng lớp và kiểm export/inference. Nhóm giữ mô hình đã bàn giao đến khi có đủ bằng chứng và quyết định tích hợp.
