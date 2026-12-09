# Chạy và kiểm tra G2a trên máy Minh

**Trạng thái 09/12/2026:** Toàn bộ G2a đã merge vào `main` qua PR #155 (`db9b433`) và
chốt đóng băng qua PR #157 (`9464533`, annotated tag `insight-freeze` `8391b836`).
Các lệnh dưới đây là hướng dẫn tái lập và kiểm chứng; không sửa tệp đóng băng sau tag.

[PROJECT_STATUS](PROJECT_STATUS.md) ghi trạng thái. [ROADMAP](ROADMAP.md) giữ
điều kiện nghiệm thu. [Hồ sơ G2a](../reproducibility/g2a/README.md) giữ số liệu
và giới hạn của lần kiểm. [Hồ sơ freeze](../reproducibility/freeze.md) giữ bảng đối chiếu SHA-256.

## 1. Kiểm API, dashboard và các quy tắc

Dùng Python 3.11 trong môi trường theo [CONTRIBUTING](../CONTRIBUTING.md).
Chuẩn bị bundle M1 C_none và tài nguyên Java theo
[hồ sơ bàn giao](MINH_C_NONE_HANDOFF_VI.md).

```powershell
.venv/Scripts/python.exe -X utf8 scripts/smoke_product_report.py
.venv/Scripts/python.exe -m pytest -q tests/test_fixtures_spec.py tests/test_product_report.py tests/test_endtoend.py
$env:VIETTRUST_BUNDLE_MODE = "legacy"
.venv/Scripts/python.exe -m uvicorn reviewtrust.serving.app:create_app --factory --host 127.0.0.1 --port 8765 --no-access-log
```

Mở `http://127.0.0.1:8765/`. Chọn **Điện thoại Mẫu A**. Sau khi gửi,
kiểm điểm mạnh, điểm yếu, danh sách bằng chứng và bộ lọc. Thử mở một review từ
báo cáo sang trang kiểm tra từng review. Có thể nhập CSV thay cho mẫu.

Bản thử dùng M1 C_none và I0. Dashboard chạy MatchGate ở chế độ
`display_only` theo N19. Với loại sản phẩm chưa nhận diện, dashboard báo
`CONTEXT_NOT_CHECKED`. API giữ mã bundle thật và cảnh báo xác suất M1 chưa
hiệu chỉnh. Trang `/review.html` giữ luồng B04.

## 2. Chạy N13 trên CUDA

Kiểm phiên bản driver và môi trường theo [LOCAL_GPU](LOCAL_GPU_VI.md). Phiên
08/12 dùng PyTorch `2.15.0+cu132`. Tạo worktree riêng từ commit chứa runner
để giữ mã nguồn sạch trong lúc triển khai các phần khác.

```powershell
git worktree add --detach artifacts/i2-worktree 7bbd252
Set-Location artifacts/i2-worktree
$env:VIETTRUST_DATA = (Resolve-Path ../../data).Path
../../.venv-gpu/Scripts/python.exe scripts/run_i2_screen.py --plan
../../.venv-gpu/Scripts/python.exe scripts/run_i2_screen.py --timing --device cuda
../../.venv-gpu/Scripts/python.exe scripts/run_i2_screen.py --execute --device cuda
```

Nếu tiến trình trước đã dừng và worktree có đúng commit cùng tệp số đo timing,
chạy lại riêng lệnh `--execute` tại đó để tiếp tục. Giữ cùng môi trường,
thư mục và dữ liệu.
Runner kiểm danh tính, bỏ qua lượt đã hoàn thành sau khi kiểm hash, rồi tải
checkpoint của lượt dở. Thêm `--local-files-only` nếu đã có đủ ba backbone
đúng revision trong cache. Nếu chạy trên máy khác, dùng output riêng cho phép
đo timing trên đúng GPU đó.

Kết quả ở `artifacts/i2-worktree/artifacts/i2_screen_v1/`. Checkpoint và dự
đoán Dev là riêng tư. Khi có đủ 11 lượt và replication, lấy số tổng hợp từ
`report.json` và giữ danh tính cấu hình, commit và hash. Trong G2a chỉ dùng
UIT Train để fit và UIT Dev để chọn.

Từ gốc repo, chạy lệnh sau để xuất logit UIT Dev từ các best checkpoint đã hoàn tất.
Lệnh dùng CPU mặc định và ghi dưới `dev_logits/` trong thư mục riêng của lượt chạy.

```powershell
.venv/Scripts/python.exe scripts/run_i2_screen.py --export-logits --output artifacts/i2-worktree/artifacts/i2_screen_v1
```

Lệnh kiểm hash đầu vào và thứ tự dòng. Sai số tuyệt đối cho phép khi so sigmoid
với xác suất đã lưu là `2e-5` vì phép tính FP32 có thể khác theo thiết bị.
Có thể chạy lại khi có thêm checkpoint. Nếu CPU không khớp sai số, kiểm nguyên nhân
và dùng `--device cuda` trên GPU của lượt chạy sau khi GPU rảnh.

## 3. Chạy N14, N15 và N19

Các lệnh N19 dưới đây mô tả lượt Dev đã thực hiện. Kết quả dùng đúng tài
nguyên và chế độ ghi trong [D-114](../reproducibility/decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19).

Chạy từ thư mục gốc của nhánh triển khai:

```powershell
.venv/Scripts/python.exe scripts/run_insight_evidence.py --output artifacts/insight/n14_baselines.json
.venv-gpu/Scripts/python.exe scripts/run_insight_evidence.py --i2-run artifacts/i2-worktree/artifacts/i2_screen_v1 --i2-device cuda --output artifacts/insight/n14_all.json
.venv/Scripts/python.exe -X utf8 scripts/audit_matchgate_terms.py
```

