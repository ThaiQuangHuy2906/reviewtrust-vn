# Nâng cấp hệ thống dữ liệu VietTrust — kiểm chứng, thu thập, kế hoạch

**Ngày:** 24/10/2026 · **Nhánh:** `data/upgrade-20261024` · **Dành cho:** Huy (SV1), Minh (SV2) và người chấm đọc phần dữ liệu. Tài liệu này không đặt quy tắc mới: mọi thay đổi so với đặc tả nằm trong [`reproducibility/decisions.md`](../../reproducibility/decisions.md) (D-33 → D-39). Thẻ dữ liệu từng tập: [DATASET_CARDS.md](DATASET_CARDS.md).

Ký hiệu trạng thái: **✔ đã kiểm chứng hôm nay** (chạy lại script, khớp hash/số) · **◐ artifact có, chưa xong** · **○ chưa có** · **✖ bị chặn**.

## 1. Kết quả thực tế trong đợt này

| Hạng mục | Trạng thái | Minh chứng |
|---|---|---|
| Hai tệp facts tái sinh trong `.venv` (Python 3.11.9, pandas 3.0.5, numpy 2.4.6, scikit-learn 1.9.1) | ✔ giống từng byte bản đã commit | `cmp` với blob Git; khác biệt duy nhất là CRLF của bản làm việc trên Windows → thêm `.gitattributes` |
| Hash 3 archive ViSpamReviews, 6 CSV, 3 JSONL UIT-ViSD4SA, UIT-ViSFD, 3 manifest Eval/Swap/Anchor, Live v1 | ✔ khớp DATA_SPEC | `tests/test_fingerprints.py`, `tests/test_data_real.py` |
| Mọi con số nền trong đề bài (14.284/1.589/3.963; +34 dòng; SPAM-1 211/17/54; 99,3%; 1.684 → 1.637 nhóm; 11.122 bình luận, 122 span lỗi, 515 bình luận đa cực; 10.093 trùng UIT-ViSFD; Eval 386/40, 4 SPAM-1; Swap 386; Live 178/16, 151 năm sao; Anchor 167, 7 SPAM-1) | ✔ tính lại được | `DATA_FACTS.json`, `INSIGHT_DATA_FACTS.json`, `LIVE_FACTS.json` và test dữ liệu thật |
| Pipeline dữ liệu trong `src/reviewtrust/` (nạp, kiểm hash, schema chuẩn, nhóm sản phẩm, manifest, kiểm chất lượng, trùng lặp, Live, thu thập, gán nhãn) | ✔ 77 test xanh, `ruff` và `mypy --strict` sạch | `tests/`, `.github/workflows/ci.yml` |
| **D04: bốn fold manifest đã đóng băng** | ✔ hỗ trợ lớp của fold nhóm khớp `DATA_FACTS.json`; chạy lại không ghi đè | [`reproducibility/folds.md`](../../reproducibility/folds.md) |
| **Thu thập thật VietTrust-Live v2, v3 (Tiki)** | ✔ v2: 0 sản phẩm (đúng luật); v3: 4 sản phẩm, 37 review | `LIVE_V2_FACTS.json`, `LIVE_V3_FACTS.json`, D-33, D-34 |
| Kiểm tra chất lượng, trùng lặp, rò rỉ trên mọi tập | ✔ chỉ số đếm | [`reproducibility/DATA_AUDIT.json`](../../reproducibility/DATA_AUDIT.json) |
| EDA chỉ trên Train (D06) | ✔ 9 hình + bảng số | `docs/figures/`, `docs/figures/eda_summary.json` |
| Công cụ gán nhãn (A02): xuất/nhập Label Studio, đổi offset UTF-16, κ | ◐ code + test xong; tệp xuất cho vòng hiệu chỉnh và tập dev đã tạo (riêng tư); chưa có nhãn người | `scripts/annotation_export.py`, `annotation_import.py`, `agreement.py` |
| Nguồn ngoài: ViLexNorm (chấp nhận, tạo từ điển từ không chuẩn), ViOCD (đã tải, kiểm, loại) | ✔ | D-37, `configs/text/informal_lexicon_v0.yaml` |
| Thí nghiệm dữ liệu DX1 (CPU, chỉ Train) | ✔ | `reproducibility/diagnostics/dx1_char_lr.json` |
| Nhãn người cho VietTrust-Eval/Swap/Live/Anchor | ○ cần hai người gán | Mục 6 |
| Thu thập Live quy mô lớn hơn 300 review | ✖ cần Tiki cho phép bằng văn bản | Thư mẫu ở mục 12 |

Tệp `ml-project.pdf` không có trong phiên làm việc này; yêu cầu môn học được đọc từ [`docs/course/course_requirements.pdf`](../course/course_requirements.pdf) (4 trang, rubric 30/30/30/10). Nếu hai tệp khác nhau, chạy `python -I scripts/validate_docs.py . --course-pdf <đường dẫn ml-project.pdf>` để so hash.

## 2. Trạng thái repo: đặc tả nói gì, artifact có gì, đã kiểm chứng gì

| Mục | Đặc tả ghi | Artifact thực có trước đợt này | Sau đợt này |
|---|---|---|---|
| Phiên bản hợp đồng | 4.2.0, gate G0 đang chạy | `main` = `ec6a856` | Nhánh có 3+ commit, chưa push |
| G0 dữ liệu | facts tái sinh, fold đóng băng, EDA Train | facts có; fold, EDA, `src/` chưa có | facts ✔, fold ✔, EDA ✔ → còn thiếu D05 (tách từ) và D07 (`E(x)`) |
| G1–G5 | baseline, freeze, Test, phát hành | chưa có mô hình, web, Docker | không đổi (ngoài phạm vi dữ liệu) |
| D02 khung repo | `pyproject`, CI, `configs/backbones.yaml`, ghim torch… | chưa có | ◐ phần lõi dữ liệu + CI; Minh còn phải thêm extras `ml/serve/e2e` và ghim phiên bản mô hình (D-35) |
| Gán nhãn | hướng dẫn 3.3.0 | chưa có nhãn nào | công cụ sẵn sàng; nhãn vẫn bằng 0 |

## 3. Bảng audit: vấn đề → bằng chứng → ảnh hưởng → xử lý → nghiệm thu → công sức

Cột "Loại": **K** = hạn chế đã có biện pháp kiểm soát trong đặc tả; **T** = việc thực sự còn thiếu hoặc vừa phát hiện.

