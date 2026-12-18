# Kế hoạch triển khai VietTrust

**Phiên bản:** 4.2.0 · **Ngày hợp đồng:** 23/10/2026 · **Đối chiếu:** 05/12/2026.
**Dành cho:** Thái Quang Huy (SV1), Nguyễn Văn Minh (SV2) và công cụ AI của nhóm.

[PROJECT_STATUS](PROJECT_STATUS.md) giữ kết quả, bằng chứng và phần còn chờ.
[ROADMAP](ROADMAP.md) giữ phân công và điều kiện xong; mục 9.2 giữ thứ tự việc theo người. Hạn nộp duy nhất và danh sách việc còn lại nằm ở [checklist nộp bài](submission_checklist.md) (D-106).
[Hướng dẫn GPU local và Kaggle](LOCAL_GPU_VI.md) ghi môi trường CUDA dùng chung và tóm tắt D07/N03.
Các bước bên dưới mô tả phạm vi triển khai, không chứng minh task đã hoàn thành.
[Hồ sơ và lệnh tái lập G2a](../reproducibility/g2a/README.md) giữ bằng chứng và lệnh thực chạy cho I2 và demo G2a.

B07/B08 của Minh đã merge qua PR #90 ngày 09/11; kết quả UIT Dev đã bổ sung vào báo cáo tiến độ. B04 có merge PR #94 trong checkout. Minh đã xác nhận QA B05 local; B11 có build/run Docker Linux qua smoke model thật. Azure Container Apps đã deploy theo D-93; HTTP/model thật qua theo [hồ sơ thử](../reproducibility/release.md). Huy đã nộp B06 ngày 15/11 theo D-105.

[README Data report](reports/data_report/README.md) giữ bảng đối chiếu đề
`docs/course/ml-data.pdf`, truy vết bằng chứng, lệnh tạo thống kê Train và lệnh biên dịch báo cáo tiếng Anh. Không dùng lệnh
facts/EDA lịch sử để ghi đè bằng chứng khi cập nhật báo cáo. PDF và ZIP source đặt cùng nguồn trong `docs/reports/data_report/`; build tạm ở `tmp/`. D-97 cập nhật bố cục báo cáo. D-98 ghi xác nhận ngày 15/11 về việc hai người cùng rà nội dung, thảo luận và chốt nhãn; bản sửa làm rõ phương pháp và diễn giải agreement. D-99 phân biệt quy tắc báo cáo κ với tính xác định theo công thức và thêm bảng agreement. D-100 rút phần κ vào chú thích và sửa ngắt trang ở cuối EDA, giữ nguyên quy tắc và số liệu. README báo cáo dẫn hồ sơ kiểm tra mới. Export calib SV2 nhận ngày 14/11 khớp A03. Bốn tệp dev nhận bổ sung đã kiểm đủ 84/168/10; A04 đã hoàn tất sau xác nhận thống nhất dùng SV1 và kiểm bộ adjudicated (D-95).

Tài liệu này trả lời câu hỏi **"làm thế nào"**, từng bước, từ khởi động đến khi nộp. Nó không đặt ra quy tắc mới.

| Tài liệu | Trả lời câu hỏi | Khi mâu thuẫn |
|---|---|---|
| [PROJECT_SPEC](PROJECT_SPEC.md), [DATA_SPEC](DATA_SPEC.md), [ML_SPEC](ML_SPEC.md), [SYSTEM_SPEC](SYSTEM_SPEC.md) | Làm **cái gì**, con số nào, quy tắc nào | Đặc tả luôn thắng |
| [ROADMAP](ROADMAP.md) | **Danh sách việc** có mã, người làm, mức, điều kiện xong | ROADMAP thắng tài liệu này về mã việc và điều kiện xong |
| Tài liệu này | **Thứ tự, cách làm, file, hàm, test, lệnh, câu lệnh cho AI** | Thấy mâu thuẫn thì dừng, sửa tài liệu này hoặc ghi quyết định vào [`reproducibility/decisions.md`](../reproducibility/decisions.md), không tự chọn |

Mọi con số kỹ thuật (siêu tham số, seed, ngưỡng, giới hạn API) được **dẫn về mục đặc tả**, không chép lại nhiều lần, để chỉ có một nguồn sự thật. Tên hàm và tên file trong tài liệu này là **giao diện thống nhất của nhóm**: hai người và AI cùng dùng một tên, nên code ghép được với nhau.

---

## 1. Toàn cảnh các giai đoạn

Dự án không có hạn theo tuần (D-106). Hạn duy nhất là lần nộp cuối kỳ trong [checklist nộp bài](submission_checklist.md). Bảng dưới xếp theo thứ tự gate; chưa qua gate trước thì chưa làm việc sau gate. Ba dòng đầu đã xong và giữ làm lịch sử.

| Giai đoạn | Mốc | Kết quả phải có trước khi qua bước sau |
|---|---|---|
| Khởi động (đã xong) | G0 bắt đầu | Repo có khung code và CI; dữ liệu tải và kiểm hash; kiểm tra điều khoản sàn; công cụ gán nhãn chạy được |
| Chuẩn bị G0 (đã xong) | Chuẩn bị G0 | Bộ nạp dữ liệu, nhóm sản phẩm, 4 fold manifest đã chốt hash; bắt đầu B01; chốt D-38; kiểm công cụ Label Studio và tài khoản Kaggle |
| G0, G1 (đã xong) | **G0 dữ liệu**, **G1 baseline** · báo cáo tiến độ 1 | M0–M3, M1c, IB/I0/I1 có bảng; API + trang Kiểm tra một review chạy M1 trên Azure Container Apps; đo thời gian ba xương sống |
| Trước G2a | — | Vòng chọn xương sống xong, có `B*`; I2 chọn xương sống; tập dev VietTrust-Eval gán nhãn xong; module định tuyến, MatchGate, tổng hợp qua fixture |
| G2a | **G2a** (`insight-freeze`) | Trang Phân tích sản phẩm chạy M1 + I0; ReviewInsight runtime, MatchGate, quy tắc đã chốt; bắt đầu gán nhãn tập test |
| Trước G2 | — | M4/M5 đủ hai chế độ CV và ba seed; đối chứng mô tả xáo; robustness đã đóng băng |
| G2 | **G2** (`design-freeze`) · báo cáo tiến độ 2 nếu môn học còn yêu cầu nộp riêng | Quyết định promote M5; bản ghi freeze; tập test VietTrust-Eval gán nhãn xong |
| G3, G4 | **G3**, **G4** | Huấn luyện lại toàn Train; hiệu chỉnh trên Dev; **sự kiện Test duy nhất**; bảng kết quả cuối |
| Chuẩn bị G5 | — | Phân tích lỗi; bundle, Docker, Azure Container Apps, load test, video demo dự phòng |
| G5 | **G5 phát hành** · nộp | Báo cáo, slide, demo; năm sản phẩm nộp trước hạn trong checklist nộp bài |

Hai nhánh chạy song song: **SV1** lo dữ liệu ViSpamReviews và ReviewGuard; **SV2** lo khung repo, tiền xử lý, ReviewInsight, quy tắc, ứng dụng, dữ liệu mới. Cả hai cùng gán nhãn. Ai viết thì người kia nên review pull request khi có thể; review không bắt buộc (CONTRIBUTING §2).

Sau rollback ngày 26/10/2026, D02 và A02 từng phải làm lại. D02/A02 và phần việc Week 5 của Huy đã có bằng chứng mới. Bảng trên tóm tắt mốc của nhóm; khi chọn việc, dùng thứ tự theo người ở mục 9.2. D05, D06 và A03 thực hiện ở Week 6; D07 có thể sang Week 7. Trạng thái thực hiện nằm trong PROJECT_STATUS.

**Đường găng** (trễ là trễ cả dự án): D01 → D03 → D04 → N01 → N02 → N03 → N07/N08 → N11 → E01–E04.

---

## 2. Cách làm việc với AI

Nhóm dùng AI để viết code, nên chất lượng phụ thuộc vào **cách giao việc** và **cách kiểm tra**. Mỗi việc trong ROADMAP đi theo đúng một vòng lặp.

### 2.1 Vòng lặp cho một việc

1. **Tạo nhánh** có tên tiếng Anh mô tả công việc, ví dụ `feature/local-annotation-workflow`, từ `main` mới nhất (CONTRIBUTING §2, D-56). Mã ROADMAP ghi trong mô tả PR, không đưa vào tên nhánh.
2. **Dán câu lệnh** của việc đó (mục 5) vào công cụ AI, kèm khung chung ở 2.2.
3. **Yêu cầu AI viết test trước**, chạy để thấy test đỏ, rồi mới viết code cho test xanh.
4. **Tự chạy** `ruff check .`, `mypy src`, `pytest -q -m "not data and not java and not slow and not network"` trên máy mình (thêm `-m data` hoặc `-m java` khi việc đụng tới dữ liệu thật hay tách từ). Không tin câu "đã chạy test" của AI nếu chưa thấy kết quả.
5. **Tự review** theo danh sách 2.3, từng dòng.
6. **Mở pull request** có tiêu đề mô tả thay đổi bằng từ ngữ rõ ràng; ghi mã việc và kết quả kiểm tra trong mô tả PR (D-56). Người kia review theo 2.3 khi có thể (không bắt buộc, CONTRIBUTING §2). Theo D-63, không có bước cấu hình hoặc xác minh quản trị GitHub để đóng việc; CI tiếp tục báo kết quả kiểm tra.
7. **Rà soát toàn bộ Markdown**, đồng bộ tài liệu bị ảnh hưởng theo AGENTS trước khi đóng việc hoặc chuyển task/tuần/mốc. Dẫn bằng chứng; ghi rõ phần còn chờ và người phụ trách.
8. **Đánh dấu xong** trong ROADMAP khi đạt cột "Xong khi", ghi số liệu tổng hợp vào `reproducibility/` nếu việc có số liệu.

Một câu lệnh chỉ giao **một việc nhỏ, kiểm được** (một module hoặc một script). Không giao "làm cả ReviewGuard".

### 2.2 Khung câu lệnh chung

Dán khung này trước câu lệnh riêng của từng việc:

```text
Bạn đang làm trong repo reviewtrust-vn (Python 3.11, package src/reviewtrust).
Trước khi viết: đọc AGENTS.md và các mục đặc tả được nêu bên dưới. Đặc tả là hợp đồng:
không tự đổi số, tên, quy tắc. Nếu đặc tả mâu thuẫn hoặc thiếu, DỪNG và hỏi, không đoán.

Quy tắc bắt buộc:
- Giữ phạm vi file của việc. Trước khi kết thúc, rà soát toàn bộ Markdown và đồng bộ tài liệu bị ảnh hưởng theo AGENTS;
  không tự đổi quy tắc khoa học hoặc mở rộng phạm vi triển khai.
- Với thay đổi hành vi, viết test trước (pytest). Test CI dùng dữ liệu giả;
  test dữ liệu thật có marker riêng và chỉ chạy khi được phép theo gate.
- Không in, log hay lưu văn bản review, mô tả sản phẩm, nhãn từng dòng ra màn hình/notebook/Git.
- Mọi hàm công khai có type hint và docstring ngắn; không dùng biến toàn cục cho cấu hình.
- Không thêm thư viện mới nếu không được nêu; nếu cần, đề xuất và chờ đồng ý.
- Seed, đường dẫn, siêu tham số lấy từ tham số hàm hoặc file YAML trong configs/.
- Kết thúc: chạy các kiểm tra theo AGENTS, gồm kiểm tài liệu nếu có thay đổi; dán kết quả thật.
  Liệt kê phần còn chờ, người phụ trách và giới hạn kiểm. Chỉ chuyển task hoặc tuần sau khi đã đồng bộ tài liệu.
```

### 2.3 Danh sách review code do AI viết

Đây là những lỗi AI hay mắc trong đồ án học máy. Người viết và người review đều kiểm từng mục:

| # | Kiểm tra | Vì sao |
|---|---|---|
| 1 | Trong CV, mọi thứ học từ dữ liệu (TF-IDF, từ vựng danh mục, trọng số lớp, prior logit adjustment, scaler, nhiệt độ) được fit **chỉ trên phần fit của fold**. Hiệu chỉnh nhiệt độ sau G2 tuân theo ML_SPEC §8 | Rò rỉ dữ liệu làm điểm CV đẹp giả (ML_SPEC §5.3) |
| 2 | Nhãn ViSpamReviews Dev/Test và UIT Test cần `design-freeze`; giữ ngoại lệ Dev của R1 đã đăng ký. Trước gate chỉ kiểm hash và cấu trúc không nhãn. Gán nhãn Eval/Swap test sau `insight-freeze`; Live/Anchor sau `design-freeze`. Chạy mỗi mô hình đã đăng ký trên tập Test tương ứng đúng một lần trong sự kiện đã đóng băng | AGENTS quy tắc 7, 10–11; ML_SPEC §8–§10 |
| 3 | Đọc CSV có `keep_default_na=False`; không `dropna`, không `drop_duplicates` trên dữ liệu chính thức | AGENTS quy tắc 4 |
| 4 | ReviewGuard chỉ dùng đầu vào đã đăng ký. Chỉ R1 dùng `clean_tokenized_comment`; `platform`, `product_name`, `rating`, `num_sold`, `num_review` chỉ dùng trong ablation đã đăng ký | AGENTS quy tắc 3, 5 |
| 5 | Metric chính là `f1_score(labels=[0,1,2,3], average="macro", zero_division=0)`; không chọn theo accuracy | ML_SPEC §1.1 |
| 6 | Seed được truyền vào và ghi vào bản ghi run; không có `random.seed()` giấu trong module | Tái lập |
| 7 | Không `print(df.head())`, không log văn bản; notebook đã xóa output trước khi commit | DATA_SPEC §11, §12 |
| 8 | Hàm thư viện có thật và đúng phiên bản đã ghim (AI hay bịa tham số) | Chạy được trên Kaggle |
| 9 | Không "sửa nhẹ" đặc tả cho code dễ viết (đổi ngưỡng, bỏ một bước, đổi thứ tự nhãn) | Kết quả phải khớp báo cáo |
| 10 | Trường hợp biên có test: chuỗi rỗng, chỉ khoảng trắng, emoji, NFD, review 1 ký tự, mô tả rỗng | SYSTEM_SPEC §8 |
| 11 | Không có `try/except: pass`; lỗi có mã rõ ràng | CONTRIBUTING §5 |
| 12 | Không có trọng số, CSV, JSONL, zip, `.npy` trong `git status` | DATA_SPEC §12 |

### 2.4 Định nghĩa "xong" cho mọi pull request

- Các kiểm tra local `ruff check .`, `mypy src`, `pytest` và `python -I scripts/validate_docs.py .` xanh theo CONTRIBUTING §3; các test `data`/`java` liên quan xanh trên máy. Ghi riêng kết quả local và CI, không yêu cầu cấu hình required checks trên GitHub.
- Có test cho mọi hàm công khai mới; test không cần mạng, GPU hay dữ liệu thật.
- Đã tự review theo 2.3; người còn lại review khi có thể (không bắt buộc, CONTRIBUTING §2).
- Nếu việc tạo ra số liệu: số đã ghi vào `reproducibility/` (dạng tổng hợp, không có dòng dữ liệu) kèm run ID và commit.
- Nếu việc thay đổi hành vi so với đặc tả: đã có mục trong `decisions.md`.
- Toàn bộ Markdown đã được rà soát và tài liệu bị ảnh hưởng đã đồng bộ theo AGENTS. Trạng thái, bằng chứng, lịch theo người và hướng dẫn đang dùng không mâu thuẫn.

---

## 3. Chuẩn bị môi trường (tuần 4, cả hai người)

### 3.1 Máy cá nhân (Windows + VS Code)

