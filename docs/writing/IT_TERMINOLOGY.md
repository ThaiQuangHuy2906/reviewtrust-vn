# Danh mục thuật ngữ tiếng Anh của VietTrust

Đây là "company glossary / terminology database" mà ASD-STE100 Issue 9 yêu cầu dùng cùng từ điển: TN và TV thường nằm trong danh mục của tổ chức (Rule 1.1, tr. 1-1-2), và STE đưa các nhóm để chọn TN, TV đưa vào danh mục đó (Rule 1.5, tr. 1-1-5; Rule 1.12, tr. 1-1-13). Danh mục áp dụng cho văn bản tiếng Anh theo [STE_POLICY_VI.md](STE_POLICY_VI.md).

**Trạng thái: áp dụng từ D-47 (2026-10-25); D-48 thêm TV ở mục 3 và từ thay thế ở mục 4.** Chủ dự án giao quyền quyết định các mục còn chờ duyệt. Nhóm sửa danh mục qua pull request. Các mục có cột "Lưu ý" vẫn cần dùng đúng ngữ cảnh ghi ở đó. Tra từ điển làm thủ công trên PDF Issue 9; mỗi mục ghi số trang in.

## 1. Cách dùng

- Chỉ dùng mỗi thuật ngữ với nghĩa và từ loại ghi ở đây (Rule 1.3).
- Không dùng TN làm động từ (Rule 1.7, tr. 1-1-11). Không dùng TV làm danh từ; past participle của TV được làm tính từ (Rule 1.13, tr. 1-1-16).
- Nếu một động từ approved diễn đạt chính xác hành động thì dùng động từ đó, không dùng TV (Rule 1.12, tr. 1-1-15). Mục 4 liệt kê các trường hợp này.
- Một vật một tên (Rule 1.11, tr. 1-1-13), một cách viết cho cùng một loại câu (Rule 9.4, tr. 1-9-8).
- Định danh trong backtick (đường dẫn, lệnh, khóa, nhãn, tên trạng thái, ID mô hình) là quoted text hoặc định danh chữ số: viết đúng nguyên văn, không thuộc danh mục (Rule 8.6, tr. 1-8-6 – 1-8-7).
- Thêm hoặc sửa một mục: pull request có câu ví dụ và số nhóm của Rule 1.5 hoặc 1.12.

## 2. Technical nouns (Rule 1.5)

Số nhóm theo Rule 1.5 (tr. 1-1-5 – 1-1-8): 6 = hệ thống, thành phần, chức năng; 7 = thuật ngữ toán học, khoa học, kỹ thuật; 15 = tài liệu, tiêu chuẩn; 19 = khoa học máy tính, CNTT; 20 = hoạt động dân sự (gồm *deployment*, *end user*, *lifecycle*).

### 2.1 Hệ thống và thành phần

| Thuật ngữ | Nhóm | Nghĩa trong dự án |
|---|---|---|
| VietTrust | 6 | Tên sản phẩm (PROJECT_SPEC §0) |
| ReviewGuard | 6 | Bộ phân loại spam bốn lớp |
| ContextTrust | 6 | Mô hình M5 của ReviewGuard, đọc thêm mô tả và danh mục sản phẩm |
| ReviewInsight | 6 | Mô hình khía cạnh × cảm xúc |
| MatchGate | 6 | Kiểm tra khớp sản phẩm theo luật (`relevance_v1`); không phải nhãn spam |
| router | 6 | Phần định tuyến tất định (`routing_v1`) |
| aggregator | 6 | Phần tổng hợp claim (`aggregate_v1`) |
| product report | 6 | Đầu ra chính cho người dùng (PROJECT_SPEC §3.1) |
| model bundle (bundle) | 6, 19 | Gói trọng số và tệp cấu hình mà image nạp (SYSTEM_SPEC §2) |
| backbone, encoder | 7 | Mô hình ngôn ngữ nền và bộ mã hóa |
| description window | 7 | Đoạn mô tả sản phẩm mà M5 đọc (ML_SPEC §6.2) |

### 2.2 Dữ liệu

