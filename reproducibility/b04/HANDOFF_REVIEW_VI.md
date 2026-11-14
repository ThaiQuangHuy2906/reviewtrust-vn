# Rà soát bàn giao Goal 3 — B04

Ngày 14/11/2026. Người phụ trách: Minh (SV2). Phạm vi là backend kiểm tra một review, theo yêu cầu Goal 3 ban đầu và lựa chọn C_none được Minh cho phép ở D-84.

## Kết luận và bằng chứng

**Goal 3/B04 đã hoàn thành ở phạm vi backend local và có thể chuyển sang B05.** Sau sửa lỗi log dưới đây, không còn lỗi chặn được xác nhận trong phạm vi đã rà. Đây là rà soát code và kiểm thực thi, không phải chứng minh phần mềm không còn lỗi. CI, merge, deployment và nghiệm thu nhóm vẫn có trạng thái riêng.

Kiểm cuối: `ruff check .` qua; `mypy src` qua với 72 file; `pytest -q` có **420 passed**, một cảnh báo Starlette, exit code 0, thời gian 105,91 giây. Chẩn đoán PyJNIus trên Windows vẫn xuất hiện khi khởi tạo Java; suite tiếp tục và kết thúc thành công. Smoke C_none và uvicorn thật đều qua. Kiểm tài liệu và `git diff --check` qua; không track bundle hoặc dữ liệu riêng tư.

| Yêu cầu | Phần đã rà và bằng chứng |
|---|---|
| Module và factory | Đủ schemas, app, errors, bundle, inference, ratelimit và decision; `create_app(bundle_dir=None)` theo cấu hình D-84 |
| Toàn vẹn model | C_none ghim manifest đã bàn giao; kiểm file, resources, shape và giá trị hữu hạn; `.npy` không dùng pickle; M1 gốc vẫn có đường nạp riêng |
| Pipeline | Light normalization một lần; C lowercase trước tone/segment; hai TF-IDF lowercase; legacy A giữ case; không dùng context hoặc corpus cache cho review mới |
| Nhãn và xác suất | Bốn lớp, argmax theo thứ tự cố định, q=1−p_NO, state dùng số chưa làm tròn; dữ liệu sai không được clip hoặc sửa tổng |
| Validation và lỗi | Test JSON/UTF-8/khóa trùng, kiểu strict, extra forbid, code point, body stream, media type, 422/413/415/429/503/504/500 |
| Lifecycle và tải | Nạp một lần, warm-up trước ready, suy luận ngoài event loop, hàng chờ có giới hạn, timeout/cancellation giữ slot đến khi worker xong |
| Riêng tư | Test metadata log, không lộ text trong lỗi, không tin forwarded header từ client, security header và Retry-After |
| Tích hợp model thật | C_none + Java: năm endpoint đạt 200, direct/API parity bằng 0, sáu cặp hoa/thường tự viết có sai số bằng 0 |
| Server thật | Chạy uvicorn bằng cấu hình log/proxy trong README, bỏ biến bundle để kiểm mặc định. Health/ready/model/docs/OpenAPI/analyze đều 200; ID `e5ca048cedfb`, không thấy request text trong log đã bắt; dừng đúng tiến trình kiểm |

Các test C_none dùng bundle tổng hợp và segmenter giả; smoke Java/server dùng artifact riêng tư thật. Hai loại bằng chứng không thay thế nhau. Không huấn luyện, đổi trọng số hoặc dùng nhãn held-out trong lượt rà này.

## Lỗi phát hiện và sửa

**Mức vừa — log ghi nhầm lỗi người dùng thành lỗi server.** Khi worker ném `ReviewInputError` cho review rỗng hoặc quá dài, HTTP trả đúng 422 nhưng callback nền ghi thêm `INFERENCE_FAILED`/500. Đã tái hiện lỗi trước khi sửa. Bộ theo dõi worker nay thu hồi exception mà không ghi lỗi server cho loại lỗi đầu vào này. Handler vẫn ghi đúng mã và status 422. Lỗi worker ngoài dự kiến vẫn có log an toàn và được kiểm bằng regression lỗi nền sau timeout.

Đã thêm hai test HTTP/log cho `EMPTY_REVIEW` và `TEXT_TOO_LONG`. Thay đổi này sửa log theo hợp đồng hiện hành; không đổi prediction, schema, mã HTTP hoặc quy tắc khoa học.

## Việc còn lại và người phụ trách

| Việc hoặc giới hạn | Người phụ trách / thời điểm | Có chặn chuyển sang B05 không? |
|---|---|---|
| Code còn ở working tree, chưa commit/push/PR/CI/merge | Minh, theo quyền bàn giao Git riêng | Không chặn phát triển local; chưa được gọi là đã bàn giao qua Git |
| D-78/D-79 có nghĩa khác nhau trên hai nhánh | Minh và Huy, trước tích hợp nhánh | Không; D-84 ghi xung đột, không được ghi đè lịch sử khi merge |
| C_none chưa calibration/Test; có đánh đổi SPAM-1 | Huy và nhóm, theo các gate nghiên cứu | Không; B05 phải hiện đúng cảnh báo và không khẳng định chắc chắn |
| JVM có thể giữ worker vô hạn nếu native code treo | Minh, quy trình dừng/restart host ở B11 | Không đối với backend local; chưa có bảo đảm phục hồi tự động |
| Chẩn đoán PyJNIus trên Windows và cảnh báo Starlette đã biết | Nhóm, khi bảo trì môi trường có pin | Theo kết quả kiểm thực tế; không tuyên bố đã sửa các phụ thuộc |
| B05 frontend, B11 deployment, nghiệm thu G0/G1 | Minh / nhóm theo kế hoạch | Là công việc riêng, không suy ra hoàn thành từ B04 |

## Điểm bàn giao cho B05

- Dùng `POST /api/v1/analyze` và `GET /api/v1/model`. Không lower hoặc tách từ thêm ở frontend.
- Chấp nhận `model_id=M1_experimental`; lấy bundle ID và calibration từ API. Không hard-code M1 cũ.
- Hiển thị text bằng `textContent`, giữ đủ bốn xác suất, decision state, cảnh báo chưa hiệu chỉnh và câu miễn trừ.
- Hiển thị trạng thái chưa sẵn sàng, lỗi đầu vào, rate limit và timeout. Tôn trọng Retry-After.
- Lệnh khởi động và cách đối chiếu model ở [README](../../README.md#run-the-local-b04-m1-api-on-powershell). Bộ smoke ở [hồ sơ B04](README.md).

Đã đối chiếu Markdown theo dõi trong Git về các nội dung B04, model, cấu hình và mốc hoàn thành. Giữ snapshot có ngày cũ. Không đưa weights, raw rows hoặc giá trị dự đoán vào biên bản này.
