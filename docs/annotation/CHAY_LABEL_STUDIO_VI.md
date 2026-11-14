# Chạy Label Studio trên máy Huy

VietTrust 4.2.0 · Cập nhật 10/11/2026 · Windows · Label Studio **1.23.2**.

Tài liệu này dùng **Command Prompt (CMD) trong Terminal của VS Code**. Môi trường `.venv-ls` đã cài trên máy Huy. Năm câu thử Week 5 đã gán, export và nhập lại thành công; mở lại ứng dụng không cần gán lại.

Trạng thái triển khai và các bước còn chờ được tổng hợp trong [PROJECT_STATUS](../PROJECT_STATUS.md). Giao diện gọn đã kiểm riêng; việc áp dụng vào project thử Week 5 của Huy chưa được xác nhận. Project calib Week 6 dưới đây dùng giao diện gọn từ bundle riêng.

**Calib Week 6 của Huy:** project riêng ID 2 đã có đúng 50 task với giao diện gọn, chưa có nhãn lúc chuẩn bị ngày 07/11/2026. Chạy lệnh khởi động ở mục 1, sau đó mở [project calib SV1](http://127.0.0.1:8081/projects/2/data?labeling=1). Không import lại task và không dùng project thử Week 5 cho lượt này. [Hướng dẫn Week 6 mục 2](../WEEK6_HUY_VI.md#2-huy-tự-hoàn-thành-a03) có lệnh CMD tương ứng.

**Kết quả sau gán, 07/11/2026:** export `week6_calib_export.SV1.json` đã nhập đủ 50 câu thành `data/annotations/calib.SV1.jsonl`. [Agreement](../../reproducibility/agreement.md) ghi cả hai người đạt ngưỡng, không cần gán lại calib. Thảo luận khác biệt và tiến độ dev được theo dõi riêng trong PROJECT_STATUS.

**Dev A04, kiểm 10/11/2026:** đã nhập nhãn Huy tự gán trong Excel vào ba project hiện có: [aspect ID 3](http://127.0.0.1:8081/projects/3/data?labeling=1), [type ID 4](http://127.0.0.1:8081/projects/4/data?labeling=1), [match ID 5](http://127.0.0.1:8081/projects/5/data?labeling=1). Số task hoàn tất lần lượt 84/84, 10/10 và 168/168. Các JSONL cuối đã qua importer. Mở để xem nhãn đã nhập; không tạo lại project hoặc import lại task. Lượt SV1 đã xong. Cập nhật 14/11: nhãn SV2 đã kiểm và lưu JSONL riêng, agreement đã tính; chưa nhập SV2 vào database SV1. Sau đó Huy xác nhận hai người thống nhất dùng SV1; bộ adjudicated đã lưu JSONL riêng và A04 hoàn tất. Database vẫn giữ lượt SV1 độc lập; xem [hướng dẫn A04](../WEEK6_HUY_VI.md#3-bắt-đầu-a04).

## 1. Mở lại hằng ngày

1. Trong VS Code, chọn **Terminal → New Terminal**. Chọn profile **Command Prompt** ở mũi tên cạnh nút **+** của Terminal. Nếu Terminal hiện tại đang dùng PowerShell, mở một Terminal Command Prompt mới.
2. Chạy lần lượt các dòng dưới đây. Chỉ sao chép nội dung trong khối lệnh; không thêm dấu nhắc `(.venv) D:\...>`.

```bat
cd /d "D:\TAI_LIEU_HCMUS_K24\Năm 3 - Kì 1\Nhập môn học máy\Project-ML\reviewtrust-vn"
set "LABEL_STUDIO_BASE_DATA_DIR=%CD%\data\annotations\labelstudio\huy-week5"
set "LABEL_STUDIO_HOST=http://127.0.0.1:8081"
set "DEBUG=false"
set "COLLECT_ANALYTICS=false"
".venv-ls\Scripts\label-studio.exe" start --no-browser --internal-host 127.0.0.1 --port 8081
```

3. Đợi Terminal hiện dòng sau:

```text
Starting development server at http://127.0.0.1:8081/
```

4. Giữ Terminal này mở. Mở Chrome hoặc Edge và truy cập [http://127.0.0.1:8081/](http://127.0.0.1:8081/).
5. Nếu được yêu cầu, đăng nhập bằng tài khoản local đã dùng trước đó. Trong danh sách Projects, mở **VietTrust - Week 5 - Huy smoke**.

Khi server đang chạy, Terminal không trả về dấu nhắc để gõ lệnh mới. Đây là trạng thái bình thường. Nếu cần chạy lệnh khác, mở **Terminal mới**.

Không cần activate `.venv-ls`: lệnh trên gọi trực tiếp file `.exe` của môi trường đó. Dù dấu nhắc đang có `(.venv)`, lệnh vẫn dùng Label Studio trong `.venv-ls`.

## 2. Các đường dẫn cần nhớ

| Mục | Đường dẫn hoặc giá trị |
|---|---|
| Trang mở ứng dụng | `http://127.0.0.1:8081/` |
| Môi trường chạy Label Studio | `.venv-ls` |
| Thư mục dữ liệu ứng dụng của Huy | `data/annotations/labelstudio/huy-week5` |
| Database chứa project, task và nhãn | `data/annotations/labelstudio/huy-week5/label_studio.sqlite3` |
| Giao diện gọn hiện hành | `data/annotations/labelstudio/week5_compact.SV1/label_config.xml` |
| Bundle của lượt thử giao diện trước | `data/annotations/labelstudio/week5_ui.SV1` |
| Nơi lưu JSON export và JSONL của dự án | `data/annotations/` |

Label Studio dùng thư mục dữ liệu để lưu trạng thái ứng dụng; biến `LABEL_STUDIO_BASE_DATA_DIR` chọn thư mục này. Lệnh mở lại ở mục 1 giữ nguyên thư mục của Huy. Tham khảo [tài liệu khởi động chính thức](https://labelstud.io/guide/start).

**Nếu mở ra không thấy project cũ:** kiểm tra lại dòng `Database and media directory` trong Terminal trước khi tạo tài khoản hoặc project khác. Dòng đó phải trỏ đến thư mục `huy-week5` ở bảng trên. Chạy với thư mục khác có thể mở một database khác, dù dữ liệu cũ vẫn còn.

Giữ nguyên thư mục `huy-week5`. Các thư mục `week5_ui.SV1` và `week5_compact.SV1` là bundle cấu hình/task để kiểm và nhập nhãn; chúng không thay thế database ứng dụng.

## 3. Áp dụng giao diện gọn mới

Chỉ cần làm khi project chưa dùng bản gọn. Hai bundle `week5_ui.SV1` và `week5_compact.SV1` của lượt thử này có cùng task, ánh xạ và định dạng `guided_v2`.

1. Mở project **VietTrust - Week 5 - Huy smoke**.
2. Chọn **Settings → Labeling Interface**.
3. Trong VS Code, mở file dưới đây. Có thể nhấn **Ctrl+P**, dán đường dẫn rồi Enter:

```text
data/annotations/labelstudio/week5_compact.SV1/label_config.xml
```

4. Trong file XML, nhấn **Ctrl+A → Ctrl+C**.
5. Quay lại ô cấu hình giao diện của Label Studio. Nhấn **Ctrl+A → Ctrl+V** để thay toàn bộ XML, rồi bấm **Save**.
6. Trở lại bảng task và mở một task để xem. Ở cửa sổ đủ rộng, phần đọc bình luận và phần chọn nhãn nằm cạnh nhau; ở cửa sổ hẹp, hai phần xếp dọc.

**Giữ các task và annotation đã có. Không import lại `tasks.json`, không cần gán lại năm câu đã hoàn tất.** Việc tương thích này chỉ áp dụng cho hai bundle `guided_v2` nêu trên; chuyển từ bảng 30 nhãn `pairs_v1` cần theo quy trình riêng trong [hướng dẫn công cụ A02](CONG_CU_GAN_NHAN.md).

Không sửa nội dung XML, `tasks.json` hoặc `items.json` bên trong bundle đã xuất. Công cụ nhập nhãn kiểm hash và ánh xạ của bundle.

## 4. Thao tác gán nhãn với bản gọn

1. Đọc bình luận. Công cụ **Đánh dấu** được bật sẵn khi mở giao diện; kéo chuột để chọn đoạn chứa ý kiến. Nếu trước đó đã tắt công cụ, bấm **Đánh dấu** để bật lại.
2. Bấm vào đoạn đã đánh dấu để chọn vùng cần gán. Mở menu và chọn **khía cạnh → cảm xúc**, ví dụ **Pin → Tích cực**.
3. Với nhiều ý kiến, chọn từng đoạn và gán nhãn riêng. Nếu cùng một đoạn có nhiều cặp hợp lệ, chọn từng cặp cụ thể trong menu.
4. Nếu cần ghi chú, nhập vào ô ghi chú rồi nhấn **Enter** để thêm. Muốn sửa ghi chú đã thêm, dùng biểu tượng sửa và bấm **Save**.
5. Kiểm tra đoạn và nhãn, rồi bấm **Submit**. Khi sửa annotation đã lưu, bấm nút lưu/cập nhật mà giao diện hiển thị.

Nếu bình luận không có ý kiến thuộc các khía cạnh của hướng dẫn, để trống đoạn và nhãn rồi **Submit**. Không dùng **Skip** thay cho trường hợp không có cặp.

Nếu không thấy menu, bấm lại vùng đã đánh dấu. Nếu Submit báo thiếu nhãn, kiểm tra từng vùng và thêm cặp khía cạnh/cảm xúc cho vùng đó. Chỉ tạo vùng có thể gán nhãn theo [hướng dẫn gán nhãn](HUONG_DAN_GAN_NHAN.md).

## 5. Export và kiểm tra kết quả

**Lượt Week 5 cũ đã xong:** JSON nguồn là `data/annotations/week5-guided-ui-export.SV1.json.json`; JSONL đã kiểm là `data/annotations/week5-guided-smoke.SV1.jsonl`. Giữ nguyên hai file. Đuôi `.json.json` là tên thực tế đã được dùng, không phải yêu cầu đặt tên cho lượt sau.

Nếu có một lượt export mới cần lưu hoặc kiểm lại:

1. Trở về bảng task của project. Bảo đảm mọi task cần xuất đã **Submit**, không chỉ lưu nháp.
2. Bấm **Export**, chọn **JSON đầy đủ** có dữ liệu task và annotation. Không chọn **JSON_MIN**: importer của dự án cần cả dữ liệu task. Xem phần định dạng trong [tài liệu export chính thức](https://labelstud.io/guide/export).
3. Lưu file vào `data/annotations/` với tên mới, ví dụ `week5-compact-ui-export.SV1.r2.json`. Trong File Explorer, bật **View → Show → File name extensions** để kiểm tên và đuôi thực tế.
4. Nếu có tùy chọn chỉ xuất task có annotation, bỏ chọn khi cần kiểm đủ năm task, bao gồm task đã Submit với kết quả rỗng.
5. Để kiểm một export mới từ lượt năm câu dùng bản gọn, mở **Terminal CMD mới** tại thư mục gốc repo rồi chạy:

```bat
".venv\Scripts\python.exe" -X utf8 -I scripts/annotation_import.py --task aspect --subset calib --annotator SV1 --data data --bundle data/annotations/labelstudio/week5_compact.SV1 --input data/annotations/week5-compact-ui-export.SV1.r2.json --output data/annotations/week5-compact-smoke.SV1.r2.jsonl --offset-unit codepoint
```

Thay `--input` bằng đúng tên file vừa tải. Nếu `--output` đã tồn tại, dùng tên mới cho lượt mới; công cụ không ghi đè nhãn cũ. Export từ bundle khác phải dùng đúng bundle tương ứng. Không áp dụng lệnh của năm câu thử cho lượt gán nhãn corpus.

Kết quả mong đợi của lượt thử đủ năm câu:

```text
Import complete: 5 records.
```

Lệnh thực tế còn in đường dẫn nhãn riêng tư sau thông báo này. Lệnh chỉ kiểm định dạng, task, cặp nhãn và offset; nó không chứng minh chất lượng gán nhãn corpus. UI 1.23.2 của máy này đã kiểm dùng `codepoint`; giữ cờ `--offset-unit codepoint`.

## 6. Dừng và mở lại an toàn

1. Submit hoặc lưu các thay đổi đang làm. Nếu cần giữ một bản export, thực hiện mục 5 trước khi dừng.
2. Bấm vào Terminal đang chạy server và nhấn **Ctrl+C**. Trên Windows, thông báo server có thể ghi **CTRL-BREAK**; có thể dùng **Ctrl+Break** nếu bàn phím hỗ trợ.
3. Đợi server dừng và Terminal trở về dấu nhắc. Sau đó có thể đóng tab trình duyệt và Terminal.
4. Lần sau chạy lại toàn bộ khối lệnh ở mục 1. Các biến `set` chỉ áp dụng trong Terminal hiện tại.

Đóng tab trình duyệt không dừng server. Dừng server giữ các annotation đã lưu trong database. Nếu cần sao lưu, sau khi server đã dừng, sao chép toàn bộ thư mục `huy-week5` vào nơi lưu riêng tư; giữ cả JSON export và các bundle liên quan.

## 7. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `'Set-Location' is not recognized` hoặc lỗi khi gõ `$env:...` | Đó là cú pháp PowerShell. Trong CMD, dùng nguyên khối lệnh `cd /d` và `set` ở mục 1. |
| Terminal PowerShell báo lỗi với `set "..."` | Mở profile **Command Prompt**, rồi chạy lại mục 1. |
| `'.venv-ls' is not recognized` | Dùng dấu gạch chéo ngược và dấu ngoặc kép: `".venv-ls\Scripts\label-studio.exe"`. Kiểm tra đang đứng đúng thư mục repo. |
| `The system cannot find the path specified` | Chạy lại dòng `cd /d` ở mục 1. Dùng `dir ".venv-ls\Scripts\label-studio.exe"` để kiểm file; nếu môi trường chưa có, xem mục 8. |
| `ERR_CONNECTION_REFUSED` | Kiểm Terminal còn chạy và đã hiện dòng khởi động thành công chưa. Mở đúng `http://127.0.0.1:8081/` bằng Chrome/Edge; nếu trang được mở trước khi server sẵn sàng, tải lại. |
| VS Code báo `Failed to Load Page` | Thử cùng URL bằng Chrome/Edge. Nếu trình duyệt ngoài cũng không vào được, kiểm trạng thái server và cổng. |
| Không thấy project/annotation cũ | Kiểm tài khoản đăng nhập và `Database and media directory`. Giữ đường dẫn `huy-week5`; chưa xóa database hoặc tạo lại project. |
| Báo cổng 8081 đang được dùng | Kiểm tab Label Studio và các Terminal đang chạy. Nếu đúng server cũ, dùng lại. Nếu là ứng dụng khác, đổi cổng theo hướng dẫn ngay dưới bảng. |
| Hiện `.env not found`, cảnh báo `SECRET_KEY` hoặc `development server` | Các dòng này đã xuất hiện trong lượt khởi động thành công của máy Huy. Kiểm dòng khởi động server và khả năng mở trang; nếu có traceback hoặc tiến trình dừng, xử lý lỗi đó trước. |
| UI vẫn nhiều chữ như bản cũ | Kiểm đã dán đúng `week5_compact.SV1/label_config.xml`, bấm Save rồi mở lại task. |
| Import báo thất bại | Kiểm tên file thực tế, JSON đầy đủ, đủ task đã Submit, đúng bundle, `codepoint` và tên output chưa tồn tại. Không sửa văn bản, offset hoặc hash để ép qua kiểm. |

Nếu cần dùng cổng khác, ví dụ **8082**, giữ nguyên thư mục dữ liệu ở mục 1 và thay hai dòng liên quan:

```bat
set "LABEL_STUDIO_HOST=http://127.0.0.1:8082"
".venv-ls\Scripts\label-studio.exe" start --no-browser --internal-host 127.0.0.1 --port 8082
```

Sau đó mở `http://127.0.0.1:8082/`. Không khởi động hai server cùng lúc trên database `huy-week5`.

## 8. Chỉ khi máy chưa có môi trường Label Studio

Máy Huy hiện đã có `.venv-ls`; bỏ qua mục này khi file `.venv-ls\Scripts\label-studio.exe` còn tồn tại. Các lệnh sau dành cho máy mới có Python Launcher và Python 3.11, chạy trong CMD tại thư mục gốc repo:

```bat
py -3.11 --version
py -3.11 -m venv .venv-ls
".venv-ls\Scripts\python.exe" -m pip install "label-studio==1.23.2"
".venv-ls\Scripts\python.exe" -m pip check
```

Nếu lệnh đầu không tìm thấy Python 3.11, cài Python 3.11 trước khi tiếp tục. Không cài Label Studio vào `.venv` nghiên cứu. Sau khi cài xong, quay lại mục 1. Tạo môi trường chỉ cài phần mềm; máy mới muốn có project/nhãn cũ cần bản sao lưu thư mục dữ liệu riêng tư.

## 9. Phạm vi và tài liệu liên quan

Tài liệu này hướng dẫn mở lại project thử trên máy Huy. Năm câu tự viết chỉ kiểm công cụ; 50 bình luận hiệu chỉnh A03 và các lượt gán nhãn tiếp theo có bundle riêng. Mỗi người giữ project, tài khoản và nhãn riêng khi gán độc lập.

Database, task, ánh xạ và nhãn nằm trong `data/` và được Git bỏ qua. Giữ chúng riêng tư; không đưa văn bản hoặc nhãn corpus vào commit, log hay ảnh chụp.

- [Công cụ A02: tạo bundle, import nhãn và các điều kiện mở tập](CONG_CU_GAN_NHAN.md).
- [Quy tắc chọn đoạn, khía cạnh và cảm xúc](HUONG_DAN_GAN_NHAN.md).
- [Bằng chứng Week 5 của Huy](../../reproducibility/week5/README.md).

Phiên bản cài trên máy và các cờ khởi động đã được đối chiếu với package 1.23.2. Hai trang tài liệu chính thức được dẫn ở trên là tài liệu đang cập nhật; khi đổi phiên bản ứng dụng, kiểm lại quy trình bằng các câu tự viết trước khi dùng với corpus.
