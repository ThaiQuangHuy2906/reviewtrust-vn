# VietTrust Web Presentation - Academic Defense Edition (v0.2 Editorial)

Bộ slide trình chiếu bảo vệ đồ án cuối kỳ môn Nhập môn Học Máy (FIT-HCMUS, lớp 24KHMT2, Thái Quang Huy & Nguyễn Văn Minh, GVHD: TS. Bùi Tiến Lên). Thiết kế theo hệ thị giác Modern Academic Editorial v0.2 trên khung chuẩn 16:9 (`1600x900`), tổ chức mạch sư phạm cho người nghe lần đầu tiếp xúc với VietTrust, điều khiển liền mạch bằng bàn phím hoặc presentation clicker qua đủ 3 tầng (`Slide -> Bước reveal -> Ý trực quan nội bộ`), trực quan hóa khoa học bám sát mã nguồn và tách bạch hoàn toàn màn chiếu khán giả khỏi bảng điều hành thuyết trình.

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

- Màn chiếu chính (Audience Mode tĩnh lặng, không hiện các nút mô phỏng, khóa hoàn toàn các phím điều hành `L`/`V`/`N`, không hiện thanh công cụ khi di chuột): `http://127.0.0.1:4173/`
- Màn hình thuyết trình (Presenter Console hiển thị đồng thời `Slide / Bước / Ý nhỏ`, khung `Kế tiếp` đúng tới từng bước trực quan nội bộ, dải `Điều khiển minh họa (đồng bộ trực tiếp màn chiếu)` cho `S05a/S06a/S06b/S08b/S10a/S10b`, bộ chọn 5 lộ trình linh hoạt `5p / 10p / 15p / 20p / Full`, kịch bản ngữ cảnh 3 lớp tách rõ `Lớp A: Lời thoại bước hiện tại` / `Lớp B: Câu nối nói tự nhiên` / `Lớp C: Điều hướng & Tài liệu tra cứu`, đồng hồ tham chiếu, tìm kiếm 31 Q&A đồng bộ nhảy Slide/Phụ lục và tab `Live Demo (Minh)`): `http://127.0.0.1:4173/?mode=presenter` (hoặc nhấn phím `P` từ màn chiếu chính)
- Dự phòng một màn hình có chủ đích (chỉ mở khi không có màn hình phụ): `http://127.0.0.1:4173/?fallback=single` hoặc tổ hợp `Alt + Shift + P`

### Cách B: Mở hoàn toàn offline không cần Node / không cần Internet
Mở trực tiếp tệp đơn tự chứa (toàn bộ font `Inter`, `JetBrains Mono`, `KaTeX` CSS, dữ liệu bằng chứng và đầy đủ giấy phép SIL OFL 1.1 / MIT đã được nhúng sẵn):
- `deliverables\VietTrust-Presentation-Offline.html`

> Lưu ý: Một số trình duyệt chặn `BroadcastChannel` giữa hai tab mở qua `file://`. Khi cần đồng bộ Presenter Console hai màn hình, dùng Cách A (`OPEN-PRESENTATION.cmd` / `serve-offline.mjs`). Khi mở trực tiếp `VietTrust-Presentation-Offline.html` trên một màn hình, toàn bộ điều hướng bàn phím 3 tầng (`→ / ← / Space / Shift+→ / R / Shift+R / I`) hoạt động đầy đủ hoàn toàn offline; nếu cần mở Q&A/Demo/Ghi chú cục bộ, dùng tổ hợp `Alt + Shift + P` (hoặc thêm `?fallback=single`).

## 2. Điều khiển trình chiếu liền mạch 3 tầng và phím tắt

