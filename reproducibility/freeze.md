# Hồ sơ đóng băng VietTrust

## G2a — NOT READY

| Thành phần chốt | Danh tính hoặc bằng chứng | Phần còn chờ |
|---|---|---|
| A04 | [Receipt đã thống nhất](agreement/dev_adjudication_20261114.json) | Nhận đủ ba tệp riêng tư đúng SHA-256 trên máy Minh |
| IB, I0, I1 | [Kết quả UIT Dev](metrics/insight_dev.json), B07/B08 đã merge | Kiểm lại danh tính từ cây Git của commit sẽ gắn tag |
| `lexicon_v1`, `clauses_v1` | I0 SHA-256 `c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee`. `clauses_v1` trong `text/clauses.py` | Đối chiếu N14 đủ bốn mô hình rồi kiểm đúng cây Git |
| I2 | [Cấu hình](../configs/insight/i2_screen_v1.yaml), mã runner tại `7bbd252` | Đủ bảng Dev 11 fit, backbone, revision, learning rate, ngưỡng chung và hash trọng số seed 42 |
| ReviewInsight runtime | N15 theo ML_SPEC §16.6 | A04 gold NO-SPAM, kết quả I2, bootstrap và số đo CPU khi cần |
| `routing_v1`, `relevance_v1`, `aggregate_v1` | 19 fixture, `m_min = 2`, demo B10 M1 + I0 | Kiểm web trong trình duyệt, resource và chế độ N19 trên A04 Dev |
| Danh sách loại N19 | [Bản nháp có hash](../configs/relevance/product_types_v1.yaml.sha256) | Rà năm sản phẩm đầu. Giữ hash cố định khi đo năm sản phẩm sau. Chờ quyết định `active` hoặc `display_only` |
| B12 | [Policy, reference và metrics](../src/reviewtrust/evaluation/endtoend.py), test tổng hợp trên review tự viết | Huy và Minh cùng rà cách dùng trong sự kiện Test |
| Phạm vi | D-104 giữ I2, MatchGate và VietTrust-Swap | Xác nhận N20 của Huy và Minh |

Xem [bằng chứng 08/12](g2a/README.md) và [runbook G2a](../docs/G2A_MINH_VI.md).
Commit `main` sẽ gắn tag, hash tại commit đó và `insight-freeze` đều đang chờ.
Sau khi merge qua PR, đối chiếu trên cây Git của đúng commit `main` sẽ gắn tag.
Ghi ánh xạ commit/tag khi có phê duyệt chung theo IMPLEMENTATION_PLAN §6.1.
