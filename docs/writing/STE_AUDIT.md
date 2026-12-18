# Audit tài liệu tiếng Anh theo ASD-STE100 Issue 9

Ngày 2026-10-25 · quyết định D-46 (mục 1–9) và D-47 (mục 10–11) · chính sách: [STE_POLICY_VI.md](STE_POLICY_VI.md) · thuật ngữ: [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md). Số dòng trong bảng là số dòng **trước khi sửa** (commit `984545a`).

**Đọc trạng thái hiện hành:** mục 1–14 giữ bằng chứng và số kiểm của ngày ghi nhận, gồm các kết quả trước rollback. Mục 15 ghi đợt đồng bộ sau Week 5 ngày 01/11/2026 (D-61). Mục 17 ghi việc đơn giản hóa quy trình ngày 02/11/2026 (D-63). Không dùng kết quả cũ để suy ra cấu hình GitHub, số test hoặc code hiện tại.

## 1. Baseline

| Mục | Giá trị |
|---|---|
| Nhánh, commit | `main`, `984545ae9fdd11de4b0c09d90f1226b73dc795a3`; working tree sạch, trừ PDF chưa track |
| Nguồn | ASD-STE100 Issue 9 (2025-01-15), 434 trang, SHA-256 `d1f4ea9e7cd6e46b47aa9057209f99e78c0e9cfc4e27a5b07895b05c1a166431` |
| Phần đã đọc toàn bộ | General introduction (tr. i–viii), Part 1 (tr. 1-1-1 – 1-9-13), phần giới thiệu từ điển và danh sách lỗi thường gặp (tr. 2-0-1 – 2-0-18) |
| Phần tra theo mục | Từ điển Part 2 (tr. 2-1-…): chỉ các mục từ ghi trong tài liệu này và trong IT_TERMINOLOGY.md |
| Cấu trúc đã xác minh | 9 section, 53 rule (tr. vii); GR-1–GR-8 (tr. 1-9-9 – 1-9-13); 875 từ approved, 1274 từ not approved (tr. 2-0-3) |
| Kiểm tra baseline (Python 3.11.9, `.venv`) | `validate_docs.py` 443 pass, 0 fail; `ruff check .` pass; `mypy src` pass (29 tệp); `pytest -q -m "not data and not java and not slow and not network"` 121 pass, 7 deselected |

Ghi chú môi trường: chạy `pytest` bằng Python 3.14 của hệ thống (không có `numpy`) cho 1 test fail (`tests/test_extra_pool.py::test_cli_collect_stops_before_any_request`). Lỗi đó do môi trường, không do tài liệu; với `.venv` của dự án test đó pass.

## 2. Phương pháp

1. Đọc quy tắc trên PDF và ghi số trang in.
2. Tra từ điển: dựng một chỉ mục headword từ văn bản PDF (2089 dòng headword; con số khác 875 + 1274 vì có headword nhiều dòng và từ có nhiều từ loại). Mọi kết luận về một từ đều đọc lại ngữ cảnh của trang đó.
3. Quét heuristic để tìm ứng viên: dấu `;`, viết tắt Latin, dạng rút gọn, từ trong danh sách lỗi thường gặp, ứng viên bị động, present perfect, độ dài câu ước lượng theo Section 8 (code trong backtick, nội dung ngoặc đơn, liên kết tính một từ). Script nằm ngoài repo. Kết quả chỉ dùng để tìm ứng viên, **không phải số đo tuân thủ**.
4. Đọc tay từng ứng viên trong các tệp được phép sửa và quyết định `FIX`, `KEEP`, `REVIEW` hoặc `EXCLUDE`.
5. Với mỗi câu sửa: so nghĩa trước và sau (tác nhân, điều kiện, ngoại lệ, nhân quả, mức bắt buộc, số liệu, trạng thái), đếm từ thủ công theo Section 8.

## 3. Phân loại tài liệu tiếng Anh

| Tệp | Loại | Quyết định |
|---|---|---|
| `data/README.md` | thao tác và mô tả | `FIX` một phần |
| `models/README.md` | mô tả | `FIX` |
| `reproducibility/README.md` | mô tả | `FIX` (2 câu) |
| `README.md` | mô tả, một câu thao tác | `KEEP` và `REVIEW`; chỉ thêm một dòng vào bản đồ tài liệu. Trạng thái dự án, phát hiện nghiên cứu và cảnh báo khoa học được bảo vệ (mục 5.4) |
| `AGENTS.md`, `docs/PROJECT_SPEC.md`, `docs/DATA_SPEC.md`, `docs/ML_SPEC.md`, `docs/SYSTEM_SPEC.md` | spec ràng buộc | chỉ audit (`REVIEW`): CONTRIBUTING mục 6; `validate_docs.py` còn so khớp nguyên chuỗi trong DATA_SPEC, ML_SPEC, SYSTEM_SPEC |
| `docs/data/DATASET_CARDS.md` | dữ kiện dữ liệu | chỉ audit (`REVIEW`) |
| `docs/REFERENCES.md` | tham chiếu | trích dẫn `EXCLUDE`; ledger `REVIEW` |
| `CHANGELOG.md`, mục cũ của `reproducibility/decisions.md` | lịch sử | `EXCLUDE` |
| `reproducibility/folds.md` | sinh tự động (`scripts/make_folds.py`, dòng 67–88) | `EXCLUDE` |
| `docs/proposal/main_en.tex`, các PDF | đã phát hành | `EXCLUDE` |

## 4. Tổng quan heuristic

Chỉ dùng để định hướng. Đếm trên phần văn xuôi (bỏ khối code, bảng, tiêu đề); "câu" là ước lượng.

| Tệp | `;` | câu (ước lượng) | câu > 20 từ | câu > 25 từ | ứng viên bị động |
|---|---:|---:|---:|---:|---:|
| `README.md` | 22 | 52 | 18 | 12 | 13 |
| `AGENTS.md` | 25 | 62 | 11 | 2 | 8 |
| `data/README.md` | 5 | 17 | 5 | 1 | 6 |
| `models/README.md` | 2 | 7 | 2 | 1 | 1 |
| `reproducibility/README.md` | 1 | 3 | 0 | 0 | 0 |
| `docs/PROJECT_SPEC.md` | 56 | 97 | 30 | 18 | 29 |
| `docs/DATA_SPEC.md` | 94 | 234 | 71 | 44 | 59 |
| `docs/ML_SPEC.md` | 149 | 288 | 92 | 60 | 82 |
| `docs/SYSTEM_SPEC.md` | 98 | 145 | 36 | 23 | 31 |
| `docs/REFERENCES.md` | 1 | 69 | 6 | 0 | 0 |
| `docs/data/DATASET_CARDS.md` | 82 | 81 | 23 | 14 | 11 |

Sau khi sửa: `data/README.md` 0 `;`, 33 câu, 0 câu > 20 từ; `models/README.md` 0 `;`, 17 câu, 0 câu > 20 từ; `reproducibility/README.md` 0 `;`, 4 câu, 0 câu > 20 từ. Các mục khác trên toàn bộ tệp tiếng Anh: không có dạng rút gọn (Rule 4.2); không có đại từ phân biệt giới (GR-7); 2 viết tắt Latin (GR-6, mục 5.5).

## 5. Phát hiện và quyết định

### 5.1 `data/README.md`

| # | Dòng | Vấn đề | Rule (trang) | Rủi ro | Quyết định | Nhãn |
|---|---|---|---|---|---|---|
| F1 | 3 | Câu không có chủ ngữ và động từ ("Git-ignored working area for …"); *working area* là dạng `-ing` | 4.2 (1-4-3); 3.5 (1-3-4); *work area* là ví dụ của STE (1-1-12) | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F2 | 3 | Bị động khi tác nhân đã biết ("is committed"); *except* | 3.6 Method 4 (1-3-8); *except (prep)*: dùng cấu trúc khác (2-1-E12) | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F3 | 25 | Hai chỉ dẫn nằm trong ngoặc đơn của dòng "Steps (…)" | 5.2 (1-5-2); 5.4 (1-5-4); 4.3 (1-4-4); 8.3 (1-8-3) | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F4 | 27 | Bước 1 có hai chỉ dẫn liền nhau ("Clone … and check out …") | 5.2 (1-5-2): STE cho phép cặp như "Remove and discard the seal" | Thấp | `KEEP`; tách sẽ đổi số bước mà IMPLEMENTATION_PLAN tham chiếu | `REQUIRES-REVIEW` |
| F5 | 28 | *verify* not approved, thay bằng MAKE SURE (2-1-V2); thiếu mạo từ | 1.2, 1.3, 4.5 (1-4-8) | Trung bình: "make sure that … agree with" yếu hơn so khớp hash | `KEEP` | `REQUIRES-REVIEW` |
| F6 | 29 | *confirm* not approved (2-1-C16); đại từ *it* chưa rõ (GR-3, 1-9-11); *matches* | 1.2; *match (v)* (2-1-M4) | Trung bình | `KEEP` | `REQUIRES-REVIEW` |
| F7 | 30 | Dấu `;`; bị động khi tác nhân đã biết ("were frozen") | 8.1 (1-8-2); 3.6 (1-3-5) | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F8 | 30 | "Compare with the hashes …" thiếu tân ngữ. Tân ngữ đúng chưa rõ: hash của tệp hay hash canonical JSON của ánh xạ (`folds.md`) | 4.2 (1-4-3) | Cao | `KEEP` | `REQUIRES-REVIEW` |
| F9 | 31 | Ba chỉ dẫn trong một câu; dấu `;` | 5.2 (1-5-2); 8.1 | Thấp | `FIX`: tách thành bước con; câu giới hạn "must match" giữ nguyên văn, đặt ngay sau hành động (1-5-3) | `VERIFIED-ISSUE9` |
| F10 | 32 | Hai dấu `;`; *check (v)* | 8.1; *check (v)* (2-1-C7, 2-0-17) | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F11 | 32 | "is already collected": *already* not approved (2-1-A12); bị động; bước trộn văn mô tả và thao tác | 3.6; 4.3 (1-4-5) | Trung bình | `KEEP` | `REQUIRES-REVIEW` |
| F12 | 32 | *instead* not approved, thay bằng ALTERNATIVE (n) (2-1-I11). "As an alternative" làm mất nghĩa "đừng chạy lại" | 9.1 (1-9-2) | Cao | `KEEP` | `REQUIRES-REVIEW` |
| F13 | 33 | Không có động từ; dấu `;`; bị động có tác nhân "by the scripts" | 4.2; 8.1; 3.6 Method 1 (1-3-6) | Thấp | `FIX`; động từ thêm vào: RUN (TV), PUT (approved, 2-1-P18) | `VERIFIED-ISSUE9` |
| F14 | 33 | `git clone` ghi "(commit `1070c6b9`)" nhưng không có lệnh checkout commit đó | đúng kỹ thuật, không phải STE | Cao cho việc tái lập | `KEEP` | `REQUIRES-REVIEW` |
| F15 | 34 | Không có động từ ("Audits and EDA (counts only): …") | 4.2 (1-4-3) | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F16 | 36 | *Both*; bị động có tác nhân ("provided by their authors"); *provide*; hai chỉ dẫn trong một câu; *any* | *both*, *any* (2-0-17); *provide* (2-1-P16); 3.6 Method 1; 5.2 | Thấp | `FIX` | `VERIFIED-ISSUE9` |
| F17 | 36 | "are derived from": bị động hay past participle chỉ trạng thái (3.3)? *derived* mang nghĩa pháp lý (dữ liệu phái sinh) | 3.3 (1-3-2); 3.6 | Trung bình | `KEEP` | `REQUIRES-REVIEW` |
| F18 | 36 | So với DATA_SPEC §11, câu che thông tin thiếu "order codes" và "screenshot" | nhất quán nội dung (9.4) | Trung bình | `KEEP` (DATA_SPEC kiểm soát) | `REQUIRES-REVIEW` |
| F19 | nhiều | *run (v)* not approved (2-1-R17) | 1.12 (1-1-15) | — | `KEEP`; ghi vào IT_TERMINOLOGY.md | `REQUIRES-REVIEW` |