Người thuyết trình chỉ cần thao tác `→` (hoặc `Space` / `PageDown` / nút Next trên presentation clicker) để dẫn dắt mạch giải thích tự nhiên qua cả 3 tầng:
1. **Ý trực quan nội bộ (`subStep`):** tự động chuyển tuần tự qua các bước giải thích khoa học bên trong `S05a` (`Row CV -> Group CV`), `S06a` (`Ma trận H -> Mặt nạ m_i -> Cộng & chia 3`), `S06b` (`Điểm s_k -> Trọng số α_k -> Tổng hợp d trên bao lồi 3D`) và `S10a` (`T = 1,000 -> T = 1,212031`) khi lộ trình hiện tại bao gồm bước đó.
2. **Trạng thái reveal (`step`):** sau khi hoàn tất ý nhỏ, tự chuyển sang trạng thái tiếp theo trên cùng slide.
3. **Slide logic (`slideId`):** sau khi hoàn tất slide hiện tại, tự chuyển sang slide tiếp theo theo lộ trình đang chọn.

Màn chiếu mặc định luôn sạch (ẩn toàn bộ thanh nút mô phỏng); các thao tác khám phá tự do như đổi truy vấn `S06b`, xoay camera 3D (có thể kéo chuột trực tiếp trên khung 3D), kéo thanh trượt `T` hoặc đổi chế độ hiển thị `S08b`/`S10b` được đặt gọn trong dải **Điều khiển minh họa** của **Presenter Console** hoặc bật chủ động ngay trên màn chiếu bằng phím `I` (hoặc nút `Tương tác (I)` trong thanh `U`).

| Phím | Phạm vi | Chức năng |
| --- | --- | --- |
| `→` / `Space` / `PgDn` | Audience & Presenter | Tiến ý trực quan nội bộ tiếp theo, bước reveal kế tiếp hoặc sang slide sau theo lộ trình |
| `←` / `PgUp` | Audience & Presenter | Lùi nhất quán theo đúng trình tự 3 tầng và khôi phục chính xác trạng thái trực quan trước đó |
| `Shift + →` / `Shift + ←` | Audience & Presenter | Chủ động bỏ qua các bước còn lại và nhảy thẳng sang slide sau / trước theo lộ trình |
| `R` | Audience & Presenter | Chạy lại hoạt ảnh của trạng thái hiện tại (giữ nguyên vị trí & trạng thái khám phá) |
| `Shift + R` | Audience & Presenter | Đặt lại slide hiện tại về bước đầu, khôi phục trạng thái khám phá mặc định và đóng thanh `I` |
| `A` | Audience | Hiện trạng thái hoàn chỉnh (bước cuối & ý cuối) trên slide hiện tại |
| `I` | Audience | Bật / ẩn thanh khám phá tương tác tùy chọn ngay trên màn chiếu (mặc định ẩn để giữ màn chiếu sạch) |
| `1 ... 9`, `Home`, `End` | Audience | Nhảy nhanh tới đầu slide 1–9 theo lộ trình, Slide 01 hoặc Slide 18 |
| `G` | Audience | Nhảy nhanh tới số slide (`1–18`) hoặc phụ lục (`A–Q`) |
| `O` | Audience | Mở Tổng quan (18 Slide chính + 17 Phụ lục kỹ thuật A–Q, gồm Phụ lục Q tài liệu tham khảo) |
| `Backspace` | Audience & Presenter | Quay về đúng slide, bước và ý trước khi mở Phụ lục (đồng bộ cả 2 cửa sổ) |
| `P` | Audience | Mở Presenter Console trên cửa sổ thứ hai (đồng bộ bước nhỏ, điều khiển minh họa, Lộ trình, Kịch bản, Demo và 31 Q&A) |
| `U` | Audience | Chủ động hiện/ẩn thanh điều khiển công khai (không chứa nút Q&A, Demo hay Ghi chú ở Audience Mode) |
| `F` | Audience | Toàn màn hình |
| `?` / `Esc` | Audience | Xem bảng phím tắt / Đóng thanh khám phá `I`, thanh `U` hoặc hộp thoại đang mở |
| `Alt + Shift + P` | Dự phòng 1 màn hình | Chủ động bật/tắt chế độ dự phòng 1 màn hình (`?fallback=single`) để mở khóa tạm thời `V` (31 Q&A), `L` (Live Demo) và `N` (Ghi chú); nhấn lại sẽ đóng ngay mọi hộp thoại phụ và trả về `audience-strict` |

