# Bàn giao và tái lập G2a (`insight-freeze`)

**Trạng thái đóng băng (09/12/2026):** toàn bộ G2a đã merge vào `main` qua PR #155 (`db9b433`) và chốt đóng băng qua PR #157 (`9464533`, annotated tag `insight-freeze` `8391b836`). Không sửa các tệp đã đóng băng sau tag; đối chiếu đầy đủ 25 SHA-256 tại [hồ sơ freeze](../freeze.md).

Ngày 08/12/2026, worktree triển khai `feature/g2a-product-report` bắt đầu từ
`348ec4e` và worktree thí nghiệm I2 tại `artifacts/i2-worktree` dùng commit
`7bbd252`. [Hồ sơ QA](validation_20261208.json) ghi kiểm local trên commit sạch.

| Việc | Bằng chứng local | Còn chờ |
|---|---|---|
| B09 · Minh | Mã dùng chung của routing, relevance và aggregation. Test đọc 5 fixture A và 14 fixture G trực tiếp từ SYSTEM_SPEC | Đối chiếu phiên bản khi nghiệm thu N20 |
| B10 · Minh | Demo M1 C_none + I0 đã kiểm trong Chrome. API và dashboard trả 200. 8 review tự viết cho 2 điểm mạnh, 1 điểm yếu và 6 bằng chứng. Lệnh CI có cả test dashboard và đã đạt local | Chờ kết quả CI GitHub |
| N13 · Minh | [Bảng tổng hợp](../metrics/insight_i2_uit_dev_20261208.json) có đủ 11 lượt, gồm hai seed lặp. Đã kiểm logit riêng tư. Một epoch timing PhoBERT trên RTX 4060 Laptop 8 GiB với PyTorch `2.15.0+cu132` mất 67,91 giây | Đối chiếu danh tính khi nghiệm thu G2a |
| N14 · Minh | [Bảng UIT Dev theo D-113](../metrics/insight_evidence_dev_d113_20261208.json) có kết quả IB, I0, I1 và I2 seed 42 trên 1.112 review. I1 và I2 mỗi mô hình có một review với một cặp dự đoán hòa điểm. UIT Dev có 0 review không có mệnh đề | Dùng cùng bộ chọn bằng chứng khi chạy E07 |
| N15 · Minh | [Quyết định N15](../metrics/insight_runtime_decision_20261208.json) chọn I2. Pair micro-F1 của I0, I1 và I2 lần lượt là 0,3446, 0,6095 và 0,7236 trên 71 review gold NO-SPAM. Chênh lệch I2 − I1 là 0,1142, khoảng bootstrap 95% [0,0660, 0,1573]. [Benchmark CPU theo D-113](../metrics/insight_runtime_cpu_d113_20261208.json) đạt p95 13,60 giây và peak RSS 2,73 GiB | Đối chiếu danh tính khi nghiệm thu G2a |
| N19 · Minh | [Bảng Dev theo D-113](../metrics/matchgate_dev_d113_20261208.json). Danh sách 32 thuật ngữ giữ nguyên sau khi rà 90 mục. Phép đo trên 78 mục của nhóm cuối cho thấy 3/54 mục gold MATCH bị loại nhầm và 5/13 cặp swap gold MISMATCH được phát hiện. [D-114](../decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19) duyệt hai ngoại lệ và giữ `display_only` | Đối chiếu hash khi nghiệm thu N20 |
| B12 · Huy + Minh | Kiểm policy và ghép sản phẩm theo định danh. Test hồi quy dùng sản phẩm tự viết | Huy và Minh cùng rà |
| N20 · Huy + Minh | [Bảng điều kiện freeze](../freeze.md) | Các điều kiện trên, kiểm phiên bản merge và xác nhận chung |

Timing I2 ở `artifacts/i2-worktree/artifacts/i2_screen_v1/timing/i2-phobert-0-s42/result.json`
có SHA-256 `2f565d9c20f37836b533969a78342357268423c9e26512066157103d3d81e9e3`.
Lượt đo timing nằm ngoài phép chọn N13. Runner của lượt screen giữ xác suất
sigmoid, trọng số và mã dòng trong thư mục riêng. Lệnh `--export-logits` tái
chạy suy luận trên best checkpoint đã hoàn tất và lưu logit ở thư mục riêng.
D-113 chốt thứ tự xuất hiện để quyết định giữa các mệnh đề cùng điểm.

