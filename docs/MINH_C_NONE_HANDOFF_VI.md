# Bàn giao C_none cho Minh kiểm tích hợp

Gói riêng được chuẩn bị ngày 11/11/2026. Code hiện hành dùng nhánh `main`;
[PROJECT_STATUS](PROJECT_STATUS.md#2-xác-nhận-của-người-dùng-git-và-kiểm-local)
ghi lần tích hợp và bằng chứng GitHub.
Bundle và tài nguyên được gửi qua kênh riêng vì mô hình chỉ được chia sẻ phục vụ
nghiên cứu. Không gửi corpus, nhãn, OOF hoặc product keys. Không cần train lại.

**Đối chiếu 13/11 (D-84):** Huy cho phép coi tích hợp C_none của Minh đã chốt.
Chưa nhận URL công khai hoặc kiểm độc lập API/web; G1 theo [PROJECT_STATUS](PROJECT_STATUS.md).
Checker ở mục 2 chạy được trên máy Huy hoặc Minh với Python/Java, không cần GPU
hay URL. Nhận định chưa có web thuộc snapshot 13/11. Từ lượt Goal 4 ngày 14/11, Minh đã xác nhận QA web local và container đã qua smoke thật. Mở theo [hướng dẫn web](WEB_DEPLOYMENT_VI.md); Azure đã có URL công khai và qua smoke model thật theo D-93; xem hồ sơ thử cho bằng chứng và giới hạn.

## 1. Huy gửi những gì?

1. Link branch và commit bàn giao; Minh lấy code từ GitHub.
2. File riêng `VietTrust_C_none_D82_Minh.zip` cùng file `.sha256` cạnh nó, từ
   `artifacts/handoff/` trên máy Huy. Gửi qua Drive giới hạn người xem hoặc kênh riêng.
3. [Báo cáo kết quả](reports/M1_CASE_WEIGHT_REPORT_VI.md) và hướng dẫn này.

ZIP chứa `bundle/` (JSON và .npy), `resources/` (ba file VnCoreNLP đã ghim) và
README. Không cần gửi toàn bộ `artifacts/` hoặc thư mục source snapshot.
Manifest bundle phải có SHA-256
`e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`.

## 2. Minh kiểm local trước

Lấy code `main`, dùng Python 3.11, môi trường theo lock và Java 17 như
[hướng dẫn tiền xử lý](PREPROCESSING_VI.md). Có thể dùng `.venv` hiện có nếu đúng
dependencies. Giải nén ZIP vào thư mục riêng `artifacts/handoff/c_none_d82/` từ
gốc repo; trong đó có `bundle/` và `resources/`.

Trong Windows CMD, chạy:

```bat
git fetch origin
git switch main
git pull --ff-only
".venv\Scripts\python.exe" -X utf8 scripts\check_m1_candidate.py --bundle "artifacts\handoff\c_none_d82\bundle" --resources "artifacts\handoff\c_none_d82\resources"
```

Kết quả mong đợi: `status=passed`, `authored_probes=6`, max_abs_delta không vượt
1e-12. Script kiểm manifest và toàn bộ bundle hash, dùng raw adapter cùng
RDRSegmenter thật; không truy cập corpus hoặc fit. Trên Windows, nếu đường dẫn
thư mục tạm không phù hợp cho JVM, xử lý theo PREPROCESSING_VI; không đổi resources.

## 3. Kiểm API/web

Dùng `reviewtrust.models.m1_experimental.load_experimental` và `predict_raw`.
Khi dùng tài nguyên từ ZIP, khởi tạo `Segmenter(resource_dir=Path(...))` rồi
truyền vào `predict_raw`. Đầu vào là raw text, không tách từ/lowercase thêm ở API.

[Sáu probe tham chiếu](../reproducibility/experiments/d82_authored_probes.json)
là câu tự viết, không có gold. Gửi đúng text vào endpoint; so bốn xác suất với
reference hoặc loader local, trước khi làm tròn. Kiểm thêm:

- Label order NO-SPAM, SPAM-1, SPAM-2, SPAM-3; spam_probability=1−p_NO.
- Nhãn argmax và decision state theo PROJECT_SPEC §6, dùng số chưa làm tròn.
- Display text giữ nguyên Unicode/HTML/emoji; UI dùng textContent.
- Bundle có ID riêng; hiển thị rõ chưa calibration. Giữ A để đối chiếu.

Nếu API chỉ trả số đã làm tròn, đối chiếu theo độ chính xác API công bố và kiểm
bốn xác suất đầy đủ ở backend. Không kết luận mismatch model từ sai số hiển thị.

## 4. Minh gửi lại kết quả gì?

- Commit code, môi trường và manifest SHA-256 đã dùng; output lệnh check.
- Endpoint/URL thử, request/response của sáu câu tự viết và ảnh UI tương ứng.
- Pass/fail từng mục trên; nếu lỗi, bước tái hiện và log đã loại nội dung riêng tư.

Đây là kiểm tích hợp experimental. Quyết định thay production và nghiệm thu G1
vẫn theo nhóm. C_none có bằng chứng ổn định case trên tập đã kiểm, nhưng SPAM-1
F1 group-CV có trade-off; xem báo cáo trước khi chấp nhận mức lỗi.