### 5.2 `models/README.md`

| # | Dòng | Vấn đề | Rule (trang) | Quyết định | Nhãn |
|---|---|---|---|---|---|
| M1 | 3 | Câu không có chủ ngữ ("Git-ignored. Holds …") | 4.2 (1-4-3); CONTAIN (v) (2-1-C19) | `FIX` | `VERIFIED-ISSUE9` |
| M2 | 12 | Câu liệt kê khoảng 28 từ (> 25); *every* | 6.3 (1-6-4); 4.3 (1-4-4); *every* → EACH (2-1-E11) | `FIX`: danh sách dọc | `VERIFIED-ISSUE9` |
| M3 | 12 | "the bundle evaluated in the Test event": bị động rút gọn | 3.3, 3.6 | `KEEP`: yêu cầu runtime | `REQUIRES-REVIEW` |
| M4 | 14 | Danh sách nối bằng `;` | 8.1 (1-8-2); 4.3 | `FIX` | `VERIFIED-ISSUE9` |
| M5 | 14 | "rather than publishing them": dạng `-ing`, hai chỉ dẫn | 3.5 (1-3-4); 5.2. Mức bắt buộc đối chiếu DATA_SPEC §11 ("not as a public model card") | `FIX` | `VERIFIED-ISSUE9` |
| M6 | 14 | *See* khi trỏ tới tài liệu | SEE (v) chỉ có nghĩa "nhìn bằng mắt", nghĩa khác dùng REFER (2-1-S5); 9.2 (1-9-6) | `FIX` | `VERIFIED-ISSUE9` |
| M7 | 14 | *licence* (chính tả Anh) | 1.14 (1-1-17) | `KEEP`: nhất quán với DATA_SPEC §11 | `REQUIRES-REVIEW` |

### 5.3 `reproducibility/README.md`

| # | Dòng | Vấn đề | Rule (trang) | Quyết định | Nhãn |
|---|---|---|---|---|---|
| P1 | 3 | Câu không có chủ ngữ và động từ | 4.2 (1-4-3) | `FIX` | `VERIFIED-ISSUE9` |
| P2 | 21 | Dấu `;` nối nguyên nhân và chỉ dẫn | 8.1 (1-8-2); từ nối THUS (4.4, 1-4-7) | `FIX` | `VERIFIED-ISSUE9` |

### 5.4 `README.md` (chỉ audit)

| # | Dòng | Vấn đề | Rule (trang) | Quyết định |
|---|---|---|---|---|
| R1 | 135 | Câu thao tác khoảng 26 từ với năm chỉ dẫn; "Course milestones: PROJECT_SPEC §10." không có động từ | 5.1 (1-5-1); 5.2; 4.2 | `REQUIRES-REVIEW`. Câu này bảo "freeze the fold manifests", nhưng dòng trạng thái (dòng 7) và `reproducibility/folds.md` ghi rằng manifest đã đóng băng ngày 2026-10-24 và không tạo lại. Cần nhóm quyết định nội dung trước, rồi mới viết lại thành danh sách dọc |
| R2 | 7 | Dòng trạng thái: 6 dấu `;`, khoảng 59 từ | 8.1; 6.3 | `KEEP`: trạng thái thực hiện được bảo vệ |
| R3 | 35–43, 139–145 | Phát hiện nghiên cứu và cảnh báo: `;`, câu dài; "may be product memorization" | 8.1; 6.3; *may* (2-1-M5) | `KEEP`: nội dung khoa học |
| R4 | 97 | *via* not approved, thay bằng THROUGH (2-1-V2) | 1.2 | `KEEP`: bảng công nghệ dạng liệt kê |
| R5 | 58 và `AGENTS.md` 11 | *behavior* và *behaviour* trong cùng bộ tài liệu | 1.14 (1-1-17); 9.4 (1-9-8) | `REQUIRES-REVIEW` (IT_TERMINOLOGY.md mục 6) |

### 5.5 Spec ràng buộc (chỉ audit)

| # | Vị trí | Vấn đề | Rule (trang) | Rủi ro | Quyết định |
|---|---|---|---|---|---|
| S1 | `docs/SYSTEM_SPEC.md` §9.3 (dòng 534–539) | Quy trình phát hành dùng `;`; lược tân ngữ ("Start locally", "Deploy"); "Rollback = …" không có động từ; *confirm* not approved; thiếu *that* | 8.1; 4.2; 5.2; GR-1 (1-9-9) | Trung bình (gate G5) | `REQUIRES-REVIEW`; đề xuất ở mục 7 |
| S2 | `AGENTS.md` 21 (rule 7) | Câu khoảng 37 từ, dấu `;`, ba động từ bị động ("are annotated … and scored", "is built", "is never edited") | 6.3; 8.1; 3.6 | Cao: luật dữ liệu | `REQUIRES-REVIEW` |
| S3 | `docs/PROJECT_SPEC.md` 160 (§7) | Một câu khoảng 134 từ (tiêu chí khoa học) | 6.3; 4.3 | Trung bình | `REQUIRES-REVIEW`: danh sách dọc |
| S4 | `docs/PROJECT_SPEC.md` 148 | `i.e.` | GR-6 (1-9-12) | Thấp | `REQUIRES-REVIEW`: "that is," |
| S5 | `docs/data/DATASET_CARDS.md` 62 | `e.g.` | GR-6 (1-9-12) | Thấp | `REQUIRES-REVIEW`: "for example" |
| S6 | `docs/ML_SPEC.md` 176 (§7.1) | Công thức huấn luyện: một câu khoảng 86 từ với nhiều `;` | 6.3; 8.1 | Trung bình | `REQUIRES-REVIEW`: danh sách dọc |
| S7 | `docs/SYSTEM_SPEC.md` 194 (§3.6) | Luật nhập trang sản phẩm: một câu khoảng 72 từ | 6.3; 4.3 | Trung bình | `REQUIRES-REVIEW`: danh sách dọc |
| S8 | các spec | *must*, *should*, *may* (bảng ở IT_TERMINOLOGY.md mục 5) | 2-0-17, 2-0-18 | Cao: đổi mức bắt buộc | `KEEP` |

## 6. Thay đổi đã áp dụng

Diff là nguồn chính xác; bảng dưới tóm tắt. Số từ đếm thủ công theo Section 8 (code trong backtick và nội dung ngoặc đơn tính một từ).

| # | Trước | Sau | Số từ sau |
|---|---|---|---|
| F1, F2 | Git-ignored working area for ViSpamReviews, UIT-ViSD4SA and the VietTrust-Eval annotations. Nothing in this folder except this README is committed. | This folder is a git-ignored work area for ViSpamReviews, UIT-ViSD4SA and the VietTrust-Eval annotations. From this folder, we commit only this README. | 14; 8 |
| F3 | Steps (on Windows: clone with `git clone …` so text files keep LF and their hashes, and run the scripts with `python -X utf8 -I …`): | If you use Windows, obey these two instructions in the steps that follow: · Clone the repositories with `git clone …`. This command keeps the LF line endings of the text files. Thus, the hashes of these files do not change. · Run the scripts with `python -X utf8 -I …`. · Steps: | 13; 5; 11; 9; 5 |
| F7 | The fold manifests (ML_SPEC §5.1) were frozen on 2026-10-24; `python … make_folds.py …` recreates identical files … | We froze the fold manifests (ML_SPEC §5.1) on 2026-10-24. The command `python … make_folds.py …` recreates identical files … | 8; 16 |
| F9 | Clone UIT-ViSD4SA and download `UIT-ViSFD.zip` (overlap check only), then run `python … insight_data_facts.py …`; the file hashes, counts and the three manifest hashes must match … | Do a check of `reproducibility/INSIGHT_DATA_FACTS.json`: (1) Clone UIT-ViSD4SA. (2) Download `UIT-ViSFD.zip` (overlap check only). (3) Run `python … insight_data_facts.py …`. The file hashes, counts and the three manifest hashes must match … | 5; 2; 3; 2; 16 |
| F10 | … a new run would give a different set; check the private copy against the recorded hash instead (…). … `configs/live/`; a rerun only validates an existing version. | … a new run would give a different set. Do a check of the private copy against the recorded hash instead (…). … `configs/live/`. A rerun only validates an existing version. | 13 (câu sửa) |
| F13 | External audit corpora (DATA_SPEC §17): `git clone …` (commit …) and the three CSV files of `tarudesu/ViOCD` at revision … into `data/external/ViOCD/`; hashes are checked by the scripts that read them. | Get the external audit corpora (DATA_SPEC §17): (1) Run `git clone …` (commit …). (2) Put the three CSV files of `tarudesu/ViOCD` at revision … into `data/external/ViOCD/`. The scripts that read these files do a check of their hashes. | 6; 3; 12; 12 |
| F15 | Audits and EDA (counts only): `…`, `…`, `…`, `…` (commands in …). | Run the audits and EDA (counts only) with `…`, `…`, `…` and `…` (commands in …). | 13 |
| F16 | Both corpora are provided by their authors for research use, and the annotations are derived from ViSpamReviews rows. Do not redistribute rows or annotations, and redact phone numbers, URLs and shop names in any figure or slide. | The authors of the two corpora supply them for research use, and the annotations are derived from ViSpamReviews rows. Do not redistribute rows or annotations. Redact phone numbers, URLs and shop names in all figures and slides. | 19; 6; 12 |
| M1 | Git-ignored. Holds checkpoints and release bundles. | This folder is git-ignored. It contains checkpoints and release bundles. | 4; 6 |
| M2 | A bundle contains ReviewGuard `safetensors` weights, …, `card.json` and a `manifest.json` with SHA-256 for every file. | A bundle contains: (danh sách dọc năm mục, mục cuối "A `manifest.json` with the SHA-256 of each file.") | 3; mỗi mục ≤ 8 |
| M4 | Backbone licences (…): `vinai/phobert-base` MIT; `…BamiBERT` BSD-3-Clause-Clear + …; `uitnlp/visobert` research use, … | The backbones have these licences (…): (danh sách dọc ba mục, nội dung giữ nguyên) | 6; mục dài nhất 13 |
| M5, M6 | The fine-tuned weights are derived from research-only data, so share them privately with the instructor rather than publishing them. See … | The fine-tuned weights are derived from research-only data. Thus, share them privately with the instructor. Do not publish them. Refer to … | 8; 7; 4; 5 |
| P1 | Public, aggregate-only evidence that lets anyone with data access reproduce the study. | This folder contains public, aggregate-only evidence that lets anyone with data access reproduce the study. | 15 |
| P2 | The repository `.gitignore` ignores `*.csv`; store tables here as Markdown or JSON. | The repository `.gitignore` ignores `*.csv`. Thus, store tables here as Markdown or JSON. | 5; 8 |

Kiểm tra giữ nghĩa:

