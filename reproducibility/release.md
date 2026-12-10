# Hồ sơ chuẩn bị phát hành

## Chuẩn bị R02, R09 và R10

Ngày 10/12/2026, Minh triển khai và kiểm chứng local trọn vẹn R02 (`#140`), R09 (`#141`) và R10 (`#142`) trên nhánh `feature/g5-explain-import-batch` (tách từ `main` sạch tại `7b7e987`, sau PR #166 đã merge R01/R08), giữ nguyên toàn bộ 61 mục đóng băng G2a/G2 (`59` tệp duy nhất, `0` sai khác).

| Phần | Trạng thái và bằng chứng |
|---|---|
| R02 — `/api/v1/explain`, `/review.html`, `/model.html` | Triển khai `word_mask_occlusion_v1` (`src/reviewtrust/explain/occlusion.py`), `POST /api/v1/explain` (4 yêu cầu/phút/peer, deadline 30 giây giữ nguyên dự đoán nền khi hết giờ và trì hoãn giải phóng `InferenceGate`), thẻ mô hình đọc từ `bundle/g4/` (`src/reviewtrust/serving/model_card.py`), tô màu độ nhạy từ trên `/review.html` (hai màu + dấu `+/−`, không phụ thuộc màu đơn thuần, ghi rõ không phải nguyên nhân) và trang `/model.html` đọc trực tiếp `/api/v1/model` (kèm ma trận nhầm lẫn 4×4 và số liệu G4). |
| R09 — `/api/v1/product/import` và UI trên `/` | Triển khai `src/reviewtrust/serving/importer.py` theo D10 (chỉ Tiki, mặc định tắt `VIETTRUST_ENABLE_PRODUCT_IMPORT=0` → 404, strict host/URL allow-list, chỉ gọi `/api/v2/products/{id}` và `/api/v2/reviews` bằng ID số, tắt redirect/cookie/env proxy, timeout 5 giây, giới hạn kích thước streaming, 1 yêu cầu/10 giây/peer và giãn cách 1 giây/lượt toàn tiến trình, bỏ thông tin người dùng và che `<PHONE>`/`<EMAIL>`/`<URL>`, không lưu dữ liệu). Kiểm lại `https://tiki.vn/robots.txt` ngày 10/12/2026 (HTTP 200, không chặn `/api/v2/products` và `/api/v2/reviews`) và chạy thử 1 sản phẩm Tiki thật (`23` review hợp lệ, danh mục `Điện Thoai - Máy Tính`, `4.429 ms`, chỉ ghi số tổng hợp). |
| R10 — `/api/v1/batch` và `/batch.html` | Triển khai `src/reviewtrust/serving/batch.py` (`multipart/form-data`, trường `file`, UTF-8 BOM tùy chọn, RFC 4180 nghiêm ngặt, ≤ 1 MiB, ≤ 200 dòng dữ liệu, bỏ và đếm dòng trống, 2 yêu cầu/5 phút/peer, deadline 120 giây, `Accept: application/json` và `Accept: text/csv` với tiền tố `'` chống công thức Excel cho `row_id`, không trả lại văn bản review) cùng `/batch.html` (tải mẫu, biểu đồ SVG theo `inference_mode`, sắp xếp theo `P(spam)`, lọc trạng thái/chế độ, tải JSON/CSV không chạy lại mô hình). Đồng bộ thanh điều hướng 5 trang và thêm `tests/web/batch.test.mjs` vào `.github/workflows/ci.yml`. |
| Smoke trên bundle phát hành thật (`a94fecde69ca`) | Chạy trực tiếp trên `models/bundles/release-20261209` (`release_bundle_verified_g4`, tổng ma trận nhầm lẫn = `3.963`): `/api/v1/explain` đạt `complete` (`9` từ, `532 ms`, khớp tuyệt đối dự đoán với `/api/v1/analyze`); `/api/v1/batch` đạt `201 ms` với sai số tối đa so với `/analyze` là `4,71e-8 <= 1e-4`, `row_id` công thức được thêm tiền tố `'` trong CSV và không lọt văn bản review. |
| Kiểm tự động local | Đạt: `61/61` hash đóng băng (`59` tệp, `0` lỗi), `ruff check .`, `mypy src` (`127` tệp), `pytest` theo marker CI (`1.010` passed, `1` skipped symlink Windows, `19` deselected), Node web (`20/20` gồm `batch.test.mjs`), Playwright Edge (`8/8` gồm `test_product_browser.py`, `test_r02_browser.py`, `test_r09_browser.py`, `test_r10_browser.py`), kiểm tài liệu `scripts/validate_docs.py` (`1.378/1.378`) và kiểm DOM không có `innerHTML`. |
| Merge | [PR #168](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/168) merge nhánh `feature/g5-explain-import-batch` vào `main` tại `15b8bfd` ngày 10/12/2026. CI `ci` và `docs` xanh trên `main`. Issue `#140–#142` đã đóng. |
| Bước tiếp theo (G5) | Gắn tag phát hành sạch (ví dụ `release-1`), build lại bundle phát hành `M4 + I2` từ commit có tag rồi thực hiện **R03** (Dockerfile `M4 + I2`), **R04** (Azure Container Apps), **R05** (load test) và **R06–R07 / W01–W04**. |

## Chuẩn bị R01 và R08

Ngày 09/12/2026, Minh hoàn thiện R01 và R08 trên nhánh `feature/neural-release-dashboard` (đã merge qua PR #166 tại `7b7e987`) sau khi đồng bộ `origin/main` tại `108cbd7` (PR #164 G4 và PR #165 E06) và nhận đủ bàn giao riêng tư Đợt 1 + 2B từ Huy.
[Hướng dẫn local](../docs/R01_R08_LOCAL_VI.md) ghi lệnh build, `scripts/smoke_test.py` và provenance đầu vào.

| Phần | Trạng thái và bằng chứng |
|---|---|
| Audit | Khớp 25 mục ở hồ sơ tag `insight-freeze` và 61 mục ở `design-freeze` (59 tệp duy nhất). Khớp SHA-256 checkpoint `M4` E01 (`b0a32525...`), `M4.calibration.json` E02 (`T = 1,2120311692266492`), checkpoint `I2` N13 (`90e26e5e...`), `event_receipt.json` (`60f5d02e...`) và 6 JSON công khai PR #164 (`ef3649e`). |
| R01 — Bundle phát hành thật | Build hai lần độc lập bằng `scripts/build_bundle.py --out models/bundles/release-20261209` cho `manifest.json` khớp từng byte (`SHA-256`: `a94fecde69ca0ee172c592a9557d15fab398d80c9d8fd31a78e9c7b2778d650d`, **`bundle_id = a94fecde69ca`**, `stage = release_bundle_verified_g4`, `test_evaluated = true`). `aggregation.json` chỉ liệt kê danh mục đã kiểm định `Điện Thoai - Máy Tính` dưới `supported_categories`; `NeuralInference` đọc `threshold` từ `insight/insight.json`, chuyển 0 token nội dung sang `EMPTY_REVIEW`, và `/api/v1/model` xuất đủ `backbone`, `window_policy` cùng `insight_threshold`. |
| R01 — Parity CPU vs G4 (`scripts/smoke_test.py --offline`) | Chạy offline (chặn socket ngoài loopback) trên `models/bundles/release-20261209` (`a94fecde69ca`) đối chiếu với dự đoán G4 đã niêm phong: **M4** `5/5` mẫu khớp argmax, **`max_abs_probability_difference = 2,41e-8 <= 1e-4`**; **I2 UIT** `5/5` mẫu khớp tập cặp và span (`18` cặp); **I2 VietTrust-Eval** `5/5` mẫu khớp tập cặp và span (`7` cặp); sản phẩm tự viết `8/8` hợp lệ (`2` điểm mạnh, `1` điểm yếu, `2` review dịch vụ). |
| R08 — Dashboard & Playwright thật | Dashboard `/` có `<select>` 12 danh mục chuẩn, liên kết `/about.html`, chân trang hiển thị `bundle_id` từ `/api/v1/model`, kiểm tra cấu trúc phản hồi fail-closed và thông báo đúng đặc tả. **Playwright Edge headless offline trên bundle phát hành thật:** `/readyz` đạt 200 sau `16,98 giây`, sản phẩm mẫu 8 review trả HTTP 200 trong `2.331 ms` (`2` điểm mạnh, `2` điểm yếu, bật "Xem bằng chứng" có `<mark>` highlight, khớp `bundle_id` trên footer và báo cáo). Bộ `tests/test_product_browser.py` synthetic: `3/3` ca đạt. |
| Hồi quy local | Pytest theo marker CI đạt 942 ca, bỏ qua 1 ca symlink Windows và loại 14 ca theo marker (gồm E06 và ca `RELEASE_STAGE` mới). Node đạt 14 ca. Playwright đạt 3 ca. Ruff, mypy (123 tệp), kiểm tài liệu (1.372/1.372) và diff đều đạt. |
| Bước tiếp theo (G5) | R01 và R08 đã hoàn tất kiểm chứng local trên bundle thật; chưa đóng G5. Vì `card.json` ghi `base_commit` và `source_sha256`, cần build lại bundle từ commit sạch có tag (ví dụ `release-1`) và chạy lại `scripts/smoke_test.py` trước khi chạy R03/R04 để lấy đúng `bundle_id` triển khai cuối. Tiếp theo: R02 (`/explain`, trang Mô hình), R09 (nhập link Tiki), R03–R05 (Dockerfile `M4 + I2`, deploy Azure, load test) và R06–R07/W01–W04. |

## B11 smoke — bản thử Goal 4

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
