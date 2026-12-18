# Bàn giao local D05 — Minh (SV2)

**Ngày ban đầu:** 06/11/2026 · **Cập nhật:** 07/11/2026 · **Nhánh:** `feature/shared-text-preprocessing` · **Hợp đồng:** 4.2.0.

**Trạng thái hiện hành:** D-66 sửa lỗi emoji ở cầu nối Python/Java và thay cache đang dùng. Kết quả trước sửa Unicode trong `validation.json`, `review_validation.json` và `review_cache_check.json` giữ giá trị lịch sử, không đủ để xác nhận đầu ra Unicode hiện hành. Bằng chứng mới nằm trong mục 5.

D05 đủ điều kiện nghiệm thu local: code, tài nguyên đã ghim, cache riêng tư và các kiểm bắt buộc đã qua. Hồ sơ này chỉ xác nhận kiểm local. Chưa push, chưa có CI, PR hoặc merge cho thay đổi D05. G0/G1 và phần việc khác giữ trạng thái tại [PROJECT_STATUS](../../docs/PROJECT_STATUS.md).

## 1. Phạm vi và bằng chứng

| Hạng mục | Bằng chứng |
|---|---|
| Chuẩn hóa, thanh điệu, đường xử lý theo backbone | `src/reviewtrust/text/normalize.py`, `units.py`; test tự viết |
| Cửa sổ, whole-word truncation, half-up, coverage | `text/windows.py`; test thường và ba tokenizer thật |
| Containment và mệnh đề/offset | `copy_signal.py`, `clauses.py`; kiểm entity, NFD, nhiều khoảng trắng và xuống dòng |
| Java và cache | `segment.py`, `presegment.py`, `scripts/presegment.py`; marker `java` dùng câu tự viết |
| Nguồn, số dòng và đọc lại cache hiện hành | [unicode_cache_validation.json](unicode_cache_validation.json); lần ban đầu ở `cache_validation.json` |
| Ba tokenizer ghim revision | [tokenizer_smoke.json](tokenizer_smoke.json), `tests/test_text_tokenizers.py`; chỉ câu tự viết |
| Kiểm toàn repo | [validation.json](validation.json); phân biệt đạt, skip và deselect |
| Rà Markdown | Đã kiểm trong [final_validation.json](final_validation.json) |

Cache gồm 23.181 dòng: 14.284 ViSpamReviews Train, 7.785 UIT Train và 1.112 UIT Dev. Toàn bộ 37.465 trường đã đọc lại khớp. Có 24.792 đầu vào tách từ duy nhất và 0 trường rỗng sau bước 3. Số duy nhất chỉ phục vụ memo trong lượt tạo cache, không thay số dòng chính thức. Kiểm mệnh đề trên 23.181 review tạo 97.356 mệnh đề có chữ cái.

SHA-256 cache hiện hành sau D-66: `26fe98281b0c560bcea626a4ce7b3e1e91f214001cb6c0de893269dfbed2e518`. Hash cache ban đầu nằm trong snapshot `cache_validation.json`.

Mọi hash nguồn ở DATA_SPEC §2/§13.1 đã khớp trước khi xử lý. ViSpamReviews ở commit `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4`; UIT ở commit `0a503883101dd6ead3c55a4c4a3e382d35981c6a`. Chỉ kiểm byte của nguồn held-out. Không tiền xử lý ViSpamReviews Dev/Test, UIT Test hoặc Live. Không đọc hoặc hiển thị nhãn Eval/Anchor, không chạy huấn luyện hay đánh giá mô hình.

## 2. Artifact và cách dùng lại

- Cache riêng tư: `data/interim/segmented_v2.parquet`, kèm `.parquet.sha256`.
- Tài nguyên riêng tư: `models/vncorenlp/`, gồm jar 1.2 và hai model `wseg`.
- Nguồn/phiên bản/hash: `configs/text/segmenter.yaml`, `configs/text/tone_v1.yaml` và metadata trong Parquet.
- Tokenizer dùng kiểm local: `.cache/d05-tokenizers/`. Không tải trọng số backbone.
- Hướng dẫn chạy và API cho Huy: [PREPROCESSING_VI](../../docs/PREPROCESSING_VI.md).

PyArrow 26.0.1 đã cài từ wheel CPython 3.11 Windows. Wheel CPython 3.13 Linux cũng tải thành công để kiểm khả dụng. Đây chưa phải kiểm thực thi trên Kaggle. Các pin cũ và revision backbone giữ nguyên.

## 3. Giới hạn, lỗi đã gặp và việc tiếp theo

