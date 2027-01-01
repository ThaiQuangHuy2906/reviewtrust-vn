# Vận hành Web App, đóng gói bundle `M4 + I2` và triển khai Azure Container Apps

Tài liệu hợp nhất hướng dẫn chạy Web App local, xây dựng và kiểm chứng bundle phát hành `M4 + I2`, đóng gói Docker và vận hành dịch vụ công khai trên Azure Container Apps. Mọi thông số triển khai và kết quả tải chính thức được đối chiếu tại [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--release-3-18122026), [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json), [release3_r05_load_test.json](../reproducibility/release/release3_r05_load_test.json) và [PROJECT_STATUS](PROJECT_STATUS.md).

## 1. Trạng thái triển khai hiện hành

### 1.1 Bản công khai trên Azure Container Apps (`release-3`)

- **URL công khai:** [https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/)
- **Trạng thái đối chiếu ngày 20/12/2026:** bản **`release-3`** (Web App v2 + đính chính khoa học D-131, build từ commit `ebc7b5979eafa77324a8608d9baf5c323a80b736`, annotated tag `release-3` `c445895d...` đã đẩy lên `origin`) đang chạy công khai ở chế độ `Single` (`viettrust-demo--latest`), HTTPS-only (`allowInsecure = false`), `2 vCPU / 4 GiB`, `minReplicas = 0 / maxReplicas = 2`, **`VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`** (tắt nhập link Tiki trên cloud, `/api/v1/product/import` trả `404`), `spendingLimit = On`, đã qua xác minh độc lập từ mạng phía Huy ngày 20/12/2026 ([D-132](../reproducibility/decisions.md#d-132--xác-minh-độc-lập-release-3-trên-azure-và-đồng-bộ-hồ-sơ-slide-bảo-vệ)).
- **Định danh artifact (`release-3`):** `bundle_id = 0f54d7e49fa0` (`M4 + I2`, `T = 1,212031`, `manifest.json` SHA-256 `0f54d7e49fa0a823cca91b62ae3c32518855b34e471bb71c8d20112e05312ef2`, `vncorenlp-serving-v1`), OCI index `sha256:be8c04c54540e17435a67f4fd051ff95a75258be704ac8369e9c64c539e022ea`, platform manifest `linux/amd64` `sha256:5c31047d97620c4ee1175be9014e30de4df9f356ca491d3178326d46821c73b6`, config `sha256:4049663e64cbc643d49d19497cf2c07eb12cc432e545a55d1b54f525973c76c3`.
- **Phương án phục hồi (Rollback đã duyệt):** giữ nguyên **`release-2`** trong ACR (`viettrustminhcf34d9af.azurecr.io/viettrust@sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea`, `bundle_id = 2377ef1b19bb`, commit `c506451`). `release-1` tiếp tục bị loại khỏi rollback do R06 credential FAIL.
- **Hồ sơ nghiệm thu công khai:** [hồ sơ phát hành `release-3`](../reproducibility/release.md#phát-hành-g5--release-3-18122026), [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json) và [release3_r05_load_test.json](../reproducibility/release/release3_r05_load_test.json).

### 1.2 Web Application nâng cấp trên `main` và bàn giao `release-3` cho Minh

Bản thiết kế lại toàn diện giao diện sản phẩm Web App (`web/`, 6 trang theo hệ thiết kế *Editorial Paper & Forest Ink*: `/`, `/review.html`, `/batch.html`, `/explore.html`, `/model.html`, `/about.html`, kèm `web/css/{app,product,review,explore,research,fonts}.css` và `web/js/ui-motion.mjs`), Execution Trace tùy chọn (`?include_trace=1` trên `POST /api/v1/analyze` và `POST /api/v1/product/analyze`), đóng gói đủ 22 tệp font tự chủ `web/fonts/*.woff2` cùng `web/fonts/OFL-1.1.txt` với `Content-Type: font/woff2` (`VT-11`, `VT-12`) đã được hợp nhất vào `main` ngày 18/12/2026 qua [PR #182](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/182) (`56a6ce4`), kèm đính chính khoa học trước bảo vệ tại [PR #184](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/184) (`ebc7b59`, [D-131](../reproducibility/decisions.md#d-131--đính-chính-khoa-học-trước-bảo-vệ-errata-cho-presentation-webmodelhtml-và-ghi-chú-đính-chính-có-truy-vết-cho-freezemd-dòng-74)).

Theo phân công bàn giao ([D-130](../reproducibility/decisions.md#d-130--đóng-gói-bàn-giao-cuối-hợp-nhất-pr-182-xác-nhận-nộp-model-report-và-bàn-giao-release-3-cho-minh)), Minh đã build lại bundle `release-3` chính thức trên checkout `main` sạch `ebc7b59` (`bundle_id = 0f54d7e49fa0`, `181/181` `source_sha256` khớp trên cùng checkout, không dùng lại ứng viên tiền merge `release-3-candidate` `8091c5b08ba1`), hoàn tất kiểm định container local (R03, quét luồng OCI R06, Playwright Edge R08 đủ 6 trang), đẩy lên ACR và triển khai thành công lên Azure Container Apps với cold start `26,462 s`, R05 5 phút sạch đạt 4/4 ngân sách `SYSTEM_SPEC §7` và giữ `release-2` làm bản rollback.

## 2. Chạy Web Application tại máy local (`M4 + I2`)

### 2.1 Khởi chạy nhanh trên Windows

Yêu cầu: `.venv` (Python 3.11 theo `requirements.lock`), Java 17 và bundle cục bộ tại `models/bundles/release-3/` (có thể ghi đè đường dẫn bằng biến môi trường `VIETTRUST_BUNDLE`; bản lịch sử `models/bundles/release-2-final-20261211/` được giữ nguyên riêng). Từ thư mục gốc repository trong Command Prompt:

```bat
OPEN-WEB-APP.cmd
```

Đợi khoảng 15–20 giây để warm-up `M4 + I2` và VnCoreNLP, sau đó mở `http://127.0.0.1:8000/`.

### 2.2 Khởi chạy thủ công bằng PowerShell

```powershell
$env:PYTHONPATH = "$PWD\src"
$env:VIETTRUST_BUNDLE_MODE = "release"
$env:VIETTRUST_BUNDLE = "$PWD\models\bundles\release-3"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
.\.venv\Scripts\python.exe -X utf8 -m uvicorn reviewtrust.serving.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers --log-config configs/serving/logging_v1.yaml
```

Để chạy bản thử legacy M1 (`models/m1_c_none_d82`, `bundle_id = e5ca048cedfb`, chưa hiệu chỉnh, chỉ đọc review), đặt `VIETTRUST_BUNDLE_MODE = "legacy"` và `VIETTRUST_BUNDLE = "$PWD\models\m1_c_none_d82"`.

Các tuyến chính khi server sẵn sàng (`/readyz` trả `200`):

- Giao diện web: `/` (Phân tích sản phẩm), `/review.html` (Kiểm tra một review), `/batch.html` (Hàng loạt CSV), `/explore.html` (Cách hoạt động & Theo dõi xử lý), `/model.html` (Nghiên cứu & Đánh giá mô hình), `/about.html` (Giới thiệu).
- API: `/healthz`, `/readyz`, `/docs` (OpenAPI), `GET /api/v1/model`, `POST /api/v1/analyze` (hỗ trợ `?include_trace=1`), `POST /api/v1/explain`, `POST /api/v1/product/analyze` (hỗ trợ `?include_trace=1`), `POST /api/v1/batch`, `POST /api/v1/product/import` (chỉ bật khi `VIETTRUST_ENABLE_PRODUCT_IMPORT=1`).

## 3. Xây dựng và kiểm chứng bundle phát hành `M4 + I2` (R01 / R08)

Chuẩn bị tài nguyên Java 17 theo [hướng dẫn tiền xử lý](PREPROCESSING_VI.md), bản sao snapshot tokenizer `vinai/phobert-base` đúng revision `01daacda68afe13d83023d16ec647239e344a1e6`, và hai tệp giấy phép trong `artifacts/r01-licenses/` (`phobert-LICENSE` từ commit `7b4a3e3` và `vncorenlp-LICENSE` từ commit D05 `62bbc58`).

Đầu vào riêng tư đã đóng băng dùng cho bundle phát hành:

- Checkpoint `M4` (E01, seed 42): `artifacts/e01/jobs/E01.M4.phobert.lr2e-05.ep2.seed42/checkpoints/final.safetensors` (`SHA-256: b0a325251fe38acc7f9db68eb0f6909ca8318983bc0eeada5941981b8dd4de8e`).
- Hiệu chỉnh `M4` (E02): `artifacts/e02/M4.calibration.json` (`T = 1.2120311692266492`, xem [calibration.json](../reproducibility/metrics/calibration.json)).
- Checkpoint `I2` (N13, seed 42): `SHA-256: 90e26e5e1bd2a6f2f8194f49398e182f40defec5025be10f7a2742aa7e3d6ebc`.
- Biên nhận G4 (`artifacts/predictions/test_event/event_receipt.json`, `SHA-256: 60f5d02ee38f6339b297f2a91170387f63121a11653f73c8a2bdf699f6ee3735`) và 6 JSON tổng hợp trong `reproducibility/metrics/`.

### 3.1 Đóng gói serving segmenter (D-129) và bundle phát hành

Từ thư mục gốc repository trên Command Prompt, đặt các biến môi trường `VIETTRUST_RESEARCH_JAR`, `VIETTRUST_JAVA_DEPS` (theo [serving_segmenter_v1.json](../reproducibility/release/serving_segmenter_v1.json)) và `VIETTRUST_TOKENIZER_SNAPSHOT`:

```bat
git status --porcelain
git rev-parse HEAD
.venv\Scripts\python.exe -X utf8 scripts\build_serving_segmenter.py "%VIETTRUST_RESEARCH_JAR%" "%VIETTRUST_JAVA_DEPS%" build\vncorenlp-serving-v1
.venv\Scripts\python.exe -X utf8 scripts\build_bundle.py --out models\bundles\release-3 --tokenizer-snapshot "%VIETTRUST_TOKENIZER_SNAPSHOT%" --serving-segmenter build\vncorenlp-serving-v1
.venv\Scripts\python.exe -X utf8 scripts\smoke_test.py --bundle models\bundles\release-3 --handoff "<PATH_TO_HANDOFF_ZIP>" --samples 5 --offline
```

*(Thay `<PATH_TO_HANDOFF_ZIP>` bằng đường dẫn cục bộ tới gói handoff G4/G5 riêng tư.)* Vì `card.json` ghi `base_commit` và `source_sha256`, mọi bundle phát hành chính thức phải được build từ commit sạch có tag phát hành.

### 3.2 Kiểm thử tự động và trình duyệt

```powershell
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe src
.venv\Scripts\pytest.exe -q -m "not data and not java and not slow and not network"
.venv\Scripts\python.exe -I scripts/validate_docs.py .
node --test tests/web/*.test.mjs
```

Khi máy cài `playwright==1.60.0` và Microsoft Edge, chạy thêm các kiểm thử trình duyệt:

```powershell
$env:VIETTRUST_PLAYWRIGHT_CHANNEL = "msedge"
.venv\Scripts\python.exe -m pytest -q tests/test_product_browser.py
```

## 4. Đóng gói container Docker và vận hành Azure (`release-2` / `release-1`)

### 4.1 Build container Linux/amd64 và kiểm tra bảo mật (R03 / R06)

*(Lưu ý môi trường local ngày 18/12/2026: máy phát triển hiện chưa cài Docker Desktop hoặc container runtime khác, WSL 2 chưa có bản phân phối Linux, và tiến trình không có quyền Administrator UAC để tự cài đặt. Bước `prepare_container.py --mode release` đã xác minh cục bộ; bước `docker buildx` và `docker run` cần thực hiện trên máy có Docker sau khi chủ máy cấp quyền cài đặt hoặc chạy trên host build Linux.)*

```bat
.venv\Scripts\python.exe -X utf8 -I scripts\prepare_container.py --mode release --bundle models\bundles\release-3 --output build\release-3
docker buildx build --platform linux/amd64 --load --metadata-file build\release-3-build.json -t viettrust:release-3 build\release-3
docker run --rm --network none --cpus=2 --memory=4g --entrypoint python viettrust:release-3 -m reviewtrust.serving.container --verify-only
```

- Không dùng gốc repository làm Docker build context; luôn dựng context tách biệt qua `scripts/prepare_container.py`.
- Nếu chạy container local với `--read-only`, cần cấp `/tmp` ghi được qua tmpfs.
- Trong R06, truyền luồng `docker image save` vào `scripts/check_serving_credential.py --sha256` song song với quét lỗ hổng/SBOM để chặn credential gói thượng nguồn. Khi phân phối artifact VnCoreNLP đã đóng gói lại theo D-129, gửi kèm corresponding source, script đóng gói, license và NOTICE theo [serving_segmenter_v1.json](../reproducibility/release/serving_segmenter_v1.json).

### 4.2 Quy trình cập nhật Azure Container Apps và kiểm tải (R04 / R05)

Tài nguyên cố định theo [D-93](../reproducibility/decisions.md#d-93--select-azure-for-the-project-demo):

- Subscription: `Azure for Students` (`Enabled`, `spendingLimit = On`, cảnh báo ngân sách `10 USD/tháng` không tự ngắt dịch vụ).
- Resource group: `rg-viettrust-demo`, vùng `malaysiawest`, environment `env-viettrust-demo` (`appLogsConfiguration.destination = null`), app `viettrust-demo`.
- Registry riêng tư: `viettrustminhcf34d9af.azurecr.io` (ACR Basic, `adminUserEnabled = false`, managed identity `id-viettrust-pull` chỉ có quyền `AcrPull`).
- Cấu hình runtime: `2 vCPU / 4 GiB`, `minReplicas = 0`, `maxReplicas = 2`, chế độ `Single`, cổng `8080`, HTTPS-only (`allowInsecure = false`), Startup/Readiness `/readyz`, Liveness `/healthz`.

Quy trình bàn giao digest và triển khai theo [SYSTEM_SPEC §9.3](SYSTEM_SPEC.md#93-release-procedure-gate-g5):

1. Đối chiếu chuỗi `SHA Git → tag → bundle manifest → OCI index và manifest linux/amd64 → digest ACR`. Không triển khai tag biến động; luôn tham chiếu immutable digest `registry/viettrust@sha256:...`.
2. Xác nhận trước quota, số dư tín dụng và phương án phục hồi đã duyệt (giữ **`release-2`** `sha256:71b74121...` trong ACR làm phương án rollback đã duyệt; không rollback về `release-1` vì `release-1` FAIL credential ở R06; khi cần cách ly khẩn cấp, bật lại `ipSecurityRestrictions` hoặc `Stop` app `viettrust-demo`).
3. Cập nhật image trên app hiện có:

```bat
az containerapp update --resource-group rg-viettrust-demo --name viettrust-demo --image "%VIETTRUST_RELEASE_IMAGE%"
```

4. Kiểm tra `/healthz`, `/readyz`, `bundle_id` ở API/UI, cold start từ `0` replica và chạy đo tải 5 phút theo [SYSTEM_SPEC §7](SYSTEM_SPEC.md#7-performance-budget):

```bat
.venv\Scripts\python.exe -X utf8 scripts\load_test.py https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io --duration 300 --users 2 --expected-bundle 0f54d7e49fa0
```

*Lưu ý về nhập link Tiki trên cloud:* trên vùng `malaysiawest`, Tiki trả `502 LOOKUP_FAILED` cho dải IP cloud ngoài Việt Nam. Bản `release-3` và `release-2` công khai đặt `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0` (`404`). Khi cần trình diễn nhập link Tiki trực tiếp từ IP Việt Nam, chạy local với `VIETTRUST_ENABLE_PRODUCT_IMPORT=1`.

## 5. Hồ sơ lịch sử (`release-1` và bản thử B05/B11 M1)

- **`release-1` (10/12/2026):** bản phát hành `M4 + I2` đầu tiên từ tag `release-1` (`4cab2088`, `bundle_id = 8d0004773519`, digest `sha256:dc88bb24...`); đạt R03–R05 nhưng FAIL kiểm tra credential R06 do gói `transformers` thượng nguồn nên đã bị loại khỏi phương án rollback sau khi `release-2` thay thế. Bằng chứng lưu tại [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--r03-r04-và-r05-release-1) và [Audit Ledger](../reproducibility/reviews/workspace_audit_20261210.md#r06-production-release-1-ngày-11122026).
- **Bản thử B05/B11 M1 (14/11/2026):** bản triển khai thử nghiệm giai đoạn G1 với `M1 C_none` (`bundle_id = e5ca048cedfb`, digest `sha256:ab0059a2...`). Cấu hình tài nguyên Azure tham khảo tại `configs/deployment/azure_container_apps_v1.yaml` và `azure_resources_v1.yaml`; kết quả smoke lịch sử lưu tại [hồ sơ phát hành](../reproducibility/release.md#b11-smoke--bản-thử-goal-4) và `reproducibility/b11/`.
