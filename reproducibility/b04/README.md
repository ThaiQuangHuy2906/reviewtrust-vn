# Hồ sơ B04 — API M1 local

**Ngày kiểm:** 10/11/2026 · **Người phụ trách:** Minh (SV2) · **Quyết định:** [D-88](../decisions.md#d-88--define-the-m1-only-boundary-for-the-b04-api-slice).

B04 triển khai API kiểm tra một review bằng M1 theo ngoại lệ G1 trong IMPLEMENTATION_PLAN. M1 chỉ đọc review, chưa hiệu chỉnh và chưa được đánh giá Test. Bundle này không phải bundle phát hành G5 (hệ thống phát hành chạy `M4 + I2`, xem [WEB_DEPLOYMENT_VI](../../docs/WEB_DEPLOYMENT_VI.md)).

**Kết luận bàn giao Goal 3 (14/11/2026):** Goal 3/B04 đã hoàn tất ở phạm vi backend local (`420` test Python, `ruff`, `mypy`, smoke `C_none` và uvicorn thật đều qua) và khắc phục lỗi log ghi nhầm `ReviewInputError` (422) thành lỗi server `INFERENCE_FAILED` (500) trong callback nền. Các snapshot kiểm cũ bên dưới giữ phạm vi theo ngày.

**Cập nhật sau snapshot:** checkout Goal 4 bắt đầu từ merge PR #94 (`92c13fe`). [Hồ sơ thử B05/B11](../release.md) ghi web và tích hợp local mới; không sửa số kiểm lịch sử bên dưới.

## C_none hiện hành — 14/11/2026

Theo yêu cầu của Minh và [D-90](../decisions.md#d-90--select-the-d-82-c-none-bundle-for-the-local-b04-api), API mặc định chọn `models/m1_c_none_d82`. [Cấu hình](../../configs/serving/model_v1.yaml) chọn đường dẫn; factory argument có ưu tiên cao hơn biến `VIETTRUST_BUNDLE`, rồi mới đến cấu hình mặc định. Không fallback khi lựa chọn lỗi.

- Bundle ID: `e5ca048cedfb`; SHA-256 manifest: `e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`.
- Model trả `M1_experimental`, stage giữ đúng `experiment_only_not_promoted` của card. `/api/v1/model` công bố `case_policy=C`, `tfidf_lowercase=true`, chưa calibration/Test/release.
- Loader ghim toàn bộ manifest D-82, gồm recipe và card. Loader đối chiếu cấu hình tài nguyên D05; Segmenter kiểm byte jar/model/tone trước readiness. Không yêu cầu card mới có các trường nguồn chỉ tồn tại trong card M1 cũ.
- Word view: `project_light_v2` → lowercase → tone → segment. Char view: light text; TF-IDF của cả hai nhánh lowercase. Không đổi D05 dùng chung, cache, nhãn hoặc văn bản gốc.
- [Smoke C_none](c_none_smoke.json): năm endpoint trả 200, direct/API parity bằng 0, sáu cặp câu tự viết hoa/thường có sai số bằng 0. Kiểm độc lập sáu probe tham chiếu D-82 qua API mặc định cũng khớp xác suất, nhãn và state. Probe không có gold và không thay benchmark.
- M1 cũ vẫn nạp và qua smoke với ID cũ; không thay byte hoặc kết quả lịch sử. M2w vẫn là classical comparator đã chọn.

```powershell
.venv\Scripts\python.exe -X utf8 -I scripts/smoke_b04.py models/m1_c_none_d82
```

Mã API cũ chỉ nhận `model_id=M1` cần chấp nhận thêm `M1_experimental`. Endpoint và cấu trúc prediction giữ nguyên. Khởi động lại server với lệnh README để bỏ lựa chọn model cũ trong môi trường. Không ghi đè snapshot `real_smoke.json` và `validation.json` ngày 10/11. Kết quả kiểm hiện hành ở [c_none_validation.json](c_none_validation.json).

Khi tích hợp main, ba quyết định API đổi từ D-78/D-79/D-84 sang D-88/D-89/D-90. D-91 ghi bảng đối chiếu; JSON kiểm có ngày giữ ID tại thời điểm tạo. Các quyết định nghiên cứu trên main giữ ID gốc.

## Phạm vi đã kiểm — snapshot M1 gốc ngày 10/11

- Loader kiểm toàn bộ hash manifest trước khi đọc card hoặc nạp `.npy` với `allow_pickle=False`.
- Loader đối chiếu `seed=42`, 14.284 dòng Train, `C=2` và hash nguồn D05 của cấu hình segmenter, bảng thanh điệu, chuẩn hóa và tách từ. Thay đổi byte ở các nguồn này làm readiness fail-closed, kể cả khi thay đổi đó không nhằm đổi thuật toán.
- Pipeline dùng `project_light_v2`, bảng thanh điệu và `segmenter_v2`. Nhánh word nhận văn bản đã tách từ. Nhánh char nhận văn bản bước 3.
- API có `/api/v1/analyze`, `/api/v1/model`, `/healthz`, `/readyz` và `/docs`.
- Test tổng hợp dùng bundle nhỏ và segmenter giả. Test không cần mạng, corpus hoặc model thật.
- Rate limiter dọn khóa peer đã hết cửa sổ. Lỗi ngoài dự kiến vẫn trả lỗi an toàn và đủ security header. B04 tiếp tục dùng direct peer theo D-88; cấu hình trusted proxy thuộc B11.
- D-89 sửa worker sau cancellation/timeout và warm-up lỗi. Registry giữ worker đến khi kết thúc, thu hồi exception và đợi trước khi dọn tài nguyên. JSON lồng quá sâu trả 400 `MALFORMED_JSON`.
- Test uvicorn thật dùng `configs/serving/logging_v1.yaml`, tắt access log và proxy headers. Test xác nhận log metadata xuất hiện, body/query/URL lạ không vào log và header chuyển tiếp không đổi bucket rate-limit.
- Smoke thật dùng `models/baseline_m1_week6` và Java/VnCoreNLP hiện hành trên một câu tự viết. [Kết quả máy đọc](real_smoke.json) không lưu giá trị dự đoán.

## Nhận dạng tích hợp thật

| Mục | Giá trị đã kiểm |
|---|---|
| `bundle_id` | `9c7d990c280a` |
| SHA-256 `manifest.json` | `9c7d990c280a8d2a2a64df807da499b2d678ee77cd5253ceaa222f2ade494066` |
| Model | M1, Train 14.284 dòng, seed 42, C=2 |
| Tiền xử lý | `project_light_v2` |
| Segmenter | `segmenter_v2`, VnCoreNLP 1.2, commit `62bbc58fe5d113c898eae112656be97dcf50b3a0` |
| Hiệu chỉnh | `applied=false`, T=1 |
| Test | Chưa đánh giá |
| Bundle phát hành | Không |

Lệnh smoke đã chạy:

```powershell
.venv\Scripts\python.exe -X utf8 -I scripts/smoke_b04.py models/baseline_m1_week6 --write reproducibility/b04/real_smoke.json
```

Kết quả: health, readiness, model, docs và analyze đều trả 200. Phân phối có bốn giá trị hữu hạn, tổng hợp lệ. Sai số tuyệt đối lớn nhất giữa pipeline gọi trực tiếp và API là 0.

[Bản ghi kiểm cuối](validation.json) giữ phiên bản môi trường, kết quả Ruff, mypy, pytest, validator tài liệu và smoke uvicorn.

## Chạy local

Làm theo [hướng dẫn chạy Web App local](../../docs/WEB_DEPLOYMENT_VI.md#22-khởi-chạy-thủ-công-bằng-powershell) với chế độ `VIETTRUST_BUNDLE_MODE=legacy` cho bundle M1 `C_none`. Request không được chọn đường dẫn hoặc tải model lên.

## Giới hạn và bước tiếp theo

- Đối chiếu GitHub ngày 14/11: PR #94 đã merge tại `92c13fe`; các kiểm PR `test` và `validate` đều thành công. Hồ sơ tích hợp bên dưới giữ diễn biến trước merge.
- Graceful shutdown chờ worker native kết thúc. Python không thể dừng an toàn thread Java; nếu JVM treo vĩnh viễn, host hoặc người vận hành phải dừng tiến trình. D-89 ghi đánh đổi này. Không đóng segmenter trong lúc worker còn dùng nó.
- B05 có frontend, smoke thật và xác nhận QA local của Minh. B11 đã deploy Azure và có URL công khai theo hồ sơ PR #95 đã merge. Xem [hồ sơ thử](../release.md).
- M1 không dùng description/category. API cảnh báo rõ khi request gửi context.
- Không có giải thích từ, batch hoặc product report trong phạm vi này.
- G0/G1 chưa được nhóm xác nhận. Bước tiếp theo được phép trong nhánh ứng dụng là B05 hoặc B11; các gate khoa học giữ nguyên.

## Tích hợp main vào nhánh API — 14/11/2026

Theo D-91, đã giải quyết xung đột với main `99e2fed`. Giữ kiểm recipe/export của main, interface `_load_m1_arrays` cho công cụ nghiên cứu và kiểm card/hash của API. Các ID API hiện hành là D-88/D-89/D-90. Snapshot JSON cũ giữ ID gốc. Hai bundle vẫn đúng hash và qua smoke Java/API với sai số 0. Kiểm toàn repo sau tích hợp được ghi trong D-91. Sau đó, PR #94 đã merge tại `92c13fe`; trạng thái này được đối chiếu trực tiếp qua GitHub CLI, riêng với các kiểm local.