Lệnh đầu đo IB, I0 và I1. Lệnh thứ hai thêm I2 seed 42. Runner áp dụng
[D-113](../reproducibility/decisions.md#d-113--chọn-mệnh-đề-đầu-khi-điểm-bằng-nhau)
và ghi số review và cặp dự đoán có mệnh đề đồng điểm.
Lệnh thứ ba kiểm nguồn Train và so khớp cả cụm từ với từ điển khía cạnh.
Với tài nguyên đã đo, nguồn Train đạt và phép đối chiếu báo hai mục được
duyệt theo D-114. Lệnh trả mã 0. Với mục trùng ngoài ngoại lệ, lệnh trả mã 1.
Xem [hồ sơ rà N19](../reproducibility/g2a/README.md#kiểm-ngoại-lệ-n19-theo-d-114).

Lấy ba tệp A04 adjudicated qua kênh riêng theo [data/README](../data/README.md).
Tệp phải khớp receipt. Khi có I2 seed 42 và A04, chạy:

```powershell
$i2Run = "artifacts/i2-worktree/artifacts/i2_screen_v1"
.venv/Scripts/python.exe scripts/run_g2a_dev.py n15 --i2-run $i2Run --output artifacts/insight/n15_dev.json
```

Phối hợp Huy đo ngân sách theo SYSTEM_SPEC §7. Gọi lại N15 với
`--budget <tệp-mục-lục>` và một đường dẫn output mới. Tệp mục lục JSON dùng
`version: n15_cpu_budget_v1`, `m4` và các mục `i2_latency`, `i2_memory`,
`i1_latency`. Mục `i1_latency` áp dụng khi kiểm ứng viên I1. Mỗi mục có
`path` tính từ thư mục mục lục và `sha256` của tệp kết quả đo.

- Mỗi tệp kết quả ghi `m4`, `device`, `vcpus`, `memory_limit_gib`,
  `torch_threads`, `hardware`, `workload`, `method`, `warmup_requests`
  và `measured_requests`. Danh tính model có `model_id`, `weights_sha256`
  và `revision` cho model neural. Ghi giới hạn thực của môi trường đo.
- Tệp latency ghi `insight`, `endpoint` là `/api/v1/product/analyze`,
  `review_count` là 50 và `p95_seconds`. Với I1, `insight` có thêm
  `baseline_sha256` của bảng B08.
- Tệp memory ghi `peak_rss_gib`, `simultaneously_loaded: true` và danh
  tính trong `loaded_encoders` với bốn trường `m4`, `m5_review`,
  `m5_description` và `i2`. Ghi phương pháp kiểm bốn encoder cùng nạp.

Khi bằng chứng I2 thiếu hoặc sai, N15 giữ trạng thái ngân sách `pending`.
Nhóm xác nhận kết quả đo thực tế và ghi quyết định runtime.

Huy bàn giao checkpoint M4 và M5 fold 0, seed 42 cho phép đo N15 trước
calibration. Sau khi kiểm SHA-256 gói và các thành phần, dùng
`scripts/benchmark_n15_cpu.py` trong container Linux 2 vCPU, 4 GiB.
Truyền thư mục checkpoint qua `--handoff`, lượt I2 đủ 11 fit qua `--i2-run`
và thư mục trống dưới `artifacts/` qua `--output`. Runner dùng 50 review tự
viết và chấm mệnh đề bằng I2 seed 42. Tệp `index.json` trỏ đến hai kết quả
cần cho `run_g2a_dev.py n15 --budget`. Chế độ `--preflight` ghi phép kiểm
trên máy hiện hành. Chỉ lượt Linux đúng giới hạn mới sinh mục lục N15.

Lượt N19 đã ghi trong hồ sơ chạy lệnh sau cho mục có đích thuộc năm sản
phẩm Dev đầu. Bước này dùng nhãn loại của năm sản phẩm đầu để chấm độ đúng
của loại đích. Runner dùng kết quả N15 đã chọn I2 và quy tắc bằng chứng D-113.

```powershell
$n15Decision = "reproducibility/metrics/insight_runtime_decision_20261208.json"
.venv/Scripts/python.exe scripts/run_g2a_dev.py n19-review --i2-run $i2Run --runtime-decision $n15Decision --output artifacts/insight/n19_review.json
```

Minh cập nhật trạng thái `reviewed` và hash cùng nhau trước lượt đo đã ghi.
Lệnh sau đã chấm nhóm có đích thuộc năm sản phẩm Dev cuối với đúng hash đã rà.

```powershell
.venv/Scripts/python.exe scripts/run_g2a_dev.py n19-policy --i2-run $i2Run --runtime-decision $n15Decision --output artifacts/insight/n19_policy.json
```

## 4. Kiểm trước bàn giao

```powershell
.venv/Scripts/ruff.exe check .
.venv/Scripts/mypy.exe src
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -I scripts/validate_docs.py .
node --test tests/web/contract.test.mjs tests/web/controller.test.mjs tests/web/product.test.mjs
```

Đối chiếu [hồ sơ freeze](../reproducibility/freeze.md). N20 đã chốt tag `insight-freeze`
ngày 09/12/2026 trên `main` (`9464533`) theo [IMPLEMENTATION_PLAN §6.1](IMPLEMENTATION_PLAN.md#61-chốt-g2a-insight-freeze--việc-n20).
