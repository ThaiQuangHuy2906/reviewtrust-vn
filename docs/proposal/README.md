# Đề cương đồ án VietTrust (tuần 3)

Mã nguồn LaTeX theo mẫu báo cáo FIT-HCMUS (<https://github.com/lenbui/report-template>), có hai bản cùng nội dung, mỗi bản 9 trang (bìa + 8 trang nội dung). Đề bài ghi 1–2 trang; giảng viên đã cho phép từ 2 đến dưới 10 trang (quyết định D-19).

| Bản | Tệp chính | Nội dung | Tài liệu tham khảo | PDF |
|---|---|---|---|---|
| Tiếng Việt | `main.tex` | `sections/` | `references.bib` | [`VietTrust_Proposal.pdf`](VietTrust_Proposal.pdf) |
| English | `main_en.tex` | `sections_en/` | `references_en.bib` | [`VietTrust_Proposal_EN.pdf`](VietTrust_Proposal_EN.pdf) |

Hai bản dùng chung `fit_hcmus.sty` và `figures/`. Bản tiếng Anh nạp `\usepackage[english]{fit_hcmus}` để bìa, header, footer, chú thích bảng/hình đều bằng tiếng Anh. Khi sửa nội dung, sửa cả hai bản cho đồng bộ.

## Thông tin đồ án

- Giảng viên hướng dẫn: TS. Bùi Tiến Lên · Lớp: 24KHMT2 · Học kỳ I, 2026–2027
- 24127177 — Thái Quang Huy — tqhuy2435@clc.fitus.edu.vn
- 24127205 — Nguyễn Văn Minh — nvminh2428@clc.fitus.edu.vn

Thông tin nằm trong `main.tex` (`\instructor`, `\classid`, `\author`) và phần phân công trong `sections/05_kehoach.tex`. Nếu môn có mã, điền `\courseid{...}` (để trống thì không hiển thị).

## Biên dịch

**Overleaf:** nén thư mục này thành ZIP → New Project → Upload Project → Menu: Compiler = **XeLaTeX**, Main document = `main.tex` (tiếng Việt) hoặc `main_en.tex` (English) → Recompile.

**Máy cá nhân** (TeX Live/MiKTeX):

```bash
xelatex main.tex && bibtex main && xelatex main.tex && xelatex main.tex
xelatex main_en.tex && bibtex main_en && xelatex main_en.tex && xelatex main_en.tex
```

## Phông chữ

Mẫu yêu cầu Times New Roman 13 pt và Consolas. `fit_hcmus.sty` đã được bổ sung phương án dự phòng: nếu máy không có Times New Roman thì dùng Liberation Serif (cùng kích thước ký tự với Times New Roman) hoặc TeX Gyre Termes; nếu không có Consolas thì dùng DejaVu Sans Mono hoặc Latin Modern Mono. Bản PDF trong thư mục này được biên dịch bằng Liberation Serif và DejaVu Sans Mono; biên dịch trên Windows có sẵn Times New Roman sẽ cho đúng phông chuẩn với cùng số trang.

## Cấu trúc đề cương

Bìa → 1. Giới thiệu (tóm tắt, bối cảnh, bài toán với ví dụ đầu vào/báo cáo ở Bảng 1, ReviewGuard nhận biết ngữ cảnh sản phẩm và ReviewInsight, Bảng 2 RQ1–RQ5 kèm thí nghiệm và độ đo — RQ1 là câu hỏi chính về ngữ cảnh sản phẩm, công trình liên quan gồm ViSoBERT và BamiBERT, đóng góp, phạm vi) → 2. Dữ liệu (ViSpamReviews, UIT-ViSD4SA, dữ liệu tự xây dựng: VietTrust-Eval, VietTrust-Swap, VietTrust-Live; tiền xử lý) → 3. Phương pháp (Hình 1 luồng xử lý với ngữ cảnh sản phẩm đi vào ReviewGuard, Bảng 3 các mô hình ReviewGuard, chọn xương sống trong PhoBERT-base/ViSoBERT/BamiBERT, ContextTrust, mất cân bằng lớp, phân nhóm, ReviewInsight, MatchGate, tổng hợp có kiểm soát nhiễu, giao thức đánh giá) → 4. Ứng dụng web và triển khai (ba trang, API, triển khai) → 5. Kế hoạch (tiến độ theo lịch năm học 2026–2027, ba mức phạm vi với M5 ở mức Tối thiểu, phân công, rủi ro, tiêu chí thành công) → Tài liệu tham khảo (14 nguồn được trích).

Tên đề tài từ 4.0.0: *VietTrust: Phân tích và tổng hợp review sản phẩm tiếng Việt với bộ lọc spam nhận biết ngữ cảnh sản phẩm* (EN: *VietTrust: Vietnamese Product Review Analysis and Summarization with a Product-Context-Aware Spam Filter*). Câu khai báo dùng công cụ AI ở cuối mục 5 có thể bỏ nếu môn học không yêu cầu. Cả hai bản đang vừa khít 9 trang: thêm nội dung thì phải biên dịch lại và kiểm tra số trang.

## Thay đổi so với mẫu gốc

- `fit_hcmus.sty`: thêm tùy chọn ngôn ngữ `[english]`; thêm phương án phông dự phòng; công thức toán dùng `mathptmx` (kiểu Times) cho khớp chữ thân bài; ẩn mã môn khi `\courseid{}` để trống; sửa màu tiêu đề hộp chú thích (mẫu gốc in chữ xanh đậm/cam trên nền viền cùng màu nên không đọc được, nay là chữ trắng) để dùng lại cho báo cáo cuối kỳ.
- `main.tex`, `main_en.tex`: không để tiêu đề mục nằm cuối trang (`needspace`); bỏ trang mục lục (bật lại bằng cách bỏ chú thích 4 dòng; khi đó PDF thành 10 trang, vượt giới hạn); bảng và hình dùng dãn dòng 1.0; tài liệu tham khảo theo thứ tự trích dẫn (`unsrt`) với cỡ chữ nhỏ; `\par` ở cuối `\title` để các dòng tên đề tài cách đều; không ngắt dòng giữa các tên riêng (`\hyphenation`). `references*.bib` còn vài mục không được trích (`roberta`, `zeiler2014`) để dùng lại cho báo cáo cuối; `unsrt` chỉ in mục được trích.
- Nội dung: `sections/01`–`05`, `references.bib`.

Mọi số liệu trong đề cương lấy từ [`reproducibility/DATA_FACTS.json`](../../reproducibility/DATA_FACTS.json), [`reproducibility/INSIGHT_DATA_FACTS.json`](../../reproducibility/INSIGHT_DATA_FACTS.json) và các đặc tả trong `docs/`. Khi sửa nội dung phải giữ dưới 10 trang: biên dịch lại và kiểm tra số trang.
