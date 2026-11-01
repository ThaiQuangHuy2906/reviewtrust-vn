# Chính sách viết tài liệu tiếng Anh theo ASD-STE100 Issue 9

Áp dụng cho văn bản **tiếng Anh** trong repo `reviewtrust-vn` (VietTrust 4.2.0), theo quyết định D-46, mở rộng ở D-47 và D-48 ([reproducibility/decisions.md](../../reproducibility/decisions.md)). Đây là chính sách viết, không phải đặc tả: nó không đổi thứ tự thẩm quyền trong [AGENTS.md](../../AGENTS.md) và không đổi nghĩa của bất kỳ yêu cầu nào. Danh mục thuật ngữ ở [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md); kết quả audit ở [STE_AUDIT.md](STE_AUDIT.md).

## 1. Nguồn

- **ASD-STE100 Simplified Technical English, Issue 9, 2025-01-15** (ASD). Bản PDF đã đối chiếu: 434 trang, SHA-256 `d1f4ea9e7cd6e46b47aa9057209f99e78c0e9cfc4e27a5b07895b05c1a166431`.
- Đối chiếu 01/11/2026: [trang tải bản chính thức của STEMG](https://asd-ste100.org/STE_downloads.html) vẫn nêu Issue 9. Bản PDF local dùng cho đợt D-61 có cùng hash ở trên. Ngày kiểm này không thay ngày phát hành tiêu chuẩn hoặc ngày kiểm của các audit cũ.
- Cấu trúc đã xác minh trực tiếp trên PDF: Part 1 có 9 section và 53 rule (General introduction, tr. vii; đếm lại: 14 + 2 + 7 + 5 + 5 + 6 + 3 + 7 + 4); 8 General Recommendations GR-1–GR-8, **không phải rule STE** (tr. 1-9-9); Part 2 có 875 từ approved và 1274 từ not approved (tr. 2-0-3).
- Trích dẫn luôn dùng **số trang in** của tài liệu (ví dụ `tr. 1-5-1`, `tr. 2-1-R17`), không dùng số trang PDF.
- **Bản quyền:** ASD cấm phân phối lại tài liệu khi chưa được phép (General introduction, tr. iv). Không commit PDF (`.gitignore` có mẫu `ASD-STE100*.pdf`), không chép từ điển hay đoạn dài; chỉ diễn giải quy tắc và ghi số trang. Bản gốc lấy tại `www.asd-ste100.org`.
- STE không dùng một mình: nó đi cùng style guide và đặc tả của dự án; STE không quy định định dạng, đơn vị đo hay chữ viết tắt (General introduction, tr. ii). Các quy ước đó của repo giữ nguyên.

## 2. Thẩm quyền và thứ tự ưu tiên

Khi các yêu cầu xung đột, thứ tự là: tính toàn vẹn khoa học → đúng kỹ thuật → toàn vẹn dữ liệu và bảo mật → hợp đồng của repo (AGENTS.md, các spec, CONTRIBUTING) → giữ nguyên nghĩa → tuân thủ STE → dễ đọc → thay đổi tối thiểu. Hệ quả:

1. Không chứng minh được nghĩa tương đương thì **giữ câu gốc** và ghi `REQUIRES-REVIEW` trong [STE_AUDIT.md](STE_AUDIT.md).
2. Spec ràng buộc (PROJECT_SPEC, DATA_SPEC, ML_SPEC, SYSTEM_SPEC, AGENTS.md, dataset cards) được sửa trong PR riêng theo [CONTRIBUTING.md](../../CONTRIBUTING.md) mục 6 (ghi `decisions.md`, cập nhật `CHANGELOG.md`, chạy `scripts/validate_docs.py`). D-46 chỉ audit; D-47 chỉ đổi cấu trúc câu và dấu câu của các mục đã duyệt ([STE_AUDIT.md](STE_AUDIT.md) mục 11). **Từ D-48**, chủ dự án cho phép rà soát STE toàn bộ văn xuôi tiếng Anh của spec, với các ranh giới và kiểm tra bất biến ở mục 9.
3. **Từ ngữ chuẩn mực.** Danh sách lỗi thường gặp của STE đổi `should`/`shall` thành MUST và `may` thành CAN (tr. 2-0-17, 2-0-18); *never* thành DO NOT (tr. 2-1-N2). Từ D-48, mỗi từ chuẩn mực được đổi theo nghĩa của chính câu đó, không đổi mức bắt buộc: lệnh cấm (*never*, *may not*) → *do not* hoặc *must not*; cho phép hoặc khả năng (*may*) → *can*; yêu cầu (*should*) → *must*. Câu nào không xác định được nghĩa thì giữ nguyên và ghi `REQUIRES-REVIEW`.
4. Không thay từ hàng loạt (global replace): mỗi thay đổi được đọc trong câu của nó. Không sửa chỉ để giảm số từ.
5. Không đổi số thứ tự bước mà tài liệu khác tham chiếu (ví dụ IMPLEMENTATION_PLAN trỏ tới `data/README.md` bước 1–3 và bước 5).
6. STE là công cụ hỗ trợ viết, không phải mục tiêu (quyết định của chủ dự án, D-49). Dự án không yêu cầu tuân thủ STE 100%, và không đổi ràng buộc khoa học nào chỉ để đạt STE. Khi cần để giữ nghĩa, giữ thuật ngữ nghiên cứu hoặc pháp lý (mục 9).

## 3. Phạm vi

| Loại văn bản | Tệp | Cách áp dụng |
|---|---|---|
| Hướng dẫn thao tác (procedural) | các bước trong `data/README.md`; câu hướng dẫn trong `README.md` | Section 4, 5, 8 và từ vựng; sửa trực tiếp nếu an toàn |
| Mô tả (descriptive) | `README.md`, `models/README.md`, `reproducibility/README.md` | Section 4, 6, 8. Từ D-48 gồm cả trạng thái dự án, phát hiện nghiên cứu và cảnh báo khoa học; số liệu và mức độ chắc chắn giữ nguyên |
| Spec ràng buộc | `AGENTS.md`, `docs/PROJECT_SPEC.md`, `docs/DATA_SPEC.md`, `docs/ML_SPEC.md`, `docs/SYSTEM_SPEC.md`, `docs/data/DATASET_CARDS.md` | Sửa trực tiếp từ D-48, theo mục 9 |
| Tham chiếu | `docs/REFERENCES.md` | Tiêu đề và thông tin xuất bản của trích dẫn: `EXCLUDED`. Câu chú thích, ledger và chính sách trích dẫn: sửa (D-48) |
| Lịch sử | `CHANGELOG.md`, các mục cũ của `reproducibility/decisions.md`, `docs/history/`, sổ đăng ký quyết định PROJECT_SPEC §12 | `EXCLUDED`; mục mới viết theo hướng `STE-INSPIRED` |
| Sinh tự động | `reproducibility/folds.md` (do `scripts/make_folds.py` ghi), `reproducibility/*.json` | `EXCLUDED` |
| Đã phát hành | `docs/proposal/` (LaTeX, PDF) | `EXCLUDED` |
| Tiếng Việt | hướng dẫn, ROADMAP, IMPLEMENTATION_PLAN, DELIVERABLES, CONTRIBUTING, hướng dẫn gán nhãn, báo cáo dữ liệu | `EXCLUDED` khỏi đánh giá STE tiếng Anh; áp dụng các nguyên tắc về độ rõ ràng ở mục 10 |
| Máy đọc hoặc nguyên văn | code, lệnh, đường dẫn, API path, khóa JSON/YAML, biến môi trường, nhãn (`NO-SPAM`…), tên metric, hash, số liệu, văn bản review tiếng Việt, trích dẫn | `EXCLUDED`; khi đếm từ tính là một từ (Rule 8.6) |

## 4. Quy tắc áp dụng

Bảng dưới diễn giải quy tắc, không thay thế bản gốc. Khi viết, luôn mở PDF tại trang đã ghi.

| Rule | Nội dung (diễn giải) | Trang | Áp dụng trong repo |
|---|---|---|---|
| 1.1–1.4 | Chỉ dùng từ approved, technical noun (TN), technical verb (TV); đúng từ loại, đúng nghĩa approved, đúng dạng | 1-1-1 – 1-1-5 | Tra Part 2. Ví dụ: SEE (v) chỉ có nghĩa "nhìn bằng mắt", khi trỏ tới tài liệu dùng REFER (tr. 2-1-S5) |
| 1.5–1.11 | TN thuộc một trong 22 nhóm (nhóm 19: khoa học máy tính, CNTT, tr. 1-1-8); từ not approved chỉ dùng khi là TN (1.6); không dùng TN làm động từ (1.7); dùng TN của ngành/dự án (1.8); TN ngắn, tối đa ba từ (1.9); không dùng từ địa phương, tiếng lóng (1.10); một vật một tên (1.11) | 1-1-5 – 1-1-13 | TN của dự án: [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 2 |
| 1.12–1.13 | TV thuộc một trong 4 nhóm (nhóm 2: quá trình và ứng dụng máy tính, tr. 1-1-14); có động từ approved diễn đạt chính xác thì dùng nó (tr. 1-1-15); không dùng TV làm danh từ (1.13) | 1-1-13 – 1-1-17 | [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 3 và 4 |
| 1.14 | Chính tả Mỹ, trừ khi có chỉ thị chính thức khác | 1-1-17 | Chính tả Mỹ cho văn xuôi tiếng Anh từ D-47. Không đổi code, khóa JSON/YAML, trích dẫn, tài liệu lịch sử ([IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 6) |
| 2.1–2.2 | Danh từ ghép tối đa ba từ; TN dài thì viết đầy đủ lần đầu, sau đó dùng dạng ngắn hoặc gạch nối | 1-2-1 – 1-2-4 | Tên đã cố định (`VietTrust-Eval`, `P_bench`) giữ nguyên |
| 3.1–3.2 | Chỉ dùng infinitive, imperative, simple present, simple past, simple future và past participle làm tính từ; không dùng present perfect, tiếp diễn | 1-3-1 – 1-3-2 | |
| 3.3–3.5 | Past participle làm tính từ (trước danh từ, sau *be/become/stay*); không dựng cấu trúc phức với trợ động từ; dạng `-ing` chỉ làm TN hoặc bổ nghĩa trong TN | 1-3-2 – 1-3-5 | |
| 3.6 | Dùng thể chủ động. Văn mô tả chỉ được bị động khi **không biết tác nhân**. Tác nhân là tổ chức thì dùng "we" (Method 4) | 1-3-5 – 1-3-8 | Tác nhân là nhóm dự án thì viết "we" |
| 3.7 | Dùng động từ để nói hành động, không dùng danh từ hóa | 1-3-9 | |
| 4.1–4.2 | Câu ngắn, rõ; mỗi câu mô tả một chủ đề; không lược chủ ngữ, động từ, mạo từ; không viết rút gọn (*don't*) | 1-4-1 – 1-4-3 | Câu kiểu nhãn ("Git-ignored.") phải có chủ ngữ và động từ |
| 4.3 | Danh sách dọc cho nội dung phức tạp: dấu hai chấm sau câu dẫn, mục bắt đầu bằng chữ hoa, mục cuối có dấu chấm; không trộn văn thao tác và văn mô tả trong một danh sách | 1-4-4 – 1-4-6 | |
| 4.4–4.5 | Từ nối (*and, but, then, thus*; *as a result*); dùng mạo từ khi phù hợp; không đặt *the* trước định danh chữ số | 1-4-7 – 1-4-9 | |
| 5.1–5.2 | Văn thao tác: tối đa **20 từ** mỗi câu (cả warning, caution); note tối đa **25 từ**; mỗi câu một chỉ dẫn, trừ hành động đồng thời; nhiều câu trong một bước chỉ khi hành động đồng thời hoặc kết quả xuất hiện ngay sau hành động | 1-5-1 – 1-5-3 | Giới hạn kết quả viết ngay sau hành động, ví dụ "The file hashes … must match …" |
| 5.3–5.5 | Chỉ dẫn ở thể mệnh lệnh; chỉ dùng *must* trước mệnh lệnh cho an toàn hoặc điều kiện quan trọng; điều kiện đứng trước, ngăn bằng dấu phẩy; note chỉ cho thông tin, không chứa chỉ dẫn hay giới hạn | 1-5-3 – 1-5-7 | |
| 6.1–6.6 | Văn mô tả: không dùng mệnh lệnh; đưa thông tin dần dần; từ khóa nhất quán; tối đa **25 từ** mỗi câu; đoạn có câu chủ đề, một chủ đề, tối đa **6 câu** | 1-6-1 – 1-6-7 | |
| 7.1–7.3 | Warning: rủi ro chấn thương hoặc tử vong; caution: rủi ro hư hại đồ vật; ngành khác có thể dùng từ khác nhưng phải theo 7.1–7.3; mở đầu bằng mệnh lệnh hoặc điều kiện; nêu rủi ro hoặc hậu quả | 1-7-1 – 1-7-4 | Repo không có nội dung an toàn thể chất. Rủi ro mất hoặc hỏng dữ liệu, artifact (ví dụ ghi đè manifest đã đóng băng): khi viết mới dùng `CAUTION` theo 7.2–7.3. Mục "Warnings that must survive into the report" của README là cảnh báo khoa học, không phải safety instruction |
| 8.1–8.3 | Không dùng dấu chấm phẩy; gạch nối cho từ liên quan trực tiếp; các công dụng cho phép của ngoặc đơn | 1-8-2 – 1-8-4 | Thay `;` bằng hai câu |
| 8.4–8.7 | Đếm từ: dấu hai chấm của danh sách dọc kết thúc một câu; nội dung trong ngoặc đơn tính một từ và tự thành một câu; số, số kèm đơn vị, chữ viết tắt, định danh chữ số, quoted text, tiêu đề, tên riêng tính một từ; từ có gạch nối tính một từ | 1-8-4 – 1-8-8 | Xem mục 5 |
| 9.1–9.4 | Đổi cấu trúc câu khi thay từ không đủ, không đổi nghĩa; dùng đúng nghĩa approved; không tạo phrasal verb; thuật ngữ và cách viết nhất quán | 1-9-1 – 1-9-9 | Một khái niệm một từ: [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) |
| GR-1–GR-8 | Giữ *that*; cẩn thận với *with*, đại từ, *this*; false friends; không dùng viết tắt Latin; ngôn ngữ trung tính về giới; dùng sở hữu cách cẩn thận | 1-9-9 – 1-9-13 | GR-5 quan trọng với người viết có tiếng mẹ đẻ là tiếng Việt. GR-7: dùng *they/them*, không dùng *he/she* |

## 5. Đếm từ

Đếm theo Section 8, không đếm theo khoảng trắng hay regex. Hai diễn giải của dự án (nhãn `STE-INSPIRED`, chưa phải văn bản của STE):

- Đoạn code trong backtick tính một từ, như quoted text: STE ghi rằng khác biệt về phông chữ cũng có thể đánh dấu quoted text (Rule 8.6 mục 5, tr. 1-8-7).
- Văn bản của một liên kết tới tài liệu hoặc mục (ví dụ liên kết có chữ `DATA_SPEC §2`) tính một từ, như tiêu đề (Rule 8.6 mục 6, tr. 1-8-7).

Số thứ tự của bước không được đếm (Rule 8.6 mục 1, tr. 1-8-6).

## 6. Quy trình khi viết hoặc sửa văn bản tiếng Anh

1. Xác định loại văn bản theo mục 3. Nếu là spec ràng buộc, sửa trong PR riêng và theo mục 9.
2. Đánh dấu phần không được sửa: lệnh, định danh, số liệu, hash, nhãn, trích dẫn, tiếng Việt.
3. Áp dụng quy tắc cấu trúc trước (Section 3–6, 8): thể chủ động, độ dài câu, một chỉ dẫn mỗi câu, điều kiện đứng trước, không dấu chấm phẩy, danh sách dọc.
4. Tra từ không chắc chắn trong Part 2 hoặc [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md). Chỉ đổi từ khi nghĩa giữ nguyên (Rule 9.1, tr. 1-9-2).
5. So nghĩa trước và sau: tác nhân, điều kiện, ngoại lệ, quan hệ nhân quả, mức bắt buộc, độ bất định, số liệu, trạng thái thực hiện. Không chắc thì giữ nguyên và ghi `REQUIRES-REVIEW`.
6. Chạy `python -I scripts/validate_docs.py .` và các kiểm tra trong AGENTS.md ("Before finishing any task").
7. Ghi thay đổi và nhãn trạng thái vào [STE_AUDIT.md](STE_AUDIT.md).

## 7. Nhãn trạng thái

| Nhãn | Nghĩa |
|---|---|
| `VERIFIED-ISSUE9` | Một yêu cầu cụ thể (rule, trang, mục từ nếu có) đã đối chiếu trực tiếp với PDF, và câu liên quan đã được kiểm tra theo đúng yêu cầu đó. Nhãn gắn với từng yêu cầu, không gắn với cả câu hay cả tệp |
| `STE-INSPIRED` | Viết theo tinh thần STE nhưng chưa kiểm tra mọi rule và mọi từ |
| `REQUIRES-REVIEW` | Thiếu căn cứ hoặc có rủi ro đổi nghĩa; cần người duyệt |
| `EXCLUDED` | Ngoài phạm vi (mục 3) |

Không công bố "tỷ lệ tuân thủ" hay "100% compliant": dự án không có công cụ kiểm tra STE chính thức, và các phép quét heuristic chỉ tìm ứng viên để người đọc lại.

## 8. Giới hạn

- Tra từ điển trên PDF: đọc trực tiếp và trích văn bản bằng script để tìm mục từ và số trang. Chưa dùng phần mềm kiểm tra STE chính thức nào. Các phép quét (từ not approved, dấu `;`, độ dài câu) chỉ tìm ứng viên.
- TN và TV trong [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) được áp dụng từ D-47. Nhóm sửa danh mục qua pull request.
- STE cần trình độ tiếng Anh cao và có đào tạo riêng (General introduction, tr. ii–iii). Chính sách này không thay thế đào tạo.

## 9. Ranh giới và kiểm tra khi sửa spec (từ D-48)

**Không đổi:**

- Tiêu đề mục (liên kết neo `#…` trỏ tới chúng), khối code, khối JSON, sơ đồ dạng text và cây thư mục
- Các chuỗi mà `scripts/validate_docs.py` kiểm tra nguyên văn (ví dụ sáu dòng decision fixture của SYSTEM_SPEC §4, "except the loss study: 80 fits" của ML_SPEC §7.5) và các bảng mà validator đọc
- Code span, số, hash, nhãn, liên kết, tham chiếu `§`, ID quyết định, trích dẫn nguyên văn, văn bản tiếng Việt
- Sổ đăng ký quyết định PROJECT_SPEC §12 (lịch sử).

**Kiểm tra bất biến** cho mỗi tệp, so với `main`: khối code, tiêu đề, liên kết, tham chiếu `§`, trích dẫn không đổi; không mất số, code span hay định danh nào (chỉ được lặp lại khi tách câu). Đọc lại word diff của từng tệp. Chạy `python -I scripts/validate_docs.py .`.

**Ngoại lệ giữ lại** (not approved hoặc không có trong Part 2, nhưng đổi sẽ đổi nghĩa hoặc phá một kiểm tra). Mỗi ngoại lệ ghi trong [STE_AUDIT.md](STE_AUDIT.md) mục 12:

- *per* trong tỉ lệ và đơn vị kép (`1 import per IP per 10 seconds`, `hours per month`, `per person`). FOR EACH (tr. 2-1-P3) dùng cho mọi chỗ khác.
- Từ trong tên metric, tên cột, tên gate, tên mục: "Beyond the guard", "Per-aspect F1", "G0 data verified", "Verification ledger".
- *identical*, *match* khi so tệp, hash và số đếm ([IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 4).
- *limitation(s)*: *limitation (n)* not approved, dùng LIMIT (n) (tr. 2-1-L6). Trong dự án *limit* là giới hạn số (giới hạn API, `m_min`), nên *limitation* (hạn chế của nghiên cứu, mục "limitations" của báo cáo) giữ làm TN để một từ chỉ có một nghĩa (Rule 1.11, 9.4).
- *forbid* khi thuật lại điều khoản pháp lý của bên thứ ba (dataset cards B3, B5, B6).
- Thuật ngữ nghiên cứu: *honest(ly)*, *genuine*, *faithful*, *false*, *valid*, *derived* (D-49).
- *see* chỉ dùng cho người nhìn thật (người gán nhãn, người dùng). Khi nói về mô hình hoặc dữ liệu, dùng cách nói chính xác về dữ liệu huấn luyện: *train on*, *occur in*, *use* (D-49). *unseen* (sản phẩm hoặc danh mục chưa có trong Train) là thuật ngữ nghiên cứu, giữ nguyên.

## 10. Áp dụng nguyên tắc về độ rõ ràng cho tiếng Việt

Theo yêu cầu đồng bộ sau Week 5 của Huy (D-61), tài liệu tiếng Việt áp dụng các nguyên tắc sau khi phù hợp:

1. Nêu chủ thể và hành động rõ ràng. Dùng câu chủ động khi biết người hoặc thành phần thực hiện.
2. Dùng một thuật ngữ cho cùng một khái niệm. Phân biệt quy tắc kỹ thuật, trạng thái triển khai và bằng chứng kiểm tra.
3. Viết một chỉ dẫn chính mỗi câu. Dùng các bước có số khi thứ tự ảnh hưởng kết quả.
4. Nếu có điều kiện, đặt điều kiện trước hành động. Giữ ngoại lệ cạnh quy tắc mà ngoại lệ giới hạn.
5. Phân biệt yêu cầu, khuyến nghị, quyền thực hiện và kết quả đã quan sát. Không đổi khuyến nghị thành yêu cầu chỉ để thay từ.
6. Giữ nguyên lệnh, đường dẫn, API, nhãn, số liệu, hash, phủ định và mức độ chắc chắn.

Đây là cách viết theo nguyên tắc về độ rõ ràng. Không áp từ điển tiếng Anh hoặc giới hạn số từ tiếng Anh vào câu tiếng Việt. Các thay đổi tiếng Anh mới được ghi `STE-INSPIRED` nếu chưa kiểm đủ mọi rule và mục từ; không suy ra tuân thủ đầy đủ từ số từ, lint hoặc test.