> Cô lập mặc định: Ở Audience Mode (`/`), các phím `L`, `V`, `N` không hoạt động và không mở bất kỳ danh sách vận hành, kịch bản nói hay hộp thoại Q&A nào trên màn chiếu khán giả.

## 3. Phân công thuyết trình và kiến trúc thích nghi 5 lộ trình

Tài liệu môn học hiện tại chưa công bố lịch vấn đáp hay giới hạn thời lượng bảo vệ chính thức. Thay vì khóa cứng một mốc thời gian giả định hoặc tạo nhiều bộ slide rời rạc, VietTrust dùng **một bộ slide chuẩn duy nhất** (`18` slide chính / `39` trạng thái reveal / `46` điểm dừng 3 tầng chuẩn + `17` Phụ lục `A–Q`) với **điều hướng 3 tầng theo lộ trình (`routeNav.ts`)** đồng bộ giữa Presenter Console và màn chiếu khán giả (`Tiến`/`Lùi`, khung `Kế tiếp`, đảo chiều, nút `← Về lộ trình` và điều khiển khám phá):

| Lộ trình tham chiếu | Độ sâu chặng & Ngân sách (1 bộ chuẩn; Live Demo tính riêng) | Vai trò và độ sâu bước trực quan nội bộ |
| --- | --- | --- |
| **5p (Tổng quan nghiên cứu)** | `12 chặng` (`11` học thuật + `S18`): học thuật kế hoạch `290s` (`Huy 165s + Minh 125s`); quỹ tham chiếu `300s` (`290s + 10s` dự phòng) | Hiển thị trực tiếp trạng thái tổng hợp (`S05a` song song); định nghĩa rõ M4 (chỉ đọc đánh giá) và M5 (thêm ngữ cảnh sản phẩm) ngay tại `S03b` trước kết quả `S08a`. |
| **10p (Bảo vệ cốt lõi)** | `20 chặng` (`19` học thuật + `S18`): học thuật kế hoạch `560s` (`Huy 310s + Minh 250s`); quỹ tham chiếu `600s` (`560s + 40s` dự phòng) | Hiển thị trực tiếp trạng thái tổng hợp hoàn chỉnh cho `S05a`, `S06a`, `S06b`, `S10a`; bổ sung dữ liệu, cơ chế M4/M5, hiệu chỉnh `T = 1,212031`, ReviewInsight đa nhãn (`S13a/b`) và phân rã `33` lỗi (`S15b`). |
| **15p (Chuẩn tham chiếu, mặc định)** | `38 chặng` (`37` học thuật + `S18`): học thuật kế hoạch `820s` (`Huy 440s + Minh 380s`); quỹ tham chiếu `900s` (`820s + 80s` dự phòng) | Đi đủ 18 slide và dẫn dắt tuần tự bằng phím `→` qua bước động `S05a` (`Row CV -> Group CV`), đủ 3 bước Masked Mean Pooling (`S06a`), đủ 3 bước Softmax Attention 3D (`S06b`), đủ 2 bước Temperature Scaling (`S10a`), 3 khâu `S12` và 3 bước tích lũy `S14` (kèm kịch bản riêng cho từng chặng). |
| **20p (Mở rộng)** | `43 chặng` (`42` học thuật + `S18`): học thuật kế hoạch `1.120s` (`Huy 610s + Minh 510s`); quỹ tham chiếu `1.200s` (`1.120s + 80s` dự phòng) | Đi trọn 3 bước `S05a` (`Row -> Group -> Song song`), 3 bước `S06a`, 3 bước `S06b`, 2 bước `S10a`, bổ sung quy trình niêm phong (`S05c`), ma trận `4x4` (`S08b`), biểu đồ tin cậy (`S10b`) và MatchGate (`S13c`). |
| **Full (Kỹ thuật toàn diện)** | `46 chặng` (`45` học thuật + `S18`): học thuật kế hoạch `1.285s` (`Huy 695s + Minh 590s`); không giới hạn quỹ cứng | Đồng hồ đếm tiến tự do, đi đầy đủ 100% 46 điểm dừng 3 tầng (toàn bộ 39 trạng thái reveal mở rộng đủ các bước trực quan nội bộ), 17 Phụ lục phản biện A–Q và Demo mở rộng. |