- Không đổi lệnh, đường dẫn, hash, số, nhãn, tên tệp hay liên kết. Số bước 1–8 của `data/README.md` giữ nguyên.
- Mức bắt buộc giữ nguyên: "must match" và "must contain" giữ nguyên văn. "Do not publish them" khớp DATA_SPEC §11 ("not as a public model card").
- Phạm vi giữ nguyên: "only this README" tương đương "Nothing … except this README"; "all figures and slides" tương đương "any figure or slide"; hai mục chỉ dẫn cho Windows vẫn áp dụng cho các bước bên dưới.
- Quan hệ nhân quả giữ nguyên bằng THUS ("so" và dấu `;` nối nguyên nhân với chỉ dẫn).
- Tác nhân thêm vào là tác nhân đã có trong ngữ cảnh: "we" là nhóm dự án; "the authors" và "the scripts" có sẵn trong câu gốc.
- Câu dẫn mới duy nhất ("Do a check of `reproducibility/INSIGHT_DATA_FACTS.json`:") nêu đúng mục đích của bước 5, mà IMPLEMENTATION_PLAN gọi là "Kiểm lại".
- Động từ thêm vào ở F13 là PUT (trung tính về cách lấy tệp). Nếu nhóm muốn "Download", cần xác nhận nguồn tải.

Thay đổi khác: `.gitignore` thêm `ASD-STE100*.pdf`; `README.md` thêm một dòng vào bản đồ tài liệu; `CONTRIBUTING.md` mục 6 thêm một đoạn trỏ tới chính sách; `reproducibility/decisions.md` thêm D-46; `CHANGELOG.md` thêm mục Unreleased. Văn bản tiếng Anh mới trong các tệp đó có nhãn `STE-INSPIRED`.

## 7. Đề xuất cho spec ràng buộc

Đề xuất cho S1 (`docs/SYSTEM_SPEC.md` §9.3). Chỉ áp dụng qua PR riêng theo CONTRIBUTING mục 6. Tân ngữ thêm vào ("the image") và câu cuối cần người phụ trách triển khai xác nhận. Nếu tách bước thì số bước thay đổi, nên cần kiểm tra các chỗ tham chiếu.

```text
1. Build the image from a tagged commit. Record the image digest.
2. Start the image locally. Make sure that `/readyz` passes. Then, run the smoke and E2E tests.
3. Deploy the image. Run the load test. Record the results in `reproducibility/release.md`.
4. Make sure that the UI footer `bundle_id` is the same as the evaluated bundle in the report.
5. Run the secret/data scan on the repository and on the image file list.
6. To roll back, deploy the previous image digest again. The image contains the bundle and the code.
```

Các mục S2–S7: đề xuất hướng sửa (danh sách dọc, tách câu, thay viết tắt Latin), chưa viết lại vì nội dung là luật dữ liệu, giao thức hoặc tiêu chí khoa học.

## 8. Kiểm tra sau khi sửa

| Lệnh | Kết quả |
|---|---|
| `git diff --check` | PASS |
| `python -I scripts/validate_docs.py .` | PASS — 468 pass, 0 fail (baseline 443; 25 kiểm tra mới: UTF-8, fence và liên kết của các tệp và dòng mới) |
| `ruff check .` | PASS |
| `mypy src` | PASS (29 tệp) |
| `pytest -q -m "not data and not java and not slow and not network"` | PASS — 121 pass, 7 deselected |

Các lệnh chạy bằng Python 3.11.9 trong `.venv` của dự án. Không dùng dữ liệu nghiên cứu.

## 9. Trạng thái tuân thủ

- `VERIFIED-ISSUE9`: các yêu cầu cụ thể của F1–F3, F7, F9, F10, F13, F15, F16, M1, M2, M4–M6, P1, P2. Mỗi yêu cầu đã đối chiếu với trang ghi trong bảng, và câu sau khi sửa đáp ứng yêu cầu đó cùng giới hạn độ dài câu (đếm thủ công).
- **Không công bố**: không tệp nào và không câu sửa nào được xác nhận tuân thủ STE đầy đủ. Một số từ trong câu đã sửa vẫn chưa approved và được giữ có chủ đích (*run*, *identical*, *instead*, *match*, *refuses*, *overwrite*, *derived*) hoặc là TN, TV đang chờ duyệt.
- `STE-INSPIRED`: văn bản tiếng Anh mới trong D-46, CHANGELOG và dòng mới của README.
- `REQUIRES-REVIEW`: F4–F6, F8, F11, F12, F14, F17–F19, M3, M7, R1–R5, S1–S8 và toàn bộ IT_TERMINOLOGY.md.
- `EXCLUDED`: các tệp ở mục 3 có quyết định `EXCLUDE`, tài liệu tiếng Việt, code và văn bản máy đọc.

## 10. Rủi ro và việc còn mở (sau D-47)

