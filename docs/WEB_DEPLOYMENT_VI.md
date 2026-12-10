# Triển khai web và Azure Container Apps (B11 và phát hành G5 `release-1`)

**Cập nhật phát hành G5 (`release-1`, 10/12/2026) — Phụ trách:** Minh (SV2).
URL công khai hiện đang chạy bản phát hành **M4 + I2** từ tag `release-1` (`4cab2088`, `bundle_id = 8d0004773519`, digest cố định `sha256:dc88bb24d459bb9722620c4b1eeab00bb7b2b35e3662868c28096b105f2209cc`, `VIETTRUST_ENABLE_PRODUCT_IMPORT=1`): [Mở VietTrust trên Azure](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/).
Xem bằng chứng R03–R05 đầy đủ tại [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--r03-r04-và-r05-release-1).

### Lệnh phát hành G5 (`release-1`, `M4 + I2`)

```powershell
# 1. Build bundle phát hành từ commit sạch có tag release-1
.venv\Scripts\python.exe -X utf8 scripts/build_bundle.py --out models/bundles/release-1 `
  --tokenizer-snapshot artifacts/n15_docker_20261208/hub/models--vinai--phobert-base/snapshots/01daacda68afe13d83023d16ec647239e344a1e6

# 2. Đóng gói context riêng tư chế độ release và build Docker linux/amd64
.venv\Scripts\python.exe -X utf8 -I scripts/prepare_container.py --mode release `
  --bundle models/bundles/release-1 --output build/r03-release-1
docker build --platform linux/amd64 -t viettrust:release-1 build/r03-release-1

# 3. Chạy thử local đúng tài nguyên Azure (mặc định tắt import Tiki; truyền -e VIETTRUST_ENABLE_PRODUCT_IMPORT=1 để bật)
docker run --rm --name viettrust-release-1 --cpus=2 --memory=4g -p 127.0.0.1:8080:8080 viettrust:release-1

# 4. Đẩy ACR và chạy load test 5 phút (R05) trên URL công khai
az acr login --name viettrustminhcf34d9af
docker tag viettrust:release-1 viettrustminhcf34d9af.azurecr.io/viettrust:release-1
docker push viettrustminhcf34d9af.azurecr.io/viettrust:release-1
.venv\Scripts\python.exe -X utf8 scripts/load_test.py https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io --duration 300 --users 2
```

*Lưu ý nhập link Tiki trên Azure:* trên vùng `malaysiawest`, Tiki trả `502 LOOKUP_FAILED` cho dải IP cloud Azure (`890,6 ms`), trong khi cùng image `viettrust:release-1` chạy local (IP Việt Nam) nhập thành công `23` review. Khi demo tính năng nhập link Tiki thật, chạy container local với `-e VIETTRUST_ENABLE_PRODUCT_IMPORT=1`.

*Rollback:* giữ digest ảnh B11 trước đó (`sha256:ab0059a2dafa570971fd0c31d1d8b213342f0dbe3cc6cf3a32f17b08b25edfec`) trong ACR; khi cần hoàn nguyên, PATCH container app `viettrust-demo` về digest cũ và đặt `VIETTRUST_ENABLE_PRODUCT_IMPORT=0`.

---

## Hồ sơ lịch sử B05/B11 (14/11/2026 — bản thử M1)