- **Thái Quang Huy (`S01–S09`):** Mở đầu (`S01`), bài toán thực tế qua 4 ví dụ cùng 5 sao và ranh giới khoa học (`S02`), công thức hóa Học có giám sát 4 lớp và câu hỏi nghiên cứu trung tâm (`S03`), dữ liệu thực nghiệm, mất cân bằng 49,8 : 1, chồng lấn 99,3% và tiền xử lý (`S04`), phương pháp chia nhóm sản phẩm Group CV có chuyển động bảo toàn đối tượng, Macro-F1 và quy trình niêm phong (`S05`), kiến trúc M4 (ma trận 2D toàn khung Masked Mean Pooling 3 bước bằng phím `→`) và M5 (không gian 3 trục giả lập tương tác `proj3d.ts` cho Softmax Attention với tiêu điểm chọn lọc độ tương phản 100% qua 3 bước `s_k -> α_k -> d`, đầu vào 1 chữ số thập phân chính xác `r = [+1,2; +0,3; +0,1]` không làm tròn trung gian và kéo xoay 3D, kèm hợp nhất 1.057 chiều) (`S06`), vòng lặp huấn luyện, đường cong overfitting cân bằng Ep 1–4 (`7/9` lượt M4 tối ưu ở Ep 2), sàng lọc xương sống và so sánh hàm mất mát L0/L1/L2 kèm thanh NLL (`S07`), kết quả lọc spam trên Test và ma trận nhầm lẫn 4x4 (`S08`), và kết quả câu hỏi trung tâm RQ1 kèm trình tự chốt M4 trước Test (`S09`).
- **Chuyển giao duy nhất sau Slide 09.**
- **Nguyễn Văn Minh (`S10–S17` + Live Demo + `S18` Q&A):** Hiệu chỉnh xác suất bằng Temperature Scaling (`S10` tiến 2 bước `T = 1,000 -> T = 1,212031` bằng phím `→`), độ vững nhiễu tiếng Việt và chẩn đoán mô tả Live Tiki 2026 (`S11`), kiến trúc ứng dụng 6 khâu với spotlight tuần tự (`S12`), tách rõ 3 bước cho ReviewInsight đa nhãn (`S13a` đối chiếu Softmax vs lưới 10x3 của 30 đầu ra Sigmoid, `S13b` hiệu năng 4 mô hình và chuyển miền tách bạch bằng chứng với giả thuyết từ vựng, `S13c` bộ luật tất định MatchGate tách Dev và Test), ví dụ minh họa tích lũy 3 bước `0 → 1 → 2` (`S14`), giá trị đầu cuối trên 30 sản phẩm và phân rã 33 lỗi (`S15`), kết luận nghiên cứu tách rõ bootstrap 2 seed với cổng thăng hạng 3 seed trước Test (`S16`), và trang chuyển tiếp tối giản sang Live Demo (`S17`).
- **Live Demo linh hoạt (Minh phụ trách toàn bộ):** Thực hiện trực tiếp trên ứng dụng VietTrust ngoài slide theo 3 lộ trình tham chiếu (`Nhanh 2–3 phút` / `Chuẩn tham chiếu 5 phút` / `Mở rộng 7+ phút`) đặt trong tab `Live Demo (Minh)` của Presenter Console.
- **Slide kết thúc độc lập (`S18`):** Trang Cảm ơn & Q&A mở sau khi kết thúc phần trình bày và Live Demo.