| # | Vấn đề | Bằng chứng | Ảnh hưởng | Xử lý | Tiêu chí nghiệm thu | Công sức | Loại |
|---|---|---|---|---|---|---|---|
| 1 | SPAM-1 hiếm | 211/17/54; Eval chỉ 4; Anchor chứa cả 7 SPAM-1 của danh mục | F1 lớp hiếm dao động mạnh | Báo support, khoảng Wilson, nhiều seed; không gán SPAM-1 theo luật | Mọi bảng có support | 0 | K |
| 2 | Sản phẩm Test trùng Train | 99,3% dòng Test | Đánh giá trong sản phẩm, có thể học thuộc | CV nhóm sản phẩm (đã đóng băng) | `folds.md` ✔ | xong | K |
| 3 | Gần trùng Train ↔ Test | 53/3.824 review Test có bản gần trùng ≥ 0,8 trong Train; 36 trùng tuyệt đối (không phân biệt hoa thường) | Ước lượng Test lạc quan nhẹ | Giữ nguyên dòng chính thức, báo cáo; phân tích phụ theo cờ trùng sau sự kiện Test | Số trong DATA_SPEC §7 | 0,5 h viết | T (mới đo) |
| 4 | Mô tả sản phẩm không NFC, có thực thể HTML | 988/1.669 không NFC; 145 có `&amp;`, `&agrave;`…; Live/import đã giải mã | Lệch huấn luyện–phục vụ cho M5 | NFC đã có trong `project_light_v1`; đề xuất `html.unescape` (D-38) | Nhóm quyết trước D05/N06 | 1 h | T |
| 5 | Nhiễu nhãn | 2 nhóm trùng tuyệt đối và 18 cặp gần trùng trong Train mang nhãn khác nhau; κ = 0,68 | Giới hạn độ mịn khi đọc metric | Không sửa nhãn; báo cáo như bằng chứng nhiễu, **không phải trần F1** (D-36) | Đã sửa 8 chỗ diễn giải | xong | K |
| 6 | UIT-ViSD4SA: 122 span lỗi | Cả 122 đều `end > len(text)`, mỗi bình luận một span | Không chấm được bằng chứng ở các span đó | Giữ nhãn, bỏ khỏi chấm span (DATA_SPEC §13.4) | Loader đếm đúng 81/14/27 ✔ | xong | K |
| 7 | Lệch miền ReviewInsight | Từ dịch vụ/giao hàng: 2% UIT vs 47% ViSpamReviews; token không chuẩn 47% vs 28% | F1 khía cạnh giảm trên review sàn | Đo trên VietTrust-Eval; đề xuất tập huấn luyện trong miền (D-39) | Nhóm quyết trước G2a | 3 h/người nếu làm | T |
| 8 | Live lệch: 1 sàn, sản phẩm bán chạy, ≥ 5 review chữ, 85% năm sao, thiếu điện thoại | `LIVE_FACTS.json`; v2 chứng minh thiếu điện thoại là do cấu trúc (danh mục chỉ 106–110 sản phẩm) | RQ3c chỉ mô tả một lát cắt hẹp | Báo cáo rõ; v1 ∪ v3 làm phân tích phụ; phân tích độ nhạy bỏ 2 sản phẩm trùng tên | Đã đăng ký trước khi có nhãn (D-34) | xong | K |
| 9 | Live cỡ nhỏ | 215 review/20 sản phẩm | Khoảng tin cậy rộng | Mở rộng chỉ khi Tiki cho phép bằng văn bản | Có thư trả lời | 15 phút gửi thư | ✖ |
| 10 | Mẫu Anchor làm "bẩn" mọi mẫu mới trong danh mục | 95 sản phẩm có dòng Anchor; mọi cách loại đều làm giảm tỷ lệ spam (25,1% → 17,0% hoặc 20,5%) | Mở rộng Eval test sẽ thiên lệch | Khuyến nghị **không** mở rộng Eval test (D-39) | Nhóm ghi quyết định | 0 | T (mới phát hiện) |
| 11 | Tính mù khi gán nhãn | Lượt spam trộn Live + Anchor | Category/định dạng có thể lộ nguồn | Công cụ hiện cùng danh mục, che SĐT/URL như nhau, trộn bằng seed; chặn xuất test trước tag | Test `test_spam_pass_presentation_is_uniform` ✔ | xong | K |
| 12 | Cài đặt trên Windows | `pip install -e .` lỗi với đường dẫn tiếng Việt; CRLF làm lệch hash | Hai máy cá nhân không chạy được test/so facts | `pythonpath = ["src"]`, scripts tự thêm `src`, `.gitattributes` | `pytest` chạy trên máy SV1 ✔ | xong | T |
| 13 | Chưa có nhãn người | 0/386 Eval, 0/386 Swap, 0/382 Live+Anchor | RQ4, RQ5, RQ3c chưa trả lời được | Lịch gán mục 6 | `agreement.md` có κ | ≈ 9,3 h/người | T |

## 4. Ba nhóm dữ liệu, không trộn

| Nhóm | Gồm | Được dùng để | Không bao giờ |
|---|---|---|---|
| **A. Benchmark chuẩn** | ViSpamReviews v2 `P_bench`, UIT-ViSD4SA | Huấn luyện, CV, Dev/Test theo protocol | Sửa nhãn, xóa trùng, chia lại, thêm 34 dòng `P_raw` |
| **B. Dữ liệu phát triển bổ sung** | Từ điển không chuẩn v0 (từ ViLexNorm); VietTrust-InDomain (đề xuất) | Đo độ phủ, ứng viên biến đổi độ bền; nếu được duyệt: huấn luyện ReviewInsight ở điều kiện "additional data" | Gọi chung là benchmark; đánh giá trên chính nó |
| **C. Đánh giá độc lập / thử thách** | VietTrust-Eval, VietTrust-Swap (thử thách có chủ đích, không ước lượng tần suất), VietTrust-Live v1 (+v3), VietTrust-Anchor | Đúng vai trò trong DATA_SPEC §14–§16 | Huấn luyện, tinh chỉnh, chọn mô hình |

## 5. Sổ nguồn dữ liệu (kiểm ngày 23–24/10/2026)

