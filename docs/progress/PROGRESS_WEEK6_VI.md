# Báo cáo tiến độ 1 — bản nháp Week 6

**Bổ sung ứng dụng 14/11/2026:** PR #94 đã merge tại `92c13fe`, kiểm PR xanh. API local chuyển sang M1 C_none theo D-90 và [hồ sơ B04](../../reproducibility/b04/README.md). Đây là lựa chọn tích hợp thử nghiệm; các bảng baseline lịch sử bên dưới không đổi. C_none chưa calibration hoặc đánh giá Test; không thay M2w là classical comparator đã chọn.

> Báo cáo có ngày giữ kết quả tại thời điểm lập. [Trạng thái hiện hành](../PROJECT_STATUS.md) ghi các bước hoàn tất sau đó.

Ngày lập: 07/11/2026; đồng bộ 10/11/2026. VietTrust 4.2.0. Thành viên: Thái Quang Huy và Nguyễn Văn Minh.

**Trạng thái: hồ sơ nội bộ, không nộp riêng.** Mốc tiến độ 1 của môn học đã nộp bằng Data report ngày 15/11/2026 (D-105). Mẫu nội dung theo [DELIVERABLES §3](../DELIVERABLES.md#3-báo-cáo-tiến-độ). Đã có bằng chứng N01/N02 Kaggle, ngân sách D-75, kết quả ReviewInsight của Minh và A04 hoàn tất với hai lượt độc lập, agreement dev và bộ adjudicated (cập nhật 14/11, D-95). PR #95 đã bổ sung URL Azure và hồ sơ smoke; nghiệm thu nhóm còn chờ.

## 1. Dữ liệu và phương pháp

Đã kiểm hash nguồn và bốn manifest đã đóng băng. CV dùng đủ 14.284 dòng ViSpamReviews Train, đúng thứ tự gốc. Mỗi fold fit vocabulary, IDF, category encoder và classifier trên phần fit. Group CV dùng nhóm sản phẩm D-23. Không dùng nhãn ViSpamReviews Dev/Test hoặc UIT Test để chọn mô hình.

D06 đã tạo tám hình tổng hợp từ Train của hai corpus. N-gram hiển thị dùng bộ lọc riêng để ẩn Eval/Anchor; bộ lọc này không thay dân số benchmark. Xem [class distribution](../figures/train_class_distribution.png), [length by class](../figures/train_lengths_by_class.png) và [UIT aspect/polarity](../figures/uit_train_aspect_polarity.png). Các hình còn lại và hash ở [hồ sơ EDA](../../reproducibility/week6/figure_validation.json).

## 2. ReviewGuard cổ điển — kết quả Train CV

Thống kê chọn là macro-F1 bốn lớp trên pooled OOF. C được chọn trên `cv5_row`, rồi giữ nguyên cho group CV. Dưới đây không phải kết quả Test.

| Mô hình | C đã chọn | cv5_row | gcv5_product |
|---|---:|---:|---:|
| M0 | — | 0.211912 | 0.211912 |
| M1 | 2 | 0.673294 | 0.675584 |
| M1w | 2 | 0.694379 | 0.694367 |
| M2 | 2 | 0.688095 | 0.681237 |
| M2w | 0.5 | 0.723293 | 0.721788 |
| M3 | — | 0.515215 | 0.504012 |

M2w (`C=0.5`) đứng đầu nhóm cổ điển theo `cv5_row`. B03 chạy lại M2w và M1c trên hai manifest ba fold. M1c dùng `C=2` đã chọn cho M1.

| Mô hình | cv3_row | gcv3_product |
|---|---:|---:|
| M2w | 0.715778 | 0.712684 |
| M1c | 0.684153 | 0.689933 |

Study hoàn chỉnh có 112 lượt fit fold. Số từng lớp, từng fold, thời gian và cấu hình nằm trong [classical_cv.json](../../reproducibility/metrics/classical_cv.json); bản ghi run nằm trong [runs.json](../../reproducibility/runs.json). OOF từng dòng giữ riêng tư. Một lượt cũ bị dừng khi sửa khả năng chạy tiếp; ba job đã hoàn tất trước đó vẫn được giữ với identity cũ, không dùng để chọn kết quả trong bảng này.

M1 đã fit lại toàn Train với `C=2` và xuất JSON/.npy riêng tư cho Minh tích hợp. Loader kiểm khớp xác suất; không báo điểm fit lại trên Train. Mô hình chưa hiệu chỉnh, chưa qua Test và chưa là bundle phát hành.

### 2.1 Độ biến thiên giữa fold và F1 từng lớp

Mean ± sample SD dưới đây tính trên năm fold; không thay thống kê pooled OOF dùng để chọn C.

| Mô hình | cv5_row mean ± SD | gcv5_product mean ± SD |
|---|---:|---:|
| M0 | 0.211912 ± 0.000030 | 0.211912 ± 0.000091 |
| M1 | 0.673034 ± 0.009649 | 0.674189 ± 0.013189 |
| M1w | 0.694256 ± 0.010153 | 0.694206 ± 0.017792 |
| M2 | 0.687769 ± 0.009958 | 0.680227 ± 0.019093 |
| M2w | 0.723505 ± 0.013859 | 0.721343 ± 0.017533 |
| M3 | 0.514694 ± 0.015115 | 0.504141 ± 0.029294 |

| Mô hình / manifest | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 |
|---|---:|---:|---:|---:|
| M0 / cv5_row | 0.847646 | 0.000000 | 0.000000 | 0.000000 |
| M0 / gcv5_product | 0.847646 | 0.000000 | 0.000000 | 0.000000 |
| M1 / cv5_row | 0.921905 | 0.506410 | 0.461634 | 0.803227 |
| M1 / gcv5_product | 0.921281 | 0.532051 | 0.446941 | 0.802062 |
| M1w / cv5_row | 0.891209 | 0.537118 | 0.556112 | 0.793077 |
| M1w / gcv5_product | 0.892286 | 0.540179 | 0.552223 | 0.792779 |
| M2 / cv5_row | 0.919768 | 0.524390 | 0.504083 | 0.804137 |
| M2 / gcv5_product | 0.919137 | 0.510903 | 0.493348 | 0.801560 |
| M2w / cv5_row | 0.920471 | 0.588235 | 0.568352 | 0.816114 |
| M2w / gcv5_product | 0.920662 | 0.588542 | 0.558227 | 0.819720 |
| M3 / cv5_row | 0.903597 | 0.387960 | 0.003534 | 0.765770 |
| M3 / gcv5_product | 0.902772 | 0.350993 | 0.003556 | 0.758727 |
| M2w / cv3_row | 0.919602 | 0.577428 | 0.550573 | 0.815510 |
| M1c / cv3_row | 0.921379 | 0.555205 | 0.455458 | 0.804572 |
| M2w / gcv3_product | 0.918995 | 0.566929 | 0.555981 | 0.808830 |
| M1c / gcv3_product | 0.921559 | 0.569659 | 0.466625 | 0.801889 |

Đã ghi nhận điều khoản dữ liệu theo D10 và kiểm lại sự tồn tại của các hồ sơ facts. Chồng lấn sản phẩm và UIT-ViSFD là các số tổng hợp đã đăng ký trong DATA_FACTS/INSIGHT_DATA_FACTS; không đưa UIT-ViSFD vào huấn luyện. Bảng đầy đủ và hash nguồn dùng [hồ sơ G0](../../reproducibility/week6/g0_evidence.json).

### 2.2 ReviewInsight — kết quả UIT Dev của Minh

B07/B08 đã merge qua [PR #90](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/90) ngày 09/11/2026 tại `0bd2fc6`; hai check `test` và `validate` thành công. Mô hình và lexicon chỉ học từ UIT Train; Dev dùng chọn cấu hình theo ML_SPEC §16. Đây không phải điểm Test.

| Mô hình | Pair micro-F1 trên UIT Dev |
|---|---:|
| IB | 0.242120 |
| I0 | 0.601036 |
| I1 (`C=2`, `τ=0.3`) | 0.711554 |

Lexicon có 557 mục được giữ sau 1.136 quyết định rà. Resource, hash, bảng chín cấu hình I1 và các metric nằm trong [hồ sơ Goal 1](../../reproducibility/insight/README.md) và [insight_dev.json](../../reproducibility/metrics/insight_dev.json). I1 chưa lưu estimator phục vụ; N14, chọn runtime và Test vẫn theo việc riêng. D-77 giữ nguyên cả hai giao diện TF-IDF khi tích hợp với ReviewGuard; không thay các kết quả đã lưu.

## 3. Code neural, đánh giá và gán nhãn

B01 đã có calibration, bootstrap theo cụm, Holm, Wilson và evidence hit với test dữ liệu giả. N01 có ba backbone ghim revision, M4/M5/I2, loss và checkpoint/resume. Notebook Huy xuất ghi M4/PhoBERT chạy xong trên CUDA/Tesla T4: `cv3_row` fold 0, seed 42, bốn epoch, chọn epoch 2 theo stop NLL. Macro-F1 trên phần score của fold là 0,737693. Không đánh giá held-out hoặc chọn backbone. [Hồ sơ Week 6](../../reproducibility/week6/README.md#n02--timing-cuda-và-ngân-sách-d-75) ghi đủ năm số đo N02: M4/PhoBERT 77,989; M4/ViSoBERT 80,999; M4/BamiBERT 74,309; M5/PhoBERT 75,563; I2/PhoBERT 64,917 giây mỗi epoch. Cache mô tả M5 mất riêng 1.093,827 giây. D-75 giữ Target 97 fit với kịch bản dự toán 39,809 giờ so với khoảng 48,533 giờ còn lại do Huy báo; đây không phải tổng giờ đã chạy.

A03 đã kiểm và nhập đủ 50 câu SV1, rồi tính điểm với SV2 trên đúng mẫu UIT-ViSD4SA Train, seed 2026, hướng dẫn 3.3.0. F1 dưới đây tính tập cặp `ASPECT#POLARITY` ở mức câu, so với nhãn UIT gốc.

| Người gán | Pair micro-F1 với nhãn UIT | Số cặp đã gán |
|---|---:|---:|
| Huy — SV1 | 0.883721 | 158 |
| Minh — SV2 | 0.827815 | 159 |

Cả hai đạt ngưỡng 0,7; không cần vòng hiệu chỉnh thứ hai. Polarity-set exact match giữa hai người đạt 129/142 (0,908451) trên các khía cạnh cả hai cùng nhận diện. Có κ được báo cáo cho cả 10 khía cạnh và 21/30 cặp. Quy tắc báo cáo yêu cầu mỗi người có cả mẫu dương và mẫu âm nên loại 9 cặp. Trong 9 cặp này, 6 cặp không xác định theo công thức, 3 cặp có κ = 0 nhưng không được báo cáo theo quy tắc ([D-99](../../reproducibility/decisions.md#d-99--correct-kappa-reporting-language-and-summarize-annotation-agreement)). Chi tiết và supports nằm trong [agreement/calib.json](../../reproducibility/agreement/calib.json), tóm tắt ở [agreement.md](../../reproducibility/agreement.md). Đây là mốc tham chiếu người gán cho RQ4, không phải cận trên F1 mô hình. Huy xác nhận hai người đã thảo luận khác biệt; A03 hoàn tất và giữ nguyên nhãn gốc.

Ngày 10/11/2026, lượt A04 của Huy đã nhập từ Excel vào Label Studio và kiểm đủ 84 aspect, 168 match, 10 type; giữ nguyên 310 span khớp văn bản gốc. Cập nhật 14/11: đã có SV2 và agreement; Huy xác nhận hai người thống nhất dùng SV1, bộ adjudicated đã lưu và kiểm đủ (D-95). [D-76](../../reproducibility/decisions.md#d-76--import-huys-independently-annotated-a04-workbook) ghi nguồn và giới hạn kiểm kỹ thuật. Hồ sơ N02 gốc đã nhận trong ZIP metadata 17.419 byte, kiểm đủ 12 JSON và tính nhất quán. Số đo ZIP khác snapshot notebook ban đầu; [D-75](../../reproducibility/decisions.md#d-75--n02-measured-cuda-timing-and-target-budget) giữ hai nguồn và dự toán ban đầu. Thực hiện phần còn lại theo [hướng dẫn Week 6](../WEEK6_HUY_VI.md).

## 4. Phần đang chờ và rủi ro

| Việc | Chủ sở hữu | Bằng chứng còn thiếu |
|---|---|---|
| B04 | Minh | Đã qua kiểm local và smoke Java; PR #94 đã merge ngày 14/11, các kiểm PR xanh. Web/deployment đã có bằng chứng trong PR #95 |
| B05/B11 | Minh | B05 đã có xác nhận QA local; URL Azure chạy M1 qua smoke HTTP/model thật theo D-93; xem PROJECT_STATUS cho bằng chứng |
| G0/G1 | Nhóm | Xác nhận nghiệm thu theo PROJECT_SPEC §10; không suy ra từ kiểm local |
| B06 | Nhóm | Bổ sung phần còn thiếu và xác nhận đã nộp |

Máy local chỉ có CPU. Notebook Huy xuất đã ghi smoke GPU và đủ năm số đo N02; D-75 đã ghi quyết định ngân sách. Chưa chọn backbone hoặc loss theo kết quả neural. Không có số Test, latency phục vụ hoặc URL triển khai được xác nhận. Giữ những mục này pending; không điền ước lượng thành kết quả đo.

## 5. Kiểm chứng và bước tiếp theo

Hồ sơ kiểm cuối nằm trong [validation.json](../../reproducibility/week6/validation.json), mục `synchronization_delivery`. D05 đã merge qua PR #89; B07/B08 đã merge qua PR #90. Bàn giao nhánh Huy không tự đóng các gate nhóm hoặc xác nhận nộp báo cáo. Nhóm cần hoàn tất các hàng còn chờ và kiểm điều kiện G1. D07 có thể sang tuần 7; N03 chỉ bắt đầu sau G1.
