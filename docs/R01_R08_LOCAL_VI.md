# Chuẩn bị bundle M4 + I2 và dashboard sản phẩm

Nhánh triển khai R01/R08 đồng bộ với `origin/main` tại commit `108cbd7` (PR #164 G4 và PR #165 E06).
Hồ sơ kiểm và bằng chứng bản phát hành nằm trong
[hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r01-và-r08).

## Build và mở candidate riêng tư

Chuẩn bị tài nguyên Java 17 theo [hướng dẫn tiền xử lý](PREPROCESSING_VI.md).
Đặt bản sao snapshot PhoBERT đúng revision vào thư mục cục bộ. Builder lấy
`config.json`, `tokenizer.json`, `vocab.txt` và `bpe.codes` từ snapshot.
Đặt hai giấy phép dưới `artifacts/r01-licenses/` theo đúng tên.

- `phobert-LICENSE` lấy từ [PhoBERT tại commit 7b4a3e3](https://raw.githubusercontent.com/VinAIResearch/PhoBERT/7b4a3e38cd316c14d4006fe0328d3e2d6f1edada/LICENSE).
- `vncorenlp-LICENSE` lấy từ [VnCoreNLP tại commit D05](https://raw.githubusercontent.com/vncorenlp/VnCoreNLP/62bbc58fe5d113c898eae112656be97dcf50b3a0/LICENSE.md).

Khi đã nhận các đầu vào riêng tư bên dưới, chạy từ thư mục gốc repo bằng PowerShell.

```powershell
$Snapshot = "artifacts/n15_docker_20261208/hub/models--vinai--phobert-base/snapshots/01daacda68afe13d83023d16ec647239e344a1e6"
.\.venv\Scripts\python.exe -X utf8 scripts\build_bundle.py --candidate --out models/bundles/r01-candidate --tokenizer-snapshot $Snapshot
$env:VIETTRUST_BUNDLE_MODE = "candidate"
$env:VIETTRUST_BUNDLE = "$PWD\models\bundles\r01-candidate"
$env:PYTHONPATH = "$PWD\src"
.\.venv\Scripts\python.exe -m uvicorn reviewtrust.serving.app:create_app --factory --host 127.0.0.1 --port 8080 --no-access-log
```

Mở `http://127.0.0.1:8080/` và chọn sản phẩm mẫu hoặc nhập review tự viết. Kiểm
`/readyz`, `/api/v1/model` và bundle ID trên báo cáo. Candidate mang trạng thái
`candidate_pending_g4`. Profile mặc định dành cho phát hành và từ chối candidate.
Chọn `VIETTRUST_BUNDLE_MODE=legacy` để chạy thử M1 của B04. [Web và demo B04](WEB_DEPLOYMENT_VI.md).

## Chạy Playwright local

Cài `playwright==1.60.0` trong môi trường kiểm thử. Lệnh sau dùng Microsoft Edge đã cài.

```powershell
$env:VIETTRUST_PLAYWRIGHT_CHANNEL = "msedge"
.\.venv\Scripts\python.exe -m pytest -q tests/test_product_browser.py
```

Playwright mở dashboard qua máy chủ loopback và API thật với dự đoán synthetic.
Test bao phủ claim, highlight, dịch vụ, MatchGate, bộ lọc, thông báo rỗng,
lỗi nhập liệu, chưa sẵn sàng và thử lại sau timeout, giao diện mobile và hiển thị markup.
Các lần kiểm bundle phát hành dùng biên nhận G4 và các đầu vào đã xác minh.

## Build bundle phát hành sau G4

Merge `origin/main` (gồm PR #164 tại `ef3649e` và PR #165 tại `108cbd7`).
Builder lấy đúng sáu JSON tổng hợp từ commit G4 và kiểm chúng với
`artifacts/predictions/test_event/event_receipt.json`.

```powershell
git fetch origin main
$Snapshot = "artifacts/n15_docker_20261208/hub/models--vinai--phobert-base/snapshots/01daacda68afe13d83023d16ec647239e344a1e6"
.\.venv\Scripts\python.exe -X utf8 scripts\build_bundle.py --out models/bundles/release-20261209 --tokenizer-snapshot $Snapshot
.\.venv\Scripts\python.exe -X utf8 scripts\smoke_test.py --bundle models/bundles/release-20261209 --handoff "C:\Users\nakro\Downloads\VietTrust_Handoff_Minh_G4_G5_20261209.zip" --samples 5 --offline
$env:VIETTRUST_BUNDLE_MODE = "release"
$env:VIETTRUST_BUNDLE = "$PWD\models\bundles\release-20261209"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
.\.venv\Scripts\python.exe -m uvicorn --app-dir src --factory reviewtrust.serving.app:create_app --host 127.0.0.1 --port 18765 --no-access-log --no-proxy-headers
```

Nếu đã có bundle ở đường dẫn đích, dùng lại bundle hoặc chọn tên thư mục khác
để kiểm build lặp. Kiểm `/readyz`, `/api/v1/model`, `scripts/smoke_test.py` và
dashboard tại `http://127.0.0.1:18765/`. Đối chiếu `bundle_id` trên các đầu ra.

Lưu ý trước khi chạy R03/R04: vì `card.json` ghi `base_commit` và `source_sha256` của mã nguồn, hãy build lại bundle từ commit sạch đã gắn tag phát hành (ví dụ `release-1`) và chạy lại `scripts/smoke_test.py` để lấy đúng `bundle_id` cuối dùng cho Docker, Azure và báo cáo.

## Đầu vào đã nhận từ Huy

- Checkpoint `artifacts/e01/jobs/E01.M4.phobert.lr2e-05.ep2.seed42/checkpoints/final.safetensors`.
  SHA-256 `b0a325251fe38acc7f9db68eb0f6909ca8318983bc0eeada5941981b8dd4de8e`.
- `artifacts/e02/M4.calibration.json` liên kết đúng run E01 và checkpoint trên.
  Giá trị đầy đủ của T là `1.2120311692266492`. [Kết quả công khai của E02](../reproducibility/metrics/calibration.json).
- Biên nhận G4 với SHA-256 `60f5d02ee38f6339b297f2a91170387f63121a11653f73c8a2bdf699f6ee3735`
  và sáu tệp tổng hợp đã merge qua PR #164. Ba tệp dự đoán riêng tư dùng để
  đối chiếu một mẫu nhỏ theo SYSTEM_SPEC §8. Giữ tệp gốc trong gói bàn giao.
  [Quy trình G4](IMPLEMENTATION_PLAN.md#63-sự-kiện-test).

Checkpoint I2 seed 42 có SHA-256
`90e26e5e1bd2a6f2f8194f49398e182f40defec5025be10f7a2742aa7e3d6ebc`.
Builder tìm nó trong `artifacts/i2_screen_v1` hoặc cây artifact của `artifacts/i2-worktree`.