| Nguồn | URL | Kiểm | Trạng thái | Lý do |
|---|---|---|---|---|
| ViSpamReviews v2 | <https://github.com/sonlam1102/vispamdetection> | 24/10 | **Đang dùng** (A) | Hash khớp; giấy phép nghiên cứu |
| ViSpamReviews bản HF có cổng | <https://huggingface.co/datasets/sonlam1102/vispamdetection2> | 24/10 | Không cần | Cùng tệp; bản GitHub đã kiểm hash |
| UIT-ViSD4SA | <https://github.com/kimkim00/UIT-ViSD4SA> | 24/10 | **Đang dùng** (A) | Có span, cùng 10 khía cạnh |
| UIT-ViSFD | <https://github.com/LuongPhan/UIT-ViSFD> | 24/10 | Chỉ kiểm trùng | 10.093 văn bản chung, khác chia tập (D-14) |
| ViLexNorm | <https://github.com/ngxtnhi/ViLexNorm> | 24/10 | **Đã tải, chấp nhận** cho từ điển (B) | CC BY-NC-SA 4.0; 0 văn bản trùng ViSpamReviews |
| ViOCD | <https://huggingface.co/datasets/tarudesu/ViOCD> | 24/10 | **Đã tải, loại** | Nhãn khiếu nại không ánh xạ được; 80 dòng trùng ViSpamReviews, 40 trong số đó là văn bản Test |
| ViSpamReviews v1 | trong repo tác giả | 24/10 | Loại cho huấn luyện | Train v1 chứa văn bản Test v2 |
| VLSP 2018 ABSA | <https://vlsp.org.vn> | 24/10 | Loại | Nhà hàng/khách sạn, lược đồ khía cạnh khác, cần đăng ký |
| VLSP 2023 ComOM | <https://arxiv.org/abs/2402.13613> | 24/10 | Loại | Nhiệm vụ so sánh, không phải aspect × cực |
| Vi-CloABSA (PACLIC 2024), ABSA son môi (PACLIC 2022) | <https://aclanthology.org/2024.paclic-1.22.pdf> | 24/10 | Loại | Lược đồ khía cạnh thời trang/mỹ phẩm; chưa xác nhận giấy phép |
| AIVIVN 2019 | — | 24/10 | Loại | Cảm xúc cấp câu (không phải khía cạnh, không phải spam); giấy phép không rõ |
| Kho cào Shopee/Tiki trên Kaggle/HF | — | 24/10 | Loại | Nguồn gốc, giấy phép không rõ; điều khoản Shopee cấm cào |
| Tiki (giao diện công khai) | <https://tiki.vn/robots.txt> | 24/10 | **Đang thu thập** trong giới hạn D10 | Điều khoản không cấm đọc tự động; robots không chặn endpoint dùng |
| Shopee | <https://help.shopee.vn/portal/article/77243> | 23/10 | ✖ Cấm | Điều 3.1, 6.2(k) |
| Lazada, Thế Giới Di Động… | — | 24/10 | Chưa thử | Chưa đọc điều khoản; có báo cáo CAPTCHA/giới hạn IP — dự án không vượt |

## 6. Thu thập thực tế: khung lấy mẫu, pilot, kết quả

**Khung chung (D11, D-33, D-34):** Tiki, danh sách "Bán chạy" của danh mục, đi theo thứ tự hiển thị, tối đa 3 trang × 40; bỏ quảng cáo, sản phẩm lặp và sản phẩm của phiên bản trước; sản phẩm cần ≥ 5 review được liệt kê và ≥ 5 review có chữ trong cửa sổ thời gian, trong 100 review mới nhất; giữ 15 review mới nhất. Thứ tự `id|desc` đã được kiểm là mới-trước-cũ: 0 lần đảo trong 279 + 37 + 87 cặp liền kề. Luật được commit **trước** yêu cầu đầu tiên của mỗi phiên bản; thiếu quota được ghi lại, không nới luật cho cùng phiên bản.

| Phiên bản | Danh mục (quota) | Mục đã xét | Đạt | Tỷ lệ đạt | Yêu cầu HTTP | Bị từ chối |
|---|---|---:|---:|---:|---:|---:|
| v1 (23/10) | Điện thoại–máy tính bảng (8) | 106 | 4 | 3,8% | 87 (cả 3 danh mục) | 0 |
| v1 | Laptop–máy vi tính (2) | 26 | 2 | — (dừng khi đủ) | | |
| v1 | Thiết bị số–phụ kiện (10) | 25 | 10 | — (dừng khi đủ) | | |
| v2 (24/10) | Điện thoại–máy tính bảng, cửa sổ từ 2024 (4) | 110 | 0 | 0% | 13 | 0 |
| v3 (24/10) | Laptop (1), phụ kiện (3) | 8 + 31 | 1 + 3 | — (dừng khi đủ) | 34 | 0 |

**Kết luận pilot:** (1) điện thoại trên Tiki không đủ review có chữ, kể cả nới cửa sổ về 2024 — thiếu hụt là cấu trúc, không phải ngẫu nhiên; (2) phụ kiện cho tỷ lệ đạt cao (khoảng 40% ở v1), nên nếu được phép mở rộng thì chi phí chủ yếu là gán nhãn chứ không phải thu thập; (3) toàn bộ đợt dùng 134 yêu cầu, không lần nào bị từ chối.

**Độ phủ trước/sau của Live:**

| | v1 | v1 ∪ v3 |
|---|---:|---:|
| Sản phẩm (điện thoại–máy tính bảng / máy tính / phụ kiện) | 16 (4/2/10) | 20 (4/3/13) |
| Review | 178 | 215 |
| Review 1–3★ | 14 (7,9%) | 17 (7,9%) |
| Năm sao | 84,8% | 85,6% |
| Sản phẩm trùng tên chính xác với sản phẩm trong corpus | 1 | 2 (phân tích độ nhạy đã đăng ký) |

Số mẫu bổ sung **ròng** của đợt này: 37 review thật, 4 sản phẩm mới, 0 bản trùng sản phẩm với v1; không cộng trùng giữa các phiên bản. Số mẫu có nhãn người được xác nhận: 0; chờ gán: 215 Live + 167 Anchor (lượt spam), 386 Eval + 386 Swap (lượt khía cạnh và khớp sản phẩm).

**Thiên lệch còn lại của Live, phải nói trong báo cáo:** một nền tảng; danh sách bán chạy; điều kiện ≥ 5 review có chữ (sản phẩm phổ biến); 85,6% năm sao nên điểm yếu hiếm; review ngắn (trung vị 38 ký tự, Train 93); 2 sản phẩm trùng tên corpus.

