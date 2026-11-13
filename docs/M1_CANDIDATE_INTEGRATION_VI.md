# D-82 — sửa lỗi và chuẩn bị kiểm tích hợp C_none

**Hồ sơ D-82 ngày 11/11/2026.** D-83 đã bàn giao code qua GitHub; [hướng dẫn gửi và kiểm local](MINH_C_NONE_HANDOFF_VI.md) giữ gói chuyển riêng. [PROJECT_STATUS](PROJECT_STATUS.md) phân biệt kiểm local, CI và xác nhận tích hợp mới hơn.

Ngày 11/11/2026. Huy cho phép sửa tiếp sau D-81 và chuẩn bị C_none làm bản thử
riêng. Đã sửa F2/F3; đã tạo một bundle experimental. Đây không là lựa chọn
production, kết quả Test hoặc nghiệm thu G1. Bundle A giữ nguyên.

## 1. Các sửa lỗi

Facts CLI gọi `data/facts_safety.py` trước parse: kiểm hash ViSpamReviews, UIT và
UIT-ViSFD nếu được yêu cầu; từ chối output đã tồn tại, đường trùng hoặc lồng nhau.
Khi ghi, `write_once` tạo file độc quyền, nên file xuất hiện sau preflight cũng
không bị ghi đè. CLI kiểm manifest cần `--vispam`, có `--help` và từ chối cờ sai.
Không thay thuật toán lấy mẫu, serialization, labels, frozen facts hoặc manifest.
Không chạy lại facts trên corpus trong D-82: regression dùng dữ liệu tự viết.
Nếu một lượt xuất nhiều file bị lỗi giữa chừng, giữ file mới để điều tra; không
tự xóa hoặc ghi đè để chạy tiếp.

I0 giờ trả `InsightPair.score=1.0` cho rule hit, đúng SYSTEM_SPEC §3.8. Tổng
polarity vẫn quyết định POSITIVE/NEGATIVE/NEUTRAL. Pair, thứ tự và raw evidence
offset giữ nguyên; lexicon và số Dev không đổi. Ba regression kiểm cả ba cực,
gồm trường hợp tổng polarity bằng 2, -1 và 0 trước sửa.

## 2. Bundle đã chuẩn bị

Đường riêng tư: `artifacts/experiments/m1_c_none_d82/bundle/` (Git bỏ qua).
Manifest SHA-256:
`e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`.

Một fit trên đủ 14.284 Train, C=2, seed 42, class_weight=None, policy C của D-81.
Schema `m1_experimental_arrays_v1`; calibration.applied=false. Fit hội tụ sau
79 iteration, không warning. Không đánh giá chất lượng trên dữ liệu fit, không
dùng Dev/Test, không fit thêm model để chọn. Lần chuẩn bị đầu dừng trước fit do
threadpoolctl gặp đường DLL Unicode; đã dùng `configure_threadpools` có sẵn,
giữ runtime và thread limit. Lượt thành công có thời gian fit/export/parity
9,068 giây, không gồm chuẩn bị dữ liệu và segmentation.

Kiểm pipeline trước export với loader raw sau export bằng RDRSegmenter thật,
trên sáu probe tự viết có Unicode/NFD, HTML, emoji và case: max absolute
probability delta=0 với dung sai đăng ký 1e-12. Probes không có gold. Không suy từ
parity thành mô hình dự đoán đúng hoặc mọi Unicode đều bất biến.

[Bằng chứng D-82](../reproducibility/experiments/d82_validation.json) giữ hash,
nguồn, môi trường, kiểm và phạm vi. Source snapshot, runner đã chạy và validation
riêng nằm cạnh bundle. D-81 là snapshot bất biến; source hiện tại đã đổi nên
không dùng để resume run D-81 hoặc sửa hash cũ cho khớp.

## 3. Lệnh CMD

Từ gốc repository, các lệnh help không đọc corpus hoặc fit:

```bat
".venv\Scripts\python.exe" -I scripts\data_facts.py --help
".venv\Scripts\python.exe" -I scripts\insight_data_facts.py --help
".venv\Scripts\python.exe" -X utf8 scripts\prepare_m1_candidate.py --help
```

Lệnh đã dùng tạo candidate là:

```bat
".venv\Scripts\python.exe" -X utf8 scripts\prepare_m1_candidate.py --output "artifacts\experiments\m1_c_none_d82"
```

Output hiện đã tồn tại; chạy lại phải bị từ chối trước fit. Dùng bundle hiện có
để kiểm tích hợp, không đổi output để fit thêm trong D-82. Không chạy facts CLI
vào đường canonical; onboarding vẫn sao chép manifest frozen theo data/README.

## 4. Checklist Minh/Huy còn phải kiểm trên ứng dụng

Checklist tại thời điểm D-82; mã API/web nằm ngoài checkout. Xác nhận mới hơn theo PROJECT_STATUS:

- Dùng `load_experimental`, gọi `predict_raw` trên raw text; không lowercase
  chung trước adapter và không đưa văn bản đã tách từ vào API raw.
- Dùng resources cùng metadata; kiểm hash bundle trước phục vụ. Giữ A và C_none
  là hai bundle có ID riêng để đối chiếu, không chép đè A.
- So cùng câu tự viết, giữ từ ngữ giữa các biến thể case. So cả bốn xác suất
  với loader local và kiểm label order NO-SPAM/SPAM-1/SPAM-2/SPAM-3.
- Tính spam_probability=1−p_NO và decision state trên số chưa làm tròn. Hiển thị
  rõ xác suất chưa calibration; không đổi routing threshold.
- Giữ display text, kiểm Unicode/HTML/emoji và dùng textContent. Score I0 bằng 1
  chỉ là rule hit; không dùng polarity sum hoặc p_NO làm độ khớp sản phẩm.
- Kiểm missing-description/failure theo SYSTEM_SPEC khi tích hợp M4/M5 sau này.
  D-82 không cung cấp M4/M5, không đóng G1 hoặc cho phép chạy screen trước gate.

Huy/người tích hợp vẫn phải nghiệm thu mức false alarm và bỏ sót từ
[báo cáo D-81](reports/M1_CASE_WEIGHT_REPORT_VI.md) trước thay production.
Minh phụ trách API/web/URL; nhóm xác nhận G1, A04 chung và B06 theo status hiện hành.

## 5. Kiểm và giới hạn

417 test qua, 3 skip vì thiếu pinned tokenizer local; mypy qua 70 source files,
Ruff qua. PyJNIus vẫn in diagnostic Windows access violation khi khởi tạo JVM;
full pytest chạy hết, exit 0. Lượt focused qua 59 test nhưng redirect stderr của
PowerShell báo native error; lấy full pytest trực tiếp làm bằng chứng exit code.
Đây là snapshot kiểm D-82. CI D-83 và trạng thái D-84 theo PROJECT_STATUS; API/web ngoài checkout chưa được kiểm độc lập.

Đã rà lại 45 Markdown theo dõi và tài liệu D-81 theo ảnh hưởng; đồng bộ đầu mối
status/roadmap/plan, README, data/model/preprocessing/Week 6 guides và CHANGELOG.
Giữ audit D-81 có ngày như lịch sử, ghi F2/F3 đã sửa ở trạng thái D-82. Không đổi
phân công hoặc các gate. Kết quả docs validator và diff check nằm trong JSON.