1. Pytest trên Windows in chẩn đoán `access violation` khi PyJNIus khởi tạo JVM. Test Java vẫn hoàn tất với mã thoát 0. Lượt cache ngoài pytest không in chẩn đoán này. Giữ nguyên pin và ghi hiện tượng, không coi chẩn đoán là test bị skip.
2. Bộ kiểm tokenizer bổ sung ban đầu gọi `build_inputs_with_special_tokens`, API không có trên tokenizer ViSoBERT trong bản Transformers đã ghim. Kiểm đã chuyển sang `num_special_tokens_to_add` và encode prefix. Fixture Unicode cũng được kéo dài để cả ba backbone tạo hơn bốn cửa sổ. Không đổi thuật toán để vượt test.
3. Ba manifest Eval/Swap/Anchor có trên máy giữ nguyên byte. Bốn fold manifest không có trong checkout này. Hồ sơ Week 5 giữ bằng chứng D04 lịch sử. Huy/nhóm cần khôi phục bản riêng tư đúng hash trước CV. D05 không tái tạo chúng.
4. Huy còn D07 và các việc theo kế hoạch. Số trường bước 3 không rỗng không phải kết luận `E(x)` theo tokenizer hoặc phân bố coverage của D07/G1.
5. Minh có thể bàn giao code/cache để review. Lượt này không mở A03, baseline, huấn luyện hoặc ứng dụng. Chỉ push/merge khi có yêu cầu riêng.

Kết quả cuối cùng: `ruff check .` qua; `mypy src` qua trên 34 tệp nguồn; `pytest` có 133 test đạt, 0 skip. `pytest -m java` có 1 test đạt, 0 skip, 132 test không được chọn. Validator tài liệu có 582 kiểm đạt, 0 lỗi. `git diff --check` qua. Chi tiết nằm trong `validation.json`.

Không dùng bằng chứng D05 để đóng việc của Huy hoặc gate của nhóm. Chưa phát hiện mâu thuẫn tài liệu hiện hành còn chưa xử lý trong phạm vi D05. Giới hạn môi trường và các snapshot lịch sử được phân biệt trong `DOC_REVIEW.md`.

## 4. Rà soát D-65 ngày 07/11/2026 — trước sửa Unicode

Đợt rà soát tìm thấy bốn lỗi ở đường cấu hình và đã sửa theo D-65:

| Lỗi | Sửa và test |
|---|---|
| Cấu hình thiếu một hash model hoặc ghi sai thứ tự xử lý vẫn được chấp nhận | Kiểm đủ ba tài nguyên, định dạng hash và thứ tự mà code thực thi; từ chối trước Java/đọc cache |
| Bảng thanh điệu cache theo đường dẫn có thể trả nội dung cũ sau khi tệp đổi | Cache theo byte. Test đổi nội dung ở cùng đường dẫn và kiểm hash sai |
| Lượt tạo cache dùng bảng mặc định thay cho bảng được xác minh bởi cấu hình đã chọn | Dùng `Segmenter.normalize_tone` trong tạo cache và chuẩn bị PhoBERT; test đường cấu hình riêng |
| Chuyển config sang cây artifact khác vẫn tìm tài nguyên theo vị trí cài package | Tính đường dẫn từ gốc artifact có `configs/text/`; test cây tài nguyên tách khỏi vị trí cài wheel |

Kiểm đối chiếu chuẩn hóa/offset qua 16.953 ca HTML/Unicode tự viết không phát hiện sai lệch. Test tích hợp corpus giả đủ 23.181 dòng xác nhận ba split, khóa cache, phương thức chuẩn hóa theo cấu hình và lỗi khi hỏi khóa held-out. Các test này không dùng corpus hoặc nhãn thật.

Cache thật ngày 06/11 dùng cấu hình và bảng mặc định hợp lệ. Các sửa trên không đổi tài nguyên hoặc profile v2. Giữ cache và snapshot cũ. Hash được kiểm lại trong [review_validation.json](review_validation.json), cùng kết quả kiểm toàn repo mới. Đây là bằng chứng local, chưa phải CI hoặc merge.

Kết quả ngày 07/11: 142 test toàn repo đạt, 0 skip; nhóm Java có 1 test đạt, 0 skip và 141 test không được chọn. Ruff, mypy và 584 kiểm tài liệu đều qua. Kiểm nguồn, hash cache/tài nguyên và đọc cache bằng code đã sửa cũng qua; chi tiết trong `review_cache_check.json`. Cache vẫn có 23.181 dòng và cùng SHA-256 ban đầu. Chẩn đoán JVM Windows vẫn xuất hiện khi pytest khởi tạo Java, dù test kết thúc thành công.