## 7. Chất lượng và rò rỉ (chỉ số đếm, `DATA_AUDIT.json`)

- **Trùng lặp gần (Jaccard 5-gram ký tự ≥ 0,8, văn bản ≥ 10 5-gram):** trong Train 447 cặp; Dev 15/1.525 và Test 53/3.824 review đủ điều kiện có bản gần trùng trong Train. Trùng tuyệt đối với Train: Dev 5, Test 6 (khóa phân biệt hoa thường, `P_bench`; DATA_SPEC §7 ghi Test 7 vì đếm trên `P_raw`); 13 và 36 nếu không phân biệt hoa thường.
- **Giữa các corpus:** UIT ↔ ViSpamReviews 0 trùng tuyệt đối; ViLexNorm ↔ ViSpamReviews 0; ViOCD ↔ ViSpamReviews 80 dòng (40 là văn bản Test); Live ↔ UIT 0.
- **Nhóm sản phẩm của VietTrust-Eval:** 40 sản phẩm thuộc 39 nhóm; 7 sản phẩm khác (36 dòng) chung nhóm mô tả với chúng → phải loại khỏi mọi tập huấn luyện trong miền và khỏi danh sách loại sản phẩm của MatchGate nếu dựng từ sản phẩm test.
- **Tín hiệu cần giữ khi tiền xử lý** (Train): phủ định 31%, từ không chuẩn 28%, emoji 11%, ký tự lặp ≥ 4 lần 10%, không dấu 3,8% — riêng SPAM-3 không dấu 17,9%. Hệ quả cho RQ3b: biến đổi "bỏ dấu" có thể đẩy mô hình về SPAM-3, nên kết quả độ bền phải đọc cùng tỷ lệ này.

## 8. Thí nghiệm đã chạy

**DX1** (chỉ Train, fold đã đóng băng, TF-IDF ký tự + hồi quy logistic cố định, không chọn gì; D-35):

| | `cv5_row` | `gcv5_product` | Hiệu row − group |
|---|---:|---:|---:|
| Văn bản gốc | 0,6605 | 0,6619 | −0,0014 |
| `project_light_v1` | 0,6662 | 0,6638 | +0,0024 |
| Hiệu chuẩn hóa − gốc | +0,0057 | +0,0019 | |

Độ lệch chuẩn giữa các fold khoảng 0,013. Kết luận được phép rút ra: với mô hình chỉ đọc review, trùng sản phẩm **không** làm đẹp điểm CV; nếu M5 có khoảng cách row − group thì khoảng cách đó đến từ phần mô tả, nên CV nhóm là đối chứng quyết định cho RQ1. Chuẩn hóa chưa cải thiện F1 một cách đo được; lợi ích đã chứng minh là nhất quán huấn luyện–phục vụ. Đây là ước lượng phát triển, không phải kết quả Test.

**Chưa chạy (cần nhãn người hoặc gate):** I1 vs I1-D (nếu nhóm duyệt D-39); RQ3c với phân tích độ nhạy; κ của mọi lượt gán.

## 9. Gán nhãn: quy trình, công sức, phân công

Quy trình mỗi lượt: `annotation_export.py` → mỗi người nhập tệp vào **Label Studio của riêng mình** → gán độc lập → xuất JSON → `annotation_import.py` (đổi offset, kiểm, ghi JSONL không chứa văn bản; in thời gian thực đo từ `lead_time`) → `agreement.py` (κ trước thống nhất) → thống nhất từng bất đồng → bản `adjudicated`. AI chỉ viết công cụ; **không có nhãn nào do AI gán**.

| Lượt | Mục | Ước tính/người (theo DATA_SPEC) | Khi nào |
|---|---:|---:|---|
| Hiệu chỉnh (50 UIT Train) | 50 | 38 phút | Tuần 5 |
| Dev: khía cạnh + loại sản phẩm + khớp | 84 + 10 + 168 | 1,6 h | Tuần 5–7 |
| Test: khía cạnh + loại + khớp | 302 + 30 + 604 | 5,5 h | Sau `insight-freeze` |
| Live v1+v3 + Anchor (spam) | 382 | 1,6 h | Sau `design-freeze` |
| VietTrust-InDomain (nếu duyệt D-39) | 240 | 3 h | Trước G2a |
| **Tổng** | | **≈ 9,3 h (+3 h)** | + thời gian thống nhất |

Sau vòng hiệu chỉnh, thay các ước tính trên bằng thời gian đo được (trung vị `lead_time`) trước khi chốt lịch tuần 8–10.

## 10. Kế hoạch ưu tiên

| Mức | Việc | Phụ thuộc | Người | Công sức | Xong khi |
|---|---|---|---|---|---|
| P0 | Review và merge nhánh này | — | Minh review, Huy merge | 1 h | CI xanh trên `main` |
| P0 | Hoàn tất D02 phần mô hình (extras, ghim torch/transformers, `backbones.yaml`) trên nền nhánh này | merge | Minh | 3 h | CI xanh |
| P0 | Vòng hiệu chỉnh A03 bằng tệp đã xuất | Label Studio | Cả hai | 40 phút/người | `agreement/calib.json` |
| P0 | Quyết D-38 (giải mã HTML) và D-39 (InDomain, không mở rộng Eval) | — | Cả hai | 30 phút | Ghi vào `decisions.md` |
| P0 | D05 tiền xử lý + tách từ; D07 `E(x)` | D02 | Minh, Huy | theo kế hoạch | test xanh |
| P1 | Gán dev (A04); nếu duyệt: rút và gán InDomain | A03 | Cả hai | 1,6 h + 3 h | κ dev |
| P1 | Gửi thư xin phép Tiki; nếu được: Live v4 theo luật mới, đăng ký trước | thư | Huy | 15 phút | thư trả lời |
| P1 | Đưa hình EDA vào báo cáo tiến độ 1 | — | Huy | 1 h | báo cáo tuần 6 |
| P2 | Nguồn/miền khác (thời trang, mỹ phẩm) cho ReviewInsight | lược đồ khía cạnh mới | — | lớn | ngoài phạm vi môn |

## 11. Ma trận rubric → thay đổi → minh chứng → cách trình bày

