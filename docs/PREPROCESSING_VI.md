# Tiền xử lý D05 và cache riêng tư

**D-82, 11/11:** ?? s?a ki?m hash/ghi output c?a facts CLI v? score rule hit I0. [H??ng d?n ki?m t?ch h?p C_none](M1_CANDIDATE_INTEGRATION_VI.md) ghi bundle experimental ri?ng, b?ng ch?ng v? checklist API/web c?n ch?. D-81 gi? nguy?n snapshot; G1 v? model production ch?a ??i.

**D-81:** `models/m1_experimental.py::RawM1Adapter` dùng chung cho nghiên cứu và inference experimental. A/B giữ đầu vào word trước tone; C lowercase riêng nhánh word trước tone và segmentation. Char và display text giữ đúng hợp đồng. [Hướng dẫn D-81](M1_CASE_WEIGHT_EXPERIMENT_VI.md) ghi schema và kiểm parity; cache D05 cùng consumer ReviewInsight giữ nguyên.

**Kiểm chữ HOA/thường ngày 11/11/2026:** [thí nghiệm M1 D-78/D-79](M1_LOWERCASE_EXPERIMENT_VI.md) kiểm end-to-end bằng RDRSegmenter thật và khớp toàn bộ Train gốc với cache. Bật lowercase tại TF-IDF vẫn để lại khác biệt do thanh điệu và segmentation trước đó. C thử lowercase riêng nhánh word trước hai bước này và ổn định trong stress test đã chạy. Thí nghiệm không sửa `project_light_v2`, bảng thanh điệu, cache hoặc recipe mặc định. [Báo cáo gửi người kiểm thử](reports/M1_CASE_REPORT_VI.md) giải thích nguyên nhân, giới hạn và lệnh CMD.

**Ngày kiểm:** 07/11/2026 · **Người phụ trách:** Minh (SV2).

D05 triển khai `project_light_v2` theo [DATA_SPEC §9.1](DATA_SPEC.md). Quy tắc cửa sổ và mệnh đề nằm trong [ML_SPEC](ML_SPEC.md). Kết quả local nằm trong [hồ sơ D05](../reproducibility/d05/README.md). Hồ sơ này không xác nhận CI, merge hoặc G0/G1.

**Đồng bộ 10/11/2026:** D05 đã merge qua PR #89. B07/B08 của Minh đã merge qua PR #90, có đường xử lý mệnh đề trong `insight/text.py`. Đường xử lý này giữ nguyên cache D05 và offset trên văn bản gốc; xem [hồ sơ Goal 1](../reproducibility/insight/README.md). Máy Huy có đủ bốn fold đúng hash; ghi nhận thiếu fold trên máy Minh trong snapshot cũ không mô tả máy Huy hiện tại.

## 1. Chuẩn bị và tạo cache

