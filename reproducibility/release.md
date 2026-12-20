# Hồ sơ chuẩn bị phát hành

## Phát hành G5 — release-3 (18/12/2026)

Ngày 18/12/2026, sau khi hợp nhất Web App v2 ([PR #182](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/182), `56a6ce4`), hồ sơ bàn giao ([PR #183](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/183), `9d49ad8`) và các đính chính khoa học trước bảo vệ ([PR #184](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/184), `ebc7b59`, [D-131](decisions.md#d-131--đính-chính-khoa-học-trước-bảo-vệ-errata-cho-presentation-webmodelhtml-và-ghi-chú-đính-chính-có-truy-vết-cho-freezemd-dòng-74)), Minh hoàn tất đóng gói, nghiệm thu **R03, R04, R05, R06 và R08** và triển khai **`release-3`** (Web App v2 + `M4 + I2` chính thức) lên Azure Container Apps `viettrust-demo`, giữ **`release-2`** (`bundle_id = 2377ef1b19bb`, `sha256:71b74121...`) trong ACR làm phương án rollback đã duyệt (loại `release-1`). Toàn bộ `67/67` mục đóng băng G2a/G2/G4 (`65` tệp duy nhất: `59` tệp G2a/G2 và `6` tệp G4) và dữ liệu Test G4 giữ nguyên (`0` sai khác). Hồ sơ phát hành đã được hợp nhất vào `main` qua [PR #185](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/185) (`e69f934`), và Huy xác minh độc lập URL công khai ngày 20/12/2026 ([D-132](decisions.md#d-132--xác-minh-độc-lập-release-3-trên-azure-và-đồng-bộ-hồ-sơ-slide-bảo-vệ)).

### Tổng hợp R03, R04, R06 và R08 trên `release-3`

| Hạng mục | Bằng chứng thực đo |
|---|---|
| Tag / Commit phát hành | Annotated tag `release-3` (đã đẩy lên `origin`, đối tượng tag `c445895d90bc4b3d8c83eb05a0553f94ca3d1fad`) → `ebc7b5979eafa77324a8608d9baf5c323a80b736` (`main` sau PR #184) |
| Bundle phát hành (`M4 + I2` + `vncorenlp-serving-v1`) | Build hai lần độc lập trên `ebc7b59` khớp từng byte `manifest.json` (`SHA-256`: `0f54d7e49fa0a823cca91b62ae3c32518855b34e471bb71c8d20112e05312ef2`, **`bundle_id = 0f54d7e49fa0`**, `stage = release_bundle_verified_g4`, `test_status = evaluated`, `38` payload, `181/181` `source_sha256` khớp trên cùng checkout gồm 22 font `.woff2` và `web/fonts/OFL-1.1.txt`, đủ `6/6` JAR `vncorenlp-serving-v1` khớp [serving_segmenter_v1.json](release/serving_segmenter_v1.json) với `VnCoreNLP-1.2.jar` `9bf26b8d...`). Dùng nguyên trọng số đóng băng E01 `M4` (`b0a32525...`), `T = 1,212031` và N13 `I2` s42 (`90e26e5e...`), không huấn luyện lại. |
| Image Docker & ACR (`linux/amd64`, R03 / R06) | Stage riêng tư `scripts/prepare_container.py --mode release` (`runtime-manifest.json` SHA-256 `cb5936c9...`, `229` mục). Build `docker buildx build --platform linux/amd64` giữ nguyên các bản vá Bookworm D-128 và loại module test Transformers / `ensurepip` / `wheel` theo D-129; đẩy ACR `viettrustminhcf34d9af.azurecr.io/viettrust:release-3` khớp từng byte: **OCI index `sha256:be8c04c54540e17435a67f4fd051ff95a75258be704ac8369e9c64c539e022ea`**, **Linux/amd64 manifest `sha256:5c31047d97620c4ee1175be9014e30de4df9f356ca491d3178326d46821c73b6`**, **config `sha256:4049663e64cbc643d49d19497cf2c07eb12cc432e545a55d1b54f525973c76c3`**. Kiểm container local (`2 vCPU / 4 GiB`): `230/230` tệp `/app` khớp allowlist (`0` thừa/thiếu), UID/GID `10001`, `--verify-only` exit `0`, `pip check` sạch, sửa 1 byte `card.json` fail-closed (`exit 1`), warm-up `--network none` **`16,312 s <= 120 s`**, local loopback **`16,171 s`**. Quét luồng OCI `14` lớp / `47.147` tệp + `9` metadata: **`0`** credential ngoài `104` symbol ELF biên dịch của `hf_xet.abi3.so`, `0` `testing_utils`, `0` GitHub PAT / AWS key. |
| Triển khai Azure & Cold Start (R04) | [release3_azure_acceptance.json](release/release3_azure_acceptance.json): cập nhật `viettrust-demo` (`viettrust-demo--latest`, `Single`, `2 vCPU / 4 GiB`, `min 0 / max 2`, `allowInsecure = false`, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, `dapr = null`, `volumes = null`, `initContainers = null`, `spendingLimit = On`, budget tháng `2,89 / 10 USD`, ACR `4,52 / 10 GiB`). **Cold start từ `0` replica (`ScaledToZero` → `GET /readyz` HTTP 200):** **`26,462 s <= 120 s`** (`bundle_id = 0f54d7e49fa0`, `replicas_after = 1`). HTTP→HTTPS `301`, đủ 6 trang Web App v2 (`/`, `/review.html`, `/batch.html`, `/explore.html`, `/model.html`, `/about.html`) + `/docs` `200`, `Content-Type: font/woff2`, header bảo mật (`CSP`, `nosniff`, `no-referrer`, `no-store`) đạt, `/api/v1/analyze?include_trace=1` (`328 ms`) và `/api/v1/product/analyze?include_trace=1` (`1.110 ms`) trả `trace` hợp lệ, `/api/v1/product/import` trả `404`, lỗi hợp đồng `422` (`UNKNOWN_FIELD`, `EMPTY_REVIEW`, `DUPLICATE_REVIEW_ID`) khớp đặc tả. |
| URL công khai & Playwright Edge (R08) | [https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io). Playwright Edge kiểm cả local lẫn trực tiếp trên URL công khai Azure cho đủ **6 trang Web App v2**: `/` (chân trang và báo cáo khớp `0f54d7e49fa0`, `#import-panel` ẩn, bộ mẫu 12 đánh giá hiển thị `5` nút xem bằng chứng và `18` `<mark>`), `/explore.html` (`5` tab chuyển mượt `#panel-arch` / `#panel-trace`), `/review.html` (phân tích + giải thích độ nhạy từ), `/batch.html`, `/model.html` (hiển thị `0f54d7e49fa0` ở `#runtime-verify`, xác nhận đính chính D-131 `5,56%` FRR và không còn chuỗi rút lại `Recall Dev chưa đạt`), `/about.html`; **`0` lỗi trang**, **`0` lỗi HTTP >= 400**. **Xác minh độc lập từ mạng phía Huy (20/12/2026):** kiểm trực tiếp bằng trình duyệt trên cả `6/6` trang (`0` lỗi console/mạng >= 400), `/readyz` và `/api/v1/model` trả `0f54d7e49fa0` (`product_import = false`), `/fonts/inter-latin-400-normal.woff2` trả `font/woff2`, `POST /api/v1/explain` trả đúng `explanation.status = "complete"` (`19/19` từ), `/model.html` hiển thị đúng D-131 `5,56%` FRR; `git diff c506451..ebc7b59` trên `Dockerfile` và các lockfile rỗng nên kế thừa phê duyệt song phương 8 nhóm rủi ro của `release-2`. |
| Phục hồi (Rollback Readiness) | Giữ nguyên **`release-2`** trong ACR làm phương án rollback đã duyệt: `viettrustminhcf34d9af.azurecr.io/viettrust@sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea` (`bundle_id = 2377ef1b19bb`, đã xác minh tồn tại trong ACR). `release-1` tiếp tục bị loại khỏi rollback do R06 credential FAIL. Khi cần cách ly khẩn cấp, có thể bật `ipSecurityRestrictions` hoặc `Stop` app `viettrust-demo`. |

### Kết quả Load Test 5 phút, 2 người dùng đồng thời trên `release-3` (R05)

Lưu tại [release3_r05_load_test.json](release/release3_r05_load_test.json). Lượt đo chuẩn tách hoàn toàn khỏi smoke (`2026-12-18T15:55:52Z–16:01:05Z`, `312,0 s`, `2` người dùng, `--expected-bundle 0f54d7e49fa0`) đạt `124` req = **`103` HTTP 200**, **`21` HTTP 429**, **`0` `http_error`**, **`0` `client_timeout`**, **`0` HTTP 5xx** (`0,3974 req/s` tổng, `0,3301 req/s` HTTP 200):

| Hạng mục đo (`release-3`, `0f54d7e49fa0`) | Yêu cầu (200 / 429) | p50 | p95 | Max | Ngân sách `SYSTEM_SPEC §7` | Kết quả |
|---|---:|---:|---:|---:|---:|---|
| `POST /api/v1/analyze` (M4) | 88 (71 / 17) | `0,1245 s` | **`0,9816 s`** | `9,2108 s` | `p95 <= 1,5 s` | **Đạt** |
| `POST /api/v1/explain` (≤ 128 từ) | 19 (16 / 3) | `0,5169 s` | **`1,8580 s`** | `2,0618 s` | `p95 <= 10 s` | **Đạt** |
| `POST /api/v1/product/analyze` (50 review, M4 + I2) | 15 (14 / 1) | `6,7260 s` | **`10,3853 s`** | `16,2290 s` | `p95 <= 20 s` | **Đạt** |
| `POST /api/v1/batch` (200 dòng, M4) | 2 (2 / 0) | `2,8894 s` | `2,9410 s` | **`2,9468 s`** | `<= 60 s` | **Đạt** |
| Cold start Azure từ `0` replica (`ScaledToZero` → `/readyz` 200) | 1 (1 / 0) | — | — | **`26,462 s`** | `<= 120 s` | **Đạt** |
| Peak memory / RSS (`2 vCPU / 4 GiB`, container Linux dưới tải 2 user) | 60 s `load_test.py` | — | — | **`1,2862 GiB`** (`cgroup v2 memory.peak`; tổng `VmHWM` = `2,1321 GiB`) | `<= 3,6 GiB` | **Đạt** |

## Chuẩn bị ứng viên cục bộ `release-3-candidate` (18/12/2026, lịch sử tiền merge)

*(Hồ sơ lịch sử trước khi Minh hoàn tất `release-3` chính thức ở mục trên. Nhánh `feature/presentation-and-web-v2` đã được merge vào `main` qua [PR #182](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/182) tại `56a6ce42a0c19e9a4781b82f79eff1da749851ff`, tiếp theo là PR #183 và PR #184 `ebc7b59`.)*

- **Thư mục cục bộ ngoài Git:** `models/bundles/release-3-candidate` (không ghi đè `models/bundles/release-2-final-20261211/`).
- **Định danh ứng viên tiền merge (không phải `release-3` chính thức):** `bundle_id = 8091c5b08ba1`, `stage = release_bundle_verified_g4`, `manifest.json` SHA-256 `8091c5b08ba1c02c300402213a2618fd0db33b81bac44d34428b7b6b0c763001`, `base_commit = 752b8876da5fa657a3b578fcf5645771571df04c` (commit trước merge, không có tag). Khi build ở Prompt 8, `source_sha256` khớp `181/181` tệp `src/reviewtrust/` + `web/` (gồm `48` tệp `web/` và `23` tệp `web/fonts/`). Lưu ý sau khi checkout `main` `56a6ce4` trên Windows (`core.autocrlf=true`): `180/181` tệp khớp byte, riêng `web/fonts/OFL-1.1.txt` (chưa ghim `eol=lf` trong `.gitattributes`) chuyển sang CRLF (`6896c769...` thay vì LF `7d964106...`). Do đó ứng viên này **không** thay thế bước build chính thức `release-3` từ commit `main` sạch có tag trên đúng checkout dùng để chạy `scripts/prepare_container.py --mode release`.
- **Kiểm định offline (`scripts/smoke_test.py --offline`, đối chiếu `artifacts/predictions/test_event`):** `M4` khớp `5/5` argmax với `max_abs_probability_difference = 2,41e-8 <= 1e-4`; `I2` UIT khớp `5/5` cặp và span (`18` cặp); `I2` VietTrust-Eval khớp `5/5` cặp và span (`7` cặp).
- **Kiểm định staged context cục bộ tại Prompt 8 (`scripts/prepare_container.py --mode release` + `reviewtrust.serving.container --verify-only`):** `229` tệp runtime, mã thoát `0` (thư mục context tạm đã dọn sau khi xác minh).
- **Trạng thái Docker và Azure:** chưa build image Docker `release-3`, chưa chạy container Linux kiểm định và chưa triển khai Azure; toàn bộ khâu phát hành `release-3` được bàn giao cho Minh theo [WEB_DEPLOYMENT_VI](../docs/WEB_DEPLOYMENT_VI.md#12-web-application-nâng-cấp-trên-main-và-bàn-giao-release-3-cho-minh) và [D-130](decisions.md#d-130--đóng-gói-bàn-giao-cuối-hợp-nhất-pr-182-xác-nhận-nộp-model-report-và-bàn-giao-release-3-cho-minh).

## Phát hành G5 — release-2 (17/12/2026)

Ngày 17/12/2026, sau khi Huy và Minh đối chiếu trọn gói bàn giao 41 tệp (D-128/D-129, commit `c506451831ecb6a358ac2085efd3c9a8da64655d`, annotated tag `release-2`, tag object `fccf3cd7a1dbec30844caf50ff76e22fce3613ed`), Minh triển khai và nghiệm thu **R03, R04, R05, R06 và R08** cho `release-2` dưới ingress hạn chế, hai thành viên xác nhận **ACCEPT có điều kiện** cho cả 8 nhóm rủi ro (`RISK_DECISIONS_VI.md`; hồ sơ chi tiết ngoài Git tại `build/release-2-official-c506451/` và `build/release-2-minh-acceptance/`) và phê duyệt **mở public** (giữ HTTPS-only và `VIETTRUST_ENABLE_PRODUCT_IMPORT=0`). Toàn bộ 61 mục đóng băng G2a/G2 và dữ liệu Test G4 giữ nguyên (`0` sai khác).

### Tổng hợp R03, R04, R06 và R08 trên `release-2`

| Hạng mục | Bằng chứng thực đo |
|---|---|
| Tag / Commit phát hành | Annotated tag `release-2` (`fccf3cd7a1dbec30844caf50ff76e22fce3613ed`) → `c506451831ecb6a358ac2085efd3c9a8da64655d` (PR #179, #180) |
| Gói bàn giao & OCI digest trên ACR | Nhận đủ `41/41` tệp (`40/40 SHA256SUMS` `bad = 0`, archive SHA-256 `3529db91...`, `20` blob OCI / `14` layer). Đẩy ACR riêng tư `viettrustminhcf34d9af.azurecr.io/viettrust:release-2` giữ nguyên từng byte: **OCI index `sha256:71b741212d0904c0186aa08ae50fbdc9d035e3ae4c39ecb5e9362a69c1f43bea`**, **Linux/amd64 manifest `sha256:ffa396ad5c5d10024d479f1da7a12461e168be4d6437d6f1ed78a36299c1b8e9`**, **config `sha256:cedc65dafed204f55dd4a5acba48b730fb63c73638ef038cf995a9afd1629f15`**. |
| Bundle & R03/R06 trên digest kéo từ ACR | **`bundle_id = 2377ef1b19bb`** (`manifest.json` SHA-256 `2377ef1b19bb661da91ff651aaf8b439232a409bc9211d2a5abb5ca0922c5ee0`, `38` payload), `runtime-manifest.json` SHA-256 `dc78b6fc...` (`195` mục), `196/196` tệp `/app` khớp allowlist, UID/GID `10001`, `--verify-only` exit `0`, `pip check` sạch. Quét luồng 14 layer (`47.113` tệp + `9` metadata) cho `0` credential (`0` module test Transformers; toàn bộ `104` khớp regex thô đều là tên symbol biên dịch của `hf_xet/hf_xet.abi3.so`). |
| Ingress hạn chế → Mở public (R04) | [release2_azure_acceptance.json](release/release2_azure_acceptance.json): trước rollout đã kiểm `ipSecurityRestrictions` chặn ngoài allowlist (`403 IpAccessDenied`) và cho phép trong allowlist (`200`). Deploy `viettrust-demo` (`viettrust-demo--latest`, `Single`, `trafficWeight = 100`, `2 vCPU / 4 GiB`, `min 0 / max 2`, `allowInsecure = false`, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, `dapr = null`, `volumes = null`, `initContainers = null`, `authConfigs = NotFound`, `spendingLimit = On`, budget tháng `2,64 / 10 USD`). **Cold start từ `0` replica (`ScaledToZero` → `/readyz` 200):** **`28,191 s <= 120 s`** (và lần wake sau `26,77 s`). Sau khi hai thành viên chốt `RISK_DECISIONS_VI.md` và duyệt mở public (`17/12/2026 15:56 UTC+7`), đã gỡ `ipSecurityRestrictions` (`null`), giữ `allowInsecure = false` (`http://` → `301 https://`), `/readyz` `200` (`2377ef1b19bb`), `/api/v1/model` `product_import = false`, `/api/v1/product/import` `404`. |
| URL công khai & Playwright Edge (R08) | [https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io). Playwright Edge kiểm cả dưới ingress hạn chế (`5` trang, `13` cụm dẫn chứng / `11` `<mark>`, `0` lỗi trang) lẫn sau khi mở public (`/model.html` 4×4 ma trận nhầm lẫn + luồng sản phẩm mẫu `#sample` trả báo cáo có `12` cụm dẫn chứng / `8` `<mark>`, `#import-panel` ẩn, chân trang và báo cáo khớp `2377ef1b19bb`, `0` page error). **Xác minh độc lập ngoài allowlist cũ (17/12/2026 16:24 UTC+7):** Huy kiểm trực tiếp từ mạng phía Huy (nơi trước đó trả `403`) xác nhận URL công khai truy cập được, `/readyz` và `/api/v1/model` đều trả `2377ef1b19bb`, trang Mô hình và luồng phân tích sản phẩm mẫu chạy đạt; xác nhận chốt **R06 (`#146`)**. |
| Phục hồi (Recovery, D-129) | `release-1` bị loại khỏi rollback do R06 credential FAIL. Nếu phát sinh sự cố hoặc trượt gate, bật lại `ipSecurityRestrictions` ngay; nếu không giữ được giới hạn truy cập thì `Stop` Container App `viettrust-demo` và thông báo nhóm. |

### Kết quả Load Test 5 phút, 2 người dùng đồng thời trên `release-2` (R05)

Lưu đầy đủ 3 tệp lượt chạy tại [release2_r05_load_test.json](release/release2_r05_load_test.json). Lượt chính tách hoàn toàn khỏi smoke (`2026-12-17T08:31:52Z–08:36:55Z`, `302,282 s`, `2` người dùng, `--expected-bundle 2377ef1b19bb`) đạt `125` req = **`102` HTTP 200**, **`23` HTTP 429**, **`0` `http_error`**, **`0` `client_timeout`**, **`0` HTTP 5xx** (`0,4135 req/s` tổng, `0,3374 req/s` HTTP 200):

| Hạng mục đo (`release-2`, `2377ef1b19bb`) | Yêu cầu (200 / 429) | p50 | p95 | Max | Ngân sách `SYSTEM_SPEC §7` | Kết quả |
|---|---:|---:|---:|---:|---:|---|
| `POST /api/v1/analyze` (M4) | 89 (71 / 18) | `0,1273 s` | **`1,0184 s`** | `1,9434 s` | `p95 <= 1,5 s` | **Đạt** |
| `POST /api/v1/explain` (≤ 128 từ) | 19 (15 / 4) | `0,5050 s` | **`1,2224 s`** | `1,7330 s` | `p95 <= 10 s` | **Đạt** |
| `POST /api/v1/product/analyze` (50 review, M4 + I2) | 15 (14 / 1) | `6,7085 s` | **`7,1554 s`** | `7,2579 s` | `p95 <= 20 s` | **Đạt** |
| `POST /api/v1/batch` (200 dòng, M4) | 2 (2 / 0) | `2,9096 s` | `3,0160 s` | **`3,0278 s`** | `<= 60 s` | **Đạt** |
| Cold start Azure từ `0` replica (`ScaledToZero` → `/readyz` 200) | 1 (1 / 0) | — | — | **`28,191 s`** | `<= 120 s` | **Đạt** |
| Peak memory / RSS (`2 vCPU / 4 GiB`, digest ACR dưới tải 2 user) | 60 s `load_test.py` | — | — | **`2,7380 GiB`** (`cgroup v2 memory.peak`; `VmHWM` = `2,1574 GiB`) | `<= 3,6 GiB` | **Đạt** |

*Ghi nhận minh bạch các lượt chạy trước đó cùng ngày:* lượt tải trộn đầu tiên (`06:18:33Z–06:23:34Z`) chạy ngay sau smoke R04+R08 nên `batch_200` dính `2/2` HTTP `429` (đã hết hạn mức `2 req / 5 phút`), cùng `3` lỗi transport `httpx.HTTPError` không phải timeout (`2` `analyze`, `1` `product_50`, `0` `5xx`); lượt đo riêng `batch_200` sau reset cửa sổ (`06:24:31Z`) đạt `1/1` HTTP `200` trong `2,8952 s`.

## Nghiệm thu local `release-2` trước phát hành (11/12/2026)

Ngày 11/12/2026, candidate `0063c4380092` qua R03, R08, parity và phần credential/privacy local của R06. Hồ sơ ghi OCI index, platform manifest, CVE tồn dư và điều kiện triển khai. R06 của `release-1` giữ credential **FAIL**. [Audit Ledger](reviews/workspace_audit_20261210.md#nghiệm-thu-local-release-2-theo-d-129) · [Hướng dẫn triển khai](../docs/WEB_DEPLOYMENT_VI.md#42-quy-trình-cập-nhật-azure-container-apps-và-kiểm-tải-r04--r05)

## Phát hành G5 — R03, R04 và R05 (`release-1`)

Ngày 10/12/2026, Minh hoàn tất **R03** (`#143`), **R04** (`#144`) và **R05** (`#145`) trên nền mã sạch có annotated tag `release-1` (`4cab208899815c3597bf053b95d0fb900d2dbd28`, sau [PR #175](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/175)), giữ nguyên toàn bộ 61 mục đóng băng G2a/G2 (`59` tệp duy nhất, `0` sai khác). Không chạy lại sự kiện Test G4 và không sửa bất kỳ tệp nào trong `reproducibility/metrics/`.

### Tổng hợp R03 (Docker `M4 + I2`) và R04 (Azure Container Apps)

| Hạng mục | Bằng chứng thực đo |
|---|---|
| Tag / Commit phát hành | Annotated tag `release-1` → `4cab208899815c3597bf053b95d0fb900d2dbd28` |
| Bundle phát hành (`M4 + I2`) | Build hai lần độc lập bằng `scripts/build_bundle.py --out models/bundles/release-1` khớp từng byte `manifest.json` (`SHA-256`: `8d000477351912ff0c798bc33a7358572d1d1510c08874be238cad2d06d8d5b8`, **`bundle_id = 8d0004773519`**, `stage = release_bundle_verified_g4`). Dùng cùng bộ trọng số E01 `M4` (`b0a32525...`), nhiệt độ E02 (`T = 1,2120311692266492`) và N13 `I2` s42 (`90e26e5e...`) đã kiểm parity `2,41e-8 <= 1e-4` ở R01 (`a94fecde69ca`); gói handoff zip riêng tư không còn trên máy local nên lượt chạy lại từ tag kiểm bằng bộ kiểm container/API/Playwright offline tự viết. |
| Image Docker (`linux/amd64`) | `viettrust:release-1`, base `python:3.11-slim-bookworm@sha256:a83ba18aef0f865b1a4a611c2cf460fe446f2795673bbb9fe43be570439e3b39`, `4.781.042.040` byte giải nén, Docker Engine `29.9.3|linux`. Danh sách `/app` khớp tuyệt đối `190/190` tệp với `runtime-manifest.json` (`0` tệp thừa/thiếu, `0` tệp cấm), `uid=10001(viettrust) gid=10001(viettrust)`, `pip check` trả `No broken requirements found.`, `--verify-only` mã `0`, `VIETTRUST_BUNDLE_MODE=release`, mặc định `VIETTRUST_ENABLE_PRODUCT_IMPORT=0`. |
| Kiểm container local (`2 CPU / 4 GiB`) | [r03_docker_checks.json](release/r03_docker_checks.json): warm-up **không mạng** (`--network none`) đạt `/readyz = 200` sau **`14,466 giây`** (`<= 120 giây`); khởi động local loopback **`13,192 giây`**; bản sao `card.json` sửa 1 byte fail-closed (`--verify-only` mã `1`, container thoát mã `1`, không fallback); đủ 6 trang + 5 nhóm API trả `200` (`/product/import` trả `404` khi cờ mặc định `0`; `batch` 200 dòng giữ tiền tố `'` chống công thức); Playwright Edge headless xanh (`0` page error, chân trang khớp `8d0004773519`). |
| Registry & Digest cố định | ACR Basic riêng tư `viettrustminhcf34d9af.azurecr.io` (`adminUserEnabled = false`, managed identity `id-viettrust-pull` chỉ có `AcrPull`). Ảnh đẩy lên `viettrustminhcf34d9af.azurecr.io/viettrust:release-1` có immutable digest **`sha256:dc88bb24d459bb9722620c4b1eeab00bb7b2b35e3662868c28096b105f2209cc`**, trùng khớp từng byte với image đã kiểm local. |
| Đích Azure Container Apps | [r04_azure_deployment.json](release/r04_azure_deployment.json): `Azure for Students` (`Enabled`, `spendingLimit = On`), RG `rg-viettrust-demo`, vùng `malaysiawest`, môi trường `env-viettrust-demo` (`appLogsConfiguration.destination = null`, không tạo Log Analytics workspace), budget `viettrust-demo-monthly` (`10 USD/tháng`, đã dùng `1,54 USD` tại lúc deploy), app `viettrust-demo` (revision `viettrust-demo--latest`, `2 vCPU`, `4 GiB RAM`, `minReplicas = 0`, `maxReplicas = 2`, cổng `8080`, `Startup`/`Readiness` `/readyz`, `Liveness` `/healthz`, `VIETTRUST_ENABLE_PRODUCT_IMPORT=1` theo xác nhận D10). |
| URL công khai & Smoke cloud | [https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io). HTTP smoke qua đủ `/healthz`, `/readyz` (`8d0004773519`), `/api/v1/model` (`capabilities.product_import = true`), `/api/v1/analyze` (`106,59 ms`), `/api/v1/explain` (`288,67 ms`, `complete`), `/api/v1/product/analyze` (8 review, `1.191,43 ms`), `/api/v1/batch` (10 dòng CSV có tiền tố `'`, `215,75 ms`), `/api/v1/product/import` (URL ngoài Tiki trả `400 UNSUPPORTED_URL`) và 6 trang web/docs. Playwright Edge trên URL Azure xác nhận chân trang `8d0004773519`, `#import-panel` hiển thị, `/model.html` có ma trận nhầm lẫn 4×4, `0` page error. *Giới hạn thực tế ghi nhận:* với cùng một sản phẩm Tiki đang hoạt động, container `viettrust:release-1` trên máy local (IP Việt Nam) nhập thành công `23` review (`Điện Thoai - Máy Tính`), nhưng cùng image đó khi gọi từ Azure Malaysia West nhận `502 LOOKUP_FAILED` (`890,6 ms`) do phía Tiki từ chối dải IP cloud ngoài Việt Nam; nhóm giữ cờ `= 1` trên Azure theo quyết định chủ động và không lách chặn upstream. |
| Cold start từ 0 replica (Azure) | Control plane xác nhận `replicas = 0` (`ScaledToZero`) lúc `2026-12-10T14:31:12Z`; một yêu cầu `GET /readyz` ngoài mạng trả HTTP `200` (`bundle_id = 8d0004773519`, `replicas_after = 1`) sau **`26,371 giây`** (`<= 120 giây`). Số đo gồm thời gian kích hoạt nền tảng Azure, tải/khởi động container, kiểm hash, warm-up M4/I2/VnCoreNLP và vòng mạng. |
| Rollback (SYSTEM_SPEC §9.3) | Digest ảnh B11 trước đó được giữ trong ACR: `viettrustminhcf34d9af.azurecr.io/viettrust@sha256:ab0059a2dafa570971fd0c31d1d8b213342f0dbe3cc6cf3a32f17b08b25edfec`. Khi cần rollback, PATCH trường `properties.template.containers[0].image` của `viettrust-demo` về digest cũ và đặt lại `VIETTRUST_ENABLE_PRODUCT_IMPORT=0`. |

### Kết quả Load Test 5 phút, 2 người dùng đồng thời (R05)

Chạy bằng `scripts/load_test.py` trực tiếp lên URL Azure công khai (`2026-12-10T14:19:56Z` – `14:24:58Z`, thời lượng `301,703 giây`, `2` người dùng đồng thời, chỉ dùng văn bản tự viết, không lưu dự đoán). Tổng `125` yêu cầu: **`102` HTTP 200**, **`23` HTTP 429** (từ hàng đợi có giới hạn của `InferenceGate` một worker và direct-peer rate limit khi 2 luồng cùng IP chồng lấn tác vụ nặng), **`0` lỗi 5xx/timeout**; thông lượng tổng `0,4143 req/s` (`0,3381 req/s` HTTP 200). Chi tiết tại [r05_load_test.json](release/r05_load_test.json):

| Hạng mục đo | Yêu cầu (200 / 429) | p50 | p95 | Max | Ngân sách `SYSTEM_SPEC §7` | Kết quả |
|---|---:|---:|---:|---:|---:|---|
| `POST /api/v1/analyze` (M4) | 89 (71 / 18) | `0,1170 s` | **`0,8903 s`** | `1,7446 s` | `p95 <= 1,5 s` | **Đạt** |
| `POST /api/v1/explain` (≤ 128 từ) | 19 (16 / 3) | `0,4535 s` | **`1,8655 s`** | `2,4375 s` | `p95 <= 10 s` | **Đạt** |
| `POST /api/v1/product/analyze` (50 review, M4 + I2) | 15 (14 / 1) | `6,3789 s` | **`6,7032 s`** | `6,7637 s` | `p95 <= 20 s` | **Đạt** |
| `POST /api/v1/batch` (200 dòng, M4) | 2 (1 / 1) | `2,9692 s` | `2,9692 s` | **`2,9692 s`** | `<= 60 s` | **Đạt** |
| Cold start Azure (từ 0 replica → `/readyz` 200) | 1 (1 / 0) | — | — | **`26,371 s`** | `<= 120 s` | **Đạt** |
| Peak memory / RSS (`2 vCPU / 4 GiB`) | Container Linux cùng digest dưới tải 2 người dùng `load_test.py` (60 giây) | — | — | **`2,7049 GiB`** (`cgroup v2 memory.peak`, `2.769,84 MiB`; tổng `VmHWM` = `2,1221 GiB`) | `<= 3,6 GiB` | **Đạt** |

*Ghi chú về RAM trên Azure:* Azure Monitor không xuất chuỗi `WorkingSetBytes` / `MemoryPercentage` trên môi trường `env-viettrust-demo` (`appLogsConfiguration.destination = null`); `RestartCount` giữ nguyên `0` và không có lỗi `5xx`/OOM suốt lượt chạy 5 phút. Số peak RSS `2,7049 GiB` đo trực tiếp từ `cgroup v2 memory.peak` của container Linux `linux/amd64` cùng digest (`2 vCPU / 4 GiB`) dưới cùng tải 2 người dùng `scripts/load_test.py`.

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
[Hướng dẫn đóng gói và vận hành](../docs/WEB_DEPLOYMENT_VI.md#3-xây-dựng-và-kiểm-chứng-bundle-phát-hành-m4--i2-r01--r08) ghi lệnh build, `scripts/smoke_test.py` và provenance đầu vào.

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