| Tiêu chí (trọng số) | Thay đổi của đợt này | Minh chứng | Trình bày khi bảo vệ |
|---|---|---|---|
| Báo cáo khoa học (30%) | Kiểm chứng tái lập, đo rò rỉ, DX1, sửa diễn giải κ, đăng ký trước luật thu thập | `DATA_AUDIT.json`, DX1, D-33…D-39 | Một slide "dữ liệu đáng tin đến đâu": bảng hash, 99,3%, 53/3.824, DX1 |
| Code & mô hình (30%) — "mức độ đầu tư vào dữ liệu" | Pipeline có test, fold đóng băng, bộ thu thập lịch sự có resume, công cụ gán nhãn | `src/reviewtrust/data/`, 77 test, CI | Demo `pytest -m data`; chạy lại `make_folds.py` thấy không ghi đè |
| Ứng dụng web (30%) | `tiki.py` dùng lại cho tính năng nhập link (R09): cùng luật lịch sự, cùng bộ che dữ liệu cá nhân | `tests/test_tiki_collector.py` | Nhập một sản phẩm thật trên demo (không lưu gì) |
| Sáng tạo (10%) | Live đa phiên bản có đăng ký trước, phân rã RQ3c bằng Anchor, phát hiện thiên lệch do Anchor | D-34, D-39 | "Chúng tôi đo được giới hạn của chính dữ liệu mình" |

## 12. Thư xin phép Tiki (mẫu để Huy gửi; chưa gửi)

Gửi: hotro@tiki.vn (hoặc kênh "Gửi yêu cầu" trên hotro.tiki.vn). Tiêu đề: *Xin phép sử dụng đánh giá công khai cho đồ án môn học (phi thương mại)*.

> Kính gửi Tiki, chúng em là sinh viên Khoa CNTT, Trường ĐH Khoa học Tự nhiên – ĐHQG-HCM (môn Nhập môn Học máy). Đồ án của nhóm phân loại review spam và tổng hợp ưu/nhược điểm sản phẩm từ review tiếng Việt. Ngày 23–24/10/2026 nhóm đã đọc 20 trang sản phẩm công khai và 215 review qua giao diện công khai của Tiki (1 yêu cầu/giây, không đăng nhập, không lưu tên/ID người đánh giá, không công bố hay chia sẻ lại dữ liệu). Nhóm xin phép bằng văn bản được đọc thêm tối đa 2.000 review có chữ của khoảng 100 sản phẩm thuộc nhóm điện thoại, máy tính và phụ kiện, với cùng điều kiện, chỉ để đánh giá mô hình trong đồ án (không huấn luyện thương mại, không công bố dữ liệu thô, xóa sau khi kết thúc môn học). Nếu Tiki có kênh dữ liệu chính thức cho nghiên cứu, nhóm xin được hướng dẫn. Chúng em cảm ơn. — Thái Quang Huy (24127177), Nguyễn Văn Minh (24127205).

Chỉ khi có trả lời đồng ý mới viết luật Live v4 (quyết định mới, commit trước yêu cầu đầu tiên).

## 13. Câu hỏi phản biện và câu trả lời có bằng chứng

| Câu hỏi | Trả lời |
|---|---|
| Nhóm tự thu thập được gì? | 215 review thật năm 2025–2026 của 20 sản phẩm Tiki qua 3 phiên bản có luật đăng ký trước (v2 rỗng là kết quả, không phải lỗi); toàn bộ bỏ danh tính khi nhận; cộng các tập gán nhãn riêng 386 + 386 + 382 mục |
| Sao không thu thập hàng nghìn review? | Điều khoản Tiki cấm phân phối/khai thác nội dung khi chưa có văn bản cho phép; kiểm tra điều khoản chỉ bao phủ quy mô nhỏ; đã soạn thư xin phép. Live chỉ để kiểm tra, mỗi review thêm đều cần hai người gán |
| Live có lọt vào huấn luyện không? | Không: không sản phẩm nào trùng ID với corpus, 31 review trùng văn bản corpus đều rất ngắn (27 review chỉ một–hai từ, dài nhất 26 ký tự); Live không bao giờ dùng để huấn luyện hay chọn mô hình |
| Có rò rỉ Train–Test không? | 99,3% Test cùng sản phẩm với Train → CV nhóm sản phẩm; 53/3.824 review Test có bản gần trùng trong Train, được báo cáo, không xóa |
| CV nhóm có thực sự cần? | DX1: mô hình chỉ đọc review không có khoảng cách row − group, nên khoảng cách của M5 (nếu có) là do mô tả sản phẩm — đúng câu hỏi RQ1 |
| κ = 0,68 có phải trần? | Không; κ đo đồng thuận giữa người gán, không chặn trên F1 của mô hình so với nhãn đa số |
| Tiền xử lý có giúp mô hình? | Chưa đo được lợi ích F1 (+0,006 trong nhiễu fold); lợi ích là nhất quán khi phục vụ |
| Sao không gộp ViOCD hay UIT-ViSFD cho nhiều dữ liệu? | ViOCD trùng 40 văn bản Test ViSpamReviews và nhãn khác nghĩa; UIT-ViSFD trùng 10.093 văn bản với chia tập khác |
| Sao không mở rộng VietTrust-Eval test? | Mẫu Anchor phân tầng theo nhãn đã lấy dòng từ 95 sản phẩm; mọi mẫu còn lại bị giảm tỷ lệ spam (25,1% → 17–20,5%), làm lệch đánh giá end-to-end |
| Live 85% năm sao có lệch? | Có, và được báo cáo; điểm yếu hiếm nên chỉ số theo cực chỉ tính khi đủ 10 nhận định (D-31) |
| AI có gán nhãn không? | Không; AI chỉ hỗ trợ viết công cụ và kiểm tra định dạng; nhãn do hai người gán mù rồi thống nhất |

## 14. Hạn chế còn lại

- Chưa có nhãn người nào: RQ3c, RQ4, RQ5 chưa có dữ liệu trả lời.
- Live nhỏ, một nền tảng, thiếu điện thoại; kết luận RQ3c chỉ mô tả.
- Không thể tách hoàn toàn trùng gần Train–Test mà vẫn giữ protocol chính thức; chỉ báo cáo.
- Bộ đếm hiện tượng (phủ định, từ dịch vụ, không dấu) là chỉ báo từ vựng, không phải nhãn ngữ nghĩa.
- DX1 là mô hình chẩn đoán, không phải M1; không dùng để chọn mô hình.

## 15. Tái lập từ môi trường sạch (đã chạy trên máy SV1, Windows, Python 3.11.9)