| Thuật ngữ | Nhóm | Ghi chú |
|---|---|---|
| ViSpamReviews, UIT-ViSD4SA, UIT-ViSFD | 19 (database), 11 (tên riêng) | Tên riêng: viết đúng nguyên văn |
| VietTrust-Eval, VietTrust-Swap, VietTrust-Live, VietTrust-Anchor, VietTrust-Extra | 19 | Tập dữ liệu của dự án (DATA_SPEC §14 – §16) |
| Train, Dev, Test | 15 | Tên split: viết hoa chữ đầu; "Test event" là một sự kiện duy nhất (ML_SPEC §10.2) |
| row, product group, fold, fold manifest, facts file | 7, 19 | *product group*: các sản phẩm có chung mô tả là một nhóm (D-23) |
| annotation | 7, 19 | Từ *annotation (n)* **not approved** trong Part 2 (tr. 2-1-A15). Dùng được làm TN với nghĩa "nhãn do người gán" (Rule 1.6, tr. 1-1-9) |
| label (n) | 7 | Nhãn lớp. Động từ *label (v)* not approved, thay bằng IDENTIFY (v) (tr. 2-1-L1) |

### 2.3 Học máy

| Thuật ngữ | Nhóm | Ghi chú |
|---|---|---|
| machine learning, deep learning, large language model, embedding, token, tuning | 19 | Có trong ví dụ của nhóm 19 (tr. 1-1-8) |
| macro-F1, cross-validation, seed, checkpoint, run (n) | 7, 19 | *run* (n): một lần huấn luyện hoặc đánh giá có run ID (ML_SPEC §15) |
| calibration, temperature | 7 | *temperature* ở đây là tham số calibration (ML_SPEC §8), không phải nhiệt độ vật lý. CALIBRATE (v) approved: "đo và chỉnh độ chính xác" (tr. 2-1-C1) |
| design freeze, Test event, gate | 15 | Mốc của quy trình (PROJECT_SPEC §10) |

### 2.4 Phần mềm và vận hành

| Thuật ngữ | Nhóm | Ghi chú |
|---|---|---|
| repository, commit (n), branch, pull request, tag (n), CI | 19 | Thuật ngữ Git |
| file, folder, database, interface, metadata, backup, update (n) | 19 | *file, database, interface, metadata, backup, update* có trong ví dụ nhóm 19 (tr. 1-1-8); *backup* là ví dụ của Rule 1.6 (tr. 1-1-9) |
| script, command, line ending (LF), hash, SHA-256 | 19 | |
| Docker image, container, endpoint, API | 19 | |
| deployment | 20 | Có trong ví dụ nhóm 20 (tr. 1-1-8) |

## 3. Technical verbs (Rule 1.12)

Nhóm 2 (tr. 1-1-14): a) nhập và xuất; b) giao diện và ứng dụng; c) vận hành hệ thống. Nhóm 3 a: kỹ thuật, toán học, khoa học. Một số từ not approved trong Part 2 vẫn là TV hợp lệ trong ngữ cảnh máy tính (tr. 1-1-16).

