# Trạng thái triển khai VietTrust

**Hợp đồng:** 4.2.0 · **Đối chiếu:** 08/12/2026 · **Bàn giao Git:** mục 2.

Ngày 21/11, Huy báo nhóm đã nghiệm thu G1. N03 đã chạy đủ 39 fit trên laptop và
chọn **B\* = PhoBERT-base, learning rate 2e-5, `SD_L0` = 0,011028** (D-101).
N04 giữ L0 (D-103); Minh xác nhận G0/G1 ngày 21/11. G2a giữ đủ phạm vi (D-104).
**Hạn nộp cuối kỳ: 12/12/2026 21:30, đủ năm sản phẩm.** Dự án không còn hạn theo tuần (D-106);
việc còn lại theo thứ tự gate ở [checklist nộp bài](submission_checklist.md).
Từ 21/11 tới 05/12 repo không ghi thêm kết quả mới. Ngày 05/12, Huy chạy xong N05 (M4 trên `gcv3_product`), N06 (cache mô tả), N07/N08 (M5, đối chứng mô tả xáo và bootstrap RQ1) và N17 (OOF cho VietTrust-Eval và VietTrust-Anchor). Ngày 07/12, Huy xác nhận đã kiểm tay 200 mục N18. Cấu hình đã `frozen` (D-111). Ngày 08/12, D-112 chốt tệp `requirements-cuda.lock` (`torch==2.15.0+cu132`) dùng chung cho GPU local của Huy và Minh, đồng thời giữ CPU cho CI và web Azure 2 vCPU/4 GiB (D-93). Việc tiếp theo của ReviewGuard là N10 cùng Minh theo [ROADMAP](ROADMAP.md).
Trang này giữ trạng thái hiện hành; đặc tả giữ quy tắc, ROADMAP giữ phân công và
điều kiện hoàn thành, hồ sơ có ngày giữ bằng chứng tại thời điểm kiểm.

## 1. Kết quả và bằng chứng

**Ứng dụng của Minh:** checkout hiện hành có merge PR #94 tại `92c13fe`; không còn merge đang chờ. API C_none giữ bundle `e5ca048cedfb`. Web và triển khai Azure đã merge qua [PR #95](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/95) tại `23f85b0`; các kiểm PR thành công khi đối chiếu GitHub. Minh đã xác nhận QA web local; container Linux với model/Java thật đã qua smoke, non-root và readiness. Theo D-93, Minh chọn Azure Container Apps và xác nhận đăng ký Azure for Students với 100 USD. Azure Malaysia West đã deploy đúng image; web/API, readiness và model thật qua smoke 200. Spending limit On; cảnh báo 10 USD/tháng đã xác minh. [Hồ sơ thử](../reproducibility/release.md) phân biệt kiểm tự động, xác nhận thủ công và giới hạn. Deployment có bằng chứng cloud riêng; không suy ra CI hoặc G1 từ kiểm local.