## 4. Các tệp bàn giao (`deliverables/`)

- `VietTrust-Presentation-Offline.html`: Bản trình chiếu tương tác 18 slide chính (39 trạng thái reveal / 46 điểm dừng 3 tầng với điều hướng bàn phím tuần tự qua mọi bước giải thích nội bộ và thanh khám phá tùy chọn `I`) + 17 phụ lục A–Q đóng gói một tệp duy nhất, chạy không cần Internet (0 yêu cầu mạng ngoài).
- `VietTrust-Submission-Static.pdf`: Bản PDF tĩnh đầy đủ nội dung (34 trang 16:9, giữ trạng thái tổng hợp trọn vẹn và nhất quán 100% số liệu đầu vào/đầu ra với bản HTML tương tác).
- `VietTrust-Submission-Static.pptx`: Bản PPTX tĩnh dạng ảnh kết xuất độ phân giải cao `1920x1080` tương ứng 34 trang 16:9 kèm đủ 34 trang ghi chú thuyết trình 3 lớp theo đúng nội dung từng trang và ngân sách cộng dồn chính xác từ SSOT (`820s` cho `15p` và `1.285s` cho `Full`).
- `VietTrust-Defense-Appendix-A-Q.pdf`: Bản PDF 17 phụ lục kỹ thuật A–Q (gồm Phụ lục K đồng bộ nhiệt độ chính xác `T = 1,212031`, Phụ lục P lưu chứng cứ đóng gói/kiểm tải R05 và Phụ lục Q lưu danh mục tài liệu tham khảo học thuật).
- `VietTrust-Submission-Complete.pdf`: Bản PDF gộp hoàn chỉnh 51 trang (34 trang chính tĩnh + 17 phụ lục A–Q).

## 5. Lệnh dựng, kiểm thử và giấy phép font

Bản trình chiếu tái lập hoàn toàn từ `package-lock.json` mà không phụ thuộc đường dẫn cá nhân hay tệp tham chiếu cục bộ. Toàn bộ công thức và ký hiệu toán học trên slide chính, sơ đồ SVG, mô phỏng và 17 Phụ lục A–Q được chuẩn hóa bằng `KaTeX` tự chủ (`output: "htmlAndMathml"` kèm cô lập layout CSS cho `.katex-mathml`, bảo toàn cấu trúc `<math>` MathML trong DOM và cây tiếp cận trình duyệt; không dùng CDN ngoài). Bộ kiểm thử tự động (`npm test`, `45/45` test trong `tests/math.test.mjs`, `tests/robustness.test.mjs`, `tests/route-nav.test.mjs` và `tests/scientific-regression.test.mjs`) đối chiếu trực tiếp dữ liệu trình chiếu với các tệp bằng chứng đóng băng trong `reproducibility/`, kiểm chứng phép chiếu 3D `proj3d.ts`, độ chính xác hiển thị 4 truy vấn `S06b`, điều hướng 3 tầng, Presenter UX 3 lớp cùng câu nối tự nhiên theo lộ trình, ngân sách cộng dồn từng trang PPTX, tổng thời lượng `B02–B05`, khóa chính xác khoa học `F01–F33`, chuẩn ký hiệu toán học LaTeX/KaTeX cùng cấu trúc MathML `A01` và quy tắc tách biệt màn chiếu khán giả. Giấy phép đầy đủ cho `Inter`, `JetBrains Mono` (SIL OFL 1.1) và `KaTeX` (MIT) được lưu tại `src/assets/fonts/OFL-1.1.txt` và nhúng nguyên văn trong `VietTrust-Presentation-Offline.html`.

```bat
cd presentation
npm ci
npm run typecheck
npm test
npm run build
npm run build:offline
npm run package
```