Chạy từ thư mục gốc repo, trong môi trường Python 3.11 của dự án. Cài phụ thuộc theo [CONTRIBUTING](../CONTRIBUTING.md#1-cài-đặt-lần-đầu). D05 bổ sung `pyarrow==26.0.1` để đọc và ghi Parquet. Giữ các pin khác.

```powershell
.venv/Scripts/python.exe scripts/presegment.py --download-resources
```

Lệnh chỉ tải jar và hai model `wseg` tại commit trong `configs/text/segmenter.yaml`. Nếu tài nguyên đã có, lệnh kiểm hash trước khi dùng. Máy cần Java 17 và `py_vncorenlp==0.1.4`.

Script kiểm toàn bộ hash nguồn của DATA_SPEC §2 và §13.1 trước khi phân tích bản ghi. Việc kiểm byte của Dev/Test không đọc nhãn hoặc chạy tiền xử lý trên các tập đó. Script chỉ tạo cache cho ViSpamReviews Train và UIT-ViSD4SA Train/Dev. Không có tham số mở thêm split trong bản D05 này.

Cache mặc định nằm ở `data/interim/segmented_v2.parquet`. Tệp `.parquet.sha256` cạnh cache giữ hash. Script ghi metadata trong Parquet, cập nhật hash cache vào `configs/text/segmenter.yaml` và ghi số tổng hợp vào `reproducibility/d05/cache_validation.json`.

**Sửa Unicode ngày 07/11 (D-66):** bản đang dùng là `segmenter_v2`, với `bridge_version=utf8_java_string_v1`. Bộ bridge tạo Java String từ byte UTF-8 để giữ emoji ngoài BMP. Cache đã tạo lại có bằng chứng trong `reproducibility/d05/unicode_cache_validation.json`. Cache cũ và config cũ nằm riêng tại `data/interim/archive/`; không dùng chúng với bản sửa. Nếu Huy đã sao chép cache cũ, chuyển cả cache và config mới qua kênh riêng tư.

Script không ghi đè cache hoặc bằng chứng cũ. Trên máy đã có cache đúng hash, dùng lại cache. Khi cần một bản tái lập độc lập, dùng cả `--output` và `--evidence` với đường dẫn mới. `--data-dir` chọn thư mục dữ liệu riêng tư. Giữ bản config của mỗi lượt chạy.

Việc mở rộng cache cho tập held-out thuộc lượt sau, theo gate và mục 6.3 của [IMPLEMENTATION_PLAN](IMPLEMENTATION_PLAN.md). Bản script này chưa triển khai lượt đó.

## 2. Huy dùng lại trên máy hoặc Kaggle

Chia sẻ cache và config qua kênh riêng tư. Không tải cache lên dataset công khai. Kaggle chỉ đọc Parquet, không cần Java hoặc model VnCoreNLP.

```python
from pathlib import Path
from reviewtrust.text.segment import CachedSegmenter

# Trên Kaggle, thay bằng đường dẫn mount riêng tư của nhóm.
cache = CachedSegmenter(
    Path("data/interim/segmented_v2.parquet"),
    config_path=Path("configs/text/segmenter.yaml"),
)
```

| Dữ liệu | Khóa | Cách lấy trường |
|---|---|---|
| ViSpamReviews Train | `train:<index>` theo thứ tự CSV chính thức | `cache.segment(row_id)` và `cache.segment(row_id, "description")` |
| UIT Train | `uit:train:<index>` theo thứ tự JSONL chính thức | `cache.segment(row_id)` |
| UIT Dev | `uit:dev:<index>` theo thứ tự JSONL chính thức | `cache.segment(row_id)` |

Cache kiểm SHA-256, schema và metadata tài nguyên trước khi trả kết quả. Thiếu khóa hoặc thiếu trường mô tả sẽ báo lỗi. Cache không tự gọi Java khi thiếu dữ liệu. Giữ mọi dòng chính thức khi nối cache với loader. Memo trong lượt tạo chỉ tránh tách lại cùng văn bản, không bỏ dòng corpus.

Cấu hình phải có hash hợp lệ của cả jar và hai model `wseg`. Bộ nạp từ chối cấu hình thiếu tài nguyên hoặc khai báo thứ tự xử lý khác với code. Khi dùng `Segmenter` thật, `prepare_text` và lượt tạo cache dùng bảng thanh điệu mà cấu hình đã xác minh. Phương thức `segmenter.normalize_tone(light)` kiểm hash bảng trước mỗi lần dùng. Bộ nhớ đệm của bảng theo nội dung byte, nên thay tệp tại cùng đường dẫn không giữ lại bảng cũ.

Wheel không tự mang theo thư mục `configs/` của repo. Khi dùng wheel trên Kaggle, truyền `config_path` tới bản config đã chia sẻ. Ghi config này với mỗi run theo ML_SPEC §15.

Khi chuyển tài nguyên để dùng `Segmenter` thật ở nơi khác, giữ cấu trúc `configs/text/segmenter.yaml`, `configs/text/tone_v1.yaml` và `models/vncorenlp/` dưới cùng một thư mục artifact. Đường dẫn tương đối được tính từ thư mục artifact đó. Chúng không phụ thuộc thư mục cài wheel. Với config nằm ngoài cấu trúc này, dùng đường dẫn tuyệt đối cho tài nguyên và bảng thanh điệu.

## 3. Giao diện văn bản và token

| Hàm | Đầu vào và kết quả |
|---|---|
| `project_light_v2(raw)` | Nhận văn bản gốc. Giải mã entity một lần, NFC, gộp whitespace, bỏ C0/C1 theo đúng thứ tự |
| `normalize_with_offsets(raw)` | Cùng văn bản bước 3, thêm khoảng offset gốc cho từng code point và dấu vết xuống dòng |
| `tone_normalize(light)` | Nhận văn bản bước 3. Áp dụng 16 phép thay thế của RDRSegmenter trong `tone_v1.yaml` |
| `Segmenter.segment(tone_text)` | Nhận văn bản đã chuẩn hóa thanh điệu. Chỉ tách từ, không giải mã entity lần nữa |
| `Segmenter.normalize_tone(light)` | Dùng bảng và hash thanh điệu của cấu hình segmenter đã chọn |
| `prepare_text(raw, backbone, segmenter)` | Điều phối từ văn bản gốc. PhoBERT dùng thanh điệu và tách từ. ViSoBERT/BamiBERT giữ văn bản bước 3 |
| `word_units(prepared, backbone)` | Chia văn bản đã chuẩn bị thành đơn vị từ theo ML_SPEC §6.0 |
| `copy_containment(review_light, description_light)` | Nhận hai văn bản bước 3. Tính containment của tập 5-gram sau lowercase và gộp khoảng trắng |
| `clauses_v1(raw)` | Nhận văn bản gốc. Trả `Clause(text, start, end, raw_start, raw_end)` |

Không gọi `project_light_v2` trên văn bản đã qua v2. Với entity lồng, lần gọi thứ hai có thể đổi kết quả. Nhánh word n-gram dùng cùng đường chuẩn bị của PhoBERT. Nhánh character n-gram dùng trực tiếp bước 3.

```python
from reviewtrust.text.units import word_units
from reviewtrust.text.windows import encode_review, encode_description

# tokenizer phải đúng backbone/revision đã ghim, PhoBERT dùng tokenizer chậm.
encode = lambda text: tokenizer.encode(text, add_special_tokens=False, truncation=False)
units = word_units(prepared_text, backbone)
review = encode_review(units, encode)
description = encode_description(units, encode, L=254, K=4)
```

Hai hàm trả content token IDs. Caller thêm hai special token của backbone, không tokenize lại phần văn bản đã cắt. `encode_review` giữ prefix dài nhất theo đơn vị từ. Nếu từ đầu dài hơn L, hàm cắt token IDs và trả `PATHOLOGICAL_WORD_TRUNCATED`.

`pack_windows` đo từng ứng viên bằng tokenization chung. Một từ dài hơn L đứng riêng trong một cửa sổ. `encode_description` cắt IDs của cửa sổ này và ghi cảnh báo. Không dùng đầu ra `pack_windows` trực tiếp cho encoder mà bỏ bước xử lý từ quá dài.

`token_coverage` lấy tổng content tokens thực sự dùng chia tổng content tokens của tất cả cửa sổ đã đóng, trước khi chọn/cắt. Mỗi cửa sổ được tokenize chung, không cộng số token của từng từ. Không tính special token. Văn bản không có content token trả coverage 0. D05 chưa đo phân bố coverage trên corpus cho D07/G1.

## 4. Mệnh đề và offset

Offset là khoảng nửa mở `[start, end)` theo code point Python. `text` là lát cắt văn bản bước 3. `raw_start:raw_end` trỏ về văn bản gốc để lấy bằng chứng. Mệnh đề giữ dấu câu kết thúc, bỏ khoảng trắng ở hai đầu và bỏ phần không có chữ cái.

Chuẩn hóa thay xuống dòng bằng khoảng trắng. Bản đồ offset giữ vị trí xuống dòng, kể cả `&#10;`, để `clauses_v1` vẫn tách đúng. Chữ giải mã từ entity trỏ về toàn bộ entity gốc. NFC hợp các khoảng nguồn khi ghép dấu. Không sửa span nhãn gốc.

## 5. Giới hạn bàn giao

Lượt D05 chưa chạy mô hình hoặc D07. Cache chưa mở rộng sang ViSpamReviews Dev/Test, UIT Test hoặc VietTrust-Live. Khi kiểm D05, máy Minh thiếu bốn fold manifest; máy Huy đã kiểm đủ bốn bản đúng hash trong Week 6. Không tạo lại manifest đóng băng. Trạng thái huấn luyện hiện hành nằm ở [PROJECT_STATUS](PROJECT_STATUS.md).

**Windows và đường dẫn Unicode (D-73):** khi đường dẫn nguồn chứa ký tự ngoài ASCII hoặc khoảng trắng, wrapper đưa riêng ba tài nguyên Java công khai đã kiểm hash vào thư mục tạm có tên ASCII, định danh theo hash. Mỗi tệp staging được kiểm lại; không sửa đường dẫn cấu hình nguồn, hash hoặc văn bản. Nếu thư mục tạm cũng không phù hợp, đặt `TMP` tới một thư mục ASCII không có khoảng trắng trước khi chạy. Không chuyển corpus vào thư mục staging này.

Trên Windows này, pytest in chẩn đoán `access violation` trong lúc khởi tạo PyJNIus/JVM, nhưng test hoàn tất với mã thoát 0. Lượt tạo cache ngoài pytest không in chẩn đoán đó. Hồ sơ D05 giữ hiện tượng này và kết quả chạy, không đổi pin để che nó.

## 6. Tự thử bằng câu mẫu

Chạy các lệnh sau trong terminal PowerShell tại thư mục gốc repo. Script chỉ dùng ví dụ tự viết và các hàm trong `src/reviewtrust/text/`. Script không đọc các tệp corpus đang mở trong IDE.

```powershell
.venv/Scripts/python.exe -X utf8 scripts/demo_preprocessing.py
.venv/Scripts/python.exe -X utf8 scripts/demo_preprocessing.py --case backbones
```

Lệnh đầu chạy các ví dụ không cần Java. Lệnh thứ hai chạy RDRSegmenter thật để so ba đường xử lý. Chỉ nhánh PhoBERT được tách từ. Ví dụ kết quả của nhánh này:

```text
Điện_thoại có màn_hình đẹp , âm_thanh hoà_hợp ! 👩‍💻
```

Dấu `_` nối các âm tiết thành một từ. ViSoBERT/BamiBERT giữ văn bản bước 3 và cách viết `hòa`. Emoji/ZWJ phải được giữ ở cả ba đường.

| Ca thử | Điều cần quan sát |
|---|---|
| `--case normalize` | `&amp;amp;` chỉ thành `&amp;`; NFD thành NFC; giữ chữ hoa, teencode và emoji |
| `--case clauses` | Hai mệnh đề có cả offset V2 và lát cắt gốc chứa entity/NFD |
| `--case copy` | Ba điểm lần lượt là `1.000`, `0.500`, `0.000`; review ngắn hơn 5 ký tự trả 0 |
| `--case windows` | Sáu cửa sổ chọn `[0, 3, 5]`; coverage `0.500`; từ quá dài có cảnh báo |
| `--case cache` | Fixture đọc lại khớp; khóa thiếu báo `KeyError`; cache tạm tự xóa |

Ca cửa sổ dùng bộ mã hóa giả lập một ký tự bằng một token, với L=6/K=3, để dễ theo dõi. Đây không phải số token của backbone thật. Chế độ cache dùng fixture đã tách tự viết; để xem tách từ thật, chạy `--case backbones`.

Có thể thay câu mẫu bằng câu tự viết:

```powershell
.venv/Scripts/python.exe -X utf8 scripts/demo_preprocessing.py --case normalize --text 'Pin &amp;amp; sạc 👩‍💻!!!'
.venv/Scripts/python.exe -X utf8 scripts/demo_preprocessing.py --case clauses --text 'Pin tốt nhưng màn hình hơi mờ.'
.venv/Scripts/python.exe -X utf8 scripts/demo_preprocessing.py --case copy --text 'abcdef' --description 'abcde'
```

Trong phần in bằng `repr`, `\u200d` là cách Python hiển thị ký tự ZWJ đang được giữ. Đầu ra `a  b` của ví dụ `a \x00 b` có hai khoảng trắng đúng theo thứ tự đặc tả: gộp whitespace trước, rồi mới bỏ ký tự điều khiển. Không gộp lần nữa sau bước 3.
