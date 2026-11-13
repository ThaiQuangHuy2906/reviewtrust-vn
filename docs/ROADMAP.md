# Lộ trình thực hiện VietTrust

**B?n giao GitHub, D-83:** Huy ?? cho ph?p commit/push branch `experiment/m1-lowercase`. [G?i v? h??ng d?n g?i Minh](MINH_C_NONE_HANDOFF_VI.md) c? l?nh ki?m bundle, reference s?u c?u t? vi?t v? m?u k?t qu? c?n tr?. CI c?a branch theo GitHub; k?t qu? local kh?ng thay ki?m API/web c?a Minh.

**D-82, 11/11:** ?? s?a ki?m hash/ghi output c?a facts CLI v? score rule hit I0. [H??ng d?n ki?m t?ch h?p C_none](M1_CANDIDATE_INTEGRATION_VI.md) ghi bundle experimental ri?ng, b?ng ch?ng v? checklist API/web c?n ch?. D-81 gi? nguy?n snapshot; G1 v? model production ch?a ??i.

**Phiên bản:** 4.2.0 · **Ngày:** 23/10/2026 (trạng thái cập nhật 11/11/2026)

**Bổ sung D-81:** đã sửa hợp đồng export M1 và triển khai [nghiên cứu case × class weight](M1_CASE_WEIGHT_EXPERIMENT_VI.md) theo [prompt được cho phép](CODEX_NEXT_SESSION_PROMPT_VI.md). [Audit](../reproducibility/reviews/baseline_2026_11_11.md) phân biệt lỗi đã sửa, phát hiện bàn giao và phần ngoài checkout. [D-80](REVIEW_AND_UPGRADE_PLAN_VI.md) giữ vai trò snapshot trước sửa. M2w vẫn là classical winner, M1 là bundle xác suất tạm. D-81 không đổi lịch, owner, production hoặc gate.

Đã hoàn tất 64 fold fit và 24 khoảng bootstrap của D-81; [báo cáo kết quả](reports/M1_CASE_WEIGHT_REPORT_VI.md)
nêu trade-off theo lớp, đề xuất có điều kiện và việc còn chờ. Kiểm local không
đóng G1 hoặc công việc API/web của Minh.

**Bổ sung D-78/D-79:** [thí nghiệm lowercase M1](M1_LOWERCASE_EXPERIMENT_VI.md) đã chạy local trên bốn manifest Train với C=2. Huy cho phép kiểm thêm lowercase trước tone/segmentation và yêu cầu [báo cáo gửi người kiểm thử](reports/M1_CASE_REPORT_VI.md). C ổn định trên stress case hiện có; các khoảng tăng Macro-F1 C−B vẫn chứa 0. Giữ bundle A, ưu tiên C làm ứng viên experimental. Quyết định chính sách case và thay đổi bundle còn thuộc Huy/người tích hợp trong phạm vi riêng. Đây không là điều kiện đóng mốc hoặc việc mới của Minh. Lịch và gate bên dưới giữ nguyên.

**Lịch sử rollback 26/10/2026:** mã làm sớm của D02–D06 và A02 đã được lưu trữ ở tag `archive/pre-rollback-e13f25d`. Tại thời điểm đó, các việc này tính là chưa làm. Sau đó, D02/A02 và D03/D04 có bằng chứng mới. D05 đã merge ngày 07/11; D06 và B02/B03 có bằng chứng local Week 6. Những kết quả mới không thay bản lưu trữ. Dữ liệu và artifact đã đóng băng giữ nguyên. Xem [trạng thái tổng hợp hiện hành](PROJECT_STATUS.md).