| Động từ | Nhóm | Part 2 | Ghi chú |
|---|---|---|---|
| install, download, upload, update, load, process, boot, debug, format, upgrade | 2 c | INSTALL (v) approved (tr. 2-1-I11); *load (v)* not approved (tr. 2-1-L7) | Có trong ví dụ của nhóm 2 c |
| save, delete, store, filter, sort, validate, encrypt, enable, disable, open, close, copy, paste | 2 b | *save (v)* (tr. 2-1-S2), *delete (v)* (tr. 2-1-D6), *store (v)* (tr. 2-1-S24) not approved | Chỉ dùng trong ngữ cảnh máy tính. Từ D-48, khi RECORD (v) "đưa dữ liệu vào phương tiện lưu trữ" (tr. 2-1-R5) hoặc KEEP (v) (tr. 2-1-K1) diễn đạt chính xác thì dùng chúng thay *store*, *save* (Rule 1.12) |
| enter, click, type, press, tap | 2 a | *enter (v)* (tr. 2-1-E7), *click (v)* (tr. 2-1-C9) not approved | Chỉ dùng cho thao tác nhập liệu |
| clone, check out, commit, merge | 2 c | Không có trong Part 2 | Thuật ngữ Git |
| push | 2 c | PUSH (v) approved chỉ với nghĩa tác dụng lực (tr. 2-1-P18) | Nghĩa Git khác nghĩa approved (Rule 1.3): chỉ dùng trong ngữ cảnh Git, ưu tiên ghi lệnh `git push` |
| tag | 2 c | TAG (v) approved: "gắn thẻ lên" (tr. 2-1-T1) | Nghĩa Git `git tag` phù hợp |
| run (a script, a command, a test) | 2 c | *run (v)* **not approved** (tr. 2-1-R17); không có trong ví dụ nhóm 2 | Dùng (D-47) vì *run* là thuật ngữ cốt lõi của dự án (run ID, run record) và để nhất quán (Rule 1.11, 9.4). Lưu ý: chỉ cho script, lệnh, test, lượt huấn luyện |
| freeze | 2 c | FREEZE (v) approved chỉ với nghĩa vật lý (tr. 2-1-F13) | Dùng (D-47). Lưu ý: nghĩa dự án là chốt một artifact, không đổi nữa và ghi hash (manifest, mẫu, `design-freeze`) |
| deploy | 2 c | DEPLOY (v) approved: "đưa từ vị trí cất giữ vào hoạt động" (tr. 2-1-D7) | Dùng (D-47). Lưu ý: chỉ cho việc đưa image lên môi trường chạy |
| train, fine-tune, tokenize, segment, annotate | 3 a | Không có trong Part 2 | Thuật ngữ học máy |
| redact | 2 b | Không có trong Part 2 | Dùng (D-47). Lưu ý: chỉ cho việc che thông tin cá nhân trong ảnh chụp, hình và slide |
| fit (a model, a vectorizer, a temperature) | 3 a | *fit (v)* not approved, thay bằng INSTALL (v) (tr. 2-1-F7) | Dùng (D-48). Nghĩa học máy "ước lượng tham số trên dữ liệu" khác nghĩa lắp đặt; không có động từ approved tương đương |
| evaluate (a model, a policy) | 3 a | *evaluate (v)* not approved (tr. 2-1-E9) | Dùng (D-48) chỉ với nghĩa "tính metric trên một tập dữ liệu". Nghĩa "xem xét" chung: EXAMINE (v) |
| label (v) | 3 a | *label (v)* not approved, thay bằng IDENTIFY (v) (tr. 2-1-L1) | Dùng (D-48) chỉ với nghĩa gán nhãn lớp khi annotation, như *annotate*; IDENTIFY không diễn đạt việc gán nhãn. *labeled*, *unlabeled* là past participle làm tính từ (Rule 1.13) |
| predict, learn | 3 a | Không có trong Part 2 | Thuật ngữ học máy |
| tune | 3 a | TUNE (v) approved: chỉnh để có hiệu năng tốt nhất (tr. 2-1-T12) | Nghĩa tinh chỉnh siêu tham số khớp với nghĩa approved |
| implement | 2 c | *implement (v)* not approved, thay bằng DO (v) (tr. 2-1-I3) | Dùng (D-48) chỉ cho việc code thực hiện một đặc tả |
| serve, ship (a model) | 2 c | *serve (v)* not approved (tr. 2-1-S8); *ship* không có trong Part 2 | Dùng (D-48) chỉ cho việc đưa mô hình vào bundle chạy thật |
| pass (a test, a check, a gate) | 2 c | *pass (v)* not approved (tr. 2-1-P2) | Dùng (D-48) chỉ cho kết quả của test, kiểm tra hoặc gate |
| cache, skip, redirect, quarantine | 2 c | Không có trong Part 2 | *skip*: bỏ qua một mục khi xử lý dữ liệu; *redirect*: chuyển hướng HTTP; *quarantine*: tách bản ghi khỏi ứng viên huấn luyện |

## 4. Từ không dùng như TV vì có từ approved

Nguồn: Rule 1.12 (tr. 1-1-15), danh sách lỗi thường gặp (tr. 2-0-17, 2-0-18) và các mục từ. Cột cuối ghi rủi ro ngữ nghĩa: không thay máy móc.

| Không dùng | Dùng | Trang | Rủi ro ngữ nghĩa |
|---|---|---|---|
| check (v) | do a check of, make sure that | 2-1-C7, 2-0-17 | Thấp |
| verify (v) | make sure that | 2-1-V2 | Thấp |
| ensure (v) | make sure that | 2-1-E7, 2-0-17 | Thấp |
| perform (v) | do | 2-0-17 | Thấp |
| provide (v) | give, supply | 2-1-P16 | Thấp |
| required (v) | necessary (adj) | 2-0-17 | Trung bình: trong spec là từ chuẩn mực |
| see (v) khi trỏ tới tài liệu | refer to | 2-1-S5 | Thấp |
| see (v) khi nói về mô hình hoặc dữ liệu | train on, occur in, use, measure | 2-1-S5 | Trung bình: chọn từ theo đúng việc mô hình làm với dữ liệu (D-49). Ví dụ: "the fold model that did not train on that product" |
| every (adj) | all, each | 2-1-E11 | Thấp |
| however | but | 2-0-17 | Thấp |
| therefore | thus, as a result | 2-0-18 | Thấp |
| since (conj) | because | 2-0-18 | Thấp |
| following (adj) | these; … that follow(s) | 2-1-F10 | Thấp |
| via | through | 2-1-V2 | Thấp |
| except (prep) | dùng cấu trúc câu khác | 2-1-E12 | Trung bình: phải giữ đúng phạm vi ngoại lệ |
| instead (adv) | alternative (n) | 2-1-I11 | **Cao**: *instead* còn mang nghĩa "đừng làm việc kia"; *as an alternative* có thể bị hiểu là hai cách tương đương. Giữ *instead* nếu chưa chắc |
| identical (adj) | same | 2-1-I1 | **Cao** với file và hash: *identical* là giống từng byte, *same* có thể bị hiểu lỏng hơn. Giữ *identical* |
| match (v) | align, agree | 2-1-M4 | **Cao** với hash và số đếm: *agree with* yếu hơn *match*. Giữ *match* |
| limitation (n) | limit (n) | 2-1-L6 | **Cao**: trong dự án *limit* là giới hạn số. Giữ *limitation* cho hạn chế của nghiên cứu ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 9) |

