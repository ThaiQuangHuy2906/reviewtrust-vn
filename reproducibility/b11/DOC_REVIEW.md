# Rà tài liệu Goal 4 — 14/11/2026

Đã rà danh mục 64 Markdown được Git theo dõi, nội dung liên quan B04/B05/B11,
model hiện hành, quy trình và gate; rà thêm tài liệu mới của lượt này.
Đọc lại diff nội dung sau validator. Validator không thay rà nội dung.

## Đồng bộ hiện hành

- PROJECT_STATUS, ROADMAP và IMPLEMENTATION_PLAN ghi code/smoke local, phần còn chờ và người phụ trách Minh.
- README dẫn [runbook](../../docs/WEB_DEPLOYMENT_VI.md); runbook giữ lệnh local, context, Docker và chuẩn bị Azure theo D-93.
- B04 và hướng dẫn C_none dẫn [release smoke](../release.md), phân biệt checkout đã merge PR #94 với Goal 4 chưa commit/push.
- D-92 ghi routing tạm và giới hạn proxy trước khi đổi hành vi. Không đổi model, dữ liệu, tiền xử lý hoặc protocol.
- CHANGELOG, chỉ mục reproducibility và STE_AUDIT ghi phạm vi thay đổi. Tiếng Anh mới là STE-INSPIRED.
- Lịch, phân công, corpus hash và metric giữ nguyên. D-93 bổ sung lựa chọn Azure vào đặc tả, không đổi giao thức khoa học. Hướng dẫn R03 được sửa để không mô tả B11 như model giả.

Các hướng dẫn gán nhãn, Kaggle, GPU và các phần khoa học khác không bị thay đổi.
Snapshot có ngày, báo cáo thí nghiệm và đề cương đã phát hành giữ ý nghĩa lịch sử.
Các câu “chưa có web” trong snapshot cũ không được dùng làm trạng thái hiện hành.

## Việc chưa giải quyết

| Mục | Người phụ trách / bước tiếp |
|---|---|
| B05 kiểm browser tự động | Minh đã xác nhận QA thủ công local; không suy ra browser tự động hoặc thông tin thiết bị chưa ghi |
| B11 image/audit | Docker Linux build/run, integrity, offline và hash/file scan `/app` đã qua; pip-audit/full gitleaks còn chờ phát hành |
| Azure | Subscription Enabled, spending limit On; Malaysia West, registry riêng tư, managed identity và cảnh báo 10 USD/tháng đã xác minh. Số dư/hạn dùng còn chờ |
| URL/registry digest/cloud startup/cold start | URL và digest đã kiểm; số đo scale-from-zero theo release smoke. p95 và peak RSS thuộc lượt load test phát hành |
| CI và merge Goal 4 | Chưa push hoặc mở PR; không suy ra từ kiểm local |
| G0/G1 và phần việc của Huy | Chủ sở hữu theo PROJECT_STATUS; không đóng trong lượt này |
| Văn bản hỏng dấu từ trước | Mục cuối hồ sơ B04 và STE_AUDIT §38 giữ snapshot tích hợp cũ; nội dung hiện hành đúng nằm ở PROJECT_STATUS và D-91. Không suy diễn số liệu từ đoạn hỏng dấu |

Không còn mâu thuẫn trạng thái Goal 4 đã biết trong hướng dẫn hiện hành sau đồng bộ.
Các thiếu sót môi trường và kiểm chưa chạy được giữ riêng trong release smoke.

## Lượt tiếp sau xác nhận của Minh

Đã đồng bộ trạng thái sau khi Minh xác nhận web local và cho tiếp tục B11.
Docker Desktop và Google Cloud CLI đã cài; chưa đăng nhập cloud vì Minh chọn làm sau.
Đã ghi lần readiness 503 do thiếu JAVA_HOME, bản sửa JRE, ba pin phụ thuộc gián tiếp,
542 test Python và smoke container thật. Giữ snapshot kiểm lượt đầu riêng.
Startup 4,299 giây là phép đo local, không phải cold start Cloud Run; số RAM là snapshot, không phải peak RSS.

## D-93 — Chọn Azure, 14/11/2026

Đã rà lại toàn bộ danh mục Markdown được Git theo dõi và các tham chiếu nơi triển khai. Đã đồng bộ README, hai spec liên quan, kế hoạch, sản phẩm nộp, status, roadmap, hướng dẫn và release. Các tham chiếu Cloud Run còn lại thuộc snapshot có ngày, lịch sử D-09/D-92, nguồn giá hoặc phương án thay thế. Bản ghi thử cũ không phải trạng thái hiện hành.

Azure CLI chưa thấy trong PATH. Minh đã báo đăng ký tín dụng sinh viên thành công, nhưng subscription và deployment chưa được công cụ xác minh. Không còn mâu thuẫn nơi triển khai hiện hành đã biết; URL, số dư/hạn dùng, quota/vùng, ngân sách và phép đo cloud vẫn chờ Minh đăng nhập để kiểm.

Kiểm local sau cập nhật D-93: Ruff qua; mypy qua 85 file; pytest có 542 test qua, một cảnh báo, mã thoát 0 trong 118,74 giây. PyJNIus vẫn in chẩn đoán Windows access violation đã ghi ở D05/D-92; suite tiếp tục và qua, không coi chẩn đoán đó là đã sửa. Validator tài liệu có 965 kiểm qua, không lỗi; `git diff --check` qua. Đây không phải CI hoặc bằng chứng triển khai Azure.

## Lượt deploy Azure — D-93

Đã rà lại toàn bộ danh mục Markdown và các tham chiếu triển khai. Đồng bộ README, status, roadmap, kế hoạch, hướng dẫn, đề mục sản phẩm nộp, handoff và release theo bằng chứng cloud thật. Giữ các snapshot có ngày, lịch sử D-09/D-92 và các hướng dẫn khoa học. Các ghi nhận “chưa đăng nhập/chưa deploy” ở mục D-93 trước là snapshot trước lượt triển khai này.

CLI 2.92.0 đã xác minh subscription Enabled và spending limit On. Registry, budget, identity, môi trường và URL đã có bằng chứng. GET độc lập xác nhận budget 10 USD và các notification; chín đường dẫn cùng analyze qua. Không có browser kết nối; không lưu dự đoán. Mọi số dư, hạn dùng tín dụng, p95 và peak RSS chưa đo giữ pending. Không coi deployment là CI/merge hoặc gate nhóm.

Đã đo từ 0 replica: `/readyz` trả 200 sau 4,462811 giây và replica mới có bằng chứng control plane. Rà lần cuối toàn bộ Markdown được theo dõi và các tài liệu mới; các tham chiếu còn chờ deployment trong snapshot lịch sử giữ nguyên ngày. Không còn mâu thuẫn trạng thái cloud hiện hành đã biết. Giữ riêng kiểm local, nghiệm thu thủ công, HTTP cloud, CI/merge và group gate.

[Snapshot kiểm Azure](validation_azure.json) ghi Ruff, mypy, 542 test Python và 10 test JavaScript qua. Chẩn đoán PyJNIus trên Windows và cảnh báo Starlette vẫn được ghi; không coi là đã sửa. Validator tài liệu và `git diff --check` qua sau đồng bộ. B05/B11 có bằng chứng hoàn tất phạm vi triển khai, nhưng Goal 4 chưa commit/push; G1/G5 do nhóm nghiệm thu riêng.
