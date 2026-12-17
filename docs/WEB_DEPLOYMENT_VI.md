# Triển khai web và Azure Container Apps

**Cập nhật phát hành G5 (`release-2`, 17/12/2026) — Phụ trách:** Minh (SV2), Huy duyệt rủi ro & mở public.
URL công khai hiện đang chạy bản phát hành **`release-2`** (**M4 + I2**, D-128/D-129, tag `release-2` tại `c5064518`, **`bundle_id = 2377ef1b19bb`**, OCI index **`sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea`**, platform `linux/amd64` `sha256:ffa396ad...`, HTTPS-only `allowInsecure = false`, **`VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`**): [Mở VietTrust trên Azure](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/).
Xem bằng chứng R03–R06 và R08 đầy đủ của `release-2` tại [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--release-2-17122026) · [release2_azure_acceptance.json](../reproducibility/release/release2_azure_acceptance.json) · [release2_r05_load_test.json](../reproducibility/release/release2_r05_load_test.json).

*Lưu ý lịch sử `release-1` (10/12/2026):* bản `release-1` (`4cab2088`, `bundle_id = 8d0004773519`, digest `sha256:dc88bb24...`) đã bị thay thế và loại khỏi phương án rollback do R06 credential FAIL ([hồ sơ lịch sử](../reproducibility/release.md#phát-hành-g5--r03-r04-và-r05-release-1)).

### Kiểm lại `release-1`

**Hồ sơ lịch sử (đã thay thế ngày 17/12/2026 bởi `release-2`, `bundle_id = 2377ef1b19bb`).** Lượt R06 ngày 11/12 xác nhận quyền pull ACR, revision `viettrust-demo--latest` nhận 100% traffic và `bundle_id = 8d0004773519`. Image có credential CI sandbox trong package Transformers. R06 credential **FAIL**, privacy **PASS** trong phạm vi kiểm, integrity **PASS**, dependency security **BLOCKED**. [Audit Ledger](../reproducibility/reviews/workspace_audit_20261210.md#r06-production-release-1-ngày-11122026)

Khi đã được phê duyệt đo tải lại, chạy công cụ từ checkout có tham số `--expected-bundle`. Sau khi xác nhận đích là `release-1`, dùng Command Prompt tại gốc checkout.

```bat
.venv\Scripts\python.exe -X utf8 scripts/load_test.py https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io --duration 300 --users 2 --expected-bundle 8d0004773519
```

### Kế hoạch `release-2` chờ phê duyệt

**Hồ sơ lịch sử — rollout đã hoàn tất và mở public ngày 17/12/2026** (bundle `2377ef1b19bb`, OCI index `sha256:71b74121...`, HTTPS-only, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`). Toàn bộ bước bàn giao digest, hạn chế ingress, nghiệm thu R03–R06/R08 và mở public đã được ghi nhận tại [hồ sơ phát hành `release-2`](../reproducibility/release.md#phát-hành-g5--release-2-17122026) và [release2_azure_acceptance.json](../reproducibility/release/release2_azure_acceptance.json). Phần kế hoạch bên dưới được giữ nguyên làm lịch sử quy trình và tham chiếu tái lập.

Candidate local từ `4a0bd24` có `bundle_id = ddebc590d348`. R03 và R08 đã đạt local. Nghiệm thu phụ thuộc còn mở trước khi đưa image lên ACR. [Bằng chứng candidate](../reproducibility/reviews/workspace_audit_20261210.md#nghiệm-thu-candidate-release-2-ngày-11122026)

Bản vá D-128 tạo image local riêng trên cùng baseline và bundle. Giữ image
gốc để đối chiếu. Bước chặn phụ thuộc của `release-2` còn **BLOCKED**. Dùng
checklist để theo dõi bản vá, phạm vi quét, thư viện Java đã freeze và
quyết định rủi ro còn lại. [Security Remediation Checklist](../reproducibility/reviews/workspace_audit_20261210.md#security-remediation-checklist)

Khi đã xử lý kết quả quét và có phê duyệt phát hành, chốt SHA sạch trên `main` với CI đã đạt. Gắn tag `release-2` vào đúng SHA được duyệt. Dùng kết quả quét và smoke gắn với chính image sẽ đưa lên ACR. Nếu SHA, payload hoặc image digest khác lần nghiệm thu, chạy lại các kiểm tra local trên bản mới. Kiểm `HEAD` trùng commit của tag. Build lại từ trọng số M4 + I2, tokenizer, calibration và bằng chứng G4 đã khóa. Ghi `bundle_id`, SHA-256 của bundle manifest, commit và digest của image. Mỗi lần build gắn với đúng checkout nên bundle ID chính thức có thể khác ID lúc kiểm local.

Trước khi build, đối chiếu dung lượng trống của ổ chứa bundle, context và VHD Docker. Trên máy kiểm Windows, `TEMP`, `TMP`, context mặc định và VHD cùng nằm ở D:. Ước lượng khoảng 14 GB trống trên D: cho bundle và context khoảng 2,24 GB, hai bản layer theo kích thước image 4,79 GB và khoảng dự phòng. Đo lại các ổ nếu đổi đường dẫn hoặc không có cache. Xem [kiểm kê dung lượng](../reproducibility/reviews/workspace_audit_20261210.md#dung-lượng-và-artifact-tạm).

Chạy từ gốc checkout trong Command Prompt. Gán `VIETTRUST_RESEARCH_JAR` và `VIETTRUST_JAVA_DEPS` cho JAR nghiên cứu và thư mục chứa các JAR phụ thuộc theo hồ sơ artifact. Gán `VIETTRUST_TOKENIZER_SNAPSHOT` cho thư mục tokenizer nội bộ mang tên revision PhoBERT đã ghim. Dừng nếu checkout có thay đổi, tag trỏ khác `HEAD` hoặc một lệnh kiểm thất bại.

```bat
git status --porcelain
git rev-parse HEAD
git rev-parse "release-2^{commit}"
.venv\Scripts\python.exe -X utf8 scripts/build_serving_segmenter.py ^
  "%VIETTRUST_RESEARCH_JAR%" "%VIETTRUST_JAVA_DEPS%" build/vncorenlp-serving-v1
.venv\Scripts\python.exe -X utf8 scripts/build_bundle.py --out models/bundles/release-2 ^
  --tokenizer-snapshot "%VIETTRUST_TOKENIZER_SNAPSHOT%" ^
  --serving-segmenter build/vncorenlp-serving-v1
.venv\Scripts\python.exe -X utf8 -I scripts/prepare_container.py --mode release ^
  --bundle models/bundles/release-2 --output build/release-2
docker buildx build --platform linux/amd64 --load --metadata-file build/release-2-build.json ^
  -t viettrust:release-2 build/release-2
docker run --rm --network none --cpus=2 --memory=4g --entrypoint python viettrust:release-2 -m reviewtrust.serving.container --verify-only
```

| Mục | Bằng chứng cần ghi lại cho `release-2` |
|---|---|
| R03 · Image | Kiểm toàn bộ file theo manifest, `pip check`, UID non-root và `--verify-only`. Kiểm từ chối bundle lỗi, cold start ngoại tuyến và các API đã đăng ký trên Linux/amd64 với 2 vCPU và 4 GiB. |
| R08 · Dashboard | Chạy Playwright với đúng bundle M4 + I2. Kiểm báo cáo mẫu, dẫn chứng, trạng thái lỗi, CSV, và ID trong UI, `/readyz` và `/api/v1/model`. Dùng review tự viết và bằng chứng parity gắn với cùng payload G4. |
| R06 · Secret, dữ liệu và phụ thuộc | Quét repo, các layer, filesystem cuối và package của đúng candidate. Ghi phiên bản scanner, thời điểm DB và SBOM nếu có. Kiểm riêng wheel Torch `+cpu` và phạm vi native. Đối chiếu kết quả với advisory và đường chạy trước khi quyết định rủi ro. Sau khi push, đối chiếu digest tại ACR trước khi nghiệm thu revision. |
| R04 · Azure | Khi đã được phê duyệt triển khai, xác minh revision hiện hành, cấu hình và digest rollback. Dùng ACR hiện có và cập nhật `viettrust-demo` theo digest mới. Kiểm digest của revision đang nhận traffic, bundle ID, startup từ 0 replica và smoke qua URL công khai. |
| R05 · Tải | Sau R04, chạy `scripts/load_test.py` trong 300 giây với 2 người dùng đồng thời và `--expected-bundle` của `release-2`. Ghi p50, p95, throughput, mã lỗi, bộ nhớ và cold start. Áp dụng [ngưỡng SYSTEM_SPEC §7](SYSTEM_SPEC.md#7-performance-budget). |

Nếu chạy container local với `--read-only`, cấp `/tmp` ghi được bằng tmpfs. Cả baseline và candidate trả 503 lúc khởi động khi thiếu thư mục tạm ghi được. [Kết quả smoke](../reproducibility/reviews/workspace_audit_20261210.md#giới-hạn-scanner-và-kết-quả-nghiệm-thu)

Trước R04, kiểm đúng subscription Azure for Students và các giới hạn của [D-93](../reproducibility/decisions.md#d-93--select-azure-for-the-project-demo). Giữ spending limit `On`, cảnh báo ngân sách 10 USD, Consumption, ACR Basic, 2 vCPU, 4 GiB, 0–2 replica, ngưỡng HTTP 2 và chính sách log hiện hành. Cảnh báo ngân sách báo mức chi. Spending limit của subscription kiểm soát mức dùng tín dụng. Kiểm hạn và số dư tín dụng với người quản lý subscription. Quy trình này dùng tài nguyên hiện có và không yêu cầu chạy hai revision để chia traffic. [Ngân sách Azure](https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets) · [Spending limit](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/spending-limit)

Sau khi R03, R08 và phần kiểm candidate của R06 đạt, Minh dùng tag registry `release-2` khi được phép push. Giữ một bản ghi ánh xạ SHA Git, bundle manifest, OCI index và manifest Linux/amd64 của image local. Lấy đúng digest từ ACR sau push để đối chiếu với bản ghi. Kiểm image lấy theo digest đó trước khi cập nhật revision. Nếu registry trả OCI index, ghi cả digest index và manifest Linux/amd64. Kiểm revision mode thực tế. Cấu hình đã chốt dùng `Single`. Nếu khác, đối chiếu lại traffic và chi phí trước khi cập nhật. Khi đã quyết định triển khai, gán `VIETTRUST_RELEASE_IMAGE` cho đường dẫn image đầy đủ dạng `registry/viettrust@sha256:…` đã xác minh và chỉ cập nhật trường image của app đã có. [Azure Container Apps revisions](https://learn.microsoft.com/en-us/azure/container-apps/revisions)

```bat
az containerapp update --resource-group rg-viettrust-demo --name viettrust-demo --image "%VIETTRUST_RELEASE_IMAGE%"
```

Trước khi triển khai, Minh chốt digest phục hồi đã qua security gate hoặc phương án tạm hạn chế ingress công khai, cùng người phê duyệt. `release-1` đã FAIL credential và còn advisory chưa xử lý. Ở mode Single, Azure tiếp tục gửi traffic tới revision cũ nếu revision mới chưa ready. Khi đó, kiểm revision, bundle ID và phạm vi phơi nhiễm của revision còn phục vụ. Dừng rollout nếu digest, bundle ID, readiness, smoke hoặc R05 không đạt. Nếu sự cố xảy ra sau chuyển traffic, áp dụng phương án phục hồi đã được duyệt. Kiểm lại `/readyz`, bundle ID, traffic và cấu hình. Chỉ dùng kết quả R05 từ URL đang nhận traffic của đúng revision. [Azure revision mode](https://learn.microsoft.com/en-us/azure/container-apps/revisions)

#### Bàn giao digest và điều kiện R04

1. Minh nhận OCI archive qua kênh riêng có kiểm soát truy cập nếu cần bàn giao giữa hai máy. Gửi kèm SHA-256 của archive, SHA Git, tag, ID và hai SHA-256 manifest của bundle/runtime, OCI index và manifest Linux/amd64. Minh kiểm checksum archive và các digest trong OCI layout trước khi nhập hoặc push. Chỉ chuyển image từ bản build đã nghiệm thu. Gửi corresponding source và thông tin license theo hồ sơ VnCoreNLP khi phân phối.
2. Sau khi được phép push, kiểm digest ACR theo OCI media type. So sánh digest index và digest Linux/amd64 với bản ghi build. Pull theo digest từ ACR để kiểm lại bundle và platform. Nếu chuỗi digest khác, dừng và nghiệm thu R03, R06, R08, parity và integrity trên đúng image sẽ dùng. Ghi link bằng chứng cho từng digest.
3. Khi được phép triển khai, xác minh revision mode, revision active và trọng số traffic. Kiểm digest image của từng revision nhận traffic. Kiểm TLS, cổng 8080, cấu hình probe, UID/GID của image, offline bundle, cờ product import và egress tương ứng, cùng mount, sidecar và đường xác thực theo hồ sơ rủi ro. Sau đó ghi cold start thật từ 0 replica, `/healthz`, `/readyz`, bundle ID ở API và UI, smoke hợp đồng và R05 trên revision đích.
4. Trước cửa sổ triển khai, xác nhận quota, mức dùng và số dư tín dụng với Minh. Azure ARM ngày 11/12 trả subscription `Enabled` và spending limit `On`. Mức 10 USD/tháng là giá trị ghi trong hồ sơ R04. Quyền hiện tại không đọc được budget ở subscription. Giữ cấu hình tài nguyên đã duyệt và dừng nếu giới hạn chi phí chưa được xác nhận. [Hồ sơ R04](../reproducibility/release/r04_azure_deployment.json) · [Azure Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing)

Nếu chưa có image phục hồi đạt security gate, Minh chuẩn bị danh sách IPv4 CIDR của nhóm để giới hạn ingress khi nhóm phê duyệt. Cấu hình ingress áp dụng cho toàn app. Lưu cấu hình ingress trước thay đổi và kiểm quyền truy cập ở cả một IP được phép và một IP ngoài danh sách. Chỉ mở lại public sau khi đúng digest và revision qua các bước nghiệm thu. [Azure ingress](https://learn.microsoft.com/en-us/azure/container-apps/ingress-how-to) · [Azure IP restrictions](https://learn.microsoft.com/en-us/azure/container-apps/ip-restrictions)

### Artifact VnCoreNLP cho release-2

Dùng JAR nghiên cứu đúng hash và các JAR Maven Central đúng pin trong [hồ sơ artifact](../reproducibility/release/serving_segmenter_v1.json). Gọi `scripts/build_serving_segmenter.py` với JAR nghiên cứu, thư mục dependency và thư mục đầu ra mới. Truyền đầu ra với `--serving-segmenter` cho `scripts/build_bundle.py`. Dùng `scripts/prepare_container.py` với bundle mới. Đối chiếu SHA-256 của artifact, manifest bundle và OCI index. Khi phân phối artifact, cung cấp corresponding source, script đóng gói, license và NOTICE theo hồ sơ.

Trong R06, xác minh OCI digest đã chọn, rồi truyền luồng `docker image save` của đúng image vào `scripts/check_serving_credential.py --sha256`. Dùng fingerprint từ bằng chứng local, giữ token ngoài command và hồ sơ. Kiểm trả exit 1 nếu tìm thấy fingerprint ở layer hoặc metadata. Kiểm trả exit 2 nếu archive không đọc được. Giữ bước này cùng quét secret chung vì Trivy từng bỏ sót credential upstream.

*Lưu ý nhập link Tiki trên Azure:* trên vùng `malaysiawest`, Tiki trả `502 LOOKUP_FAILED` cho dải IP cloud Azure (`890,6 ms`), trong khi cùng image `viettrust:release-1` chạy local (IP Việt Nam) nhập thành công `23` review. Khi demo tính năng nhập link Tiki thật, chạy container local với `-e VIETTRUST_ENABLE_PRODUCT_IMPORT=1`.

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
