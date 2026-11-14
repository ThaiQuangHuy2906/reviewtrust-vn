# Week 6 — Huy và các công cụ dùng chung

Đối chiếu ngày 10/11/2026. Nhánh `feature/week-six-reviewguard` bắt đầu từ `51359d9` (D05, PR #89), nay tích hợp `main` tại `0bd2fc6` (B07/B08 của Minh, PR #90). [PR #91](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/91) ghi việc bàn giao vào `main` theo yêu cầu merge của Huy, commit và CI tương ứng. D-72 đến D-76 ghi việc Huy; D-77 ghi tích hợp, dọn file và ánh xạ mã quyết định trong snapshot cũ. Lịch và chủ sở hữu theo [IMPLEMENTATION_PLAN mục 9.2](../../docs/IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).

## Checklist đã có bằng chứng

- [x] Môi trường theo lock; nguồn, bốn fold và cache D05 đúng hash, đủ 23.181 dòng.
- [x] B01: calibration, bootstrap theo cụm, Holm, Wilson và evidence hit có test tổng hợp.
- [x] D06: tám hình Train đã kiểm trực quan; notebook sạch output, không lưu review hoặc nhãn từng dòng.
- [x] B02/B03: study hoàn chỉnh có 112 lượt fit fold. M2w `C=0.5` tốt nhất trên `cv5_row`; M1c dùng `C=2` của M1. Có bảng pooled/per-fold và OOF riêng tư.
- [x] M1: fit toàn Train, xuất JSON/.npy riêng tư, hash và xác suất loader khớp pipeline gốc; chưa hiệu chỉnh và chưa qua Test.
- [x] N01/N02: code, test CPU, notebook, wheel và hai archive đã chuẩn bị. N01 có bằng chứng một fold M4/PhoBERT trên Kaggle CUDA; N02 có đủ năm epoch timing và quyết định ngân sách D-75, giữ Target 97 fit.
- [x] A03/A04: công cụ agreement và bundle SV1 đã chuẩn bị (calib 50; dev aspect 84, match 168, type 10).
- [x] A03 hoàn tất: đủ 50 câu SV1 và điểm hai người; Huy xác nhận đã thảo luận khác biệt. SV1 0,883721; SV2 0,827815 với nhãn UIT, đều đạt 0,7. [Báo cáo agreement](../agreement.md) chỉ chứa số tổng hợp.
- [x] Hồ sơ N02: đã nhận ZIP metadata 17.419 byte, đủ 12 JSON và kiểm registry/config/hash/runtime source. ZIP checkpoint/cache timing là tùy chọn.
- [x] A04 chung hoàn tất ngày 14/11: Huy xác nhận hai người thống nhất dùng SV1; [bộ adjudicated](../agreement/dev_adjudication_20261114.json) đã kiểm đủ 84/168/10 mục. Giữ hai bộ độc lập và agreement trước thống nhất.
- [x] A04 SV1 của Huy: nhập Excel vào ba project hiện có, xuất lại và kiểm đủ 84/168/10 JSONL. Giữ nguyên 310 span khớp văn bản gốc. D-76 và `validation.json` mục `a04_excel_import` ghi nguồn, hash và giới hạn.
- [x] B07/B08 của Minh: đã merge qua PR #90, có IB/I0/I1 trên UIT Dev và kiểm CI.
- [x] B06: bản nháp báo cáo có số CV và ReviewInsight thật; chưa có xác nhận đã nộp.
- [x] Rà Markdown, đồng bộ trạng thái, kiểm code/docs và kiểm diff trước bàn giao.

## Việc còn chờ

- [x] B11 đã có URL công khai trên Azure theo D-93, smoke HTTP/model thật qua; startup và giới hạn theo hồ sơ thử. B04 đã merge PR #94; B05 có xác nhận QA local, Goal 4 đã merge qua PR #95. B07/B08 đã có bằng chứng merge. [Hồ sơ thử](../release.md) giữ giới hạn nghiệm thu.
- [ ] Nhóm nghiệm thu G0/G1 theo hợp đồng và hoàn tất việc nộp B06. Bằng chứng kỹ thuật G0 local không tự thay xác nhận nhóm.

Các bước Huy cần làm nằm trong [hướng dẫn Week 6](../../docs/WEEK6_HUY_VI.md). [PROJECT_STATUS](../../docs/PROJECT_STATUS.md) là đầu mối trạng thái; [báo cáo tiến độ](../../docs/progress/PROGRESS_WEEK6_VI.md) là bản nháp.

Phần kỹ thuật riêng của Huy trong Week 6 đã đủ bằng chứng; A03 và lượt A04 của Huy cũng hoàn tất. Cập nhật 14/11: A04 chung đã đủ SV2, agreement và bộ adjudicated theo xác nhận của nhóm; B06 chưa có xác nhận đã nộp. D07 được phép sang Week 7; G0/G1 và phần Minh giữ chủ sở hữu, không suy ra hoàn tất từ kết quả của Huy. `synchronization_delivery` trong [validation.json](validation.json) ghi trạng thái commit/push/CI của lần bàn giao Week 6; PROJECT_STATUS giữ trạng thái hiện hành.

## N01 — bằng chứng Kaggle do Huy xuất

Ngày 07/11/2026, đã đọc bản `jupyter.ipynb` Huy tải từ Kaggle. File có 13 cell, không có output loại `error`. Cell chạy kết thúc lúc 19:00:47 giờ Việt Nam. Cell lưu kết quả chạy lúc 19:06:56 và ghi đường dẫn `/kaggle/working/viettrust-week6-smoke.zip`.

SHA-256 của snapshot N01 khi nhận: `0fbb3b09f2527b0f6023d9b62e6ce0e43f4537a42c1650ffe923efc2288cce9a`. Bảng dưới giữ kết quả của snapshot đó. Bản xuất N02 hiện có là `viettrust-week6-huy.ipynb`; `jupyter.ipynb` không còn trong workspace. Các hash snapshot cũ vẫn là bằng chứng tại thời điểm nhận.

| Mục | Kết quả trong notebook |
|---|---|
| Run ID | `smoke.M4.phobert.cv3_row.fold0.seed42` |
| Thiết bị | CUDA, Tesla T4; PyTorch 2.11.0+cu130 |
| Phân chia Train | Fit 8.569; stop 953; score 4.762; tổng 14.284 |
| Huấn luyện | Chạy bốn epoch; chọn epoch 2 theo stop NLL 0,3044020500 |
| Macro-F1 / accuracy phần score | 0,7376925380 / 0,8958420832 |
| Thời gian job được runner ghi | 355,444561215 giây; không thay bảng timing N02 |
| Held-out / chọn mô hình | `held_out_evaluated=false`; `selection_performed=false` |

Đã đạt điều kiện chạy thử một fold của N01. Chưa nhận ZIP checkpoint, dự đoán và registry để kiểm byte độc lập. Notebook xuất là bằng chứng Huy cung cấp; không phải lần chạy do trợ lý thực thi, CI hoặc merge. N02 hoàn tất theo phần D-75 bên dưới; G1 còn chờ nghiệm thu nhóm và phần việc Minh.

Kaggle đã giải nén ba ZIP nguồn thành thư mục. Huy khôi phục byte ZIP từ đúng commit tác giả `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4` vào `/kaggle/working/viettrust-data-runtime`; giữ cache, manifest và dữ liệu UIT đã upload. Output `DATA_HASH_OK` xác nhận kiểm hash đã qua trước khi chạy. Không đóng gói lại CSV hoặc bỏ bước kiểm hash.

Báo cáo nạp encoder chỉ ghi các khóa thừa `lm_head.*` và `roberta.embeddings.position_ids`. Cảnh báo không có HF token cũng không chặn lần chạy này. Không dùng kết quả smoke để chọn backbone hoặc thay số N02.

## D-74 — sửa N02 và notebook

Bản timing Huy gửi có SHA-256 `9d4a9365b82e889be2e0735433ed408d44350a3a2bcf141fa2f143f492c35f47`. Lần này đã qua cài đặt, CUDA và hash dữ liệu nhưng dừng ở `XLMRobertaTokenizer.build_inputs_with_special_tokens`. Không có summary N02 hoàn chỉnh. Output smoke cũ ở cell lưu không đại diện cho lần timing bị dừng.

Hai regression đã tái hiện cùng `AttributeError` trước sửa. Adapter mới gọi tokenizer công khai để thêm token đặc biệt và kiểm content ID giữ nguyên. Kiểm PhoBERT, ViSoBERT và BamiBERT thật ở revision đã ghim đều đạt. Cả năm nhánh N02 chạy hết với tokenizer thật, encoder một tầng và dữ liệu giả trên CPU. Các kiểm này không cung cấp thời gian GPU hoặc bằng chứng chọn mô hình.

Tại thời điểm D-74, đã sửa trực tiếp hai notebook: `jupyter.ipynb` mặc định timing; notebook mẫu mặc định smoke. Run All cài wheel cùng phiên bản, xóa import VietTrust cũ, kiểm tokenizer và khôi phục ZIP đúng hash. Chỉ xuất kết quả khi run hoàn tất; một lần fit lỗi không được xuất lại summary cũ. Mỗi wheel có output riêng theo `BUNDLE_ID`, giữ nguyên kết quả của bản code trước.

Wheel và code archive đã build lại. [kaggle_package.json](kaggle_package.json) ghi hash mới và hash code/wheel trước sửa. Gói dữ liệu không đổi. Wheel mới nhập đủ 57 module trong tiến trình cô lập và kiểm được ba tokenizer thật. Thiếu CUDA vẫn dừng trước khi đọc dữ liệu. Tại thời điểm sửa D-74 chưa có lần chạy CUDA mới; bằng chứng Huy gửi sau đó nằm ở phần D-75 bên dưới.

## N02 — timing CUDA và ngân sách D-75

Ngày 07/11/2026, Huy cung cấp `viettrust-week6-huy.ipynb`, SHA-256 `6249318b456660b1d563cec7fd4dc73fd623816e6a4bc8f97cbdfe0a606d9d09`. Giữ nguyên toàn bộ file và output. Tám code cell chạy liên tiếp, không có output loại `error`; đã qua `TOKENIZERS_OK`, `CUDA_OK` và `DATA_HASH_OK`. Bundle `ebab17ca090e` khớp tiền tố hash wheel sửa D-74.

| Nhánh | Giây / epoch đo thật | Phần fit / stop |
|---|---:|---:|
| M4 / PhoBERT | 77,989343497 | 8.569 / 953 |
| M4 / ViSoBERT | 80,998589481 | 8.569 / 953 |
| M4 / BamiBERT | 74,309004320 | 8.569 / 953 |
| M5 / PhoBERT | 75,563126398 | 8.569 / 953 |
| I2 / PhoBERT | 64,916924297 | 7.785 / 1.112 |

Mỗi số đo gồm một epoch train và đánh giá stop, trên CUDA/Tesla T4, batch hiệu dụng 16, seed 42. Phần score có 0 dòng; `held_out_evaluated` và `selection_performed` đều false. M5/I2 dùng PhoBERT tạm để timing, chưa chọn `B*` hoặc backbone I2. Cache mô tả M5 đo riêng 1.093,827089784 giây, 1.637 mô tả và 3.402 cửa sổ; không cộng thời gian cache vào giây/epoch.

Huy báo quota thứ nhất dùng 01:28/30 giờ, còn 28 giờ 32 phút; hạn mức thứ hai còn khoảng 20 giờ, tổng khoảng 48,533 giờ. [D-75](../decisions.md#d-75--n02-measured-cuda-timing-and-target-budget) ghi đủ bảng 97 fit, giả định 10 epoch/fit, hệ số 1,7 cho refit toàn Train và giới hạn ngoại suy. Dự toán train là 21,821 giờ; dự phòng tạo cache cho cả 33 fit M5 là 10,027 giờ. Thêm 25% chi phí phụ thành **39,809 giờ**. Giữ Target, chưa cắt thí nghiệm. Đây là dự toán theo số đo và quota Huy báo; contingent/Extension cần tính riêng khi phát sinh. N02 hoàn tất; G0/G1 và N03 giữ gate của kế hoạch.

Notebook đã in đường dẫn `/kaggle/working/viettrust-week6-timing-ebab17ca090e.zip`. ZIP đầy đủ này là tùy chọn vì chứa checkpoint một epoch và cache mô tả tạm của N02. Đã nhận `artifacts/week6/kaggle/viettrust-week6-timing-records-ebab17ca090e.zip`, 17.419 byte, SHA-256 `acce09ba2d69b7f58a87d18f3edb418717aa85bfae40664d4820358927fe2f79`. Đủ 12 JSON gốc theo ML_SPEC §15: `summary.json`, `runs.json` và `config.json`/`result.json` của năm job. Đã kiểm CRC, đối chiếu các bản ghi với nhau, hash nguồn/fold/config và runtime source; ZIP nằm ngoài Git, không giải nén hoặc tạo bản sao.

Số đo trong ZIP khác snapshot notebook phía trên: M4/PhoBERT 79,249; M4/ViSoBERT 81,310; M4/BamiBERT 74,460; M5/PhoBERT 75,017; I2/PhoBERT 64,921 giây/epoch, cache 1.058,523 giây. Giữ nguyên hai nguồn, không ghi đè hoặc coi chúng bằng byte. Tính lại cùng kịch bản ngân sách với ZIP là 39,424 giờ; giữ dự toán D-75 ban đầu 39,809 giờ và quyết định không cắt Target. Git commit không được ghi trên Kaggle; giữ giá trị chưa biết, dùng hash code đã xác minh để mô tả nguồn. Không đổi yêu cầu artifact cho thí nghiệm, calibration hoặc release sau này.

## Bằng chứng công khai và artifact riêng tư

| Tệp | Nội dung |
|---|---|
| `cache_validation.json`, `g0_evidence.json` | Hash, counts, manifest và điều kiện kỹ thuật trước CV |
| `eda_summary.json`, `figure_validation.json` | Số Train, bộ lọc hiển thị và hash tám hình mới |
| `../metrics/classical_cv.json`, `../runs.json` | Study hoàn chỉnh và bản ghi từng fold; các run cũ bị dừng vẫn được giữ theo identity |
| `m1_handoff.json` | Hash array/vocabulary, thời gian fit và sai số kiểm loader; không chứa vocabulary |
| `kaggle_package.json`, `artifact_audit.json` | Hash gói/wheel dùng cho bằng chứng N01/N02 ngày 07/11, import cô lập và kiểm trạng thái tại thời điểm đó |
| `validation.json`, `DOC_REVIEW.md` | Kiểm cuối và phạm vi rà tài liệu |
| `../agreement/calib.json`, `../agreement.md` | Kết quả hiệu chỉnh 50 câu của cả hai người; F1 với nhãn UIT, κ và supports; không phải nhãn từng dòng |

OOF ở `artifacts/week6/classical/predictions/`; M1 ở `models/baseline_m1_week6/`; archive Kaggle ở `artifacts/week6/kaggle/`; task và nhãn ở `data/annotations/`. Tất cả các đường này bị Git bỏ qua. Không đưa review, nhãn, dự đoán, vocabulary hoặc checkpoint vào commit.

Study cũ đã dừng sau ba job, tương ứng 15 fold records; không dùng các số đó cho bảng chọn cuối. Study mới có identity riêng và kiểm hash khi chạy tiếp. JVM có thể in diagnostic Windows khi pytest khởi tạo; suite vẫn kết thúc exit 0. Ba test tokenizer bỏ qua vì chưa có tài nguyên tokenizer local; việc này được ghi trong validation.

## Giới hạn

Không đọc nhãn ViSpamReviews Dev/Test hoặc UIT Test, không chọn backbone trước G1 và không tạo nhãn thay người. G0/G1 nhóm, GPU, CI, merge, triển khai và đã nộp là các trạng thái riêng. D-77 ánh xạ mã quyết định cũ trong JSON/notebook sang D-72–D-76; mã của Minh D-67–D-71 giữ nguyên. Gói Kaggle cũ được giữ để tái lập bằng chứng; trước lượt chạy mới phải build từ nguồn hiện hành theo hướng dẫn, không coi wheel ngày 07/11 là bản build của nhánh đã tích hợp.
