# VietTrust — Sản phẩm nộp, báo cáo, slide và demo

**Phiên bản hợp đồng:** 4.2.0 · **Ngày:** 23/10/2026.

Hạn nộp cuối kỳ và danh sách việc còn lại theo thứ tự gate nằm ở [checklist nộp bài](submission_checklist.md) (D-106). Bảng yêu cầu dưới đây không phải bằng chứng đã nộp. Trạng thái nộp, URL công khai, kết quả Test và các gate hiện hành nằm tại [PROJECT_STATUS](PROJECT_STATUS.md).

Tài liệu này biến yêu cầu môn học ([docs/course/course_requirements.pdf](course/course_requirements.pdf)) thành danh sách việc cụ thể. Mọi con số trong báo cáo và slide phải lấy từ artifact đã lưu; không điền số ước đoán.

## 1. Năm sản phẩm bắt buộc

| # | Sản phẩm | Định dạng | Nội dung tối thiểu | Kiểm tra trước khi nộp |
|---|---|---|---|---|
| 1 | Báo cáo đồ án | PDF | Báo cáo tiếng Anh `02-model-report.pdf` theo đề `docs/course/ml-model.pdf` ([D-123](../reproducibility/decisions.md#d-123--chỉ-nộp-báo-cáo-tiếng-anh-cho-w01)), trích dẫn đầy đủ | Mọi bảng/hình có nguồn là run ID; không có số "TBD" |
| 2 | Mã nguồn | ZIP | `src/`, `web/`, `configs/`, `notebooks/`, `scripts/`, `tests/`, `docs/annotation/`, `Dockerfile`, README hướng dẫn chạy | Không chứa dữ liệu thô, nhãn VietTrust-Eval, trọng số, token; `pytest` chạy được trên máy sạch |
| 3 | Mô hình đã huấn luyện | Bundle `safetensors` + `manifest.json` | Đúng bundle đã đánh giá ở Test (ReviewGuard seed 42, ReviewInsight runtime, `aggregation.json`) | SHA-256 khớp `card.json`; gửi qua kênh riêng (Kaggle dataset riêng tư hoặc Drive giới hạn quyền) vì dữ liệu chỉ dùng cho nghiên cứu |
| 4 | Slide bảo vệ | PDF và PPTX (kèm bản web offline) | Theo §5; bản triển khai hiện tại nằm trong `presentation/deliverables/` ([presentation/README.md](../presentation/README.md)) | Có số liệu thật truy nguồn từ `reproducibility/metrics/`, không có văn bản corpus thô hoặc PII |
| 5 | URL ứng dụng | Đường dẫn công khai | Theo SYSTEM_SPEC §9 | Mở được từ mạng khác; `/readyz` = 200; `bundle_id` khớp báo cáo |

## 2. Đề cương tuần 3

Bản LaTeX theo mẫu FIT-HCMUS và PDF (tiếng Việt và tiếng Anh) đã có trong [`docs/proposal/`](proposal/README.md). Đề bài ghi 1–2 trang; giảng viên đã cho phép từ 2 đến dưới 10 trang (quyết định D-19), bản hiện tại 9 trang gồm bìa. Nội dung gồm:

1. **Tên đề tài và vấn đề**: VietTrust — hệ thống phân tích và tổng hợp review sản phẩm tiếng Việt có lọc spam và kiểm chứng vai trò ngữ cảnh sản phẩm; vì sao cần (có trích dẫn nguồn).
2. **Dữ liệu**: ViSpamReviews v2 (19.836 review, 4 nhãn, Shopee + Tiki, có mô tả sản phẩm) cho ReviewGuard; UIT-ViSD4SA (11.122 bình luận, 10 khía cạnh × 3 cực) cho ReviewInsight; VietTrust-Eval (386 review của 40 sản phẩm, nhóm tự gán nhãn, kèm 386 cặp ghép chéo VietTrust-Swap) cho đánh giá trong miền, MatchGate và end-to-end; VietTrust-Live (review mới qua giao diện công khai của Tiki) cho kiểm tra theo thời gian.
3. **Câu hỏi nghiên cứu**: RQ1–RQ5 (mỗi câu một dòng), kèm bảng nối mỗi câu với thí nghiệm và độ đo.
4. **Phương pháp**: pipeline 6 khâu (có MatchGate); thang mô hình M0–M5 và I0–I2, mỗi mô hình kèm lý do chọn; CV trên Train, product-group CV; Dev chỉ để hiệu chỉnh; Test dùng một lần; đánh giá ba tầng.
5. **Sản phẩm**: dashboard báo cáo sản phẩm + kiểm tra một review + REST API, triển khai Azure Container Apps theo D-93.
6. **Kế hoạch và phân công**: các mốc tuần 6, 10, cuối kỳ; vai trò của từng người.
7. **Rủi ro chính**: SPAM-1 rất hiếm; context có thể chỉ "học thuộc" sản phẩm; mô hình khía cạnh lệch miền; thời gian gán nhãn; quota GPU.

## 3. Báo cáo tiến độ

**Báo cáo về dữ liệu theo đề riêng `docs/course/ml-data.pdf`:** bản chính ở
[reports/data_report/](reports/data_report/README.md), gồm source LaTeX tiếng Anh theo
template giảng viên, PDF đã kiểm local và ZIP source. README giữ đối chiếu từng
yêu cầu, bằng chứng và các giới hạn. Đề này không đặt số trang; không áp giới
hạn đề cương hoặc gợi ý độ dài báo cáo cuối kỳ. Có artifact không xác nhận đã nộp.

**Tuần 6 — đã nộp (D-105):** đề môn học chỉ yêu cầu báo cáo dữ liệu, tiền xử lý và EDA; nhóm nộp Data report `02-data-report.pdf` ngày 15/11/2026. Danh sách dưới đây là phạm vi nội bộ đã lập trước đó, không phải tài liệu nộp riêng.

**Tuần 6 (G0 + G1, phạm vi nội bộ):** bảng kiểm dữ liệu cả hai corpus (hash, số dòng, so với paper/README), các hình EDA trên Train (DATA_SPEC §8, §13.2), phát hiện chồng lấn sản phẩm và chồng lấn UIT-ViSFD, kết quả M0–M3 trên `cv5_row` và `gcv5_product` (Macro-F1 của OOF gộp và F1 từng lớp; mean ± SD qua fold chỉ mô tả theo ML_SPEC §7.3), M1c, IB/I0/I1 trên UIT-ViSD4SA Dev, kết quả vòng hiệu chỉnh gán nhãn và tiến độ gán nhãn tập dev VietTrust-Eval (κ nếu đã xong), thời gian đo được của ba xương sống, ảnh chụp API + trang Kiểm tra một review chạy M1 đã triển khai thử trên Azure Container Apps, kết quả kiểm tra điều khoản của sàn.

**Báo cáo về mô hình theo đề `docs/course/ml-model.pdf` (N12 — chốt D-117):** trang Moodle môn học có hạng mục nộp `Model report` (`02-model-report.pdf`; lịch trước đó theo D-117 là `12/12/2026 23:30`, đã xác nhận gia hạn sang **19/12/2026 23:30** giờ Việt Nam cho `Model report`, xem [checklist nộp bài](submission_checklist.md)). Đề yêu cầu Learning Curves (Train/Validation theo epoch), **đánh giá trên tập Test (Accuracy, Precision, Recall, F1-Score, Confusion Matrix)**, phân tích Overfitting/Underfitting và phân tích lỗi. Do đó môn học **không** yêu cầu nộp báo cáo tiến độ 2 tách riêng trước G2 (chưa có Test); báo cáo `02-model-report.pdf` được soạn sau sự kiện Test (E03–E06) và nộp cùng khối cuối kỳ (W01/W04).

**Phạm vi nội bộ mốc G2 (đã đóng băng trong `reproducibility/freeze.md`):** bảng vòng chọn xương sống (ba xương sống × learning rate) và `B*`, bảng loss study, M4/M5 trên `cv3_row` và `gcv3_product` với 3 seed, đối chứng mô tả xáo, quyết định runtime N10 (D-116: dùng M4 + I2, không promote M5), I2 trên UIT Dev, chế độ MatchGate `display_only` (G2a), trang Phân tích sản phẩm bản đầu và bản ghi hai tag đóng băng (`insight-freeze`, `design-freeze`).

## 4. Dàn ý báo cáo cuối kỳ

**Không còn áp dụng ([D-123](../reproducibility/decisions.md#d-123--chỉ-nộp-báo-cáo-tiếng-anh-cho-w01)).** Nhóm không viết báo cáo tiếng Việt này. Báo cáo tiếng Anh `02-model-report.pdf` đáp ứng W01. Dàn ý bên dưới là hồ sơ lịch sử.

Gợi ý 30–45 trang nội dung chính, tiếng Việt, có mục lục, danh mục hình/bảng, tài liệu tham khảo.

| Chương | Nội dung | Bước môn học |
|---|---|---|
| 1. Giới thiệu | Bối cảnh Việt Nam (trích dẫn), bài toán cấp sản phẩm, người dùng, đóng góp, phạm vi và điều **không** làm | Bước 1 |
| 2. Cơ sở lý thuyết và công trình liên quan | Opinion spam (Jindal & Liu 2008); ViSpamReviews v1/v2; ABSA (SemEval-2014, UIT-ViSFD, UIT-ViSD4SA); TF-IDF; Logistic Regression; SVM tuyến tính; LightGBM; Transformer, RoBERTa/XLM-R, PhoBERT, ViSoBERT, BamiBERT, BPE/SentencePiece và tách từ tiếng Việt; phân loại đa nhãn; mất cân bằng lớp (class weighting, focal loss, logit adjustment); calibration (temperature scaling, NLL, Brier, ECE); macro-/micro-F1; bootstrap; giải thích bằng occlusion | — |
| 3. Dữ liệu | Các bộ dữ liệu theo vai trò (benchmark, bổ sung phát triển, đánh giá độc lập; [DATASET_CARDS](data/DATASET_CARDS.md)); nguồn, cách gán nhãn của corpus (κ = 0,68), fingerprint, schema, quần thể `P_bench` và 34 dòng bị loại, sai lệch so với paper, chồng lấn sản phẩm, chồng lấn UIT-ViSFD/UIT-ViSD4SA, quy trình lấy mẫu và gán nhãn VietTrust-Eval (κ, thống nhất), quyền sử dụng | Bước 2 |
| 4. Tiền xử lý và EDA | Pipeline `project_light_v2` đã chốt ở D-38 (DATA_SPEC §9.1) và lý do không bỏ stopword; tách từ; độ dài; cửa sổ mô tả; tín hiệu copy-paste; phân bố khía cạnh; các hình EDA | Bước 3 |
| 5. Phương pháp | Kiến trúc VietTrust (hình); ReviewGuard: M0–M5 (R1 nếu làm phần mở rộng), ContextTrust, các hàm loss, CV hai chế độ, quy tắc chọn, calibration; `routing_v1`; ReviewInsight I0–I2 và mệnh đề bằng chứng; MatchGate `relevance_v1`; `aggregate_v1`; giao thức ba tầng, freeze, Test một lần, thống kê | Bước 4 |
| 6. Thực nghiệm và kết quả | Tầng A: bảng CV, vòng chọn xương sống (PhoBERT-base, ViSoBERT, BamiBERT), learning rate, loss study, M5 vs M4 (row vs group), đối chứng mô tả xáo kèm bootstrap, R1 nếu có, Test đầy đủ với khoảng tin cậy, confusion matrix, calibration, robustness, VietTrust-Live (RQ3c) với phân rã VietTrust-Anchor. Tầng B: I0–I2 trên UIT-ViSD4SA Test và VietTrust-Eval test, evidence hit. Tầng C: P0/P_rand/P1/P* (P2 nếu làm phần mở rộng) và biến thể gold; MatchGate (RQ5b): recall/precision `MISMATCH`, tỉ lệ loại nhầm, P1+R và P1+R* so với P1 | Bước 5 |
| 7. Phân tích lỗi và thảo luận | Lỗi theo lớp/nền tảng/danh mục/độ dài; lỗi khía cạnh do lệch miền; nhận định không được hỗ trợ và nguyên nhân; context có thật sự giúp không; MatchGate bắt được và loại nhầm những gì (khác loại / cùng loại); giới hạn của nhãn; trả lời RQ1–RQ5 | Bước 5 |
| 8. Hệ thống và triển khai | Kiến trúc, API (OpenAPI), dashboard, bảo mật/riêng tư, đo latency và tải, quy trình release | Bước 6–7 |
| 9. Kết luận và hướng phát triển | Tóm tắt, đóng góp, hạn chế, hướng tiếp theo (span tagger, thêm danh mục, dữ liệu mới, active learning) | — |
| Phụ lục | Cấu hình đầy đủ, danh sách run, hash, hướng dẫn gán nhãn, hướng dẫn tái lập, tuyên bố sử dụng công cụ AI | — |

Bảng và hình bắt buộc:

- Bảng số lớp `P_bench` (DATA_SPEC §5.1) và bảng sai lệch với paper; bảng UIT-ViSD4SA (DATA_SPEC §13.2); bảng thành phần VietTrust-Eval, VietTrust-Swap và κ.
- Hình: phân bố lớp; độ dài theo lớp; nền tảng × lớp; copy containment theo lớp; review mỗi sản phẩm; phân bố khía cạnh × cực.
- Bảng chính ReviewGuard: mọi mô hình × {macro-F1, F1 từng lớp, accuracy} trên row CV, group CV và Test.
- Confusion matrix của mô hình tốt nhất cổ điển, M4 và M5 trên Test.
- Hình reliability diagram trước/sau temperature scaling.
- Bảng so sánh với paper (ML_SPEC §12.2) ghi rõ khác biệt giao thức.
- Bảng robustness theo từng phép biến đổi.
- Bảng RQ3c (nếu có VietTrust-Live): ReviewGuard trên VietTrust-Live và phân rã (a)–(d) với VietTrust-Anchor (DATA_SPEC §15.4).
- Bảng ReviewInsight: I0–I2 × {pair micro/macro-F1, aspect F1, evidence hit} trên hai tập Test; F1 theo khía cạnh.
- Bảng end-to-end: P0/P_rand/P1/P*, P1+R, P1+R* (P2 nếu làm phần mở rộng) × {claim precision/recall/F1, evidence support, contamination, coverage} với khoảng tin cậy; bảng MatchGate trên VietTrust-Eval test và VietTrust-Swap test (tách cặp cùng loại / khác loại), ghi rõ là stress test.
- Hình kiến trúc hệ thống và ảnh chụp dashboard.

Quy tắc viết: mỗi kết luận đi kèm số và độ bất định; dùng "mô hình dự đoán", không dùng "phát hiện nói dối"; không gọi M5 là "state of the art" nếu chưa có bằng chứng cùng giao thức; báo cáo sản phẩm là "tổng hợp review đã cung cấp", không phải "đánh giá chất lượng sản phẩm".

## 5. Dàn ý slide bảo vệ (khoảng 15 phút, 15–17 slide)

1. Tên đề tài, nhóm.
2. Vấn đề: người mua phải đọc nhiều review lẫn spam, review chỉ nói về shop; ví dụ (đã che PII).
3. VietTrust trong một hình: sản phẩm + review → ReviewGuard → định tuyến → ReviewInsight → MatchGate → tổng hợp → dashboard.
4. Dữ liệu: các bộ theo vai trò; ba phát hiện kiểm chứng (19.836 vs 19.870; 99,3% dòng Test có sản phẩm đã thấy; chồng lấn UIT-ViSFD).
5. Thách thức: SPAM-1 chỉ 1,48%; tiếng Việt cần tách từ; teencode, không dấu; lệch miền khía cạnh.
6. Thang mô hình ReviewGuard M0–M5 và kiến trúc ContextTrust.
7. Giao thức đánh giá ba tầng: Train-CV, product-group CV, Dev chỉ để calibration, Test một lần; VietTrust-Eval.
8. Kết quả ReviewGuard (bảng Test + khoảng tin cậy).
9. Context có thật sự giúp không: row CV vs group CV, shuffled description.
10. Mất cân bằng lớp và calibration, `MIXED_EVIDENCE`.
11. Kết quả ReviewInsight: UIT-ViSD4SA vs VietTrust-Eval.
12. End-to-end: có guard vs không guard vs lọc ngẫu nhiên vs oracle; MatchGate bắt thêm được gì (RQ5b); mô hình trên review 2026 (RQ3c).
13. Phân tích lỗi và robustness.
14. Hệ thống: kiến trúc, API, triển khai.
15. Demo trực tiếp.
16. Hạn chế, đạo đức, hướng phát triển.
17. Cảm ơn + tài liệu tham khảo chính.

## 6. Kịch bản demo (khoảng 5 phút)

1. Mở URL công khai, chỉ vào `bundle_id` ở chân trang và trang Mô hình (10 giây).
2. Trang **Phân tích sản phẩm**, chọn sản phẩm mẫu do nhóm tự viết (một điện thoại, khoảng 12 review: ý kiến về pin/camera/giá, vài review chỉ khen shop, một chuỗi emoji, một review chép mô tả, một review nói về sản phẩm khác) → báo cáo: điểm mạnh/yếu theo khía cạnh, bấm "Xem bằng chứng", phần dịch vụ tách riêng, thanh năm nhóm review, mở danh sách "có thể nói về sản phẩm khác" để xem lý do.
3. Chọn một review trong nhóm "Cần thận trọng" → mở sang **Kiểm tra một review** → xác suất bốn lớp, bấm "Giải thích dự đoán" (giải thích theo từ khác với bằng chứng của báo cáo).
4. Xóa bớt review còn 3 → cảnh báo `FEW_USABLE_REVIEWS` / `NO_CLAIMS`, không bịa nhận định.
5. Một sản phẩm khác danh mục → cảnh báo mô hình khía cạnh chưa kiểm định cho danh mục này.
6. Một ví dụ `MIXED_EVIDENCE` đã chuẩn bị sẵn → giải thích vì sao không hiển thị màu xanh.
7. Mở `/docs` để cho thấy API.

Dự phòng: bật min-instances = 1 trước buổi bảo vệ ít nhất 30 phút; có `docker run` trên laptop; có video ghi sẵn toàn bộ kịch bản.

## 7. Checklist theo rubric

Dùng cùng mục 5 của [checklist nộp bài](submission_checklist.md) trước khi nộp.

**Báo cáo khoa học (30%)**
- [ ] Vấn đề có trích dẫn bối cảnh Việt Nam; RQ rõ ràng.
- [ ] Cơ sở lý thuyết cho mọi phương pháp được dùng.
- [ ] Đủ 7 bước, theo thứ tự, có minh chứng.
- [ ] Phân tích kết quả có độ bất định, phân tích lỗi, trả lời từng RQ, nêu hạn chế.

**Mã nguồn và mô hình (30%)**
- [ ] Code sạch, có type hint, docstring, test. Trên commit nộp, chạy `ruff check .`, `mypy src`, `pytest` và `python -I scripts/validate_docs.py .` ở local. Ghi lệnh và kết quả theo [D-107](../reproducibility/decisions.md#d-107--remove-the-green-ci-item-from-the-submission-keep-local-checks).
- [ ] Đầu tư dữ liệu: kiểm hash, audit chồng lấn, EDA, fold theo sản phẩm, 386 review gán nhãn hai người có κ.
- [ ] Mô hình cuối vượt baseline cổ điển theo cùng giao thức (hoặc báo cáo trung thực nếu không); so thêm với hai xương sống còn lại và với số công bố 71,56/73,49 (nêu rõ khác giao thức).
- [ ] Bundle mô hình nộp kèm, khớp hash.

**Ứng dụng web (30%)**
- [ ] API REST có tài liệu OpenAPI, xử lý lỗi rõ ràng, ổn định khi tải.
- [ ] Giao diện tiếng Việt thân thiện, có trạng thái tải/lỗi/rỗng, dùng được trên điện thoại.
- [ ] Giải quyết đúng bài toán: báo cáo sản phẩm có bằng chứng, kiểm tra một review, hàng loạt, giải thích.
- [ ] Triển khai công khai, đo latency.

**Sáng tạo (10%)**
- [ ] Báo cáo sản phẩm có bằng chứng, tách dịch vụ khỏi chất lượng sản phẩm, không có điểm tin cậy.
- [ ] Nghiên cứu end-to-end có/không guard và oracle.
- [ ] Kiểm định "context hay học thuộc sản phẩm" bằng product-group CV và shuffled description.
- [ ] Tín hiệu copy-paste review ↔ mô tả; `MIXED_EVIDENCE` và giải thích theo từ.
- [ ] Nghiên cứu robustness không dấu/teencode.
- [ ] (Tùy chọn) tra cứu thông tin sản phẩm từ link sau khi kiểm tra điều khoản.

## 8. Liêm chính học thuật

- Trích dẫn hai paper ViSpamReviews, paper UIT-ViSD4SA (và UIT-ViSFD khi nói về chồng lấn), PhoBERT, VnCoreNLP và mọi phương pháp dùng.
- Nếu tái sử dụng hay chỉnh sửa code từ notebook tác giả hoặc nguồn khác, ghi rõ nguồn trong code và báo cáo.
- Ghi rõ việc dùng công cụ AI trong phụ lục theo quy định của môn.
- Không trình bày số liệu của paper như kết quả của nhóm.

## 9. Câu hỏi phản biện nên chuẩn bị

| Câu hỏi | Ý trả lời |
|---|---|
| Sao không dùng Accuracy? | "Luôn đoán NO-SPAM" đạt 73,45% accuracy nhưng chỉ 21,17% macro-F1 |
| Sao không tinh chỉnh trên Dev? | Dev chỉ có 17 SPAM-1; dùng Train-CV để tránh overfit vào Dev |
| Kết quả của nhóm so với paper thế nào? | Cùng tập Test và cùng metric (đã kiểm code tác giả), khác giao thức; nếu làm phần mở rộng thì trình bày R1 với 3 seed |
| Dữ liệu nhóm tự thu thập là gì? | (1) VietTrust-Live: tối đa 300 review năm 2025–2026 lấy qua giao diện công khai của Tiki sau khi kiểm tra điều khoản, đã bỏ thông tin cá nhân; chỉ dùng để kiểm tra mô hình trên review mới (RQ3c) và làm demo, không dùng huấn luyện. (2) VietTrust-Extra v1: kho phát triển không nhãn 20.726 review từ Tiki, Thế Giới Di Động, Hoàng Hà, chỉ để chọn ứng viên gán nhãn; không bao giờ là tập kiểm tra, chưa dùng huấn luyện (D-39) |
| Lọc spam làm báo cáo tốt hơn hay chỉ vì bỏ bớt review? | So với P_rand: bỏ ngẫu nhiên đúng số review mà ReviewGuard bỏ. Nếu P1 không hơn P_rand thì lợi ích chỉ đến từ việc bỏ bớt |
| Context có thật sự giúp? | Trả lời bằng row CV vs group CV và shuffled description, không chỉ bằng Test |
| Sao chọn ViSoBERT/BamiBERT mà không chỉ PhoBERT? | Không chọn trước: ba xương sống được so trên cùng fold, cùng lưới learning rate, chọn theo macro-F1 CV. Lý do đưa vào vòng chọn: ViSoBERT học trên văn bản mạng xã hội (teencode, emoji, không dấu) và có macro-F1 công bố 79,06 so với 76,18 của PhoBERT-base trên ViSpamReviews; BamiBERT mới nhất (2026) |
| Sao không dùng mô hình lớn hơn (PhoBERT-large, XLM-R-large) hay LLM? | Mô hình lớn gấp 2–5 lần nhưng chỉ hơn PhoBERT-base tối đa 0,7 điểm và thua ViSoBERT trong paper, lại quá chậm trên 2 vCPU. LLM: bài toán phân loại có 14 nghìn nhãn, mô hình encoder tinh chỉnh vừa mạnh vừa rẻ, và không phải gửi review của người dùng ra bên thứ ba |
| Mô hình có phát hiện review giả không? | Không; dự đoán theo bộ nhãn với κ = 0,68; là công cụ hỗ trợ |
| Sao không cho sản phẩm một "điểm tin cậy" như 8,9/10? | Không có định nghĩa hay dữ liệu chuẩn để kiểm chứng con số đó; báo cáo chỉ đưa số đếm và review bằng chứng, ai cũng tự kiểm được |
| Review SPAM-2 bị bỏ đi à? | Không; nó vào phần "Dịch vụ và người bán", vì nói về shop/giao hàng chứ không nói về sản phẩm |
| Sao không dùng LLM để viết tóm tắt? | Câu sinh tự do có thể nói điều không review nào nói; nhận định dùng mẫu câu cố định, gắn số đếm và bằng chứng |
| Mô hình khía cạnh học trên điện thoại, dùng cho sản phẩm khác được không? | Đo trực tiếp trên VietTrust-Eval; ngoài danh mục đã kiểm định, giao diện cảnh báo |
| Sao không gộp UIT-ViSFD với UIT-ViSD4SA cho nhiều dữ liệu hơn? | Hai bộ chung 10.093 bình luận nhưng chia tập khác nhau; gộp lại sẽ lọt dữ liệu Test vào huấn luyện |
| Guard có thật sự làm báo cáo tốt hơn? | So sánh P0 (không guard), P1 (guard), P* (oracle) trên VietTrust-Eval test, có khoảng tin cậy; với 30 sản phẩm, khoảng sẽ rộng và nhóm nói rõ |
| Review nói về sản phẩm khác thì sao? Sao không gọi nó là SPAM-3? | Nó không phải một nhãn của ViSpamReviews (một phần đã rơi vào SPAM-1), và `p_NO` không đo độ khớp; MatchGate là bước riêng, chỉ để riêng khi mâu thuẫn rõ, không đổi nhãn spam. Đo trên nhãn khớp sản phẩm và VietTrust-Swap (stress test, không phải tần suất thật) |
| Sao MatchGate là luật mà không phải mô hình học? | Không có đủ cặp sản phẩm–review gán nhãn để huấn luyện; luật giải thích được, sửa trên dev, đóng băng trước Test. Mô hình cặp học được để ở hướng phát triển |
| Vì sao không deploy lên Hugging Face? | Từ 2026 tạo Docker Space cần gói trả phí; nhóm chọn Azure for Students theo D-93 và dùng Container Apps với min replica 0 |
| Dữ liệu có được phép dùng? | Dùng cho nghiên cứu theo README/paper của tác giả; không tái phân phối; mô hình chia sẻ riêng |