Từ thêm ở D-48 (mỗi mục đã tra trong Part 2; cột "Dùng" ghi cả lựa chọn của dự án khi khác với gợi ý của từ điển):

| Không dùng | Dùng | Trang | Rủi ro ngữ nghĩa |
|---|---|---|---|
| never (adv) | do not, not | 2-1-N2 | Trung bình: phải giữ lệnh cấm |
| may (v) | can (v) | 2-1-M5 | Trung bình: lệnh cấm *may not* đổi thành *must not* (mục 5) |
| should (v), shall (v) | must (v) | 2-1-S11, 2-1-S9 | Trung bình |
| per (prep) | for each | 2-1-P3 | Thấp. Giữ trong tỉ lệ và đơn vị kép ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 9) |
| over (prep) | across, on, more than, above | 2-1-O8 | Thấp |
| under (prep) | below, in, less than; dự án dùng *with* ("with L0") | 2-1-U2 | Thấp |
| within (prep) | in; in … or less | 2-1-W6 | Trung bình với dung sai số: viết rõ "a difference of 0.005 or less", "more than 1e-4 from each bound" |
| once (adv) | one time | 2-1-O3 | Thấp |
| once (conj) | when | 2-1-O3 | Thấp |
| otherwise (adv) | if … not | 2-1-O6 | Thấp |
| whether (conj) | if | 2-1-W4 | Thấp |
| whose (pron) | cấu trúc khác ("with a", "that has") | 2-1-W5 | Thấp |
| would (v) | can (v), hoặc thì hiện tại | 2-1-W6 | Trung bình: điều kiện giả định |
| several (adj) | some, hoặc số cụ thể; dự án dùng *more than one* | 2-1-S9 | Thấp |
| including (prep) | with; dự án dùng *also* | 2-1-I6 | Thấp |
| both (adj) | the two | 2-1-B7 | Thấp |
| either (adj, conj, pron) | one of the two; or; one or the other | 2-1-E3 | Thấp |
| any (pron) | one; dự án dùng *a*, *each*, *all* theo nghĩa | 2-1-A16 | Trung bình: *any* trong câu cấm nghĩa là *no* |
| still (adv) | stay (v), hoặc đổi cấu trúc | 2-1-S24 | Thấp |
| yet (adv) | at this time | 2-1-Y1 | Thấp |
| yet (conj) | but | 2-1-Y1 | Thấp |
| already (adv) | in progress, no other; hoặc đổi cấu trúc | 2-1-A12 | Thấp |
| exactly (adv) | accurately; dự án dùng *the same* với tệp và bundle | 2-1-E12 | Trung bình |
| among (prep) | in | 2-1-A14 | Thấp |
| beyond (prep) | more than | 2-1-B5 | Thấp |
| allow (v), permit (v) | let (v); PERMITTED (adj) là approved | 2-1-A12, 2-1-P4 | Thấp |
| confirm (v) | make sure that | 2-1-C16 | Thấp |
| require (v), need (v) | necessary (adj) | 2-1-R12, 2-1-N1 | Thấp |
| store (v), save (v) | record (v), keep (v) | 2-1-S24, 2-1-S2 | Thấp |
| render (v) | show (v), make (v) | 2-1-R9 | Thấp |
| exceed (v) | more than | 2-1-E12 | Thấp |
| preserve (v) | keep (v) (từ điển chỉ gợi ý TN PRESERVATION) | 2-1-P10 | Thấp |
| reduce (v) | decrease (v) | 2-1-R6 | Thấp |
| separate (v) | divide, disconnect (v); dự án dùng *keep … apart from* | 2-1-S7 | Trung bình: nghĩa tách hai hiệu ứng thống kê |
| separately (adv) | independently (adv) | 2-1-S7 | Thấp |
| often (adv) | frequently (adv) | 2-1-O2 | Thấp |
| normally (adv) | usually, correctly (adv) | 2-1-N3 | Thấp |
| mild (adj) | weak (adj); dự án dùng *small* | 2-1-M6 | Thấp |
| closely (adv) | carefully (adv); dự án đổi cấu trúc ("agree more") | 2-1-C10 | Thấp |
| noisy (adj) | noise (n) | 2-1-N2 | Thấp |
| suitable (adj) | applicable, correct (adj); dự án đổi cấu trúc | 2-1-S28 | Thấp |
| cap (v) | không dùng; dự án dùng LIMIT (n) hoặc "a maximum of" | 2-1-C2 | Thấp |

