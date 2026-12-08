# Chạy và kiểm tra G2a trên máy Minh

[PROJECT_STATUS](PROJECT_STATUS.md) ghi trạng thái. [ROADMAP](ROADMAP.md) giữ
điều kiện nghiệm thu. [Hồ sơ G2a](../reproducibility/g2a/README.md) giữ số liệu
và giới hạn của lần kiểm.

## 1. Kiểm API, dashboard và các quy tắc

Dùng Python 3.11 trong môi trường theo [CONTRIBUTING](../CONTRIBUTING.md).
Chuẩn bị bundle M1 C_none và tài nguyên Java theo
[hồ sơ bàn giao](MINH_C_NONE_HANDOFF_VI.md).

```powershell
.venv/Scripts/python.exe -X utf8 scripts/smoke_product_report.py
.venv/Scripts/python.exe -m pytest -q tests/test_fixtures_spec.py tests/test_product_report.py tests/test_endtoend.py
.venv/Scripts/python.exe -m uvicorn reviewtrust.serving.app:create_app --factory --host 127.0.0.1 --port 8765 --no-access-log
```

Mở `http://127.0.0.1:8765/index.html`. Chọn **Điện thoại Mẫu A**. Sau khi gửi,
kiểm điểm mạnh, điểm yếu, danh sách bằng chứng và bộ lọc. Thử mở một review từ
báo cáo sang trang kiểm tra từng review. Có thể nhập CSV thay cho mẫu.

Bản thử dùng M1 C_none và I0. Dashboard báo `CONTEXT_NOT_CHECKED` trong khi
N19 chưa có resource đã rà và chế độ đã chốt. API giữ mã bundle thật và cảnh báo
xác suất M1 chưa hiệu chỉnh. Trang `/review.html` giữ luồng B04.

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

## 3. Chạy N14, N15 và N19

Chạy từ thư mục gốc của nhánh triển khai:

```powershell
.venv/Scripts/python.exe scripts/run_insight_evidence.py --output artifacts/insight/n14_baselines.json
.venv/Scripts/python.exe scripts/run_insight_evidence.py --i2-run artifacts/i2-worktree/artifacts/i2_screen_v1 --output artifacts/insight/n14_all.json
.venv/Scripts/python.exe -X utf8 scripts/audit_matchgate_terms.py
```

Lệnh đầu đo IB, I0 và I1. Lệnh thứ hai dùng cấu hình I2 đã chọn với trọng số
seed 42. Runner ghi số trường hợp mệnh đề khác nhau bằng điểm nếu gặp.
Trường hợp đó cần nhóm xác nhận quy tắc trước khi công bố bảng của mô hình.

Lấy ba tệp A04 adjudicated qua kênh riêng theo [data/README](../data/README.md).
Tệp phải khớp receipt. Khi có I2 seed 42 và A04, chạy:

```powershell
$i2Run = "artifacts/i2-worktree/artifacts/i2_screen_v1"
.venv/Scripts/python.exe scripts/run_g2a_dev.py n15 --i2-run $i2Run --output artifacts/insight/n15_dev.json
.venv/Scripts/python.exe scripts/run_g2a_dev.py n19-review --i2-run $i2Run --runtime-decision artifacts/insight/n15_dev.json --output artifacts/insight/n19_review.json
.venv/Scripts/python.exe scripts/run_g2a_dev.py n19-policy --i2-run $i2Run --runtime-decision artifacts/insight/n15_dev.json --output artifacts/insight/n19_policy.json
```

Nếu N15 cần kết quả ngân sách, phối hợp Huy đo M4 và I2 theo SYSTEM_SPEC §7.
Gọi lại N15 với `--budget <tệp-số-đo>` và một đường dẫn output mới. Tệp đo cần
`i2_weights_sha256`, `guard_model_id`, `device`, `vcpus`, `memory_limit_gib`,
`torch_threads`, `review_count`, `warm_requests`, `p95_seconds` và
`peak_rss_gib`. Ghi phần cứng, workload, số warmup, ID trọng số guard và
phương pháp đo cạnh kết quả. N15 chỉ tạo kết quả ứng viên để nhóm ghi quyết định.

Chỉ dùng `n19-review` để rà với năm sản phẩm Dev đầu. Khi Minh đã rà danh sách,
cập nhật trạng thái `reviewed` và hash cùng nhau. Sau đó dùng `n19-policy` cho
năm sản phẩm Dev sau và giữ nguyên danh sách theo kết quả phép đo đó.

## 4. Kiểm trước bàn giao

```powershell
.venv/Scripts/ruff.exe check .
.venv/Scripts/mypy.exe src
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -I scripts/validate_docs.py .
node --test tests/web/contract.test.mjs tests/web/controller.test.mjs tests/web/product.test.mjs
```

Đối chiếu [hồ sơ freeze](../reproducibility/freeze.md). N20 cần Huy và Minh
xác nhận đủ điều kiện trên commit `main` thực tế theo IMPLEMENTATION_PLAN §6.1.
