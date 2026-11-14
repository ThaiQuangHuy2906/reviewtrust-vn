# B11 smoke — bản thử Goal 4

**Ngày:** 14/11/2026 · **Phụ trách:** Minh (SV2) · **Quyết định:** D-92, D-93.
Đây là hồ sơ thử M1, chưa phải phát hành G5.
[Hướng dẫn thao tác](../docs/WEB_DEPLOYMENT_VI.md) giữ lệnh local, Docker và hướng dẫn vận hành Azure.

| Hạng mục | Bằng chứng hiện hành |
|---|---|
| Checkout nguồn | Các phép thử bắt đầu từ `92c13fe` trên nhánh `feature/review-web-cloud-run`. Phần triển khai đã merge qua PR #95 tại `23f85b0`; các kiểm PR thành công khi đối chiếu ngày 14/11 |
| Artifact nguồn | `configs/serving/model_v1.yaml` → `models/m1_c_none_d82`; manifest `e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175` |
| Bundle ID/model | `e5ca048cedfb` / `M1_experimental`; chưa calibration/Test/G5 |
| Model + Java local | [Smoke thật](b11/local_model_smoke.json): năm endpoint 200, direct/API parity bằng 0; sáu cặp hoa/thường tự viết có sai số bằng 0 |
| HTTP local thật | [Smoke HTTP](b11/local_http_smoke.json): web, asset, API và readiness 200; context có cảnh báo không dùng; không lưu prediction values |
| Base image | [OCI index đã kiểm](b11/base_image.json); Python 3.11.18 slim-bookworm, đối chiếu hash byte từ Docker Hub |
| Private context | Script đã tạo context, kiểm bundle và ba tài nguyên D05, tone; chỉ sao chép allow-list, không sửa nguồn |
| Context chạy bằng Python máy chủ | `build/b11-context-final`, 109 file trong manifest; integrity check qua, model/Java thật đạt ready/analyze/web 200. Đây chưa phải Linux container |
| Kiểm tự động local | Lượt tiếp B11: 542 test Python qua, Ruff/mypy qua; [snapshot trước](b11/validation.json) giữ 541 test và 10 test JavaScript. [Kiểm B11 tiếp theo](b11/validation_docker.json) giữ bằng chứng mới |
| QA giao diện local của Minh | Minh xác nhận đã mở web, tự kiểm thấy ổn và cho tiếp tục B11. Đây là xác nhận thủ công của người dùng, không phải quan sát browser tự động; thiết bị/browser cụ thể chưa được ghi |
| Docker build/run | Đã cài Docker Desktop 4.99.0, Engine Linux 29.9.3; build `linux/amd64` và chạy 2 CPU/4 GiB, UID/GID 10001. [Smoke container](b11/docker_smoke.json), [HTTP thật](b11/docker_http_smoke.json) |
| Runtime container | `pip check`, integrity và health qua; warm-up không có mạng qua. Bản sao bundle hỏng bị chặn readiness 503. [Kiểm runtime](b11/docker_runtime_checks.json) |
| Đích cloud | Azure Container Apps tại Malaysia West; CLI 2.92.0. Subscription Enabled, spending limit On; số dư/hạn dùng tín dụng còn chờ |
| Subscription/region/service/registry/budget | `rg-viettrust-demo`, `malaysiawest`, `viettrust-demo`; registry Basic riêng tư `viettrustminhcf34d9af`; managed identity chỉ có AcrPull trên registry. Cảnh báo 10 USD/tháng ở 80%/100% actual và 100% forecast gửi theo vai trò Owner trên toàn subscription |
| URL công khai / registry image digest | [Demo](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/review.html); registry digest `sha256:ab0059a2dafa570971fd0c31d1d8b213342f0dbe3cc6cf3a32f17b08b25edfec`, trùng image đã qua kiểm local. Revision Azure `viettrust-demo--latest` |
| HTTP cloud | [Smoke Azure](b11/azure_http_smoke.json): chín đường dẫn và analyze 200, đúng bundle; [metadata](b11/azure_deployment.json) ghi cấu hình thực tế, budget và giới hạn |
| Startup local | 4,299 giây từ trước `docker run` đến GET `/readyz` thành công đầu tiên, container mới trên máy local; không gọi là cold start Azure hoặc Cloud Run |
| Cloud khởi động từ 0 replica | [Số đo Azure](b11/azure_cold_start.json): control plane báo 0 replica, GET HTTPS `/readyz` kích hoạt replica mới và trả 200 sau **4,462811 giây**; một lần đo, gồm mạng và startup nền tảng. Không phải startup riêng tiến trình hoặc p95 |
| p95 / peak RSS | Chờ lượt load test phát hành. Một snapshot local `docker stats` là 223,8 MiB/4 GiB; không phải peak RSS |
| CI / merge Goal 4 | Pending; không push, mở PR hoặc merge trong lượt này |

