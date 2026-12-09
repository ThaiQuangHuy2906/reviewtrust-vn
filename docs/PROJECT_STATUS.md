# Trạng thái triển khai VietTrust

**Hợp đồng:** 4.2.0 · **Đối chiếu:** 09/12/2026 · **Bàn giao Git:** mục 2.

Ngày 21/11, Huy báo nhóm đã nghiệm thu G1. N03 đã chạy đủ 39 fit trên laptop và
chọn **B\* = PhoBERT-base, learning rate 2e-5, `SD_L0` = 0,011028** (D-101).
N04 giữ L0 (D-103); Minh xác nhận G0/G1 ngày 21/11. G2a giữ đủ phạm vi (D-104).
**Hạn nộp cuối kỳ trên Moodle: 12/12/2026 23:30** (mục tiêu hoàn tất nội bộ: **21:30**; D-106, D-117), gồm báo cáo mô hình `02-model-report.pdf` (`docs/course/ml-model.pdf`) và đủ năm sản phẩm cuối kỳ. Dự án không còn hạn theo tuần (D-106);
việc còn lại theo thứ tự gate ở [checklist nộp bài](submission_checklist.md).
Từ 21/11 tới 05/12 repo không ghi thêm kết quả mới. Ngày 05/12, Huy chạy xong N05 (M4 trên `gcv3_product`), N06 (cache mô tả), N07/N08 (M5, đối chứng mô tả xáo và bootstrap RQ1) và N17 (OOF cho VietTrust-Eval và VietTrust-Anchor). Ngày 07/12, Huy xác nhận đã kiểm tay 200 mục N18; cấu hình đã `frozen` (D-111) và merge qua PR #153 (`08df315`, đóng `#122`). Ngày 08/12, D-112 chốt tệp `requirements-cuda.lock` (`torch==2.15.0+cu132`) dùng chung cho GPU local của Huy (RTX 3070) và Minh (RTX 4060, đã xác minh trong N13), đồng thời giữ CPU cho CI và web Azure 2 vCPU/4 GiB (D-93); [PR #155](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/155) tích hợp phần G2a của Minh vào `main` tại `db9b433` với CI xanh; và [PR #156](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/156) (`133a5d4`, 4/4 CI xanh, đóng `#126` và `#127`) hoàn tất hai đầu việc Mở rộng của G2 là N09 (`R1`) và N16 (probe độ nhạy ngữ cảnh M5 cùng ba đối chứng M5 còn lại, D-115). Ngày 09/12, nhóm chốt **G2a (N20)** qua [PR #157](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/157) (`9464533`) và annotated tag `insight-freeze` (`8391b836`), đóng `#113–#120` và mở khóa **A05**; tiếp theo [PR #158](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/158) (`eed9cf3`, CI xanh trên `main`) khắc phục triệt để test gate sau freeze và `scripts/validate_docs.py`. Cùng ngày 09/12, nhóm chốt **N10** (D-116: dùng **M4 + I2**, không promote M5), giải quyết **N12** (D-117: không có báo cáo tiến độ 2 riêng trước G2; `02-model-report.pdf` theo `docs/course/ml-model.pdf` làm sau Test trước 12/12 23:30) và chốt **G2 (N11)** qua [PR #159](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/159) (`717cb55`, annotated tag `design-freeze`), mở khóa **A06**, **E01** và **E02**. Sau tag `design-freeze`, Huy đã hoàn tất **E01** (`#129`, huấn luyện lại toàn Train `14.284` dòng: 7 cổ điển + 8 neural, `0,64 giờ` fit, `code_dirty: false`) và **E02** (`#130`, gate **G3**: tiền tách từ không nhãn `23.855` dòng vào cache riêng `segmented_heldout_v2.parquet` và chạy Dev ViSpamReviews `1.589` dòng đúng một lần ở `fp32`, `M4 T = 1,212031`, `M5 T = 1,342032`, đều `applied = true`, `test_used = false`; D-118), đồng thời sửa lỗi đường dẫn `live/v3/viettrust_live_v3.json` trong `annotation_io.py` và xuất gói gán nhãn mù **A06** (`382` mục) cho SV1. Nhóm đã khóa A05/A06 theo D-120 và hoàn tất **sự kiện Test duy nhất (G4: E03, E04, E05, E07, E08, E09)** ngày 09/12/2026 trên `main` sạch (`70ff9b5`, `fp32`), xuất đủ `6` tệp JSON tổng hợp vào `reproducibility/metrics/`. Còn lại **E06** (phân tích lỗi từ dự đoán đã lưu) và khối **G5** (`R01–R10`, `W01–W04`). [Kết quả G4](#sự-kiện-test-duy-nhất-g4--09122026)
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
| N09 — R1 công thức tác giả | **Xong 08/12, đã merge [PR #156](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/156) (`133a5d4`, 4/4 CI xanh, đóng `#126`; D-115).** 3 seed (`42`, `13`, `2026`) ở `fp32` trên RTX 3070 Laptop, 0,83 giờ (2.970,4 giây). `vinai/phobert-base` + `clean_tokenized_comment` (`max_length=100`, cắt 1,67% Train và 1,70% Dev), `torch.optim.AdamW(lr=2e-5, weight_decay=0.01)` trên `transformers==5.5.0`, weighted Dev loss patience 3. Cả 3 seed dừng ở epoch 4 với `best_epoch = 1`; Dev macro-F1 `0,6461 ± 0,0172` (seed 42/13/2026: `0,6273 / 0,6498 / 0,6612`). Giữ 3 checkpoint `best.safetensors` kèm SHA-256 trong `artifacts/n09/` cho E03 | [Số tổng hợp](../reproducibility/metrics/r1_dev.json). Ngoại lệ Dev đã đăng ký của R1 (ML_SPEC §4.4, AGENTS quy tắc 11); không đọc Test, không ảnh hưởng quyết định thiết kế; lượt chạy thực thi trên cây làm việc trước commit (`code_dirty: true`, đối chiếu nguồn qua `identity.json`) |
| N16 — probe độ nhạy ngữ cảnh M5 và 3 đối chứng | **Xong 08/12, đã merge [PR #156](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/156) (`133a5d4`, 4/4 CI xanh, đóng `#127`; D-115).** Phần A trên 10.507 dòng gold `NO-SPAM` Train (`gcv3_product` seed 42, `fp32`, khớp logit N07 với `max_abs_diff = 1,35e-5`): thay mô tả và danh mục bằng sản phẩm ngẫu nhiên khác danh mục và khác nhóm (seed 42) chỉ làm đổi `decision_state` ở `60/10.507` (`0,571%`) dòng (`Δp_S3` trung bình `+0,000055`, `Δq` trung bình `−0,000621`, chưa áp nhiệt độ). Phần B (9 fit trên `cv3_row`, seed 42, `lr=2e-5`, `L0`): pooled macro-F1 `category_only` `0,7358`, `description_only` `0,7375`, `no_copy_signal` `0,7341` so với `M5_full` `0,7392` (các khoảng bootstrap 95% đều chứa 0, `p >= 0,196`) và `M4` `0,7484`. Tổng 1,25 giờ (4.504,8 giây) trên RTX 3070 Laptop | [Số tổng hợp](../reproducibility/metrics/context_probe.json). Chỉ dùng Train, không dùng Dev/Test, không chọn mô hình; lượt chạy thực thi trên cây làm việc trước commit (`code_dirty: true`, đối chiếu nguồn qua `identity.json`) |
| D-86 — N02 trên laptop | Đủ năm job, một epoch mỗi job; tổng 22,41 phút. N03 42 fit × 10 epoch dự toán 10,33 giờ gồm 25% dự phòng | [Số đo](../reproducibility/week7/local_timing.json), [kiểm bảo toàn](../reproducibility/week7/local_timing_validation.json), [cách đọc](LOCAL_GPU_VI.md#5-n02-trên-corpus-và-dự-toán-n03--d-86). Ngày 21/11, Huy xác nhận 11 giờ máy và N03 đã chạy trên laptop (D-101). Ngân sách toàn bộ Target trên laptop vẫn chưa lập lại |
| D-112 — CUDA local dùng chung | Chốt `requirements-cuda.lock` (`torch==2.15.0+cu132`, CUDA 13.2) trùng mọi pin còn lại của `requirements.lock`. Đã xác minh trên cả hai máy: máy Huy (RTX 3070 Laptop, driver `621.01`, N03–N09, N16–N17) và máy Minh (RTX 4060 Laptop 8 GiB, N13 đủ 11 fit I2). Giữ CPU cho CI và web Azure 2 vCPU/4 GiB (D-93) | [Hướng dẫn](LOCAL_GPU_VI.md), [quyết định](../reproducibility/decisions.md#d-112--unify-the-local-cuda-environment-on-torch-2150cu132-and-keep-cpu-serving-and-ci), [N13](../reproducibility/metrics/insight_i2_uit_dev_20261208.json), `tests/test_cuda_lock.py`. Không đổi hợp đồng ML/System, dữ liệu hoặc trạng thái gate |
| A03 | Hai người đạt ngưỡng; Huy xác nhận đã thảo luận khác biệt. Export SV2 nhận 14/11 khớp đủ 50 nhãn và agreement cũ | [Agreement](../reproducibility/agreement.md), [kiểm tệp SV2](../reproducibility/agreement/calib_sv2_receipt_20261114.json). Đây là calib, không phải A04 dev |
| G2a — B09, B10, B12, N13, N14, N15, N19, N20 | **Đã chốt 09/12 ([PR #157](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/157), `9464533`, annotated tag `insight-freeze` `8391b836`, đóng `#113–#120`).** PR #155 (`db9b433`) tích hợp đầy đủ quy tắc, dashboard thử nghiệm M1 + I0, end-to-end B12, N13 (I2 = PhoBERT `lr=5e-5`, `τ=0,5`, 11 lượt), N14 (D-113), N15 (chọn I2, `+0,1142` pair micro-F1; CPU p95 `13,60 giây`, peak RSS `2,73 GiB`) và N19 (`display_only` với ngoại lệ D-114). Đối chiếu đầy đủ 25 SHA-256 trên `main` (`133a5d4` / `9464533`) trước khi gắn tag `insight-freeze` | [Hồ sơ freeze](../reproducibility/freeze.md), [bằng chứng G2a](../reproducibility/g2a/README.md). Không sửa các tệp quy tắc/từ điển/cấu hình G2a sau tag; A05 đã mở khóa |
| A04 — hoàn tất 14/11 | Huy xác nhận hai người thống nhất dùng bộ SV1. Đã lưu riêng và kiểm đủ 84 aspect, 168 match, 10 type adjudicated | [Hồ sơ adjudication](../reproducibility/agreement/dev_adjudication_20261114.json), D-95. Giữ hai bộ độc lập và agreement trước thống nhất (κ match = 0,555351). `completed.eval_dev=true`; test và Live/Anchor còn chờ |
| E01 — huấn luyện lại toàn Train (G3, `#129`) | **Xong 09/12 (D-118).** RTX 3070 Laptop, commit `df7f9c2`, `code_dirty: false`, `2.309,07 giây` (`0,6414 giờ`): `7` mô hình cổ điển (`M0`, `M1 C=2,0`, `M1w C=2,0`, `M2 C=2,0`, `M2w C=0,5`, `M3`, `M1c C=2,0`; xuất không `pickle`, `parity_max_abs_error = 0,0`), `8` mô hình neural (`M4 × 3` ep=2, `M5 × 3` ep=2, `M4-V s42` ep=2, `M4-B s42` ep=4; `18` epoch, loss `L0`, lưu `float32` `.safetensors`), xác minh `3` checkpoint `R1` N09 khớp SHA-256 | [Bảng tổng hợp](../reproducibility/e01_e02/README.md) · [e01_refit.json](../reproducibility/metrics/e01_refit.json). Trọng số riêng tư lưu trong `artifacts/e01/`; `held_out_used = false`, không early stopping, không đụng Dev/Test |
| E02 — tiền tách từ held-out và hiệu chỉnh Dev `fp32` (G3, `#130`) | **Xong 09/12 (D-118).** Tiền tách từ không nhãn `23.855` dòng (`29.633` trường round-trip, `0` rỗng, `54 giây`) vào cache riêng `data/interim/segmented_heldout_v2.parquet` (SHA-256 `85d4f48c...`, giữ nguyên D05 và `segmenter.yaml`). Chạy Dev ViSpamReviews (`1.589` dòng, `E(x) = 1.589/1.589`) **đúng một lần** ở `fp32` (tắt autocast và TF32, commit `93ad34f`, `code_dirty: false`): **`M4` (s42)** `T = 1,212031`, `applied = true`, NLL `0,280986 → 0,270818`, Brier `0,141166 → 0,137506`, `ECE15_top` `0,041002 → 0,022507`, `ECE15_q` `0,035934 → 0,024136`, macro-F1 `0,682440`; **`M5` (s42)** `T = 1,342032`, `applied = true`, NLL `0,335243 → 0,306936`, Brier `0,162554 → 0,153672`, `ECE15_top` `0,059338 → 0,040626`, `ECE15_q` `0,054988 → 0,038815`, macro-F1 `0,668695` | [Bảng tổng hợp](../reproducibility/e01_e02/README.md) · [heldout_presegment.json](../reproducibility/metrics/heldout_presegment.json) · [calibration.json](../reproducibility/metrics/calibration.json). Logit riêng tư trong `artifacts/e02/`; `975` mô tả Dev trùng N06 có `max_abs_diff = 0,0`; `test_used = false`; khóa ghi một lần chặn lượt chạy thứ hai. Số sau hiệu chỉnh trên Dev là in-sample (ML_SPEC §8) |
| G4 — sự kiện Test duy nhất (`E03–E05`, `E07–E09`, `#131–#136`) | **Xong 09/12/2026 trên `main` (`70ff9b5`, `fp32`).** **M4 (s42)** Test macro-F1 `0,7718` (3 seed `0,7707 ± 0,0036`), sau hiệu chỉnh `ECE15_top 0,0356 → 0,0112`, `NLL 0,2845 → 0,2739`; **C1 (`M4 − M2w`)** `+0,0515` `[+0,0222; +0,0803]`, `p_holm = 0,0020` (**có ý nghĩa**); **C2 (`M5 − M4`)** `−0,0160` `[−0,0351; −0,0000]`, `p_holm = 0,0500` (không có ý nghĩa; M5 3 seed `0,7568 ± 0,0125`). **E05:** bỏ dấu giảm mạnh nhất (`M4 −0,3231`, `M4-V −0,2211`). **RQ3c:** Live v1 `0,3763`, dịch chuyển người gán `c − b = −0,1976`, dịch chuyển miền `d − c = −0,1906`. **E07 (`I2` s42):** UIT Test `0,8411`, Eval test gold `NO-SPAM` `0,6578`. **E08 (`P1` vs `P0`):** `contamination 0,1374 → 0,0459` (`−0,0915` `[−0,1502; −0,0484]`), `precision 0,8000 → 0,8421`. **E09 (stress test, `display_only`):** loại nhầm tự nhiên `1,21%`, swap recall `25,84%`, chèn `P1+R − P1` giảm `wrong_product_evidence_share −0,0704` | [Hồ sơ G4](../reproducibility/freeze.md#g4--sự-kiện-test-duy-nhất-09122026) · [test_event_manifest.json](../reproducibility/metrics/test_event_manifest.json) · [e03_guard_test.json](../reproducibility/metrics/e03_guard_test.json) · [e04_guard_stats.json](../reproducibility/metrics/e04_guard_stats.json) · [e07_insight_test.json](../reproducibility/metrics/e07_insight_test.json) · [e08_endtoend_test.json](../reproducibility/metrics/e08_endtoend_test.json) · [e09_matchgate_test.json](../reproducibility/metrics/e09_matchgate_test.json). Dự đoán theo dòng giữ riêng tư trong `artifacts/predictions/test_event/`; `E06` (phân tích lỗi) còn chờ |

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

Sau khi repo chuyển public, các lượt `ci` và `docs` đều đạt trên PR #153 (`08df315`), PR #155 (`db9b433`), PR #156 (`133a5d4`), PR #157 (`9464533`) và [PR #158](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/158) (`eed9cf3`, cả 4/4 lượt PR và 2/2 lượt `main` [ci 48128379593](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/48128379593) · [docs 48128379708](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/48128379708) đều xanh). [Lượt `ci` của PR #153](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/47768312235/job/146464405962) · [Lượt `docs` của PR #153](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/47768312172/job/146464411532). Ngày 09/12, lượt `ci` khi đẩy tag `insight-freeze` ([run 48121996425](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/actions/runs/48121996425)) báo lỗi một test (`tests/test_annotation_io.py::test_cli_refuses_locked_exports_without_reading_data`) vì test này gọi CLI thật trên repo sống với giả định chưa có tag `insight-freeze`; PR #158 (`eed9cf3`) đã sửa triệt để cơ chế kiểm gate (`git_gate` fail-closed, `require_gate` kiểm boolean chặt, test trên repo Git cô lập không phụ thuộc trạng thái tag hiện hành) cùng các lỗi bộ kiểm tài liệu `scripts/validate_docs.py`, giữ nguyên toàn bộ 25 hash đóng băng G2a.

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
| N10 | Huy + Minh | **Đã chốt 09/12 ([D-116](../reproducibility/decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5)).** M5 trượt cả hai điều kiện CV của ML_SPEC §7.4 ([rq1_cv.json](../reproducibility/metrics/rq1_cv.json)): tăng macro-F1 `+0,0038` (`cv3_row`) và `−0,0093` (`gcv3_product`), đều `< 0,01`; F1 `SPAM-2` trên `gcv3_product` giảm `−0,0331 > 0,03`. Phép đo CPU Linux 2 vCPU / 4 GiB của Minh ([insight_runtime_cpu_d113_20261208.json](../reproducibility/metrics/insight_runtime_cpu_d113_20261208.json)) đạt `p95 = 13,60 giây <= 20 giây` và peak RSS 4 encoder `2,73 GiB <= 3,6 GiB`. **Quyết định:** ReviewGuard runtime là **M4** (`B* = PhoBERT-base`, MIT, seed 42, `final_epochs = 2`) + **I2** (N15, seed 42); M5 giữ trong Test registry cho RQ1; không cần mô hình dự phòng giấy phép |
| N11 (G2) | Huy + Minh | **Đã chốt 09/12 (tag `design-freeze`).** Đầy đủ danh mục ML_SPEC §9, `final_epochs` (`M4=2`, `M5=2`, `M4-V=2`, `M4-B=4`), Test registry và bảng SHA-256 đối chiếu trên nền `eed9cf3` ghi tại [hồ sơ freeze](../reproducibility/freeze.md). Mở khóa **A06**, **E01** và **E02** |
| N18 | Huy | **Hoàn thành 07/12, đã merge PR #153 (`08df315`, CI xanh, đóng `#122`; D-111).** Huy xác nhận đã kiểm tay đủ 200 cặp gốc và biến đổi trước khi chốt đáp án. Huy đồng ý chung với 199 đề xuất `no` trong chat và chọn riêng `no` cho mục AI đánh dấu xem kỹ. Cả bốn phép đạt 50/50 mục Train và cấu hình `frozen`. Mẫu được tạo ngày 05/12 trong `artifacts/n18/`, loại VietTrust-Eval và VietTrust-Anchor. Mẫu lặp ký tự chỉ có `NO-SPAM`. Toàn bộ mẫu không có `SPAM-1`. Huy giữ cả 25 mục teencode theo D-109. [Bằng chứng tổng hợp](../reproducibility/metrics/robustness_spot_check.json) |
| Trọng số N05 và N07 | Huy | Giữ ba mô hình fold seed 42 `gcv3_product` của M4 (`artifacts/n05/jobs/`) và M5 (`artifacts/n07/jobs/`) tới hết sự kiện Test (ML_SPEC §17.2, §17.7). Huy là người gán nhãn A05: không mở tệp dự đoán theo dòng trong `artifacts/n05/`, `artifacts/n07/` và `artifacts/n17/` trước khi A05 và A06 xong |
| G2a: B09, B10, B12, N13, N14, N15, N19, N20 | Minh; B12, N20 làm chung | **Đã hoàn tất và chốt tag `insight-freeze` ngày 09/12 ([PR #157](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/157), `9464533`, đối tượng tag `8391b836`, đóng `#113–#120`).** Xem bảng hash đối chiếu tại [hồ sơ freeze](../reproducibility/freeze.md) và [bằng chứng G2a](../reproducibility/g2a/README.md) |
| A05 | Huy + Minh | **Đã khóa 936/936 mục tại máy local (D-120, `#121`).** Đã áp dụng đề xuất được duyệt cho 476 mục khác nhau. [Biên nhận](../reproducibility/agreement.md#khóa-nhãn-a05a06) |
| B06 | Huy + Minh | **Đã nộp (D-105).** Data report `02-data-report.pdf` nộp Moodle 15/11/2026 16:54, đúng hạn; chưa chấm điểm |
| N12 | Huy + Minh | **Đã chốt 09/12 ([D-117](../reproducibility/decisions.md#d-117--chốt-n12-theo-đề-docscourseml-modelpdf-và-hạn-nộp-moodle-12122026-2330)).** Không có báo cáo tiến độ 2 riêng trước G2; hạng mục Moodle `Model report` (`02-model-report.pdf` theo `docs/course/ml-model.pdf`, hạn **12/12/2026 23:30**) yêu cầu kết quả Test và Confusion Matrix nên thực hiện sau G4 trong khối W01/W04 |
| A06 | Huy + Minh | **Đã khóa 382/382 mục tại máy local (D-120, `#128`).** Đã áp dụng đề xuất được duyệt cho 94 mục khác nhau. [Biên nhận](../reproducibility/agreement.md#khóa-nhãn-a05a06) |
| E01–E02 (G3) | Huy | **Đã hoàn tất 09/12 (`#129`, `#130`, D-118).** Toàn bộ trọng số toàn Train lưu riêng tư trong `artifacts/e01/`; cache tách từ held-out ở `data/interim/segmented_heldout_v2.parquet`; logit và `M4/M5.calibration.json` ở `artifacts/e02/`. Bằng chứng công khai: [e01_e02/README.md](../reproducibility/e01_e02/README.md), [e01_refit.json](../reproducibility/metrics/e01_refit.json), [heldout_presegment.json](../reproducibility/metrics/heldout_presegment.json), [calibration.json](../reproducibility/metrics/calibration.json). Giữ nguyên toàn bộ `61/61` hash đóng băng G2a/G2 |
| E03–E05, E07–E09 (G4) | Huy + Minh | **Đã hoàn tất 09/12/2026 trên `main` (`70ff9b5`).** Đã chạy một lần duy nhất (`event_receipt_sha256` `60f5d02e...f6ee3735`), tính xong E04 và xuất đủ `6` tệp JSON tổng hợp vào `reproducibility/metrics/`. [Hồ sơ G4](../reproducibility/freeze.md#g4--sự-kiện-test-duy-nhất-09122026) |
| E06 (phân tích lỗi) và G5 (`R01–R10`, `W01–W04`) | Theo ROADMAP | **Đang mở.** Chạy E06 từ dự đoán đã lưu trong `artifacts/predictions/test_event/`; đồng thời đóng gói bundle phát hành `M4 (s42, T=1,212031) + I2 (s42)` (`R01–R10`) và soạn `02-model-report.pdf`, báo cáo cuối, slide (`W01–W04`) trước hạn Moodle **12/12/2026 23:30** (mục tiêu nội bộ **21:30**). [Quy trình đóng gói](IMPLEMENTATION_PLAN.md#64-đóng-gói-và-triển-khai-chuẩn-bị-g5) |

Sự kiện Test duy nhất **G4** (`E03–E05`, `E07–E09`) đã hoàn tất ngày 09/12/2026 trên `main` (`70ff9b5`). Còn lại phân tích lỗi **E06** và khối phát hành/báo cáo **G5** (`R01–R10`, `W01–W04`).

### Kiểm tiếp nhận SV1 A05/A06

Ngày 09/12/2026, importer chính thức xác nhận 1.318/1.318 mục SV1 khớp dữ liệu,
manifest và gói gán nhãn gốc. Kết quả gồm 302 mục khía cạnh, 30 mục loại
sản phẩm, 604 mục khớp và 382 mục spam. Bốn JSON gốc và bốn JSONL được lưu
riêng tư. Huy xác nhận tự gán từng mục trước khi xem nhãn SV2 hoặc dự đoán AI.
Kiểm tra lại hai span được đánh dấu cho thấy ký tự `%` là đơn vị của số
đứng trước. Giữ nguyên cả hai span theo bản SV1 đã nhập.

[Gói SV2](annotation/A05_A06_PREFLIGHT_VI.md#bàn-giao-nhãn-sv2) (merge qua PR #161, `cc4a10d`) khớp checksum. Đã kiểm đủ 1.318 mục với dữ liệu nguồn và bộ nhãn
SV1 đã khóa. Huy xác nhận hai người thống nhất dùng lượt SV2 có nháp AI
và được Minh rà từng mục. Nhóm ghi [D-119](../reproducibility/decisions.md#d-119--dùng-lượt-sv2-có-ai-hỗ-trợ-cho-a05a06)
trước khi tính agreement. Kết quả ghi nhận 570 mục khác nhau.
[Agreement trước khi thống nhất](../reproducibility/agreement.md#kết-quả-a05a06-trước-khi-thống-nhất)

Huy xác nhận qua chat rằng hai thành viên đã xem qua và đồng ý dùng trọn
bộ đề xuất GPT-6.2 Sol cho 570 mục. Đã khóa bốn tệp JSONL riêng tư và đối
chiếu đủ 1.318 mục. Hai bộ nhãn nguồn và số agreement được giữ nguyên.
A05 và A06 hoàn tất trên bộ nhãn riêng tư tại máy local. Hai issue `#121` và `#128` đóng theo PR tích hợp hồ sơ này vào `main`.
[Biên nhận khóa nhãn](../reproducibility/agreement.md#khóa-nhãn-a05a06)

### Chuẩn bị sự kiện Test

Ngày 09/12/2026, đã kiểm `scripts/run_test_event.py` và
`notebooks/kaggle_test_event.ipynb` trên cùng thư mục sự kiện giả.
Script lưu lượt classical, notebook lưu lượt neural, rồi script đọc
kết quả đã lưu. Lượt giả kiểm số tệp và quy trình ghi receipt.
Các test riêng kiểm bộ chuyển đổi dự đoán và cách tính metric.
`src/reviewtrust/evaluation/test_event_stats.py` và
`scripts/export_test_metrics.py` chuẩn bị phần thống kê cuối E04 (C1/C2
bootstrap cụm sản phẩm `n=2.000`, `seed=2026`, p-value hai phía,
Holm–Bonferroni, mean ± SD `ddof=1` cho M4/M5/R1, khoảng Wilson recall)
và bước xuất 6 tệp JSON tổng hợp công khai có kiểm checksum
`event_receipt.json` cùng bộ lọc chống rò rỉ; mới kiểm trên dữ liệu giả,
chưa chạm tập Test.

Preflight tại máy Huy đã kiểm hai tag freeze, các hash trong hồ sơ
freeze, bốn tệp nhãn theo D-120, trọng số ReviewGuard, nhiệt độ E02, cache
và các đầu vào N17 cần dùng. Kiểm sự hiện diện của corpus Test mà không
mở corpus. Minh cần cung cấp các checkpoint I2 đã chọn cho seed 13, 42 và
2026 để kiểm SHA-256. Đặt các tệp tại
`artifacts/i2_screen_v1/jobs/i2-phobert-2-s{seed}/checkpoints/best.safetensors`
hoặc giữ cấu trúc worktree N13 trong [runbook của Minh](G2A_MINH_VI.md).
Lượt kiểm local chưa xác minh dữ liệu hoặc môi trường GPU trên Kaggle.
[Quy trình Test](IMPLEMENTATION_PLAN.md#kiểm-tra-và-điều-phối-hai-lượt)

### Sự kiện Test duy nhất (G4 — 09/12/2026)

Ngày 09/12/2026, Minh bàn giao `VietTrust_N13_I2.zip` (`1.620.329.084` byte,
SHA-256 `f7ad0f2b...520a264`); cả ba checkpoint `best.safetensors` của I2
(`seed 42, 13, 2026`) khớp nguyên byte với hồ sơ N13 và `--preflight` trả
mã `0` trên `main` sạch (`70ff9b5`). Sau khi hai thành viên thống nhất mở
Test, sự kiện duy nhất chạy từ `2026-12-09T14:56:29+00:00` đến
`2026-12-09T15:51:05+00:00` (`classical` 1 phút 20 giây, `neural` ở `fp32`
trên RTX 3070 Laptop 43 phút 42 giây, `finalize` + `export` 9 phút 39 giây),
niêm phong `event_receipt.json` (`60f5d02e...f6ee3735`) và xuất `6` tệp JSON
tổng hợp đã kiểm chống rò rỉ sang `reproducibility/metrics/`.
[Hồ sơ SHA-256 G4](../reproducibility/freeze.md#g4--sự-kiện-test-duy-nhất-09122026)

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
