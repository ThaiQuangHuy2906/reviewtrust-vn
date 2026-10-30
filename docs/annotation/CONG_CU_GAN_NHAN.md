# Công cụ gán nhãn local — A02

VietTrust 4.2.0 · Cập nhật 30/10/2026. Công cụ này chuẩn bị dữ liệu theo [hướng dẫn gán nhãn](HUONG_DAN_GAN_NHAN.md). Nó không thay hai thành viên gán nhãn thật.

**Trạng thái A02: hoàn thành trên bản local ngày 30/10/2026.** Minh đã gán năm câu tự viết trong UI; tệp export nguyên vẹn đã nhập thành công năm bản ghi sau bản sửa đơn vị offset D-55. Emoji, NFD, hai cặp và câu không có span đều qua kiểm tra; 42 test local xanh. Bằng chứng ở `reproducibility/week4/annotation_smoke.json`. Mục 2 dưới đây là quy trình tái kiểm; Huy nên thử trên bản local riêng trước khi bắt đầu gán nhãn độc lập. Xem CI hiện hành ở PR `feature/local-annotation-workflow` trước khi merge.

## 1. Hai môi trường riêng

Môi trường `.venv` dùng Python 3.11 và phụ thuộc của package. `.venv-ls` chỉ dùng cho Label Studio 1.23.2, vì bộ phụ thuộc của ứng dụng này khác môi trường nghiên cứu.

Sau khi tạo môi trường Python 3.11 trên máy mới, cài package:

```powershell
.venv/Scripts/python.exe -m pip install -r requirements.lock -e ".[ml,serve,dev]" --only-binary=:all: --no-binary=py-vncorenlp
```

Ngoại lệ gói nguồn chỉ áp dụng cho `py_vncorenlp==0.1.4`, theo quyết định D-53. Giữ các bản ghim còn lại. Java và mô hình segmenter thuộc D05; A02 không chạy tách từ.

Tạo môi trường Label Studio bằng Python 3.11, rồi cài:

```powershell
.venv-ls/Scripts/python.exe -m pip install label-studio==1.23.2
$env:LABEL_STUDIO_BASE_DATA_DIR = Join-Path (Get-Location) 'data/annotations/labelstudio/minh'
$env:DEBUG = 'false'
$env:COLLECT_ANALYTICS = 'false'
.venv-ls/Scripts/label-studio.exe start --no-browser --internal-host 127.0.0.1 --port 8080
```

Mở `http://127.0.0.1:8080` trên trình duyệt của mình. Mỗi người dùng một bản local và thư mục dữ liệu riêng; không dùng chung project để gán nhãn độc lập. `DEBUG=false` tránh giá trị `DEBUG=release` kế thừa từ môi trường máy này, vốn không hợp lệ với Label Studio.

## 2. Kiểm công cụ bằng năm câu tự viết

Chạy từ thư mục gốc repo:

```powershell
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task aspect --subset calib --annotator SV2 --data data --smoke --output data/annotations/labelstudio/aspect_smoke_v2.SV2
```

Nếu bundle đã tồn tại, dùng bundle đó để thử; công cụ sẽ không ghi đè. Các bundle `_v2` chuẩn bị trên checkout này có ô ghi chú hiện hành; bản đầu giữ lại để đối chiếu thử API. Một lượt thử mới dùng tên thư mục khác qua `--output`.

Trong Label Studio:

1. Tạo project riêng cho kiểm công cụ.
2. Dùng nội dung `label_config.xml` của bundle trong phần cấu hình giao diện.
3. Import `tasks.json` trong cùng bundle. Không import `items.json`.
4. Gán năm câu tự viết: thử span sau emoji, văn bản NFD, nhiều span/cặp và một câu không có cặp. Giữ nguyên văn bản.
5. Export định dạng JSON đầy đủ, có dữ liệu task; không chọn JSON_MIN. Lưu tệp trong `data/annotations/`.

Các lựa chọn để kiểm công cụ (đều là câu tự viết):

| Câu | Đoạn cần chọn | Nhãn |
|---|---|---|
| `Pin 😍 trâu.` | `trâu` | `BATTERY#POSITIVE` |
| Câu `Màn hình đẹp.` đang lưu ở dạng NFD | Chọn toàn câu đúng như hiển thị, giữ nguyên văn bản | `SCREEN#POSITIVE` |
| `Pin bền, giá cao.` | `Pin bền`; `giá cao` | `BATTERY#POSITIVE`; `PRICE#NEGATIVE` |
| `Máy không nóng.` | `không nóng` | `PERFORMANCE#POSITIVE` |
| `...` | Không chọn span; vẫn bấm Submit, không bấm Skip | Không có cặp |

Thử nhập một ghi chú ngắn vào ô ghi chú để kiểm nó được giữ lại. Mỗi câu chỉ lưu một annotation hoàn tất.

Nhập kết quả:

```powershell
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_import.py --task aspect --subset calib --annotator SV2 --data data --bundle data/annotations/labelstudio/aspect_smoke_v2.SV2 --input data/annotations/smoke-ui-export.json --output data/annotations/smoke-ui.SV2.jsonl --offset-unit codepoint
```