1. Phần lớn văn xuôi của các spec chưa được viết lại theo STE. Sau D-47 còn (ước lượng heuristic): `AGENTS.md` 23 dấu `;`, `docs/PROJECT_SPEC.md` 46, `docs/DATA_SPEC.md` 94, `docs/ML_SPEC.md` 138, `docs/SYSTEM_SPEC.md` 92, `docs/data/DATASET_CARDS.md` 82. D-46 đã bác phương án viết lại toàn bộ. Chỉ sửa từng đoạn, khi người phụ trách nội dung đọc lại đoạn đó.
2. Một số từ chưa approved được giữ có chủ đích vì thay sẽ đổi nghĩa (*identical*, *instead*, *match*, *derived*, *refuses*, *overwrite*). Danh sách và lý do ở [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 4.
3. *must*, *should*, *may* trong spec giữ nguyên (S8).
4. Số liệu heuristic là ước lượng. Dự án không có công cụ kiểm tra STE chính thức và chưa có người đã qua đào tạo STE duyệt lại.

## 11. Cập nhật D-47

Chủ dự án giao quyền quyết định các mục `REQUIRES-REVIEW` của mục 5 và 7. Bảng dưới ghi quyết định cho từng mục. Số dòng là số dòng trước D-47.

| Mục | Quyết định | Căn cứ |
|---|---|---|
| F4 | `KEEP` | STE cho phép cặp hành động liền nhau như "Remove and discard the seal" (tr. 1-5-2); tách bước sẽ đổi số bước mà IMPLEMENTATION_PLAN tham chiếu |
| F5 | `FIX`: "Make sure that the archive and file SHA-256 values are the same as the values in DATA_SPEC §2." | *verify* → MAKE SURE (2-1-V2). "Are the same as" giữ nghĩa so khớp chính xác |
| F6 | `FIX`: tách thành "Run …" và "Make sure that `data/DATA_FACTS.check.json` is the same as `reproducibility/DATA_FACTS.json` (…)" | *confirm* (2-1-C16), GR-3 (1-9-11). Khớp README Quick start ("must equal") và IMPLEMENTATION_PLAN ("giống từng byte") |
| F8 | `FIX`: script in SHA-256 của mỗi manifest và ghi lại `reproducibility/folds.md`; so các giá trị in ra với cột Assignments SHA-256 | Đúng kỹ thuật: `scripts/make_folds.py` in JSON `sha256` (canonical SHA-256 của ánh xạ row → fold) và ghi tệp tóm tắt |
| F11 | `FIX`: "We collected VietTrust-Live …" | 3.6 Method 4 (1-3-8); *already* (2-1-A12) |
| F12 | `KEEP` *instead* | Giữ nghĩa "đừng chạy lại để kiểm tra" |
| F14 | `FIX`: thêm `git -C data/external/ViLexNorm checkout 1070c6b9b00830fad278f48d9797df9ae1c942ac`; ghi tên ba tệp ViOCD và revision đầy đủ | Đúng kỹ thuật: `src/reviewtrust/data/fingerprints.py` ghim commit và hash từng tệp; các script đọc tệp kiểm tra hash |
| F17 | `KEEP` *derived* | Thuật ngữ pháp lý (dữ liệu phái sinh), DATA_SPEC §11 dùng cùng từ |
| F18 | `FIX`: thêm *order codes*, *screenshots* và trỏ tới DATA_SPEC §11 | DATA_SPEC kiểm soát dữ kiện dữ liệu |
| F19 | *run* là TV của dự án | [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 3 |
| M3 | `KEEP` | Câu yêu cầu runtime, nghĩa rõ |
| M7, R5 | `FIX`: chính tả Mỹ | Rule 1.14 (1-1-17) |
| R1 | `FIX`: README nêu manifest đã đóng băng (ROADMAP D04) và trỏ tới bước 4 của `data/README.md` để tạo lại đúng các tệp đó; các việc tiếp theo thành danh sách dọc; "For the course milestones, refer to PROJECT_SPEC §10." | 4.1 (1-4-2: thông tin phải chính xác); 4.2; 4.3; 5.2 |
| R2, R3 | `FIX` dấu câu: dấu `;` thành dấu chấm, chữ giữ nguyên. *may* trong cảnh báo khoa học giữ nguyên: nghĩa khả năng, và câu cảnh báo phải giữ nguyên trong báo cáo | 8.1 (1-8-2) |
| R4 | `FIX`: *via* → *through* | 2-1-V2 |
| S1 | `FIX`: SYSTEM_SPEC §9.3, vẫn 6 bước; tân ngữ "the image", "a local container from the image" | 8.1; 4.2; 5.2; GR-1 |
| S2 | `FIX`: AGENTS rule 7 bỏ `;`; "Its test subset" → "The VietTrust-Eval test subset" | 8.1; GR-3 (1-9-11) |
| S3, S6, S7 | `FIX`: danh sách dọc, từng mệnh đề giữ nguyên (PROJECT_SPEC §7 Scientific và Engineering, ML_SPEC §7.1, SYSTEM_SPEC §3.6) | 4.3 (1-4-4); 6.3 (1-6-4); 8.1 |
| S4, S5 | `FIX`: *i.e.* → *that is*; *e.g.* → *for example* | GR-6 (1-9-12) |
| S8 | `KEEP` | Đổi từ chuẩn mực sẽ đổi mức bắt buộc |

Sửa thêm: README dòng 88 ("aspect × sentiment on UIT-ViSD4SA, in-domain test on VietTrust-Eval") và dòng 98 ("Java, used by PhoBERT and the TF-IDF word branch") bỏ dấu `;`. CONTRIBUTING mục 2: review không bắt buộc, đúng với branch protection của `main` (0 lượt duyệt).

**Chính tả (Rule 1.14):** 73 dòng trong 10 tệp. Các cặp từ: *labelled* → *labeled* (24), *unlabelled* → *unlabeled* (18, gồm chữ hoa đầu), *licence(s)* → *license(s)* (16), *labelling* → *labeling* (6), *summarise(s)* → *summarize(s)* (5), *behaviour(al)* → *behavior(al)* (5), *modelling* → *modeling* (2), *analyses* (động từ) → *analyzes* (2), *relabelled*, *recognise*, *favours*, *defence*, *analysed* (mỗi từ 1). Chỉ đổi văn xuôi; không đổi code span, URL, khóa, code, tài liệu lịch sử và tài liệu tiếng Việt.

**Kiểm tra giữ nghĩa:** không đổi lệnh có sẵn, hash, số, nhãn hay liên kết; chỉ thêm một lệnh `git checkout` (F14) và tên tệp ViOCD lấy từ `fingerprints.py`. Các danh sách dọc giữ nguyên từng mệnh đề và thứ tự. Không validator, test hay tài liệu nào phụ thuộc vào các câu đã đổi. Bản tiếng Việt của bước rollback (IMPLEMENTATION_PLAN) có cùng nghĩa.

**Chỉ số heuristic sau D-47:**

| Tệp | `;` | câu > 20 từ | câu > 25 từ |
|---|---:|---:|---:|
| `README.md` | 0 trong văn xuôi tiếng Anh | 14 | 8 |
| `AGENTS.md` | 23 | 10 | 0 |
| `data/README.md` | 0 | 0 | 0 |
| `models/README.md` | 0 | 0 | 0 |
| `reproducibility/README.md` | 0 | 0 | 0 |
| `docs/PROJECT_SPEC.md` | 46 | 30 | 17 |
| `docs/ML_SPEC.md` | 138 | 92 | 59 |
| `docs/SYSTEM_SPEC.md` | 92 | 35 | 21 |

**Kiểm tra sau D-47** (Python 3.11.9, `.venv`):

| Lệnh | Kết quả |
|---|---|
| `git diff --check` | PASS |
| `python -I scripts/validate_docs.py .` | PASS — 472 pass, 0 fail |
| `ruff check .` | PASS |
| `mypy src` | PASS (29 tệp) |
| `pytest -q -m "not data and not java and not slow and not network"` | PASS — 121 pass, 7 deselected |

**Trạng thái sau D-47:**

- `VERIFIED-ISSUE9`: thêm các yêu cầu cụ thể của F5, F6, F11, M7, R1–R5, S1–S7, mỗi yêu cầu theo rule và trang trong bảng trên.
- F8, F14, F18: sửa vì đúng kỹ thuật và nhất quán với DATA_SPEC, không phải yêu cầu của STE.
- Vẫn **không công bố** tệp nào tuân thủ STE đầy đủ (mục 10).

## 12. Cập nhật D-48: rà soát toàn bộ văn bản Markdown tiếng Anh

Yêu cầu của chủ dự án (2026-10-25): rà soát mọi tệp Markdown phù hợp với ASD-STE100 Issue 9 và sửa cho chính xác nhất, không sai sót. D-48 thay điểm 1 và điểm 3 của mục 10: D-46 bác phương án viết lại toàn bộ, và S8 giữ nguyên từ chuẩn mực. Ranh giới mới ở [STE_POLICY_VI.md](STE_POLICY_VI.md) mục 2 và mục 9.

### 12.1 Phạm vi

Repo có 29 tệp `.md` được Git theo dõi. Phân loại:

| Nhóm | Tệp | Quyết định |
|---|---|---|
| Tiếng Anh, sửa | `README.md`, `AGENTS.md`, `data/README.md`, `models/README.md`, `reproducibility/README.md`, `docs/PROJECT_SPEC.md`, `docs/DATA_SPEC.md`, `docs/ML_SPEC.md`, `docs/SYSTEM_SPEC.md`, `docs/data/DATASET_CARDS.md`, `docs/REFERENCES.md` | Rà từng câu |
| Tiếng Việt | `CONTRIBUTING.md`, `.github/pull_request_template.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/DELIVERABLES.md`, `docs/PROJECT_GUIDE_VI.md`, `docs/data/DATA_UPGRADE_VI.md`, `docs/annotation/HUONG_DAN_GAN_NHAN.md`, `docs/proposal/README.md`, `docs/writing/*.md` | `EXCLUDED` |
| Lịch sử | `CHANGELOG.md` (mục cũ), `reproducibility/decisions.md` (mục cũ), `docs/history/*.md` (3 tệp), sổ đăng ký quyết định PROJECT_SPEC §12 | `EXCLUDED`. Mục mới của D-48 viết theo hướng `STE-INSPIRED` |
| Sinh tự động | `reproducibility/folds.md` | `EXCLUDED` |

### 12.2 Phương pháp

1. Đọc từng câu, xác định loại văn bản (thao tác hoặc mô tả).
2. Cấu trúc: không dấu `;` (Rule 8.1, tr. 1-8-2); câu thao tác ≤ 20 từ, câu mô tả ≤ 25 từ (Rule 5.1, tr. 1-5-1; Rule 6.3, tr. 1-6-4); đoạn ≤ 6 câu (Rule 6.6, tr. 1-6-7); danh sách dọc (Rule 4.3, tr. 1-4-4); mệnh lệnh cho chỉ dẫn và điều kiện đứng trước (Rule 5.3–5.4); thể chủ động với tác nhân đã biết: "we", "the team", "the app", "the collector" (Rule 3.6, Method 4, tr. 1-3-8); không viết tắt Latin (GR-6, tr. 1-9-12).
3. Từ vựng: mỗi từ thay đã tra Part 2, ghi trang ở [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 4. TV mới (*fit*, *evaluate*, *label*, *implement*, *serve*, *pass*…) ghi ở mục 3 cùng lý do.
4. Từ chuẩn mực: đổi theo nghĩa của từng câu, không đổi mức bắt buộc ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 2.3).
5. Kiểm tra bất biến và word diff cho mỗi tệp ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 9), rồi chạy validator.

### 12.3 Kết quả theo tệp

Số dòng: `git diff --numstat main...HEAD`. Các cột còn lại là ước lượng heuristic (Section 8: code span, nội dung trong ngoặc, quoted text, số kèm đơn vị tính một từ), trước D-48 là nhánh `main` ngày 2026-10-25.

| Tệp | Dòng +/− | Câu > 25 từ | Dòng văn xuôi có `;` | Dòng bảng có `;` | Đoạn > 6 câu |
|---|---:|---:|---:|---:|---:|
| `README.md` | 53 / 39 | 8 → 2 | 0 → 0 | 6 → 0 | 1 → 0 |
| `AGENTS.md` | 50 / 35 | 0 → 0 | 19 → 0 | 0 → 0 | 0 → 0 |
| `data/README.md` | 1 / 1 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| `models/README.md` | 1 / 1 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| `reproducibility/README.md` | 5 / 5 | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| `docs/PROJECT_SPEC.md` | 191 / 97 | 17 → 0 | 24 → 0 | 71 → 38 | 0 → 0 |
| `docs/DATA_SPEC.md` | 226 / 148 | 44 → 3 | 53 → 0 | 30 → 0 | 0 → 0 |
| `docs/ML_SPEC.md` | 422 / 171 | 59 → 0 | 68 → 0 | 26 → 0 | 1 → 0 |
| `docs/SYSTEM_SPEC.md` | 217 / 108 | 21 → 0 | 46 → 0 | 21 → 0 | 1 → 0 |
| `docs/data/DATASET_CARDS.md` | 73 / 54 | 14 → 1 | 44 → 0 | 5 → 0 | 0 → 0 |
| `docs/REFERENCES.md` | 34 / 25 | 0 → 0 | 1 → 0 | 16 → 0 | 0 → 0 |

Các dòng còn lại sau D-48:

- 38 dòng bảng có `;` của PROJECT_SPEC đều nằm trong sổ đăng ký quyết định §12 (lịch sử).
- 6 "câu > 25 từ" là lỗi tách câu của heuristic, không phải câu dài thật: dòng công nghệ của README nối bằng dấu "·"; tiêu đề in đậm đứng trước câu; câu bắt đầu bằng "✔", "κ" hoặc "≤". Đọc tay: mỗi câu ≤ 25 từ.

### 12.4 Kiểm tra bất biến (11 tệp, so với `main`)

- Khối code, tiêu đề, liên kết, tham chiếu `§` và quoted text: không đổi.
- Không mất số, code span hay ID quyết định nào. Các phần thêm chỉ là lặp lại khi tách câu (ví dụ ML_SPEC thêm `L`, `M4_E`, `C`, `q`, `simple`) và số thứ tự của danh sách mới.
- Một định danh bỏ đi: DATA_SPEC §13.1 "the repository README carries no license file" thành "The repository has no license file" (cùng dữ kiện, ledger V16).
- Các lần chia đoạn theo Rule 6.6 chỉ thêm dòng trống: so sánh sau khi gộp khoảng trắng cho kết quả giống hệt.
- `python -I scripts/validate_docs.py .`: 0 fail sau mỗi commit.

### 12.5 Ngoại lệ và mục cần duyệt

| Mục | Vị trí | Quyết định | Lý do |
|---|---|---|---|
| *per* trong tỉ lệ | SYSTEM_SPEC §3.6, §6, §9.2; DATA_SPEC §15; bảng rủi ro PROJECT_SPEC; REFERENCES V11 | `KEEP` | Đơn vị kép ("per IP per 10 seconds"); số kèm đơn vị tính một từ (Rule 8.6, tr. 1-8-6) |
| *except* | ML_SPEC §7.5 | `KEEP` | Chuỗi validator "except the loss study: 80 fits" |
| *beyond* | ML_SPEC §17.7 | `KEEP` | Tên metric "Beyond the guard" |
| *identical*, *match* | DATA_SPEC, ML_SPEC, `data/README.md` | `KEEP` | So tệp, hash, số đếm ([IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 4) |
| *limitation(s)* | ML_SPEC, SYSTEM_SPEC, PROJECT_SPEC | `KEEP` | *limit* đã mang nghĩa giới hạn số ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 9) |
| *forbid(s)* | Dataset cards B3, B5, B6 | `REQUIRES-REVIEW` | Thuật lại điều khoản pháp lý; không có mục từ. Phương án: "does not let …" (LET, tr. 2-1-A12) |
| *honest(ly)*, *genuine* | README (mục cảnh báo); PROJECT_SPEC §4, §5, §6.2, §13; ML_SPEC §9; định nghĩa có ngoặc kép ở ML_SPEC §17.3 | `REQUIRES-REVIEW` | Từ khái niệm; trong định nghĩa có ngoặc kép thì không đổi |
| *faithful*, *false*, *valid*, *derived*, *artificial* | PROJECT_SPEC, DATA_SPEC, ML_SPEC, SYSTEM_SPEC | `KEEP` | Thuật ngữ khái niệm, pháp lý hoặc kỹ thuật (*valid fit*, *derived data*) |
| *see* với nghĩa "mô hình đã gặp dữ liệu" | ML_SPEC §5.1, §16.2, §17.2, §17.7; SYSTEM_SPEC §8 | `REQUIRES-REVIEW` | SEE (v) approved chỉ với nghĩa nhìn (tr. 2-1-S5) |
| Tiêu đề và tên gọi | Tiêu đề README "…every rubric item", ML_SPEC §1.3 "(verified)", gate "G0 data verified", "Verification ledger" | `KEEP` | Liên kết neo và tên gọi (TN) |
| Tiêu đề cột "Need" | PROJECT_SPEC §2 (bảng persona) | `KEEP` | Tên cột |
| Cửa sổ phủ định của I0 | ML_SPEC §16.3 ("flipped by a negator in the three preceding words") | `REQUIRES-REVIEW` | Bản gốc và IMPLEMENTATION_PLAN ("phủ định trong ba từ trước") không nói ba từ đứng trước từ nào. Cách hiểu hợp lý: ba từ trước mỗi từ cảm xúc. Quyết định khi viết `apply_i0` và ghi vào `decisions.md` |
| "Verify a buyer" → "Make sure that a reviewer bought the product" | PROJECT_SPEC §5 (non-goals) | `FIX`, `REQUIRES-REVIEW` | *verify* (tr. 2-1-V2). Câu mới chọn nghĩa "xác minh người mua đã mua hàng"; cần người duyệt xác nhận |
| Trường API "Required" → "Mandatory" | SYSTEM_SPEC §3.1, §3.4, §3.8 | `FIX` | *required* not approved (tr. 2-0-17); MANDATORY approved (tr. 2-1-M2). Khóa JSON không đổi |

### 12.6 Thay đổi làm rõ nghĩa (không đổi quy tắc)

- Dung sai: "within 0.005" → "the difference … is 0.005 or less"; "within 0.002" → "a difference of 0.002 or less"; "`t` is not within 1e-4 of a bound" → "`t` is more than 1e-4 from each bound"; "within 1e-4 absolute" → "an absolute difference of 1e-4 or less" (WITHIN: IN … OR LESS, tr. 2-1-W6).
- "bounded to [1, 10]" → "keep the value in the range [1, 10]. A value less than 1 becomes 1. A value more than 10 becomes 10."
- "(one per comment)" → "(no comment has more than one)" ở dataset card A2 và bảng audit của DATA_SPEC §7, vì "one for each comment" có thể bị đọc là "mỗi comment có một".
- "Never cut, because they answer RQ1: …" → danh sách dọc bốn mục, giữ nguyên từng mục.

### 12.7 Kiểm tra sau D-48 (Python 3.11.9, `.venv`)

| Lệnh | Kết quả |
|---|---|
| `git diff --check` | PASS |
| `python -I scripts/validate_docs.py .` | PASS — 484 pass, 0 fail (số kiểm tra tăng từ 472 vì có thêm 12 liên kết nội bộ trong `docs/writing/`; validator kiểm tra từng liên kết) |
| `ruff check .` | PASS |
| `mypy src` | PASS (29 tệp) |
| `pytest -q -m "not data and not java and not slow and not network"` | PASS — 121 pass, 7 deselected |

### 12.8 Trạng thái sau D-48

- `VERIFIED-ISSUE9` cho các yêu cầu cụ thể sau, trên 11 tệp tiếng Anh: Rule 8.1 (không dấu `;` trong văn xuôi và bảng, trừ sổ đăng ký lịch sử); Rule 6.6 (theo heuristic, mỗi đoạn ≤ 6 câu); mỗi từ thay ở [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 4 theo mục từ và trang đã ghi.
- `STE-INSPIRED`: độ dài câu (đếm heuristic, đọc tay các trường hợp biên), thể chủ động, danh sách dọc.
- `REQUIRES-REVIEW`: các mục ở 12.5.
- **Không công bố** tệp nào tuân thủ STE đầy đủ: còn TN và TV của dự án, các ngoại lệ ở 12.5, và chưa có người đã qua đào tạo STE duyệt lại.

## 13. Cập nhật D-49: đóng các mục chờ duyệt của §12.5

Quyết định của chủ dự án (2026-10-25):

1. Cửa sổ phủ định của I0 là ba token ngay trước mỗi từ cảm xúc, chỉ trong cùng mệnh đề. Quy tắc phủ định kép và các trường hợp biên: chủ dự án chọn từ đề xuất (mục 13.1).
2. VietTrust không có chức năng kiểm chứng giao dịch mua hàng của người viết review.
3. Giữ thuật ngữ nghiên cứu hoặc pháp lý khi cần để giữ nghĩa. Với *see*, ưu tiên cách nói chính xác về dữ liệu huấn luyện.
4. Không yêu cầu tuân thủ STE 100%. Không đổi ràng buộc khoa học nào chỉ để đạt STE ([STE_POLICY_VI.md](STE_POLICY_VI.md) mục 2, điểm 6).

### 13.1 Quy tắc phủ định của I0 (ML_SPEC §16.3)

| Điểm | Nguồn quyết định | Nội dung |
|---|---|---|
| Cửa sổ | Chủ dự án (quyết định 1) | Tối đa ba token ngay trước mỗi từ cảm xúc, trong cùng mệnh đề |
| Phủ định kép | Chủ dự án chọn từ bốn phương án | Đếm chẵn/lẻ: lẻ thì đổi dấu, chẵn thì giữ. Cửa sổ dừng tại từ cảm xúc đứng trước gần nhất |
| Token được đếm | Chủ dự án chọn từ hai phương án | Chỉ token có chữ cái hoặc chữ số; bỏ qua token chỉ gồm dấu câu hoặc emoji |
| Quy tắc biên | Chủ dự án chọn cả bốn đề xuất | So khớp nguyên token (NFC, chữ thường); token đầu của "không những", "chẳng những", "không chỉ" không phải phủ định; phủ định không là từ cảm xúc (bỏ khi rà lexicon); bảng 8 ví dụ làm fixture cho unit test |
| Từ NEUTRAL có giá trị 0; phủ định đứng sau không có tác dụng | Suy ra từ quy tắc cũ (tổng có dấu, cửa sổ chỉ ở phía trước) | Ghi rõ, không phải quyết định mới |
| Cụm cảm xúc là bigram | Chủ dự án (review PR #8) | Cửa sổ tính từ token ngay trước token đầu của cụm; dừng tại token cuối của cụm đã khớp đứng trước gần nhất |
| Unigram và bigram chồng lấn | Chủ dự án chọn từ hai phương án (review PR #8) | Khớp trái sang phải; tại mỗi token bigram được ưu tiên; mỗi token thuộc tối đa một cụm; hai bigram chung token thì bigram bên trái thắng. Phương án bị loại: tính mọi cụm khớp (một từ bị tính hai lần và có thể đổi dấu, ví dụ "pin rất tốt camera kém" thành dương) |
| Bigram có chứa phủ định | Chủ dự án chọn từ hai phương án (review PR #8) | Giữ với giá trị đã khai thác (ví dụ `không ổn`); phủ định trong cụm thuộc về cụm, không nằm trong cửa sổ nào. Phương án bị loại: bỏ mọi cụm có phủ định (mất thành ngữ như `không sao`) |
| Bảng ví dụ | Chủ dự án (review PR #8) | Bảng là kết quả mong đợi của quy tắc, không phải gold sentiment. Hai hàng là giới hạn đã biết của I0: `không có màu nào đẹp` (phủ định ở xa hơn ba token) và `có tốt không` (câu hỏi). Quy tắc không đổi vì hai hàng này. Thêm bảng 5 ví dụ có bigram |

Phương án bị loại cho phủ định kép: "có phủ định là đảo một lần" (sai với "không phải không tốt"); "chẵn/lẻ trên đúng ba token" (sai với "không đẹp không bền"); "từ hai phủ định thì giá trị 0" (bỏ cả những phủ định kép rõ nghĩa).

Không dùng dữ liệu nào để ra các quyết định này (không Train, Dev, Test hay VietTrust-Eval). Các ví dụ do người viết, không phải dòng của corpus. Một bản cài đặt thử trong thư mục tạm (không commit) cho đúng kết quả mong đợi của cả 13 ví dụ (8 ví dụ từ đơn, 5 ví dụ bigram) và hai trường hợp `k` ("giá 500 k tốt" → dương, "k tốt" → âm). `apply_i0` vẫn chưa được viết (ROADMAP B07).

### 13.2 Các mục khác của §12.5

| Mục | Quyết định | Thay đổi |
|---|---|---|
| "Make sure that a reviewer bought the product" (PROJECT_SPEC §5) | Đóng, giữ câu | Không đổi văn bản. Khớp quyết định 2 và DATA_SPEC §15.2 (bỏ dữ liệu đơn hàng khi thu thập) |
| *forbid* (dataset cards B3, B5, B6) | Đóng, `KEEP` | Không đổi (thuật ngữ pháp lý) |
| *honest(ly)*, *genuine* | Đóng, `KEEP` | Không đổi (thuật ngữ nghiên cứu) |
| *see* về mô hình hoặc dữ liệu | Đóng, `FIX` 11 câu và 1 tiêu đề cột (12 lần xuất hiện) | ML_SPEC §5.1, §7.3, §16.2 (2 câu), §17.2, §17.7; DATA_SPEC §6 (tiêu đề cột), §14.3, §15.4; PROJECT_SPEC §10; SYSTEM_SPEC §8; README. Giữ 4 câu về người nhìn thật (AGENTS rule 7, DATA_SPEC §14.3 và §15.3, SYSTEM_SPEC §3.2), từ *unseen* và sổ quyết định PROJECT_SPEC §12 |

ML_SPEC §16.2 nay nói rõ hơn: ReviewInsight không dùng nhãn ViSpamReviews làm đầu vào hay nhãn huấn luyện, và lựa chọn runtime của §16.6 chỉ dùng chúng để chọn các review gold NO-SPAM. Câu cũ ("does not see") bỏ sót việc dùng thứ hai này.

### 13.3 Kiểm tra sau D-49 (Python 3.11.9, `.venv`)

| Lệnh | Kết quả |
|---|---|
| `git diff --check` | PASS |
| `python -I scripts/validate_docs.py .` | PASS — 485 pass, 0 fail (thêm 1 kiểm tra cho liên kết mới tới STE_POLICY_VI) |
| `ruff check .` | PASS |
| `mypy src` | PASS (29 tệp) |
| `pytest -q -m "not data and not java and not slow and not network"` | PASS — 121 pass, 7 deselected |
| Kiểm tra bất biến so với `main` (README, PROJECT_SPEC, DATA_SPEC, ML_SPEC, SYSTEM_SPEC) | Không mất số, code span, liên kết, tham chiếu `§` hay tiêu đề nào. Chỉ có phần thêm: quy tắc và bảng ví dụ của §16.3, tham chiếu §16.6 và §16.3 mới |

### 13.4 Còn mở

- Danh sách phủ định chưa có dạng không dấu và teencode (*khong*, *hok*, *hem*, *kh*, *kg*). Chỉ được thêm khi có bằng chứng của UIT-ViSD4SA Train/Dev, với phiên bản mới, trước G2a. Chưa quyết định.
- Cờ `negation` trong `src/reviewtrust/data/quality.py` chỉ là chỉ báo EDA (đếm mọi token có trong danh sách). Nếu `apply_i0` dùng lại hằng `NEGATORS`, nó phải tự thêm quy tắc `k` sau chữ số và ngoại lệ "không những".
- Mục 12.8 vẫn đúng, trừ dòng `REQUIRES-REVIEW`: các mục của 12.5 đã đóng ở mục 13. Dự án không công bố tệp nào tuân thủ STE đầy đủ, và theo quyết định 4 thì cũng không đặt mục tiêu đó.

## 14. Cập nhật D-50: tài liệu khớp với trạng thái hiện tại

Yêu cầu của chủ dự án (2026-10-25): rà soát kỹ toàn bộ 29 tệp Markdown để mọi tệp khớp nhau và khớp với repo; tệp tiếng Anh sửa theo ASD-STE100 Issue 9.

### 14.1 Cách rà

- Đọc toàn bộ tệp còn hiệu lực (không đọc lại `docs/history/` và mục cũ của `CHANGELOG.md`, `decisions.md`).
- Kiểm tự động: mọi mã việc ROADMAP được nhắc tới phải có trong ROADMAP; mọi mã quyết định phải có trong `decisions.md` và trong sổ đăng ký PROJECT_SPEC §12; đường dẫn trong code span phải tồn tại hoặc là tệp kế hoạch; số liệu then chốt so giữa các tệp (dạng `14,284` và `14.284`); trạng thái từng mã việc giữa ROADMAP và IMPLEMENTATION_PLAN.
- Đối chiếu với repo và GitHub: tệp có thật trong `configs/`, `scripts/`, `src/`, `reproducibility/`; nhánh đã merge; branch protection của `main` (`gh api`).

### 14.2 Sửa

| Loại | Chỗ sửa |
|---|---|
| Tham chiếu tới việc đã bỏ (PR #2: T01, D12) | DATA_SPEC §11, `models/README.md`, danh sách mục chờ trong `decisions.md`. Mục D-28 cũ giữ nguyên (lịch sử) |
| Số lượt gán nhãn Live + Anchor (382 mục, ≈ 1,6 giờ) | IMPLEMENTATION_PLAN A06, hướng dẫn gán nhãn §7 (giữ bản 3.3.0, quyết định của chủ dự án). DATA_SPEC §15.6 ghi rõ 345 mục là số của riêng v1 |
| Trạng thái nhánh dữ liệu (đã merge, PR #4) | DATA_UPGRADE_VI (đầu tệp, §2, §10) |
| Danh sách chính sách và tập dữ liệu | PROJECT_GUIDE_VI (4 tập Test, P_rand), DELIVERABLES (P_rand, VietTrust-Live, các bộ dữ liệu theo vai trò, bảng RQ3c) |
| Mức Tối thiểu có M5 | PROJECT_GUIDE_VI §11 |
| Review PR không bắt buộc (D-47) | PROJECT_GUIDE_VI §9, §10; IMPLEMENTATION_PLAN mục 1, 2.1, 2.4, T02 |
| Lệnh và trạng thái cài đặt, test | CONTRIBUTING §1, §3; mẫu PR; IMPLEMENTATION_PLAN 2.1, 2.2, 2.4 (bộ lọc pytest giống CI) |
| Trạng thái T02 (kiểm 25/10/2026) | ROADMAP, IMPLEMENTATION_PLAN |
| Dải quyết định | README, PROJECT_GUIDE_VI, IMPLEMENTATION_PLAN, `reproducibility/README.md`, DATA_UPGRADE_VI (D-40 đến D-45, D-33 → D-45) |
| Sơ đồ thư mục có `docs/writing/` | README, SYSTEM_SPEC §1.1 |
| Sổ đăng ký PROJECT_SPEC §12 | Thêm D-46 → D-50, lý do khớp với từng mục của `decisions.md` |
| Khác | README: dòng trạng thái và việc tiếp theo (D02, D05 trước); `data/README.md`: phạm vi thư mục; IMPLEMENTATION_PLAN D05: bỏ `copy_signal.py` khỏi danh sách "còn"; mẫu PR: tách đúng hai mốc `insight-freeze` và `design-freeze` |

Văn bản tiếng Anh mới (README, `models/README.md`, `data/README.md`, DATA_SPEC, các dòng sổ đăng ký, D-50, CHANGELOG) không có dấu `;` trong văn xuôi và trong bảng, câu ≤ 25 từ, và chỉ dùng từ đã tra ở [IT_TERMINOLOGY.md](IT_TERMINOLOGY.md) mục 4 (*per* trong "hours per person" là ngoại lệ tỉ lệ của [STE_POLICY_VI.md](STE_POLICY_VI.md) mục 9). Tài liệu tiếng Việt chỉ sửa cho khớp nội dung (`EXCLUDED` khỏi STE).

### 14.3 Kiểm tra sau D-50 (Python 3.11.9, `.venv`)

| Lệnh | Kết quả |
|---|---|
| `git diff --check` | PASS |
| `python -I scripts/validate_docs.py .` | PASS — 488 pass, 0 fail (thêm 2 kiểm tra cho 2 liên kết mới trong mục 14) |
| `ruff check .`, `mypy src` | PASS (29 tệp) |
| `pytest -q -m "not data and not java and not slow and not network"` (như CI) | PASS — 121 pass, 7 deselected |
| `pytest -q -m "not network"` (máy có `data/` và Java) | PASS — 128 pass |
| Mã việc ROADMAP được nhắc tới | Chỉ còn T01, D12 ở các chỗ ghi việc chúng đã bị bỏ (D-50, mục 14.2) và ở mục lịch sử D-28 |
| Mã quyết định | `decisions.md` và sổ đăng ký PROJECT_SPEC §12 cùng có D-01 → D-50 |
| Trạng thái mã việc ROADMAP ↔ IMPLEMENTATION_PLAN | Khớp cho cả 16 mã có trạng thái |
| Kiểm tra bất biến so với nhánh gốc (7 tệp tiếng Anh) | Không mất số, code span hay liên kết nào ngoài các chỗ sửa có chủ đích (ngày 24 → 25/10, D-43 → D-45, bỏ "ROADMAP D12") |

### 14.4 Còn mở (không phải lỗi tài liệu)

- T02: chưa bật "bắt buộc CI xanh" trong branch protection của `main`; chưa có issue cho từng việc ROADMAP.
- Google Cloud hoặc nơi chạy dự phòng (IMPLEMENTATION_PLAN 3.3): chưa có quyết định trong `decisions.md`.
- `ruff format --check` báo 21 tệp có thể định dạng lại; CI và AGENTS.md không yêu cầu format.

## 15. Đồng bộ sau Week 5 của Huy (D-61)

**Ngày:** 01/11/2026. Huy yêu cầu đồng bộ toàn bộ Markdown và đặc tả theo kết quả Week 5, đồng thời áp dụng ASD-STE100 khi phù hợp. Bằng chứng JSON của đợt kiểm nằm trong [doc_sync_validation.json](../../reproducibility/week5/doc_sync_validation.json). Trạng thái triển khai nằm trong [PROJECT_STATUS](../PROJECT_STATUS.md).

### 15.1 Nguồn và phạm vi

- Bản `ASD-STE100_ISSUE9.pdf` local có SHA-256 `d1f4ea9e7cd6e46b47aa9057209f99e78c0e9cfc4e27a5b07895b05c1a166431`, khớp bản đã dùng ở các mục trước.
- Đã đọc lại phần liên quan của Part 1 bằng văn bản trích từ PDF: chủ động (3.6), câu rõ (4.1–4.2), một chỉ dẫn (5.2), điều kiện trước hành động (5.4), câu mô tả ngắn (6.3), đoạn một chủ đề (6.5), thuật ngữ nhất quán (9.4). Không sao chép tiêu chuẩn hoặc từ điển vào Git.
- Tiếng Anh mới trong README, bốn spec, các README dữ liệu/model/bằng chứng và ghi chú trạng thái: `STE-INSPIRED`. Dùng lại [IT_TERMINOLOGY](IT_TERMINOLOGY.md); không đổi thuật ngữ khoa học để giảm số từ.
- Tiếng Việt: áp dụng mục 10 của [STE_POLICY_VI](STE_POLICY_VI.md), không đánh giá bằng từ điển hoặc giới hạn số từ tiếng Anh.
- Lệnh, định danh, nhãn, hash, công thức, trích dẫn và hồ sơ lịch sử: giữ nghĩa và phạm vi gốc. Các chỉnh sửa lệnh hoặc đường dẫn theo triển khai được liệt kê riêng trong DOC_SYNC, không coi là thay đổi từ vựng STE.

### 15.2 Cách giữ nghĩa

- “Hoàn thành Week 5” giới hạn ở phạm vi local của Huy; không đồng nghĩa B01 hoàn tất hoặc G0/G1 đã đạt.
- “Vòng UI đã qua” nghĩa là vận chuyển/định dạng năm câu tự viết đã qua, không phải chất lượng nhãn corpus.
- “Kaggle đã qua” giới hạn ở GPU, phép tính tensor và HTTPS có bằng chứng; tương thích package dự án còn chờ N01.
- Ngày hợp đồng, ngày kiểm nguồn và ngày cập nhật trạng thái là ba loại thông tin riêng. Không viết lại lịch sử để làm kết quả cũ trông như kiểm mới.
- D-38 v2 đã chốt; D05 chưa triển khai. D03/D04 giữ dữ liệu và nhóm D-23. Không đổi hash, sample, nhãn, RQ, ngưỡng, seed hoặc gate để khớp trạng thái.

### 15.3 Giới hạn và kiểm cuối

Không có chứng nhận hoặc phép kiểm tuân thủ STE đầy đủ trong đợt này. Rà soát cấu trúc và câu chữ không thay việc tra toàn bộ từ điển. Các số test ở mục 1–14 là lịch sử. Lượt kiểm hiện hành được ghi riêng trong DOC_SYNC sau khi chạy; không dùng trạng thái của các audit trước làm kết luận cho checkout này.

## 16. Rà soát trước Week 6 và quy tắc bàn giao (D-62)

Ngày 01/11/2026, Huy yêu cầu rà soát lại phần việc của mình và toàn bộ Markdown trước Week 6. Phần sửa tiếng Anh trong AGENTS, CHANGELOG và sổ quyết định dùng câu chủ động, điều kiện rõ và thuật ngữ hiện hành. Nhãn áp dụng là `STE-INSPIRED`; không tuyên bố đã kiểm đủ từ điển hoặc tuân thủ STE đầy đủ.

Các sửa `project_light_v1` → `project_light_v2`, lịch theo người và ngoại lệ R1/ablation là sửa sai lệch tài liệu theo hợp đồng đã có. Chúng không phải thay thế từ vựng để đạt STE. Quy tắc khoa học, số liệu, hash, fixture, phiên bản hướng dẫn 3.3.0 và các đoạn audit trước được giữ nguyên. Quy tắc mới về đồng bộ tài liệu nằm trong AGENTS và D-62; kết quả kiểm lưu trong [doc_sync_validation.json](../../reproducibility/week5/doc_sync_validation.json).

## 17. Đơn giản hóa quy trình cộng tác (D-63)

Ngày 02/11/2026, Huy yêu cầu bỏ đầu việc T02 và phần cấu hình required checks. Đã rà soát 36 tệp Markdown được Git theo dõi để xác định tài liệu đang dùng, nguồn quy định và hồ sơ lịch sử. ROADMAP, lịch theo người và PROJECT_STATUS không còn đầu việc quản trị đang chờ. Hướng dẫn GitHub cũ chỉ giữ các quan sát có ngày, không còn thủ tục phải tiếp tục thực hiện.

Phần tiếng Anh mới trong AGENTS, README, PROJECT_SPEC, README bằng chứng, CHANGELOG và D-63 dùng câu ngắn, chủ động và thuật ngữ nhất quán. Phần tiếng Việt áp dụng mục 10 của STE_POLICY_VI. Nhãn áp dụng là `STE-INSPIRED`; không tuyên bố tuân thủ STE đầy đủ.

D-63 thay đổi quy trình cộng tác theo yêu cầu của Huy. Các mục lịch sử về quy trình trước đây không còn là yêu cầu hiện hành. CI và kiểm local tiếp tục chạy; dữ liệu, nhãn, hash, giao thức chọn mô hình và gate khoa học giữ nguyên. Kết quả kiểm sau thay đổi nằm trong D-63.

## 18. Hoàn thiện Goal 1 — ngày 09/11/2026

Theo D-70, B07/B08 hoàn thành local với review ledger, hash nguồn/resource, kiểm thử và kết quả UIT Dev. Theo D-71, tài liệu hiện hành chỉ giữ danh mục file code, cấu hình và kết quả; các hướng dẫn trùng đã bỏ. Không đổi corpus, nhãn, ngưỡng hoặc điểm số để khớp trạng thái. Các snapshot cũ giữ riêng trong archive; hồ sơ hiện hành phản ánh code/config mới.

Phần tiếng Anh mới mang nhãn `STE-INSPIRED`; hướng dẫn tiếng Việt áp dụng mục 10 của STE_POLICY_VI. Không tuyên bố tuân thủ STE đầy đủ. Lượt này không đóng A03, N14, gate nhóm hoặc publication.

## 19. Bàn giao Week 6 local (D-72/D-73)

Ngày 07/11/2026, đã rà toàn bộ Markdown được Git theo dõi và các tài liệu mới của Week 6. Cập nhật trạng thái D05 đã merge, B01/D06/B02/B03 có kiểm local và M1 đã fit Train; giữ N01/N02 GPU, A03/A04, công việc ứng dụng của Minh, gate nhóm và B06 ở trạng thái đúng bằng chứng. Các snapshot có ngày trong hồ sơ D05/Week 4/Week 5 và báo cáo dữ liệu cũ được giữ nguyên; ghi chú trạng thái mới hơn dẫn tới PROJECT_STATUS.

Phần tiếng Việt dùng câu trực tiếp, điều kiện rõ và phân biệt code, kiểm local, chạy GPU, CI, merge và nghiệm thu nhóm theo STE_POLICY_VI mục 10. Các đoạn tiếng Anh mới mang nhãn `STE-INSPIRED`; chưa kiểm đủ từ điển hoặc mọi quy tắc STE. Số CV lấy trực tiếp từ artifact tổng hợp. Lần chạy bị dừng, cảnh báo JVM Windows và các kết quả còn thiếu được ghi riêng trong hồ sơ Week 6.

## 20. Kết quả hiệu chỉnh A03

Ngày 07/11/2026, cập nhật trạng thái sau khi nhập đủ 50 câu SV1 và tính agreement hai người. Số F1 và supports lấy từ artifact tổng hợp; phân biệt đạt ngưỡng với việc hai người thảo luận khác biệt chưa được xác nhận. Các đoạn tiếng Anh mới trong README, PROJECT_SPEC, CHANGELOG và bản tóm tắt agreement mang nhãn `STE-INSPIRED`. Phần tiếng Việt áp dụng STE_POLICY_VI mục 10. Không thay hướng dẫn, nhãn, hash, điều kiện khoa học hoặc các snapshot lịch sử.

Ngày 07/11, bổ sung hướng dẫn xác định mount Input cho notebook Kaggle sau lỗi lookup wheel rỗng. Tiếng Anh mới trong CHANGELOG và ghi chú D-72 dùng nhãn `STE-INSPIRED`; tiếng Việt theo mục 10. Phân biệt regression khởi động local với chạy GPU thật; giữ nguyên pin, hash và trạng thái gate.

## 21. Bằng chứng N01 từ notebook Kaggle

Ngày 07/11/2026, đồng bộ trạng thái N01 theo notebook Huy xuất. Phân biệt một fold smoke đã chạy với N02 và nghiệm thu nhóm còn chờ. Số liệu lấy từ output tổng hợp. Giữ nguyên notebook, không thêm file hoặc dữ liệu từng dòng. Tiếng Việt theo mục 10. Tiếng Anh mới mang nhãn `STE-INSPIRED`; hợp đồng khoa học giữ nguyên.

## 22. Sửa notebook và tokenizer theo D-74

Ngày 07/11/2026, cập nhật hướng dẫn sau lỗi N02 có traceback. Tiếng Việt theo mục 10; tiếng Anh mới mang nhãn `STE-INSPIRED`. Phân biệt N01 trước sửa, kiểm CPU tổng hợp và N02 CUDA còn chờ. Sửa quy trình cài đặt, khôi phục ZIP và output theo identity wheel. Bỏ chỉ dẫn chèn cell thủ công đã lỗi thời. Giữ pin, hash dữ liệu, quyền sở hữu và gate khoa học. Xóa output cũ trong hai notebook vì người dùng yêu cầu sửa; không tạo kết quả thay thế.

## 23. Bằng chứng N02 và ngân sách D-75

Ngày 07/11/2026, cập nhật theo notebook timing mới và quota do Huy báo. Giữ nguyên file bằng chứng và output; phân biệt số đo từng epoch, thời gian cache, dự toán ngân sách và hạn mức chưa kiểm trực tiếp. N02 đã hoàn tất; nghiệm thu nhóm, phần Minh và việc nộp B06 còn chờ. Tiếng Việt theo mục 10, tiếng Anh mới mang nhãn `STE-INSPIRED`. Không đổi giao thức, pin, hash dữ liệu, nhãn, lịch hoặc chủ sở hữu; không dùng timing để chọn backbone.

Làm rõ việc lưu output N02: JSON gốc theo ML_SPEC §15 cần được giữ; ZIP checkpoint/cache timing là tùy chọn. Không biến khuyến nghị tải toàn bộ thành điều kiện hoàn thành mới. Giữ nguyên yêu cầu tái hiện và artifact của các thí nghiệm sau; tách trạng thái số đo đã có với JSON gốc chưa kiểm byte độc lập.

Đã nhận và kiểm JSON gốc N02; giữ số đo ZIP và notebook ban đầu thành hai nguồn riêng vì thời gian khác nhau. Huy xác nhận thảo luận A03 đã hoàn tất và A04 chưa bắt đầu. Cập nhật các đoạn trạng thái hiện hành, phân biệt công việc kỹ thuật riêng, việc chung, kiểm local và bàn giao Git. Không biến việc của Minh thành việc của Huy, không đóng B06 hoặc gate nhóm khi thiếu bằng chứng. Giữ nguyên nhãn, số agreement, hợp đồng và snapshot cũ; tiếng Việt theo mục 10, tiếng Anh mới mang nhãn `STE-INSPIRED`.

## 24. Hướng dẫn CMD cho A04 — 09/11/2026

Hướng dẫn hiện có chuyển sang Command Prompt theo môi trường Huy xác nhận. Phân biệt project đã tạo, task đã Submit, export, JSONL đã kiểm và nghiệm thu nhóm. Giải thích nhãn AI có người duyệt theo yêu cầu gán độc lập hiện hành của DATA_SPEC §14.3; không bổ sung quy tắc khoa học. Tiếng Việt theo mục 10, tiếng Anh mới trong CHANGELOG mang nhãn `STE-INSPIRED`. Giữ tên file, ID, số task, lịch và quyền sở hữu; không thay dữ liệu hoặc nội dung guideline 3.3.0.

## 25. Nhập Excel A04 của Huy — 10/11/2026

Phân biệt nguồn nhãn do Huy xác nhận, kiểm định dạng và đối chiếu kỹ thuật với kiểm chất lượng ngữ nghĩa. Ghi đúng phần hoàn tất là lượt SV1; không gọi đó là gold chung hoặc kết quả agreement. Sửa các đoạn trạng thái chưa bắt đầu đã lỗi thời và bỏ bước tạo lại project. Giữ snapshot có ngày cũ, quy tắc độc lập, chủ sở hữu, lịch và gate. Tiếng Việt theo mục 10; tiếng Anh mới trong README, PROJECT_SPEC, CHANGELOG và D-76 mang nhãn `STE-INSPIRED`.

## 26. Tích hợp và đồng bộ Week 6 — 10/11/2026

Đối chiếu cả bằng chứng Huy và PR #90 đã merge của Minh. Thay các dòng B07/B08 còn chờ bằng trạng thái có commit và CI; bổ sung số UIT Dev thật vào bản nháp B06. Giữ pending cho nộp báo cáo, ứng dụng, gate nhóm và A04 chung. D-77 phân biệt mã quyết định hiện hành với snapshot cũ. Rà 45 Markdown; giữ lịch sử có ngày và các hash nguồn. Tiếng Việt theo mục 10; tiếng Anh mới mang nhãn `STE-INSPIRED`, câu ngắn và tách rõ kết quả kiểm local với CI. Ghi việc xóa bị chặn thành phần chưa hoàn tất; không báo dung lượng ứng viên là dung lượng đã giải phóng.

## 27. Thí nghiệm lowercase M1 — 11/11/2026

Phân biệt chất lượng trên review gốc, độ ổn định raw-case và xác suất chưa hiệu chỉnh. Báo cáo ghi đủ trade-off SPAM-1 và giới hạn chưa lượng hóa bất định. Đồng bộ tài liệu bị ảnh hưởng; giữ recipe chính thức, snapshot lịch sử, bundle đã bàn giao, phân công và gate. Tiếng Việt theo mục 10. Tiếng Anh mới trong README, ML_SPEC, models/README, CHANGELOG và D-78 mang nhãn `STE-INSPIRED`.

Lượt tiếp theo cùng ngày bổ sung khoảng tin cậy exploratory từ OOF đã lưu. Ghi rõ tính điều kiện trên mô hình đã fit, chưa điều chỉnh nhiều so sánh và không phải kiểm định ưu thế đã đăng ký. Giữ JSON kiểm và kết quả A/B ban đầu như snapshot lịch sử. Tiếng Việt theo mục 10; tiếng Anh mới mang nhãn `STE-INSPIRED`.

## 28. Vị trí lowercase và báo cáo gửi người kiểm thử — 11/11/2026

Phân biệt hai ảnh đổi cả từ ngữ với stress test case-only. Tách nhãn, trạng thái, raw probability và chất lượng phân loại. Ghi đúng bằng chứng C chỉ ổn định trên tập biến đổi đã kiểm, chưa chứng minh ưu thế ngoài mẫu hoặc bảo đảm cho mọi input. Đồng bộ hướng tiếp theo từ “cần xin phạm vi nghiên cứu” sang D-79 đã được Huy cho phép; bundle mới vẫn cần quyết định riêng. Giữ D-78 và snapshot cũ như lịch sử. Rà 45 Markdown theo dõi cùng báo cáo/hồ sơ mới. Tiếng Việt theo mục 10; tiếng Anh mới trong README, ML_SPEC, model guide, changelog và D-79 mang nhãn `STE-INSPIRED`.

## 29. Rà soát kiến trúc và prompt bàn giao — 11/11/2026

D-80 phân biệt kiểm kê tự động, rà sâu các đường quan trọng và phần chưa audit ngữ nghĩa từng dòng. Đối chiếu 49 Markdown đầu vào theo trạng thái, hợp đồng và liên kết liên quan. Giữ lịch sử D-77 nhưng bỏ lệnh xóa toàn bộ tmp đã lỗi thời; ghi đúng dung lượng thực xóa mới, không dùng số kiểm kê cũ. Báo cáo nêu rõ bug export tái hiện, baseline khoa học M2w, bundle M1 tạm và nghiên cứu tiếp theo chưa chạy. Đồng bộ README, trạng thái, roadmap, kế hoạch, hướng dẫn Week 6 và model guide bằng liên kết. Không thay fixtures, số/hashes lịch sử, phân công hoặc gate. Tiếng Việt theo mục 10; tiếng Anh mới và docstring validator là `STE-INSPIRED`, chưa được chứng nhận tuân thủ đầy đủ.

## 30. Hợp đồng export và nghiên cứu case/weight — 11/11/2026

D-81 phân biệt audit trước sửa, regression, kết quả thí nghiệm và quyết định
production còn chờ. Rà 45 Markdown theo dõi cùng tài liệu mới theo ảnh hưởng;
giữ snapshot có ngày, số/hashes, label semantics và owner. Đổi chỉ dẫn onboarding
để bảo toàn manifest đã đóng băng; đưa lệnh hiện hành về một hướng dẫn CMD.
Báo cáo tách Macro-F1 OOF gộp khỏi mean/SD fold, class recall khỏi false alarm,
độ ổn định case khỏi chất lượng xác suất. Khoảng bootstrap và Pareto chỉ exploratory.
Tiếng Việt theo mục 10; tiếng Anh mới trong code, README, ML_SPEC, model guide,
CHANGELOG và D-81 mang nhãn `STE-INSPIRED`. Không tuyên bố đã chứng nhận STE đầy đủ.

## 31. Sửa facts/I0 và chuẩn bị tích hợp — D-82

Rà 45 Markdown theo dõi cùng hướng dẫn D-81/D-82 theo ảnh hưởng. Tách snapshot
D-81 khỏi trạng thái sửa F2/F3 mới; giữ số, hash, owner và gate. Bổ sung hướng dẫn
bundle experimental, không coi fit toàn Train là đánh giá chất lượng. Tiếng Việt
theo mục 10; tiếng Anh mới là `STE-INSPIRED`.

## 32. Bàn giao GitHub và gói riêng — D-83

Rà các Markdown hiện hành theo ảnh hưởng bàn giao. Hướng dẫn Minh chỉ rõ file
gửi, lệnh thực tế và kết quả cần trả; phân biệt code GitHub, bundle riêng và kiểm
API còn chờ. Giữ snapshot D-78–D-82 theo ngày, số/hash và owner. Tiếng Việt theo
mục 10, tiếng Anh mới `STE-INSPIRED`.

## 33. D07, chuẩn bị N03 và giảm trạng thái trùng — D-84

Ngày 13/11/2026. Gom trạng thái vào PROJECT_STATUS; hướng dẫn thao tác Week 7
dẫn tới bằng chứng D07 và readiness N03. Specs giữ hợp đồng, bỏ nhật ký triển khai
trùng lặp. Sửa hai câu về M3/tone theo consumer và hợp đồng dữ liệu; ghi rõ số job
classical, SD mẫu và định nghĩa token nội dung trong D-84. Không thay hash dữ liệu,
fold, fixture quyết định, seed, nhãn, phân công hoặc thứ tự gate.

Chuyển prompt D-81 và kế hoạch D-80 vào lịch sử, sửa liên kết; giữ số kiểm và kết
quả cũ. Khôi phục dấu tiếng Việt ở mục 31–32 và bảng coverage D-81; không đổi
kết quả hoặc trạng thái lịch sử của các snapshot đó.
Danh mục Markdown và kiểm cuối ở [validation.json](../../reproducibility/week7/validation.json).
Rà theo ảnh hưởng và nội dung liên quan, không tuyên bố audit mọi dependency.
Tiếng Việt theo mục 10; tiếng Anh mới là `STE-INSPIRED`, chưa chứng nhận STE đầy đủ.

## 34. Môi trường GPU laptop và giới hạn số đo — D-85

Ngày 13/11/2026. Phân biệt môi trường CPU và CUDA, phép kiểm tổng hợp với fit
corpus, quota Kaggle với thời gian máy local khả dụng. ML_SPEC §7.5/§16.7 giữ
số fit và quy tắc cắt; yêu cầu số đo trên GPU sẽ chạy. Không chuyển timing Tesla
T4 thành bằng chứng RTX 3070. Giữ snapshot D-84 và các hồ sơ có ngày.
Tài liệu hiện hành dẫn đến LOCAL_GPU_VI và bằng chứng riêng của D-85. Tiếng Việt
theo mục 10; tiếng Anh mới là `STE-INSPIRED`. Các spec dữ liệu, hành vi sản phẩm
và runtime phục vụ không đổi trong D-85.

## 35. N02 trên laptop, dự toán và điều kiện G1 — D-86

Ngày 13/11/2026. Rà các Markdown theo ảnh hưởng của số đo mới. Sửa hướng dẫn
đặt mọi timing corpus sau G1: PROJECT_SPEC §10 cho N02 chuẩn bị bằng chứng G1,
còn N03 HPO vẫn chờ G1. Đồng bộ hướng dẫn ngân sách Kaggle/local với ML_SPEC
§7.5; giữ nguyên bốn đặc tả trong đợt D-86.

Phân biệt năm job N02 một epoch với N03 chưa chạy; số đo với dự toán; dự toán
với giờ máy khả dụng. Ghi rõ kịch bản năm epoch không đổi tối đa mười epoch,
25% là dự phòng kế hoạch, ngân sách Target toàn bộ còn chờ đo trên laptop.
Giữ hồ sơ D-84/D-85 và Kaggle theo ngày. Bằng chứng và hash Markdown ở
[kiểm D-86](../../reproducibility/week7/local_timing_validation.json).
Tiếng Việt theo mục 10; tiếng Anh mới là `STE-INSPIRED`.

## 36. Tích hợp main và dọn file tạm — 14/11/2026

Rà Markdown theo ảnh hưởng bàn giao toàn bộ công việc. PROJECT_STATUS phân biệt
lần tích hợp hiện tại với snapshot D-84–D-86; hướng dẫn C_none dùng `main`.
Giữ nguyên nội dung báo cáo đã kiểm, số liệu, phân công, gate và hồ sơ lịch sử.
Ghi đúng số file tạm đã xóa; không coi thư mục dữ liệu hoặc thí nghiệm là file rác.
Tiếng Việt theo mục 10; tiếng Anh mới trong CHANGELOG và chỉ mục bằng chứng là
`STE-INSPIRED`, chưa được chứng nhận tuân thủ STE đầy đủ.

## 37. C_none cho API local — 14/11/2026

Rà bàn giao bổ sung biên bản Goal 3, lỗi log đã sửa, 420 test và kết quả server thật. Đồng bộ trạng thái B04 để cho phép chuyển B05 local, giữ CI/merge và gate nhóm riêng. Không coi cảnh báo môi trường đã biết là đã được sửa.

Ghi rõ quyền chọn model của Minh theo D-90. Phân biệt model API với baseline nghiên cứu, bằng chứng local với CI và release. Đồng bộ README, hướng dẫn model/tiền xử lý, trạng thái, kế hoạch, roadmap, ngoại lệ runtime và hồ sơ B04. Giữ các bảng metric và snapshot M1 cũ. Tiếng Việt theo mục 10; tiếng Anh mới là `STE-INSPIRED`. Xung đột ID D-88/D-89 giữa hai nhánh còn chờ xử lý trước tích hợp Git, không sửa lịch sử trong lượt này.

## 38. Gi?i quy?t xung ??t nh?nh API v?i main ? 14/11/2026

Gi? ki?m exporter v? c?ng c? nghi?n c?u c?a main c?ng API ?? ki?m. C?p nh?t tr?ng th?i Git, gi?i th?ch ?nh x? ID theo D-91 v? gi? s? li?u/snapshot c?. Ti?ng Anh m?i l? STE-INSPIRED. Ki?m to?n repo sau t?ch h?p ???c ghi ri?ng, kh?ng thay b?ng ch?ng CI.
## 39. Goal 4 — web và chuẩn bị container, 14/11/2026

Rà Markdown được Git theo dõi theo phạm vi B05/B11, model và trạng thái bàn giao.
Đồng bộ tài liệu hiện hành, dẫn runbook thay vì lặp toàn bộ thao tác. Giữ snapshot có ngày,
hash, protocol, owner và gate. Ghi rõ browser/mobile, Docker và cloud còn chờ.
Tiếng Việt áp dụng mục 10; tiếng Anh mới trong changelog và D-92 là STE-INSPIRED.
Không suy ra tuân thủ STE đầy đủ từ lint hoặc validator.

Lượt tiếp ghi xác nhận QA thủ công của Minh, kiểm Docker Linux đã qua và cloud login được Minh để sau.
Phân biệt startup local với cold start cloud, snapshot RAM với peak RSS, app-file scan với full gitleaks.
Giữ hồ sơ thất bại JAVA_HOME và snapshot kiểm cũ. Tiếng Anh mới tiếp tục là STE-INSPIRED.

## D-93 — Azure demo selection, 14/11/2026

Đồng bộ nơi triển khai hiện hành sang Azure Container Apps theo lựa chọn của Minh. Giữ lịch sử D-09/D-92 và snapshot kiểm local. Phân biệt đăng ký do người dùng xác nhận với subscription và deployment chưa kiểm. Tiếng Anh mới là STE-INSPIRED; không đổi mô hình, dữ liệu hoặc gate khoa học.

## D-93 — Azure đã deploy, 14/11/2026

Đồng bộ trạng thái theo HTTP/model thật và metadata Azure. Giữ snapshot chuẩn bị riêng, không viết đè bằng chứng local. Dẫn runbook thay vì lặp lệnh cloud; phân biệt budget alert, spending limit và số dư chưa kiểm. Không đổi nghĩa mô hình hoặc gate; tiếng Anh mới là STE-INSPIRED.

## D-98 — Biên tập phương pháp gán nhãn trong Data report, 15/11/2026

Rà các Markdown được Git theo dõi theo phạm vi báo cáo và A04. Cập nhật tài liệu hiện hành bị ảnh hưởng; giữ snapshot có ngày và đặc tả khoa học. Phân biệt xác nhận cùng rà nội dung của Huy với kiểm định dạng, số agreement trước thảo luận và chất lượng ngữ nghĩa chưa đo độc lập. Giữ nguồn SV1, số liệu, nhãn và gate. Báo cáo phân biệt hành vi thiết kế với ứng dụng baseline hiện hành, số lần xuất hiện với tỷ lệ review chứa từ. Tiếng Việt theo mục 10; tiếng Anh mới là STE-INSPIRED, không tuyên bố tuân thủ đầy đủ.

## D-99 — Quy tắc báo cáo κ và bảng agreement, 15/11/2026

Phân biệt giá trị không được báo cáo theo quy tắc với giá trị không xác định theo công thức. Đối chiếu số đếm của 60 nhãn nhị phân tổng hợp và code hiện hành; giữ JSON gốc, nhãn và giao thức. Bỏ lịch sử trao đổi trong mở đầu báo cáo, nêu phương pháp gán nhãn, thêm bảng kết quả trước thống nhất với đơn vị rõ ràng. Cập nhật tài liệu hiện hành bị ảnh hưởng, giữ receipt lịch sử. Tiếng Anh mới là STE-INSPIRED; tiếng Việt theo mục 10, không tuyên bố tuân thủ đầy đủ.

## D-100 — Trình bày cuối Data report, 15/11/2026

Giữ quy tắc κ và số trường hợp bị loại trong phần chính; chuyển giải thích và ba tên nhãn xuống chú thích. Rút câu chữ trong phần n-gram, giữ số liệu, phương pháp, bộ lọc và giới hạn diễn giải. Rút câu chữ trong kết luận và bỏ ngắt trang bắt buộc trước phần này, giữ nguyên nhận định khoa học. Tài liệu tham khảo vẫn bắt đầu ở trang riêng. Giữ cỡ chữ thân bài, kích thước hình và toàn bộ nội dung số của bảng. Rà Markdown hiện hành và giữ receipt lịch sử. Tiếng Anh mới là STE-INSPIRED; tiếng Việt theo mục 10.

## D-120 — Chốt nhãn A05/A06, 09/12/2026

Ghi xác nhận chung qua chat, số agreement trước khi thống nhất và số
nhãn đã khóa. Dẫn biên nhận tổng hợp và điều kiện chạy Test. Tiếng Việt
theo mục 10. Tiếng Anh mới trong CHANGELOG mang nhãn `STE-INSPIRED`.

## D-121 — Chuẩn bị sự kiện Test, 09/12/2026

Ghi lệnh preflight, cách chạy kiểm thử với dữ liệu giả và điều kiện còn
thiếu trước G4. Phân biệt lượt giả với đánh giá thật. Tiếng Việt theo
mục 10. Tiếng Anh mới trong CHANGELOG mang nhãn `STE-INSPIRED`.

## D-124–D-126 — Kiểm toán workspace, 10–11/12/2026

Ghi phạm vi kiểm local và các bằng chứng phát hành từ đúng phiên bản.
Hình reliability Test bổ sung dùng số đếm theo bin từ hồ sơ G4.
Tiếng Việt theo mục 10. Văn bản tiếng Anh mới trong CHANGELOG, chỉ mục
reproducibility và chỉ mục Model report mang nhãn `STE-INSPIRED`.
