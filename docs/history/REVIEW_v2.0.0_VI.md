# Rà soát ReviewTrust VN: từ v1.3.0 lên v2.0.0

> **Tài liệu lịch sử.** Ghi lại đợt rà soát ngày 17/10/2026. Từ v2.1.0, `reports/tools/data_facts.py` chuyển thành `scripts/data_facts.py`, `reports/DATA_FACTS.json` thành `reproducibility/DATA_FACTS.json`, công cụ kiểm tra tài liệu thành `scripts/validate_docs.py`; `VALIDATION.json`, `SHA256SUMS` và danh mục 201 dataset được bỏ khỏi kho mã. Xem [CHANGELOG](../../CHANGELOG.md).

Ngày rà soát: 17/10/2026. Đầu vào: gói đặc tả v1.3.0, đề bài môn học (PDF 4 trang), danh mục 201 dataset. Đầu ra: gói đặc tả v2.0.0.

## 1. Kết luận

**Đề tài tốt và nên giữ.** Bài toán có ngữ cảnh Việt Nam rõ, dữ liệu có nhãn chất lượng do nhóm nghiên cứu gán, có lớp hiếm thật sự, có metadata sản phẩm để làm điểm sáng tạo, và dễ làm thành ứng dụng web có ích. Phạm vi vừa sức đồ án nếu bám kế hoạch.

**Nhưng bản v1.3.0 chưa thể đạt điểm cao vì ba lý do:**

1. **Chưa có sản phẩm nào trong năm sản phẩm phải nộp.** Không có code, mô hình, web, báo cáo hay slide. Rubric chấm 90% trên những thứ này.
2. **Một số dữ kiện cốt lõi sai hoặc chỉ là giả định**, vì dữ liệu chưa từng được mở ra kiểm tra (§3).
3. **Thiết kế quá nặng cho một đồ án môn học**: job bất đồng bộ có bearer token, cổng phát hành điểm số theo từng quần thể, ánh xạ offset Unicode thô, Next.js tách riêng… Những phần này tốn công nhưng gần như không được cộng điểm, trong khi lại bỏ sót các điểm khoa học quan trọng hơn (rò rỉ theo sản phẩm).

Bản v2.0.0 sửa các dữ kiện bằng bằng chứng thật, cắt phần thừa, thêm phần còn thiếu và chỉ rõ từng việc để đạt đủ rubric. Tài liệu tốt chưa phải là điểm: điểm đến từ việc thực hiện đúng kế hoạch này.

## 2. Đã kiểm chứng những gì

| Nguồn | Cách kiểm |
|---|---|
| Repository tác giả (commit `01a965c`, 28/01/2026) | Clone, giải nén 3 archive, tính SHA-256 |
| Dữ liệu v2 raw, bản preprocessed, v1 | Đếm dòng/nhãn, so khớp từng dòng, kiểm trùng lặp, sản phẩm, nền tảng, độ dài, fold theo nhóm (script `scripts/data_facts.py`) |
| Notebook gốc của paper v2 | Đọc code và output đã lưu: metric, kiến trúc, siêu tham số, confusion matrix |
| Paper v1, v2 (arXiv) | Định nghĩa nhãn, κ, bảng số lượng, bảng kết quả |
| README PhoBERT, mã nguồn `py_vncorenlp` | Độ dài tối đa, yêu cầu tách từ, license, cách tải model |
| Tài liệu Hugging Face Spaces, Cloud Run, tổng hợp hạn mức Kaggle | Điều kiện triển khai và huấn luyện hiện nay |

Không huấn luyện mô hình nào (sandbox không truy cập được Hugging Face để tải PhoBERT) và không viết code ứng dụng; đó là việc của giai đoạn thực hiện.

## 3. Các phát hiện

Mức độ: **Nghiêm trọng** = làm sai kết luận khoa học hoặc chặn việc nộp bài; **Cao** = làm sai một phần quan trọng; **Vừa** = gây tốn công hoặc dễ hiểu nhầm.