## 5. Sửa Unicode và demo trực tiếp — D-66, ngày 07/11/2026

Demo tự viết phát hiện `java.lang.String(text)` trong bridge đang ghim làm mất phần cao của code point ngoài BMP. Ví dụ `👩‍💻` thành U+F469/U+200D/U+F4BB. Đây là lỗi thực tế mà test trước chưa kiểm ở đầu ra Java. Đã sửa cách tạo Java String bằng byte UTF-8 và bổ sung regression test thật với emoji, ZWJ, ký hiệu âm nhạc và chữ CJK ngoài BMP. Các phụ thuộc và tài nguyên upstream giữ pin cũ.

Wrapper chuyển thành `segmenter_v2`, có `bridge_version=utf8_java_string_v1` trong config và metadata cache. Bộ đọc từ chối cache dùng bridge cũ. Cache ban đầu, sidecar và config được giữ ở `data/interim/archive/`; cache đang dùng được tạo lại đúng ba split D05 sau khi kiểm hash nguồn.

Kiểm cả 37.465 trường với văn bản nguồn được phép cho thấy 4.317 trường có code point ngoài BMP. Bản sửa thay đúng 4.317 trường: 1.648 review và 2.669 mô tả. Cache mới có 0 sai lệch chuỗi code point ngoài BMP hoặc số ký tự ZWJ. Kết quả chỉ là số tổng hợp, không có văn bản hoặc row ID trong Git.

- [unicode_cache_validation.json](unicode_cache_validation.json): tạo cache, nguồn và đọc lại 23.181 dòng.
- [unicode_integrity_check.json](unicode_integrity_check.json): kiểm Unicode và số trường đổi so với archive.
- [demo_validation.json](demo_validation.json): kiểm toàn repo và demo sau sửa Unicode.
- `scripts/demo_preprocessing.py`: ví dụ tự viết, có thể chọn ca hoặc nhập câu tự viết. Cách chạy ở mục 6 của hướng dẫn tiền xử lý.

Kết quả sau D-66: 143 test toàn repo đạt, 0 skip; nhóm Java có 2 test đạt, 0 skip. Ruff, mypy, demo có Java và 588 kiểm tài liệu đều qua. Kiểm diff không có lỗi whitespace. Chẩn đoán JVM Windows trong pytest vẫn được ghi trong bằng chứng; demo Java chạy ngoài pytest kết thúc bình thường.

## 6. Rà cuối và xác nhận hoàn thành — ngày 07/11/2026

Minh xác nhận D05 hoàn thành và yêu cầu rà lỗi nghiêm trọng thêm một lần. Lượt này không phát hiện lỗi nghiêm trọng mới trong phạm vi logic, dữ liệu và artifact đã kiểm. Không đổi code xử lý, profile hoặc cache.

Đã build wheel hiện tại, cài bằng `--no-deps --no-index --target` vào thư mục tạm tách biệt và dùng Python `-I` để tránh import nhầm `src/`. Các kiểm sau đều qua:

- Wheel có đúng các tệp Python hiện hành, không có module cũ, corpus hoặc trọng số.
- Package đã cài đọc config ngoài package, chạy Java giữ đúng Unicode và dùng đúng đường xử lý theo backbone.
- Hash nguồn khớp; cache có đúng 23.181 khóa của ba split được phép, có trường mô tả cho toàn bộ ViSpamReviews Train.
- Bản cache Unicode cũ bị từ chối dù cung cấp đúng hash của bản cũ.
- Kiểm đối chiếu chuẩn hóa/offset tiếp tục qua 16.953 ca tự viết.

Bằng chứng: [final_artifact_audit.json](final_artifact_audit.json) và [final_validation.json](final_validation.json). Đây là kiểm wheel trên Python 3.11 Windows hiện tại, chưa phải kiểm thực thi Kaggle, Linux hoặc CI. Giới hạn về đường dẫn config tường minh khi dùng wheel, chẩn đoán JVM Windows và fold file riêng tư vẫn theo hướng dẫn hiện hành. Không bắt đầu task tiếp theo, push hoặc merge trong lượt rà này.

Kiểm cuối lượt nghiệm thu: 143 test đạt, 0 skip; Java riêng có 2 test đạt, 0 skip. Ruff, mypy, demo Java và 590 kiểm tài liệu đều qua. Không có lỗi whitespace trong diff. D05 giữ trạng thái hoàn thành local theo xác nhận của Minh.