Minh gửi `A04.zip` lần đầu ngày 08/12. SHA-256 trùng gói SV2 trong
`data/annotations/handoff/`. Gói có ba tệp nhãn Dev của SV2. Bộ adjudicated
trong [receipt](../agreement/dev_adjudication_20261114.json) dùng bản SV1 theo
quyết định của nhóm. Trong lần bàn giao tiếp theo ngày 08/12, Minh nhận từ
Huy đủ ba JSONL adjudicated. Cả ba tệp đã khớp SHA-256 trên máy Minh. Tập Dev
có 84 review trên 10 sản phẩm, trong đó 71 review có nhãn gold `NO-SPAM`.

## Sửa sau rà soát 08/12

| Phần | Trường hợp kiểm hồi quy | Kết quả sửa |
|---|---|---|
| N19 | Cặp swap có nguồn thuộc nhóm cuối và đích thuộc nhóm đầu | Cặp vẫn được tính một lần. Đổi nhãn loại nguồn không đổi kết quả rà |
| N15 | Số đo âm, số không hữu hạn, sai model, thiếu encoder, đúng ngưỡng | Hồ sơ sai hoặc thiếu giữ trạng thái `pending`. Test dùng dữ liệu tự viết |
| B12 | Hai review trong bucket `product` cùng tạo claim dịch vụ. Natural và swap có nhãn `NONE` | Coverage là 2/2 cho cả báo cáo. Chỉ số `NONE` có count và tỷ lệ theo từng tập |
| N13 | Báo cáo có seed trùng hoặc sai cấu hình. Chạy lại xuất logit | Bộ đọc kiểm đủ 11 lượt. Lệnh xuất kiểm hash, thứ tự dòng và độ khớp với xác suất gốc |
| B10 | Tham chiếu request không phân giải từ OpenAPI. Trang chủ mở trang review | OpenAPI dùng schema thành phần. `/` mở dashboard và `/review.html` mở trang review |

Lượt kiểm local dùng working tree của nhánh `feature/g2a-product-report`,
với HEAD `42d86be`. Pytest đạt 751 test. Node đạt 14 test web. Ruff, mypy,
validator tài liệu và `git diff --check` đạt. Windows phát thông báo PyJNIus
khi khởi tạo Java. Pytest chạy đến cuối và trả mã 0.

Smoke dùng bundle `e5ca048cedfb` và I0. `/`, `/review.html`, `/readyz` và
API báo cáo đều trả HTTP 200. Chrome headless mở sản phẩm mẫu, xem mệnh đề
được tô sáng và mở tab đã điền review gốc. Báo cáo có 2 điểm mạnh, 1 điểm yếu,
6 bằng chứng và cảnh báo `CONTEXT_NOT_CHECKED`.

Lúc 15:38 ngày 08/12, N13 đã xong 9 lượt seed 42. Theo quy tắc đã đăng ký,
screen chọn PhoBERT với learning rate `5e-5` và ngưỡng `0.5`. Pair micro-F1
trên UIT Dev là `0.8337021815`. Hai lượt seed 13 và 2026 còn chờ kết quả.
Lệnh xuất lại đã xác minh logit của đủ 9 lượt screen. Sai số tuyệt đối lớn
nhất so với xác suất gốc là `9.238719940185547e-06`.

Lượt chạy sau đó hoàn thành hai seed lặp. Lần xuất seed 13 trên CPU vượt
dung sai `2e-5`. Lượt kiểm lại dùng GPU ban đầu sau khi huấn luyện kết thúc.
Cả hai bộ logit seed lặp khớp với sai số tối đa `1.1920928955078125e-07`.
Đã kiểm lại hash và thứ tự dòng của đủ 11 bộ logit.

Trạng thái tại thời điểm ghi nhận 08/12 là chờ N20; gate G2a đã được chốt ngày 09/12 qua tag `insight-freeze` (`9464533`). Xem mục lệnh tái lập ở cuối tài liệu này.

## Kiểm sau khi áp dụng D-113

Trên nhánh local của Minh, 757 test Python và 14 test web đạt. Ruff, mypy,
validator tài liệu, `git diff --check` và `check_insight_goal1.py` đạt.
Pytest hoàn tất với mã 0 sau thông báo khởi tạo PyJNIus trên Windows.

