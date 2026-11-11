# Rà soát D-79 và báo cáo chữ HOA/thường M1 - 11/11/2026

Huy cho phép làm hướng tiếp theo phù hợp nhất sau D-78 và yêu cầu báo cáo giải thích để gửi người kiểm thử. [Báo cáo chia sẻ](../../docs/reports/M1_CASE_REPORT_VI.md) giải thích ảnh, gợi ý của người kiểm thử, kết quả thực và bước tiếp theo. [Báo cáo kỹ thuật](../../docs/M1_LOWERCASE_EXPERIMENT_VI.md#7-bổ-sung-d-79-lowercase-trước-chuẩn-hóa-dấu-và-segmentation) giữ thêm từng lớp/confusion matrix của C. Recipe và phạm vi được ghi ở D-79 trước khi chạy. Không gửi tin nhắn hoặc tải báo cáo lên dịch vụ bên ngoài.

## Hoàn tất và bằng chứng

- Đã xác định hai ảnh đổi cả từ “bị/rất”, cùng nhãn NO-SPAM nhưng khác trạng thái. A refit tái hiện đúng hai xác suất hiển thị. Bundle prefix khớp local; không suy ra toàn bộ mã phục vụ của người nhận đã đúng. Link GitHub trả 404 với công cụ web; Drive không truy cập được. Không suy đoán nội dung Drive hoặc quyền riêng tư repo.
- Đã kiểm C lowercase nhánh word trước tone table và RDRSegmenter, giữ char như B và mọi thành phần còn lại. Dùng đủ 14.284 dòng Train và bốn manifest gốc, C=2, seed 42, fresh vocabulary/IDF/LR từng fold. Không fit trên view biến đổi hoặc validation. Không dùng official Dev/Test labels hoặc chọn lại C.
- Lượt đầu `artifacts/experiments/m1_case_position_v1/` hoàn tất 48 fit CV và ba full-Train fit cho câu tự viết. Sau đó phát hiện ràng buộc summary SHA chỉ nhận snapshot cục bộ, không nhận được một control mới có runtime khác. Sửa ranh giới replay để giữ identity khoa học và cho phép timing/commit khác; thêm regression. Giữ nguyên lượt đầu và source thực thi của nó.
- Lượt hai `artifacts/experiments/m1_case_position_verified_v1/` chạy lại đủ 51 fit với cùng recipe. Mọi xác suất của cả 12 mảng OOF trùng lượt đầu, max absolute difference bằng 0. A/B còn khớp D-78 chính xác trên ba view chung của cả bốn manifest. Không có lượt bị cắt hoặc mô hình không hội tụ.
- Sau snapshot lượt hai, sửa riêng Ruff C401 từ `set(generator)` thành set comprehension tương đương trong `validate_control`. Lưu module đã thực thi; kiểm diff chỉ có đúng phép đổi này, AST tất cả hàm khác và source hashes khác giữ nguyên. Không sửa fingerprint summary đã hoàn tất hoặc refit để chọn kết quả mới.
- [Kiểm độc lập](m1_case_position_validation.json) xác minh hash/shape 12 mảng, tính lại toàn bộ metric trên cả bốn view và toàn bộ stability metrics; kiểm các bảng Macro-F1, F1 group5, stability cv5, nhãn câu tự viết và P/R/F1/confusion C trong tài liệu với JSON. OOF chỉ ở ignored private artifacts và nạp bằng allow_pickle=False.
- C có 0 thay đổi xác suất trong tập stress hiện có. Mọi khoảng exploratory Macro-F1 C−B chứa 0. Giữ A; ưu tiên C làm ứng viên để Huy/người tích hợp quyết định chính sách case và định dạng bundle trong phạm vi riêng. Không tự tạo bundle, đổi API/web, calibration hoặc triển khai.

## Kiểm code, tài liệu và PDF

- `ruff check .`: đạt sau sửa C401; không nới cấu hình lint.
- `mypy src`: đạt, 65 source files.
- Bộ tập trung `test_case_position`, `test_m1_lowercase`, `test_classical`, `test_classical_bundle`: 23 passed.
- `pytest -q` sau thay đổi cuối: 355 passed, 3 skipped, 78,06 giây, exit 0. Ba test D05 tokenizer cần `.cache/d05-tokenizers`, hiện chưa có. PyJNIus/JVM còn diagnostic Windows access violation đã ghi ở D05; suite vẫn exit 0. Không bỏ qua failure để tạo kết quả đạt.
- Đã rà 45 Markdown theo dõi và các Markdown mới trong phạm vi M1, preprocessing, protocol, serving, trạng thái và hướng dẫn. Đồng bộ README, PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, ghi chú ML_SPEC, PREPROCESSING_VI, WEEK6_HUY_VI, model/reproducibility guide, changelog, D-79 và STE_AUDIT. Recipe ML_SPEC §4.1, phân công, lịch và gates giữ nguyên. Các tài liệu lịch sử giữ phạm vi snapshot của chúng.
- PDF sáu trang được tạo bằng ReportLab trong môi trường riêng `tmp/pdf-env/`; không đổi ML dependencies. Dùng Arial Unicode và render bằng Poppler, kiểm trực quan cả sáu trang cuối, không có chữ tràn hoặc thiếu glyph quan sát được. Trích text khớp nội dung nguồn, không có replacement character. Bản Markdown là nội dung nguồn để duyệt. PDF là artifact local dưới `output/pdf/`, bị Git bỏ qua. Validator tài liệu: 759 kiểm qua, 0 lỗi. Không xem validator như thay thế rà nội dung.
- Chưa chạy CI, commit, push, merge hoặc deploy. Không công bố private corpus, model weights, annotation, row keys hoặc row predictions. Public JSON chỉ chứa số tổng hợp và câu do người dùng cung cấp/tự viết.

## File mới trong D-79

- `configs/experiments/m1_case_position_v1.yaml`
- `src/reviewtrust/training/case_position.py`
- `scripts/run_m1_case_position.py`
- `tests/test_case_position.py`
- `docs/reports/M1_CASE_REPORT_VI.md`
- `reproducibility/metrics/m1_case_position_v1.json`
- `reproducibility/experiments/m1_case_position_review.md`
- `reproducibility/experiments/m1_case_position_validation.json`
- Local, không đưa vào Git: `output/pdf/VietTrust_M1_Bao_cao_chu_hoa_thuong.pdf` và hai thư mục thí nghiệm A/B/C dưới `artifacts/experiments/`.

## File sửa thêm trong D-79

- `.gitignore`: bỏ qua PDF sinh ra trong `output/pdf/`.
- `docs/M1_LOWERCASE_EXPERIMENT_VI.md`: thêm mục 7, giữ nguyên số D-78.
- `README.md`, `CHANGELOG.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/ML_SPEC.md`, `docs/PREPROCESSING_VI.md`, `docs/WEEK6_HUY_VI.md`, `docs/writing/STE_AUDIT.md`, `models/README.md`, `reproducibility/README.md`, `reproducibility/decisions.md`: liên kết, kết quả và bước tiếp theo hiện hành.

Danh sách tổng của cả D-78 và D-79 gồm danh sách trên cùng [inventory D-78](m1_lowercase_review.md#danh-sách-tệp-của-lượt-thay-đổi). Không sửa tiếp source D-78, JSON cũ, registry, raw data, fold manifests, segmentation cache, tài nguyên hoặc bundle đã bàn giao. Các script và môi trường sinh PDF là công cụ tạm; chúng không là dependency của runner ML.

## Phần còn lại và chủ sở hữu

Huy/người tích hợp xem trade-off SPAM-1 và chốt chính sách case trước khi yêu cầu một thay đổi bundle riêng. Nếu chọn C, cần metadata phiên bản, export/load round-trip và kiểm raw-to-API/web. Chưa có bằng chứng từ official Test, ưu thế xác nhận, calibration hoặc toàn bộ ứng dụng bên nhận. Không mở thêm HPO hoặc official held-out để giải quyết riêng vấn đề case này. Lịch neural và A04 vẫn theo kế hoạch hiện hành.