**Rà Data report ngày 15/11:** bản sửa nội dung và adjudication đã merge qua [PR #96](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/96). Theo yêu cầu tiếp theo của Huy, D-97 sửa bố cục Section, bảng và hình. PDF và ZIP source nằm cùng LaTeX trong `docs/reports/data_report/`; [hồ sơ bố cục](../reproducibility/data_report/layout_20261114.json) ghi kiểm tra local. Ngày 15/11, Huy xác nhận hai người đã cùng rà nội dung, thảo luận và chốt nhãn. D-98 bổ sung phương pháp này, diễn giải agreement và sửa câu runtime cùng chú thích biểu đồ. [Hồ sơ biên tập](../reproducibility/data_report/editorial_20261115.json) ghi kiểm tra local. D-98 đã merge qua [PR #98](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/98). Bản sửa D-99 phân biệt κ không xác định theo công thức với giá trị bị loại theo quy tắc báo cáo; thêm bảng agreement và rút câu mở đầu về phương pháp. [Hồ sơ D-99](../reproducibility/data_report/kappa_revision_20261115.json) ghi kiểm local; D-99 đã merge qua [PR #99](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/99). D-100 rút phần κ vào chú thích, đưa giới thiệu và Hình 4 về cùng trang, bỏ ngắt trang cứng để phần nhận xét nối với kết luận. [Hồ sơ trình bày](../reproducibility/data_report/presentation_20261115.json) ghi kiểm local của bản sửa; GitHub ghi CI và merge riêng. Huy đã nộp `02-data-report.pdf` lên Moodle ngày 15/11 (D-105).

| Phần việc | Kết quả đã có | Bằng chứng và giới hạn |
|---|---|---|
| B05/B11 — Goal 4 của Minh | Minh xác nhận QA giao diện local. Docker Linux đã build/run, web/API thật và readiness 200; kiểm offline và bundle hỏng qua | [Hướng dẫn](WEB_DEPLOYMENT_VI.md), [smoke](../reproducibility/release.md). 542 test Python qua. Docker Desktop đã cài. Đã deploy Azure công khai theo D-93; subscription Enabled, spending limit On, cảnh báo 10 USD/tháng. [HTTP Azure](../reproducibility/b11/azure_http_smoke.json) qua; số đo startup theo hồ sơ thử |
| Data report — sửa 15/11/2026 | Báo cáo tiếng Anh bằng LaTeX theo đề `docs/course/ml-data.pdf`, PDF và ZIP source tái biên dịch local | [Bản chính và kiểm tra](reports/data_report/README.md). README giữ truy vết bằng chứng nội bộ; EDA bổ sung chỉ dùng Train. A04 hoàn tất theo xác nhận riêng của nhóm và bộ nhãn đã kiểm. Đã nộp Moodle 15/11 (D-105); G0/G1 nghiệm thu 21/11 (D-103) |
| Week 4–5 của Huy; D02, D03, D04 | Đã hoàn thành phạm vi được ghi nhận; Week 5 đã merge qua PR #85/#86 | [Hồ sơ Week 5](../reproducibility/week5/README.md); bốn fold và dữ liệu giữ nguyên hash |
| D05 — tiền xử lý | Đã merge qua PR #89; cache trên máy Huy có 23.181 dòng, đúng hash | [Hồ sơ D05](../reproducibility/d05/README.md), [kiểm cache Huy](../reproducibility/week6/cache_validation.json) |
| B01, D06, B02/B03 | Hàm đánh giá, tám hình EDA tổng hợp và CV cổ điển đã có kết quả Train | [Hồ sơ Week 6](../reproducibility/week6/README.md), [bảng CV](../reproducibility/metrics/classical_cv.json). M2w thắng với C=0,5; M1 là bundle xác suất để tích hợp |
| B07/B08 của Minh | Đã merge qua PR #90; IB/I0/I1 pair micro-F1 UIT Dev: 0,242120 / 0,601036 / 0,711554 | [Hồ sơ ReviewInsight](../reproducibility/insight/README.md). Chưa chọn mô hình runtime hoặc dùng Test |
| N01/N02 | Một fold M4/PhoBERT smoke và năm job timing CUDA/Tesla T4 đã có bằng chứng | [Hồ sơ N02](../reproducibility/week6/README.md#n02--timing-cuda-và-ngân-sách-d-75). Quota D-75 là số lịch sử, không xác nhận GPU còn lại hôm nay |
| M1 case/weight — D-78 đến D-83 | D-81 đủ 64 fold fit và 24 khoảng bootstrap; D-82 có bundle C_none riêng và sửa hai lỗi facts/I0 | [Báo cáo](reports/M1_CASE_WEIGHT_REPORT_VI.md), [kiểm D-82](M1_CANDIDATE_INTEGRATION_VI.md), [gói bàn giao](MINH_C_NONE_HANDOFF_VI.md). C_none vẫn là biến thể M1 experimental, chưa calibration; bundle A giữ nguyên |
| D07 — đủ điều kiện ngữ cảnh | Cả ba backbone: E(x) = 14.284/14.284; review bị cắt dưới 1% | [Báo cáo D07](../reproducibility/week7/context_audit.json), [cách đọc kết quả](WEEK7_HUY_VI.md#1-d07-đã-đo). Không fit mô hình hoặc đọc nhãn held-out |
| N03 — chọn backbone | **Xong 21/11 (D-101).** 39 fit trên RTX 3070, 3,60 giờ fit. OOF gộp `cv3_row` macro-F1 tốt nhất: PhoBERT 0,7484 (2e-5), BamiBERT 0,7341 (5e-6), ViSoBERT 0,6987 (1e-5). B\* = PhoBERT-base, rate 2e-5; ba seed 0,7484/0,7264/0,7394, `SD_L0` = 0,011028 | [Số tổng hợp](../reproducibility/metrics/backbone_screen.json), [readiness](../reproducibility/week7/readiness_n03_20261121.json). Ước lượng Train CV có selection bias, không phải kết quả Test. Không dùng nhãn Dev/Test. Run ghi `code_dirty` do file readiness chưa commit |
| D-85 — GPU laptop | Môi trường CUDA riêng nhận RTX 3070 8 GB; M4 cả ba backbone qua batch 16/256 token; resume khớp chính xác | [Kết quả và giới hạn](LOCAL_GPU_VI.md), [số đo](../reproducibility/week7/local_gpu.json), [kiểm bảo toàn](../reproducibility/week7/local_gpu_validation.json). 18/21 probe đạt ngay; ba probe AMP có hồ sơ chẩn đoán riêng. Phạm vi D-85 là đầu vào tổng hợp |
| N04 — loss study | **Xong 21/11 (D-103).** 6 fit; L1 0,7402 và L2 0,7374 đều thấp hơn L0 0,7484, không vượt ngưỡng 0,011028; **giữ L0** | [Số tổng hợp](../reproducibility/metrics/loss_study.json). Train CV, không dùng Dev/Test; commit `db2519a`, `code_dirty: false` |
| N05 — M4 trên `gcv3_product` | **Xong 05/12.** 9 fit trên RTX 3070 Laptop, 0,88 giờ fit. Macro-F1 OOF gộp, mean ± SD ba seed: `gcv3_product` 0,7353 ± 0,0191 (seed 42/13/2026: 0,7511/0,7140/0,7406); `cv3_row` (N03) 0,7381 ± 0,0110; chênh row − group 0,0028. F1 SPAM-1 trung bình 0,5150 (group) và 0,5372 (row). Giữ trọng số ba fold seed 42 kèm SHA-256 cho N17 | [Số tổng hợp](../reproducibility/metrics/m4_group_cv.json). Chỉ mô tả, không chọn gì; chưa phải bằng chứng RQ1 (cần bootstrap N08). Train CV, không dùng Dev/Test; commit `ee9ac48`, `code_dirty: false` |
| N06 — cache mô tả | **Xong 05/12.** E(x) = 14.284/14.284 dòng, không cần `M4_E`. 1.637 mô tả riêng biệt, 3.402 cửa sổ; độ phủ token trung bình 0,9941, thấp nhất 0,3211; 30 mô tả có hơn bốn cửa sổ | [Số tổng hợp](../reproducibility/metrics/description_cache.json). Chỉ mô tả Train, `B*` đóng băng; commit `393a8ae`, `code_dirty: false` |
| N07 — M5 trên `B*` | **Xong 05/12.** 30 fit trên RTX 3070 Laptop, 2,99 giờ fit; quy tắc biên không áp dụng. Dò learning rate trên `cv3_row`, seed 42: 1e-5 0,7120; **2e-5 0,7392 (chọn)**; 3e-5 0,7336. Macro-F1 OOF gộp, mean ± SD ba seed: `cv3_row` 0,7419 ± 0,0035; `gcv3_product` 0,7259 ± 0,0048 (M4: 0,7381 ± 0,0110 và 0,7353 ± 0,0191). `final_epochs` của M5 = 2. Giữ trọng số ba fold seed 42 trên `gcv3_product` | [Số tổng hợp](../reproducibility/metrics/rq1_cv.json). Train CV, không dùng Dev/Test; có chọn learning rate nên số `cv3_row` có thiên lệch chọn; commit `205cc6e`, `code_dirty: false` |
| N08 — mô tả xáo và bootstrap RQ1 | **Xong 05/12.** Bootstrap theo cụm nhóm sản phẩm, 2.000 lần, seed 2026, trên dự đoán trung bình seed 13 và 2026 (khoảng 95%): M5 − M4 trên `cv3_row` +0,0126 [0,0048; 0,0201]; trên `gcv3_product` +0,0030 [−0,0108; 0,0171]; mức tăng row − mức tăng group +0,0096 [−0,0054; 0,0245]; M5 − M5 xáo trên `cv3_row` +0,0092 [0,0009; 0,0170]. Mô tả xáo: 1.637 nhóm trong 12 danh mục, không danh mục nào chỉ có một nhóm; 95 dòng nhận mô tả ngoài danh mục của mình vì thuộc 3 nhóm nhiều danh mục (D-108) | Cùng file số tổng hợp. Diễn giải RQ1 và claim ngữ cảnh để cho E04 và báo cáo (AGENTS quy tắc 14; ML_SPEC §7.4, §7.6) |
| N17 — OOF cho VietTrust-Eval và VietTrust-Anchor | **Xong 05/12.** Logit OOF `gcv3_product` seed 42 của M4 và M5, chưa áp nhiệt độ: 386 dòng VietTrust-Eval (84 dev, 302 test; theo fold 120/185/81) và 167 dòng VietTrust-Anchor (69/55/43). Mỗi nhóm sản phẩm nằm trọn trong một fold; không đọc nhãn | [Số đếm và hash](../reproducibility/metrics/eval_oof.json). Tệp dự đoán riêng tư trong `artifacts/n17/`; commit `9af9dc9`, `code_dirty: false` |
| D-86 — N02 trên laptop | Đủ năm job, một epoch mỗi job; tổng 22,41 phút. N03 42 fit × 10 epoch dự toán 10,33 giờ gồm 25% dự phòng | [Số đo](../reproducibility/week7/local_timing.json), [kiểm bảo toàn](../reproducibility/week7/local_timing_validation.json), [cách đọc](LOCAL_GPU_VI.md#5-n02-trên-corpus-và-dự-toán-n03--d-86). Ngày 21/11, Huy xác nhận 11 giờ máy và N03 đã chạy trên laptop (D-101). Ngân sách toàn bộ Target trên laptop vẫn chưa lập lại |
| D-112 — CUDA local dùng chung | Chốt `requirements-cuda.lock` (`torch==2.15.0+cu132`, CUDA 13.2) trùng mọi pin còn lại của `requirements.lock`. Máy Huy (RTX 3070, driver `621.01`) đã xác minh; máy Minh (RTX 4060, cần driver `>= 580`) chờ Minh kiểm local. Giữ CPU cho CI và web Azure 2 vCPU/4 GiB (D-93) | [Hướng dẫn](LOCAL_GPU_VI.md), [quyết định](../reproducibility/decisions.md#d-112--unify-the-local-cuda-environment-on-torch-2150cu132-and-keep-cpu-serving-and-ci), `tests/test_cuda_lock.py`. Không đổi hợp đồng ML/System, dữ liệu hoặc trạng thái gate |
| A03 | Hai người đạt ngưỡng; Huy xác nhận đã thảo luận khác biệt. Export SV2 nhận 14/11 khớp đủ 50 nhãn và agreement cũ | [Agreement](../reproducibility/agreement.md), [kiểm tệp SV2](../reproducibility/agreement/calib_sv2_receipt_20261114.json). Đây là calib, không phải A04 dev |
| A04 — hoàn tất 14/11 | Huy xác nhận hai người thống nhất dùng bộ SV1. Đã lưu riêng và kiểm đủ 84 aspect, 168 match, 10 type adjudicated | [Hồ sơ adjudication](../reproducibility/agreement/dev_adjudication_20261114.json), D-95. Giữ hai bộ độc lập và agreement trước thống nhất (κ match = 0,555351). `completed.eval_dev=true`; test và Live/Anchor còn chờ |

## 2. Xác nhận của người dùng, Git và kiểm local

Huy cho phép coi phần tích hợp C_none của Minh đã chốt trong phiên 13/11. Đây là
xác nhận phạm vi tích hợp experimental. Nhận định chưa có mã API trong snapshot
của Huy đã được bổ sung bằng API merge PR #94. Goal 4 nay có frontend, xác nhận QA local và smoke HTTP Azure công khai. Chưa có browser tự động; không suy ra G1 từ deployment.

Ngày 14/11, Huy cho phép đưa toàn bộ công việc còn lại và Data report vào `main`.
Lần tích hợp này gồm D-78–D-86, công cụ tái lập và báo cáo tiếng Anh đã rà soát.
[Hồ sơ bàn giao](../reproducibility/reviews/main_integration_20261114.json) ghi
phạm vi, kiểm local và việc dọn file tạm. Trạng thái merge và CI được đối chiếu
trên [PR #92](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/92),
độc lập với các kiểm local.

GitHub Actions bị chặn ở bước khởi tạo do billing từ PR #107 ngày 05/12/2026 đến trước khi repo chuyển public ngày 07/12/2026. Các PR trong giai đoạn này ghi kết quả kiểm local.

Sau khi repo chuyển public, cả bốn lượt `ci` và `docs` theo sự kiện `push` và `pull_request` đều đạt trên commit `08df315` của PR #153. [Lượt `ci` của PR](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/47768312235/job/146464405962) · [Lượt `docs` của PR](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/47768312172/job/146464411532)

Theo D-107, bằng chứng nộp bài vẫn dùng kết quả bốn lệnh kiểm local (`ruff`, `mypy`, `pytest`, `validate_docs`) trên commit nộp. [Checklist nộp bài, mục 5](submission_checklist.md#5-kiểm-tra-cuối-trước-khi-bấm-nộp)

Commit `7084b19` và [validation.json](../reproducibility/week7/validation.json)
giữ trạng thái lịch sử trước khi D-84–D-86 được tích hợp. Các trường chưa push
trong snapshot đó không mô tả lần bàn giao hiện tại. Hồ sơ D-86 ghi việc kiểm
14 remote ref khi chưa tìm thấy mã ứng dụng hoặc URL deployment. PR #94 bổ sung API và PR #95 bổ sung web cùng bằng chứng triển khai Azure vào `main`. Ngày 21/11, Huy báo nhóm đã nghiệm thu G1 (D-101).
[Audit D-84](../reproducibility/reviews/week7_2026_11_13.md)
ghi phát hiện trước sửa và phạm vi rà soát.

## 3. Việc còn lại, chủ sở hữu và bước được phép

| Việc | Người phụ trách | Điều kiện hoặc bước tiếp |
|---|---|---|
| G0 | Huy + Minh | **Đã nghiệm thu 21/11 (D-103).** Minh xác nhận trong chat nhóm; [bằng chứng kỹ thuật local](../reproducibility/week6/g0_evidence.json) |
| B11 và G1 | Minh; Huy + Minh nghiệm thu | Nhóm nghiệm thu G1 ngày 21/11 (D-101, D-103). Web Azure và `/readyz` trả 200 cùng ngày. Theo dõi tín dụng Azure theo [hồ sơ thử](../reproducibility/release.md) |
| N10 | Huy + Minh | Đầu vào CV của ML_SPEC §7.4 đã có trong [số tổng hợp N07](../reproducibility/metrics/rq1_cv.json). So với M4, mức tăng macro-F1 trung bình ba seed của M5 là +0,0038 (`cv3_row`) và −0,0093 (`gcv3_product`), cả hai dưới ngưỡng 0,01. Nếu tính trên dự đoán trung bình hai hoặc ba seed, mức tăng trên `gcv3_product` là +0,0030 và −0,0086, cũng dưới 0,01. F1 SPAM-2 trên `gcv3_product` giảm 0,0331, vượt giới hạn 0,03 của điều kiện thứ hai. Vì M5 đã trượt điều kiện CV, D-112 ghi cấu hình runtime dùng M4 với tối đa hai encoder cùng ReviewInsight. [Phép đo CPU của N15](../reproducibility/metrics/insight_runtime_cpu_d113_20261208.json) dùng checkpoint fold 0 trước calibration và I2 seed 42. Huy và Minh đối chiếu yêu cầu đo của N10 và ghi quyết định N10 vào `decisions.md` |
| N18 | Huy | **Hoàn thành local 07/12 (D-111).** Huy xác nhận đã kiểm tay đủ 200 cặp gốc và biến đổi trước khi chốt đáp án. Huy đồng ý chung với 199 đề xuất `no` trong chat và chọn riêng `no` cho mục AI đánh dấu xem kỹ. Cả bốn phép đạt 50/50 mục Train và cấu hình `frozen`. Mẫu được tạo ngày 05/12 trong `artifacts/n18/`, loại VietTrust-Eval và VietTrust-Anchor. Mẫu lặp ký tự chỉ có `NO-SPAM`. Toàn bộ mẫu không có `SPAM-1`. Huy giữ cả 25 mục teencode theo D-109. [Bằng chứng tổng hợp](../reproducibility/metrics/robustness_spot_check.json) |
| Trọng số N05 và N07 | Huy | Giữ ba mô hình fold seed 42 `gcv3_product` của M4 (`artifacts/n05/jobs/`) và M5 (`artifacts/n07/jobs/`) tới hết sự kiện Test (ML_SPEC §17.2, §17.7). Huy là người gán nhãn A05: không mở tệp dự đoán theo dòng trong `artifacts/n05/`, `artifacts/n07/` và `artifacts/n17/` trước khi A05 và A06 xong |
| G2a: B09, B10, B12, N13, N14, N15, N19, N20, rồi A05 | Minh; B12, N20, A05 làm chung | A04 đã kiểm hash. N13 có đủ 11 lượt. N14 đã chấm UIT Dev theo D-113. N15 chọn I2. B12 đã sửa kiểm đầu vào. Bản sửa phép chấm dịch vụ B12 và cảnh báo B10 ở local, chờ CI và Huy rà trên PR #155. N19 giữ `display_only` và đã qua checker với ngoại lệ D-114 duyệt bởi Huy và Minh. N20 chờ nghiệm thu chung. Xem [hồ sơ local](../reproducibility/g2a/README.md) và [hồ sơ freeze](../reproducibility/freeze.md). A05 bắt đầu sau tag |
| B06 | Huy + Minh | **Đã nộp (D-105).** Data report `02-data-report.pdf` nộp Moodle 15/11/2026 16:54, đúng hạn; chưa chấm điểm |
| N12 | Huy + Minh | Huy xác nhận môn học còn yêu cầu nộp báo cáo tiến độ 2 riêng hay đã gộp vào lần nộp cuối kỳ (D-106) |
| Các việc sau G2a | Theo ROADMAP | Thực hiện theo thứ tự gate ở [checklist nộp bài](submission_checklist.md); nộp trước 12/12/2026 21:30 |

G2a, G2, G3, G4 và G5 chưa đóng. D-84–D-86 và D-101 không đọc nhãn ViSpamReviews
Dev/Test hoặc UIT Test. D-85 dùng đầu vào tổng hợp; D-86 dùng ViSpamReviews Train và UIT
Train/Dev cho N02 theo hợp đồng; D-101 chỉ dùng ViSpamReviews Train. Chưa có calibration, Test hoặc bundle phát hành.

## 4. Tài liệu thao tác và lịch sử

- [Week 7 của Huy: D07 và N03](WEEK7_HUY_VI.md); [kết quả N03](../reproducibility/metrics/backbone_screen.json).
- [Chạy checker C_none trên máy cá nhân](MINH_C_NONE_HANDOFF_VI.md#2-minh-kiểm-local-trước).
- [Tiền xử lý và cache](PREPROCESSING_VI.md); [Kaggle](KAGGLE_SETUP_VI.md); [GPU local (CUDA chung)](LOCAL_GPU_VI.md).
- [Label Studio](annotation/CHAY_LABEL_STUDIO_VI.md), [export/import](annotation/CONG_CU_GAN_NHAN.md), [quy tắc gán nhãn](annotation/HUONG_DAN_GAN_NHAN.md).
- [Checklist nộp bài](submission_checklist.md), [phân công](ROADMAP.md), [thứ tự việc theo người](IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần), [quy trình cộng tác](../CONTRIBUTING.md#2-nhánh-và-commit).
- [Chỉ mục bằng chứng](../reproducibility/README.md) và [sổ quyết định](../reproducibility/decisions.md).

Snapshot cũ, báo cáo có ngày, đề cương đã phát hành và quyết định cũ mô tả đúng
thời điểm của chúng. Không viết lại số kiểm, hash hoặc kết quả cũ thành bằng chứng mới.
Prompt D-81 và kế hoạch D-80 nằm trong `docs/history/`; không dùng chúng làm lệnh
cho phiên tiếp theo. Quản trị GitHub/required checks vẫn tùy chọn theo D-63.
