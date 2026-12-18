# Công cụ gán nhãn local (A02 và hướng dẫn Label Studio)

VietTrust 4.2.0 · Cập nhật 18/12/2026. Công cụ này chuẩn bị, xuất và nhập dữ liệu theo [hướng dẫn gán nhãn](HUONG_DAN_GAN_NHAN.md). Hai thành viên tự gán nhãn; công cụ chỉ hỗ trợ thao tác, kiểm định dạng và tính đồng thuận.

**Trạng thái gán nhãn:** toàn bộ các vòng gán nhãn A02 (công cụ), A03 (hiệu chỉnh 50 câu), A04 (dev VietTrust-Eval, D-95), A05 (test VietTrust-Eval + VietTrust-Swap, 936 mục) và A06 (VietTrust-Live + VietTrust-Anchor, 382 mục) đã hoàn tất và khóa tại máy local theo D-120 trước sự kiện Test G4 ([agreement.md](../../reproducibility/agreement.md), [A05/A06 preflight](A05_A06_PREFLIGHT_VI.md)). Các lệnh bên dưới giữ nguyên cho mục đích kiểm chứng và tái lập.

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

### 2.1. Giao diện chọn từng khía cạnh và cảm xúc (D-59)

Tùy chọn `--aspect-interface guided_v2` tạo giao diện gọn D-60 với một công cụ đánh dấu và menu **khía cạnh → cảm xúc** cho từng đoạn. Ví dụ `Pin → Tích cực` xuất thành `BATTERY#POSITIVE`. Khi không truyền tùy chọn, CLI vẫn mặc định `pairs_v1` để giữ tương thích. Cách thao tác với bản gọn nằm ở mục 2.2 và mục 5 bên dưới.

**Huy đã hoàn thành lượt thử; không chạy lại để đóng Week 5.** Nếu cần kiểm trên máy mới hoặc sau khi đổi phiên bản Label Studio, dùng tên bundle và output chưa tồn tại. Ví dụ một lượt mới:

```powershell
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task aspect --subset calib --annotator SV1 --data data --smoke --aspect-interface guided_v2 --output data/annotations/labelstudio/aspect_smoke_guided.SV1.r2
```

Tạo project kiểm công cụ cho lượt mới, dùng XML và `tasks.json` của cùng bundle theo mục 2. Chỉ áp dụng trực tiếp XML mới vào project cũ khi hai bundle đã xác minh cùng task, ánh xạ và định dạng `guided_v2`, như trường hợp của Huy ở mục 2.2. Nếu project dùng `pairs_v1`, giữ project đó và tạo project mới; không trộn hai định dạng trong cùng export.

Sau khi gán năm câu và export JSON đầy đủ, nhập bằng đúng bundle của lượt mới:

```powershell
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_import.py --task aspect --subset calib --annotator SV1 --data data --bundle data/annotations/labelstudio/aspect_smoke_guided.SV1.r2 --input data/annotations/aspect_smoke_guided_export.SV1.r2.json --output data/annotations/aspect_smoke_guided.SV1.r2.jsonl --offset-unit codepoint
```

Thay `--input` bằng tên export thực tế; nếu các tên ví dụ đã tồn tại, dùng tên mới. Importer kiểm hash bundle, nối đoạn với menu theo ID vùng và kiểm offset trên văn bản gốc. JSONL giữ định dạng §8 của hướng dẫn 3.3.0. Không sửa XML hoặc sidecar của bundle đã xuất để vượt kiểm hash.

Bundle lịch sử `week5_ui.SV1` giữ giao diện ba bước D-59 và hash cũ; không tái tạo bundle đó bằng generator hiện hành. Bản gọn và bản D-59 cùng dùng `guided_v2`; bản cũ không có trường phiên bản vẫn được đọc theo `pairs_v1`.

### 2.2. Bản gọn để giảm cuộn (D-60)

**Khuyến nghị dùng cho lượt tiếp theo.** Bản gọn đặt bình luận và menu nhãn cạnh nhau ở cửa sổ rộng, xếp dọc khi hẹp. Công cụ đánh dấu được bật sẵn; khía cạnh và cảm xúc vẫn do người gán nhãn tự chọn. Ghi chú còn một dòng: nhấn Enter để thêm; muốn sửa thì bấm biểu tượng sửa và **Save**.

Bundle `data/annotations/labelstudio/week5_compact.SV1` đã được tạo riêng, giữ đúng năm task và ánh xạ cũ. Để áp dụng, mở **Settings → Labeling Interface**, dán toàn bộ `label_config.xml` của bundle này rồi Save. Giữ các task và annotation đã có; không import lần hai, không cần gán lại năm câu đã hoàn tất. Kết quả của bản gọn vẫn dùng hợp đồng `guided_v2`, gồm `evidence`, `pairs`, `note` và offset trên văn bản gốc.

- Kéo chuột để đánh dấu ý kiến; nếu menu chưa hiện, bấm đoạn vừa tô.
- Trong menu, mở khía cạnh rồi chọn cực. Bấm lại đoạn đã tô để sửa cặp.
- Phím **1** bật/tắt công cụ đánh dấu. Khi cần xóa đoạn, chọn đoạn rồi dùng **Delete selected region** trong phần chi tiết của Label Studio.
- Không có ý kiến thì để trống và Submit. Không dùng Skip.