## 5. Từ chuẩn mực trong spec

Danh sách lỗi thường gặp đổi *should*, *shall* thành MUST và *may* thành CAN (tr. 2-0-17, 2-0-18). Trong spec của dự án, các từ này mang mức bắt buộc. Đến D-47 chúng được giữ nguyên. **Từ D-48**, mỗi lần xuất hiện được đổi theo nghĩa của câu, giữ nguyên mức bắt buộc ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 2): cấm → *do not* hoặc *must not*; cho phép hoặc khả năng → *can*; yêu cầu → *must*. Số lần xuất hiện (`grep -o -w -i`, trước D-48 là nhánh `main` ngày 2026-10-25):

| Tệp | must (trước → sau) | should | may | never |
|---|---:|---:|---:|---:|
| `AGENTS.md` | 0 → 2 | 0 → 0 | 0 → 0 | 21 → 0 |
| `docs/PROJECT_SPEC.md` | 7 → 8 | 0 → 0 | 7 → 1 | 18 → 3 |
| `docs/DATA_SPEC.md` | 2 → 3 | 1 → 0 | 6 → 0 | 30 → 0 |
| `docs/ML_SPEC.md` | 1 → 5 | 0 → 0 | 10 → 0 | 21 → 0 |
| `docs/SYSTEM_SPEC.md` | 4 → 8 | 0 → 0 | 3 → 0 | 15 → 0 |

Các lần *may* và *never* còn lại của PROJECT_SPEC nằm trong sổ đăng ký quyết định §12 (lịch sử, không sửa).

Trong văn bản mới: MUST cho yêu cầu, CAN cho khả năng hoặc sự cho phép, DO NOT cho lệnh cấm; không dùng *should*, *shall*, *may*, *never*.

## 6. Chính tả (Rule 1.14)

Rule 1.14 (tr. 1-1-17) yêu cầu chính tả Mỹ, trừ khi có chỉ thị chính thức khác. **Quyết định D-47: dùng chính tả Mỹ** cho văn xuôi tiếng Anh. Không đổi: code span, lệnh, URL, khóa JSON/YAML (ví dụ `labelled_by_humans`, `"licence"` trong facts và config), code Python, trích dẫn nguyên văn, `CHANGELOG.md`, các mục cũ của `decisions.md`, `docs/history/`, `docs/proposal/` và tài liệu tiếng Việt.

Trước D-47, số lần xuất hiện (chuỗi con, không phân biệt hoa thường) trong 11 tệp tiếng Anh là:

| Anh | Mỹ |
|---|---|
| licence 16 | license 6 |
| labelled 43 | labeled 0 |
| summarise 5 | summarize 0 |
| analyse 3 | analyze 11 (gồm API path `/api/v1/analyze`, là định danh, không đổi) |
| behaviour 5 | behavior 1 |
| normalis- 0 | normaliz- 28 |
| optimis- 0 (lần đếm cũ là chữ *optimistic*, không phải chính tả Anh) | optimiz- 5 |
| modelling 2 | modeling 0 |

D-47 đổi 73 dòng trong 10 tệp (*labelled* → *labeled*, *licence* → *license*, *summarises* → *summarizes*, *behaviour* → *behavior*, *modelling* → *modeling*, *analysed* → *analyzed*, *recognise* → *recognize*, *favours* → *favors*, *defence* → *defense*, và *analyses* khi là động từ). Sau D-47, văn xuôi của 11 tệp không còn dạng chính tả Anh nào trong danh sách trên. Danh từ số nhiều *analyses* giữ nguyên vì đúng chính tả Mỹ.