B05 đã có code, test DOM/logic, tích hợp API thật và xác nhận QA local từ Minh. Ghi nhận nghiệm thu local của người dùng; chưa có kết quả browser tự động hoặc thông tin thiết bị cụ thể.
B11 đã qua build/smoke local và đã deploy Azure công khai bằng cùng image/model thật. URL, registry digest, subscription và budget đã xác minh. Đã đo startup từ 0 replica riêng, không suy ra từ smoke warm. B05/B11 hoàn thành phạm vi web, Docker và demo công khai; bàn giao Git và gate nhóm giữ riêng.
G0/G1 và công việc của Huy không được đóng từ bằng chứng này.

## Giới hạn vận hành

- Direct-peer rate limit được giữ theo D-92; proxy có thể gộp client. Không tin X-Forwarded-For tùy ý.
- Không có browser kết nối để xác nhận contrast, responsive layout, zoom hoặc bàn phím.
- Linux dependency resolution và `pip check` đã qua. Đã so hash/danh sách 109 file bake trong `/app` và quét mẫu private key/token, không có hit. Đây không phải toàn bộ gitleaks hoặc pip-audit; audit lỗ hổng phụ thuộc còn chờ phát hành.
- Lần chạy container đầu trả 503: PyJNIus không tìm thấy JRE vì thiếu `JAVA_HOME`. Đã tái hiện riêng constructor, đặt `/usr/lib/jvm/java-17-openjdk-amd64` và build lại. Không đổi byte model, segmenter hoặc manifest. Giữ thất bại này trong hồ sơ thay vì coi lần đầu đã qua.
- Có cảnh báo Starlette TestClient về httpx trong môi trường đã ghim. Không đổi pin để che cảnh báo.
- PyJNIus in chẩn đoán Windows `access violation` trong full pytest; suite vẫn kết thúc mã 0; lượt Azure có 542 test qua, giống hiện tượng D05 đã ghi. Không coi chẩn đoán đó là đã sửa.
- JVM treo vĩnh viễn vẫn cần host dừng tiến trình theo giới hạn B04/D-89.

## Vận hành và bước tiếp theo

Mở [web Azure](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/review.html) để demo; không cần bật máy local.
Minh đã xác nhận QA local; browser tự động cloud chưa có kết nối. Kiểm bổ sung trên điện thoại hoặc browser cá nhân vẫn hữu ích.
Không nâng cấp subscription hoặc gỡ spending limit. Min 0/max 2 replica; registry Basic vẫn tính tín dụng khi compute scale về 0.
Giá niêm yết lúc kiểm: registry 0,1666 USD/ngày (~5 USD/30 ngày); compute 2 CPU/4 GiB khoảng 0,2592 USD/giờ hoạt động trước free grant và phí khác. Đây không phải hóa đơn hay cam kết chi phí.
Budget alert không dừng dịch vụ ở 10 USD; spending limit sinh viên vẫn On. Chưa kiểm email cảnh báo thực nhận.
Đóng CI/merge hoặc gate nhóm cần bằng chứng riêng. Bundle phát hành G5, load test và audit đầy đủ vẫn theo lịch.

## Sai khác và thất bại đã xử lý trên Azure

- API environment từ chối chuỗi log destination `none`; JSON null được chấp nhận. Không tạo Log Analytics workspace.
- API báo hạn chế Express với revisionSuffix. Bỏ tên tự đặt và để Azure sinh `viettrust-demo--latest`; digest ảnh vẫn cố định, health probes và cấu hình 2 CPU/4 GiB, scale 0–2 được GET xác nhận.
- Lệnh PUT budget chờ lâu sau khi server đã áp dụng. Đã dừng tiến trình chờ; GET độc lập xác nhận budget và notification đều lưu đúng.