Lượt UI của Huy đã nhập thành công năm bản ghi từ `data/annotations/week5-guided-ui-export.SV1.json.json`; tệp gốc và kết quả được giữ nguyên. Bằng chứng kỹ thuật: `reproducibility/week5/annotation_smoke.json`. Đây là kiểm công cụ, không thay vòng hiệu chỉnh chất lượng A03. Với annotation thật, chọn đủ cụm thể hiện ý kiến theo hướng dẫn, gồm từ chỉ khía cạnh khi có; không mặc định chỉ chọn tính từ.

Nếu xuất một lượt mới sau khi áp dụng bản gọn, dùng chính bundle `week5_compact.SV1` và tên tệp đầu ra mới khi import. Không sửa hay ghi đè bundle đã dùng cho lượt trước.

## 3. Chuẩn bị calib và dev

**Đối chiếu 14/11/2026:** file Minh gửi đã lưu ở `data/annotations/imports/calib-ui-export.SV2.json`. Import đủ 50 nhãn vào `data/annotations/calib.SV2.jsonl`; SHA-256 và toàn bộ agreement khớp hồ sơ A03. Bundle kiểm tra được tái tạo từ mẫu cố định, không phải bundle UI gốc. [Biên nhận](../../reproducibility/agreement/calib_sv2_receipt_20261114.json) ghi giới hạn và hash. File calib không chứa lượt dev A04. Sau đó Huy gửi thêm bốn file dev của Minh; đã kiểm đủ 84/168/10, aspect JSON và JSONL khớp nhau. [Agreement dev](../../reproducibility/agreement/dev_20261114.json) đã tính trước thống nhất. Sau đó Huy xác nhận hai người chọn bộ SV1; đã lưu riêng và kiểm bộ adjudicated, A04 hoàn tất theo [D-95](../../reproducibility/agreement/dev_adjudication_20261114.json). Các file nguồn nằm nguyên byte trong `data/annotations/imports/`, JSONL dùng làm việc nằm ở `data/annotations/`.

**Cập nhật Week 6, 10/11/2026:** calib SV1 đã nhập đủ 50 câu; [agreement](../../reproducibility/agreement.md) ghi cả hai người đạt ngưỡng F1 với nhãn UIT. Huy xác nhận đã thảo luận khác biệt, A03 hoàn tất. Lượt dev A04 của Huy đã nhập từ Excel vào Label Studio và kiểm đủ 84/168/10 bản ghi; bản cập nhật 14/11 phía trên thay trạng thái này. Công cụ vẫn dừng pending nếu thiếu một trong hai bộ nhãn.

Các lệnh dưới chỉ chuẩn bị mục gán nhãn; không tính là đã thực hiện A03/A04:

```powershell
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task aspect --subset calib --annotator SV2 --data data --aspect-interface guided_v2 --output data/annotations/labelstudio/aspect_calib_guided.SV2
.venv/Scripts/python.exe -X utf8 -I scripts/annotation_export.py --task aspect --subset dev --annotator SV2 --data data --aspect-interface guided_v2 --output data/annotations/labelstudio/aspect_dev_guided.SV2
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

Test synthetic và kiểm API máy chủ thật không thay thế lượt kiểm giao diện. Bằng chứng của Minh nằm trong `reproducibility/week4/`; bằng chứng của Huy nằm trong `reproducibility/week5/`. Các số test trong ghi chép có ngày giữ ý nghĩa của lần kiểm đó.

## 5. Chạy nhanh Label Studio bằng Windows CMD (VS Code)

Môi trường `.venv-ls` (Label Studio `1.23.2`) chạy độc lập với `.venv`. Chạy từ thư mục gốc repository trong Terminal **Command Prompt (CMD)** (thay `<user-dir>` bằng thư mục riêng tư của từng thành viên dưới `data\annotations\labelstudio\`, ví dụ `huy-week5` hoặc `minh`, và chọn cổng chưa dùng như `8080` hoặc `8081`):

```bat
set "LABEL_STUDIO_BASE_DATA_DIR=%CD%\data\annotations\labelstudio\<user-dir>"
set "LABEL_STUDIO_HOST=http://127.0.0.1:8081"
set "DEBUG=false"
set "COLLECT_ANALYTICS=false"
".venv-ls\Scripts\label-studio.exe" start --no-browser --internal-host 127.0.0.1 --port 8081
```

- Đợi dòng `Starting development server at http://127.0.0.1:8081/` rồi mở trình duyệt tới đúng địa chỉ đó; dùng `Ctrl+C` để dừng server an toàn.
- Kiểm tra dòng `Database and media directory` trong terminal trỏ đúng thư mục dữ liệu riêng tư; không chạy hai tiến trình cùng dùng một tệp `label_studio.sqlite3`.
- Khi xuất nhãn, chọn **Export → JSON** (định dạng đầy đủ, không chọn `JSON_MIN`), lưu vào `data/annotations/` dưới tên tệp mới và nhập bằng `scripts/annotation_import.py --offset-unit codepoint` với đúng bundle gốc.
- Không sửa `label_config.xml`, `tasks.json` hoặc `items.json` bên trong bundle đã xuất vì importer kiểm SHA-256 của bundle.
