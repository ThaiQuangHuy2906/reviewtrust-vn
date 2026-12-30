# VietTrust Web Presentation - Final Defense Edition

Bộ slide trình chiếu bảo vệ đồ án cuối kỳ môn Nhập môn Học Máy (FIT-HCMUS, lớp 24KHMT2, Thái Quang Huy & Nguyễn Văn Minh, GVHD: TS. Bùi Tiến Lên).

## 1. Cách mở trình chiếu nhanh

### Cách A: Khuyên dùng khi bảo vệ (hỗ trợ đồng bộ 2 cửa sổ Presenter Console qua `BroadcastChannel`)
Chạy tại thư mục `presentation\`:

```bat
OPEN-PRESENTATION.cmd
```

Hoặc bằng Node trực tiếp:

```bat
node tools\serve-offline.mjs
```

- Màn chiếu chính: `http://127.0.0.1:4173/`
- Màn hình thuyết trình (Presenter Console): `http://127.0.0.1:4173/?mode=presenter` (hoặc nhấn phím `P` từ màn chiếu chính)

### Cách B: Mở hoàn toàn offline không cần Node / không cần Internet
Mở trực tiếp file đơn tự chứa (toàn bộ font `Be Vietnam Pro`, `JetBrains Mono`, `KaTeX` CSS, dữ liệu và đầy đủ giấy phép SIL OFL 1.1 / MIT đã được nhúng sẵn):
- `deliverables\VietTrust-Presentation-Offline.html`

> Lưu ý: Một số trình duyệt chặn `BroadcastChannel` giữa hai tab mở qua `file://`. Khi cần đồng bộ Presenter Console hai màn hình, dùng Cách A (`serve-offline.mjs`).

## 2. Phím tắt chính

| Phím | Chức năng |
| --- | --- |
| `→` / `Space` / `PgDn` | Tiến bước (progressive reveal) hoặc sang slide sau |
| `←` / `PgUp` | Lùi bước hoặc về slide trước |
| `Shift + →` / `Shift + ←` | Chuyển thẳng sang slide sau / trước |
| `O` | Mở Tổng quan (16 Slide chính + 16 Phụ lục kỹ thuật A–P) |
| `V` | Mở Defense Navigator (tìm kiếm 31 câu hỏi phản biện Q&A, nhảy thẳng Slide & Phụ lục) |
| `L` | Mở kịch bản Live Demo 5 phút của Minh (5 bước đồng bộ với Slide 16) |
| `N` | Bật/tắt khung ghi chú 2 lớp (Lớp A: Kịch bản nói; Lớp B: Tài liệu tra cứu) |
| `P` | Mở Presenter Console đồng bộ hai màn hình (đồng hồ Huy / Minh & mẹo rút gọn) |
| `Backspace` | Quay về đúng slide chính trước khi mở Phụ lục |
| `R` | Chạy lại hoạt ảnh của bước hiện tại |
| `U` | Ghim/ẩn thanh điều khiển nổi dưới đáy |
| `F` | Toàn màn hình |
| `?` | Xem bảng phím tắt |

## 3. Phân công thuyết trình và ngân sách thời lượng (15 phút + 5 phút Live Demo)

- **Thái Quang Huy (`S01–S08`, 6 phút 25 giây / 385 giây):** Bài toán thực tiễn, 5 câu hỏi nghiên cứu (trục RQ1), quy trình hệ thống, kiểm toán dữ liệu và chồng lấn 99,3%, Macro-F1 và giao thức niêm phong, quá trình huấn luyện và đường cong học tập, kiến trúc M4 và M5.
- **Chuyển giao duy nhất sau Slide 08.**
- **Nguyễn Văn Minh (`S09–S16`, 7 phút 25 giây / 445 giây + 5 phút Live Demo):** Minh họa hiệu chỉnh nhiệt độ và định tuyến, kết quả ReviewGuard (Cao trào 1), RQ1 và trình tự chọn M4 trước Test D-116 (Cao trào 2), hiệu chỉnh/độ vững/Live 2026, ReviewInsight đa nhãn và MatchGate D-114, minh họa 6 đánh giá, tác động đầu cuối và phân rã 33 lỗi (Cao trào 3), kết luận và chuyển sang 5 phút Live Demo trực tiếp trên Azure `release-3`.
- **Tổng thời lượng dự kiến:** 13 phút 50 giây (830 giây) + 1 phút 10 giây (70 giây) dự phòng thao tác và nhịp nghỉ = 15 phút 00 giây. Ghi chú thuyết trình tách 2 lớp (`deliveryScript` ngắn gọn để nói và `presenterReference` để tra cứu công thức, rào khoa học, nguồn chứng cứ) kèm `shortPathCue` khi cần rút ngắn.

## 4. Các tệp bàn giao (`deliverables/`)

- `VietTrust-Presentation-Offline.html`: Bản trình chiếu tương tác 16 slide chính + 16 phụ lục A–P đóng gói một tệp duy nhất, chạy không cần Internet (dùng cho buổi bảo vệ trực tiếp).
- `VietTrust-Submission-Static.pdf`: Bản PDF tĩnh đầy đủ nội dung (26 trang 16:9, tách sạch các trạng thái thay thế nội dung và gộp trang tĩnh có cấu trúc cho S02, S03, S09, S14 để không mất dữ liệu hay phụ thuộc hoạt ảnh).
- `VietTrust-Submission-Static.pptx`: Bản PPTX tĩnh dạng ảnh kết xuất độ phân giải cao (raster-based) tương ứng 26 trang 16:9 kèm đủ 26 trang ghi chú thuyết trình 2 lớp (không chỉnh sửa trực tiếp từng chữ/hình trên slide và không bảo toàn tương tác/hoạt ảnh của bản web).
- `VietTrust-Defense-Appendix-A-P.pdf`: Bản PDF 16 phụ lục kỹ thuật A–P.
- `VietTrust-Submission-Complete.pdf`: Bản PDF gộp hoàn chỉnh 42 trang (26 trang chính tĩnh + 16 phụ lục A–P).

## 5. Lệnh dựng, kiểm thử và giấy phép font

Bản trình chiếu tái lập hoàn toàn từ `package-lock.json` mà không phụ thuộc đường dẫn cá nhân hay tệp tham chiếu cục bộ. Bộ kiểm thử tự động (`npm test`, 22 test trong `tests/math.test.mjs`, `tests/robustness.test.mjs` và `tests/scientific-regression.test.mjs`) đối chiếu trực tiếp dữ liệu trình chiếu với các tệp bằng chứng đóng băng trong `reproducibility/`. Giấy phép đầy đủ cho `Be Vietnam Pro`, `JetBrains Mono` (SIL OFL 1.1) và `KaTeX` (MIT) được lưu tại `src/assets/fonts/OFL-1.1.txt` và nhúng nguyên văn trong `VietTrust-Presentation-Offline.html`.

```bat
cd presentation
npm ci
npm run typecheck
npm test
npm run build
npm run build:offline
npm run package
```
