# Bàn giao G2a của Minh

Ngày 08/12/2026. Worktree triển khai `feature/g2a-product-report` bắt đầu từ
`348ec4e`. Worktree thí nghiệm I2 tại `artifacts/i2-worktree` dùng commit
`7bbd252`. [Runbook](../../docs/G2A_MINH_VI.md) giữ lệnh chạy và cách tiếp tục.
[Hồ sơ QA](validation_20261208.json) ghi kiểm local trên commit sạch.

| Việc | Bằng chứng local | Còn chờ |
|---|---|---|
| B09 · Minh | Mã dùng chung của routing, relevance và aggregation. Test đọc 5 fixture A và 14 fixture G trực tiếp từ SYSTEM_SPEC | Ghép danh sách và chế độ đã chốt ở N19 |
| B10 · Minh | Smoke M1 C_none + I0. API và dashboard trả 200. 8 review tự viết cho 2 điểm mạnh, 1 điểm yếu và 6 bằng chứng | Xác minh trong trình duyệt và tích hợp chính sách MatchGate đã chốt |
| N13 · Minh | Kế hoạch 11 fit. Một epoch timing PhoBERT chạy trên RTX 4060 Laptop 8 GiB với PyTorch `2.15.0+cu132`. Epoch gồm Train 64,63 s và Dev BCE 3,28 s, tổng 67,91 s. 7.785 Train và 1.112 Dev. [Snapshot screen](n13_progress_20261208.json) ghi các fit đã có đủ trọng số và kết quả | Hoàn tất screen, lựa chọn, replication và bảng tổng hợp |
| N14 · Minh | [Bảng UIT Dev](../metrics/insight_evidence_dev_20261208.json) cho IB và I0. Đã khớp lại I1 B08 với `C=2`, ngưỡng 0,3 | I1 có một review với cùng điểm cao nhất tại hai offset. Cần nhóm xác nhận quy tắc. Chấm I2 seed 42 với cấu hình N13 |
| N15 · Minh | Có kiểm A04 theo receipt, tính điểm Dev và CI bootstrap. Lệnh local gặp lỗi thiếu ba tệp adjudicated trước khi chấm | A04, kết quả I2 và số đo ngân sách CPU theo SYSTEM_SPEC §7 |
| N19 · Minh | [Danh sách nháp](../../configs/relevance/product_types_v1.yaml). 32 thuật ngữ xuất hiện trên 13.982 dòng tên sản phẩm đủ điều kiện. Tra manifest bằng ID để loại 302 dòng thuộc 30 sản phẩm Eval test | Rà trên năm sản phẩm Dev đầu. Đo chính sách trên năm sản phẩm cuối sau khi có A04 và N15 |
| B12 · Huy + Minh | Hàm nhận dữ liệu đã cung cấp và test với sản phẩm tự viết | Huy và Minh cùng rà |
| N20 · Huy + Minh | [Bảng điều kiện freeze](../freeze.md) | Các điều kiện trên, kiểm phiên bản merge và xác nhận chung |

Timing I2 ở `artifacts/i2-worktree/artifacts/i2_screen_v1/timing/i2-phobert-0-s42/result.json`
có SHA-256 `2f565d9c20f37836b533969a78342357268423c9e26512066157103d3d81e9e3`.
Lượt đo timing nằm ngoài phép chọn N13. Runner của lượt screen hiện giữ xác
suất sigmoid, trọng số và mã dòng trong thư mục riêng. Phần xuất logit gốc
còn chờ. Hợp đồng chưa chọn giữa hai mệnh đề cùng điểm ở các offset khác nhau.
Nếu gặp trường hợp đó, phần evidence của mô hình chờ xác nhận.

Minh gửi `A04.zip` ngày 08/12. SHA-256 trùng gói SV2 trong
`data/annotations/handoff/`. Gói có ba tệp nhãn Dev của SV2. Bộ adjudicated
trong [receipt](../agreement/dev_adjudication_20261114.json) dùng bản SV1 theo
quyết định của nhóm và còn thiếu trên máy Minh.

Đối chiếu tài liệu theo nguồn điều khiển của AGENTS. Cập nhật các trang hiện
hành và giữ nguyên các bản chụp lịch sử. Bản thử B10 chưa phải bundle phát
hành. G2a còn mở.
