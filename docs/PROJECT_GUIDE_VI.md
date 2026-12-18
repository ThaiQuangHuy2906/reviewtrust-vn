# Hướng dẫn toàn cảnh dự án VietTrust

**Phiên bản hợp đồng:** 4.2.0 · **Ngày hợp đồng:** 23/10/2026 · **Dành cho:** mọi thành viên và người đọc mới.

**Đầu mối trạng thái và vận hành hiện hành:** xem [PROJECT_STATUS](PROJECT_STATUS.md) (kết quả G4 đã niêm phong, triển khai `release-2` công khai và việc còn mở), [checklist nộp bài](submission_checklist.md) và [hướng dẫn Web App & Azure](WEB_DEPLOYMENT_VI.md). Thứ tự việc theo người nằm ở [IMPLEMENTATION_PLAN mục 9.2](IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).

Tài liệu này giải thích *dự án làm gì, vì sao làm vậy, làm theo thứ tự nào và khi nào thì xong*. Nó không thay thế các tệp đặc tả: khi cần quy tắc chính xác, mỗi mục đều chỉ tới đúng chỗ trong `PROJECT_SPEC`, `DATA_SPEC`, `ML_SPEC`, `SYSTEM_SPEC`. Nếu tài liệu này và đặc tả nói khác nhau, **đặc tả đúng**.

---

## 1. Dự án trong một phút

- **Sản phẩm (VietTrust):** người dùng đưa vào một sản phẩm (tên, danh mục, mô tả nếu có) và các review của nó; hệ thống trả về **báo cáo sản phẩm**: điểm mạnh, điểm yếu theo từng khía cạnh (pin, màn hình, giá…), mỗi nhận định kèm review làm bằng chứng; phần dịch vụ/người bán tách riêng; thống kê review bị để riêng và lý do.
- **Sáu khâu:** ReviewGuard (phân loại spam) → Định tuyến → ReviewInsight (khía cạnh + cảm xúc) → MatchGate (review có khớp sản phẩm không) → Tổng hợp → Dashboard.
- **Trọng tâm học máy:** ReviewGuard — phân loại review vào 4 loại của ViSpamReviews: bình thường (`NO-SPAM`), review giả (`SPAM-1`), chỉ nói về shop/giao hàng (`SPAM-2`), không phải review (`SPAM-3`); điểm mới là ReviewGuard **nhận biết ngữ cảnh sản phẩm**: mô hình đề xuất **ContextTrust (M5)** đọc review cùng mô tả và danh mục sản phẩm. Xương sống mạnh nhất được chọn bằng một vòng so sánh PhoBERT-base, ViSoBERT và BamiBERT.
- **Dữ liệu:** hai bộ công khai — ViSpamReviews v2 (19.836 review Shopee/Tiki có nhãn spam) cho ReviewGuard, UIT-ViSD4SA (11.122 bình luận điện thoại có nhãn khía cạnh) cho ReviewInsight — và hai bộ nhóm tự làm: VietTrust-Eval (386 review của 40 sản phẩm, nhóm tự gán nhãn khía cạnh và nhãn khớp sản phẩm, kèm 386 cặp ghép chéo VietTrust-Swap) để kiểm tra trong miền và end-to-end; VietTrust-Live (review mới năm 2025–2026 nhóm tự thu thập qua giao diện công khai của Tiki sau khi kiểm tra điều khoản; giới hạn 300 review, đã thu 215 review của 20 sản phẩm qua v1 và v3) để kiểm tra mô hình trên review đời thực, kèm 167 review cũ của ViSpamReviews (VietTrust-Anchor) nhóm gán nhãn lại cùng lượt để tách độ lệch người gán khỏi độ lệch thời gian. Ngoài ra có một kho phát triển **không nhãn** VietTrust-Extra v1 (Tiki, Thế Giới Di Động, Hoàng Hà Mobile; D-40 đến D-45) chỉ dùng để chọn ứng viên gán nhãn và cho các nghiên cứu "thêm dữ liệu" sau này — không bao giờ là tập Test.
- **Điểm khoa học chính:** (1) ngữ cảnh sản phẩm *thật sự giúp* hay mô hình chỉ *ghi nhớ sản phẩm* (99,3% review Test thuộc sản phẩm đã có trong Train); (2) lọc spam có làm báo cáo sản phẩm *trung thực hơn* không, so với không lọc và với lọc "hoàn hảo" bằng nhãn thật.
- **Sản phẩm phần mềm:** web tiếng Việt + REST API trên Azure Container Apps (D-93): phân tích sản phẩm (dán review, tải CSV hoặc nhập từ link sản phẩm), kiểm tra một review (xác suất + từ ảnh hưởng).
- **Năm câu hỏi nghiên cứu** (PROJECT_SPEC §4): RQ1 ngữ cảnh sản phẩm có giúp thật hay chỉ ghi nhớ sản phẩm (câu hỏi chính); RQ2 mô hình nào tốt nhất (cổ điển, PhoBERT, ViSoBERT, BamiBERT) và cách xử lý mất cân bằng; RQ3 độ tin cậy (xác suất, review không dấu, review mới); RQ4 mô hình khía cạnh chuyển sang review sàn; RQ5 lọc spam và MatchGate có làm báo cáo đúng hơn không.
- **Ba mức phạm vi:** Tối thiểu (bắt buộc), Mục tiêu (kế hoạch chính), Mở rộng (chỉ khi dư thời gian) — xem PROJECT_SPEC §5 và cột Mức trong [ROADMAP](ROADMAP.md).
- **Nộp cuối kỳ:** báo cáo PDF, mã nguồn, mô hình, slide, đường dẫn web (xem [DELIVERABLES](DELIVERABLES.md)).