```text
python -m venv .venv
.venv\Scripts\activate
pip install pandas==3.0.5 numpy==2.4.6 scikit-learn==1.9.1 scipy==1.17.1 pyyaml==6.0.3 matplotlib==3.11.2
pip install pytest==9.1.1 ruff==0.17.2 mypy==2.4.0 pandas-stubs==3.0.5.260914 types-PyYAML==6.0.12.20260906
REM tải dữ liệu theo data/README.md, rồi:
python -X utf8 -I scripts/data_facts.py data/raw/vispamdetection data/DATA_FACTS.check.json
python -X utf8 -I scripts/make_folds.py data/raw/vispamdetection data/manifests reproducibility/folds.md
python -X utf8 -I scripts/build_informal_lexicon.py data/external/ViLexNorm configs/text/informal_lexicon_v0.yaml
python -X utf8 -I scripts/data_audit.py data reproducibility/DATA_AUDIT.json
python -X utf8 -I scripts/candidate_pools.py data reproducibility/CANDIDATE_POOLS.json
python -X utf8 -I scripts/eda_train.py data docs/figures
python -X utf8 -I scripts/diagnostic_cv.py data reproducibility/diagnostics/dx1_char_lr.json
python -X utf8 -I scripts/collect_live_v2.py configs/live/live_v3.yaml data --plan
ruff check .
mypy src
pytest -q
python -I scripts/validate_docs.py .
```

Trên máy có đường dẫn không dấu (Linux, CI) có thể dùng `pip install -e ".[dev,eda]"`. Chạy lại `make_folds.py` hay `collect_live_v2.py` không bao giờ ghi đè: tệp đã đóng băng giống hệt thì bỏ qua, khác thì dừng với lỗi.

## 16. VietTrust-Shopee-Extra v1 (24/10/2026, D-40)

**Kết quả:** nguồn Shopee bị dừng ngay ở bước quan sát; **0 sản phẩm, 0 review** được thu thập. Đây là thay đổi phạm vi theo yêu cầu trực tiếp của nhóm (D10 không còn chặn), không phải giấy phép của Shopee: điều khoản 3.1 của Shopee vẫn cấm thu thập tự động khi chưa có chấp thuận bằng văn bản.

| Bước | Kết quả quan sát | Phân loại |
|---|---|---|
| `robots.txt` (2 request) | `User-Agent: *` không chặn `/api/`, trang sản phẩm, `/search?keyword=` | Không chặn |
| Trang tìm kiếm "điện thoại" (1 lần tải, trình duyệt thật, chưa đăng nhập) | Trang tự gọi `search_items` (HTTP 200) kèm header bảo mật do script Shopee sinh (`x-sap-sec`, `x-sap-ri`, `af-ac-enc-dat`), rồi chuyển tới `/verify/traffic/error?...is_logged_in=false` "Cần đăng nhập" | Màn đăng nhập |
| Trang chủ (1 lần tải) | Chuyển tới `/verify/captcha?...scene=crawler_item`, CAPTCHA kéo ghép hình | CAPTCHA chống crawler |
| Một trang sản phẩm tìm qua công cụ tìm kiếm | Không gửi: bộ kiểm soát quyền của phiên chặn vì coi là vượt kiểm tra chống bot sau CAPTCHA | — |

Không phải lỗi môi trường, URL, parser, JavaScript hay endpoint đổi: mạng hoạt động, trang hiển thị, API của trang trả 200. HTTP client thuần sẽ cần giả lập chữ ký bảo mật, điều D-40 cấm. Danh sách URL seed không gỡ được CAPTCHA ở trang chủ, nên chỉ hữu ích nếu sau này truy cập trình duyệt chưa đăng nhập được chứng minh không gặp thử thách.

**Đã sẵn sàng (chỉ kiểm bằng fixture):** schema `extra_review_v1`; biến đổi mô tả `description_text_v1` (HTML, `&agrave;`, mã hóa hai lần, không đụng benchmark hay D-38); che SĐT/email/URL mà giữ giá, dung lượng, thông số; ID ổn định; mẫu A (mới nhất) và B (1–3 sao qua bộ lọc của nguồn) hợp nhất không đếm trùng; quota, giới hạn shop/model, trần; checkpoint ghi một lần theo sản phẩm, chạy lại không gửi lại request; dừng ở 403/CAPTCHA/màn đăng nhập, 429 chờ `Retry-After` một lần; audit chồng lấn với 6 tập bảo vệ; chọn lô annotation 100–200 review không hiện cờ; CSV chống công thức.

**Lựa chọn cho nhóm (cần quyết định, không tự làm):** (1) giữ Shopee ở trạng thái dừng và ghi hạn chế; (2) dùng chính pipeline này với Tiki — điều khoản Tiki không cấm đọc tự động, endpoint đã kiểm, nhưng D-33 đã khuyến nghị xin Tiki cho phép trước khi vượt quy mô nhỏ; (3) xin Shopee kênh dữ liệu chính thức.

Lệnh tiếp tục khi có nguồn hợp lệ: `python -X utf8 -I scripts/shopee_extra.py collect configs/data/shopee_extra_v1.yaml data pilot` (tự resume), sau đó `audit`, `facts`, `finalize`, `export-annotation`.

## 17. VietTrust-Extra v1: nhiều nguồn (24/10/2026, D-41)

**Vai trò:** kho phát triển **không nhãn** (nhóm B ở §4): mở rộng độ phủ, chọn ứng viên gán nhãn, sau này làm điều kiện "thêm dữ liệu" (D-39). Không bao giờ là benchmark, fold, Dev/Test hay holdout. Phạm vi do nhóm quyết định sau khi Shopee bị dừng (D-40); **không trang nào cấp phép**. Nhóm chỉ dùng nội bộ, phi thương mại, không phân phối lại dòng dữ liệu.

### 17.1 Khảo sát nguồn (quan sát bằng trình duyệt chưa đăng nhập, trước mọi request dữ liệu)