1. Cài **Python 3.11** (python.org, tick "Add to PATH"), **Git**, **Java 17** (Eclipse Temurin JRE 17; VnCoreNLP cần Java), VS Code với extension Python và Ruff.
2. Clone repo vào thư mục làm việc, mở bằng VS Code, tạo môi trường ảo:

   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install --upgrade pip
   pip install pandas==3.0.5 numpy==2.4.6 scikit-learn==1.9.1 scipy==1.17.1
   ```

   Sau việc D02, cài bằng `pip install -e ".[ml,serve,dev]"` (máy không có GPU: cài `torch` bản CPU trước, như trong CI).
3. Kiểm tra `java -version` in ra 17. Nếu dùng WSL thì cài Java trong WSL; không trộn Python Windows với Java WSL.
4. Đặt biến môi trường `VIETTRUST_DATA` trỏ tới thư mục `data/` của repo (mặc định là `data/` nếu không đặt).

Hai máy có GPU NVIDIA dùng chung môi trường CUDA `.venv-gpu` cài từ
`requirements-cuda.lock` (`torch==2.15.0+cu132`, D-112) theo [LOCAL_GPU_VI](LOCAL_GPU_VI.md).
Giữ môi trường `.venv` CPU (`requirements.lock`) cho CI và kiểm hồi quy CPU. Azure
Container Apps tiếp tục dùng cấu hình CPU 2 vCPU / 4 GiB (D-93). Trước vòng chọn N03, đo
N02 trên GPU sẽ chạy và ghi thời gian máy khả dụng theo ML_SPEC §7.5. N02 cố định chuẩn bị
bằng chứng G1; N03 vẫn chờ G1, theo PROJECT_SPEC §10.

### 3.2 Kaggle (GPU)

1. Mỗi người một tài khoản Kaggle, **xác minh số điện thoại** để bật GPU và Internet trong notebook. Image Kaggle hiện dựng trên Colab runtime với **Python 3.13** (Kaggle/docker-python, `Dockerfile.tmpl`, kiểm ngày 23/10/2026), khác Python 3.11 trên máy: `requirements-kaggle.txt` dùng đúng các bản ghim của D02 (có wheel cho cả hai) và notebook đầu tiên (N01) in `python --version` vào bản ghi run. Việc tách từ VnCoreNLP chạy trên máy (cache của D05), nên Kaggle không cần Java.
2. Tạo **Kaggle Dataset riêng tư** `viettrust-data`: tải lên ba tệp **đã giải nén** `full_meta_data/preprocessed/{train,dev,test}.csv` của ViSpamReviews, ba tệp `data/*.jsonl` của UIT-ViSD4SA, thư mục `manifests/` (fold manifest, schema map; không có văn bản) và cache tách từ `interim/segmented_v2.parquet` (D05; thêm phần Dev/Test ngay trước E02). Cache phải ghi `project_light_v2`; không dùng cache v1 dưới tên v2. Kaggle có thể tự giải nén tệp `.zip` khi tải lên, nên `verify_fingerprints` phải kiểm **hash từng tệp CSV** (DATA_SPEC §2) và chấp nhận cả zip lẫn thư mục đã giải nén. Chia sẻ dataset riêng tư cho người còn lại. Việc có tệp held-out trong storage không cho phép đọc nhãn trước gate.
3. Tạo Kaggle Dataset riêng tư `viettrust-code`: mỗi lần cần chạy, tải lên wheel của package (`python -m build` tạo `dist/reviewtrust-<phiên-bản>-py3-none-any.whl`), tệp `requirements-kaggle.txt` và thư mục `configs/`. Ghi số phiên bản dataset vào bản ghi run. Cách này không cần đưa token GitHub vào Kaggle.
4. Tạo Kaggle Dataset riêng tư `viettrust-artifacts` để lưu đầu ra (dự đoán OOF, trọng số, nhật ký); tải về máy vào `artifacts/` (thư mục bị Git bỏ qua).
5. Xem hạn mức GPU tuần trong trang tài khoản (thường khoảng 30 giờ, Kaggle không công bố số cố định; REFERENCES V12). Mỗi phiên tối đa 12 giờ, nên mọi run phải lưu checkpoint mỗi epoch và chạy tiếp được.
6. `/kaggle/working` **không còn** khi mở phiên mới. Muốn chạy tiếp một run bị ngắt: bấm "Save Version" để lưu output, rồi ở phiên sau thêm phiên bản output đó làm **input** và trỏ thư mục checkpoint vào đó. Chỉ giữ checkpoint **cuối** và **tốt nhất** của mỗi run để không đầy ổ đĩa (khoảng 20 GB).

### 3.3 Azure for Students (triển khai, D-93)

1. Minh đã xác nhận đăng ký Azure for Students với 100 USD. Subscription đã được công cụ xác minh Enabled và spending limit On. Số dư và hạn dùng tín dụng còn chờ kiểm; 100 USD là mức Minh báo lúc đăng ký.
2. Dùng Azure Container Apps theo phương án được SYSTEM_SPEC §9.2 cho phép. Giữ spending limit; không nâng cấp sang gói trả tiền.
3. Theo [runbook B11](WEB_DEPLOYMENT_VI.md) để đăng nhập, kiểm subscription/quota/vùng, chọn registry riêng tư và đặt cảnh báo ngân sách trước deploy.
4. Giữ Docker local và video làm phương án dự phòng. Chưa có URL thì chưa đóng B11.

### 3.4 Quy ước thư mục không đưa lên Git

| Thư mục | Chứa |
|---|---|
| `data/raw/`, `data/extracted/` | Bản clone và giải nén hai corpus |
| `data/manifests/` | Schema map, fold manifest, manifest VietTrust-Eval/Swap |
| `data/annotations/` | Nhãn của từng người và bản thống nhất |
| `data/live/`, `data/external/` | VietTrust-Live; kho Extra (checkpoint, pool, lô gán nhãn) và bằng chứng quan sát nguồn (có thể chứa tên người đánh giá hiển thị công khai — không chia sẻ) |
| `data/interim/` | Văn bản đã chuẩn hóa/tách từ, cache cửa sổ mô tả |
| `artifacts/predictions/`, `artifacts/weights/`, `artifacts/logs/` | Dự đoán, trọng số, nhật ký tải từ Kaggle |
| `models/bundles/` | Bundle phát hành (SYSTEM_SPEC §2) |

`.gitignore` đã chặn các loại tệp này, nhưng **không phải lớp bảo mật**: luôn kiểm `git status` trước khi commit.

---

## 4. Kiến trúc code và giao diện thống nhất

Bố cục thư mục theo [SYSTEM_SPEC §1.1](SYSTEM_SPEC.md#11-repository-layout). Bảng dưới chốt **tên file và hàm công khai** cho từng module. AI được tự do với hàm nội bộ, nhưng không đổi các tên này nếu chưa thống nhất trong nhóm.

### 4.1 Quy ước chung

- **Hằng số** trong `src/reviewtrust/constants.py`: `LABELS = ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")` (đúng thứ tự, chỉ số 0–3); `ASPECTS` theo thứ tự DATA_SPEC §13.2; `POLARITIES = ("POSITIVE", "NEUTRAL", "NEGATIVE")`; `PAIRS` = 30 chuỗi `ASPECT#POLARITY` theo thứ tự aspect rồi polarity; `SEEDS = (13, 42, 2026)`; `PRODUCTION_SEED = 42`; `CATEGORIES` = 12 danh mục DATA_SPEC §6 (giữ đúng chính tả của dữ liệu).
- **Đường dẫn** trong `src/reviewtrust/paths.py`: thư mục gốc dữ liệu đọc từ biến môi trường `VIETTRUST_DATA`, mặc định `data/`; không viết cứng đường dẫn Windows.
- **Hash** của mọi manifest/cấu hình **mới** do nhóm tạo: SHA-256 của JSON chuẩn hóa (`sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`, mã hóa UTF-8), qua một hàm duy nhất `reviewtrust.data.manifests.canonical_sha256(obj)`. Riêng hai manifest VietTrust-Eval và VietTrust-Swap đã có hash trong DATA_SPEC: hash đó là SHA-256 của **nguyên byte tệp** do `scripts/insight_data_facts.py` ghi ra; kiểm bằng hash byte tệp, không chuẩn hóa lại.
- **Run ID**: `{model}-{backbone|na}-{manifest}-s{seed}-lr{lr|na}-{loss}-{git_short_sha}`, ví dụ `M4-visobert-cv3_row-s42-lr2e-05-L0-a1b2c3d`. Không có thông tin dòng dữ liệu trong run ID.
- **Cấu hình** YAML trong `configs/`, mỗi họ thí nghiệm một file (ví dụ `configs/reviewguard/m4_screen.yaml`); bản đầy đủ đã điền được lưu kèm mỗi run (ML_SPEC §15).
- **Dữ liệu riêng tư** chỉ đi vào `data/` và `artifacts/`; `reproducibility/` chỉ nhận số tổng hợp, hash và run ID.

### 4.2 Bảng module

Bảng này giữ giao diện đích cho cả các tuần sau. D07 và N03 có các hàng riêng cho phần mềm đã triển khai. Phạm vi chạy thật và các bước còn chờ theo PROJECT_STATUS; có code không đồng nghĩa đã chạy corpus hoặc nghiệm thu gate.

| Module | File | Hàm/lớp công khai (giao diện thống nhất) | Theo đặc tả |
|---|---|---|---|
| Dữ liệu ViSpamReviews | `data/vispam.py` | `load_benchmark(repo_dir, splits=("train",), *, with_labels=True, reproduction=False, has_gate=None)` trả DataFrame chuẩn; `load_raw(repo_dir, splits=("train",), *, with_labels=True, has_gate=None)`; `verify_fingerprints(repo_dir)` ném `DataIntegrityError` khi hash lệch. `with_labels=False` dùng cho kiểm cấu trúc held-out; `reproduction=True` chỉ mở cột R1 và ngoại lệ Dev đã đăng ký | DATA_SPEC §2, §3, §5 |
| Nhóm sản phẩm | `data/groups.py` | `product_groups(train_df) -> pd.Series` (nhãn nhóm của từng dòng Train: thành phần liên thông của `product_key` và mô tả chuẩn hóa NFC + gộp khoảng trắng; **dùng đúng thuật toán và nhãn chuỗi của `scripts/data_facts.py`**, vì `StratifiedGroupKFold` chia theo thứ tự sắp xếp của nhãn nhóm) | DATA_SPEC §6, D-23 |
| Hạ tầng dữ liệu | `data/errors.py`, `data/storage.py`, `data/fingerprints.py`, `data/partitions.py` | Hiện có `DataError`, `DataIntegrityError`, `SchemaError`, `FrozenArtifactError`; `atomic_write`, `write_once`, `json_bytes`; các hash đã đăng ký; `require_label_access(split, *, insight=False, has_gate=None)`. Git mặc định kiểm tag `design-freeze`; runner không có Git phải xác minh bằng chứng freeze trước khi trả `True` | DATA_SPEC §2, §13, §15; ML_SPEC §8 |
| Chất lượng và trùng | `data/quality.py`, `data/dedup.py` | `text_flags(text, informal) -> dict`; `dup_key(text)`, `near_duplicates(a, b, threshold)` | DATA_SPEC §7 |
| VietTrust-Live | `data/tiki.py`, `data/live.py` | `PoliteClient`, `CachedApi`, `Rule.from_yaml`, `collect`, `redact`, `html_to_text`; `load_live(path, version)`, `validate_live(ds)` | DATA_SPEC §15 |
| Gán nhãn | `data/annotations.py`, `data/annotation_io.py`, `data/annotation_ui.py` | Kiểm bản ghi và span; khai báo đơn vị `codepoint` hoặc `utf16`; `to_tasks(items)`; `label_config(task, *, aspect_interface="pairs_v1")`; `export_bundle(..., aspect_interface="pairs_v1")`; `import_annotations(..., offset_unit="utf16")`. `guided_v2` là tùy chọn tường minh; độ đồng thuận còn thuộc A03–A05 | DATA_SPEC §14.3 |
| Kho Extra (D-40–D-45) | `data/access.py`, `data/extra_pool.py`, `data/protected.py`, `data/tiki_extra.py`, `data/tgdd.py`, `data/hoangha.py`, `data/shopee.py` | `GuardedFetcher` (robots.txt, nhịp, ngân sách, dừng), `RobotsRules`, `DiskCache`; `collect_pool`, `overlap_audit`, `select_annotation_batch`, `pool_facts`; `protected_texts`; `TikiSource`, `TgddSource`, `HoangHaSource` | DATA_SPEC §17 |
| Từ không chuẩn | `text/informal.py` | `load_informal_tokens(path) -> frozenset[str]` (`configs/text/informal_lexicon_v0.yaml`) | DATA_SPEC §17 |
| UIT-ViSD4SA | `data/visd4sa.py` | `load_visd4sa(root, split, *, has_gate=None) -> list[AspectComment]`; `AspectComment(text, pairs: frozenset[str], spans: list[Span], invalid_spans: int)`; `verify_visd4sa(root)` kiểm hash/số dòng mà không phân tích nhãn. UIT Dev được dùng theo protocol ReviewInsight; nhãn Test cần gate | DATA_SPEC §13 |
| Manifest | `data/manifests.py` | `canonical_sha256(obj)`; `make_fold_manifests(train_df, groups) -> dict[str, dict[str, int]]`; `save_manifest(name, mapping, *, directory=...) -> str` yêu cầu đích ngoài thư mục đóng băng, ghi một lần và trả hash; `load_manifest(name, *, directory=None)` kiểm metadata/hash; `inner_split(fit_row_ids, labels, groups, fold_id, grouped) -> (fit, stop)` (`fold_id` bắt đầu từ 0, `random_state = 1000 + fold_id`; dòng theo thứ tự Train) | ML_SPEC §5.1, §5.4 |
| Tập tự xây dựng | `data/eval_sets.py` | `load_eval_manifest()`, `load_swap_manifest()` (kiểm SHA-256 byte tệp với DATA_SPEC §14.2, §14.6); `sample_product_order() -> list[str]` (tính lại thứ tự rút mẫu 40 sản phẩm đúng như `scripts/insight_data_facts.py`, kiểm khớp manifest; chỉ số 0–9 là dev); `load_anchor_manifest()` (kiểm SHA-256 với DATA_SPEC §16.2); `exclude_eval_rows(df, subsets)` dùng cho mọi bảng ví dụ, loại cả dòng VietTrust-Anchor cho đến khi A06 xong | DATA_SPEC §14, §16 |
| Chuẩn hóa | `text/normalize.py` | `project_light_v2(text) -> str` (`html.unescape` đúng một lần rồi bước 1–3; D-38 đã chốt 30/10/2026); `tone_normalize(text) -> str` (bảng trong `configs/text/tone_v1.yaml`, có hash); `has_letter(text) -> bool` | DATA_SPEC §9.1 |
| Tách từ | `text/segment.py` | `class Segmenter` (bọc `py_vncorenlp`, chỉ `wseg`, đường dẫn tuyệt đối, khóa luồng); `segment(text) -> str`; `class CachedSegmenter(path)` (đọc cache `segmented_v2` theo `row_id`, có metadata `project_light_v2`, dùng trên Kaggle) | DATA_SPEC §9.1, SYSTEM_SPEC §9.1 |
| Đơn vị từ | `text/units.py` | `word_units(text, backbone) -> list[str]` (PhoBERT: từ đã tách; ViSoBERT/BamiBERT: token theo khoảng trắng của văn bản bước 3) | ML_SPEC §6.0 |
| Cửa sổ mô tả | `text/windows.py` | `pack_windows(units, count_tokens, L=254) -> list[list[str]]`; `select_window_indices(J, K=4) -> list[int]`; `token_coverage(...) -> float` | ML_SPEC §6.2 |
| Tín hiệu chép | `text/copy_signal.py` | `copy_containment(review, description) -> float` | ML_SPEC §4.3 |
| Mệnh đề | `text/clauses.py` | `clauses_v1(raw_text) -> list[Clause]`; `Clause(text, start, end, raw_start, raw_end)` | ML_SPEC §16.4 |
| Đặc trưng | `features/tfidf.py`, `features/handcrafted.py` | `make_tfidf() -> sklearn transformer` (nhánh từ + nhánh ký tự + chuẩn hóa L2); `handcrafted_features(light_text, segmented_text) -> np.ndarray` (12 cột, đúng thứ tự ML_SPEC §4.2; chỉ cột số từ dùng văn bản đã tách) | ML_SPEC §4 |
| Mô hình cổ điển | `models/classical.py` | `make_classical(model_id, C=None, *, lowercase=False) -> Pipeline` cho `M0, M1, M1w, M2, M2w, M3, M1c`; `lowercase=True` chỉ cho M1 experimental theo D-78 | ML_SPEC §3, §4; [D-78](reports/M1_CASE_STUDY_VI.md) |
| Xương sống | `models/backbones.py` | `BackboneSpec(name, hf_id, revision, segmented, licence)`; `BACKBONES` (ba mục); `load_tokenizer(spec)`, `load_encoder(spec)`; `TokenizerAdapter` (giao thức chung để test dùng tokenizer giả) | ML_SPEC §6.0 |
| Mô hình neural | `models/neural.py` | `M4Model`, `M5Model`, `InsightModel` (đầu 30 nhãn); `masked_mean(hidden, mask)` | ML_SPEC §6.1, §6.3, §16.3 |
| Hàm mất mát | `models/losses.py` | `make_loss(loss_id, class_counts) -> Callable` cho `L0–L4`; logit adjustment chỉ cộng prior khi huấn luyện | ML_SPEC §7.2 |
| Huấn luyện | `training/neural.py` | `train_fold(cfg, fit, stop, score) -> FoldResult` (lưu checkpoint mỗi epoch, chạy tiếp được, early stopping trên NLL của phần `stop`) | ML_SPEC §5.4, §7.1 |
| CV cổ điển | `training/cv.py`, `training/classical.py` | `run_classical_cv(model_id, C, manifest_name, df) -> CVResult`; `run_classical_screen` chạy kế hoạch và lưu OOF riêng tư | ML_SPEC §5, §7.3 |
| Kiểm ngữ cảnh D07 | `data/context_audit.py` | `run_context_audit(data, output, ...)` kiểm nguồn và đo Train không kèm nhãn, ghi tổng hợp một lần | DATA_SPEC §10, ML_SPEC §6.1–§6.2 |
| Vòng chọn N03 | `training/screen.py` | `screen_plan(config)` không đọc corpus; `run_screen(config, data, output, readiness, max_new_fits=...)` kiểm G1/ngân sách GPU, lưu OOF riêng tư và kết quả tổng hợp | ML_SPEC §5, §7.3 |
| Nghiên cứu loss N04 | `training/loss_study.py` | `loss_plan(config)` không đọc corpus; `run_loss_study(config, data, output, max_new_fits=...)` kiểm hash baseline L0 seed 42 của N03, chạy L1/L2, gọi `choose_loss`, chạy seed 13/2026 nếu thay L0; lưu OOF riêng tư | ML_SPEC §7.3 bước 4, D-102 |
| Quy tắc chọn | `training/selection.py`, `training/screen.py` | Đã có `choose_C`, `best_classical`; N03 có `choose_learning_rate`, `choose_backbone`. N04 có `choose_loss` (D-102, `LossScores`, `LossDecision`). `final_epochs` chưa triển khai | ML_SPEC §7.3 |
| Bản ghi run | `training/registry.py` | `RunRecord` (các trường ML_SPEC §15); `append_run(record)` vào `reproducibility/runs.json`; `save_predictions(run_id, ...)` vào `artifacts/predictions/` | ML_SPEC §15 |
| Huấn luyện lại | `training/refit.py` | `refit_full_train(cfg, final_epochs, seed)` | ML_SPEC §10.1 |
| Đo lường | `evaluation/metrics.py` | `macro_f1`, `per_class_report`, `confusion`, `nll`, `brier`, `ece15_top`, `ece15_q`, `average_precision_any_spam`; `pair_micro_f1`, `pair_macro_f1`, `aspect_f1` | ML_SPEC §1, §16.5 |
| Hiệu chỉnh | `evaluation/calibration.py` | `fit_temperature(logits, labels) -> TemperatureFit(T, applied, nll_before, nll_after)` | ML_SPEC §8 |
| Thống kê | `evaluation/bootstrap.py`, `evaluation/stats.py` | `paired_cluster_bootstrap(y, pred_a, pred_b, clusters, metric, n=2000, seed=2026)`; `bootstrap_p_value`; `holm(pvalues)`; `wilson_interval(k, n)` | ML_SPEC §12.1 |
| Độ bền | `evaluation/robustness.py` | `remove_diacritics`, `to_teencode` (từ điển `configs/robustness/teencode_v1.yaml`), `repeat_chars`, `perturb_spacing` | ML_SPEC §11 |
| End-to-end | `evaluation/endtoend.py` | `apply_policy(policy_id, reviews, ...)`; `reference_claims(...)` (`C*`, `C*_rel`); `claim_metrics(...)`; `matchgate_metrics(...)` | ML_SPEC §17 |
| Giải thích | `explain/occlusion.py`, `explain/coefficients.py` | `word_occlusion(model, text, ...) -> Explanation`; `top_ngrams(model, k)` | ML_SPEC §14 |
| ReviewInsight | `insight/lexicon.py`, `insight/i1.py`, `insight/i2.py`, `insight/evidence.py`, `insight/runtime_choice.py` | `mine_lexicon(train_comments) -> Lexicon`; `apply_i0(lexicon, text)`; `make_i1(C)`; `choose_threshold(probs, gold)`; `evidence_clause(scorer, text, pair)`; `evidence_hit(...)`; `choose_runtime(F_i0, F_i1, F_i2, fits_budget)` | ML_SPEC §16 |
| Trạng thái | `aggregation/decision.py` | `decision_state(p) -> str`; `check_probability_invariants(p)` | PROJECT_SPEC §6.1, SYSTEM_SPEC §4 |
| Định tuyến | `aggregation/routing.py` | `route_v1(decision_state, predicted_label, match_status, mode) -> str` | PROJECT_SPEC §6.2 |
| MatchGate | `aggregation/relevance.py` | `load_product_types(path)`; `target_type(name, description, types)`; `match_review(review_light, aspects, target, types) -> MatchResult(status, reason, evidence)` | PROJECT_SPEC §6.2, ML_SPEC §17.7 |
| Tổng hợp | `aggregation/aggregate.py` | `aggregate_v1(reviews, m_min=2) -> Report` (nhận định, cảnh báo, bằng chứng); `check_report_invariants(report)` | PROJECT_SPEC §6.3, SYSTEM_SPEC §4 |
| Báo cáo sản phẩm | `product/report.py` | `ProductReportService.build(product, reviews) -> dict` (gọi ReviewGuard → định tuyến → ReviewInsight → MatchGate → tổng hợp) | SYSTEM_SPEC §1, §3.8 |
| Phục vụ | `serving/app.py`, `serving/schemas.py`, `serving/errors.py`, `serving/bundle.py`, `serving/inference.py`, `serving/ratelimit.py`, `serving/importer.py` | `create_app(bundle_dir=None) -> FastAPI` (ưu tiên argument, rồi `VIETTRUST_BUNDLE`, rồi `configs/serving/model_v1.yaml` theo D-90); mô hình Pydantic `extra="forbid"`; `load_bundle(path)` kiểm SHA-256; `InferenceService.predict(...)`; `import_product(url)` (sau cờ tính năng) | SYSTEM_SPEC §2–§7 |

Đường dẫn trong bảng tính từ `src/reviewtrust/`.

Bảng là giao diện mục tiêu; xem PROJECT_STATUS để biết phần đã triển khai. D07 hiện dùng data/context_audit.py; N03 dùng training/screen.py, được mô tả tại task tương ứng. Các collector và audit lịch sử giữ ở tag archive/pre-rollback-e13f25d; không có việc nào yêu cầu làm lại collector. CollectionStopped thuộc collector đã lưu trữ, không thuộc data/errors.py hiện hành.

### 4.3 Kiểm thử không cần mạng và GPU

- Test mô hình neural dùng **mô hình Transformer nhỏ ngẫu nhiên** tạo từ cấu hình trong code (ví dụ `RobertaConfig(hidden_size=32, num_hidden_layers=2, num_attention_heads=2, intermediate_size=64)`) và một `TokenizerAdapter` giả tách theo khoảng trắng. Không tải mô hình từ Hugging Face trong CI.
- Test `Segmenter` thật được đánh dấu `@pytest.mark.java` và bỏ qua trên CI nếu thiếu Java; logic xung quanh dùng segmenter giả.
- Mọi test dùng câu tự viết (ví dụ trong SYSTEM_SPEC §4 và hướng dẫn gán nhãn §9), không dùng dòng của bộ dữ liệu.

### 4.4 Quy trình chạy trên Kaggle

N01/N02 dùng bốn khối dưới đây; logic mô hình nằm trong src/. Môi trường CUDA local và phương án dự phòng Kaggle nằm trong [LOCAL_GPU_VI.md](LOCAL_GPU_VI.md):

1. **Cài đặt:** notebook tìm đúng một wheel `reviewtrust-*.whl` bên dưới `/kaggle/input` có `requirements-kaggle.txt` và `configs/neural_smoke_v1.yaml` bên cạnh. Gọi `pip install --force-reinstall --no-deps <wheel>` rồi `pip install -r <CODE>/requirements-kaggle.txt`; `CODE` là thư mục chứa wheel thực tế. Xóa các import VietTrust cũ sau khi thay wheel cùng phiên bản. Giữ torch/numpy/pandas có sẵn của Kaggle. Kiểm các phiên bản trong `requirements-kaggle.txt`, CUDA và cả ba tokenizer trước khi fit. Dừng nếu `sklearn.__version__ != "1.9.1"`; phần chia early stopping phụ thuộc phiên bản này (ML_SPEC §5.1, §5.4). Ghi phiên bản thực tế và GPU vào `RunRecord`. Kaggle đọc cache `segmented_v2` của D05, nên không cần Java hoặc `py_vncorenlp` cho N01/N02. Phiên mới cần chạy **Run All** từ đầu.
2. **Cấu hình:** đọc YAML từ `CODE/configs/`. Tìm đúng một cache dưới `/kaggle/input`, có `raw/` và `manifests/` cùng gốc. `prepare_kaggle_data` khôi phục đúng ZIP nguồn từ commit tác giả nếu Kaggle đã giải nén chúng, rồi kiểm hash. Thiếu hoặc trùng bundle thì dừng. Đặt mode ở một cell. Đầu ra N01/N02 ở `/kaggle/working/viettrust-week6/<BUNDLE_ID>/<MODE>/`; `BUNDLE_ID` là tiền tố SHA-256 wheel. Giữ kết quả bản code cũ riêng biệt và giữ kiểm identity khi chạy tiếp.
3. **Chạy:** N01/N02 gọi `run_neural_smoke(CONFIG, DATA, OUTPUT, mode=MODE)`. `smoke` chạy một fold M4; `timing` đo ba M4, M5 và I2. Runner lưu checkpoint và bản ghi theo run. Vòng chọn mô hình sau này phải theo gate và ML_SPEC, không dùng smoke làm vòng chọn.
4. **Lưu:** xuất `summary.json`, bản ghi và ZIP sau khi runner hoàn tất. Riêng N02 timing, giữ notebook và các JSON gốc: `summary.json`, `runs.json`, `config.json` và `result.json` của năm job; có thể tải một ZIP metadata nhỏ. ZIP đầy đủ chứa checkpoint/cache timing là tùy chọn. Với các run khác, giữ dự đoán `.npy` và checkpoint `safetensors` theo yêu cầu tái hiện/chạy tiếp tương ứng. Artifact riêng tư nằm ngoài Git. Tải output cần giữ trước khi dừng phiên. Thao tác đóng gói Kaggle và chạy local theo [LOCAL_GPU_VI.md](LOCAL_GPU_VI.md#6-phương-án-dự-phòng-trên-kaggle-gpu).

Không in văn bản review, không để output có bảng dữ liệu. Ghi thời gian GPU của mỗi run vào `RunRecord` để theo dõi hạn mức.

---

## 5. Kế hoạch theo giai đoạn

Ba mục "Tuần 4–6" ghi việc đã xong, giữ tên tuần làm lịch sử. Từ mục "Trước G2a", tiêu đề theo gate và không có hạn theo tuần (D-106). Mỗi việc ghi: **mã ROADMAP · tên · người · mức**, rồi các bước làm, file, lệnh kiểm tra, điều kiện xong và câu lệnh riêng cho AI (dán sau khung chung ở 2.2). Mức: **TT** tối thiểu, **MT** mục tiêu, **MR** mở rộng.

### Tuần 4 (19–24/10) — khởi động và dữ liệu

**Phạm vi của Huy — hoàn thành (xác nhận 30/10/2026, D-57).** D01, D13 và phần việc chung A01 đã xong; D14 mức Mở rộng đã chạy.

Thứ tự trong tuần: D10 (đã xong) ưu tiên sớm; D02 trước mọi việc code; D01, D08, D09, D13 (đã xong); A01 (đã xong), A02 cuối tuần. Quy trình cộng tác theo [CONTRIBUTING mục 2–3](../CONTRIBUTING.md#2-nhánh-và-commit); D-63 đã bỏ đầu việc quản trị GitHub.

#### D10 · Kiểm tra điều khoản của sàn · SV2 · MT — đã xong (23/10/2026)

Kết luận: Tiki được phép có điều kiện (VietTrust-Live tối đa 20 sản phẩm, 300 review), Shopee không (`decisions.md` mục ROADMAP D10). Các lần thu thập sau có quyết định riêng: Live v2, v3 (D-33, D-34); kho phát triển không nhãn (D-40 đến D-44, việc D14).

#### D02 · Khung repo, phụ thuộc, CI · SV2 · TT

**Cập nhật 30/10/2026: D02 hoàn thành.** [PR #81](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/81) đã merge; [CI `test` trên main](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/41017365887) và [docs `validate`](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/41017365857) đều xanh ở commit `a306ee61eee30fdd5ad0eceb0db7ac55e26a94e2`. Cài editable đầy đủ đã qua trên Python 3.11.18; cả ba tokenizer/encoder qua kiểm câu tự viết trên CPU (`reproducibility/week4/backbone_smoke.json`); wheel Linux đã kiểm cho Python 3.11/3.13. Ngoại lệ nguồn duy nhất `py_vncorenlp==0.1.4` được Minh đồng ý (D-53); các phụ thuộc bên thứ ba khác vẫn dùng wheel.

**Trạng thái (26/10/2026):** chưa làm. Bản làm sớm ngày 24/10/2026 (D-35) đã lưu trữ ở tag `archive/pre-rollback-e13f25d`.

**Bản làm sớm đã lưu trữ (tham khảo; nhóm tự làm lại phần này):** `pyproject.toml` (Python ≥ 3.11; lõi `pandas==3.0.5`, `numpy==2.4.6`, `scikit-learn==1.9.1`, `scipy==1.17.1`, `pyyaml`; extras `dev`, `eda`; marker `data`, `java`, `slow`, `network`; ruff line-length 110; mypy strict cho `src/`), khung `src/reviewtrust/` (`constants.py`, `paths.py`, `data/`, `text/`), `.github/workflows/ci.yml` (ruff, `mypy src`, pytest không cần dữ liệu riêng, Java hay mạng).

**Các bước tự làm:**

1. Tạo `pyproject.toml` (package `reviewtrust`, `src/` layout, Python 3.11) với phụ thuộc lõi và các nhóm tùy chọn (extras):
   - lõi: `pandas==3.0.5`, `numpy==2.4.6`, `scikit-learn==1.9.1`, `scipy==1.17.1`, `lightgbm`, `pyyaml`, `safetensors`, `py_vncorenlp==0.1.4`;
   - `ml`: `torch`, `transformers`, `tokenizers`, `sentencepiece`, `huggingface_hub`;
   - `serve`: `fastapi`, `uvicorn`, `pydantic>=2`, `python-multipart`, `httpx` (cần cho `TestClient`);
   - `dev`: `pytest`, `ruff`, `mypy`, `build`;
   - `e2e` (chỉ chạy trên máy, không chạy trong CI chính): `playwright`, `locust`.
2. Ghim phiên bản `torch`, `transformers`, `tokenizers`, `lightgbm` bằng bản ổn định mới nhất tại thời điểm làm **mà cả ba xương sống nạp được**. Model card BamiBERT ghi ví dụ "Using transformers<=5.5.0" (REFERENCES V20). Trước khi chốt, chạy một script nhỏ nạp cả ba tokenizer và ba mô hình ở revision đã ghim, kiểm PhoBERT dùng tokenizer Python (`PhobertTokenizer`, `use_fast=False`) và mã hóa đúng một câu đã tách từ. Nếu một phiên bản không thỏa cả ba, chọn phiên bản cũ hơn thỏa cả ba. Mọi bản ghim phải có wheel (trừ ngoại lệ nguồn `py_vncorenlp==0.1.4`, D-53) cho **CPython 3.11** (máy cá nhân, CI, Docker) **và 3.13** (Kaggle, mục 3.2) — kiểm bằng `pip install --dry-run --ignore-installed --only-binary=:all: --python-version 3.13 --platform manylinux_2_28_x86_64 --target <thư-mục-tạm> <danh-sách-ghim>` rồi lặp lại với `--python-version 3.11`; numpy 2.5 trở lên cần Python ≥ 3.12 nên không dùng (quyết định D-32). Sinh `requirements.lock` (`pip freeze` trong venv sạch có `.[ml,serve,dev]`), tạo `requirements-kaggle.txt` (mục 3.2) và ghi lý do chọn phiên bản vào `decisions.md`.
3. Lấy **revision** (commit sha trên Hugging Face, ví dụ `huggingface_hub.model_info(id).sha`) của `vinai/phobert-base`, `uitnlp/visobert`, `Qualcomm-AI-Research/BamiBERT` và ghi vào `configs/backbones.yaml` ngay ở việc này, để mọi việc sau (D07, N01, N02) dùng cùng revision.
4. Tạo khung thư mục theo SYSTEM_SPEC §1.1 với `__init__.py`, `constants.py`, `paths.py` (mục 4.1), `tests/` với một test kiểm tra `LABELS` và `PAIRS` (30 phần tử, đúng thứ tự).
5. Thêm workflow `.github/workflows/ci.yml`: Python 3.11; cài `torch` bản **CPU** (`pip install torch==<bản ghim> --index-url https://download.pytorch.org/whl/cpu`) rồi `pip install -e ".[ml,serve,dev]" --only-binary=:all: --no-binary=py-vncorenlp` (ngoại lệ nguồn đã duyệt D-53); chạy `ruff check .`, `mypy src`, `pytest -q -m "not data and not java and not slow and not network"`. Giữ `docs.yml` hiện có.

**Kiểm tra:** `pip install -e ".[ml,serve,dev]"`, `ruff check .`, `mypy src`, `pytest -q -m "not data and not java"`.
**Xong khi:** CI xanh trên `main`; `configs/backbones.yaml` có đủ ba revision; `requirements.lock` sinh từ venv sạch.

**Câu lệnh cho AI:**

```text
Việc D02. Đọc SYSTEM_SPEC §1.1, CONTRIBUTING §1 và §5, mục 3.2 và 4.1 của docs/IMPLEMENTATION_PLAN.md.
Tạo pyproject.toml (setuptools, src layout, package reviewtrust, Python 3.11) với phụ thuộc lõi và extras
"ml", "serve", "dev", "e2e" đúng danh sách tôi đưa: <dán danh sách phụ thuộc đã ghim>.
Tạo khung thư mục src/reviewtrust/ theo SYSTEM_SPEC §1.1 (mỗi thư mục có __init__.py rỗng),
src/reviewtrust/constants.py và paths.py đúng mục 4.1, tests/test_constants.py,
configs/backbones.yaml (ba xương sống: hf_id, revision, segmented, licence),
.github/workflows/ci.yml (torch CPU từ index của PyTorch, rồi pip install -e ".[ml,serve,dev]";
ruff, mypy src, pytest -m "not data and not java and not slow").
Đăng ký các marker data, java, slow trong pyproject.toml. Cấu hình ruff (line-length 110) và mypy (strict cho src/).
Không thêm thư viện ngoài danh sách.
```

#### D01 · Tải ViSpamReviews, kiểm sự thật dữ liệu · SV1 · TT — đã xong (SV1 xác nhận; tái sinh giống từng byte trong `.venv` theo D-32)

Kiểm lại trên máy mới: [data/README.md](../data/README.md) bước 1–3 (Windows: `git clone -c core.autocrlf=false`, chạy `python -X utf8 -I`); `data/DATA_FACTS.check.json` phải giống từng byte `reproducibility/DATA_FACTS.json`. Lệch ở bất kỳ đâu → dừng, ghi `decisions.md`, không huấn luyện.

#### D08 · Tải UIT-ViSD4SA, kiểm hash · SV2 · TT — đã xong (23/10/2026)

Commit UIT-ViSD4SA `0a503883…`; hash ba tệp `.jsonl` và `UIT-ViSFD.zip` khớp DATA_SPEC §13.1, §13.3 (`decisions.md` mục ROADMAP D08, D09). Kiểm lại: [data/README.md](../data/README.md) bước 5.

#### D09 · Manifest VietTrust-Eval và VietTrust-Swap · SV2 · TT — đã xong (23/10/2026)

Sinh cùng lệnh của D08; hash khớp DATA_SPEC §14.2, §14.6 (kiểm lại 25/10/2026). Hai tệp chỉ nằm trong `data/manifests/`.

#### D13 · Manifest VietTrust-Anchor · SV1 · MT — đã xong (23/10/2026)

167 dòng Train theo D-31; hash `4a509cbc…` khớp DATA_SPEC §16.2. Còn hiệu lực: `exclude_eval_rows` loại cả dòng Anchor khỏi mọi bảng ví dụ có nhãn đến hết A06; nhãn Anchor chỉ gán ở A06 và không bao giờ dùng để sửa nhãn gốc, huấn luyện hay tinh chỉnh.

#### A01 · Thống nhất hướng dẫn gán nhãn · SV1 + SV2 · TT — đã xong (Issue #1)

Thống nhất ở bản 3.2.1; bản hiện hành [3.3.0](annotation/HUONG_DAN_GAN_NHAN.md) thêm mục 11 (VietTrust-Anchor, D-31): cả hai đọc lại mục 11 trước A06. Sửa hướng dẫn thì tăng phiên bản, ghi `decisions.md` và `CHANGELOG.md`; hướng dẫn đóng băng trước khi gán nhãn tập test.

#### A02 · Công cụ gán nhãn chạy trên máy · SV2 · TT

**Cập nhật 30/10/2026: A02 hoàn thành kiểm local.** Đã triển khai xuất/nhập, kiểm offset và bộ lọc bảo vệ; phục hồi đúng hash ba manifest mẫu, không tạo bốn fold. Minh đã gán năm câu tự viết trên UI Label Studio 1.23.2; export nguyên vẹn nhập thành công năm bản ghi với `--offset-unit codepoint` (D-55). Emoji, NFD, hai cặp và câu không có span qua kiểm tra; 42 test local xanh. Bằng chứng: `reproducibility/week4/annotation_smoke.json`. Kiểm CI hiện hành ở PR `feature/local-annotation-workflow` trước khi merge bản sửa D-55. Cách chạy: [công cụ gán nhãn local](annotation/CONG_CU_GAN_NHAN.md). Chưa gán nhãn corpus thật.

**Trạng thái trước triển khai (26/10/2026):** chưa làm. Bản làm sớm ngày 24/10/2026 đã lưu trữ ở tag `archive/pre-rollback-e13f25d`. Trạng thái này đã được thay bằng bằng chứng A02 ngày 30/10 ở trên.

**Giao diện hiện hành:** CLI dùng các cờ `--task`, `--subset`, `--annotator`, `--bundle`, `--input` và `--output` như [hướng dẫn công cụ](annotation/CONG_CU_GAN_NHAN.md). Không dùng cú pháp positional của bản lưu trữ. `scripts/agreement.py calib data` cần đủ hai tệp nhãn calib độc lập trước khi tính điểm.

**Cập nhật 01/11/2026:** Huy đã hoàn thành vòng UI năm câu tự viết. D-59 thêm `guided_v2`; D-60 làm giao diện gọn. Xem [hướng dẫn CMD Label Studio](annotation/CONG_CU_GAN_NHAN.md#5-chạy-nhanh-label-studio-bằng-windows-cmd-vs-code). Đây là kiểm công cụ; các vòng A03–A06 sau đó đã hoàn tất và khóa cục bộ theo D-120.

**Cách chạy Label Studio** (không đưa dữ liệu lên dịch vụ nào):

- cài Label Studio **1.23.2** trong `.venv-ls` riêng để không xung đột với môi trường nghiên cứu;
- đặt `LABEL_STUDIO_BASE_DATA_DIR` vào thư mục riêng của từng người trước `label-studio start`; máy Huy dùng `data/annotations/labelstudio/huy-week5`, cổng 8081;
- **mỗi người một bản Label Studio trên máy mình**: bản cộng đồng cho người dùng cùng một bản xem chú thích của nhau, mất tính gán nhãn mù.

**Các bước tự làm:**

1. `scripts/annotation_export.py --task {aspect,match,type} --subset {calib,dev,test} --annotator SV1` (`calib` = 50 bình luận UIT-ViSD4SA Train của vòng hiệu chỉnh, chọn bằng seed 2026 theo hướng dẫn gán nhãn §7): tạo tệp nhập cho Label Studio từ manifest, **chỉ** gồm văn bản review, tên và danh mục sản phẩm (lượt khớp sản phẩm: trộn mục `own` và `swap` bằng seed cố định, ẩn cột `pairing`). Không xuất nhãn spam, không xuất dự đoán.
2. Cấu hình lượt khía cạnh theo bundle đã xuất: mặc định `pairs_v1` dùng 30 nhãn; tùy chọn `--aspect-interface guided_v2` dùng một công cụ đánh dấu và menu khía cạnh/cảm xúc theo từng vùng. Bản gọn của Huy giữ cùng hợp đồng `guided_v2`. Lượt khớp dùng `<Choices>` `MATCH/MISMATCH/NONE`; lượt loại sản phẩm dùng `<Choices>` theo hướng dẫn §10. Không sửa bundle đã xuất để vượt kiểm hash.
3. `scripts/annotation_import.py`: đọc tệp xuất JSON của Label Studio, ghi JSON Lines đúng định dạng hướng dẫn §8 vào `data/annotations/`. **Lưu ý offset (D-55):** khai báo đơn vị nguồn qua `--offset-unit codepoint|utf16`. Lượt UI Label Studio 1.23.2 đã kiểm xuất code point, nên dùng `--offset-unit codepoint`; nguồn UTF-16 cần chuyển sang code point (mặc định cũ là `utf16`). Luôn kiểm `raw_text[start:end]` khớp đoạn được chọn; không đoán đơn vị, không chuẩn hóa hay tự sửa offset khi lệch.
4. `data/eval_sets.py`: `load_eval_manifest`, `load_swap_manifest`, `sample_product_order()` (tính `product_index` cho tệp `products.<người>.jsonl` theo hướng dẫn §8; kiểm khớp manifest), `load_anchor_manifest` và `exclude_eval_rows` (loại cả dòng VietTrust-Anchor, DATA_SPEC §16.3), kèm test cho bộ lọc.

Seed của vòng hiệu chỉnh là 2026 (hướng dẫn gán nhãn §7). Các seed trộn hiện hành đã được ghi trong `configs/annotation.yaml` ở A02. Đọc cấu hình đó; không tự chọn lại seed khi gán nhãn.

**Kiểm tra:** test đổi offset với chuỗi có emoji (ví dụ "Pin 😍 trâu", nhãn ở "trâu"), chuỗi NFD, chuỗi có hai span.
**Xong khi:** xuất → gán thử 5 câu tự viết (có emoji, chuỗi NFD, hai span) trong Label Studio thật → nhập ra JSONL đúng hướng dẫn §8; test xanh.

**Câu lệnh cho AI:**

```text
Việc A02. Đọc docs/annotation/HUONG_DAN_GAN_NHAN.md §8 và §10, DATA_SPEC §14.3.
Viết scripts/annotation_export.py và scripts/annotation_import.py cho Label Studio (JSON import/export).
Export chỉ chứa: id mục, văn bản review (đọc từ dữ liệu gốc qua row_id), tên và danh mục sản phẩm.
Lượt match: trộn mục own và swap bằng numpy.random.default_rng(<seed trong configs/annotation.yaml>),
không đưa trường pairing vào tệp import.
Import: khai báo đơn vị nguồn tường minh; chỉ đổi UTF-16 khi nguồn dùng UTF-16, giữ code point khi nguồn dùng code point; kiểm raw_text[start:end] khớp,
ghi JSONL theo §8 (không chứa văn bản review). Viết tests/test_annotation_io.py với câu tự viết có emoji.
Thêm data/eval_sets.py: load_eval_manifest, load_swap_manifest (kiểm SHA-256 với DATA_SPEC §14.2/§14.6),
sample_product_order (thứ tự rút mẫu 40 sản phẩm đúng như scripts/insight_data_facts.py, kiểm khớp manifest;
dùng để ghi product_index), load_anchor_manifest, exclude_eval_rows (loại cả dòng VietTrust-Anchor);
test bằng manifest giả.
```

#### D14 · VietTrust-Extra v1, kho phát triển không nhãn · SV1 · MR — đã chạy 24–25/10/2026 (D-40 đến D-44)

Không thuộc kế hoạch gốc; nhóm yêu cầu làm giàu dữ liệu. **Kết quả:** Tiki 151 sản phẩm / 3.792 review, Thế Giới Di Động 394 / 5.768, Hoàng Hà 428 / 11.166 — tổng 20.726 review không nhãn (19.270 sau audit), mỗi nguồn một lô 100 ứng viên gán nhãn (nhãn trống); Shopee, Lazada, FPT Shop, CellphoneS không thu (lý do trong D-40, D-41). Chi tiết: [DATA_UPGRADE_VI §17](data/DATA_UPGRADE_VI.md#17-viettrust-extra-v1-nhiều-nguồn-24102026-d-41), [DATASET_CARDS](data/DATASET_CARDS.md) B3–B6.

**Quy trình cho một nguồn (D-45; mã thu thập đã lưu trữ ở tag `archive/pre-rollback-e13f25d`, lệnh dưới đây chỉ chạy trên bản checkout của tag đó):** viết hoặc sửa `configs/data/<nguồn>_extra_v1.yaml` → `python -X utf8 -I scripts/extra_pool.py collect CONFIG data main` (pilot `… pilot` nếu muốn thử trước; chạy lại thì tiếp tục từ checkpoint) → `audit`, `facts`, `finalize CONFIG data main <tag>`, `export-annotation CONFIG data main 100`. Code tự đọc robots.txt, giữ nhịp, dừng khi gặp 401/403, thử thách, màn đăng nhập, URL bị robots chặn; không đăng nhập, cookie, proxy, giải CAPTCHA hay giả chữ ký. Không cần commit hay ghi quyết định trước khi chạy: hash của config tự ghi vào bản ghi lượt chạy.

**Ràng buộc còn hiệu lực:** kho không bao giờ là Dev/Test/holdout; dùng để huấn luyện thì chờ D-39; review, checkpoint, bằng chứng quan sát ở `data/` (không commit).

### Tuần 5 (26–31/10) — G0: dữ liệu, fold, tiền xử lý, EDA

Đây là nhóm việc của lịch ban đầu. Sau rollback, D03, D04 và bắt đầu B01 thuộc Week 5 của Huy; D05, D06 và A03 thực hiện ở Week 6, D07 ở Week 7. Nhóm đã nghiệm thu G0 ngày 21/11/2026 (D-103).

#### D03 · Bộ nạp dữ liệu và nhóm sản phẩm · SV1 · TT

**Cập nhật 30/10/2026: hoàn thành kiểm local (D-58).** Bộ nạp zip/CSV, schema, nhóm sản phẩm và UIT đã qua test đơn vị và kiểm số tổng hợp trên dữ liệu thật. ViSpamReviews Dev/Test chỉ đọc không nhãn; UIT Test chỉ kiểm hash và số dòng. Không chấm mô hình. Xem `reproducibility/week5/README.md`.

**Trạng thái trước triển khai (26/10/2026):** chưa làm. Bản làm sớm ngày 24/10/2026 (D-35) đã lưu trữ ở tag `archive/pre-rollback-e13f25d`.

**Bản làm sớm đã lưu trữ (tham khảo, không tính là xong):** `data/vispam.py` (`load_benchmark` mặc định chỉ đọc Train, không trả cột `clean_*`), `data/groups.py`, `data/visd4sa.py`; `tests/test_data_real.py` (marker `data`) khớp DATA_SPEC §5.1, §6 (1.637 nhóm / 1.684 sản phẩm Train), §13.2.

1. `data/vispam.py`: đọc ba tệp `full_meta_data/preprocessed/{train,dev,test}.csv` **trực tiếp từ zip** (bỏ `__MACOSX/`, `.DS_Store`) **hoặc** từ thư mục chứa ba tệp đã giải nén (trường hợp Kaggle), `keep_default_na=False`; ánh xạ cột theo DATA_SPEC §3; `row_id = "{split}:{chỉ số dòng}"`; `product_key` = `link` bỏ query string và khoảng trắng; `platform` từ tên miền; kiểm hash DATA_SPEC §2 trước khi đọc (hash zip nếu đọc từ zip; luôn kiểm hash từng tệp CSV).
2. `data/groups.py`: `product_groups(train_df)` theo DATA_SPEC §6.
3. `data/visd4sa.py`: đọc JSON Lines, giữ nguyên chia tập, gom nhãn mức bình luận; đếm span có offset sai nhưng vẫn giữ nhãn của chúng (DATA_SPEC §13.4).
4. Tests với dữ liệu thật đánh dấu `@pytest.mark.data` (chạy local, bỏ qua trên CI): số dòng và số nhãn khớp DATA_SPEC §5.1; 1.637 nhóm cho 1.684 sản phẩm Train, nhóm lớn nhất 19 sản phẩm; UIT-ViSD4SA khớp bảng §13.2. Test đơn vị trên CI dùng DataFrame giả.
5. `load_benchmark` mặc định chỉ đọc Train, có tham số `with_labels=False` cho việc kiểm Dev/Test không nhãn (chỉ đếm và hash), và không trả các cột `clean_*` trừ khi dùng cho R1 (độ lệch đã ghi ở D-35; AGENTS quy tắc 3 và 10).

**Giao diện gate (D-58):** các loader kiểm Git mặc định trước khi mở nhãn held-out. Runner wheel/Kaggle có thể truyền `has_gate(tag)` sau khi đã xác minh bằng chứng freeze của cấu hình/run; không truyền một hàm luôn trả `True`. Thiếu Git và thiếu verifier thì chặn nhãn. Ngoại lệ Dev của R1 chỉ mở bằng `reproduction=True`; nó không mở Test.

**Kiểm tra:** `pytest -q -m data` (trên máy có `data/`), `pytest -q -m "not data and not java"` (CI).
**Xong khi:** mọi số khớp đặc tả.

**Câu lệnh cho AI:**

```text
Việc D03. Đọc DATA_SPEC §2, §3, §5.1, §6, §13 và AGENTS quy tắc 1–5.
Viết src/reviewtrust/data/vispam.py (load_benchmark, load_raw, verify_fingerprints, DataIntegrityError),
data/groups.py (product_groups: chép đúng thuật toán union-find và nhãn chuỗi của scripts/data_facts.py, trả pd.Series nhãn nhóm theo dòng),
data/visd4sa.py (load_visd4sa, AspectComment, Span).
Đọc CSV từ zip bằng zipfile, hoặc từ thư mục chứa ba CSV đã giải nén (Kaggle), bằng pandas.read_csv(..., keep_default_na=False);
luôn kiểm SHA-256 từng CSV theo DATA_SPEC §2; không dropna, không drop_duplicates.
load_benchmark mặc định chỉ đọc Train; with_labels=False cho kiểm Dev/Test không nhãn; không trả cột clean_* trừ khi dùng cho R1 (D-35).
Tests: unit test trên dữ liệu giả (CI) và tests/test_data_real.py đánh dấu @pytest.mark.data
kiểm đúng các số trong DATA_SPEC §5.1, §6 (1.637 nhóm/1.684 sản phẩm Train, max 19 sản phẩm/nhóm), §13.2.
Đăng ký marker "data" và "java" trong pyproject.toml.
```

#### D04 · Bốn fold manifest · SV1 · TT

**Cập nhật 30/10/2026: hoàn thành kiểm local (D-58).** Hai lần chạy CLI vào hai thư mục tạm đều trùng bốn hash và supports. Bốn manifest gốc và `folds.md` giữ nguyên byte. `save_manifest(..., directory=...)` chỉ ghi một lần ngoài nơi lưu đã đóng băng; CLI chỉ dùng thư mục tạm. `load_manifest` kiểm cả metadata và hash mapping.

**Trạng thái trước triển khai (26/10/2026):** chưa làm (mã). Bốn manifest đã được sinh một lần ngày 24/10/2026 và được giữ nguyên; hash nằm trong [`reproducibility/folds.md`](../reproducibility/folds.md).

**Bản làm sớm đã lưu trữ:** `data/manifests.py`, `scripts/make_folds.py`; số dòng mỗi lớp của fold nhóm khớp `group_fold_support` trong `DATA_FACTS.json`.

1. `data/manifests.py`: `make_fold_manifests` theo đúng bảng ML_SPEC §5.1 (`StratifiedKFold` và `StratifiedGroupKFold`, `shuffle=True`, `random_state=42`; nhóm = nhãn nhóm của `product_groups`; X, y theo đúng thứ tự dòng của tệp Train) với **scikit-learn 1.9.1** (phiên bản đã sinh `DATA_FACTS.json`); `inner_split` theo ML_SPEC §5.4.
2. `scripts/make_folds.py`: sinh 4 manifest vào **một thư mục tạm** (không phải `data/manifests/`), in hash; so với cột Assignments SHA-256 và số dòng mỗi lớp mỗi fold trong `reproducibility/folds.md`. Không ghi lại `reproducibility/folds.md`.
3. Test: không nhóm sản phẩm nào nằm ở hai fold của manifest nhóm; chạy hai lần ra cùng hash; số dòng mỗi lớp mỗi fold của `gcv3_product` và `gcv5_product` khớp **chính xác** `group_fold_support` trong `DATA_FACTS.json`. Lệch là dấu hiệu nhãn nhóm hoặc thứ tự dòng khác `scripts/data_facts.py`: sửa code, không sửa số.

**Xong khi:** bốn hash trùng `reproducibility/folds.md` (đóng băng ngày 24/10/2026); chạy hai lần ra cùng hash; không ghi đè bốn manifest hay `folds.md`. **Không bao giờ sinh lại fold** vào `data/manifests/`.

#### D05 · Tiền xử lý · SV2 · TT

**D-38 đã chốt 30/10/2026:** `project_light_v2` giải mã `html.unescape` đúng một lần cho review và mô tả, rồi các bước cũ. D05 đã triển khai ngày 06/11/2026. Giữ văn bản thô và nhóm sản phẩm đã đóng băng; ghi phiên bản v2 trong cache/run/bundle, không dùng lại cache v1 dưới tên v2. Bản đồ offset của mệnh đề tính cả bước giải mã entity.

**Trạng thái (07/11/2026):** D05 đã merge qua PR #89 tại `51359d9`, CI merge xanh. [Hồ sơ D05](../reproducibility/d05/README.md) giữ bằng chứng local trước merge. Huy đã tái lập cache đúng hash; D-73 xử lý đường dẫn tài nguyên Java trên Windows. Cách dùng nằm trong [hướng dẫn tiền xử lý](PREPROCESSING_VI.md). Bản làm sớm v1 vẫn ở tag `archive/pre-rollback-e13f25d`. `text/informal.py` và bước bỏ dấu không thuộc D05; chúng phục vụ việc đếm độ phủ và N18 (D-37, ML_SPEC §11).

1. `text/normalize.py` (`project_light_v2`: giải mã entity rồi bước 1–3, `tone_normalize`, `has_letter`), `text/segment.py`, `text/units.py`, `text/windows.py`, `text/copy_signal.py`, `text/clauses.py` theo bảng 4.2.
2. `Segmenter`: tải jar và mô hình VnCoreNLP từ commit cố định, kiểm SHA-256, chỉ nạp `wseg`, đường dẫn tuyệt đối, khóa luồng; ghi phiên bản và hash vào `configs/text/segmenter.yaml`.
3. `pack_windows` và `select_window_indices` đúng ML_SPEC §6.2 (ví dụ `J=6, K=3` → `[0, 3, 5]`; `K=1` → `[0]`).
4. `clauses_v1` đúng ML_SPEC §16.4, giữ bản đồ offset về văn bản gốc.
5. `scripts/presegment.py` và `CachedSegmenter` trong `text/segment.py`: tách từ **một lần trên máy** (có Java) cho văn bản PhoBERT cần (review và mô tả ViSpamReviews, bình luận UIT-ViSD4SA), ghi `data/interim/segmented_v2.parquet` (khóa `row_id`, văn bản đã tách; không bao giờ commit) kèm SHA-256 và phiên bản segmenter vào `configs/text/segmenter.yaml`. Bây giờ chỉ làm ViSpamReviews Train và UIT-ViSD4SA Train/Dev; Dev/Test, VietTrust-Live và các phép biến đổi độ bền trên Test làm ngay trước E02 (mục 6.3). `CachedSegmenter` báo lỗi khi thiếu khóa, không tự tách. Test: kết quả của `CachedSegmenter` trùng `Segmenter` trên câu tự viết.

**Kiểm tra:** các ca trong SYSTEM_SPEC §8 dòng "Unit — text"; `project_light_v2` giải mã entity đúng một lần, giữ emoji và chuỗi ZWJ; chuỗi NFD thành NFC; ký tự điều khiển bị bỏ; mệnh đề tách trước "nhưng", "tuy nhiên", "mà", "song". Kiểm offset sau entity, NFD và khoảng trắng cùng xuất hiện; nhãn gốc không bị sửa.
**Xong khi:** test xanh; `pytest -m java` xanh trên máy có Java; tài nguyên đúng hash và cache v2 của ba split được phép đã kiểm. Kết quả local không thay CI, merge hoặc gate của nhóm.

**Câu lệnh cho AI:**

```text
Việc D05. Đọc DATA_SPEC §9.1, ML_SPEC §4.3, §6.0, §6.2, §16.4, SYSTEM_SPEC §8 (Unit — text), §9.1.
Viết các module trong src/reviewtrust/text/ theo bảng 4.2 của docs/IMPLEMENTATION_PLAN.md.
Segmenter bọc py_vncorenlp 0.1.4: chỉ annotators=["wseg"], đường dẫn tuyệt đối, threading.Lock,
khôi phục thư mục làm việc sau khi khởi tạo (constructor của py_vncorenlp gọi os.chdir).
select_window_indices dùng công thức q_t = floor(t*(J-1)/(K-1) + 0.5), có trường hợp J<=K và K=1.
copy_containment: tỉ lệ 5-gram ký tự (chữ thường, gộp khoảng trắng) của review có trong mô tả; 0 nếu review < 5 ký tự.
clauses_v1 trả cả offset trên văn bản chuẩn hóa và offset trên văn bản gốc.
Viết test đủ các ca liệt kê; test Segmenter thật đánh dấu @pytest.mark.java.
```

#### D06 · EDA chỉ trên Train · SV1 · TT

**Trạng thái (07/11/2026):** có `data/eda.py`, `scripts/eda_train.py`, notebook sạch output và tám hình tổng hợp mới. Bằng chứng ở `reproducibility/week6/`. Script và 9 hình ngày 24/10/2026 vẫn là hồ sơ đã lưu trữ.

**Bản làm sớm đã lưu trữ (không tính là xong):** `scripts/eda_train.py` đã sinh 9 hình và `eda_summary.json` (trước ở `docs/figures/`, nay chỉ còn trong tag; chỉ Train của hai corpus, không có văn bản review; lệnh ở [DATA_UPGRADE_VI §15](data/DATA_UPGRADE_VI.md#15-tái-lập-từ-môi-trường-sạch-đã-chạy-trên-máy-sv1-windows-python-3119)).

1. Notebook `notebooks/eda_train.ipynb` chỉ gọi hàm trong `src/`; vẽ đủ các hình DATA_SPEC §8 và phân bố khía cạnh UIT-ViSD4SA Train; lưu hình (PNG, không có văn bản review) vào `docs/figures/`.
2. Mọi bảng ví dụ đi qua `exclude_eval_rows`; che số điện thoại, URL, tên shop; ví dụ theo lớp được diễn đạt lại thay vì chép.
3. Xóa output notebook trước khi commit.
4. Chọn hình cho báo cáo tiến độ 1 (tuần 6).

**Xong khi:** hình đủ và đã duyệt; không có văn bản thô trong Git.

#### D07 · Tỉ lệ đủ điều kiện ngữ cảnh · SV1 · MT

**Đã đo local 13/11:** `data/context_audit.py::run_context_audit` và
`scripts/audit_context.py` cho kết quả tổng hợp ở
[context_audit.json](../reproducibility/week7/context_audit.json).
Cả ba backbone đạt E(x)=100%; chưa cần M4_E. Xem [LOCAL_GPU_VI.md](LOCAL_GPU_VI.md).

Tính `E(x)` (DATA_SPEC §10) cho cả ba xương sống trên Train; ghi số vào `decisions.md`. Nếu dưới 100% cho xương sống nào được chọn sau này: thêm `M4_E` (ML_SPEC §6.4). Cùng lúc, tính **phân bố `token_coverage` của mô tả theo từng xương sống** (ML_SPEC §6.2) và ghi tổng hợp vào `reproducibility/`.

#### A03 · Vòng hiệu chỉnh gán nhãn · SV1 + SV2 · TT

**Kết quả 07/11/2026:** export của Huy đã nhập đủ 50 câu, đúng bundle và offset codepoint. [Agreement](../reproducibility/agreement.md) ghi F1 với nhãn UIT: SV1 0,883721; SV2 0,827815. Không cần vòng hai; Huy xác nhận hai người đã thảo luận khác biệt. A03 hoàn tất; các bước dưới giữ quy trình đã đăng ký.

1. Rút 50 bình luận UIT-ViSD4SA **Train** bằng seed 2026 (hướng dẫn gán nhãn §7). Khi làm A02, nhóm ghi cách rút cụ thể vào `configs/annotation.yaml`; bản làm sớm của tệp này đã lưu trữ ở tag `archive/pre-rollback-e13f25d`. Sau đó xuất bằng công cụ A02 cho tập `calib` (`--task aspect --subset calib`).
2. Hai người gán độc lập; `scripts/agreement.py` tính pair F1 của mỗi người so với nhãn gốc và κ giữa hai người.
3. Pair F1 dưới 0,7 → thảo luận, làm thêm một vòng (DATA_SPEC §14.3 bước 3).
4. `scripts/agreement.py calib data` ghi `reproducibility/agreement/calib.json`; tóm tắt vào `reproducibility/agreement.md`. Con số này là **mốc tham chiếu của người gán** cho RQ4, không phải cận trên của F1 mô hình (D-36).

#### B01 · Module đo lường · SV1 · TT (bắt đầu tuần 5, xong tuần 6)

**Cập nhật 07/11/2026:** B01 đã bổ sung calibration, bootstrap, Holm, Wilson và evidence hit, có regression tổng hợp. Các bước bên dưới là tiêu chí đã triển khai; kiểm hiện hành ghi ở `reproducibility/week6/`. Snapshot bắt đầu B01 của Week 5 vẫn giữ nguyên.

1. `evaluation/metrics.py`, `evaluation/calibration.py`, `evaluation/bootstrap.py`, `evaluation/stats.py` theo bảng 4.2.
2. Test bắt buộc: macro-F1 bằng trung bình F1 bốn lớp và **khác** trung bình điều hòa của macro-P/macro-R trên một ví dụ dựng sẵn (ML_SPEC §1.3); ECE15 đúng biên bin (bin cuối đóng); `fit_temperature` trả `applied=false` khi tối ưu chạm biên hoặc NLL tăng; bootstrap cùng seed cho cùng kết quả; Holm đúng trên ví dụ sách giáo khoa; Wilson đúng với k=0 và k=n.

**Câu lệnh cho AI:**

```text
Việc B01. Đọc ML_SPEC §1, §8, §12.1, §16.5.
Viết src/reviewtrust/evaluation/{metrics,calibration,bootstrap,stats}.py theo bảng 4.2 của docs/IMPLEMENTATION_PLAN.md.
macro_f1 = sklearn f1_score(labels=[0,1,2,3], average="macro", zero_division=0).
fit_temperature: tối ưu t trong [log 0.05, log 20] bằng scipy.optimize.minimize_scalar(method="bounded", xatol<=1e-6),
NLL tính bằng log-sum-exp; hợp lệ khi hội tụ, t cách biên > 1e-4 và NLL(T) <= NLL(1); không hợp lệ -> T=1, applied=False.
paired_cluster_bootstrap: lấy mẫu lại cụm (sản phẩm) có hoàn lại, 2000 lần, seed 2026, khoảng phân vị 95%;
đánh dấu replicate thiếu lớp; < 1900 replicate hợp lệ -> "not_estimable".
Viết test cho mọi ca trong mục B01 của kế hoạch. scipy đã có trong phụ thuộc lõi (D02).
```

### Tuần 6 (02–07/11) — G1: baseline, web đầu tiên, Kaggle chạy được · báo cáo tiến độ 1

#### B02 · Mô hình cổ điển trên `cv5_row` và `gcv5_product` · SV1 · TT

1. `features/tfidf.py`, `features/handcrafted.py`, `models/classical.py` theo ML_SPEC §4 (lưới `C ∈ {0.5, 1, 2}`; M3 có công thức cố định, không có `C`).
2. `training/cv.py` cho mô hình cổ điển: mọi vectorizer và scaler fit **trong** phần fit của fold; lưu xác suất OOF (M2 không có xác suất, chỉ nhãn — ML_SPEC §1.2).
3. `training/selection.py::choose_C`: chọn trên `cv5_row` theo macro-F1 của OOF gộp; hòa thì lấy `C` nhỏ hơn. Mô hình cổ điển tốt nhất: cao nhất trong M1, M2, M1w, M2w, M3; hòa theo thứ tự M1, M1w, M2, M2w, M3 (ML_SPEC §7.3 bước 1). Chạy `C` đã chọn trên `gcv5_product`.
4. Ghi `reproducibility/metrics/classical_cv.json`: mỗi mô hình × manifest có macro-F1 OOF gộp, mean ± SD theo fold, F1 từng lớp; bản ghi run vào `runs.json`.

**Kiểm tra:** test "vectorizer không thấy dòng chấm điểm" (fit trên phần fit rồi kiểm từ vựng không chứa token chỉ có ở phần chấm); test `choose_C` với số giả có hòa.
**Xong khi:** có bảng pooled-OOF và theo fold.

**Câu lệnh cho AI:**

```text
Việc B02. Đọc ML_SPEC §1, §3, §4.1–§4.2, §5.1, §5.3, §7.3 bước 1.
Viết features/tfidf.py (ColumnTransformer: nhánh từ trên cột văn bản đã tách, nhánh char_wb trên văn bản bước 3,
rồi Normalizer L2), features/handcrafted.py (12 đặc trưng đúng thứ tự §4.2), models/classical.py (make_classical cho
M0, M1, M1w, M2, M2w, M3, M1c), training/cv.py::run_classical_cv(model_id, C, manifest_name, df) trả CVResult (OOF và metric),
training/selection.py::choose_C và best_classical đúng quy tắc hòa của §7.3.
M0 = DummyClassifier(strategy="prior"): dự đoán NO-SPAM, xác suất là tần suất lớp của phần fit.
Không tính xác suất cho M2 (LinearSVC); không softmax margin.
Test: fold-local fitting, quy tắc hòa, đúng 12 cột đặc trưng trên câu tự viết.
```

#### B03 · Mô hình cổ điển tốt nhất và M1c trên manifest 3 fold · SV1 · TT

Chạy mô hình cổ điển tốt nhất và M1c (với `C` đã chọn cho M1 — đặc tả không nêu `C` riêng cho M1c, ghi giả định này vào `decisions.md`) trên `cv3_row` và `gcv3_product`; lưu OOF để so cặp với M4/M5. M1c thuộc mức Tối thiểu (đối chứng rẻ cho RQ1).

#### B04 · API đầu tiên với M1 · SV2 · TT

**Cập nhật 14/11/2026 (D-90):** API local mặc định dùng C_none đã bàn giao, `model_id=M1_experimental`. Giữ M1 gốc để đối chiếu. Cấu hình, thứ tự tiền xử lý, hash, kiểm parity và lệnh khởi động nằm trong [hồ sơ B04](../reproducibility/b04/README.md). Không thay giao thức chọn baseline hoặc gate khoa học.

**Rà bàn giao Goal 3 ngày 14/11:** sửa log gán nhầm lỗi đầu vào 422 thành lỗi suy luận 500; 420 test qua, smoke C_none/Java và uvicorn thật qua. B04 hoàn thành phạm vi backend local, cho phép chuyển B05. Hồ sơ B04 ghi giới hạn, người phụ trách và PR #94 đã merge với kiểm PR xanh; các gate còn chờ.

**Hoàn thành kiểm local 10/11/2026 (D-88):** code và test API đã triển khai. Smoke với bundle M1 thật và Java thật đạt readiness, năm endpoint trả 200 và parity trực tiếp/API có sai số tuyệt đối lớn nhất 0. [Hồ sơ B04](../reproducibility/b04/README.md) ghi hash và giới hạn. Chưa có CI/merge, frontend hoặc Cloud Run.

**Rà lại theo D-89:** đã bổ sung quản lý worker khi hủy request hoặc timeout, thu hồi lỗi nền, dọn sau warm-up lỗi và test server uvicorn thật. Lệnh local dùng YAML logging, tắt access log và proxy headers; xem [hướng dẫn chạy Web App trong WEB_DEPLOYMENT_VI](WEB_DEPLOYMENT_VI.md#22-khởi-chạy-thủ-công-bằng-powershell). Graceful shutdown chờ worker native kết thúc; host hoặc người vận hành phải dừng tiến trình nếu JVM treo vĩnh viễn.

1. `serving/schemas.py`: mô hình Pydantic v2 `extra="forbid"`, kiểu chặt, giới hạn độ dài theo **code point** (SYSTEM_SPEC §3.1).
2. `serving/app.py`: `create_app(bundle_dir=None)` (ưu tiên argument, rồi `VIETTRUST_BUNDLE`, rồi cấu hình mặc định D-90); kiểm kích thước thân yêu cầu **trước khi** parse; từ chối khóa JSON trùng (dùng `object_pairs_hook`), thân không phải UTF-8; định dạng lỗi SYSTEM_SPEC §3.7 (thông điệp tiếng Việt, không lặp lại văn bản người dùng).
3. `aggregation/decision.py`: `decision_state` và `check_probability_invariants` theo PROJECT_SPEC §6.1 và SYSTEM_SPEC §4; test đủ sáu fixture của bảng SYSTEM_SPEC §4.
4. `serving/bundle.py` bản tạm: nạp M1 từ `.npy` + `vocabulary.json` (`allow_pickle=False`), kiểm SHA-256 theo `manifest.json`.
5. Endpoint `/api/v1/analyze`, `/api/v1/model`, `/healthz`, `/readyz` (`readyz` = 200 chỉ sau khi kiểm hash và chạy thử một câu tổng hợp). Giới hạn tốc độ và header bảo mật SYSTEM_SPEC §6. Log không chứa văn bản.

**Kiểm tra:** test API cho 422 (`UNKNOWN_FIELD`, `INVALID_TYPE`, `EMPTY_REVIEW`, `TEXT_TOO_LONG`), 413, 415, 429, 503; test bắt log để chắc chắn không có văn bản review.
**Xong khi:** test API xanh.

**Câu lệnh cho AI:**

```text
Việc B04. Đọc SYSTEM_SPEC §2, §3.1, §3.3, §3.5, §3.7, §4 (bảng fixture xác suất), §6, §8 (API, Unit — decision),
PROJECT_SPEC §6.1.
Viết serving/{schemas,app,errors,bundle,inference,ratelimit}.py và aggregation/decision.py theo bảng 4.2.
Mô hình tạm là M1 (xác suất 4 lớp) nạp từ bundle thư mục, kiểm SHA-256 từng tệp với manifest.json.
Kiểm kích thước body trước khi parse; json.loads với object_pairs_hook từ chối khóa trùng; độ dài theo code point.
Phản hồi /analyze theo SYSTEM_SPEC §3.1 và ngoại lệ D-90: model_id lấy từ card đã kiểm (M1 hoặc M1_experimental), inference_mode="review_only".
Test bằng FastAPI TestClient và một bundle giả nhỏ tạo trong test. Không log văn bản yêu cầu.
```

#### B05 · Trang Kiểm tra một review và Giới thiệu · SV2 · TT

**14/11/2026, D-92:** đã có hai trang và test logic/DOM, tích hợp model C_none thật. Minh đã xác nhận tự kiểm web local thấy ổn và cho tiếp tục B11. Đây là nghiệm thu local của người dùng, không phải kết quả browser tự động; thiết bị/browser cụ thể chưa ghi. Lệnh local và routing tạm `/` → `/review.html` ở [hướng dẫn web](WEB_DEPLOYMENT_VI.md).

`web/review.html`, `web/about.html`, `web/css/`, `web/js/` theo SYSTEM_SPEC §5.1–§5.3: thẻ kết quả, bốn xác suất dạng thanh ngang có số phần trăm, `MIXED_EVIDENCE` màu hổ phách, câu miễn trừ, trạng thái tải/lỗi/giới hạn tốc độ/chưa sẵn sàng bằng tiếng Việt, hiển thị văn bản bằng `textContent`, dùng được ở bề rộng 360 px. Không dùng CDN; không có bước build.

#### B11 · Triển khai thử sớm lên Azure · SV2 · TT

**D-93, hiện hành:** Minh chọn Azure thay Google Cloud sau khi xác nhận đăng ký Azure for Students với 100 USD. Đã xác minh subscription Enabled, spending limit On, policy vùng và quota; deploy Malaysia West, HTTP/model thật qua. Cảnh báo 10 USD/tháng đã ghi. Startup từ 0 replica đo 4,462811 giây; phạm vi B05/B11 đã có bằng chứng, bàn giao Git và gate giữ riêng theo hồ sơ thử.

**Snapshot 14/11/2026, D-92:** đã cài Docker Desktop/Google Cloud CLI, build và smoke container Linux với model thật. Đã sửa `JAVA_HOME` cho JRE 17 và bổ sung pin phụ thuộc gián tiếp từ lock gốc. Chưa deploy vì Minh chọn đăng nhập cloud sau; đích và ngân sách chưa được chọn. Dùng [runbook B11](WEB_DEPLOYMENT_VI.md) và [release smoke](../reproducibility/release.md) cho lệnh/bằng chứng hiện hành. Giữ nguyên artifact nguồn.

1. `Dockerfile` tạm: `python:3.11-slim-bookworm` ghim theo digest, `openjdk-17-jre-headless` (SYSTEM_SPEC §9.1), VnCoreNLP tải theo commit cố định và kiểm hash, cài package, chép bundle M1 vào ảnh, chạy non-root, cổng `$PORT`.
2. Theo D-93, deploy cùng image lên Azure Container Apps theo [runbook B11](WEB_DEPLOYMENT_VI.md). Kiểm subscription/quota trước; dùng 2 vCPU, 4 GiB, min 0/max 2 replica, ingress HTTPS công khai và readiness. Ngưỡng HTTP scaling không phải giới hạn concurrency; kiểm giới hạn ingress theo runbook. Giữ spending limit và đặt cảnh báo ngân sách.
3. Ghi URL, digest ảnh, thời gian khởi động lạnh đo được vào `reproducibility/release.md` (mục "smoke").

**Xong khi:** URL công khai trả lời `/readyz` = 200 và trang Kiểm tra một review chạy. Các lỗi về Java, bộ nhớ, thanh toán phải lộ ra **bây giờ**, không phải tuần 12.

#### B07 · IB và I0 (từ điển khía cạnh) · SV2 · TT

**Goal 1 hoàn thành local theo D-70.** [Danh mục file](../reproducibility/insight/README.md) dẫn code, cấu hình và kết quả B07/B08. Review ledger cùng Dev validation đủ điều kiện B07; không có vòng xác nhận riêng.

**Kết quả local 09/11/2026:** IB/I0 có code và test; 1.136 ứng viên có đủ quyết định giữ/bỏ (557/579); lexicon_v3 có hash, I0 Dev micro-F1 0,601036. [Hồ sơ Goal 1](../reproducibility/insight/README.md) ghi bằng chứng. A03 và các gate nhóm giữ phạm vi riêng.

1. `insight/lexicon.py::mine_lexicon` theo đúng quy tắc ML_SPEC §16.3 (từ/cụm hai từ xuất hiện trong span của khía cạnh ít nhất 20 lần, độ chính xác trong span ≥ 0,6; từ cảm xúc khai thác tương tự), chạy trên văn bản **đã tách từ** của UIT-ViSD4SA Train.
2. Rà từng mục và ghi quyết định giữ/bỏ cùng lý do (bỏ tên riêng, con số, tên cửa hàng, và bỏ các từ phủ định đơn lẻ khỏi danh sách từ cảm xúc, nhưng giữ bigram có chứa phủ định như `không ổn`), lưu `configs/insight/lexicon_v1.yaml` kèm hash; mỗi lần sửa tăng phiên bản. **Chỉ sửa theo UIT-ViSD4SA Train/Dev**, không bao giờ theo VietTrust-Eval.
3. `apply_i0`: quy tắc theo mệnh đề trên văn bản đã tách từ, đúng ML_SPEC §16.3 (D-49). Mỗi cụm cảm xúc (từ hoặc bigram) có giá trị +1/−1/0. Khớp từ trái sang phải; tại mỗi token, bigram được ưu tiên hơn từ đơn, và mỗi token thuộc tối đa một cụm (hai bigram chung token thì bigram bên trái thắng). Cửa sổ phủ định của một cụm là tối đa ba token ngay trước token đầu của cụm, trong cùng mệnh đề: chỉ đếm token có chữ cái hoặc chữ số, và dừng tại token cuối của cụm đã khớp đứng trước gần nhất. Phủ định nằm trong một cụm thuộc về cụm đó, không nằm trong cửa sổ nào. Số phủ định lẻ thì đổi dấu, chẵn thì giữ. Phủ định: `không, chẳng, chả, chưa, ko, hông`, và `k` chỉ khi đứng riêng và không đi sau chữ số; so khớp nguyên token (NFC, chữ thường); token đầu của `không những`, `chẳng những`, `không chỉ` không phải phủ định. Tổng bằng 0 → trung tính. Unit test dùng hai bảng ví dụ của ML_SPEC §16.3.
4. IB: luôn dự đoán `GENERAL#POSITIVE`, bằng chứng là cả review.
5. Đo pair micro-F1 trên UIT-ViSD4SA Dev; ghi `reproducibility/metrics/insight_dev.json`.

#### B08 · I1 · SV2 · TT

**Kết quả local 09/11/2026:** đã fit ba C trên UIT Train, chọn cùng lúc C/τ trên Dev; cấu hình thắng C=2, τ=0,3, pair micro-F1 0,711554. Có bảng pair/aspect F1 và support trong `reproducibility/metrics/insight_dev.json`. Chưa có Test, serving bundle, CI hoặc merge. Trường hợp chỉ τ=0,3/0,4 hòa còn thiếu thứ tự trong spec; code dừng nếu gặp trường hợp đó (D-67). Lượt hiện hành không gặp hòa.

`insight/i1.py`: TF-IDF như M1, 30 Logistic Regression one-vs-rest (`liblinear`), `C ∈ {0.5, 1, 2}` dùng chung; `C` và ngưỡng chung `τ ∈ {0.3, 0.4, 0.5}` được chọn **cùng lúc** trên UIT Dev theo pair micro-F1 (hòa → `C` nhỏ hơn, rồi `τ = 0,5`) (ML_SPEC §16.3). Ghi bảng pair/aspect F1 trên Dev.

#### N01 · Code mô hình neural và notebook Kaggle · SV1 · TT

**Bằng chứng 07/11/2026:** notebook Huy xuất ghi M4/PhoBERT chạy xong `cv3_row` fold 0 trên CUDA/Tesla T4. Đã đạt điều kiện chạy thử N01. [Hồ sơ Week 6](../reproducibility/week6/README.md#n01--bằng-chứng-kaggle-do-huy-xuất) ghi kết quả và giới hạn kiểm. N02 đã có năm số đo và ngân sách D-75; gate nhóm còn chờ.

1. `models/backbones.py`: ba `BackboneSpec`; **đọc** `revision` từ `configs/backbones.yaml` đã ghi ở D02 (không lấy lại từ Hugging Face, vì có thể ra commit mới hơn) và luôn truyền `revision=` khi nạp; PhoBERT dùng `use_fast=False`; ViSoBERT cần `sentencepiece`; BamiBERT dùng phiên bản `transformers` đã ghim ở D02.
2. `models/neural.py`: `M4Model` (masked mean pooling trên token không đặc biệt → `Linear(768,256)` → LayerNorm → GELU → Dropout(0.2) → `Linear(256,4)`), `M5Model` (ML_SPEC §6.3, `z ∈ R^1057`), `InsightModel` (Dropout(0.1) → `Linear(768,30)`).
3. `models/losses.py`: L0–L2 (L3, L4 chỉ khi làm mức Mở rộng); logit adjustment cộng `τ·log π` khi huấn luyện, dự đoán bằng logit chưa cộng.
4. `training/neural.py::train_fold`: AdamW, lịch tuyến tính với 10% warmup, clip 1.0, batch hiệu dụng 16, tối đa 10 epoch, mixed precision fp16 trên GPU (T4/P100 không có bf16), early stopping patience 2 trên NLL không trọng số của phần dừng, khôi phục epoch tốt nhất, dynamic padding, seed cho dataloader; checkpoint mỗi epoch và chạy tiếp được (ML_SPEC §7.1).
5. Cắt độ dài theo **đơn vị từ** (ML_SPEC §6.1): giữ tiền tố dài nhất các đơn vị từ vừa 254 token; ghi tỉ lệ bị cắt.
6. Notebook `notebooks/kaggle_reviewguard_cv.ipynb` đúng bốn khối của mục 4.4.

**Kiểm tra:** test với Transformer nhỏ ngẫu nhiên (mục 4.3): đầu ra đúng kích thước, mask loại token đệm, logit adjustment không đổi logit lúc dự đoán, chạy tiếp từ checkpoint cho cùng kết quả với chạy liền.
**Xong khi:** chạy thử 1 fold M4 với PhoBERT-base thành công trên Kaggle.

**Câu lệnh cho AI:**

```text
Việc N01. Đọc ML_SPEC §5.4, §6.0–§6.4, §7.1–§7.2, §15, §16.3 và AGENTS quy tắc 17–18.
Viết models/{backbones,neural,losses}.py và training/{neural,registry}.py theo bảng 4.2.
Mọi chỗ cần tokenizer đi qua TokenizerAdapter (encode theo danh sách đơn vị từ, trả input_ids và
word_ids) để test dùng tokenizer giả và Transformer nhỏ ngẫu nhiên tạo từ RobertaConfig, không tải mạng.
train_fold lưu checkpoint mỗi epoch (model, optimizer, scheduler, scaler, RNG states, epoch, best NLL) và tự chạy tiếp.
Early stopping trên NLL không trọng số của logit chưa điều chỉnh trên phần stop, patience 2.
Ghi RunRecord đủ trường §15, gồm thời gian GPU. Không in văn bản.
Test: kích thước, masked mean, logit adjustment, resume cho kết quả giống chạy liền (cùng seed, CPU).
```

#### N02 · Đo thời gian và lập ngân sách GPU · SV1 · TT

**Hoàn tất theo bằng chứng 07/11/2026:** `viettrust-week6-huy.ipynb` ghi đủ năm epoch timing trên CUDA/Tesla T4, không có exception. [D-75](../reproducibility/decisions.md#d-75--n02-measured-cuda-timing-and-target-budget) ghi bảng dự toán, hạn mức do Huy báo và quyết định giữ Target 97 fit. Chưa chọn backbone hoặc đóng G1. Quy trình dưới dùng để tái lập hoặc cập nhật ngân sách.

D-86 đã đo lại đủ năm job trên RTX 3070 Laptop ngày 13/11/2026. [Hồ sơ local](LOCAL_GPU_VI.md#5-n02-trên-corpus-và-dự-toán-n03--d-86) có dự toán N03. Ngày 21/11, Huy xác nhận giờ máy và N03 chạy xong (D-101); ngân sách toàn bộ Target trên laptop chưa lập lại.

Trên GPU sẽ chạy (Kaggle hoặc local), đo một fold-epoch của M4 với **mỗi** xương sống, một fold-epoch M5 (dùng một cache cửa sổ mô tả **tạm** mã hóa bằng PhoBERT-base chỉ để đo giờ, vì `B*` chưa có) và một epoch I2. Điền bảng sau vào `decisions.md`:

| Khối (ML_SPEC §7.5, §16.7) | Số lần huấn luyện | Epoch trung bình (ước) | Giờ / epoch | Tổng giờ |
|---|---:|---:|---:|---:|
| Vòng chọn xương sống | 27 | | | |
| M4 seed 13, 2026 | 6 | | | |
| Loss study | 6 | | | |
| M4 `gcv3_product` | 9 | | | |
| M5 learning rate | 9 | | | |
| M5 seed 13, 2026 | 6 | | | |
| M5 `gcv3_product` | 9 | | | |
| Đối chứng mô tả xáo | 6 | | | |
| Huấn luyện lại M4, M5 | 6 | | | |
| Huấn luyện lại hai xương sống còn lại | 2 | | | |
| I2 | 11 | | | |

Tổng phải nằm trong ngân sách GPU đã xác nhận cho 6 tuần (tuần 6–11): quota của hai tài khoản nếu dùng Kaggle, hoặc thời gian máy local khả dụng. Đo trên phần cứng thực tế theo ML_SPEC §7.5 và §16.7. Nếu thiếu: cắt theo đúng thứ tự đã đăng ký, ghi lại. Không bao giờ cắt: M5 cùng lưới learning rate của nó, M4 và M5 trên `gcv3_product` với ba seed, seed 13/2026 của M4, đối chứng mô tả xáo (ML_SPEC §7.5).

#### A04 · Gán nhãn tập dev VietTrust-Eval · SV1 + SV2 · TT (tuần 6–7)

**Đối chiếu 14/11:** đã nhận và kiểm hai lượt SV1/SV2, tính [agreement dev](../reproducibility/agreement/dev_20261114.json) trước thống nhất. Sau đó Huy xác nhận hai người thống nhất dùng bộ SV1. Đã lưu riêng và kiểm bộ adjudicated; A04 hoàn tất theo [D-95 và hồ sơ](../reproducibility/agreement/dev_adjudication_20261114.json).

84 review (lượt khía cạnh), loại sản phẩm của 10 sản phẩm, 168 mục khớp sản phẩm (84 tự nhiên + 84 ghép chéo, trộn lẫn). Hai người làm độc lập, **không xem nhãn spam, dự đoán hay nhãn của nhau**; tính κ theo DATA_SPEC §14.3 bước 5 và lưu bằng chứng trong `reproducibility/agreement.md`; thống nhất từng chỗ khác nhau; lưu `dev.adjudicated.jsonl`. CLI `scripts/agreement.py` hiện chỉ hỗ trợ calib. Ước tính khoảng 1,5 giờ mỗi người cho hai lượt.

#### B06 · Báo cáo tiến độ 1 (hạn trong tuần 6) · SV1 + SV2 · TT

Nội dung theo [DELIVERABLES §3](DELIVERABLES.md#3-báo-cáo-tiến-độ). Mọi số lấy từ `reproducibility/`; ghi rõ những gì chưa có thay vì ước lượng.

### Trước G2a — chọn xương sống, ReviewInsight, các quy tắc

#### N03 · Vòng chọn xương sống · SV1 · TT

**Hoàn tất 21/11/2026 (D-101):** B\* = PhoBERT-base, rate 2e-5, `SD_L0` = 0,011028; số tổng hợp ở `reproducibility/metrics/backbone_screen.json`. `training/screen.py` cung cấp
`choose_learning_rate`, `choose_backbone`, `screen_plan` và `run_screen`.
CLI là `scripts/run_backbone_screen.py`; notebook là `notebooks/kaggle_backbone_screen.ipynb`.
[LOCAL_GPU_VI.md](LOCAL_GPU_VI.md) giữ hướng dẫn môi trường CUDA local, Kaggle và kết quả N03.
G1 và ngân sách GPU trên máy sẽ chạy phải đủ trước fit. `SD_L0` dùng SD mẫu (`ddof=1`, D-84).

1. Chạy M4-P, M4-V, M4-B × learning rate `{1e-5, 2e-5, 3e-5}` × 3 fold `cv3_row`, seed 42, loss L0 (27 lần). Áp dụng quy tắc mở rộng biên của ML_SPEC §7.1 nếu rate tốt nhất nằm ở biên.
2. `choose_learning_rate` và `choose_backbone` (ML_SPEC §7.3 bước 2): PhoBERT-base là mặc định; ứng viên khác chỉ thay khi hơn **trên 0,005** macro-F1 OOF gộp; nếu cả hai đạt, lấy cao hơn, hòa trong 0,005 thì ViSoBERT. Learning rate của mỗi xương sống: cao nhất, hòa thì rate nhỏ hơn.
3. Chạy M4 trên `B*` với seed 13 và 2026 (L0, rate đã chọn), tính `SD_L0`.
4. Ghi `B*`, rate, bảng ba xương sống (OOF gộp, F1 từng lớp) vào `decisions.md` và `reproducibility/metrics/backbone_screen.json`.

**Kiểm tra:** test `choose_backbone` trên số giả: PhoBERT 0,700 / ViSoBERT 0,704 → PhoBERT; 0,700 / 0,706 → ViSoBERT; ViSoBERT 0,710 / BamiBERT 0,712 (cả hai hơn PhoBERT trên 0,005) → ViSoBERT (hòa trong 0,005); 0,710 / 0,716 → BamiBERT.
**Xong khi:** `B*` đã ghi; từ đây mọi run M4/M5 dùng `B*`.

#### N13 · I2: chọn xương sống trên UIT-ViSD4SA Dev · SV2 · MT

`insight/i2.py`: ba xương sống × `{2e-5, 3e-5, 5e-5}`, seed 42, BCE trung bình 30 nhãn, early stopping trên BCE của Dev (patience 2); chọn **đồng thời** xương sống, learning rate và ngưỡng `τ ∈ {0.3, 0.4, 0.5}` có pair micro-F1 Dev cao nhất (hòa trong 0,002 → thứ tự PhoBERT, ViSoBERT, BamiBERT, rồi rate nhỏ hơn, rồi `τ = 0,5`; ML_SPEC §16.3); chạy thêm seed 13 và 2026 với cấu hình đã chọn. Trọng số lưu riêng tư.

#### N14 · Mệnh đề bằng chứng và evidence hit · SV2 · TT

`insight/evidence.py` chọn mệnh đề cho từng cặp dự đoán theo ML_SPEC §16.4
và [D-113](../reproducibility/decisions.md#d-113--chọn-mệnh-đề-đầu-khi-điểm-bằng-nhau).
Chấm evidence hit với offset gốc và span vàng hợp lệ. Báo cáo theo số
mệnh đề (0, 1, 2–3, ≥ 4) trên UIT Dev, cạnh IB.

#### B09 · Định tuyến, MatchGate, tổng hợp · SV2 · TT (MatchGate: MT)

1. `aggregation/routing.py`: bảng PROJECT_SPEC §6.2 cho mọi trạng thái và hai chế độ MatchGate.
2. `aggregation/relevance.py`: đúng thuật toán PROJECT_SPEC §6.2 (loại đích lấy từ tên rồi mô tả, bỏ phần sau dấu hiệu tặng kèm `tặng`, `kèm`, `quà`, `+`; khớp từ nguyên vẹn trên văn bản bước 3 viết thường; chỉ khi văn bản **hoàn toàn không có dấu** mới so thêm thuật ngữ từ hai âm tiết trở lên ở dạng bỏ dấu, `đ` → `d`; thứ tự kiểm tra `TYPE_MENTIONED` → `OTHER_PRODUCT_TYPE` → `INCOMPATIBLE_ASPECT` → `COMPATIBLE_ASPECT` → `NO_SIGNAL`).
3. `aggregation/aggregate.py`: `aggregate_v1` (PROJECT_SPEC §6.3): đếm, `m_min = 2`, huy hiệu trái chiều, thứ tự nhận định, tối đa ba bằng chứng, phần trăm chỉ khi `support ≥ 10`, các cảnh báo, `LOW_SUPPORT`; `check_report_invariants` (SYSTEM_SPEC §4).
4. Test **đủ 14 fixture G1–G14 và 5 fixture A1–A5** đọc thẳng từ khối JSON trong `docs/SYSTEM_SPEC.md` (không chép tay), cộng ca `display_only` và ranh giới `m_min` 1 so với 2.

**Xong khi:** mọi fixture xanh.

**Câu lệnh cho AI:**

````text
Việc B09. Đọc PROJECT_SPEC §6.2–§6.3 và SYSTEM_SPEC §3.8, §4 thật kỹ; AGENTS quy tắc 21.
Viết aggregation/{routing,relevance,aggregate}.py theo bảng 4.2 của docs/IMPLEMENTATION_PLAN.md.
Test: tests/test_fixtures_spec.py đọc hai khối JSON "aggregation_fixtures" và "relevance_fixtures"
trực tiếp từ docs/SYSTEM_SPEC.md (tìm khối ```json chứa khóa đó) và chạy từng ca; không chép tay fixture.
Thêm test display_only (MISMATCH vẫn ở bucket product), m_min=1 so với 2, phần trăm chỉ khi support>=10,
bất biến báo cáo vi phạm -> ném lỗi để API trả 500 INFERENCE_FAILED.
Không có điểm số sản phẩm, không câu sinh tự do; câu nhận định theo mẫu cố định.
````

#### B12 · Code đánh giá end-to-end · SV1 + SV2 · TT (MatchGate: MT)

Phải xong **trước G2a**, vì G2a chốt cả chính sách, tham chiếu và metric end-to-end (ML_SPEC §9, §17.6).

1. `evaluation/endtoend.py`: `apply_policy` cho P0, P_rand (20 seed: 2026 + i, i = 0…19), P1, P*, P1+R, P1+R* và các biến thể gold (ML_SPEC §17.1); `reference_claims` cho `C*` và `C*_rel` (§17.3); `claim_metrics` (precision/recall gộp, F1, tỉ lệ bỏ trống, evidence support, nhiễm bằng chứng sản phẩm, coverage — §17.4); `matchgate_metrics` (§17.7: recall/precision `MISMATCH` tách cặp khác loại và cùng loại, tỉ lệ loại nhầm, coverage, phần vượt quá guard, bài kiểm tra chèn).
2. Các hàm nhận dự đoán và nhãn đã có sẵn, dùng lại `aggregate_v1` và `route_v1`. Chấm tham chiếu và ghép policy theo định danh sản phẩm. Các hàm từ chối tên policy sai hoặc định danh thiếu, trùng hay lệch tập. Chỉ công bố số liệu tổng hợp.
3. Test trên **sản phẩm giả tự viết** (không dùng VietTrust-Eval): P* trên nhãn vàng tái tạo đúng `C*` (kiểm tra cài đặt); P_rand bỏ đúng số review P1 bỏ ở mỗi sản phẩm; precision gộp là micro-average; hiệu precision chỉ tính trên sản phẩm cả hai chính sách đều có nhận định.

**Câu lệnh cho AI:**

```text
Việc B12. Đọc ML_SPEC §17 (toàn bộ), PROJECT_SPEC §6.2–§6.3, DATA_SPEC §14.3.
Viết src/reviewtrust/evaluation/endtoend.py theo mục B12 của docs/IMPLEMENTATION_PLAN.md.
Không gọi mô hình: đầu vào là xác suất đã lưu, nhãn khía cạnh dự đoán/vàng, nhãn spam vàng, match_gold.
Dùng aggregation.routing.route_v1 và aggregation.aggregate.aggregate_v1 có sẵn.
Viết tests/test_endtoend.py chỉ với sản phẩm giả tự viết, đủ các ca trong mục B12.
```

#### A04 · (tiếp) xong tập dev

Đã hoàn tất ngày 14/11 theo D-95: agreement trước thống nhất và bộ adjudicated được dẫn trong `reproducibility/agreement.md`.

#### D11 · Thu thập VietTrust-Live · SV2 · MT — đã xong (23/10/2026): 16 sản phẩm, 178 review (DATA_SPEC §15.6)

`scripts/collect_live.py` theo DATA_SPEC §15.2: chọn 20 sản phẩm theo quy tắc cố định **viết trước khi thu** (ghi sàn, URL danh mục, cách sắp xếp, ngày; bỏ sản phẩm có dưới 5 review có chữ — DATA_SPEC §15.2), tối đa 15 review mới nhất mỗi sản phẩm, một yêu cầu mỗi giây, User-Agent mô tả rõ, bỏ tên/ID/ảnh ngay khi nhận, che số điện thoại/email/URL; dữ liệu lưu riêng tư; `reproducibility/LIVE_FACTS.json` chỉ có số đếm, ngày và hash.

### G2a — chốt quy tắc và ReviewInsight

Mục tiêu: **chốt G2a càng sớm càng tốt**, vì A05 chỉ bắt đầu sau tag và phải xong trước sự kiện Test.

#### B10 · Trang Phân tích sản phẩm bản đầu · SV2 · TT

1. `product/report.py::ProductReportService.build`: kiểm đầu vào (SYSTEM_SPEC §3.8), một nguồn xác suất ReviewGuard cho cả yêu cầu, định tuyến, ReviewInsight trên nhóm sản phẩm và dịch vụ, MatchGate trên nhóm sản phẩm, tổng hợp, kiểm bất biến; lỗi từng review đưa vào `errors`, không làm hỏng cả báo cáo.
2. `/api/v1/product/analyze` với M1 + I0; trang `web/index.html` theo SYSTEM_SPEC §5.4 (thứ tự sáu khối, trạng thái rỗng, không có thang điểm/sao/đèn giao thông).
3. Ba sản phẩm mẫu **do nhóm tự viết** (không lấy từ dữ liệu) trong `web/`.

**Kiểm tra:** test API: 100 review → 200, 101 → 413; `review_id` trùng → 422; một review rỗng giữa các review hợp lệ → nằm trong `errors`, báo cáo vẫn tạo (SYSTEM_SPEC §4 cuối).
**Xong khi:** demo local: sản phẩm mẫu → báo cáo có điểm mạnh/yếu kèm bằng chứng.

#### N15 · Chọn ReviewInsight chạy thật · SV2 · TT

Trên VietTrust-Eval **dev** (review vàng `NO-SPAM`): tính `F` = pair micro-F1 của I0, I1, I2; `simple` = I1 nếu `F(I1) ≥ F(I0)`, ngược lại I0; dùng I2 nếu `F(I2) − F(simple) ≥ 0,02` **và** I2 vừa ngân sách bộ nhớ/độ trễ SYSTEM_SPEC §7 (ML_SPEC §16.6). Ghi quyết định và khoảng bootstrap theo sản phẩm vào `decisions.md`.

#### N19 · Danh sách loại sản phẩm và chế độ MatchGate · SV2 · MT

1. Soạn `configs/relevance/product_types_v1.yaml` từ tên sản phẩm Train **ngoài** tập test VietTrust-Eval; tên loại đúng như hướng dẫn gán nhãn §10; thuật ngữ loại là danh từ sản phẩm, không phải thuật ngữ khía cạnh của `lexicon_v1`.
2. Chỉ được sửa danh sách dựa trên **5 sản phẩm dev đầu** (chỉ số 0–4 theo `sample_product_order()`); áp quy tắc runtime trên **5 sản phẩm dev sau** (chỉ số 5–9) (mọi mục, tự nhiên và ghép chéo): dùng `active` khi tỉ lệ loại nhầm mục vàng `MATCH` ≤ 5%, có ít nhất 10 cặp ghép chéo vàng `MISMATCH` và recall trên chúng ≥ 0,30; ngược lại `display_only` (ML_SPEC §17.7).
3. Kiểm nguồn Train và đối chiếu thuật ngữ với từ điển khía cạnh theo [hồ sơ và lệnh G2a](../reproducibility/g2a/README.md#lệnh-tái-lập-và-kiểm-chứng-g2a-lịch-sử). Ghi hash danh sách và chế độ vào `decisions.md`.

#### N20 · Chốt G2a (`insight-freeze`) · SV1 + SV2 · TT

**Hoàn tất 09/12/2026 (PR #157, `9464533`, tag `insight-freeze` — đối tượng `8391b836`).** Bảng đối chiếu SHA-256 ghi tại [hồ sơ freeze](../reproducibility/freeze.md); các issue G2a (`#113–#120`) đã đóng và mở khóa A05.

Làm đúng **quy trình chốt G2a** ở [mục 6.1](#61-chốt-g2a-insight-freeze--việc-n20). Sau tag này mới được gán nhãn tập test VietTrust-Eval/Swap.

#### N04 · Loss study · SV1 · MT

**Hoàn tất 21/11/2026 (D-103): giữ L0.** Kết quả ở `reproducibility/metrics/loss_study.json`.

L1, L2 trên `B*`, seed 42, `cv3_row`. Một loss chỉ đủ điều kiện nếu F1 của `SPAM-1` và `SPAM-2` không thấp hơn L0 quá 0,05; loss tốt nhất đủ điều kiện chỉ thay L0 nếu macro-F1 hơn L0 **trên** `max(0,005, SD_L0)` (ML_SPEC §7.3 bước 4). Nếu thay: chạy lại seed 13 và 2026 với loss mới (6 lần). Ghi mọi ứng viên kể cả thất bại. Khi cả L1 và L2 cùng qua ngưỡng, chọn theo D-102: L2 chỉ thắng nếu hơn L1 trên `max(0,005, SD_L0)`, còn lại chọn L1.

Runner `training/loss_study.py` dùng lại L0 seed 42 của N03 (không fit lại L0) sau khi kiểm hash `summary.json` và dự đoán từng fold; cấu hình ở `configs/neural_loss_v1.yaml`. Commit code trước khi chạy để run ghi `code_dirty: false`. Lệnh đầu chỉ in kế hoạch; lệnh sau chạy trên GPU và ghi output riêng tư vào `artifacts/week8/n04/`:

```bat
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_loss_study.py
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_loss_study.py --execute
```

#### N05 · M4 trên `gcv3_product` · SV1 · TT

`B*`, loss đã chọn, ba seed × 3 fold. Lưu **logit chưa hiệu chỉnh** OOF của **mọi** dòng Train (cần cho N17) và giữ trọng số ba mô hình fold seed 42.

**Giao diện đã có:** `training/group_cv.py`, `configs/neural_group_v1.yaml`, `scripts/run_m4_group_cv.py`. Runner kiểm hash summary N03 (`cv3_row`, ba seed) và N04 (loss `L0`, D-103) trước khi đọc dữ liệu, chạy 9 fit theo thứ tự seed 42 → 13 → 2026, giữ `best.safetensors` của ba fold seed 42 kèm SHA-256 và xoá checkpoint của hai seed còn lại. Summary chỉ có số tổng hợp: bảng hai chế độ (mean ± SD, `ddof=1`) cho macro-F1, F1 SPAM-1 và SPAM-2, cùng chênh lệch row − group để mô tả; N05 không chọn gì. Không có lệnh in kế hoạch nào đọc dữ liệu.

```powershell
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_m4_group_cv.py            # chỉ in kế hoạch
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_m4_group_cv.py --execute  # 9 fit, chạy tiếp được
```

Huy là người gán nhãn A05: không mở tệp dự đoán theo dòng trong `artifacts/n05/` trước khi A05 xong (AGENTS quy tắc 7).

**Hoàn tất 05/12/2026:** 9 fit, commit `ee9ac48`, cây sạch. Macro-F1 OOF gộp `gcv3_product` 0,7353 ± 0,0191 so với `cv3_row` 0,7381 ± 0,0110. Số tổng hợp ở `reproducibility/metrics/m4_group_cv.json`; bảng này chỉ mô tả, câu trả lời RQ1 dùng bootstrap của N08.

#### A05 · Gán nhãn tập test (bắt đầu sau tag `insight-freeze`) · SV1 + SV2 · TT (khớp sản phẩm: MT)

302 review (lượt khía cạnh), loại sản phẩm của 30 sản phẩm, 604 mục khớp sản phẩm (trộn). Khoảng 5,5 giờ mỗi người; chia thành nhiều buổi, nghỉ sau mỗi 50 mục. Tính κ, thống nhất, lưu `test.adjudicated.jsonl` và tệp khớp sản phẩm đã thống nhất. **Không ai được nhìn kết quả mô hình trên tập này** cho đến sự kiện Test.

### Trước G2 — M5 và các đối chứng

#### N06 · Cache cửa sổ mô tả · SV1 · TT

Mã hóa các mô tả của **Train** bằng `B*` **đóng băng** (đúng revision); mô tả của Dev và Test chỉ được mã hóa ở E02/E03 (cùng hàm, cùng khóa cache), theo chính sách cửa sổ `L=254, K=4`; cache khóa theo (hash mô tả, phiên bản tiền xử lý, revision bộ mã hóa, chính sách cửa sổ); lưu kèm `windows_total`, `windows_used`, `token_coverage`; ghi hash tệp cache. Test chọn cửa sổ `J=6, K=3` → `[0, 3, 5]`.

**Giao diện đã có:** `training/description_cache.py`, `configs/description_cache_v1.yaml`, `scripts/run_description_cache.py`. Runner kiểm hash summary N03 và `B*` trước khi đọc dữ liệu. Nó mã hóa một lần mỗi mô tả riêng biệt của Train bằng `B*` đóng băng (cùng hàm `_description_cache` với N02), lưu mảng riêng tư trong `artifacts/n06/arrays/description-windows/` kèm manifest hash. Summary chỉ có số tổng hợp: số dòng Train, số dòng có E(x) (DATA_SPEC §10), `m4_e_required`, số mô tả riêng biệt, số cửa sổ, độ phủ token, số mô tả có hơn bốn cửa sổ và `code_identity`. Nếu một mô tả không có token nội dung, runner dừng; khi đó cần `M4_E` (ML_SPEC §6.4). Phân bố theo từng backbone đã có ở báo cáo D07 (`reproducibility/week7/context_audit.json`). N07 đọc lại cache này và kiểm hash manifest.

```powershell
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_description_cache.py            # chỉ in kế hoạch
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_description_cache.py --execute  # mã hóa một lần; chạy lại chỉ kiểm hash
```

**Hoàn tất 05/12/2026:** commit `393a8ae`, cây sạch. E(x) đúng với 14.284/14.284 dòng, nên không cần `M4_E`. Có 1.637 mô tả riêng biệt và 3.402 cửa sổ. Độ phủ token trung bình 0,9941, thấp nhất 0,3211; 30 mô tả có hơn bốn cửa sổ (tối đa 11). Số tổng hợp ở `reproducibility/metrics/description_cache.json`.

#### N07 · M5 trên `B*` · SV1 · TT

1. Lưới learning rate riêng `{1e-5, 2e-5, 3e-5}` trên `cv3_row`, seed 42 (cộng quy tắc biên nếu cần).
2. Seed 13 và 2026 trên `cv3_row`.
3. Ba seed trên `gcv3_product`.
4. Khởi tạo nhánh review từ `B*` gốc đã huấn luyện sẵn, **không** từ M4 đã tinh chỉnh; dùng đúng phần tách dừng sớm của M4 để so cặp (ML_SPEC §5.4, §6.3).
5. Lưu logit chưa hiệu chỉnh OOF của mọi dòng Train và **giữ trọng số** ba mô hình fold seed 42 trên `gcv3_product` (cần cho N17 và E09).

**Giao diện đã có (N07 và N08 dùng chung):** `training/context_cv.py`, `configs/neural_context_v1.yaml`, `scripts/run_context_cv.py`. Trước khi đọc dữ liệu, runner kiểm hash summary N03, N04, N05, N06 và hash manifest cache N06. Thứ tự chạy: dò rate (9 fit, thêm 3 nếu quy tắc biên áp dụng) → seed 13, 2026 trên `cv3_row` (6) → ba seed trên `gcv3_product` (9, giữ `best.safetensors` của seed 42) → N08 (6). Runner chỉ chọn learning rate của M5. Nó ghi các số đầu vào của ML_SPEC §7.4 nhưng không quyết định promote (N10 quyết định). D-108 ghi bốn cách đọc đặc tả: danh mục của nhóm, cách lấy trung bình seed, từ vựng danh mục theo fold, và cửa sổ của mô tả xáo. Summary chỉ có số tổng hợp.

```powershell
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_context_cv.py            # chỉ in kế hoạch
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_context_cv.py --execute  # 30 hoặc 33 fit, chạy tiếp được
```

#### N08 · Đối chứng mô tả xáo và phân tích RQ1 · SV1 · TT

1. Hoán vị mô tả theo **đúng thủ tục ML_SPEC §7.6** (mô tả đại diện của mỗi nhóm, trộn danh sách nhóm trong từng danh mục bằng `default_rng(42)`, mỗi nhóm nhận mô tả của nhóm kế tiếp theo vòng; danh mục chỉ có một nhóm giữ nguyên mô tả và được đếm trong báo cáo), giữ review và nhãn, **tính lại tín hiệu chép** và **mã hóa lại cửa sổ** theo mô tả đã xáo; chạy M5 với seed 13 và 2026 trên `cv3_row` (6 lần).
2. Phân tích RQ1 (ML_SPEC §7.6, §12.1): bootstrap cặp theo cụm nhóm sản phẩm, 2.000 lần, seed 2026, trên OOF trung bình của **seed 13 và 2026** (chính); ba seed là phụ. Tính M5 − M4 ở hai chế độ, hiệu hai mức tăng, và M5 − M5 xáo.
3. Bảng vào `reproducibility/metrics/rq1_cv.json`.

N08 chạy trong cùng runner với N07 (xem giao diện ở N07), vì nó dùng learning rate mà N07 chọn.

**Hoàn tất 05/12/2026 (N07 và N08):** 30 fit, commit `205cc6e`, cây sạch, 2,99 giờ fit; chọn learning rate 2e-5, quy tắc biên không áp dụng; `final_epochs` của M5 = 2. Số tổng hợp, bootstrap và đầu vào promote ở [rq1_cv.json](../reproducibility/metrics/rq1_cv.json); tóm tắt ở [PROJECT_STATUS](PROJECT_STATUS.md).

#### N17 · Dự đoán OOF cho VietTrust-Eval · SV1 · TT

Trích **logit chưa hiệu chỉnh** `gcv3_product` seed 42 của M4 và M5 cho 386 dòng VietTrust-Eval và 167 dòng VietTrust-Anchor (DATA_SPEC §16) từ các run N05/N07 (mỗi sản phẩm được dự đoán bởi mô hình chưa thấy nó). Lưu riêng tư kèm hash. Nhiệt độ `T` chỉ được áp dụng sau E02. Khi N10 quyết định mô hình chạy thật, dùng bộ tương ứng (ML_SPEC §17.2). **Giữ trọng số** của ba mô hình fold seed 42 trên `gcv3_product` của M4 và M5 đến hết sự kiện Test: nếu M5 được dùng, các cặp VietTrust-Swap được chấm bằng mô hình fold chưa thấy sản phẩm **nguồn**, với mô tả và danh mục của sản phẩm **đích** (ML_SPEC §17.7).

**Giao diện đã có:** `training/eval_oof.py`, `scripts/run_eval_oof.py`, `configs/eval_oof_v1.yaml` (chứa hash summary N05 và N07). Trước khi ghi bất kỳ tệp nào, runner kiểm hash summary N05/N07 và hash từng tệp dự đoán. Nó cũng kiểm rằng mỗi nhóm sản phẩm nằm trọn trong một fold `gcv3_product`. Runner lưu riêng tư logit chưa hiệu chỉnh của M4 và M5 cho hai tập, theo thứ tự manifest, kèm số fold; summary chỉ có số đếm và hash. Không in hay mở các tệp này trước khi A05 và A06 xong.

#### N18 · Các phép biến đổi độ bền · SV1 · MT

`evaluation/robustness.py` theo ML_SPEC §11: bỏ dấu (kể cả `đ` → `d`, giữ hoa/thường), teencode theo từ điển `configs/robustness/teencode_v1.yaml`, lặp ký tự (chỉ áp cho dòng vàng `NO-SPAM`, báo cáo recall `NO-SPAM` riêng), khoảng trắng/dấu câu. Kiểm tay 50 ví dụ **Train** mỗi phép, loại phép nào có thể đổi nhãn; đóng băng từ điển và seed trước G2.

**Giao diện** gồm `evaluation/robustness.py`, `configs/robustness/robustness_v1.yaml` (seed 2031, seed mẫu kiểm 2032), `configs/robustness/teencode_v1.yaml` (25 mục Huy giữ ngày 05/12) và `scripts/robustness_spot_check.py`. D-109 ghi các cách đọc ML_SPEC §11. Mẫu kiểm chỉ lấy dòng Train có thay đổi sau khi `exclude_eval_rows` loại các dòng VietTrust-Eval và VietTrust-Anchor. Bảng kiểm là tệp riêng tư. Hồ sơ công bố chỉ có số tổng hợp và hash cấu hình.

**Cách duyệt (D-110):** AI đề xuất một đáp án cho mỗi mục (`no`, `yes` hoặc `xem kỹ`, kèm lý do) trong tệp riêng tư `artifacts/n18/ai_draft.tsv`. Huy duyệt cả 200 mục trong `artifacts/n18/spot_check_review.html`: mỗi mục chỉ được tính khi Huy xác nhận hoặc chọn đáp án khác. Đáp án của Huy là đáp án cuối. Huy tải `answers.tsv` vào `artifacts/n18/`, rồi chạy `artifacts/n18/merge_answers.py` để gộp vào bảng kiểm trước `--summarize`.

**Kết quả 07/12 (D-111).** Huy xác nhận chung 199 đề xuất `no` trong chat và chọn `no` cho mục bỏ dấu còn lại. Đã gộp đủ 200 đáp án và chạy tổng hợp. Cả bốn phép đạt 50/50 mục và cấu hình đã chuyển sang `frozen`. [Bằng chứng N18](../reproducibility/metrics/robustness_spot_check.json).

```powershell
.venv\Scripts\python.exe -X utf8 scripts\robustness_spot_check.py              # chỉ in kế hoạch
.venv\Scripts\python.exe -X utf8 scripts\robustness_spot_check.py --build      # tạo artifacts\n18\spot_check.tsv (200 mục)
.venv\Scripts\python.exe -X utf8 scripts\robustness_spot_check.py --summarize  # sau khi gộp câu trả lời Huy đã duyệt vào cột label_can_change (yes/no)
```

Một câu trả lời `yes` sẽ loại phép đó. Nếu không phép nào bị loại, đổi `status` thành `frozen` trước G2.

#### N09, N16 · Mức Mở rộng · SV1 · MR

Chỉ làm khi mọi việc MT đã xong: R1 (công thức tác giả, 3 seed, ML_SPEC §4.4) và probe độ nhạy ngữ cảnh cùng ba đối chứng M5 còn lại (ML_SPEC §17.5, §7.5). Quy cách chi tiết ghi tại [D-115](../reproducibility/decisions.md#d-115--quy-cách-thực-thi-n09-r1-và-n16-probe-cùng-ba-đối-chứng-m5).

- **Giao diện N09 (R1):** `models/neural.py` (`R1Model`), `training/r1.py`, `configs/r1_v1.yaml`, `scripts/run_r1.py`. Dùng ngoại lệ Dev của R1 qua `load_benchmark(..., splits=("train", "dev"), reproduction=True)`, không chạm Test; giữ ba checkpoint `best.safetensors` riêng tư trong `artifacts/n09/` cho E03.
- **Giao diện N16 (probe và 3 đối chứng M5):** `models/neural.py` (`M5Model(..., context_mode=...)`), `training/context_controls.py`, `configs/context_probe_v1.yaml`, `scripts/run_context_probe.py`. Kiểm hash summary N03, N06, N07 và ba checkpoint giữ lại của N07 trước khi đọc dữ liệu; chạy Phần A (`fp32` trên `gcv3_product` seed 42) và Phần B (9 fit trên `cv3_row` seed 42).

```powershell
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_r1.py --execute             # N09: 3 seed R1, fp32
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_context_probe.py --execute  # N16: probe + 9 fit đối chứng
```

**Hoàn tất 08/12/2026 và đã merge qua [PR #156](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/156) (`133a5d4`, 4/4 CI xanh, D-115):** N09 xong 3 seed trong 0,83 giờ (Dev macro-F1 `0,6461 ± 0,0172`, `best_epoch = 1`; [r1_dev.json](../reproducibility/metrics/r1_dev.json)); N16 xong probe (`60/10.507 = 0,571%` đổi `decision_state`, `max_abs_diff = 1,35e-5` so với logit N07) và 9 fit đối chứng trong 1,25 giờ (`category_only` `0,7358`, `description_only` `0,7375`, `no_copy_signal` `0,7341` so với `M5_full` `0,7392`; [context_probe.json](../reproducibility/metrics/context_probe.json)). Hai issue `#126` và `#127` đã đóng.

### G2 — chốt thiết kế · báo cáo tiến độ 2

#### N10 · Quyết định promote M5 · SV1 + SV2 · TT

**Hoàn tất 09/12/2026 ([D-116](../reproducibility/decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5)):** Không promote M5 (trượt cả hai tiêu chí CV ML_SPEC §7.4 trong [rq1_cv.json](../reproducibility/metrics/rq1_cv.json)); chọn **M4 + I2** làm runtime (p95 CPU Linux `13,60 giây <= 20 giây`, peak RSS 4 encoder `2,73 GiB <= 3,6 GiB` theo [insight_runtime_cpu_d113_20261208.json](../reproducibility/metrics/insight_runtime_cpu_d113_20261208.json)); giữ M5 trong Test registry cho RQ1.

Trước khi chạm Dev: M5 vào bundle chỉ khi macro-F1 OOF gộp trung bình seed hơn M4 ít nhất 0,01 ở **cả** `cv3_row` và `gcv3_product`, F1 `SPAM-1` và `SPAM-2` không thấp hơn M4 quá 0,03 ở cả hai, và p95 độ trễ CPU đạt SYSTEM_SPEC §7 (ML_SPEC §7.4). Đo độ trễ và bộ nhớ khi nạp M4 + M5 + I2 trên CPU 2 luồng. Ghi quyết định.

#### N11 · Chốt G2 (`design-freeze`) · SV1 + SV2 · TT

**Hoàn tất 09/12/2026 (tag `design-freeze`):** Đã hoàn thiện mục G2 với đầy đủ danh mục ML_SPEC §9, `final_epochs` (`M4=2`, `M5=2`, `M4-V=2`, `M4-B=4`), Test registry và bảng SHA-256 trên nền `eed9cf3` trong [hồ sơ freeze](../reproducibility/freeze.md); mở khóa A06, E01 và E02.

Làm đúng **quy trình chốt G2** ở [mục 6.2](#62-chốt-g2-design-freeze--việc-n11).

#### N12 · Báo cáo tiến độ 2 · SV1 + SV2 · TT

**Hoàn tất xác nhận 09/12/2026 ([D-117](../reproducibility/decisions.md#d-117--chốt-n12-theo-đề-docscourseml-modelpdf-và-hạn-nộp-moodle-12122026-2330)):** Không có báo cáo tiến độ 2 tách riêng trước G2; đề Moodle `Model report` (`docs/course/ml-model.pdf` → `02-model-report.pdf`, hạn **12/12/2026 23:30**) yêu cầu Learning Curves và kết quả Test/Confusion Matrix nên thực hiện sau G4 trong khối W01/W04.

Nội dung theo [DELIVERABLES §3](DELIVERABLES.md#3-báo-cáo-tiến-độ). Không có số Test.

#### A05 · (tiếp) xong tập test trước sự kiện Test

Đã tính agreement trước khi thống nhất theo D-119. Theo D-120, nhóm đã
duyệt đề xuất cho 476 mục khác nhau và khóa đủ 936 nhãn A05 tại máy local.
Xem [biên nhận khóa nhãn](../reproducibility/agreement.md#khóa-nhãn-a05a06).

#### A06 · Gán nhãn VietTrust-Live (sau tag `design-freeze`) · SV1 + SV2 · MT

Bốn lớp spam theo hướng dẫn §11, mù với dự đoán; một lượt trộn VietTrust-Live với 167 dòng VietTrust-Anchor (seed cố định, công cụ không cho biết mục nào là dòng cũ); khoảng 1,6 giờ mỗi người (382 mục: 178 + 37 Live v1, v3 + 167 Anchor; DATA_SPEC §15.7); κ riêng cho mục Live và mục Anchor, rồi thống nhất; xong trước sự kiện Test.

Đã tính κ riêng cho Live và Anchor theo D-119. Theo D-120, nhóm đã duyệt
đề xuất cho 94 mục khác nhau và khóa đủ 382 nhãn A06 tại máy local.
Xem [biên nhận khóa nhãn](../reproducibility/agreement.md#khóa-nhãn-a05a06).

#### Chuẩn bị song song cho G3–G5 (SV2)

- R03: hoàn thiện `Dockerfile` chính thức với bundle đã đánh giá theo G5 và chạy `scripts/smoke_test.py`. Bản thử B11 đã chép bundle M1 thật nhưng chưa phải bundle phát hành.
- R01: viết `scripts/build_bundle.py` và chạy thử với **bundle giả** (trọng số ngẫu nhiên) để kiểm cấu trúc, hash, `bundle_id`.
- R02, R08: hoàn thiện `/explain`, trang Mô hình và dashboard với mô hình tạm.

Lệnh build bundle phát hành R01, kiểm parity bằng `scripts/smoke_test.py` và chạy Playwright R08 nằm trong [hướng dẫn Web App và triển khai](WEB_DEPLOYMENT_VI.md#3-xây-dựng-và-kiểm-chứng-bundle-phát-hành-m4--i2-r01--r08).
Khi chạy lại bản thử B04/B10 bằng Uvicorn, đặt `VIETTRUST_BUNDLE_MODE=legacy`.
Trước khi chạy R03/R04, build lại bundle từ commit sạch có tag phát hành để `bundle_id` khớp đúng mã đóng gói.

### G3, G4 — hiệu chỉnh và sự kiện Test duy nhất

Toàn bộ giai đoạn theo **quy trình sự kiện Test** ở mục 6.3. Thứ tự: E01 → E02 → (A06 xong) → E03, E07 → E04, E08, E09, E05.

#### E01 · Huấn luyện lại trên toàn Train · SV1 · TT

**Hoàn tất 09/12/2026 ([D-118](../reproducibility/decisions.md#d-118--quy-cách-lưu-trữ-e01-tách-cache-held-out-e02-và-sửa-đường-dẫn-live-v3-cho-a06)):** `scripts/run_refit.py` (`configs/refit_v1.yaml`) chạy đủ `7` mô hình cổ điển (lưu không `pickle`, `parity_max_abs_error = 0,0`) và `8` mô hình neural (`18` epoch, `float32` `.safetensors`, `code_dirty: false`) trong `2.309,07 giây` (`artifacts/e01/`), đồng thời xác minh `3` checkpoint `R1` N09; bằng chứng tại [e01_e02/README.md](../reproducibility/e01_e02/README.md) và [e01_refit.json](../reproducibility/metrics/e01_refit.json).

M4 và M5 với ba seed, số epoch `final_epochs` riêng của từng mô hình (trung vị epoch tốt nhất qua 3 seed × 3 fold `cv3_row`, làm tròn nửa lên, giới hạn [1, 10]); hai xương sống không được chọn: một lần seed 42, với `final_epochs` là trung vị epoch tốt nhất của ba fold seed 42 `cv3_row` ở rate đã chọn (ML_SPEC §7.3 bước 5); mô hình cổ điển: một lần với `C` đã chọn; I2 đã huấn luyện xong ở N13 (theo Dev của UIT-ViSD4SA). Không có early stopping, không dùng Dev.

#### E02 · Hiệu chỉnh trên Dev · SV1 · MT

**Hoàn tất 09/12/2026 ([D-118](../reproducibility/decisions.md#d-118--quy-cách-lưu-trữ-e01-tách-cache-held-out-e02-và-sửa-đường-dẫn-live-v3-cho-a06)):** `scripts/presegment_heldout.py` xuất riêng `data/interim/segmented_heldout_v2.parquet` (`23.855` dòng không nhãn, giữ nguyên byte-by-byte D05 và `segmenter.yaml`, [heldout_presegment.json](../reproducibility/metrics/heldout_presegment.json)); `scripts/run_calibration.py` chạy Dev (`1.589` dòng) đúng một lần ở `fp32` thuần (`M4` s42 `T = 1,212031`, `M5` s42 `T = 1,342032`, đều `applied = true`, `test_used = false`, [calibration.json](../reproducibility/metrics/calibration.json)).

D-118 giữ cache D05 và dùng `scripts/presegment_heldout.py` cho cache held-out riêng.
Trong một chu kỳ được phép hiệu chỉnh, runner E02 xác minh đầu vào rồi ghi
biên nhận bắt đầu trước khi mở nhãn Dev. Giữ lại biên nhận nếu lượt chạy
gián đoạn. [Quy cách D-125](../reproducibility/decisions.md#d-125--bằng-chứng-phát-hành-gắn-với-đúng-phiên-bản)

#### E03 · Test ReviewGuard một lần · SV1 · TT (VietTrust-Live: MT)

Chạy toàn bộ registry ReviewGuard (ML_SPEC §10.1) trên ViSpamReviews Test ở fp32, lưu xác suất/nhãn **một lần**, ghi hash tệp dự đoán; chạy VietTrust-Live bằng ReviewGuard chạy thật và lập bảng phân rã RQ3c (a)–(d) với VietTrust-Anchor (DATA_SPEC §15.4; dự đoán của bước (b), (c) lấy từ N17). Rồi các lát phụ đã đăng ký: 11 dòng chỉ có trong `P_raw`, phép biến đổi độ bền (E05), theo nền tảng/danh mục/độ dài, 28 dòng Test của sản phẩm chưa có trong Train (chỉ mô tả).

#### E07 · Test ReviewInsight một lần · SV2 · TT

IB, I0, I1, I2 (ba seed, chạy thật seed 42) trên UIT-ViSD4SA Test và VietTrust-Eval test (chính: 214 review vàng `NO-SPAM`; phụ: cả 302); pair/aspect F1, evidence hit theo số mệnh đề, khoảng bootstrap (ML_SPEC §16.5).
Tái dùng bộ chọn bằng chứng N14 theo [D-113](../reproducibility/decisions.md#d-113--chọn-mệnh-đề-đầu-khi-điểm-bằng-nhau).

#### E04 · Thống kê cuối · SV1 · TT

Bootstrap cụm sản phẩm cho C1, C2; p-value bootstrap hai phía, α = 0,05, Holm–Bonferroni qua C1–C2; Wilson cho recall từng lớp; mean ± SD qua seed (`ddof=1` cho M4, M5, R1, phụ); C3 đã có từ CV (ML_SPEC §12.1). Chỉ dùng từ "có ý nghĩa thống kê" và "tốt hơn" theo đúng quy tắc này. Đã có `src/reviewtrust/evaluation/test_event_stats.py` và `scripts/export_test_metrics.py` (mặc định chỉ in kế hoạch; `--execute` kiểm `event_receipt.json`, tính E04 và ghi một lần 6 tệp JSON tổng hợp đã kiểm chống rò rỉ vào `reproducibility/metrics/`, loại trừ mọi tệp `.jsonl` theo dòng).

#### E08 · End-to-end · SV1 + SV2 · TT

Chính sách P0, P_rand (20 seed: 2026 + i, i = 0…19), P1, P* và biến thể gold trên 30 sản phẩm test (ML_SPEC §17.1–§17.4): precision/recall nhận định gộp, F1, tỉ lệ bỏ trống, evidence support, nhiễm bằng chứng sản phẩm, coverage, với cả hai tham chiếu `C*` và `C*_rel`; khoảng bootstrap cụm sản phẩm cho P1 − P0, P1 − P_rand, P* − P1; so sánh đăng ký trước C4 chỉ báo khoảng. Dự đoán ReviewGuard cho các dòng này lấy từ N17.

#### E09 · MatchGate · SV2 · MT

Trên VietTrust-Eval test và VietTrust-Swap test theo ML_SPEC §17.7: recall/precision `MISMATCH` (chia cặp khác loại và cùng loại), tỉ lệ loại nhầm, coverage, phần "vượt quá guard"; end-to-end tự nhiên và bài kiểm tra chèn. Ghi rõ là stress test, không phải tần suất thực tế.

Báo cáo số mục gold `MATCH` bị đánh dấu nhầm trên điện thoại và laptop do hai thuật ngữ trong [D-114](../reproducibility/decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19).

#### E05 · Độ bền · SV1 · MT

Chạy bốn phép biến đổi đã đóng băng ở N18 trên Test cho M2, M4, M5 và (thăm dò) hai xương sống còn lại; báo mức giảm macro-F1 từng phép.

### Chuẩn bị G5 — phân tích lỗi, bundle, triển khai

#### E06 · Phân tích lỗi · SV1 + SV2 · TT

Bắt đầu ngay sau E03 (ROADMAP xếp ở Mốc 4), hoàn tất trước khi viết chương phân tích lỗi của báo cáo.

Theo ML_SPEC §13: cặp nhầm lẫn chính (`SPAM-1`↔`NO-SPAM`, `SPAM-2`↔`NO-SPAM`), theo nền tảng, danh mục, độ dài, tỉ lệ chép; mười ví dụ đã che và **diễn đạt lại** cho mỗi lỗi chính; lỗi khía cạnh do lệch miền; nhận định không được hỗ trợ và nguyên nhân (guard sai, khía cạnh sai, ảnh hưởng `m_min`).

#### R01 · Bundle phát hành · SV2 · TT

`scripts/build_bundle.py` đóng gói đúng **các mô hình seed 42 và nhiệt độ đã đánh giá trong sự kiện Test** (ML_SPEC §10.3) theo cấu trúc SYSTEM_SPEC §2; `card.json` có xương sống, revision, giấy phép, metric Test; `bundle_id` = 12 ký tự hex đầu của SHA-256 `manifest.json`. Nếu không đủ cơ sở sử dụng ViSoBERT cho web công khai mà `B*` là ViSoBERT: bundle dùng **mô hình dự phòng đã ghi ở G2** (M4 trên xương sống có giấy phép rõ có điểm vòng chọn cao hơn, đã hiệu chỉnh ở E02 — DATA_SPEC §11), không chọn lại theo kết quả Test.

#### R08 · Dashboard hoàn chỉnh · SV2 · TT

Hoàn thiện `web/index.html` theo SYSTEM_SPEC §5.4 với mô hình chạy thật; test Playwright: sản phẩm mẫu → báo cáo, bằng chứng, danh sách "Có thể nói về sản phẩm khác", trạng thái `NO_CLAIMS`.

#### R09 · Nhập từ link sản phẩm · SV2 · MT (chỉ khi D10 "được phép")

`serving/importer.py` theo SYSTEM_SPEC §3.6: danh sách host cho phép, chỉ lấy mã sản phẩm từ URL (không tải URL tùy ý), HTTPS, timeout 5 giây, giới hạn kích thước, không cookie, một lần nhập mỗi IP mỗi 10 giây, một yêu cầu lên sàn mỗi giây, bỏ dữ liệu cá nhân, không lưu gì; cờ tính năng tắt mặc định. Test bằng phản hồi giả lập.

#### R02 · `/explain` và trang Mô hình · SV2 · MT

Occlusion che toàn bộ đơn vị từ bằng mask token của xương sống, cùng nhiệt độ, tối đa 128 từ, theo lô; trang Mô hình đọc `/api/v1/model` (ML_SPEC §14, SYSTEM_SPEC §3.2, §5.1).

#### R10 · `/batch` và trang Hàng loạt · SV2 · MR

Chỉ khi mọi việc MT đã xong (SYSTEM_SPEC §3.4).

#### R03, R04, R05, R06, R07 · Triển khai và phát hành · R03, R04, R05: SV2; R06: SV1; R07: SV1 + SV2 · TT

Làm đúng **quy trình đóng gói và triển khai** ở mục 6.4.

### G5 — báo cáo, slide, nộp và bảo vệ

#### W01 · Báo cáo cuối · SV1 + SV2 · TT

**Xong 10/12/2026 ([D-123](../reproducibility/decisions.md#d-123--chỉ-nộp-báo-cáo-tiếng-anh-cho-w01)).** Nhóm không viết báo cáo tiếng Việt theo dàn ý [DELIVERABLES §4](DELIVERABLES.md#4-dàn-ý-báo-cáo-cuối-kỳ). Báo cáo tiếng Anh [`02-model-report.pdf`](reports/model_report/README.md) đáp ứng W01. Quy tắc cũ của W01 được giữ làm hồ sơ: mọi bảng sinh từ `reproducibility/metrics/` bằng script, không gõ tay số. Trả lời đủ RQ1–RQ5, kể cả câu trả lời "không". Phụ lục khai báo công cụ AI.

#### W02 · Slide · SV1 + SV2 · TT

Theo DELIVERABLES §5 (15–17 slide, khoảng 15 phút); xuất PDF và PPTX.

#### W03 · Tập demo và phản biện · SV1 + SV2 · TT

Diễn tập ít nhất hai lần theo kịch bản DELIVERABLES §6; chuẩn bị trả lời DELIVERABLES §9; đặt min-instances = 1 trong khung giờ bảo vệ rồi trả về 0.

#### W04 · Đóng gói nộp · SV1 + SV2 · TT

Năm sản phẩm theo DELIVERABLES §1 và checklist §7: báo cáo PDF, mã nguồn ZIP **không dữ liệu** (`git archive`), mô hình qua kênh riêng tư, slide, URL.

---

## 6. Quy trình cho các thời điểm không được làm sai

Bốn thời điểm dưới đây không thể làm lại. Làm theo từng bước, ghi trạng thái và bằng chứng tại mã việc tương ứng trong ROADMAP, hai người cùng xác nhận.

### 6.1 Chốt G2a (`insight-freeze`) — việc N20

1. Kiểm đủ điều kiện: VietTrust-Eval dev đã thống nhất nhãn (A04); I1, I2 đã chọn trên UIT Dev (B08, N13); ReviewInsight chạy thật đã chọn (N15); `lexicon_v1.yaml`, `clauses_v1`, `product_types_v1.yaml` và chế độ MatchGate đã chốt (B07, N19); `routing_v1`, `aggregate_v1` qua mọi fixture (B09); chính sách end-to-end, tham chiếu và metric đã viết code (`evaluation/endtoend.py`, việc B12) và có test trên dữ liệu giả.
2. Ghi `reproducibility/freeze.md` mục G2a: danh sách ở ML_SPEC §9 (G2a), hash của từng tệp cấu hình, ID mô hình ReviewInsight, chế độ MatchGate, `m_min = 2`.
3. Merge vào `main`, tạo tag có chú thích: `git tag -a insight-freeze -m "G2a: ReviewInsight, rules, end-to-end metrics frozen"` rồi `git push origin insight-freeze`.
4. Từ đây: không sửa các tệp trên; mọi sửa đổi bắt buộc phải ghi `decisions.md` và mô tả trung thực trong báo cáo.
5. Bắt đầu A05.

### 6.2 Chốt G2 (`design-freeze`) — việc N11

1. Kiểm đủ: `B*` và learning rate (N03); loss (N04); M4, M5 đủ hai chế độ, ba seed (N05, N07); đối chứng mô tả xáo và phân tích RQ1 (N08); `final_epochs` của M4 và M5 đã tính; quyết định promote M5 (N10); phép biến đổi độ bền và seed đã đóng băng (N18); registry Test (ML_SPEC §10.1) đã liệt kê; kế hoạch bootstrap và kiểm định không đổi (ML_SPEC §12).
2. Ghi `reproducibility/freeze.md` mục G2: toàn bộ danh sách ML_SPEC §9 (G2), gồm phiên bản tiền xử lý và tách từ, hash fold manifest, revision xương sống, kiến trúc, loss, mọi siêu tham số, `final_epochs`, chính sách cửa sổ, phương pháp hiệu chỉnh và giải thích, ngữ nghĩa API, registry Test.
3. Tag: `git tag -a design-freeze -m "G2: ReviewGuard design frozen"` và push tag.
4. Từ đây mới được mở Dev ViSpamReviews (một lần, E02) và gán nhãn VietTrust-Live cùng VietTrust-Anchor (A06).

### 6.3 Sự kiện Test

1. **Trước khi chạy:** registry đã liệt kê đủ mô hình và seed; script đánh giá đã có test trên dữ liệu giả; nhãn tập test VietTrust-Eval/Swap và VietTrust-Live đã thống nhất; mọi trọng số huấn luyện lại đã lưu kèm hash; cache tách từ của Dev/Test, VietTrust-Live và các phép biến đổi độ bền trên Test đã tạo trên máy (`scripts/presegment.py`, việc D05) và tải lên `viettrust-data`.
2. **Chạy một lần:** một notebook duy nhất `notebooks/kaggle_test_event.ipynb` (mô hình neural) và một script duy nhất `scripts/run_test_event.py` (mô hình cổ điển, I0, I1, end-to-end) chạy mọi mô hình trên mọi tập Test, mô hình neural ở fp32 (không autocast), ghi xác suất/nhãn vào `artifacts/predictions/test_event/` và hash vào `reproducibility/freeze.md` (mục Test event: ngày giờ, commit, hash từng tệp).
3. **Tính số từ dự đoán đã lưu:** mọi metric, bảng, hình tính lại từ tệp dự đoán; được vẽ lại, **không** được huấn luyện lại, chỉnh ngưỡng hay chọn lại mô hình.
4. **Nếu có lỗi code sau khi đã chạy Test:** sửa lỗi tính toán (ví dụ sai công thức metric) thì được tính lại từ dự đoán đã lưu; lỗi làm thay đổi dự đoán thì phải ghi `decisions.md`, coi Test đã bị dùng và mô tả trung thực trong báo cáo.

#### Kiểm tra và điều phối hai lượt

- Chạy `python scripts/run_test_event.py --preflight` tại thư mục repo.
  Lệnh kiểm các tag, SHA-256 và sự hiện diện của tệp nguồn. Lệnh chỉ kiểm
  đường dẫn của corpus Test và không mở nội dung corpus.
- Kiểm thử chung bằng dữ liệu giả. Chọn thư mục mới ngoài đường dẫn
  sự kiện thật. Chạy `python scripts/run_test_event.py --synthetic DIR`.
  Đặt `VIETTRUST_SYNTHETIC_EVENT` trỏ tới cùng thư mục và chạy toàn bộ
  notebook ở chế độ mặc định. Chạy `python scripts/run_test_event.py --synthetic-finalize DIR`
  để kiểm chuỗi lưu dự đoán và tổng hợp.
- Khi hai thành viên đã thống nhất bắt đầu Test và đủ điều kiện ở bước 1,
  chạy script với `--execute` cho lượt classical. Chạy notebook với
  `VIETTRUST_NOTEBOOK_MODE=execute` cho lượt neural trên cùng checkout và
  cùng thư mục riêng tư có quyền ghi. Dùng `VIETTRUST_ROOT` để chỉ tới
  checkout. Notebook chạy CUDA theo mặc định.
- Sau lượt neural, chạy script với `--finalize`. Script kiểm checksum
  của hai lượt trước khi tính kết quả từ dự đoán đã lưu. Ghi ngày giờ,
  commit và SHA-256 từ `event_receipt.json` vào hồ sơ freeze. Thư mục
  sự kiện và dự đoán theo dòng phải nằm ngoài Git.
- Dùng `--score-saved` để tính lại metric E03/E07 khi cần. Lệnh chỉ đọc
  dự đoán đã lưu, kiểm SHA-256 và lưu bảng tính lại trong thư mục sự kiện.
- [Bổ sung biểu đồ reliability Test](reports/model_report/README.md#5-release-evidence-and-supplement)
  từ dự đoán đã niêm phong theo D-126.
- Sau khi `--finalize` ghi `event_receipt.json`, chạy
  `python scripts/export_test_metrics.py --execute` để kiểm checksum toàn
  bộ biên nhận, tính E04 từ dự đoán đã lưu và ghi một lần 6 tệp JSON tổng
  hợp công khai sang `reproducibility/metrics/` (loại trừ toàn bộ `.jsonl`
  theo dòng và từ chối xuất nếu phát hiện khóa hoặc định danh riêng tư).
- Mỗi lượt ghi receipt bắt đầu trước khi gọi bộ dự đoán. Nếu lượt nào
  dừng giữa chừng, giữ thư mục và receipt, rồi xử lý theo bước 4. Không tạo
  một thư mục sự kiện khác để chạy lại.

### 6.4 Đóng gói và triển khai (chuẩn bị G5)

1. R01: build bundle theo [runbook phát hành](WEB_DEPLOYMENT_VI.md). Kiểm `bundle_id` và đối chiếu `card.json` với bảng Test.
2. R03: build và kiểm ảnh local từ commit có tag của bản phát hành. Kiểm `/readyz` trả 200 và chạy Playwright. Dùng `scripts/smoke_test.py` để đối chiếu xác suất CPU với xác suất fp32 đã lưu trên mẫu G4 riêng tư theo SYSTEM_SPEC §8 (sai lệch tuyệt đối ≤ 1e-4, cùng argmax).
3. R04: đưa ảnh lên registry riêng tư và triển khai Azure Container Apps bằng digest. Xác nhận revision phục vụ và bundle đã đánh giá theo [runbook phát hành](WEB_DEPLOYMENT_VI.md).
4. R05: dùng `scripts/load_test.py` với `--expected-bundle` cho bundle của revision đó. Đo trong 5 phút với 2 người dùng đồng thời, gồm `/product/analyze` 50 review. Ghi p50/p95, khởi động lạnh và RSS đỉnh vào `reproducibility/release.md`.
5. Kiểm footer giao diện hiện đúng `bundle_id` của bundle đã đánh giá.
6. R06: quét secret và dữ liệu trên repo và trên image theo đúng digest của revision triển khai. Chạy `pip-audit` trên các phụ thuộc cài trong image. Ghi các giới hạn của phép quét theo [checklist nộp bài](submission_checklist.md#24-g5--đóng-gói-triển-khai-báo-cáo-và-nộp).
7. R07: quay video demo theo DELIVERABLES §6, dùng sản phẩm mẫu tự viết.
8. Rollback = deploy lại digest ảnh trước (bundle và code đi cùng nhau).

---

## 7. Các điểm quyết định và cách xử lý khi có sự cố

| Khi nào | Tín hiệu | Hành động | Ghi ở đâu |
|---|---|---|---|
| Kiểm dữ liệu (G0) | Dữ liệu lệch hash hoặc số | Dừng, không huấn luyện; tìm nguyên nhân (sai commit, giải nén lẫn `__MACOSX`) | `decisions.md` |
| Chuẩn bị môi trường | Không kích hoạt được tín dụng sinh viên | Chọn nơi chạy dự phòng SYSTEM_SPEC §9.2 ngay | `decisions.md` |
| Trước G1 | D10: sàn không cho phép | Bỏ D11, A06, R09; RQ3c "không kiểm tra được"; demo bằng sản phẩm tự viết | `decisions.md`, ROADMAP |
| A03 | Pair F1 vòng hiệu chỉnh < 0,7 | Thảo luận, làm thêm một vòng; vẫn thấp thì báo cáo trung thực như mốc tham chiếu | `agreement.md` |
| N02 | Tổng giờ GPU ước tính vượt hạn mức | Cắt theo thứ tự ML_SPEC §7.5 và §16.7; dùng hạn mức của cả hai tài khoản | `decisions.md` |
| N03 | Một xương sống không nạp được với phiên bản `transformers` đã ghim | Thử phiên bản khác thỏa cả ba; nếu không thể, bỏ xương sống đó khỏi vòng chọn và ghi lý do | `decisions.md` |
| G2a | Không đủ thời gian để chốt G2a và vẫn xong A05 trước hạn nộp | Cắt đúng thứ tự PROJECT_SPEC §5: MatchGate và VietTrust-Swap trước (hoặc để MatchGate ở `display_only`), rồi seed phụ của I2, rồi thu vòng chọn I2 còn một xương sống (PhoBERT-base, hoặc `B*` nếu đã chọn), rồi bỏ I2 và dùng I1 (ML_SPEC §16.7). D-104 giữ đủ phạm vi G2a; mỗi lần cắt mới cần Huy và Minh quyết định và ghi mục mới (D-106) | `decisions.md` |
| N10 | M5 không đạt quy tắc promote | Ứng dụng chạy M4; M5 vẫn được đánh giá ở Test; trả lời RQ1 trung thực | `decisions.md` |
| Trước sự kiện Test | Gán nhãn test chưa xong | Sự kiện Test (E03–E09) vẫn là **một** sự kiện duy nhất (AGENTS quy tắc 10), không tách riêng phần nào. Mặc định chờ A05 xong rồi chạy. Chạy khi A05 chưa xong là phương án cuối, làm mất việc mức Tối thiểu (E07 phần VietTrust-Eval, E08); cần Huy và Minh ghi quyết định trước và báo cáo là việc không hoàn thành ([checklist nộp bài](submission_checklist.md) mục 4). **Không** rút ngắn bằng cách bỏ người gán thứ hai | `decisions.md` |
| N15, N10 | Đo ở N15/N10 thấy vượt ngân sách bộ nhớ/độ trễ | Quyết định **trước G2**: không dùng I2 mà dùng mô hình `simple` của ML_SPEC §16.6 (I1 hoặc I0); không cắt văn bản thêm | `decisions.md` |
| Sau sự kiện Test | Sau Test vẫn chậm trên Azure | Chỉ tối ưu không đổi dự đoán (số luồng, giữ ấm, min-instances khi demo); lượng tử hóa/ONNX là **mô hình mới**, phải đánh giá lại (SYSTEM_SPEC §7), không thay lặng lẽ | `decisions.md` |
| Bất kỳ | Thấy mình đã nhìn vào Dev/Test trước khi được phép | Dừng, ghi lại, coi tập đó đã bị dùng, mô tả trong báo cáo | `decisions.md` |

---

## 8. Kiểm tra cuối trước khi nộp

Đánh dấu cùng [DELIVERABLES §7](DELIVERABLES.md#7-checklist-theo-rubric) và mục 5 của [checklist nộp bài](submission_checklist.md):

- [ ] Đối chiếu báo cáo với bảy bước của đề (PROJECT_SPEC §8). Gắn minh chứng API và triển khai đúng bundle vào gói báo cáo W04 theo [chỉ mục Model report](reports/model_report/README.md#5-release-evidence-and-supplement).
- [ ] Mô hình cuối được so với M0–M3, với hai xương sống còn lại và với 71,56/73,49 của tác giả (nêu khác giao thức).
- [ ] RQ1 trả lời bằng cả hai chế độ CV, đối chứng mô tả xáo và Test.
- [ ] Mọi số trong báo cáo, slide, trang Mô hình truy được về run ID và commit; không có số "ước lượng" thay cho số đo.
- [ ] `bundle_id` trên web = bundle trong báo cáo; trang Mô hình nêu giấy phép xương sống.
- [ ] R06 xác nhận Git không chứa dữ liệu riêng tư, nhãn, dự đoán, trọng số hoặc secret. Image triển khai chỉ chứa trọng số thuộc bundle đã duyệt và không có dữ liệu riêng tư, nhãn, dự đoán hoặc secret.
- [ ] Không có câu khẳng định "phát hiện review giả", không có điểm sản phẩm.
- [ ] Phụ lục khai báo công cụ AI.
- [ ] Video demo dự phòng và chạy local đã diễn tập.

---

## 9. Phụ lục

### 9.1 Lệnh hay dùng

```bash
pip install -r requirements.lock -e ".[ml,serve,dev]" --only-binary=:all: --no-binary=py-vncorenlp  # D02 CPU/CI; ngoại lệ nguồn duy nhất D-53
pip install -r requirements-cuda.lock                                                               # D-112 CUDA chung (torch==2.15.0+cu132) trong .venv-gpu
ruff check . && mypy src && pytest -q -m "not data and not java and not slow and not network"   # trước khi mở PR (CI chạy lệnh này cùng kiểm web bên dưới)
node --test tests/web/contract.test.mjs tests/web/controller.test.mjs tests/web/product.test.mjs  # test hành vi giao diện web (chạy trong CI)
pytest -q -m data                           # test trên dữ liệu thật (chỉ máy có data/)
pytest -q -m java                           # test tách từ thật (cần Java 17)
python -X utf8 -I scripts/validate_docs.py .     # kiểm tài liệu
python -X utf8 -I scripts/make_folds.py data/raw/vispamdetection <thư-mục-tạm> <thư-mục-tạm>/folds.md   # D04 (nhóm tự viết lại): chỉ ghi ra thư mục tạm, so hash với reproducibility/folds.md; không ghi vào data/manifests/
python -X utf8 -I scripts/data_audit.py ...      # đã lưu trữ ở tag archive/pre-rollback-e13f25d (audit, EDA, kho Extra); lệnh đầy đủ ở docs/data/DATA_UPGRADE_VI.md §15, §17
python -m build                             # tạo wheel cho Kaggle
```

Chạy API B04 bằng [lệnh PowerShell trong WEB_DEPLOYMENT_VI](WEB_DEPLOYMENT_VI.md#22-khởi-chạy-thủ-công-bằng-powershell) với `VIETTRUST_BUNDLE_MODE=legacy`. Lệnh này chọn bundle M1 hiện hành và áp dụng cấu hình log/proxy của D-89.

### 9.2 Chỉ mục việc theo tuần

**Thứ tự việc theo người.** Không có hạn theo tuần (D-106); hạn duy nhất ở [checklist nộp bài](submission_checklist.md). Bảng xếp theo thứ tự gate; ba dòng đầu đã xong và giữ làm lịch sử. Phạm vi việc, người làm và điều kiện xong vẫn theo ROADMAP; trạng thái thực hiện và bằng chứng nằm trong [PROJECT_STATUS](PROJECT_STATUS.md). Cột cuối nêu đầu ra của nhóm, không tự xác nhận gate đã đạt. Bản lịch trước điều chỉnh còn trong lịch sử Git.

| Giai đoạn | Huy (SV1) | Minh (SV2) | Hai người cùng làm | Phải có trước khi qua bước sau |
|---|---|---|---|---|
| Khởi động (đã xong) | D01, D13; D14 đã chạy theo phạm vi được yêu cầu | D08, D09, D10, D11 đã có bằng chứng thu thập | A01 | Dữ liệu, facts và manifest theo các bằng chứng có ngày trong ROADMAP; mã làm sớm được xử lý theo rollback |
| Chuẩn bị G0 (đã xong) | D03 bộ nạp dữ liệu và nhóm sản phẩm; D04 script chia fold, chạy vào thư mục tạm và so với hash đã đóng băng; bắt đầu B01 | D02 khung repo, phụ thuộc, CI (làm đầu tuần, vì mọi việc code cần nó); A02 công cụ gán nhãn | Quyết D-38; mỗi người cài Label Studio; xác minh tài khoản Kaggle | CI xanh trên `main`; test dữ liệu thật khớp DATA_SPEC; bốn hash fold trùng `folds.md`; năm câu tự viết đi qua Label Studio đúng định dạng |
| G0, G1 (đã xong) | Xong B01; B02, B03; D06 notebook EDA; N01, N02; D07 nếu kịp | D05 tiền xử lý; B07 (IB, I0); B04, B05, B11; B08 nếu kịp | A03 vòng hiệu chỉnh; bắt đầu A04; B06 báo cáo tiến độ 1 | G0 và G1: hình EDA, bảng M0–M3 và M1c, I0 trên UIT Dev, thời gian ba xương sống, URL Azure công khai |
| Trước G2a | N03 chọn xương sống; D07 nếu chưa xong | N13, N14, B09; B08 nếu chưa xong | B12; xong A04 | `B*` ghi trong `decisions.md`; test fixture xanh; κ tập dev |
| G2a | N04, N05 | B10, N15, N19 | N20 (tag `insight-freeze`); sau tag mới bắt đầu A05 | Tag `insight-freeze`; demo sản phẩm mẫu ra báo cáo |
| Trước G2 | N06, N07, N08, N17, N18; N09, N16 nếu còn thời gian | Hỗ trợ chạy Kaggle; chuẩn bị bundle và Docker cho G3–G5 | A05 | Bảng M5 hai chế độ CV; đối chứng mô tả xáo có khoảng tin cậy |
| G2 | — | — | N10, N11 (tag `design-freeze`), N12; xong A05; sau tag mới bắt đầu A06 | Tag `design-freeze`; báo cáo tiến độ 2; κ tập test |
| G3, G4 | E01, E02, E03, E04, E05 | E07, E09 | E08; xong A06 trước sự kiện Test | Dự đoán Test và hash; bảng kết quả cuối; không chạy lại Test |
| Chuẩn bị G5 | R06 | R01, R02, R03, R04, R05, R08, R09; R10 nếu còn thời gian | E06, R07 | URL công khai chạy đúng bundle đã đánh giá |
| G5 | — | — | W01, W02, W03, W04 | Nộp đủ năm sản phẩm trước hạn |

T00 đã xong ngày 18/10/2026. `scripts/validate_docs.py` kiểm rằng bảng trên có đủ mọi mã việc của ROADMAP trừ T00; không có mã lạ.

Trạng thái hoàn thành và bằng chứng theo từng phần việc nằm ở [PROJECT_STATUS](PROJECT_STATUS.md).

Nếu không đủ thời gian trước hạn nộp: cắt theo thứ tự của PROJECT_SPEC §5, ghi quyết định trước khi đổi việc và không bao giờ cắt M5 ([checklist nộp bài](submission_checklist.md) mục 4).
