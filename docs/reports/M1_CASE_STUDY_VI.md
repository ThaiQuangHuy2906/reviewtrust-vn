# Nghiên cứu thực nghiệm M1: chữ hoa/thường, cân bằng lớp và gói `C_none` (D-78 đến D-83, D-90)

> Tài liệu này hợp nhất các hồ sơ nghiên cứu và bàn giao thực nghiệm cho mô hình cổ điển **M1** (Logistic Regression trên TF-IDF) thuộc các quyết định D-78, D-79, D-81, D-82, D-83 và D-90 (tháng 11/2026). Đây là nghiên cứu phụ trên Train cho bản thử giai đoạn G1; **không phải mô hình phát hành G5** (hệ thống phát hành chạy **M4 + I2**, xem [PROJECT_STATUS](../PROJECT_STATUS.md)).

## 1. Bối cảnh và câu hỏi

Trong quá trình kiểm thử thủ công bản M1 ban đầu (`models/baseline_m1_week6/`, `C=2`, seed 42, `lowercase=False`, chưa hiệu chỉnh), nhóm quan sát thấy đầu ra thay đổi mạnh khi đổi chữ hoa/thường trên cùng nội dung review. Chuỗi thí nghiệm D-78 → D-79 → D-81 kiểm tra hai đại lượng độc lập trên đủ 14.284 dòng ViSpamReviews Train (`1.637` nhóm sản phẩm, không đọc Dev/Test):

1. Chất lượng phân loại trên văn bản gốc (Macro-F1 OOF gộp 4 lớp).
2. Độ ổn định khi chỉ biến đổi chữ hoa/thường (`original`, `lower`, `upper`, `mixed`).

Bốn recipe chính thức được đối chiếu trên cả 4 fold manifest đóng băng (`cv5_row`, `gcv5_product`, `cv3_row`, `gcv3_product`; 64 fold fit, `C=2`, seed 42):

- **`A_none` (M1 gốc):** giữ chữ hoa/thường ở cả bước tiền xử lý và hai nhánh TF-IDF, `class_weight=None`.
- **`A_balanced`:** giống `A_none`, thêm `class_weight="balanced"` tính trong fitting partition (trùng công thức lịch sử `M1w C=2`).
- **`C_none`:** lowercase nhánh word sau `project_light_v2`, trước bảng thanh điệu `tone_v1` và RDRSegmenter; lowercase cả hai nhánh TF-IDF; `class_weight=None`. Nhánh char và `display_text` giữ hợp đồng `project_light_v2` dùng chung.
- **`C_balanced`:** giống `C_none`, thêm `class_weight="balanced"`.

*(Thí nghiệm D-78 ban đầu còn thử biến thể `B` chỉ bật `lowercase=True` trong TF-IDF sau tách từ; vì RDRSegmenter và bảng `tone_v1` phân biệt chữ hoa/thường trước đó, `B` giảm flip từ `12.027` xuống `5` trên `cv5_row`, nhưng chỉ vị trí `C` ở D-79/D-81 mới loại bỏ hoàn toàn sai lệch trên tập biến đổi đã kiểm.)*

## 2. Kết quả định lượng trên ViSpamReviews Train (D-81)

Nguồn số liệu gốc và mã kiểm chứng nằm trong [`reproducibility/metrics/m1_case_weight_v1.json`](../../reproducibility/metrics/m1_case_weight_v1.json) (`SHA-256: bde2af8ce2f8b7291dfc10ad7ac530adab34a8a20d4a4622e2ef3e903689ff99`).

### 2.1 Macro-F1 OOF gộp (× 100) trên 4 manifest

| Recipe | `cv5_row` | `gcv5_product` | `cv3_row` | `gcv3_product` |
|---|---:|---:|---:|---:|
| `A_none` | 67,3294 | 67,5584 | 66,7460 | 67,2775 |
| `A_balanced` | 69,4379 | 69,4367 | 69,1661 | 68,7570 |
| `C_none` | 68,3035 | 67,8018 | 67,5288 | 68,0632 |
| `C_balanced` | 69,3895 | 69,2648 | 69,0850 | 68,8628 |

Mô hình cổ điển tốt nhất trên benchmark vẫn là `M2w` (`LinearSVC`, `C=0,5`: `72,3293` trên `cv5_row` và `72,1788` trên `gcv5_product`, xem [`classical_cv.json`](../../reproducibility/metrics/classical_cv.json)).

### 2.2 Đánh đổi sai sót trên `gcv5_product`

Mẫu số cố định trên Train: `10.507` `NO-SPAM`, `211` `SPAM-1`, `1.103` `SPAM-2`.

| Recipe | F1 `SPAM-1` ×100 | F1 `SPAM-2` ×100 | `NO` bị gán spam | `SPAM-1` bị gán `NO` | `SPAM-2` bị gán `NO` |
|---|---:|---:|---:|---:|---:|
| `A_none` | 53,2051 | 44,6941 | 2,7030% | 50,7109% | 64,2792% |
| `A_balanced` | 54,0179 | 55,2223 | 14,4570% | 21,3270% | 25,3853% |
| `C_none` | 51,9231 | 46,4885 | 2,6173% | 49,7630% | 63,1913% |
| `C_balanced` | 53,2151 | 55,7260 | 14,8282% | 25,5924% | 23,9347% |