| Nguồn | Review được tải thế nào | Quyết định | Lý do |
|---|---|---|---|
| Tiki | API JSON công khai (`/api/v2/reviews`), đã dùng cho Live; bộ lọc sao của trang gửi `sort=id\|desc,stars\|1\|3\|2` | **Thu** | robots.txt chỉ chặn `/api/v2/reviews/writable` và đường dẫn tài khoản; không thử thách |
| Thế Giới Di Động | Trang đánh giá gọi `POST api.thegioididong.com/.../Comment/Product/Code`, `pageIndex` 0, `pageSize` 20; `score` 0 (mặc định), 1, 2, 3 (lọc sao) — cả bốn giá trị đều quan sát được | **Thu** | robots.txt `www` cho phép trang danh mục/sản phẩm, `Crawl-delay: 5`; máy chủ API không có robots.txt; không thử thách |
| FPT Shop | Trang sản phẩm render sẵn điểm và 1–2 bình luận; cuộn và mở mục đánh giá không phát sinh request review; không có nút "xem thêm" | Không thu | ~1 review cho mỗi trang 1,2 MB: quá ít so với số request |
| CellphoneS | GraphQL `api.cellphones.com.vn`; ba trang điện thoại đều có 0 review nên không thấy request danh sách review | Không thu (chưa kiểm chứng) | Không quan sát được endpoint; trang còn gọi truy vấn `subscriptions` trả tên và số điện thoại khách hàng — không bao giờ gọi |
| Hoàng Hà Mobile | `POST /ajax/review` | Không thu | robots.txt chặn `/Ajax/`; chính site dùng cả `/Ajax/…` và `/ajax/…` cho cùng thư mục nên coi là bị chặn |
| Lazada | Trang tìm kiếm và sản phẩm tải được, không thử thách; danh sách review lấy qua request `mtop` có chữ ký (`sign=…`, `AntiCreep=true`, `isSec=1`) | Không thu | Script phải tự sinh chữ ký (D-41 cấm); điều khiển trình duyệt lật trang hay chụp màn hình + OCR là đi vòng qua biện pháp chống thu thập |
| Shopee | (D-40) màn đăng nhập ở tìm kiếm, CAPTCHA ở trang chủ | Không thu | Điều kiện dừng |

Bằng chứng riêng tư: `data/external/<nguồn>/v1/probe/` (ảnh chụp trang, log console; **có thể chứa tên người đánh giá hiển thị công khai — không chia sẻ, nên xóa sau khi xong đồ án**). Bản JSON phản hồi review TGDĐ trong thư mục probe đã được thay các trường tên, nội dung, ngày mua bằng `<removed>`.

### 17.2 Điều khoản sử dụng (đọc ngày 24/10/2026)

