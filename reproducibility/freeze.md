# Hồ sơ đóng băng VietTrust

## G2a — NOT READY

| Thành phần chốt | Danh tính hoặc bằng chứng | Phần còn chờ |
|---|---|---|
| A04 | [Receipt đã thống nhất](agreement/dev_adjudication_20261114.json). Ba tệp riêng tư đã khớp SHA-256 trên máy Minh ngày 08/12 và đã dùng cho N15, N19 | Đối chiếu biên nhận khi nghiệm thu |
| IB, I0, I1 | [Kết quả UIT Dev](metrics/insight_dev.json), B07/B08 đã merge | Kiểm lại danh tính từ cây Git của commit sẽ gắn tag |
| `lexicon_v1`, `clauses_v1` | I0 SHA-256 `c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee`. [Bảng N14 theo D-113](metrics/insight_evidence_dev_d113_20261208.json) có kết quả IB, I0, I1 và I2 | Đối chiếu phiên bản và hash trên commit sẽ gắn tag |
| I2 | [Bảng Dev đủ 11 lượt](metrics/insight_i2_uit_dev_20261208.json). Lượt huấn luyện tại `7bbd252`. Trọng số seed 42 và 11 bộ logit đã qua kiểm hash | Đối chiếu danh tính trên commit sẽ gắn tag |
| ReviewInsight runtime | [N15 chọn I2](metrics/insight_runtime_decision_20261208.json). I2 hơn I1 `0.11418` pair micro-F1 trên 71 review gold NO-SPAM. [Benchmark CPU theo D-113](metrics/insight_runtime_cpu_d113_20261208.json) đạt hai ngưỡng | Đối chiếu ID, revision, ngưỡng và hash với commit sẽ gắn tag |
| `routing_v1`, `relevance_v1`, `aggregate_v1` | 19 fixture, `m_min = 2`, demo B10 M1 + I0 đã kiểm trong Chrome. Bản thử dùng cấu hình MatchGate đã đo ở N19 | Đối chiếu phiên bản trên commit sẽ gắn tag |
| Danh sách loại N19 | [Bảng Dev](metrics/matchgate_dev_d113_20261208.json). [Hash đã đo](../configs/relevance/product_types_v1.yaml.sha256). [Cấu hình](../configs/relevance/matchgate_v1.yaml) đặt `display_only` do tỷ lệ loại nhầm 3/54 vượt 5%. Checker đã đạt với hai ngoại lệ [D-114](decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19) | Đối chiếu hash, chế độ và ngoại lệ trên commit sẽ gắn tag |
| B12 | [Policy, reference và metrics](../src/reviewtrust/evaluation/endtoend.py). Test local kiểm ghép theo định danh, tên policy sai và dữ liệu tự viết | Huy và Minh cùng rà cách dùng trong sự kiện Test |
| Phạm vi | D-104 giữ I2, MatchGate và VietTrust-Swap | Xác nhận N20 của Huy và Minh |

Xem [bằng chứng 08/12](g2a/README.md) và [runbook G2a](../docs/G2A_MINH_VI.md).
Commit `main` sẽ gắn tag, hash tại commit đó và `insight-freeze` đều đang chờ.
B12 và B10 đã qua [kiểm hồi quy local](g2a/README.md#kiểm-hồi-quy-trước-n20).
Huy rà lại [bản sửa P1 và P2](g2a/README.md#sửa-p1-và-p2-của-pr-155) trên
PR #155 trước N20.
Sau khi merge qua PR, đối chiếu trên cây Git của đúng commit `main` sẽ gắn tag.
Ghi ánh xạ commit/tag khi có phê duyệt chung theo IMPLEMENTATION_PLAN §6.1.