- **Đánh đổi cân bằng lớp:** chuyển từ `C_none` sang `C_balanced` giảm số `SPAM-1` bị bỏ sót từ `105` xuống `54` và `SPAM-2` từ `697` xuống `264`, nhưng làm số `NO-SPAM` bị gán nhầm spam tăng từ `275` lên `1.558` (thêm `1.283` false alarm) và làm xấu độ hiệu chỉnh xác suất chưa hiệu chỉnh trên `gcv5_product` (NLL `0,3589 → 0,4628`, Brier `0,1891 → 0,2488`, `ECE15_top` `0,0210 → 0,0663`).
- **Độ ổn định chữ hoa/thường:** `C_none` và `C_balanced` đạt `0` lần đổi nhãn và `max_abs_delta = 0` trên cả 4 cặp biến đổi chữ đã đo ở cả 4 regime (so với `12.045` lần đổi nhãn `lower ↔ upper` trên `14.284` dòng của `A_none` ở `gcv5_product`). Lưu ý kỹ thuật: đổi chữ hoa/thường trước bước giải mã thực thể HTML có tên phân biệt hoa/thường (như `&eacute;` vs `&EACUTE;`) vẫn có thể tạo khác biệt trước vị trí lowercase của `C`.
- **Khoảng tin cậy bootstrap (2.000 lượt theo nhóm sản phẩm, seed 2026, mang tính khám phá):** chênh lệch `C_none − A_none` dương trên hai regime `row-CV`, nhưng cả hai regime `group-CV` đều chứa 0 (ví dụ `gcv5_product`: `[-0,005358; +0,010089]`). Mọi khoảng cho `SPAM-1 F1` đều chứa 0.

## 3. Gói tích hợp thử nghiệm `C_none` (D-82, D-83, D-90)

Theo D-82 và D-90, nhóm tách `C_none` thành bundle thử nghiệm riêng (`m1_experimental_arrays_v1`, `calibration.applied = false`, không thay thế công thức đăng ký M1 hoặc cache D05 dùng chung) phục vụ bản thử API/Web B04/B05/B11 trước khi có mô hình neural `M4 + I2`:

- **Đường dẫn riêng tư:** `models/m1_c_none_d82/` (từ bản gốc `artifacts/experiments/m1_c_none_d82/bundle/`).
- **Bundle ID / SHA-256 `manifest.json`:** `e5ca048cedfb` (`e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`).
- **Sửa lỗi kèm theo D-82:** khắc phục lỗi loader mặc định `sublinear_tf=True` lệch với exporter; bổ sung `data/facts_safety.py` kiểm hash nguồn và chặn ghi đè `write_once` cho CLI facts; sửa `InsightPair.score = 1.0` cho luật I0 theo `SYSTEM_SPEC §3.8`.
- **Giao diện mã nguồn:** `src/reviewtrust/models/m1_experimental.py` (`RawM1Adapter`, `load_experimental`, `predict_raw`).

## 4. Lệnh tái lập và kiểm chứng (Windows CMD)

Chạy từ thư mục gốc repository với môi trường `.venv` (Python 3.11) và Java 17 khi cần kiểm chứng lại các artifact riêng tư:

```bat
".venv\Scripts\python.exe" -X utf8 scripts\run_m1_lowercase.py --help
".venv\Scripts\python.exe" -X utf8 scripts\run_m1_case_weight.py --help
".venv\Scripts\python.exe" -X utf8 scripts\prepare_m1_candidate.py --help
".venv\Scripts\python.exe" -X utf8 scripts\check_m1_candidate.py --bundle "models\m1_c_none_d82" --resources "models\vncorenlp"
```

## 5. Hồ sơ JSON nguồn

- [`reproducibility/metrics/m1_lowercase_v1.json`](../../reproducibility/metrics/m1_lowercase_v1.json) và [`m1_lowercase_bootstrap_v1.json`](../../reproducibility/metrics/m1_lowercase_bootstrap_v1.json) (D-78).
- [`reproducibility/metrics/m1_case_position_v1.json`](../../reproducibility/metrics/m1_case_position_v1.json) (D-79).
- [`reproducibility/metrics/m1_case_weight_v1.json`](../../reproducibility/metrics/m1_case_weight_v1.json) (D-81 — toàn bộ bảng P/R/F1, confusion matrix, stress, slice, bootstrap và Pareto).
- [`reproducibility/experiments/d82_validation.json`](../../reproducibility/experiments/d82_validation.json), [`d82_authored_probes.json`](../../reproducibility/experiments/d82_authored_probes.json), [`d83_handoff.json`](../../reproducibility/experiments/d83_handoff.json) và [hồ sơ B04](../../reproducibility/b04/README.md).