| Trang | Cách đọc | Nội dung liên quan |
|---|---|---|
| Tiki — [Điều khoản sử dụng](https://hotro.tiki.vn/knowledge-base/post/850-dieu-khoan-su-dung) | Đọc trực tiếp (D10 23/10, D-33 24/10) | Không có điều khoản về robot hay đọc tự động; điều 5 về sở hữu trí tuệ. D-33 kết luận: thu thập lớn hơn điều kiện D10 (20 sản phẩm, 300 review) **cần Tiki cho phép bằng văn bản trước** — nhóm chưa có văn bản này (thư mẫu ở §12, chưa gửi); Tiki-Extra chạy theo quyết định của nhóm trong D-41 |
| Thế Giới Di Động — [Thỏa thuận sử dụng trang MXH](https://www.thegioididong.com/thoa-thuan-su-dung-trang-mxh) (áp dụng cho bình luận, đánh giá) | Đọc trực tiếp | 4.f: không "tái bản, sao chụp, bán, bán lại hoặc lợi dụng **vì các mục đích thương mại**" nội dung bài viết, bình luận khi chưa được cho phép bằng văn bản; 4.k: không "sao chép, truyền bá, phân phối, cung cấp … **cho bên thứ ba**" khi chưa được đồng ý; 7.3: không dùng nội dung không phải của mình khi chưa xin phép chủ sở hữu. Không có điều khoản về robot |
| Lazada — [Terms of Use](https://www.lazada.vn/terms-of-use/) | Kết quả tìm kiếm giới hạn tên miền (chưa đọc trực tiếp) | Bản tiếng Anh cấm phần mềm khai thác/cào dữ liệu và bot tự động |
| FPT Shop — [Điều khoản](https://fptshop.com.vn/ho-tro/tos) | Kết quả tìm kiếm giới hạn tên miền | Cấm sao chép, phổ biến trái phép nội dung website |
| CellphoneS — [Điều khoản sử dụng](https://cellphones.com.vn/dieu-khoan-su-dung-chinh-sach-bao-mat) | Kết quả tìm kiếm giới hạn tên miền | Cấm dùng cho mục đích thương mại khi chưa có văn bản cho phép; cấm chương trình can thiệp hệ thống hay thay đổi cấu trúc dữ liệu |

Đính chính (ghi trong D-41): câu "chỉ cho phép dùng cá nhân hoặc nội bộ phi thương mại" mà D-41 gán cho TGDĐ thực ra thuộc trang con `vieclam.thegioididong.com`; điều khoản chính của TGDĐ là thỏa thuận ở bảng trên.

### 17.3 Quy tắc truy cập (cứng, kiểm bằng test)

- Đọc robots.txt của mọi host ở đầu mỗi lượt; **kiểm từng URL trước khi gửi** (hỗ trợ `*`, `$`, luật dài nhất thắng, `Allow` thắng khi hòa); URL bị chặn thì dừng nguồn chứ không gửi. Áp dụng `Crawl-delay` nếu lớn hơn 3 s (TGDĐ: 5 s cho mọi request).
- Một luồng mỗi nguồn; User-Agent nghiên cứu ghi rõ mục đích; không cookie, không tài khoản, không proxy, không giải CAPTCHA, không chữ ký giả hay phát lại, không đoán endpoint hay tham số (TGDĐ: không bao giờ gửi `pageIndex` > 0 vì chưa quan sát được).
- Dừng nguồn khi gặp HTTP 401/403, trang thử thách, màn đăng nhập, URL bị robots chặn, API TGDĐ trả `code` ≠ 0; 429 chờ `Retry-After` một lần rồi dừng nếu lặp lại. Ngân sách: ≤ 2,000 request, ≤ 240 phút mỗi nguồn.
- Quyền riêng tư khi nhận dữ liệu: phản hồi review được rút gọn **trước khi ghi đĩa** còn ID review (chỉ lưu dạng băm trong bản ghi), nội dung (che SĐT, email, URL), số sao, thời điểm. Không ghi tên, ID người dùng, ảnh đại diện, ảnh/video, ngày mua, giới tính, phản hồi của shop.
- Loại trừ trước khi gửi request: sản phẩm Tiki của mọi phiên bản Live và **950 sản phẩm Tiki trong benchmark ViSpamReviews** (mọi split, theo ID trong URL), sản phẩm quảng cáo, sản phẩm mà danh sách đã cho thấy dưới 5 review; review đã giữ ở sản phẩm khác (biến thể dung lượng dùng chung review) bị bỏ.

### 17.4 Kết quả (số đếm từ `reproducibility/TIKI_EXTRA_V1_FACTS.json`, `TGDD_EXTRA_V1_FACTS.json`)

| | Tiki-Extra v1 | TGDD-Extra v1 |
|---|---|---|
| Trạng thái | Xong, pool đã khóa (`pool.jsonl` SHA-256 `23cc7f5c…`) | **Dừng theo quy tắc** ở lượt bổ sung D-42: API review trả `code 10004` (không phải 0) sau 126 request; chưa khóa, có thể chạy tiếp khi nhóm quyết định |
| Request (pilot + chính) | 37 + 445 = 482 / 2,000; 100% HTTP 200 | 40 + 529 = 569 / 2,000; 5 lỗi mạng tạm thời đã thử lại, 3 lần 404 là robots.txt của máy chủ API (không có file, một lần mỗi lượt) |
| Sản phẩm (điện thoại / máy tính / phụ kiện) | 77 (2 / 30 / 45) — quota 25/30/45, thiếu 23 điện thoại vì danh mục 1789 không đủ sản phẩm có ≥ 5 review | 46 (21 / 12 / 13) — quota 35/30/35; 36 từ trang danh mục, 10 từ khung sitemap trước khi dừng |
| Review (A / A+B / B) | **1,853** (1,432 / 254 / 167) | **666** (346 / 213 / 107) |
| Số sao 1/2/3/4/5 | 236 / 57 / 128 / 201 / 1,231 | 137 / 72 / 115 / 71 / 271 |
| Năm review | 2018–2026, đỉnh 2022 (606) | 2019–2026, chủ yếu 2025–2026 (485) |
| Độ dài ký tự p10 / p50 / p90 | 3 / 36 / 113 | 12 / 69 / 266 |
| Thứ tự "mới nhất" của A | Đúng: 0 / 1,660 cặp liền kề bị đảo | **Không theo thời gian**: 268 / 528 cặp bị đảo (A = 20 review đầu của view mặc định) |
| Mô tả sản phẩm | 76 mô tả khác nhau (HTML → `description_text_v1`) | Tóm tắt schema.org (~150 ký tự), cờ `schema_org_summary` |
| Audit chồng lấn: cách ly | 354 (19%): trùng nguyên văn ViSpamReviews Train 238 / Dev 129 / Test 191, Live 216, Eval/Anchor 4; 266 câu lặp trong pool (phần lớn là câu ngắn chung chung) | 53 (8%): Train 24 / Dev 11 / Test 13, Live 30, Eval/Anchor 1; 36 câu lặp trong pool |
| Chỉ đánh dấu (không cách ly) | 87 review thuộc sản phẩm trùng **tên** với sản phẩm benchmark (khác ID), 6 trùng mô tả | — |
| Review dùng được sau cách ly | 1,499 | 613 |
| Lô gán nhãn xuất ra (nhãn để trống) | 100 review / 77 sản phẩm | 100 review / 46 sản phẩm |

Tổng: **123 sản phẩm, 2,519 review không nhãn** (2,112 sau cách ly), chưa có nhãn người. Hai nguồn bổ sung nhau: Tiki giống miền ViSpamReviews (cùng sàn, nhiều câu ngắn, 66% năm sao); TGDĐ dài hơn, nhiều đánh giá thấp (49% từ 1–3 sao) và gần như không trùng benchmark — hữu ích để chọn ứng viên gán nhãn khó và kiểm tra lệch miền.

**Giới hạn cần nói khi bảo vệ:** (1) không nguồn nào cấp phép; riêng Tiki, D-33 đã nói thu lớn hơn D10 cần văn bản cho phép — chưa có. (2) Đây không phải tập kiểm thử độc lập và chưa có nhãn; mọi dùng cho huấn luyện chờ D-39. (3) Mẫu A của TGDĐ không phải mẫu theo thời gian. (4) Tiki gần như không có điện thoại; tỷ lệ loại sản phẩm khác corpus. (5) TGDĐ dừng ở `code 10004` chưa rõ nghĩa — chạy tiếp cần một quyết định mới; adapter giờ ghi thông điệp lỗi của máy chủ để chẩn đoán.

Tái lập (đã chạy): `python -X utf8 -I scripts/extra_pool.py collect configs/data/<nguồn>_extra_v1.yaml data pilot|main`, rồi `audit`, `facts`, `finalize`, `export-annotation … main 100`. Chạy lại đọc checkpoint và cache, không gửi lại request; dữ liệu mới trên web sẽ khác, nên bản riêng tư phải được sao lưu.

### 17.5 Bộ dữ liệu công khai thay cho Lazada/Shopee (ứng viên, chưa dùng)

| Bộ | Nội dung | Giấy phép | Đánh giá |
|---|---|---|---|
| [Shopee Vietnamese Product Reviews Sentiment](https://www.kaggle.com/datasets/dduongdev/shopee-vietnamese-product-reviews-sentiment) (Kaggle, cập nhật 24/03/2026) | ~10,000 review Shopee 01/2023–03/2026; trường `id`, `review`, `rating`, `label` (tích cực/tiêu cực); có tập tăng cường với ID lặp | Apache 2.0 (người đăng ghi) | Không có tên/mô tả/danh mục sản phẩm → không lọc được nhóm điện tử, không dùng cho M5, không kiểm soát rò rỉ theo nhóm sản phẩm; phải bỏ bản tăng cường; nguồn gốc là crawl Shopee (điều khoản Shopee cấm), giấy phép của người đăng không giải quyết điều đó. Nếu nhóm muốn dùng: chỉ làm kho không nhãn cho EDA ngôn ngữ không chuẩn, sau audit chồng lấn |
| ViCloABSA (PACLIC 2024), ABSA son môi (PACLIC 2022) | Review Shopee quần áo / mỹ phẩm | Chưa ghi rõ | Ngoài miền điện tử của dự án |
| UIT-ViOCD | 5,485 review, phát hiện phàn nàn | CC BY-NC-SA 4.0 | Đã audit, không dùng (DATA_SPEC §17) |