Smoke với bundle M1 `e5ca048cedfb` và I0 trả HTTP 200 cho dashboard,
trang review, readiness và API báo cáo. Mẫu tám review cho hai điểm mạnh,
một điểm yếu và sáu bằng chứng. API dùng `display_only` với tài nguyên
MatchGate đã kiểm hash. Bản chạy này là kiểm local trước nghiệm thu N20.

## Rà trước nghiệm thu chung ngày 08/12

- Phép rà phát hiện hai thuật ngữ N19 trùng từ điển khía cạnh. Minh và Huy
  sau đó duyệt ngoại lệ theo [D-114](../decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19).
- B12 ghép sản phẩm theo vị trí khi tính bootstrap. Với hai sản phẩm tự viết,
  đảo thứ tự ở một policy làm số sản phẩm đủ điều kiện tính chênh lệch
  precision giảm từ 1 xuống 0. Hàm cũng nhận tên policy sai và trả kết quả P1.
  Cần kiểm danh tính sản phẩm và tên policy ở đầu vào trước khi đóng băng B12.
- Test dashboard nằm trong `tests/web/product.test.mjs`. Bốn test của tệp này
  đạt local. Workflow CI tại thời điểm rà chỉ chạy hai tệp test cho trang kiểm tra review.

## Kiểm hồi quy trước N20

- B12 đã qua test đảo thứ tự ở hai phía của phép so sánh và ở từng lượt
  `P_rand`. Bootstrap dùng thứ tự định danh cố định. Các test bao phủ tên
  policy sai, định danh thiếu, trùng hoặc lệch tập, và tham chiếu
  `C*` hoặc `C*_rel` của sai sản phẩm. Chỉ số công bố ở mức tổng hợp.
- B10 đạt 14 test web theo đúng lệnh trong workflow mới. Smoke M1 + I0
  trả HTTP 200 ở dashboard, trang review, readiness và API báo cáo.
  Mẫu cho 2 điểm mạnh, 1 điểm yếu và 6 bằng chứng ở chế độ `display_only`.
  Kết quả CI GitHub đang chờ.
- Trước D-114, N19 kiểm đủ 32/32 thuật ngữ có nguồn Train. Phép đối chiếu trả mã 1 vì
  `ram` trùng PERFORMANCE và `bàn phím` trùng FEATURES. SHA-256 của hai YAML,
  cấu hình chế độ và báo cáo N19 khớp bản đã ghi.

Lượt kiểm local trên working tree của `42d86be` đạt 774 test Python,
trong đó bộ test B12 và phép rà thuật ngữ có 24 test. Ruff, mypy, validator
tài liệu và `git diff --check` đạt. Windows in thông báo PyJNIus khi nạp
Java và pytest hoàn tất với mã 0.

### Tệp bàn giao PR

- Bản sửa kiểm đầu vào và CI gồm `src/reviewtrust/evaluation/endtoend.py`,
  `src/reviewtrust/aggregation/resources.py`, `scripts/audit_matchgate_terms.py`,
  `tests/test_endtoend.py`, `tests/test_matchgate_terms.py` và
  `.github/workflows/ci.yml`. Test web nằm trong `tests/web/product.test.mjs`.
- Chuyển cùng phần G2a đã có commit và các tệp đang sửa của nhánh. Lệnh
  `git diff --name-only 348ec4e` liệt kê các tệp đã theo dõi so với gốc nhánh.
  Lệnh `git ls-files --others --exclude-standard` liệt kê các tệp mới.
  Trong danh sách mới có `configs/relevance/matchgate_v1.yaml`,
  `scripts/benchmark_n15_cpu.py`, `src/reviewtrust/evaluation/matchgate_dev.py`,
  `src/reviewtrust/insight/i2_logit_export.py` và `runtime_budget.py` trong
  cùng thư mục. Các test mới tương ứng là `tests/test_matchgate_dev.py`,
  `tests/test_i2_logit_export.py` và `tests/test_runtime_budget.py`.
- Hồ sơ mới trong `reproducibility/metrics/` gồm
  `insight_i2_uit_dev_20261208.json`,
  `insight_evidence_dev_d113_20261208.json`,
  `insight_evidence_dev_followup_20261208.json`,
  `insight_runtime_dev_20261208.json`,
  `insight_runtime_decision_20261208.json`,
  `insight_runtime_cpu_20261208.json`,
  `insight_runtime_cpu_d113_20261208.json` và
  `matchgate_dev_d113_20261208.json`. Dữ liệu thô, nhãn, dự đoán theo
  dòng, khóa sản phẩm và checkpoint lưu riêng.