Danh sách việc theo từng mốc, dùng mã việc để theo dõi trực tiếp trong tài liệu này. Theo D-54, không bắt buộc tạo GitHub issue, nhãn issue hoặc quản lý assignee; GitHub Project là tùy chọn. **SV1 = Thái Quang Huy (24127177)** phụ trách ReviewGuard; **SV2 = Nguyễn Văn Minh (24127205)** phụ trách ReviewInsight, các quy tắc, ứng dụng và dữ liệu mới (xem [PROJECT_GUIDE_VI §10](PROJECT_GUIDE_VI.md#10-phân-công-gợi-ý-cho-nhóm-2-người)). Đổi theo thực tế của nhóm. Chỉ đánh dấu việc hoàn thành khi đạt cột "Xong khi"; ghi bằng chứng và ngày hoàn thành ngay tại dòng tương ứng. Cách làm từng việc (file, hàm, test, lệnh, câu lệnh cho AI) nằm trong [IMPLEMENTATION_PLAN](IMPLEMENTATION_PLAN.md).

Cột **Mức** theo [PROJECT_SPEC §5](PROJECT_SPEC.md#5-scope): **TT** = Tối thiểu (bắt buộc phải xong), **MT** = Mục tiêu, **MR** = Mở rộng (chỉ làm khi mọi việc MT đã xong). Hết thời gian thì bỏ MR trước, rồi bỏ MT theo thứ tự cắt giảm trong PROJECT_SPEC §5.

**Tuần 4 của Huy — hoàn thành (xác nhận 30/10/2026, D-57).** D01, D13 và phần việc chung A01 đã xong; D14 mức Mở rộng đã chạy.

**Quy trình từ 02/11/2026 (D-63):** làm theo [CONTRIBUTING mục 2–3](../CONTRIBUTING.md#2-nhánh-và-commit). Không còn đầu việc xác minh cấu hình quản trị GitHub trong phân công hoặc điều kiện chuyển tuần. CI vẫn tự chạy để báo kết quả kiểm tra.

**Goal 1 của Minh — đã merge 09/11 (D-70):** B07/B08 vào `main` qua PR #90 tại `0bd2fc6`, hai check `test` và `validate` thành công. Có code, kiểm thử, review ledger và bảng Dev thật. [Danh mục file](../reproducibility/insight/README.md) dẫn bằng chứng. Trạng thái gate nhóm không suy ra từ hoàn thành cá nhân.

**Tuần 5 của Huy — hoàn thành và đã tích hợp (đối chiếu 01/11/2026).** D03, D04 và phần bắt đầu B01 đã kiểm; nhóm chốt D-38 v2; Kaggle qua kiểm GPU/HTTPS; export UI năm câu tự viết đã nhập đúng định dạng. PR #85/#86 đã merge và CI của `main` ở `665e725` đã qua. Huy xác nhận notebook Kaggle giữ Private. Bằng chứng và giới hạn ở [PROJECT_STATUS](PROJECT_STATUS.md) và `reproducibility/week5/`. B01 còn phần Week 6; G0/G1 của nhóm chưa được xác nhận.

Lịch tuần theo kế hoạch năm học 2026–2027 của Khoa (tuần 1 bắt đầu 28/09/2026; tuần 12 là tuần dự trữ; tuần 13–14 là đợt thi, nộp cuối kỳ dự kiến trong khoảng này — xác nhận với thầy). Ba nhánh chạy song song từ tuần 4: **ReviewGuard** (SV1), **ReviewInsight + quy tắc + gán nhãn** (SV2, cả hai cùng gán), **ứng dụng** (SV2, từ tuần 5).

## Bảng giai đoạn và phân công

Bảng này gom các việc theo giai đoạn và theo người làm, để dễ theo dõi. Trạng thái và điều kiện xong của từng việc vẫn ghi ở các bảng mốc bên dưới. Lịch làm việc theo tuần của từng người nằm ở cuối [IMPLEMENTATION_PLAN mục 9.2](IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).

| Giai đoạn | Tuần theo lịch | Mốc kiểm tra | Huy (SV1) | Minh (SV2) | Hai người cùng làm |
|---|---|---|---|---|---|
| 0. Đề cương | 3 | — | — | — | T00 |
| 1. Dữ liệu và khung repo | 4–6; D07 có thể sang 7 | G0, kiểm ở tuần 6 | D01, D03, D04, D06, D07, D13, D14 | D02, D05, D08, D09, D10 | — |
| 1b. Gán nhãn (song song) | 4–11 | — | — | A02 | A01, A03, A04, A05, A06 |
| 2. Baseline và web đầu tiên | 5–6 | G1 và báo cáo tiến độ 1, tuần 6 | B01, B02, B03 | B04, B05, B07, B08, B11 | B06 |
| 2b. Quy tắc, ReviewInsight, báo cáo sản phẩm | 7–8 | G2a, trước 21/11 | — | B09, B10, N13, N14, N15, N19, D11 | B12, N20 |
| 3. Mô hình neural ReviewGuard | 6–10 | G2 và báo cáo tiến độ 2, tuần 10 | N01, N02, N03, N04, N05, N06, N07, N08, N09, N16, N17, N18 | — | N10, N11, N12 |
| 4. Hiệu chỉnh và Test | 11 | G3, G4 | E01, E02, E03, E04, E05 | E07, E09 | E06, E08 |
| 5. Đóng gói và triển khai | 12 (tuần dự trữ) | Chuẩn bị G5 | R06 | R01, R02, R03, R04, R05, R08, R09, R10 | R07 |
| 6. Báo cáo và bảo vệ | 13–14 | G5 | — | — | W01, W02, W03, W04 |

Ý nghĩa các mốc kiểm tra ([PROJECT_SPEC §10](PROJECT_SPEC.md#10-milestones-and-gates)). Mốc chưa đạt thì chưa được bắt đầu giai đoạn sau:

- **G0:** dữ liệu đã kiểm hash, fold đã chốt, có EDA trên Train, đã kiểm điều khoản sàn.
- **G1:** có bảng baseline M0–M3 và M1c, có I0 trên UIT-ViSD4SA Dev, có số đo thời gian ba xương sống, trang Kiểm tra một review chạy công khai. Chưa qua G1 thì chưa chạy vòng chọn xương sống.
- **G2a:** chốt quy tắc và ReviewInsight bằng tag `insight-freeze`. Chỉ sau tag này mới gán nhãn tập test VietTrust-Eval và VietTrust-Swap.
- **G2:** chốt thiết kế ReviewGuard bằng tag `design-freeze`. Chỉ sau tag này mới dùng Dev ViSpamReviews, gán nhãn VietTrust-Live và chạm vào các tập Test.
- **G3, G4:** hiệu chỉnh nhiệt độ trên Dev một lần, rồi chấm mọi tập Test đúng một lần.
- **G5:** bundle triển khai trùng bundle đã đánh giá; nộp đủ năm sản phẩm.

## Mốc 0 — Đề cương (tuần 3, 12–17/10)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| T00 | Đề cương VietTrust (tiếng Việt + tiếng Anh) trong `docs/proposal/` — **đã xong 18/10/2026** | SV1+SV2 | TT | PDF dưới 10 trang |

## Mốc 1 — Dữ liệu (G0, tuần 4–5, 19/10–31/10)

Lịch ban đầu của nhóm việc này là tuần 4–5. Sau rollback, D05/D06 thực hiện ở Week 6 và D07 có thể sang Week 7; lịch theo người ở IMPLEMENTATION_PLAN mục 9.2 điều khiển thời điểm thực hiện. Chỉ đóng G0 khi đủ điều kiện của PROJECT_SPEC §10.

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| D01 | **Đã hoàn thành (SV1 xác nhận).** Cài đúng phiên bản (Python 3.11, pandas 3.0.5, numpy 2.4.6, scikit-learn 1.9.1, scipy 1.17.1; D-32), clone ViSpamReviews vào `data/raw/` theo commit, chạy `scripts/data_facts.py`, so với `reproducibility/DATA_FACTS.json` | SV1 | TT | Trùng khớp hoàn toàn |
| D02 | **Hoàn thành 30/10/2026 qua PR #81.** Khung package, phụ thuộc/lock, ba revision và kiểm tokenizer/encoder đã qua; CI `test` và docs `validate` xanh trên `main` ở commit `a306ee61`. Ngoại lệ nguồn duy nhất `py_vncorenlp==0.1.4` đã duyệt ở D-53; chưa chạy Kaggle GPU | SV2 | TT | CI xanh trên `main` |
| D03 | **Hoàn thành kiểm local 30/10/2026 (D-58).** Loader benchmark/raw từ zip hoặc CSV đã giải nén, ánh xạ schema, kiểm hash, giữ dòng và nhãn, nhóm sản phẩm đúng D-23; loader UIT giữ nhãn của span sai offset. Test dữ liệu thật khớp số Train, nhóm và số dòng các tập; không đọc nhãn held-out. Bằng chứng: `reproducibility/week5/README.md` | SV1 | TT | Test khớp DATA_SPEC §5.1, §6 và §13.2 |
| D04 | **Hoàn thành kiểm local 30/10/2026 (D-58).** `scripts/make_folds.py` tái lập bốn mapping vào thư mục tạm hai lần: hash và supports đều khớp bản đóng băng. Có inner split và kiểm nhóm không trùng fold. Giữ nguyên byte của bốn manifest gốc và `reproducibility/folds.md`; không sinh lại vào `data/manifests/` | SV1 | TT | Chạy lại ra cùng hash |
| D05 | **Đã tích hợp 07/11/2026 qua PR #89, `51359d9`; CI merge xanh.** Code `project_light_v2` và cache 23.181 dòng giữ hash D05. Máy Huy đã tái lập cache đúng hash; D-73 xử lý đường dẫn Unicode. [Hồ sơ D05](../reproducibility/d05/README.md) giữ snapshot trước merge | SV2 | TT | Test DATA_SPEC §9.1 và SYSTEM_SPEC §8, Java và cache bắt buộc qua |
| D06 | **Đã tạo và kiểm local 07/11/2026 (D-72).** `data/eda.py`, notebook sạch output và tám hình tổng hợp Train của hai corpus. N-gram lọc Eval/Anchor; ví dụ chỉ là view riêng tư đã che. Bằng chứng ở `reproducibility/week6/eda_summary.json` và `figure_validation.json` | SV1 | TT | Hình lưu trong `docs/figures/` (không có văn bản thô) |
| D07 | Kiểm tra tỉ lệ đủ điều kiện ngữ cảnh `E(x)` sau tiền xử lý | SV1 | MT | Ghi số vào `decisions.md`; nếu < 100% thì thêm M4_E |
| D08 | **Đã xong 23/10/2026 (commit `0a503883`; `decisions.md` mục ROADMAP D08, D09).** Clone UIT-ViSD4SA, kiểm SHA-256 (DATA_SPEC §13.1), chạy `scripts/insight_data_facts.py`, ghi commit hash vào `decisions.md` | SV2 | TT | Khớp `reproducibility/INSIGHT_DATA_FACTS.json` |
| D09 | **Đã xong 23/10/2026: hai hash khớp (kiểm lại 25/10/2026).** Sinh manifest VietTrust-Eval (`--eval-manifest`) và VietTrust-Swap (`--swap-manifest`), riêng tư, kiểm hash | SV2 | TT | Hash khớp DATA_SPEC §14.2 và §14.6 |
| D10 | **Đã xong 23/10/2026: Tiki được phép có điều kiện, Shopee không.** Kiểm tra điều khoản sử dụng và `robots.txt` của sàn trước khi gửi bất kỳ yêu cầu nào (DATA_SPEC §15.2); ghi kết quả, ngày, đường dẫn vào `decisions.md` | SV2 | MT | Có quyết định "được phép" hoặc "bỏ VietTrust-Live" |
| D13 | **Đã xong 23/10/2026 (D-31).** Sinh manifest VietTrust-Anchor (`--anchor-manifest`): 167 dòng Train cùng danh mục, ngoài 40 sản phẩm VietTrust-Eval, phân tầng theo nhãn gốc (DATA_SPEC §16); riêng tư, kiểm hash | SV1 | MT | Hash khớp DATA_SPEC §16.2 |
| D14 | **Đã chạy 24–25/10/2026 theo yêu cầu của nhóm (D-40 đến D-44).** VietTrust-Extra v1: kho phát triển **không nhãn** từ Tiki (151 sản phẩm / 3.792 review), Thế Giới Di Động (394 / 5.768), Hoàng Hà Mobile (428 / 11.166) bằng `scripts/extra_pool.py` (mã thu thập đã lưu trữ); Shopee, Lazada, FPT Shop, CellphoneS không thu (lý do trong D-40, D-41); audit chồng lấn; từ D-45 chạy theo config, không cần commit hay ghi quyết định trước; lô 100 ứng viên gán nhãn mỗi nguồn (nhãn trống). Không bao giờ là Dev/Test/holdout; dùng huấn luyện chờ D-39 | SV1 | MR | Facts `reproducibility/*_EXTRA_V1_FACTS.json`; dataset card B4–B6 |

## Mốc 1b — Gán nhãn (dev tuần 4–7; test tuần 8–10 sau G2a)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| A01 | **Đã hoàn thành (Issue #1).** Đọc và thống nhất [hướng dẫn gán nhãn](annotation/HUONG_DAN_GAN_NHAN.md) (thống nhất ở bản 3.2.1: khía cạnh, khớp sản phẩm, nhãn spam cho VietTrust-Live; bản hiện hành 3.3.0 thêm mục 11 về VietTrust-Anchor, D-31 — cả hai đọc lại mục 11 trước A06); sửa nếu cần thì tăng phiên bản | SV1+SV2 | TT | Cả hai đồng ý trước khi gán nhãn |
| A02 | **Hoàn thành kiểm local (30/10/2026).** Minh đã gán năm câu tự viết trên UI rồi nhập lại thành công; emoji/NFD/hai cặp/câu rỗng và 42 test local đều qua. D-55 khai báo đơn vị offset tường minh; kiểm CI hiện hành ở PR `feature/local-annotation-workflow` trước khi merge bản sửa. Bộ lọc và gate test/Live đã kiểm. Xem [hướng dẫn chạy](annotation/CONG_CU_GAN_NHAN.md) và `reproducibility/week4/annotation_smoke.json`. Chưa gán nhãn corpus thật | SV2 | TT | Xuất JSON nhãn + span, không có văn bản trong Git; test bộ lọc |
| A03 | **Hoàn tất 07/11/2026; Huy xác nhận đã thảo luận khác biệt.** Hai bộ nhãn đủ 50 câu đúng mẫu. [Agreement](../reproducibility/agreement.md): SV1 0,883721; SV2 0,827815 với nhãn UIT, đều đạt 0,7; không cần vòng hai | SV1+SV2 | TT | Pair F1 với nhãn gốc ≥ 0,7 (hoặc đã làm lại một vòng); số này là mốc tham chiếu của người cho RQ4 |
| A04 | **10/11/2026: lượt SV1 của Huy đã nhập từ Excel và kiểm đủ 84/168/10 bản ghi; còn SV2, agreement và thống nhất.** Tập **dev**: lượt khía cạnh 84 review + loại 10 sản phẩm; lượt khớp sản phẩm 168 mục (trộn); tính κ, thống nhất. Bắt đầu Week 6, hoàn tất Week 7 | SV1+SV2 | TT | `reproducibility/agreement.md` có κ dev; nhãn thống nhất lưu riêng tư |
| A05 | **Sau tag `insight-freeze` (G2a)**: tập **test** — lượt khía cạnh 302 review + loại 30 sản phẩm; lượt khớp sản phẩm 604 mục; tính κ, thống nhất | SV1+SV2 | TT (khớp sản phẩm: MT) | κ test trong `agreement.md`; xong trước tuần 11 |
| A06 | **Sau tag `design-freeze` (G2)**: gán nhãn spam VietTrust-Live (≤ 300 review) trộn chung một lượt với 167 dòng VietTrust-Anchor (DATA_SPEC §16), tính κ, thống nhất | SV1+SV2 | MT | κ trong `agreement.md` |

## Mốc 2 — Baseline và web đầu tiên (G1, tuần 5–6; báo cáo tiến độ 1 tuần 6, 02–07/11)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| B01 | **Đã triển khai và kiểm local Week 6 (D-72).** Có metric, calibration, bootstrap, Holm, Wilson và evidence hit; test công thức, biên và tái lập dùng dữ liệu giả. Không dùng Dev thật để fit nhiệt độ trong lượt này | SV1 | TT | Test ML xanh |
| B02 | **Đã chạy local 07/11/2026.** M0–M3 có pooled OOF và từng fold trên hai manifest năm fold; M2w tốt nhất với `C=0.5`. [Kết quả](../reproducibility/metrics/classical_cv.json); M1 `C=2` đã fit toàn Train cho tích hợp G1 | SV1 | TT | Bảng pooled-OOF + per-fold |
| B03 | **Đã chạy local 07/11/2026.** M2w và M1c có OOF trên `cv3_row` và `gcv3_product`; M1c dùng `C=2` của M1. Dự đoán giữ riêng tư, bảng tổng hợp ở hồ sơ B02 | SV1 | TT | Có dự đoán OOF để so cặp với M4/M5 |
| B04 | `src/reviewtrust/serving/`: FastAPI `/analyze`, `/model`, `/healthz`, `/readyz` với M1; schema strict; lỗi chuẩn | SV2 | TT | Test API xanh |
| B05 | `web/`: trang Kiểm tra một review + Giới thiệu, gọi API, trạng thái tải/lỗi | SV2 | TT | Chạy local, dùng được trên điện thoại |
| B11 | **Triển khai thử sớm** lát cắt M1 (trang Kiểm tra một review) lên Cloud Run bằng Dockerfile tạm, để phát hiện sớm lỗi Java/VnCoreNLP, bộ nhớ, thanh toán | SV2 | TT | URL công khai chạy trước báo cáo tiến độ 1 |
| B07 | **Đã merge qua PR #90 ngày 09/11/2026, D-70.** IB/I0, khai thác Train và review ledger đầy đủ; lexicon_v3 có hash; I0 Dev micro-F1 0,601036. [Bằng chứng](../reproducibility/insight/README.md) | SV2 | TT | Code/test, lexicon đã rà và điểm IB/I0 Dev đã có |
| B08 | **Đã merge qua PR #90 ngày 09/11/2026.** TF-IDF + 30 LR; C=2, τ=0,3; Dev micro-F1 0,711554. [Bảng kết quả](../reproducibility/metrics/insight_dev.json) | SV2 | TT | Bảng pair/aspect F1, chín cấu hình, Train-only và convergence đã kiểm |
| B06 | **Đã chuẩn bị [bản nháp](progress/PROGRESS_WEEK6_VI.md); chưa ghi nhận đã nộp.** Báo cáo tiến độ 1 (DELIVERABLES §3) | SV1+SV2 | TT | Đã nộp |

## Mốc 2b — Quy tắc, ReviewInsight và báo cáo sản phẩm (G2a, tuần 7–8, chốt trước 21/11)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| B09 | `src/reviewtrust/aggregation/`: `routing_v1`, `relevance_v1` (MatchGate), `aggregate_v1`, cảnh báo báo cáo; test fixture G1–G14, A1–A5 và bất biến (SYSTEM_SPEC §4) | SV2 | TT (MatchGate: MT) | Test xanh |
| B10 | `/api/v1/product/analyze` với M1 + I0 và trang **Phân tích sản phẩm** bản đầu (sản phẩm mẫu do nhóm tự viết) | SV2 | TT | Demo local: sản phẩm mẫu → báo cáo có điểm mạnh/yếu, bằng chứng |
| N13 | I2: 3 xương sống (PhoBERT-base, ViSoBERT, BamiBERT) × 3 learning rate (seed 42) + seed 13, 2026 cho cấu hình được chọn trên UIT-ViSD4SA; xương sống, rate và ngưỡng `τ` chọn cùng lúc trên Dev | SV2 | MT | Bảng Dev; trọng số lưu riêng tư |
| N14 | Mệnh đề bằng chứng (ML_SPEC §16.4) cho IB, I0–I2, evidence hit trên UIT Dev theo số mệnh đề | SV2 | TT | Bảng hit rate |
| N15 | Chọn ReviewInsight runtime trên VietTrust-Eval dev (ML_SPEC §16.6) | SV2 | TT | Ghi vào `decisions.md` |
| N19 | Danh sách loại sản phẩm `configs/relevance/product_types_v1.yaml` (từ tên sản phẩm Train ngoài tập test, rà trên 5 sản phẩm dev đầu); quy tắc runtime của MatchGate trên 5 sản phẩm dev sau (ML_SPEC §17.7) | SV2 | MT | Có hash; `active`/`display_only` ghi vào `decisions.md` |
| D11 | **Đã xong 23/10/2026: 16 sản phẩm Tiki, 178 review (DATA_SPEC §15.6); bổ sung 24/10/2026: v2 rỗng theo luật, v3 4 sản phẩm, 37 review (DATA_SPEC §15.7, D-33, D-34).** Nếu được phép: script thu thập VietTrust-Live (20 sản phẩm × tối đa 15 review mới nhất), bỏ dữ liệu cá nhân ngay khi nhận, che số điện thoại/email/link, ghi `reproducibility/LIVE_FACTS.json` (chỉ số đếm và hash) | SV2 | MT | Tệp riêng tư + hash; không có văn bản trong Git; xong trước tuần 10 |
| B12 | `src/reviewtrust/evaluation/endtoend.py`: chính sách P0, P_rand, P1, P*, P1+R, P1+R* và biến thể gold, tham chiếu `C*`, `C*_rel`, metric nhận định và MatchGate (ML_SPEC §17); test trên dữ liệu giả — phải xong **trước** G2a vì G2a chốt cả phần này | SV1+SV2 | TT (MatchGate: MT) | Test xanh; có trong danh sách chốt G2a |
| N20 | **Chốt G2a**: ReviewInsight, lexicon, mệnh đề, `routing_v1`, `relevance_v1` + danh sách loại, `aggregate_v1`, chính sách và độ đo end-to-end (ML_SPEC §9); commit hash | SV1+SV2 | TT | Tag `insight-freeze` trên Git |

## Mốc 3 — Mô hình neural ReviewGuard (tuần 6–10; báo cáo tiến độ 2 tuần 10, 30/11–05/12)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| N01 | **Đạt điều kiện smoke GPU ngày 07/11/2026 theo notebook Huy xuất.** M4/PhoBERT chạy xong cv3_row fold 0, seed 42 trên CUDA/Tesla T4. Code, test CPU và phạm vi kiểm ở [hồ sơ Week 6](../reproducibility/week6/README.md#n01--bằng-chứng-kaggle-do-huy-xuất). Chưa chọn backbone hoặc nghiệm thu G1 | SV1 | TT | Chạy thử 1 fold thành công |
| N02 | **Hoàn tất theo notebook Huy xuất ngày 07/11/2026 và D-75.** Đủ năm epoch timing CUDA/Tesla T4; dự toán 39,809 giờ so với khoảng 48,533 giờ còn lại do Huy báo. Giữ Target 97 fit, chưa cắt thí nghiệm; chưa chọn backbone hoặc đóng G1. [Bằng chứng](../reproducibility/week6/README.md#n02--timing-cuda-và-ngân-sách-d-75) | SV1 | TT | Ghi vào `decisions.md`, quyết định có cắt thí nghiệm không |
| N03 | **Vòng chọn xương sống**: M4-P, M4-V, M4-B × 3 learning rate × `cv3_row` (seed 42) → chọn `B*` (ML_SPEC §7.3 bước 2); rồi M4 trên `B*` seed 13 và 2026 với L0 | SV1 | TT | Bảng ba xương sống; `B*` và learning rate ghi vào `decisions.md`; có `SD_L0` |
| N04 | M4: loss L1, L2 (seed 42), quy tắc thay L0 của ML_SPEC §7.3 | SV1 | MT | Ghi loss được chọn và lý do |
| N05 | M4 trên `gcv3_product` 3 seed | SV1 | TT | Bảng mean ± SD hai chế độ |
| N06 | Cache cửa sổ mô tả bằng `B*` đóng băng cho các mô tả của Train (mô tả của Dev/Test được mã hóa ở E02/E03) | SV1 | TT | File cache + hash, test chọn cửa sổ `[0,3,5]` |
| N07 | M5 trên `B*`: 3 learning rate trên `cv3_row` (seed 42), seed 13, 2026; `gcv3_product` 3 seed | SV1 | TT | Bảng hai chế độ |
| N08 | M5 với mô tả bị xáo, seed 13 và 2026 (tính lại tín hiệu chép); bootstrap theo cặp M5 − M4 và M5 − M5 xáo (ML_SPEC §7.6, §12.1) | SV1 | TT | Bảng đối chứng có khoảng tin cậy |
| N10 | Quyết định promote M5 (ML_SPEC §7.4), đo latency CPU và bộ nhớ khi nạp M4 + M5 + I2 | SV1+SV2 | TT | Ghi vào `decisions.md` |
| N17 | Lưu dự đoán OOF `gcv3_product` của công thức ReviewGuard runtime cho các review VietTrust-Eval và VietTrust-Anchor (ML_SPEC §17.2) | SV1 | TT | File riêng tư + hash |
| N18 | Cài 4 phép biến đổi robustness (ML_SPEC §11), kiểm tay 50 ví dụ Train mỗi phép, đóng băng từ điển teencode và seed | SV1 | MT | Bảng kiểm tay; cấu hình đã freeze |
| N09 | R1: công thức tác giả, 3 seed | SV1 | MR | Cấu hình và log sẵn sàng cho Test |
| N16 | Probe độ nhạy ngữ cảnh của M5 (ML_SPEC §17.5); ba đối chứng M5 còn lại | SV1 | MR | Bảng chẩn đoán |
| N11 | **Chốt thiết kế G2**: danh sách ReviewGuard của ML_SPEC §9, commit hash | SV1+SV2 | TT | Tag `design-freeze` trên Git |
| N12 | Báo cáo tiến độ 2 | SV1+SV2 | TT | Đã nộp |

## Mốc 4 — Hiệu chỉnh và Test (G3–G4, tuần 11, 07–12/12)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| E01 | Huấn luyện lại toàn Train với `final_epochs` (M4, M5 × 3 seed; hai xương sống không được chọn 1 lần, seed 42; mô hình cổ điển 1 lần) | SV1 | TT | Trọng số lưu riêng tư |
| E02 | Dev một lần (fp32) → fit `T`, kiểm tra điều kiện hợp lệ | SV1 | MT | `calibration.json` |
| E03 | **Test một lần** cho toàn bộ registry ReviewGuard (fp32), lưu dự đoán; chạy VietTrust-Live bằng ReviewGuard runtime; phân rã RQ3c bằng VietTrust-Anchor (DATA_SPEC §15.4) | SV1 | TT (Live: MT) | File dự đoán + hash; không chạy lại |
| E07 | **Test một lần** cho IB, I0–I2 trên UIT-ViSD4SA Test và VietTrust-Eval test | SV2 | TT | Bảng pair/aspect F1, evidence hit, khoảng tin cậy |
| E04 | Bootstrap theo cụm sản phẩm, Wilson cho recall, so sánh C1–C2 với p-value và Holm (C3 đã báo cáo trên CV) | SV1 | TT | Bảng kết quả cuối |
| E08 | End-to-end P0, P_rand, P1, P* (+ biến thể gold) trên VietTrust-Eval test, so sánh C4 | SV1+SV2 | TT | Bảng ML_SPEC §17.4 + ví dụ đã che PII |
| E09 | MatchGate (RQ5b) trên VietTrust-Eval test và VietTrust-Swap test; P1+R, P1+R* so với P1 | SV2 | MT | Bảng ML_SPEC §17.7, ghi rõ là stress test |
| E05 | Chạy robustness đã đóng băng ở N18 trên Test | SV1 | MT | Bảng robustness |
| E06 | Phân tích lỗi theo lớp/nền tảng/danh mục/độ dài; lỗi khía cạnh; nhận định không được hỗ trợ | SV1+SV2 | TT | Mục phân tích lỗi trong báo cáo |

## Mốc 5 — Đóng gói và triển khai (tuần dự trữ 12, 14–19/12; cổng G5 qua ở tuần 13–14 sau khi đã diễn tập demo)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| R01 | `scripts/build_bundle.py`: bundle (ReviewGuard, ReviewInsight, `aggregation.json`) + `manifest.json` + `card.json` | SV2 | TT | `bundle_id` ổn định |
| R08 | Hoàn thiện dashboard sản phẩm (SYSTEM_SPEC §5.4) với mô hình runtime; trạng thái rỗng, cảnh báo, danh sách "có thể nói về sản phẩm khác" | SV2 | TT | Playwright: sản phẩm mẫu → báo cáo, bằng chứng, `NO_CLAIMS` |
| R09 | Nhập từ link sản phẩm `/api/v1/product/import` (SYSTEM_SPEC §3.6), chỉ bật khi D10 cho phép | SV2 | MT | Test API với phản hồi giả lập; demo nhập một sản phẩm thật |
| R02 | Hoàn thiện `/explain` và trang Mô hình | SV2 | MT | Test API + E2E xanh |
| R10 | `/batch` và trang Hàng loạt | SV2 | MR | Test API xanh |
| R03 | Dockerfile (Python 3.11, JRE 17, VnCoreNLP đã kiểm hash, chạy non-root) | SV2 | TT | `docker run` local, `/readyz` = 200 |
| R04 | Deploy Cloud Run (2 vCPU, 4 GiB, timeout 180 s, max 2 instance), cảnh báo ngân sách; nếu không có thẻ thanh toán thì dùng nơi chạy dự phòng trong SYSTEM_SPEC §9.2 | SV2 | TT | URL công khai chạy |
| R05 | Load test (cả `/product/analyze` 50 review), đo p50/p95, cold start, bộ nhớ | SV2 | TT | `reproducibility/release.md` |
| R06 | Quét secret/dữ liệu trên repo và image | SV1 | TT | Không phát hiện |
| R07 | Quay video demo dự phòng | SV1+SV2 | TT | Video theo kịch bản DELIVERABLES §6 |

## Mốc 6 — Báo cáo và bảo vệ (tuần 13–14, 21/12/2026–02/01/2027)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| W01 | Báo cáo cuối theo DELIVERABLES §4 (dùng lại mẫu LaTeX trong `docs/proposal/`), kèm phụ lục khai báo công cụ AI | SV1+SV2 | TT | PDF, mọi số có nguồn |
| W02 | Slide theo DELIVERABLES §5 | SV1+SV2 | TT | PDF + PPTX |
| W03 | Tập demo, tập trả lời câu hỏi phản biện (DELIVERABLES §9) | SV1+SV2 | TT | Tập ít nhất 2 lần |
| W04 | Đóng gói nộp: báo cáo, mã nguồn ZIP (không dữ liệu), mô hình (kênh riêng), slide, URL | SV1+SV2 | TT | Checklist DELIVERABLES §7 tick hết |

## Separate course Data report

The [English Data report](reports/data_report/README.md) addresses `ml-data.pdf`. Its publication does not replace the acceptance criteria for B06, A04 or project gates.