VietTrust là công cụ **hỗ trợ đọc review**, không phải máy phát hiện nói dối và không chấm điểm sản phẩm. Mọi chữ trong báo cáo và giao diện phải giữ tinh thần đó.

---

## 2. Bản đồ tài liệu: cần gì thì đọc file nào

| Bạn cần… | Đọc |
|---|---|
| Hiểu tổng thể, khái niệm, quy tắc vàng | Tài liệu này |
| Việc cụ thể tuần này, ai làm, thế nào là xong | [ROADMAP](ROADMAP.md) |
| Làm từng việc thế nào: file, hàm, test, lệnh, câu lệnh cho AI, quy trình chốt và Test | [IMPLEMENTATION_PLAN](IMPLEMENTATION_PLAN.md) |
| Tên gọi, mục tiêu, câu hỏi nghiên cứu, quy tắc định tuyến và tổng hợp, mốc thời gian, quyết định đã chốt | [PROJECT_SPEC](PROJECT_SPEC.md) |
| Số liệu ba bộ dữ liệu, cột, cách tải, rò rỉ, tiền xử lý, gán nhãn | [DATA_SPEC](DATA_SPEC.md) |
| Mô hình, cách chia fold, chọn siêu tham số, hiệu chỉnh, Test, đánh giá end-to-end | [ML_SPEC](ML_SPEC.md) |
| API, giao diện, dashboard, bảo mật, kiểm thử, triển khai | [SYSTEM_SPEC](SYSTEM_SPEC.md) |
| Báo cáo, slide, demo, checklist chấm điểm | [DELIVERABLES](DELIVERABLES.md) |
| Nguồn trích dẫn và những gì đã được kiểm chứng | [REFERENCES](REFERENCES.md) |
| Cách làm việc nhóm với Git | [CONTRIBUTING](../CONTRIBUTING.md) |
| Đề cương tuần 3 đã nộp | [proposal/](proposal/README.md) |
| Cách gán nhãn VietTrust-Eval | [annotation/HUONG_DAN_GAN_NHAN.md](annotation/HUONG_DAN_GAN_NHAN.md) |
| Mỗi bộ dữ liệu nằm ở đâu, vai trò gì, lấy về máy thế nào | [data/README.md](../data/README.md#dataset-catalog) (danh mục dataset) và [data/DATASET_CARDS.md](data/DATASET_CARDS.md) |
| Báo cáo đợt nâng cấp dữ liệu 24–25/10/2026 | [data/DATA_UPGRADE_VI.md](data/DATA_UPGRADE_VI.md) |
| Báo cáo về dữ liệu (tiếng Anh, đã nộp) | [reports/data_report/README.md](reports/data_report/README.md) |
| Báo cáo mô hình cuối kỳ (`02-model-report.pdf`, tiếng Anh) | [reports/model_report/README.md](reports/model_report/README.md) |
| Phân tích lỗi hậu Test (E06) & nghiên cứu phụ M1 | [reports/E06_ERROR_ANALYSIS_VI.md](reports/E06_ERROR_ANALYSIS_VI.md), [reports/M1_CASE_STUDY_VI.md](reports/M1_CASE_STUDY_VI.md) |
| Chạy Web App local, build bundle `M4 + I2`, Docker và Azure | [WEB_DEPLOYMENT_VI.md](WEB_DEPLOYMENT_VI.md) |
| Slide trình chiếu bảo vệ và các bản xuất PDF/PPTX | [presentation/README.md](../presentation/README.md) |
| Môi trường GPU local / Kaggle và tiền xử lý D05 | [LOCAL_GPU_VI.md](LOCAL_GPU_VI.md), [PREPROCESSING_VI.md](PREPROCESSING_VI.md) |
| Quy tắc viết tiếng Anh theo ASD-STE100 và thuật ngữ | [writing/STE_POLICY_VI.md](writing/STE_POLICY_VI.md), [writing/IT_TERMINOLOGY.md](writing/IT_TERMINOLOGY.md) |
| Ý tưởng VietTrust được gộp vào thế nào | [history/MERGE_v3.0.0_VI.md](history/MERGE_v3.0.0_VI.md) |
| Vì sao thiết kế hiện tại khác bản cũ | [history/REVIEW_v2.0.0_VI.md](history/REVIEW_v2.0.0_VI.md) và [CHANGELOG](../CHANGELOG.md) |

---

## 3. Bài toán và dữ liệu — những điều phải nhớ

### 3.1 Bốn nhãn spam (ReviewGuard)

| Nhãn | Nghĩa | Ví dụ điển hình (Train) | VietTrust xử lý thế nào |
|---|---|---|---|
| `NO-SPAM` | Review thật về sản phẩm | Nhận xét chất lượng, kích cỡ, mùi vị | Đưa vào phân tích khía cạnh |
| `SPAM-1` | Review giả, đánh lừa người mua | Lời khen khuôn mẫu; đoạn chép từ trang mô tả | "Cần thận trọng": đếm, không làm bằng chứng |
| `SPAM-2` | Chỉ nói về thương hiệu, shop, giao hàng | "Giao hàng nhanh, đóng gói cẩn thận, ủng hộ shop" | Phần "Dịch vụ và người bán" (có thể hoàn toàn trung thực) |
| `SPAM-3` | Không phải review | Ký tự loạn, chuỗi emoji, quảng cáo, một chữ cho có | "Cần thận trọng": đếm, không làm bằng chứng |

Ba người gán nhãn, lấy đa số; độ đồng thuận κ = 0,68. Nghĩa là ngay cả con người cũng không đồng ý hoàn toàn — **không bao giờ tự sửa nhãn**. Khi mô hình phân vân (`MIXED_EVIDENCE`), review vào nhóm "Chưa rõ ràng", cũng không làm bằng chứng.

### 3.2 Năm sự thật về ViSpamReviews (đã kiểm trên file thật)

1. **Tải được công khai** từ GitHub của tác giả (commit `01a965c`). Kiểm tra SHA-256 trước khi dùng ([DATA_SPEC §2](DATA_SPEC.md#2-acquisition-and-fingerprints)).
2. **Tập chuẩn là bản tiền xử lý của tác giả: 14.284 / 1.589 / 3.963 dòng.** File thô có 19.870 dòng; 34 dòng bị loại vì chỉ toàn stopword. Mô hình của nhóm vẫn đọc **văn bản gốc** (`comment`, `description`, `category`) của chính các dòng đó, không dùng cột `clean_*`.
3. **Cực kỳ mất cân bằng:** `SPAM-1` chỉ có 211 mẫu Train, 17 Dev, 54 Test. Đoán toàn `NO-SPAM` được 73,45% accuracy nhưng macro-F1 chỉ 21,17% → **không bao giờ dùng accuracy để chọn mô hình**.
4. **Sản phẩm lặp lại:** 99,3% dòng Test thuộc sản phẩm đã có trong Train; mỗi mô tả gần như ứng với đúng một sản phẩm. → Cần **CV theo nhóm sản phẩm**.
5. **Lối tắt:** trong Train, Shopee có 27,3% `SPAM-3`, Tiki chỉ 5,3% → không dùng nền tảng làm đặc trưng. Ngược lại có một tín hiệu tốt: 10,4% review `SPAM-1` có hơn 80% n-gram 5 ký tự xuất hiện trong mô tả sản phẩm (0,02% ở `NO-SPAM`).

### 3.3 Dữ liệu khía cạnh (ReviewInsight)

1. **ViSpamReviews không có nhãn khía cạnh**, nên ReviewInsight học từ **UIT-ViSD4SA**: 11.122 bình luận về điện thoại, 35.396 đoạn (span) được gán `KHÍA_CẠNH#CỰC`, 10 khía cạnh (`SCREEN, CAMERA, FEATURES, BATTERY, PERFORMANCE, STORAGE, DESIGN, PRICE, GENERAL, SER&ACC`) × 3 cực (tích cực, trung tính, tiêu cực). Một bình luận có thể vừa khen vừa chê cùng một khía cạnh (515 bình luận Train như vậy).
2. **Không dùng UIT-ViSFD**: hai bộ chung 10.093 bình luận nhưng chỉ 5.398 có bản nằm ở tập cùng tên; gộp lại là đưa dữ liệu Test vào huấn luyện ([DATA_SPEC §13.3](DATA_SPEC.md#133-why-uit-visd4sa-and-not-uit-visfd)).
3. **Lệch miền:** UIT-ViSD4SA là phản hồi điện thoại ở một nhà bán lẻ; VietTrust đọc review Shopee/Tiki của nhiều loại sản phẩm. Vì vậy nhóm tự gán nhãn **VietTrust-Eval**: toàn bộ 386 review Train của 40 sản phẩm thuộc danh mục "Điện Thoai - Máy Tính" (đã rút mẫu cố định, seed 2026; 10 sản phẩm dev, 30 sản phẩm test) ([DATA_SPEC §14](DATA_SPEC.md#14-in-domain-evaluation-set-viettrust-eval)).
4. Các review này **vẫn có nhãn spam gốc** → dùng làm "oracle" để biết bộ lọc hoàn hảo sẽ cho báo cáo tốt đến đâu.
5. Hai người gán nhãn **độc lập, không xem nhãn spam hay dự đoán**, tính κ rồi mới thống nhất. Tập test chỉ gán nhãn **sau khi chốt thiết kế**, để không lựa chọn nào bị ảnh hưởng bởi nhãn test.
6. **Review sai sản phẩm** (ví dụ khen "màn hình 4K" trên trang tai nghe) không phải một nhãn của ViSpamReviews, và `p_NO` không phải xác suất "đúng sản phẩm". Vì vậy mỗi review còn được gán nhãn khớp sản phẩm `MATCH` / `MISMATCH` / `NONE`, và mỗi review được **ghép chéo** với một sản phẩm khác cùng tập (**VietTrust-Swap**, seed 2027) rồi gán lại nhãn đó. Bộ kiểm tra quy tắc **MatchGate** được đo trên hai tập này (RQ5b) ([DATA_SPEC §14.6](DATA_SPEC.md#146-viettrust-swap-controlled-product-mismatch-pairs)). Ghép chéo chỉ là stress test, không đo tần suất review sai sản phẩm ngoài thực tế.

---

## 4. Bức tranh toàn cảnh

```mermaid
flowchart LR
    P[Sản phẩm + danh sách review] --> G[ReviewGuard<br/>M4 hoặc M5 ContextTrust]
    G --> R{routing_v1}
    R -->|NO_SPAM_TOP| I[ReviewInsight<br/>khía cạnh + cảm xúc + mệnh đề bằng chứng]
    R -->|SPAM-2| S[Phần dịch vụ / người bán<br/>ReviewInsight chỉ lấy SER&ACC]
    R -->|SPAM-1, SPAM-3| F[Cần thận trọng: chỉ đếm]
    R -->|MIXED_EVIDENCE| U[Chưa rõ ràng: chỉ đếm]
    I --> M{MatchGate<br/>relevance_v1}
    M -->|MATCH / UNCERTAIN| A[aggregate_v1<br/>nhận định khi ≥ 2 review, kèm bằng chứng]
    M -->|MISMATCH| W[Có thể nói về sản phẩm khác: chỉ đếm]
    S --> D[Dashboard báo cáo sản phẩm]
    F --> D
    U --> D
    W --> D
    A --> D
```

Phía nghiên cứu chạy song song ba nhánh:

```mermaid
flowchart LR
    A[ViSpamReviews<br/>kiểm hash] --> C[Fold manifests] --> E[M0–M3, M1c CPU]
    C --> F[M4, M5, R1<br/>CUDA: Kaggle hoặc local]
    B[UIT-ViSD4SA<br/>kiểm hash] --> H[I0 lexicon, I1 CPU, I2 GPU]
    V[VietTrust-Eval<br/>gán nhãn 2 người] --> H
    E --> Z[Chốt thiết kế G2]
    F --> Z
    H --> Z
    Z --> T[Dev: nhiệt độ T → Test một lần<br/>4 tập Test]
    T --> X[End-to-end P0/P_rand/P1/P*, P1+R]
    T --> K[Bundle → Docker → Azure Container Apps]
    X --> L[Báo cáo, slide, demo]
    K --> L
```

**Ứng dụng web được làm song song với nghiên cứu:** G1 có bản chạy thử trang Kiểm tra một review với M1, G2a có trang Phân tích sản phẩm với M1 + I0; sau đó thay bằng mô hình tốt nhất (PROJECT_SPEC §10).

---

## 5. Từng giai đoạn từ đầu đến cuối

Mỗi giai đoạn có: mục tiêu → việc làm → đầu ra → "xong khi". Danh sách việc chi tiết có mã số nằm trong [ROADMAP](ROADMAP.md).

Các giai đoạn ở đây trùng với các mốc của ROADMAP (giai đoạn 1 là Mốc 1, giai đoạn 2b là Mốc 2b, …). Gán nhãn (Mốc 1b) chạy song song: tập dev trước G2a, tập test sau G2a. Dự án không có hạn theo tuần; hạn duy nhất là lần nộp cuối kỳ trong [checklist nộp bài](submission_checklist.md) (D-106). Bảng việc theo giai đoạn và theo người: [ROADMAP — Bảng giai đoạn và phân công](ROADMAP.md#bảng-giai-đoạn-và-phân-công).

### Giai đoạn 0 — Đề cương

- **Mục tiêu:** thầy duyệt đề tài.
- **Đầu ra:** `docs/proposal/VietTrust_Proposal.pdf` (và bản tiếng Anh; đã hoàn chỉnh, gồm thông tin nhóm — xem [proposal/README](proposal/README.md)).
- **Xong khi:** đã nộp và nhận phản hồi.

### Giai đoạn 1 — Dữ liệu (G0)

Nhóm đã nghiệm thu G0 ngày 21/11/2026 (D-103) theo điều kiện trong PROJECT_SPEC §10.

Bốn manifest đã đóng băng. Khi kiểm lại hoặc dùng máy mới, theo [data/README bước 4](../data/README.md); chỉ tái lập vào thư mục tạm và không ghi đè bản gốc.

- **Mục tiêu:** có dữ liệu đúng, kiểm chứng được, chia fold một lần và dùng mãi.
- **Việc làm:** tải ViSpamReviews theo commit và UIT-ViSD4SA; chạy `scripts/data_facts.py` và `scripts/insight_data_facts.py`, so với hai tệp facts trong `reproducibility/`; sinh manifest VietTrust-Eval (riêng tư) và kiểm hash; viết bộ nạp dữ liệu trong `src/reviewtrust/data/`; tạo 4 fold manifest (`cv5_row`, `cv3_row`, `gcv5_product`, `gcv3_product`) bằng đúng phiên bản scikit-learn đã ghim ([ML_SPEC §5.1](ML_SPEC.md#51-frozen-fold-manifests-train-only)); EDA **chỉ trên Train** ([DATA_SPEC §8](DATA_SPEC.md#8-train-only-exploratory-facts)).
- **Song song:** thống nhất [hướng dẫn gán nhãn](annotation/HUONG_DAN_GAN_NHAN.md) (A01), làm công cụ gán nhãn che nhãn spam, vòng hiệu chỉnh 50 bình luận, gán nhãn tập dev của VietTrust-Eval.
- **Xong khi:** số liệu khớp DATA_SPEC; fold đã chốt và ghi hash vào `reproducibility/`.

### Giai đoạn 2 — Baseline và web đầu tiên (G1, báo cáo tiến độ 1)

- **Mục tiêu:** có kết quả thật đầu tiên và một ứng dụng chạy được.
- **Việc làm:** tiền xử lý `project_light_v2` (D-38) + tách từ VnCoreNLP; M0, M1, M1w, M2, M2w, M3 trên `cv5_row` và `gcv5_product`; chọn `C` theo quy tắc; M1c; đo thời gian một epoch của ba xương sống trên Kaggle; IB và I0 trên UIT-ViSD4SA Dev; FastAPI + trang Kiểm tra một review với M1, triển khai thử lên Azure Container Apps (B11, D-93); kiểm tra điều khoản của sàn cho VietTrust-Live (đã xong 23/10/2026, D10); viết test cho metric và API.
- **Đầu ra:** bảng kết quả baseline, ứng dụng chạy local, **báo cáo tiến độ 1**.
- **Xong khi:** CI xanh, trang Kiểm tra một review chạy, bảng baseline có đủ F1 từng lớp.

### Giai đoạn 2b — Quy tắc, ReviewInsight và báo cáo sản phẩm (G2a)

- **Việc làm:** I1; I2 so ba xương sống trên UIT-ViSD4SA Dev; chọn ReviewInsight chạy thật trên VietTrust-Eval dev; module định tuyến, MatchGate và tổng hợp với fixture G1–G14, A1–A5; trang Phân tích sản phẩm (M1 + I0); **chốt G2a** (tag `insight-freeze`).
- **Xong khi:** ứng dụng trả báo cáo cho một sản phẩm mẫu; tag `insight-freeze` có commit hash. Từ đây được gán nhãn tập test VietTrust-Eval.

### Giai đoạn 3 — Mô hình neural ReviewGuard (G2, báo cáo tiến độ 2)

- **Mục tiêu:** trả lời RQ2 và RQ1 bằng bằng chứng CV.
- **Việc làm (CUDA trên Kaggle hoặc local):** đo thời gian một epoch trên GPU sẽ chạy; **vòng chọn xương sống**: PhoBERT-base, ViSoBERT, BamiBERT × 3 learning rate trên `cv3_row` → chọn `B*`; M4 trên `B*` chạy seed 13 và 2026 → thử loss L1, L2; M4 trên `gcv3_product`; M5 trên `B*` chọn learning rate riêng, chạy cả hai cách chia và đối chứng mô tả xáo (bắt buộc, không bao giờ cắt); I2 làm ở giai đoạn 2b. Theo đúng ngân sách 86 + 11 = 97 lần huấn luyện (mức Mục tiêu; mức Tối thiểu 80, chưa tính I2) và thứ tự cắt giảm ([ML_SPEC §7.5](ML_SPEC.md#75-run-budget), [§16.7](ML_SPEC.md#167-budget)).
- **Quyết định:** có đưa M5 vào ứng dụng không (ML_SPEC §7.4).
- **Đầu ra:** bảng CV hai chế độ kèm khoảng tin cậy bootstrap, kết quả loss study, **báo cáo tiến độ 2**, bản ghi **chốt thiết kế (G2)** kèm commit hash.
- **Xong khi:** mọi thứ trong danh sách freeze của ML_SPEC §9 đã ghi lại.

### Giai đoạn 4 — Hiệu chỉnh và Test (G3–G4)

- **Mục tiêu:** con số cuối cùng, trung thực.
- **Việc làm:** (tập test VietTrust-Eval đã gán sau G2a); gán nhãn spam VietTrust-Live cùng VietTrust-Anchor; huấn luyện lại trên toàn bộ Train với số epoch đã chốt; chạy Dev một lần → học nhiệt độ `T`; chạy **Test đúng một lần** cho mọi tập Test (ViSpamReviews, UIT-ViSD4SA, VietTrust-Eval test, VietTrust-Live); đánh giá end-to-end P0/P_rand/P1/P*, P1+R và MatchGate (RQ5, việc E08–E09); bootstrap theo cụm sản phẩm; phân tích lỗi; robustness (bỏ dấu, teencode…).
- **Xong khi:** dự đoán Test đã lưu; mọi bảng trong báo cáo được sinh từ file đó.

### Giai đoạn 5 — Đóng gói và triển khai (chuẩn bị G5; G5 qua sau khi đã diễn tập demo)

- **Việc làm:** tạo bundle (`safetensors` + ReviewInsight + `aggregation.json` + tokenizer + segmenter + `calibration.json` + `manifest.json`); hoàn thiện dashboard; Docker (Python 3.11 + Java); deploy Azure Container Apps; đo p50/p95 (cả báo cáo 50 review), thời gian khởi động; quét dữ liệu/secret; quay video demo dự phòng.
- **Xong khi:** `bundle_id` trên web trùng với bundle trong báo cáo; checklist SYSTEM_SPEC §10 đã tick hết.

### Giai đoạn 6 — Báo cáo, slide, nộp và bảo vệ (G5)

- Theo dàn ý, checklist và câu hỏi phản biện trong [DELIVERABLES](DELIVERABLES.md). Nộp đủ năm sản phẩm trước hạn trong [checklist nộp bài](submission_checklist.md).

---

## 6. Các khái niệm quan trọng, giải thích dễ hiểu

| Khái niệm | Hiểu đơn giản | Vì sao quan trọng ở đây |
|---|---|---|
| **Macro-F1** | Tính F1 riêng từng lớp rồi lấy trung bình, lớp nào cũng nặng như nhau | Lớp hiếm `SPAM-1` được tính ngang lớp lớn; tránh "đoán toàn NO-SPAM vẫn điểm cao" |
| **Micro-F1 theo cặp** | Đếm chung mọi cặp `KHÍA_CẠNH#CỰC` đúng/sai trên toàn tập rồi tính F1 | Độ đo chính của ReviewInsight, ổn định hơn khi có khía cạnh rất hiếm (`STORAGE`) |
| **Train / Dev / Test** | Train để học; Dev để hiệu chỉnh xác suất (1 lần); Test để chấm cuối (1 lần) | Dùng Test nhiều lần = tự lừa mình. Dev ViSpamReviews chỉ có 17 `SPAM-1` nên không dùng để chọn mô hình |
| **Cross-validation (CV)** | Chia Train thành k phần, lần lượt học trên k−1 phần, chấm phần còn lại | Cách chọn mô hình và siêu tham số mà không đụng Dev/Test |
| **CV theo nhóm sản phẩm** | Mọi review của một sản phẩm nằm cùng một fold | Đo được khả năng dùng cho **sản phẩm mới**; lật tẩy việc mô hình "học thuộc" sản phẩm |
| **Dự đoán out-of-fold (OOF)** | Dự đoán cho một dòng bằng mô hình không học dòng đó | Dùng cho VietTrust-Eval: sản phẩm được dự đoán bởi mô hình chưa từng thấy nó |
| **Rò rỉ dữ liệu (leakage)** | Thông tin của phần chấm điểm lọt vào lúc học | Ví dụ: fit TF-IDF trên toàn Train trước khi chia fold; gộp UIT-ViSFD với UIT-ViSD4SA |
| **Tách từ (word segmentation)** | "điện thoại" là một từ gồm hai âm tiết → `điện_thoại` | PhoBERT được huấn luyện trên văn bản đã tách từ bằng RDRSegmenter, nên đầu vào phải tách giống vậy; ViSoBERT và BamiBERT đọc văn bản thô |
| **Xương sống (backbone)** | Mô hình ngôn ngữ đã huấn luyện sẵn, ta tinh chỉnh thêm cho bài toán | Ba ứng viên: **PhoBERT-base** (chuẩn, tác giả dùng), **ViSoBERT** (học trên văn bản mạng xã hội: teencode, emoji, không dấu; điểm công bố cao nhất trên ViSpamReviews), **BamiBERT** (mới nhất, 2026). Chọn bằng CV, không chọn theo cảm tính |
| **Phân loại đa nhãn** | Mỗi review có thể có nhiều nhãn cùng lúc (30 câu hỏi có/không) | "Pin tốt nhưng camera kém" = `BATTERY#POSITIVE` + `CAMERA#NEGATIVE` |
| **Mất cân bằng lớp** | Lớp này nhiều gấp 50 lần lớp kia | So sánh 5 cách: CE, trọng số balanced, trọng số căn bậc hai, Focal Loss, Logit Adjustment |
| **Calibration (hiệu chỉnh)** | Khi mô hình nói "80%", thực tế đúng khoảng 80% số lần | Ta hiển thị xác suất cho người dùng nên nó phải đáng tin; dùng temperature scaling trên Dev |
| **`MIXED_EVIDENCE`** | `NO-SPAM` cao nhất nhưng tổng 3 lớp spam > 50% | Tránh hiện chữ "bình thường" màu xanh cạnh con số "60% spam"; review vào nhóm "Chưa rõ ràng" |
| **Định tuyến (routing)** | Quy tắc cố định đưa mỗi review vào 1 trong 4 nhóm theo ReviewGuard (MatchGate có thể chuyển review từ nhóm sản phẩm sang nhóm thứ năm) | Không xóa review nào; mọi nhóm đều được đếm và xem lại được |
| **MatchGate** | Quy tắc cố định kiểm tra review trong nhóm sản phẩm có nói về đúng loại sản phẩm không (dựa trên danh sách loại sản phẩm và khía cạnh mà loại đó có thể có) | Chỉ để riêng review khi có mâu thuẫn rõ ("màn hình 4K" cho tai nghe) — thành nhóm thứ năm "có thể nói về sản phẩm khác"; không đổi nhãn spam, không phải kết luận gian lận |
| **Ghép chéo (VietTrust-Swap)** | Gắn review của sản phẩm A vào sản phẩm B cùng tập rồi cho người gán nhãn xem có khớp không | Tạo đủ ví dụ sai sản phẩm để đo MatchGate; chỉ là stress test, không đo tần suất thật |
| **Nhận định (claim)** | "Pin: 3/4 review khen" — chỉ hiện khi ít nhất 2 review nói cùng ý | Không bịa ưu/nhược điểm từ một review lẻ; không có điểm số sản phẩm |
| **Mệnh đề bằng chứng** | Đoạn câu trong review nói lên nhận định đó | Khác với **giải thích theo từ** (occlusion): cái sau nói từ nào làm mô hình spam đổi xác suất |
| **Oracle (P\*)** | Định tuyến bằng nhãn spam thật thay vì dự đoán | Cho biết bộ lọc hoàn hảo giúp báo cáo tới đâu — mốc tham chiếu để so với P1 (không phải cận trên bảo đảm, ML_SPEC §17.1); chỉ là oracle của nhãn spam, oracle của khớp sản phẩm là P1+R\* |
| **Occlusion** | Che từng từ, xem xác suất thay đổi bao nhiêu | Giải thích "từ nào ảnh hưởng", **không phải** "vì sao người viết spam" |
| **Bootstrap theo cụm** | Lấy mẫu lại theo sản phẩm nhiều lần để ước lượng sai số | Cho khoảng tin cậy trung thực khi review cùng sản phẩm không độc lập |
| **Cohen's κ** | Mức đồng ý giữa hai người gán nhãn sau khi trừ phần trùng do may rủi | Cho biết mức tin cậy của nhãn VietTrust-Eval |
| **Seed** | Hạt giống ngẫu nhiên | Chạy 3 seed để biết kết quả dao động bao nhiêu; mô hình phát hành luôn dùng seed 42, không chọn seed "may mắn" |

---

## 7. Quy tắc vàng (vi phạm là hỏng kết quả)

1. **Không đưa dữ liệu lên GitHub**: không CSV, không JSONL, không zip, không nhãn VietTrust-Eval, không dự đoán từng dòng, không trọng số. Dữ liệu chỉ dùng cho nghiên cứu.
2. **Không nhìn Test** (cả bốn tập: ViSpamReviews, UIT-ViSD4SA, VietTrust-Eval test, VietTrust-Live) trước khi chốt thiết kế. Không chạy lại Test sau khi sửa mô hình mà coi như "chưa đụng".
3. **Không chọn gì dựa trên Dev của ViSpamReviews**; Dev đó chỉ dùng một lần để hiệu chỉnh xác suất. (Dev của UIT-ViSD4SA thì được dùng để chọn ReviewInsight.)
4. **Fit mọi thứ trong fold** (TF-IDF, từ vựng danh mục, trọng số lớp…).
5. **Không dùng cột `clean_*`** của tác giả cho mô hình của nhóm (trừ R1). **Không dùng UIT-ViSFD.**
6. **Không tự sửa nhãn, không xóa dòng** của tập chính thức.
7. **Gán nhãn mù:** khi gán nhãn VietTrust-Eval, không xem nhãn spam, không xem dự đoán, không xem nhãn của bạn mình.
8. **Không bịa số**: chưa đo thì ghi "chưa có". Mọi số trong báo cáo truy được về một lần chạy.
9. **Không khẳng định "phát hiện review giả/nói dối"**, không chấm điểm sản phẩm, không câu tóm tắt nào không có review bằng chứng.
10. Mọi quyết định thay đổi so với đặc tả → ghi vào [`reproducibility/decisions.md`](../reproducibility/decisions.md).

---

## 8. Cấu trúc kho mã khi hoàn thiện

```text
reviewtrust-vn/
├── src/reviewtrust/        # data, text, features, models, training, evaluation, explain, insight, aggregation, product, serving
├── web/                    # giao diện tĩnh tiếng Việt: index, review, batch, explore, model, about
├── presentation/           # Web Presentation (React/Vite) và 5 tệp bàn giao bảo vệ trong deliverables/
├── configs/                # YAML cho từng thí nghiệm; insight/lexicon_v1.yaml; relevance/product_types_v1.yaml
├── notebooks/              # notebook EDA và Kaggle, chỉ gọi src/
├── scripts/                # data_facts, insight_data_facts, make_folds, build_bundle, smoke_test, validate_docs
├── tests/                  # unit, api, parity, trace và web tests
├── reproducibility/        # DATA_FACTS, INSIGHT_DATA_FACTS, decisions, freeze, agreement, metrics tổng hợp, release
├── docs/                   # đặc tả, hướng dẫn, hướng dẫn gán nhãn, đề cương, báo cáo, lịch sử
├── data/  models/          # bị git bỏ qua
└── Dockerfile  OPEN-WEB-APP.cmd  pyproject.toml  requirements.lock  requirements-cuda.lock
```

Trạng thái hoàn thành, bằng chứng kiểm thử và bản phát hành công khai hiện hành xem tại [PROJECT_STATUS](PROJECT_STATUS.md).

---

## 9. Môi trường và công cụ

| Việc | Công cụ |
|---|---|
| Code, baseline, API, I0/I1 | Python 3.11, máy cá nhân (CPU đủ) |
| Tách từ | Java 17 + `py_vncorenlp` (tải jar/model một lần, kiểm hash) |
| Ba xương sống, ContextTrust, I2 | CUDA trên Kaggle hoặc [GPU local dùng chung](LOCAL_GPU_VI.md) (`requirements-cuda.lock`, `torch==2.15.0+cu132`, D-112); ghi quota hoặc thời gian máy khả dụng, lưu checkpoint mỗi epoch |
| Gán nhãn VietTrust-Eval | Label Studio chạy trên máy, mỗi người một bản, che nhãn spam và dự đoán (A02) |
| Lưu trọng số, nhãn | Kaggle Dataset **riêng tư** hoặc Google Drive giới hạn quyền |
| Triển khai | Docker → Azure Container Apps (Azure for Students, giữ spending limit, đặt cảnh báo ngân sách) |
| Đề cương, báo cáo | LaTeX theo mẫu FIT-HCMUS, biên dịch XeLaTeX (Overleaf hoặc máy cá nhân) |
| Làm việc nhóm | GitHub: nhánh, pull request, CI; review chéo khi có thể, không bắt buộc ([CONTRIBUTING](../CONTRIBUTING.md) §2) |

Theo D-63, quy trình cộng tác là **tạo nhánh → làm việc → chạy kiểm tra → mở PR → merge khi được phép**. CI tự báo kết quả; không có đầu việc xác minh cấu hình quản trị GitHub để đóng tuần hoặc mốc. Chi tiết nằm trong [CONTRIBUTING mục 2–3](../CONTRIBUTING.md#2-nhánh-và-commit).

Hướng dẫn khởi chạy Label Studio cục bộ (gồm CMD trên Windows) nằm trong [CONG_CU_GAN_NHAN.md](annotation/CONG_CU_GAN_NHAN.md#5-chạy-nhanh-label-studio-bằng-windows-cmd-vs-code). Môi trường CUDA local dùng chung (`requirements-cuda.lock`, D-112) và phương án dự phòng Kaggle nằm trong [LOCAL_GPU_VI.md](LOCAL_GPU_VI.md). Trạng thái mới nhất theo [PROJECT_STATUS](PROJECT_STATUS.md).

---

## 10. Phân công gợi ý cho nhóm 2 người

Nhóm: **SV1 = Thái Quang Huy (24127177)**, **SV2 = Nguyễn Văn Minh (24127205)**; lớp 24KHMT2; giảng viên hướng dẫn TS. Bùi Tiến Lên.

| Mảng | Sinh viên 1 (Huy) | Sinh viên 2 (Minh) |
|---|---|---|
| Dữ liệu ViSpamReviews, EDA, nhóm sản phẩm, fold | Chính | Review |
| ReviewGuard M0–M5, loss study, hiệu chỉnh, robustness | Chính | Hỗ trợ chạy Kaggle |
| ReviewInsight IB, I0–I2, mệnh đề bằng chứng | Review | Chính |
| Định tuyến, MatchGate, tổng hợp | Review | Chính |
| VietTrust-Live: kiểm tra điều khoản, thu thập, nhập từ link | Review | Chính |
| Gán nhãn VietTrust-Eval, khớp sản phẩm, VietTrust-Live (cả hai gán độc lập) | Cùng làm | Cùng làm |
| API, dashboard, Docker, Azure | Review | Chính |
| Thống kê, đánh giá end-to-end, phân tích lỗi | Chính | Cùng làm |
| Báo cáo, slide, demo | Cùng làm | Cùng làm |

Ai làm phần nào thì người kia nên review pull request của phần đó khi có thể; review không bắt buộc (CONTRIBUTING §2). Đổi phân công thì cập nhật ROADMAP.

---

## 11. Câu hỏi thường gặp

**Kết quả của mình thấp hơn 71,56 của paper thì sao?** Không sao. Paper dùng một seed, dừng sớm theo Dev và văn bản đã bỏ stopword. Mình báo cáo R1 (tái lập paper) với 3 seed để thấy độ dao động, rồi so sánh công bằng.

**ContextTrust không thắng M4 thì sao?** Đó vẫn là kết quả khoa học có giá trị nếu được chứng minh bằng CV theo sản phẩm và phép đối chứng. Ứng dụng khi đó chạy M4.

**Sao không có "điểm tin cậy" cho sản phẩm như 8,9/10?** Không có định nghĩa và dữ liệu chuẩn để kiểm chứng con số đó. Báo cáo chỉ đưa số đếm ("3/4 review") và review bằng chứng — ai cũng tự kiểm tra được.

**Review SPAM-2 có bị vứt đi không?** Không. Nó nói về shop/giao hàng, có thể hoàn toàn đúng sự thật, nên được đưa vào phần "Dịch vụ và người bán", tách khỏi chất lượng sản phẩm. Khía cạnh `SER&ACC` của UIT-ViSD4SA cũng vào phần này.

**Sao không dùng LLM viết tóm tắt cho hay?** Câu sinh tự do có thể nói điều không review nào nói. VietTrust dùng mẫu câu cố định gắn với số đếm và bằng chứng; phần học máy nằm ở ReviewGuard và ReviewInsight.

**Hệ thống có nhận ra review "màn hình 4K" bị gắn nhầm vào tai nghe không?** Đó là việc của MatchGate (quy tắc, không phải mô hình học). Nó được đo trên nhãn khớp sản phẩm và VietTrust-Swap ([ML_SPEC §17.7](ML_SPEC.md#177-product-match-gate-rq5b)); chỉ được loại review khi đạt quy tắc trên dev, nếu không thì chỉ hiển thị cảnh báo.

**Sản phẩm không phải điện thoại/máy tính thì sao?** Vẫn có báo cáo, nhưng kèm cảnh báo "mô hình khía cạnh chưa được kiểm định cho danh mục này".

**Có được dùng Test để chọn giữa hai mô hình gần bằng nhau không?** Không. Quy tắc chọn đã định sẵn trong ML_SPEC §7.3 và §16.6.

**Hết GPU giữa chừng?** Cắt thí nghiệm theo đúng thứ tự trong ML_SPEC §7.5 và §16.7, ghi lại.

**Hết thời gian?** Bỏ mọi việc mức Mở rộng, rồi cắt mức Mục tiêu theo thứ tự ở [PROJECT_SPEC §5](PROJECT_SPEC.md#5-scope). Mức Tối thiểu (M0–M4; M5 cùng CV theo nhóm sản phẩm và đối chứng mô tả xáo; IB/I0/I1; định tuyến + tổng hợp; P0/P_rand/P1/P*; web chạy công khai) vẫn đủ yêu cầu môn học.

**Thu thập review mới có vi phạm gì không?** Nhóm đã kiểm tra điều khoản và `robots.txt` trước khi gửi yêu cầu (DATA_SPEC §15.2; D10, 23/10/2026): Tiki cho phép có điều kiện (tối đa 20 sản phẩm, 300 review), Shopee không. VietTrust-Live đã thu 215 review; bỏ tên và mã người dùng ngay khi nhận, không đưa lên GitHub, không hiện trên web công khai. Kho Extra không nhãn là việc khác (D-40 đến D-45) và không bao giờ là tập kiểm tra.

**Có cần làm UI đẹp trước không?** Không. Làm cho chạy đúng trước (G1), làm đẹp sau khi có mô hình cuối.

**Repo nên để public hay private?** Nên để **private** trong lúc làm: thư mục `docs/course/` chứa đề bài của giảng viên và dữ liệu chỉ dùng cho nghiên cứu. Khi công khai, bỏ đề bài nếu giảng viên không đồng ý và kiểm tra lại không có dữ liệu.