Điều chỉnh `--bundle` nếu đã dùng tên lượt thử mới. Import kiểm đủ task, văn bản, cấu hình, giao diện và offset. Lệch dữ liệu hoặc một task có nhiều annotation độc lập thì báo lỗi. Tệp nhãn được ghi một lần; không dùng tệp API smoke làm đầu ra của lượt UI.

**Đơn vị nguồn phải khai báo đúng (D-55):** UI Label Studio 1.23.2 đã kiểm xuất code point; thêm `--offset-unit codepoint` cho các lượt nhập từ UI này. Nguồn khai báo UTF-16 dùng `--offset-unit utf16` (mặc định cũ). Importer không thử đơn vị khác khi kiểm span thất bại. Nếu dùng phiên bản/cấu hình khác, kiểm lại năm câu synthetic trước khi gán thật.

**Đủ để chốt A02 khi:** lượt UI xuất → gán → nhập trả `Import complete: 5 records`; tệp `data/annotations/smoke-ui.SV2.jsonl` có đủ năm bản ghi, span `trâu` là `[6, 10]`, câu NFD nhập không lỗi, câu thứ ba có hai cặp và câu cuối có `pairs: []`. Ghi ngày kiểm và kết quả UI vào `reproducibility/week4/annotation_smoke.json` sau khi kiểm thành công; trước đó giữ trạng thái pending. Nếu tên đầu ra đã tồn tại, dùng tên mới thay vì ghi đè.

Lượt thử này không đổi các cờ `completed` của Eval/Anchor. Gán 50 bình luận calib thật thuộc A03; gán dev thật thuộc A04, không phải điều kiện để đóng A02.

## 3. Chuẩn bị calib và dev

Các lệnh dưới chỉ chuẩn bị mục gán nhãn; không tính là đã thực hiện A03/A04:

```powershell
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task aspect --subset calib --annotator SV2 --data data --output data/annotations/labelstudio/aspect_calib_v2.SV2
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task aspect --subset dev --annotator SV2 --data data --output data/annotations/labelstudio/aspect_dev_v2.SV2
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task type --subset dev --annotator SV2 --data data --output data/annotations/labelstudio/type_dev_v2.SV2
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task match --subset dev --annotator SV2 --data data --output data/annotations/labelstudio/match_dev_v2.SV2
```

Lần lượt có 50, 84, 10 và 168 mục. Huy dùng `--annotator SV1` trên bản local của mình. Seed và cách rút calib nằm trong `configs/annotation.yaml`; hai người nhận cùng mẫu nhưng gán độc lập.

Với một tệp export thật, dùng cùng ba cờ task/subset/annotator khi import, cùng bundle gốc và `--input` trỏ đến tệp JSON của Label Studio; khai báo `--offset-unit codepoint` cho UI đã kiểm ở trên. Ví dụ kết quả aspect dev lưu mặc định tại `data/annotations/dev.SV2.jsonl`; match dev tại `match_dev.SV2.jsonl`; loại sản phẩm tại `products_dev.SV2.jsonl`.

Định dạng import tuân thủ guideline §8. Nhãn lưu offset code point trên văn bản gốc, không lưu văn bản review. Tệp ánh xạ và task gốc là riêng tư. Ô ghi chú tùy chọn dùng khi phân vân; để trống nếu không có ghi chú, không chép review vào đó. Tệp loại sản phẩm tách dev/test để không ghi đè hoặc trộn tập trước gate (D-52); giữ nguyên `product_index` 0–39. Tệp tổng hợp `products.<người>.jsonl` chỉ là bước ghép riêng tư về sau khi các tập tương ứng đã gán xong.

## 4. Bảo vệ tập và kiểm tra

- Export/import test cần tag `insight-freeze` là tổ tiên của HEAD. Lượt Live cần `design-freeze`. Thiếu gate thì dừng trước khi đọc văn bản.
- Không đổi tên tập để vượt gate. Lượt test và Live chưa được xuất trong tác vụ tuần 4.
- `exclude_eval_rows` chỉ tạo bản sao để hiển thị. Nó không xóa dòng khỏi benchmark. Mọi tập chưa gán xong luôn bị ẩn; tham số `subsets` có thể ẩn thêm tập đã gán xong. Khi cho phép xem lại tập đã hoàn tất, truyền trạng thái hoàn tất tường minh và `subsets=()`.
- Thiếu manifest hoặc hash sai thì bộ lọc dừng. Bốn fold manifest không được tạo bởi A02.
- Giữ mọi task, ánh xạ, nhãn và cơ sở dữ liệu Label Studio trong `data/`. Không đưa chúng lên Git, issue hoặc ảnh chụp.

```powershell
.venv/Scripts/python.exe -m ruff check .
.venv/Scripts/python.exe -m mypy src
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -X utf8 -I scripts/validate_docs.py .
```

Test synthetic và kiểm API máy chủ thật không thay thế lượt kiểm giao diện. Trạng thái bằng chứng được ghi trong `reproducibility/week4/`.