| ID | Mức | Vấn đề trong v1.3.0 | Bằng chứng | Sửa trong v2.0.0 |
|---|---|---|---|---|
| A01 | Nghiêm trọng | Không có sản phẩm nộp nào; web để đến cuối | Gói chỉ có Markdown | DELIVERABLES.md, mốc tuần 6 phải có API + UI chạy M1 |
| A02 | Nghiêm trọng | Bỏ qua chồng lấn sản phẩm giữa các split; chỉ coi product ID là "nếu có" | 99,3% dòng Test có sản phẩm đã có ở Train; mô tả gần như 1-1 với sản phẩm | Product-group CV bắt buộc, shuffled-description control, kết luận RQ3 phải qua cả hai chế độ |
| A03 | Cao | "Dữ liệu gated, phải xin quyền" | Archive dữ liệu nằm công khai trong repository tác giả | Quy trình tải theo commit + SHA-256 |
| A04 | Cao | Bảng số lớp Train sai (10.490/2.480) | Artifact: 10.507/2.463; Dev/Test khớp | Bảng mới + ghi nhận sai lệch của paper |
| A05 | Cao | Coi 19.836 là "v2 split", 19.870 là "v1 split" | v2 raw cũng có 19.870 dòng; 19.836 là sau khi tác giả bỏ 34 câu chỉ gồm stopword | Định nghĩa `P_bench` và `P_raw`, xử lý 34 dòng |
| A06 | Cao | "Công thức F1 của paper khác chuẩn, không so sánh được" | Code tác giả dùng `f1_score(average="macro")`; trung bình F1 từng lớp đúng bằng 71,56 và 73,49 | Rút cảnh báo; nêu khác biệt giao thức thật sự |
| A07 | Cao | Không biết công thức huấn luyện của tác giả | Notebook: pooler, max length 100, lr 2e-5, trọng số lớp balanced, early stopping trên Dev, 1 seed | R1 tái lập 3 seed; loss L1 = balanced weights |
| A08 | Cao | Coi +1,93 điểm của paper là lợi ích của metadata | Một lần chạy, một seed; SPAM-1 chỉ khác vài mẫu | Đánh giá nhiều seed và theo nhóm sản phẩm trước khi kết luận |
| A09 | Cao | Paper nói metadata từ Shopee | Dữ liệu có 10.843 dòng Shopee và 9.027 dòng Tiki; tỉ lệ SPAM-3 27,3% vs 5,3% | Nền tảng là shortcut: loại khỏi input, phân tích lỗi theo nền tảng |
| A10 | Cao | Triển khai "nền tảng cloud phù hợp" chung chung | Từ 2026 tạo Docker/Gradio Space trên Hugging Face cần gói trả phí | Cloud Run làm mặc định, có phương án thay thế và bản dự phòng local/video |
| A11 | Vừa | ContextTrust dùng encoder mô tả tied và fine-tune: tới 5 chuỗi/ví dụ | Chỉ 1.669 mô tả khác nhau | Encoder mô tả đóng băng, cache cửa sổ; chi phí ≈ M4 |
| A12 | Vừa | Không có tín hiệu context ngoài "nhận dạng sản phẩm" | Trên Train, 10,4% review SPAM-1 chép > 80% n-gram từ mô tả, so với 0,02% ở NO-SPAM | Thêm copy containment vào M5 và M1c |
| A13 | Vừa | ReviewTrust Score chỉ là `100·p_NO` nhưng cần cả một cổng phát hành | — | Bỏ điểm số; hiển thị phân phối xác suất |
| A14 | Vừa | Batch bất đồng bộ lưu job trong RAM, có bearer token | Host stateless tự scale làm mất job | Batch đồng bộ ≤ 200 dòng |
| A15 | Vừa | Ánh xạ offset ký tự gốc cho giải thích | Tokenizer PhoBERT bản chậm không có offset | Giải thích trên văn bản đã tách từ hiển thị |
| A16 | Vừa | `py_vncorenlp` được coi là "pin phiên bản" đơn giản | Gói tải jar/model từ nhánh `master` bằng `wget`, dùng pyjnius, gọi `os.chdir` | Tải lúc build, kiểm hash, đường dẫn tuyệt đối, khóa luồng |
| A17 | Vừa | Thiếu đề cương, báo cáo tiến độ, dàn ý báo cáo, slide, kịch bản demo | Đề bài yêu cầu các mốc tuần 3/6/10 và 5 sản phẩm | DELIVERABLES.md |
| A18 | Vừa | Thiếu nghiên cứu robustness cụ thể cho tiếng Việt | — | Bỏ dấu, teencode, lặp ký tự, dấu câu |
| A19 | Vừa | Thiếu thông tin chất lượng nhãn | κ = 0,68 (4 lớp); 2 nhóm câu trùng nhau nhưng khác nhãn | Đưa vào DATA_SPEC và phần thảo luận |
| A20 | Vừa | Đường dẫn notebook trong README tác giả được giả định | Tên tệp thực tế khác README | Ghi đường dẫn thật trong REFERENCES |