**Ngày:** 14/11/2026 · **Phụ trách:** Minh (SV2).
Phạm vi lịch sử theo [D-92](../reproducibility/decisions.md#d-92--serve-the-b05-review-pages-and-prepare-the-b11-trial-container) và [D-93](../reproducibility/decisions.md#d-93--select-azure-for-the-project-demo). Phần bên dưới giữ quy trình vận hành ban đầu của bản thử M1 để đối chiếu.

## 1. Mở hai trang local

Dùng môi trường và [lệnh khởi động API trong README](../README.md#run-the-local-b04-m1-api-on-powershell).
Nếu chạy từ source mà chưa cài editable, thêm `--app-dir src` vào lệnh uvicorn.
Sau khi merge B10 (PR #155, `db9b433`), mở dashboard tại `http://127.0.0.1:8000/`.
Trang kiểm từng review ở `/review.html` và trang giới thiệu ở `/about.html`.
Xem [runbook G2a](G2A_MINH_VI.md) để thử sản phẩm mẫu với M1 và I0.
Xem [hướng dẫn R01/R08](R01_R08_LOCAL_VI.md) để build bundle phát hành M4 + I2, kiểm parity CPU bằng `scripts/smoke_test.py` và kiểm dashboard bằng Playwright.

Minh đã xác nhận tự kiểm giao diện local thấy ổn và cho tiếp tục B11. Xác nhận này
khác với kiểm browser tự động; chưa ghi thiết bị/browser cụ thể.

Web dùng HTML/CSS/ES modules, không cần Node để chạy và không có bước build.
API và tài nguyên web cùng origin. API giữ validation và tiền xử lý chính thức.
Bộ đếm dùng Unicode code point của văn bản gốc. API kiểm giới hạn review sau tiền xử lý.
Frontend không giải mã entity hoặc chuẩn hóa lại văn bản.

M1 hiện tại chỉ dùng review, chưa hiệu chỉnh và chưa có kết quả Test.
Description/category gửi kèm được API cảnh báo là không sử dụng.
Trang lấy `decision_state`, xác suất và bundle ID trực tiếp từ response.
Khi người dùng sửa input, trang hủy lượt đang chờ và bỏ mọi response cũ.
Không ghi nội dung vào log, analytics hoặc browser storage.

## 2. Chuẩn bị context riêng tư

Artifact nguồn là bundle mà [cấu hình serving](../configs/serving/model_v1.yaml) đang chọn.
`--bundle` có ưu tiên cao hơn `VIETTRUST_BUNDLE`, rồi mới đến cấu hình.
Lấy bundle từ kênh riêng tư của nhóm theo [hướng dẫn C_none](MINH_C_NONE_HANDOFF_VI.md).
Lấy ba tài nguyên VnCoreNLP theo [D05](PREPROCESSING_VI.md), đúng revision và hash đã ghim.
Không sửa manifest để chấp nhận byte khác.

```powershell
.venv\Scripts\python.exe -X utf8 -I scripts/prepare_container.py --output build/b11-context
```

Lệnh kiểm bundle, tone và từng tài nguyên segmenter trước khi sao chép.
Context mới chỉ chứa code Python, web, hai config text, config serving, lock runtime,
bundle đã chọn và ba tài nguyên Java. Không chứa corpus, annotation, Git, môi trường ảo,
cloud account, secret, cache hoặc artifact nghiên cứu khác.
Bundle được sao chép vào `models/runtime`; byte nguồn và manifest không đổi.
Đường dẫn này chỉ định vị bundle trong image, không chọn một model mới.
`runtime-manifest.json` giữ hash các file. Context nằm dưới `build/`, đã bị Git bỏ qua.
Nếu thư mục output đã tồn tại, chọn tên mới. Script không ghi đè context cũ.

Không dùng repo gốc làm build context. Dùng đúng context vừa tạo:

```powershell
docker build --platform linux/amd64 -t viettrust:b11 build/b11-context
docker run --rm --name viettrust-b11 -p 8080:8080 -e PORT=8080 viettrust:b11
```

Mở terminal khác sau khi model khởi động:

```powershell
$trialBundle = (Invoke-RestMethod http://127.0.0.1:8000/api/v1/model).bundle_id
.venv\Scripts\python.exe -X utf8 -I scripts/smoke_trial.py http://127.0.0.1:8080 --expected-bundle $trialBundle
docker inspect --format '{{.State.Health.Status}}' viettrust-b11
docker exec viettrust-b11 id
```

Lấy `$trialBundle` từ API nguồn đã kiểm hoặc từ output của `prepare_container.py` nếu API nguồn không chạy.
Container kiểm context trước khi chạy. Lifespan B04 tiếp tục kiểm hash bundle/tài nguyên và warm-up trước readiness.
Bundle hỏng làm khởi động lỗi hoặc `/readyz` trả 503; không có fallback.
Không mount bundle ngoài hoặc đổi model bằng biến môi trường trong container.
Container dùng Python 3.11 slim-bookworm theo [digest đã kiểm](../reproducibility/b11/base_image.json), Java 17,
UID/GID 10001, một worker và `PORT`. Không tải model/tài nguyên khi xử lý request.
Với target `linux/amd64`, image đặt `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`.
PyJNIus cần giá trị này để tìm JRE; không cần thay JRE bằng JDK hoặc đổi pin.
Lock runtime lấy nguyên pin từ `requirements.lock`; ngoại lệ source chỉ dành cho `py_vncorenlp==0.1.4` (D-53).
Linux dependency resolution, `pip check`, build và smoke model thật đã qua.
Test closure giữ mọi phụ thuộc gián tiếp trong lock runtime, gồm cloudpickle, opentelemetry-api và tzdata.

Container đã kiểm hiện chạy ở `http://127.0.0.1:8080/review.html`, chỉ bind localhost.
Để dừng, chạy `docker stop viettrust-b11`; để mở lại, chạy `docker start viettrust-b11`.
Container chẩn đoán trước sửa Java đã dừng và được giữ tên `viettrust-b11-java-diagnostic`;
không dùng nó làm bản chạy đúng hoặc triển khai.

Để kiểm image file list, dùng `docker export viettrust-b11 -o build/b11-filesystem.tar`, rồi `tar -tf build/b11-filesystem.tar`.
Không commit archive. So danh sách `/app` với `runtime-manifest.json`; chạy `python -m reviewtrust.serving.container --verify-only` trong container.
Smoke metadata không lưu giá trị dự đoán. Các fixture chỉ nằm trong test, không có endpoint demo giả.

## 3. Azure đang chạy

[Mở demo VietTrust](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/review.html).
URL chạy trên Azure, không cần giữ máy local bật. Bản thử dùng M1 C_none, chưa calibration hoặc Test.

- Subscription Azure for Students đã kiểm Enabled; spending limit On. Minh báo được cấp 100 USD lúc đăng ký; số dư và hạn dùng hiện tại chưa kiểm.
- Vùng `malaysiawest` nằm trong policy được phép; quota môi trường là 1, trước deploy dùng 0. East Asia trả quota 0 ở lượt kiểm nên không được chọn.
- Resource group `rg-viettrust-demo`; environment `env-viettrust-demo`; app `viettrust-demo`.
- Registry Basic riêng tư `viettrustminhcf34d9af.azurecr.io`; admin credentials tắt. App dùng user-assigned identity `id-viettrust-pull` với AcrPull chỉ trên registry này.
- Cảnh báo `viettrust-demo-monthly`: 10 USD/tháng trên toàn subscription, actual 80%/100%, forecast 100%; contact role Owner. Chưa xác nhận email đã nhận. Budget alert không tự dừng dịch vụ ở 10 USD.
- Cấu hình thực tế: 2 CPU/4 GiB, min 0/max 2 replica, HTTPS public, cổng 8080, Startup/Readiness `/readyz`, Liveness `/healthz`.

[Cấu hình đã chọn](../configs/deployment/azure_container_apps_v1.yaml),
[payload REST đã dùng](../configs/deployment/azure_resources_v1.yaml) và
[metadata kiểm độc lập](../reproducibility/b11/azure_deployment.json) ghi chi tiết.
Config Cloud Run là phương án không hoạt động. Không chạy lệnh Google Cloud cho B11 hiện hành.

## 4. Vận hành và tái lập deployment

Azure CLI 2.92.0 đã cài. Terminal cũ có thể chưa nhận PATH; dùng đường dẫn đầy đủ:

```powershell
$azureCli = "C:\Program Files\Microsoft SDKs\Azure\CLI2\wbin\az.cmd"
& $azureCli account show --query "{Subscription:name,State:state}" --output table
```

Kiểm subscription sinh viên trước mọi thay đổi. Giữ spending limit và không nâng cấp Pay-As-You-Go.
Không gửi token, mật khẩu hoặc mã xác thực vào chat.

Để kiểm lại URL đang chạy:

```powershell
$azureUrl = "https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io"
.venv\Scripts\python.exe -X utf8 -I scripts/smoke_trial.py $azureUrl --expected-bundle e5ca048cedfb
```

Lượt cloud đã qua chín đường dẫn và analyze 200; đúng bundle, cảnh báo M1 và các bất biến xác suất.
Lần đo từ 0 replica: readiness 200 sau 4,462811 giây và replica mới đã được xác minh; xem hồ sơ thử cho giới hạn.
Smoke không lưu giá trị dự đoán hoặc corpus. Browser runtime không có kết nối; kết quả HTTP không thay kiểm layout.

Để tái tạo payload REST từ cấu hình đã lưu, tạo thư mục `build` nếu cần và chạy:

```powershell
.venv\Scripts\python.exe -c "import json,pathlib,yaml; c=yaml.safe_load(pathlib.Path('configs/deployment/azure_resources_v1.yaml').read_text(encoding='utf-8')); [pathlib.Path('build/azure-'+k+'.json').write_text(json.dumps(c[k]),encoding='utf-8') for k in ('environment','app','budget')]"
```

Các payload chứa ID của đích hiện tại và digest đã kiểm. Không dùng chúng cho subscription khác mà chưa cập nhật ID và kiểm quota/policy.
Tái lập theo thứ tự: kiểm account/spending limit/policy/quota → tạo resource group → budget → registry Basic và managed identity → AcrPull trên registry → environment → đăng nhập registry/push image → app bằng digest → smoke.
Azure CLI `acr login` dùng tài khoản đã đăng nhập. Không bật admin credentials hoặc lấy token để dán vào lệnh.
Image nguồn là `viettrust:b11`, đích `viettrustminhcf34d9af.azurecr.io/viettrust:b11`.
Digest registry đã kiểm là `sha256:ab0059a2dafa570971fd0c31d1d8b213342f0dbe3cc6cf3a32f17b08b25edfec`.
Model, Java và tài nguyên nằm trong image. Không rebuild chỉ để thay tài liệu.

Khác biệt nền tảng và cách xử lý đã ghi ở D-93:

- Azure báo hạn chế Express với revisionSuffix. Để Azure sinh `viettrust-demo--latest`; dùng digest để xác định bản triển khai.
- REST không chấp nhận chuỗi log destination `none`; payload dùng null. Không tạo Log Analytics workspace, không lưu log lâu dài. Live console logs và platform metrics vẫn có.
- HTTP scaling threshold 2 là ngưỡng tăng replica, không phải giới hạn cứng hai request. App giữ semaphore, hàng đợi và deadline hiện hành.
- Tài liệu ingress ghi timeout 240 giây; không coi là timeout Cloud Run 180 giây. App giữ deadline riêng.
- App giữ `proxy_headers=false`; direct-peer rate limit có thể gộp client phía sau proxy. Chưa có bằng chứng xác minh client IP để đổi hành vi này.

Giá niêm yết lúc kiểm từ Azure Retail Prices API: registry Basic 0,1666 USD/ngày, khoảng 5 USD/30 ngày;
2 CPU/4 GiB đang hoạt động khoảng 0,2592 USD/giờ trước free grant và các phí khác. Đây không phải hóa đơn hoặc cam kết trần chi phí.
Compute scale về 0 khi không dùng; registry vẫn dùng tín dụng. Theo dõi Cost Management và số dư trong thời gian giữ demo.
Muốn tạm dừng demo, dùng thao tác Stop của app trong giao diện Azure Container Apps Express. Registry vẫn có phí khi app dừng.

Ghi URL, registry digest, bundle ID và các phép đo vào [hồ sơ thử](../reproducibility/release.md).
Rollback bằng payload app với digest trước đó đã kiểm. Bundle phát hành G5 và load test vẫn theo SYSTEM_SPEC §9.3.
Không suy ra CI, merge hoặc gate nhóm từ deployment này.

Nguồn đối chiếu:

- [Express và các tính năng được hỗ trợ](https://learn.microsoft.com/azure/container-apps/express-overview)
- [Ingress](https://learn.microsoft.com/azure/container-apps/ingress)
- [HTTP scaling](https://learn.microsoft.com/azure/container-apps/scale-app)
- [Private registry với managed identity](https://learn.microsoft.com/azure/container-apps/managed-identity-image-pull)
- [Spending limit](https://learn.microsoft.com/azure/cost-management-billing/manage/spending-limit)
- [Giá registry](https://azure.microsoft.com/pricing/details/container-registry/)

## 5. Kiểm tự động và QA còn lại

```powershell
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe src
.venv\Scripts\pytest.exe
.venv\Scripts\python.exe -I scripts/validate_docs.py .
node --test tests/web/contract.test.mjs tests/web/controller.test.mjs tests/web/product.test.mjs
```

Node 24 chỉ dùng để chạy test, không phục vụ web hoặc build sản phẩm.
Test DOM double không xác nhận layout, màu sắc, accessibility tree hoặc hành vi browser thật.
Khi browser kết nối, kiểm 360 px, desktop, zoom 200%, bàn phím, focus, aria-live và reduced motion.
Kiểm câu tự viết qua model thật; dùng fixture riêng trong test cho ba decision state và lỗi API.
Không dùng corpus, annotation, Test hoặc dự đoán lưu sẵn làm demo.
Không chụp văn bản corpus. Ghi rõ mọi kiểm chưa chạy trong release smoke.