## Kiểm ngoại lệ N19 theo D-114

- Checker trả mã 0. Có 32/32 thuật ngữ có nguồn Train và đúng hai cặp trùng
  được duyệt. Test phát hiện mục trùng thứ ba, mục trùng với khía cạnh khác
  và từ chối áp dụng ngoại lệ khi hash tài nguyên hoặc cấu hình thay đổi.
- Smoke B10 trả HTTP 200 ở dashboard, trang review, readiness và API.
  Mẫu tiếp tục có 2 điểm mạnh, 1 điểm yếu và 6 bằng chứng ở `display_only`.
  Nhánh local dùng kết quả N19 đã đo. N20 chờ nghiệm thu chung.
- Lượt kiểm local đạt 778 test Python và 14 test web. Ruff, mypy, validator
  tài liệu và `git diff --check` đạt. PyJNIus in thông báo khi nạp Java
  trên Windows. Pytest hoàn tất với mã 0.

## Sửa P1 và P2 của PR #155

- B12 chấm nhận định dịch vụ với cặp vàng từ `NO-SPAM` và `SPAM-2`.
  Test tự viết kiểm riêng tham chiếu dịch vụ, `C*_rel` theo nhãn `MATCH`,
  bằng chứng sai sắc thái và bằng chứng từ `SPAM-1` hoặc `SPAM-3`.
  Với hai review dịch vụ `SPAM-2`, precision của `P*-gold` đạt 1,0
  và cả 2/2 bằng chứng đều đúng.
- B10 kiểm các mã cảnh báo theo mô tả và model ID `M1`,
  `M1_experimental`, `M4`. Test web kiểm lời hiển thị tiếng Việt.
  Smoke dùng bundle M1 thật và kiểm cả cảnh báo của MatchGate.
  Smoke trả HTTP 200 ở readiness, hai trang và API. Với mẫu tám review,
  báo cáo có 2 điểm mạnh, 1 điểm yếu và 6 bằng chứng.
- Bản sửa local đạt 808 test Python, 14 test web và 1.224 phép kiểm tài liệu.
  Ruff, mypy và `git diff --check` đạt. Huy rà lại bản sửa trên PR
  trước khi hai người nghiệm thu N20.

## Lệnh tái lập và kiểm chứng G2a (lịch sử)

Các lệnh sau dùng để đối chiếu lại quy tắc, bằng chứng và kiểm thử G2a (chỉ ghi vào thư mục output mới dưới `artifacts/`, không sửa tệp đã đóng băng trong [freeze.md](../freeze.md)):

```powershell
# 1. Kiểm tra fixture quy tắc (B09), báo cáo sản phẩm (B10) và end-to-end (B12)
.venv/Scripts/python.exe -m pytest -q tests/test_fixtures_spec.py tests/test_product_report.py tests/test_endtoend.py

# 2. Kiểm tra thuật ngữ MatchGate theo ngoại lệ D-114 (N19)
.venv/Scripts/python.exe -X utf8 scripts/audit_matchgate_terms.py

# 3. Chạy màn chọn backbone I2 trên CUDA (N13, môi trường .venv-gpu theo docs/LOCAL_GPU_VI.md)
.venv-gpu/Scripts/python.exe scripts/run_i2_screen.py --plan
.venv-gpu/Scripts/python.exe scripts/run_i2_screen.py --timing --device cuda
.venv-gpu/Scripts/python.exe scripts/run_i2_screen.py --execute --device cuda
.venv/Scripts/python.exe scripts/run_i2_screen.py --export-logits --output artifacts/i2-worktree/artifacts/i2_screen_v1

# 4. Đo mệnh đề bằng chứng (N14, D-113), quyết định runtime (N15) và MatchGate Dev (N19)
.venv/Scripts/python.exe scripts/run_insight_evidence.py --i2-run artifacts/i2-worktree/artifacts/i2_screen_v1 --output artifacts/insight/n14_all.json
.venv/Scripts/python.exe scripts/run_g2a_dev.py n15 --i2-run artifacts/i2-worktree/artifacts/i2_screen_v1 --output artifacts/insight/n15_dev.json
.venv/Scripts/python.exe scripts/run_g2a_dev.py n19-policy --i2-run artifacts/i2-worktree/artifacts/i2_screen_v1 --runtime-decision reproducibility/metrics/insight_runtime_decision_20261208.json --output artifacts/insight/n19_policy.json
```