## 4. Những điều v1.3.0 làm đúng và được giữ

Giữ nguyên bốn nhãn của corpus và không biến bài toán thành "máy phát hiện nói dối"; macro-F1 làm metric chính; Dev không phải bề mặt tối ưu; Test dùng một lần; một phân phối xác suất cho mỗi yêu cầu và `q = 1 − p_NO`; trạng thái `MIXED_EVIDENCE`; giới hạn 256 token và yêu cầu tách từ; không bịa context; quy tắc chọn mô hình định trước; ghi nhận quyền dữ liệu tách biệt với license code.

## 5. Đánh giá mức sẵn sàng theo rubric

| Mục (trọng số) | v1.3.0 | Sau v2.0.0 (tài liệu) | Để đạt tối đa cần |
|---|---|---|---|
| Báo cáo khoa học (30%) | Có ý tưởng, chưa có dữ kiện đúng | Dữ kiện đã kiểm, RQ, giao thức, dàn ý báo cáo | Chạy thí nghiệm, viết báo cáo theo DELIVERABLES §4 |
| Code & model (30%) | Chưa có | Kiến trúc repo, giao thức, ngân sách, test cần có | Viết `src/`, chạy M0–M5 + R1, CI xanh |
| Web (30%) | Chưa có, kiến trúc nặng | API, UI, bảo mật, hiệu năng, triển khai đã cụ thể và vừa sức | Viết app, deploy, đo tải |
| Sáng tạo (10%) | Ý tưởng context | Kiểm định context vs học thuộc, tín hiệu copy, robustness tiếng Việt | Chứng minh bằng kết quả |

Không dự đoán điểm: điểm phụ thuộc vào chất lượng thực hiện và cách bảo vệ.

## 6. Lộ trình ưu tiên

1. **Ngay**: clone dữ liệu, chạy `data_facts.py`, so khớp `DATA_FACTS.json`; tạo 4 fold manifest.
2. **Đến tuần 6**: EDA trên Train; M0–M3 trên row CV và group CV; FastAPI + UI tĩnh chạy M1; đo thử một epoch PhoBERT trên Kaggle.
3. **Đến tuần 10**: M4 (learning rate, loss), M5 và các control, R1; quyết định promote; freeze.
4. **Sau freeze**: Dev → temperature; một lần Test; robustness; phân tích lỗi.
5. **Tuần cuối**: build bundle và image, deploy Cloud Run, load test, viết báo cáo, slide, tập demo, quay video dự phòng.

## 7. Giới hạn của lần rà soát này

- Chưa có mô hình nào được huấn luyện, nên mọi giả thuyết (H2–H6) vẫn mở.
- Chính sách nền tảng (Hugging Face, Cloud Run, Kaggle) có thể đổi; kiểm lại trước khi deploy.
- Điều kiện sử dụng dữ liệu dựa trên README tác giả (mục đích nghiên cứu, không có tệp LICENSE); nếu cần dùng ngoài phạm vi môn học, liên hệ tác giả.
- 200 mục còn lại trong danh mục dataset chưa được kiểm từng nguồn.
- Công cụ `scripts/validate_docs.py` chỉ kiểm tra tài liệu và số liệu, không phải test của phần mềm chưa tồn tại.
