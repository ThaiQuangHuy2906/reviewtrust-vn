# Lộ trình thực hiện VietTrust

**Phiên bản:** 4.2.0 · **Ngày hợp đồng:** 23/10/2026 · **Đối chiếu trạng thái:** 18/12/2026.

Tài liệu này giữ mã việc, phân công, mức và điều kiện hoàn thành. Trạng thái kèm
bằng chứng tập trung ở [PROJECT_STATUS](PROJECT_STATUS.md); cách làm ở
[IMPLEMENTATION_PLAN](IMPLEMENTATION_PLAN.md); danh sách nộp bài ở [checklist nộp bài](submission_checklist.md) (D-106). Toàn bộ Gate **G0–G4** đã hoàn tất và đóng băng; nhánh phát triển Web Presentation và Web Application đã merge vào `main` (`56a6ce4`, PR #182; đính chính D-131 tại `ebc7b59`, PR #184); bản **`release-3`** (Web App v2, `bundle_id = 0f54d7e49fa0`) đã hoàn tất nghiệm thu và chạy công khai trên Azure Container Apps ngày 18/12/2026, giữ `release-2` (`2377ef1b19bb`) làm bản rollback ([hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--release-3-18122026)).

[Data report](reports/data_report/README.md) có bản LaTeX/PDF tiếng Anh riêng theo đề
`docs/course/ml-data.pdf`; PDF và ZIP nằm ngay trong `docs/reports/data_report/`. D-97 cập nhật bố cục. Ngày 15/11, D-98 làm rõ cách hai người cùng rà nội dung và chốt nhãn, diễn giải agreement và cách đọc biểu đồ. D-99 sửa cách mô tả κ và thêm bảng agreement trước thống nhất. D-100 rút chi tiết κ xuống chú thích và gom phần trình bày n-gram, giữ cỡ chữ và kích thước hình. README báo cáo dẫn hồ sơ kiểm local. Bản báo cáo này không thay điều kiện hoàn thành B06, A04 hoặc các gate.

**SV1 = Thái Quang Huy (24127177)** phụ trách ReviewGuard.
**SV2 = Nguyễn Văn Minh (24127205)** phụ trách ReviewInsight, các quy tắc, ứng dụng
và dữ liệu mới. Hai người cùng gán nhãn độc lập trước khi thống nhất bất đồng.
Chỉ đánh dấu xong khi đủ điều kiện và bằng chứng; không đổi owner từ một kiểm local.

Cột **Mức** theo [PROJECT_SPEC §5](PROJECT_SPEC.md#5-scope): **TT** = Tối thiểu,
**MT** = Mục tiêu, **MR** = Mở rộng. Cắt theo thứ tự đã đăng ký khi thiếu ngân sách.
Quy trình cộng tác theo [CONTRIBUTING](../CONTRIBUTING.md#2-nhánh-và-commit): issue,
GitHub Project và quản trị required checks đều không phải điều kiện hoàn thành task.

Dự án không có hạn theo tuần (D-106). Hạn duy nhất là lần nộp cuối kỳ, ghi ở [checklist nộp bài](submission_checklist.md). Thứ tự bắt buộc là thứ tự gate bên dưới; trong cùng một gate, làm việc nào trước cũng được. Ngày ghi trong các ô đã xong là ngày hoàn thành, không phải hạn. Ba nhánh chạy song song: **ReviewGuard** (SV1), **ReviewInsight + quy tắc + gán nhãn** (SV2, cả hai cùng gán), **ứng dụng** (SV2).

## Bảng giai đoạn và phân công

Bảng này gom các việc theo giai đoạn và theo người làm, để dễ theo dõi. Trạng thái và điều kiện xong của từng việc vẫn ghi ở các bảng mốc bên dưới. Thứ tự việc của từng người nằm ở cuối [IMPLEMENTATION_PLAN mục 9.2](IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).

| Giai đoạn | Mốc kiểm tra | Huy (SV1) | Minh (SV2) | Hai người cùng làm |
|---|---|---|---|---|
| 0. Đề cương | — | — | — | T00 |
| 1. Dữ liệu và khung repo | G0 | D01, D03, D04, D06, D07, D13, D14 | D02, D05, D08, D09, D10 | — |
| 1b. Gán nhãn (song song) | Dev trước G2a; test sau G2a | — | A02 | A01, A03, A04, A05, A06 |
| 2. Baseline và web đầu tiên | G1 và báo cáo tiến độ 1 | B01, B02, B03 | B04, B05, B07, B08, B11 | B06 |
| 2b. Quy tắc, ReviewInsight, báo cáo sản phẩm | G2a | — | B09, B10, N13, N14, N15, N19, D11 | B12, N20 |
| 3. Mô hình neural ReviewGuard | G2 | N01, N02, N03, N04, N05, N06, N07, N08, N09, N16, N17, N18 | — | N10, N11, N12 |
| 4. Hiệu chỉnh và Test | G3, G4 | E01, E02, E03, E04, E05 | E07, E09 | E06, E08 |
| 5. Đóng gói và triển khai | Chuẩn bị G5 | R06 | R01, R02, R03, R04, R05, R08, R09, R10 | R07 |
| 6. Báo cáo, nộp và bảo vệ | G5; nộp trước hạn trong checklist nộp bài | — | — | W01, W02, W03, W04 |

Ý nghĩa các mốc kiểm tra ([PROJECT_SPEC §10](PROJECT_SPEC.md#10-milestones-and-gates)). Mốc chưa đạt thì chưa được bắt đầu giai đoạn sau:

- **G0:** dữ liệu đã kiểm hash, fold đã chốt, có EDA trên Train, đã kiểm điều khoản sàn.
- **G1:** có bảng baseline M0–M3 và M1c, có I0 trên UIT-ViSD4SA Dev, có số đo thời gian ba xương sống, trang Kiểm tra một review chạy công khai. Chưa qua G1 thì chưa chạy vòng chọn xương sống.
- **G2a:** chốt quy tắc và ReviewInsight bằng tag `insight-freeze`. Chỉ sau tag này mới gán nhãn tập test VietTrust-Eval và VietTrust-Swap.
- **G2:** chốt thiết kế ReviewGuard bằng tag `design-freeze`. Chỉ sau tag này mới dùng Dev ViSpamReviews, gán nhãn VietTrust-Live và chạm vào các tập Test.
- **G3, G4:** hiệu chỉnh nhiệt độ trên Dev một lần, rồi chấm mọi tập Test đúng một lần.
- **G5:** bundle triển khai trùng bundle đã đánh giá; nộp đủ năm sản phẩm.

## Mốc 0 — Đề cương

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| T00 | Đề cương VietTrust (tiếng Việt + tiếng Anh) trong `docs/proposal/` — **đã xong 18/10/2026** | SV1+SV2 | TT | PDF dưới 10 trang |

## Mốc 1 — Dữ liệu (G0)

Nhóm đã nghiệm thu G0 ngày 21/11/2026 (D-103) theo điều kiện của PROJECT_SPEC §10.

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| D01 | **Đã hoàn thành (SV1 xác nhận).** Cài đúng phiên bản (Python 3.11, pandas 3.0.5, numpy 2.4.6, scikit-learn 1.9.1, scipy 1.17.1; D-32), clone ViSpamReviews vào `data/raw/` theo commit, chạy `scripts/data_facts.py`, so với `reproducibility/DATA_FACTS.json` | SV1 | TT | Trùng khớp hoàn toàn |
| D02 | **Hoàn thành 30/10/2026 qua PR #81.** Khung package, phụ thuộc/lock, ba revision và kiểm tokenizer/encoder đã qua; CI `test` và docs `validate` xanh trên `main` ở commit `a306ee61`. Ngoại lệ nguồn duy nhất `py_vncorenlp==0.1.4` đã duyệt ở D-53; N01/N02 có bằng chứng riêng ở PROJECT_STATUS | SV2 | TT | CI xanh trên `main` |
| D03 | **Hoàn thành kiểm local 30/10/2026 (D-58).** Loader benchmark/raw từ zip hoặc CSV đã giải nén, ánh xạ schema, kiểm hash, giữ dòng và nhãn, nhóm sản phẩm đúng D-23; loader UIT giữ nhãn của span sai offset. Test dữ liệu thật khớp số Train, nhóm và số dòng các tập; không đọc nhãn held-out. Bằng chứng: `reproducibility/week5/README.md` | SV1 | TT | Test khớp DATA_SPEC §5.1, §6 và §13.2 |
| D04 | **Hoàn thành kiểm local 30/10/2026 (D-58).** `scripts/make_folds.py` tái lập bốn mapping vào thư mục tạm hai lần: hash và supports đều khớp bản đóng băng. Có inner split và kiểm nhóm không trùng fold. Giữ nguyên byte của bốn manifest gốc và `reproducibility/folds.md`; không sinh lại vào `data/manifests/` | SV1 | TT | Chạy lại ra cùng hash |
| D05 | **Đã tích hợp 07/11/2026 qua PR #89, `51359d9`; CI merge xanh.** Code `project_light_v2` và cache 23.181 dòng giữ hash D05. Máy Huy đã tái lập cache đúng hash; D-73 xử lý đường dẫn Unicode. [Hồ sơ D05](../reproducibility/d05/README.md) giữ snapshot trước merge | SV2 | TT | Test DATA_SPEC §9.1 và SYSTEM_SPEC §8, Java và cache bắt buộc qua |
| D06 | **Đã tạo và kiểm local 07/11/2026 (D-72).** `data/eda.py`, notebook sạch output và tám hình tổng hợp Train của hai corpus. N-gram lọc Eval/Anchor; ví dụ chỉ là view riêng tư đã che. Bằng chứng ở `reproducibility/week6/eda_summary.json` và `figure_validation.json` | SV1 | TT | Hình lưu trong `docs/figures/` (không có văn bản thô) |
| D07 | **Hoàn thành local 13/11/2026:** cả ba backbone có E(x)=14.284/14.284; đã đo token coverage và truncation. [Bằng chứng](../reproducibility/week7/context_audit.json) | SV1 | MT | Ghi số vào `decisions.md`; nếu < 100% thì thêm M4_E |
| D08 | **Đã xong 23/10/2026 (commit `0a503883`; `decisions.md` mục ROADMAP D08, D09).** Clone UIT-ViSD4SA, kiểm SHA-256 (DATA_SPEC §13.1), chạy `scripts/insight_data_facts.py`, ghi commit hash vào `decisions.md` | SV2 | TT | Khớp `reproducibility/INSIGHT_DATA_FACTS.json` |
| D09 | **Đã xong 23/10/2026: hai hash khớp (kiểm lại 25/10/2026).** Sinh manifest VietTrust-Eval (`--eval-manifest`) và VietTrust-Swap (`--swap-manifest`), riêng tư, kiểm hash | SV2 | TT | Hash khớp DATA_SPEC §14.2 và §14.6 |
| D10 | **Đã xong 23/10/2026: Tiki được phép có điều kiện, Shopee không.** Kiểm tra điều khoản sử dụng và `robots.txt` của sàn trước khi gửi bất kỳ yêu cầu nào (DATA_SPEC §15.2); ghi kết quả, ngày, đường dẫn vào `decisions.md` | SV2 | MT | Có quyết định "được phép" hoặc "bỏ VietTrust-Live" |
| D13 | **Đã xong 23/10/2026 (D-31).** Sinh manifest VietTrust-Anchor (`--anchor-manifest`): 167 dòng Train cùng danh mục, ngoài 40 sản phẩm VietTrust-Eval, phân tầng theo nhãn gốc (DATA_SPEC §16); riêng tư, kiểm hash | SV1 | MT | Hash khớp DATA_SPEC §16.2 |
| D14 | **Đã chạy 24–25/10/2026 theo yêu cầu của nhóm (D-40 đến D-44).** VietTrust-Extra v1: kho phát triển **không nhãn** từ Tiki (151 sản phẩm / 3.792 review), Thế Giới Di Động (394 / 5.768), Hoàng Hà Mobile (428 / 11.166) bằng `scripts/extra_pool.py` (mã thu thập đã lưu trữ); Shopee, Lazada, FPT Shop, CellphoneS không thu (lý do trong D-40, D-41); audit chồng lấn; từ D-45 chạy theo config, không cần commit hay ghi quyết định trước; lô 100 ứng viên gán nhãn mỗi nguồn (nhãn trống). Không bao giờ là Dev/Test/holdout; dùng huấn luyện chờ D-39 | SV1 | MR | Facts `reproducibility/*_EXTRA_V1_FACTS.json`; dataset card B4–B6 |

## Mốc 1b — Gán nhãn (dev trước G2a; test sau G2a)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| A01 | **Đã hoàn thành (Issue #1).** Đọc và thống nhất [hướng dẫn gán nhãn](annotation/HUONG_DAN_GAN_NHAN.md) (thống nhất ở bản 3.2.1: khía cạnh, khớp sản phẩm, nhãn spam cho VietTrust-Live; bản hiện hành 3.3.0 thêm mục 11 về VietTrust-Anchor, D-31 — cả hai đọc lại mục 11 trước A06); sửa nếu cần thì tăng phiên bản | SV1+SV2 | TT | Cả hai đồng ý trước khi gán nhãn |
| A02 | **Hoàn thành kiểm local (30/10/2026).** Minh đã gán năm câu tự viết trên UI rồi nhập lại thành công; emoji/NFD/hai cặp/câu rỗng và 42 test local đều qua. D-55 khai báo đơn vị offset tường minh; kiểm CI hiện hành ở PR `feature/local-annotation-workflow` trước khi merge bản sửa. Bộ lọc và gate test/Live đã kiểm. Xem [hướng dẫn chạy](annotation/CONG_CU_GAN_NHAN.md) và `reproducibility/week4/annotation_smoke.json`. Chưa gán nhãn corpus thật | SV2 | TT | Xuất JSON nhãn + span, không có văn bản trong Git; test bộ lọc |
| A03 | **Hoàn tất 07/11/2026; Huy xác nhận đã thảo luận khác biệt.** Hai bộ nhãn đủ 50 câu đúng mẫu. [Agreement](../reproducibility/agreement.md): SV1 0,883721; SV2 0,827815 với nhãn UIT, đều đạt 0,7; không cần vòng hai | SV1+SV2 | TT | Pair F1 với nhãn gốc ≥ 0,7 (hoặc đã làm lại một vòng); số này là mốc tham chiếu của người cho RQ4 |
| A04 | **Hoàn tất 14/11/2026 (D-95): Huy xác nhận hai người thống nhất bộ SV1; đã kiểm và lưu riêng 84/168/10 bản ghi adjudicated. Agreement trước thống nhất giữ nguyên, κ match = 0,555351.** Tập **dev**: lượt khía cạnh 84 review + loại 10 sản phẩm; lượt khớp sản phẩm 168 mục (trộn); tính κ, thống nhất. Bắt đầu Week 6, hoàn tất Week 7 | SV1+SV2 | TT | `reproducibility/agreement.md` có κ dev; nhãn thống nhất lưu riêng tư |
| A05 | **Đã khóa 936 mục tại máy local (D-120).** Nhóm đã duyệt đề xuất cho 476 mục khác nhau. [Biên nhận](../reproducibility/agreement.md#khóa-nhãn-a05a06) | SV1+SV2 | TT (khớp sản phẩm: MT) | κ test trong `agreement.md`; nhãn cuối lưu riêng tư |
| A06 | **Đã khóa 382 mục tại máy local (D-120).** Nhóm đã duyệt đề xuất cho 94 mục khác nhau. [Biên nhận](../reproducibility/agreement.md#khóa-nhãn-a05a06) | SV1+SV2 | MT | κ riêng cho Live và Anchor trong `agreement.md`; nhãn cuối lưu riêng tư |

## Mốc 2 — Baseline và web đầu tiên (G1; báo cáo tiến độ 1)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| B01 | **Đã triển khai và kiểm local Week 6 (D-72).** Có metric, calibration, bootstrap, Holm, Wilson và evidence hit; test công thức, biên và tái lập dùng dữ liệu giả. Không dùng Dev thật để fit nhiệt độ trong lượt này | SV1 | TT | Test ML xanh |
| B02 | **Đã chạy local 07/11/2026.** M0–M3 có pooled OOF và từng fold trên hai manifest năm fold; M2w tốt nhất với `C=0.5`. [Kết quả](../reproducibility/metrics/classical_cv.json); M1 `C=2` đã fit toàn Train cho tích hợp G1 | SV1 | TT | Bảng pooled-OOF + per-fold |
| B03 | **Đã chạy local 07/11/2026.** M2w và M1c có OOF trên `cv3_row` và `gcv3_product`; M1c dùng `C=2` của M1. Dự đoán giữ riêng tư, bảng tổng hợp ở hồ sơ B02 | SV1 | TT | Có dự đoán OOF để so cặp với M4/M5 |
| B04 | **Đã merge PR #94 trong checkout `92c13fe`.** C_none mặc định; smoke Java/uvicorn thật qua. D-91 giải quyết ánh xạ ID. [Hồ sơ B04](../reproducibility/b04/README.md) giữ snapshot kiểm, giao diện B05 và giới hạn shutdown; CI của Goal 4 vẫn riêng | SV2 | TT | Test API xanh |
| B05 | **Minh xác nhận QA local và cho tiếp tục B11 ngày 14/11.** Hai trang, bốn xác suất, các trạng thái, cảnh báo M1 và test DOM; xác nhận thủ công không thay kiểm browser tự động. [Hồ sơ thử](../reproducibility/release.md) giữ giới hạn | SV2 | TT | Chạy local, dùng được trên điện thoại |
| B11 | **Đã deploy Azure, smoke HTTP/model thật qua.** Build Linux, 2 CPU/4 GiB, non-root, readiness/web/API và offline warm-up qua; bản sao bundle hỏng bị chặn. Azure Malaysia West có URL công khai, registry riêng tư, managed identity, spending limit On và cảnh báo 10 USD/tháng. Startup từ 0 replica đo 4,462811 giây; xem bằng chứng và giới hạn theo [runbook](WEB_DEPLOYMENT_VI.md) | SV2 | TT | URL công khai chạy trước báo cáo tiến độ 1 |
| B07 | **Đã merge qua PR #90 ngày 09/11/2026, D-70.** IB/I0, khai thác Train và review ledger đầy đủ; lexicon_v3 có hash; I0 Dev micro-F1 0,601036. [Bằng chứng](../reproducibility/insight/README.md) | SV2 | TT | Code/test, lexicon đã rà và điểm IB/I0 Dev đã có |
| B08 | **Đã merge qua PR #90 ngày 09/11/2026.** TF-IDF + 30 LR; C=2, τ=0,3; Dev micro-F1 0,711554. [Bảng kết quả](../reproducibility/metrics/insight_dev.json) | SV2 | TT | Bảng pair/aspect F1, chín cấu hình, Train-only và convergence đã kiểm |
| B06 | **Đã nộp 15/11/2026 (D-105).** Báo cáo tiến độ 1 của môn học là Data report: `02-data-report.pdf` (`docs/reports/data_report/VietTrust_Data_Report.pdf`) trên Moodle | SV1+SV2 | TT | Đã nộp |

## Mốc 2b — Quy tắc, ReviewInsight và báo cáo sản phẩm (G2a; D-104 giữ đủ phạm vi)

[Hồ sơ G2a ngày 08/12](../reproducibility/g2a/README.md) ghi bằng chứng của các đầu việc G2a (đã merge qua PR #155 vào `main` tại `db9b433` với CI xanh). [Hồ sơ freeze](../reproducibility/freeze.md)
ghi bảng đối chiếu SHA-256 đầy đủ cho gate G2a đã chốt ngày 09/12/2026 qua tag `insight-freeze` (mở khóa A05).

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| B09 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`, CI xanh).** `src/reviewtrust/aggregation/`: `routing_v1`, `relevance_v1` (MatchGate), `aggregate_v1`, cảnh báo báo cáo; 19 fixture G1–G14, A1–A5 và bất biến (SYSTEM_SPEC §4) xanh | SV2 | TT (MatchGate: MT) | Test xanh |
| B10 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`, CI xanh).** `/api/v1/product/analyze` với M1 + I0 và trang **Phân tích sản phẩm** bản đầu (sản phẩm mẫu do nhóm tự viết; 14 test web và smoke Chrome/API đạt) | SV2 | TT | Demo local: sản phẩm mẫu → báo cáo có điểm mạnh/yếu, bằng chứng |
| N13 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`).** I2 đủ 11 lượt trên UIT-ViSD4SA; chọn PhoBERT-base, `lr=5e-5`, `τ=0,5` (Dev pair micro-F1 `0,8337` seed 42; `0,8243` / `0,8313` seed 13/2026); trọng số lưu riêng tư kèm SHA-256. [Bảng Dev](../reproducibility/metrics/insight_i2_uit_dev_20261208.json) | SV2 | MT | Bảng Dev; trọng số lưu riêng tư |
| N14 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`, D-113).** Mệnh đề bằng chứng (ML_SPEC §16.4) cho IB, I0–I2, evidence hit trên UIT Dev theo số mệnh đề. [Bảng hit rate](../reproducibility/metrics/insight_evidence_dev_d113_20261208.json) | SV2 | TT | Bảng hit rate |
| N15 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`, D-113).** Chọn **I2** trên VietTrust-Eval dev (`+0,1142` pair micro-F1 trên I1, 95% CI `[0,0660; 0,1573]`); benchmark CPU Linux 2 vCPU / 4 GiB đạt p95 `13,60 giây` và peak RSS `2,73 GiB`. [Quyết định](../reproducibility/metrics/insight_runtime_decision_20261208.json) · [CPU](../reproducibility/metrics/insight_runtime_cpu_d113_20261208.json) | SV2 | TT | Ghi vào `decisions.md` |
| N19 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`, D-114).** Danh sách loại `configs/relevance/product_types_v1.yaml` (32 thuật ngữ Train ngoài 30 sản phẩm test) và `matchgate_v1.yaml` ở chế độ `display_only` (loại nhầm 3/54 = `5,56%`; swap recall 5/13 = `38,46%`); checker đạt với hai ngoại lệ [D-114](../reproducibility/decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19). [Bảng Dev](../reproducibility/metrics/matchgate_dev_d113_20261208.json) | SV2 | MT | Đã ghi hash, `display_only` và ngoại lệ hai thuật ngữ trong [D-114](../reproducibility/decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19) |
| D11 | **Đã xong 23/10/2026: 16 sản phẩm Tiki, 178 review (DATA_SPEC §15.6); bổ sung 24/10/2026: v2 rỗng theo luật, v3 4 sản phẩm, 37 review (DATA_SPEC §15.7, D-33, D-34).** Nếu được phép: script thu thập VietTrust-Live (20 sản phẩm × tối đa 15 review mới nhất), bỏ dữ liệu cá nhân ngay khi nhận, che số điện thoại/email/link, ghi `reproducibility/LIVE_FACTS.json` (chỉ số đếm và hash) | SV2 | MT | Tệp riêng tư + hash; không có văn bản trong Git |
| B12 | **Hoàn thành 08/12/2026 (PR #155, `db9b433`, CI xanh).** `src/reviewtrust/evaluation/endtoend.py`: chính sách P0, P_rand, P1, P*, P1+R, P1+R* và biến thể gold, tham chiếu `C*`, `C*_rel` (sản phẩm và dịch vụ gồm `SPAM-2` theo ML_SPEC §17.3–§17.4), metric nhận định và MatchGate; test hồi quy xanh | SV1+SV2 | TT (MatchGate: MT) | Test xanh; có trong danh sách chốt G2a |
| N20 | **Hoàn thành 09/12/2026 (PR #157, `9464533`, annotated tag `insight-freeze` `8391b836`, đóng `#113–#120`).** Đã đối chiếu đầy đủ 25 SHA-256 trên nền mã `main` (`133a5d4`), hoàn thiện [hồ sơ freeze](../reproducibility/freeze.md) và đẩy tag `insight-freeze` mở khóa A05 | SV1+SV2 | TT | Tag `insight-freeze` trên Git |

## Mốc 3 — Mô hình neural ReviewGuard (G2)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| N01 | **Đạt điều kiện smoke GPU ngày 07/11/2026 theo notebook Huy xuất.** M4/PhoBERT chạy xong cv3_row fold 0, seed 42 trên CUDA/Tesla T4. Code, test CPU và phạm vi kiểm ở [hồ sơ Week 6](../reproducibility/week6/README.md#n01--bằng-chứng-kaggle-do-huy-xuất). G1 và B\* ghi nhận sau, ở D-101 | SV1 | TT | Chạy thử 1 fold thành công |
| N02 | **Hoàn tất theo notebook Huy xuất ngày 07/11/2026 và D-75.** Đủ năm epoch timing CUDA/Tesla T4; dự toán 39,809 giờ so với khoảng 48,533 giờ còn lại do Huy báo. Giữ Target 97 fit, chưa cắt thí nghiệm. [Bằng chứng lịch sử](../reproducibility/week6/README.md#n02--timing-cuda-và-ngân-sách-d-75). D-86 đã đo thêm đủ năm job trên laptop; [dự toán N03 local](LOCAL_GPU_VI.md#5-n02-trên-corpus-và-dự-toán-n03--d-86) có. Ngày 21/11, Huy xác nhận giờ máy và N03 chạy xong (D-101) | SV1 | TT | Ghi vào `decisions.md`, quyết định có cắt thí nghiệm không |
| N03 | **Hoàn tất 21/11/2026 (D-101).** 39 fit local trên RTX 3070; B\* = PhoBERT-base, rate 2e-5, `SD_L0` = 0,011028. [Số tổng hợp](../reproducibility/metrics/backbone_screen.json). Vòng chọn xương sống: M4-P, M4-V, M4-B × 3 learning rate × `cv3_row` (seed 42) → chọn `B*` (ML_SPEC §7.3 bước 2); rồi M4 trên `B*` seed 13 và 2026 với L0 | SV1 | TT | Bảng ba xương sống; `B*` và learning rate ghi vào `decisions.md`; có `SD_L0` |
| N04 | **Hoàn tất 21/11/2026 (D-103): giữ L0.** L1 0,7402 và L2 0,7374 thấp hơn L0 0,7484. [Số tổng hợp](../reproducibility/metrics/loss_study.json). M4: loss L1, L2 (seed 42), quy tắc thay L0 của ML_SPEC §7.3 | SV1 | MT | Ghi loss được chọn và lý do |
| N05 | **Hoàn tất 05/12/2026.** Macro-F1 OOF gộp `gcv3_product` 0,7353 ± 0,0191 so với `cv3_row` 0,7381 ± 0,0110. [Số tổng hợp](../reproducibility/metrics/m4_group_cv.json). M4 trên `gcv3_product` 3 seed | SV1 | TT | Bảng mean ± SD hai chế độ |
| N06 | **Hoàn tất 05/12/2026.** E(x) = 14.284/14.284; 1.637 mô tả, 3.402 cửa sổ. [Số tổng hợp](../reproducibility/metrics/description_cache.json). Cache cửa sổ mô tả bằng `B*` đóng băng cho các mô tả của Train (mô tả của Dev/Test được mã hóa ở E02/E03) | SV1 | TT | File cache + hash, test chọn cửa sổ `[0,3,5]` |
| N07 | **Hoàn tất 05/12/2026.** Chọn 2e-5; macro-F1 OOF gộp `cv3_row` 0,7419 ± 0,0035, `gcv3_product` 0,7259 ± 0,0048. [Số tổng hợp](../reproducibility/metrics/rq1_cv.json). M5 trên `B*`: 3 learning rate trên `cv3_row` (seed 42), seed 13, 2026; `gcv3_product` 3 seed | SV1 | TT | Bảng hai chế độ |
| N08 | **Hoàn tất 05/12/2026.** M5 − M5 xáo trên `cv3_row` +0,0092 [0,0009; 0,0170]; M5 − M4 trên `gcv3_product` +0,0030 [−0,0108; 0,0171]. [Số tổng hợp](../reproducibility/metrics/rq1_cv.json). M5 với mô tả bị xáo, seed 13 và 2026 (tính lại tín hiệu chép); bootstrap theo cặp M5 − M4 và M5 − M5 xáo (ML_SPEC §7.6, §12.1) | SV1 | TT | Bảng đối chứng có khoảng tin cậy |
| N10 | **Hoàn thành 09/12/2026 ([D-116](../reproducibility/decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5)).** Không promote M5 (trượt cả hai tiêu chí CV ML_SPEC §7.4); chọn **M4 + I2** runtime (p95 CPU `13,60 giây <= 20 giây`, peak RSS 4 encoder `2,73 GiB <= 3,6 GiB`); giữ M5 trong Test registry cho RQ1 | SV1+SV2 | TT | Ghi vào `decisions.md` |
| N17 | **Hoàn tất 05/12/2026.** 386 dòng VietTrust-Eval và 167 dòng VietTrust-Anchor, M4 và M5. [Số đếm và hash](../reproducibility/metrics/eval_oof.json). Lưu dự đoán OOF `gcv3_product` của công thức ReviewGuard runtime cho các review VietTrust-Eval và VietTrust-Anchor (ML_SPEC §17.2) | SV1 | TT | File riêng tư + hash |
| N18 | **Hoàn thành 07/12/2026 (PR #153, `08df315`, CI xanh, đóng `#122`).** Huy xác nhận 200 đáp án Train, 50 mục mỗi phép. Cả bốn phép đạt. Từ điển teencode và seed đã đóng băng cùng cấu hình (ML_SPEC §11, D-111). [Bằng chứng](../reproducibility/metrics/robustness_spot_check.json) | SV1 | MT | Bảng kiểm đã tổng hợp. Cấu hình `frozen` |
| N09 | **Hoàn thành 08/12/2026 (PR #156, `133a5d4`, 4/4 CI xanh, đóng `#126`; D-115).** R1: công thức tác giả, 3 seed (`42`, `13`, `2026`), Dev macro-F1 `0,6461 ± 0,0172` (`best_epoch = 1`); 3 checkpoint `best.safetensors` lưu riêng tư kèm SHA-256 cho E03. [Số tổng hợp](../reproducibility/metrics/r1_dev.json) | SV1 | MR | Cấu hình và log sẵn sàng cho Test |
| N16 | **Hoàn thành 08/12/2026 (PR #156, `133a5d4`, 4/4 CI xanh, đóng `#127`; D-115).** Probe độ nhạy ngữ cảnh M5 (`60/10.507 = 0,571%` đổi `decision_state`, `Δp_S3 = +0,000055`, `Δq = −0,000621`); 3 đối chứng M5 trên `cv3_row` seed 42 (`category_only` `0,7358`, `description_only` `0,7375`, `no_copy_signal` `0,7341` so với `M5_full` `0,7392`). [Bảng chẩn đoán](../reproducibility/metrics/context_probe.json) | SV1 | MR | Bảng chẩn đoán |
| N11 | **Hoàn thành 09/12/2026 (tag `design-freeze`).** Đã ghi đầy đủ danh mục ReviewGuard của ML_SPEC §9, `final_epochs` (`M4=2`, `M5=2`, `M4-V=2`, `M4-B=4`), Test registry và bảng SHA-256 đối chiếu trên nền `eed9cf3` vào [hồ sơ freeze](../reproducibility/freeze.md); mở khóa A06, E01 và E02 | SV1+SV2 | TT | Tag `design-freeze` trên Git |
| N12 | **Hoàn thành xác nhận 09/12/2026 ([D-117](../reproducibility/decisions.md#d-117--chốt-n12-theo-đề-docscourseml-modelpdf-và-hạn-nộp-moodle-12122026-2330)).** Không có báo cáo tiến độ 2 riêng trước G2; đề Moodle `Model report` (`docs/course/ml-model.pdf` → `02-model-report.pdf`, hạn **12/12/2026 23:30**) yêu cầu kết quả Test nên thực hiện sau G4 cùng W01/W04 | SV1+SV2 | TT | Đã nộp, hoặc đã ghi rõ không cần nộp riêng |

## Mốc 4 — Hiệu chỉnh và Test (G3–G4)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| E01 | **Hoàn thành 09/12/2026 (D-118, `#129`).** Huấn luyện lại toàn Train (`14.284` dòng, `code_dirty: false`, `0,64 giờ` fit): `7` mô hình cổ điển (không `pickle`, `parity = 0,0`), `8` mô hình neural (`M4/M5 × 3` ep=2, `M4-V s42` ep=2, `M4-B s42` ep=4), xác minh `3` checkpoint `R1` N09. Trọng số riêng tư lưu trong `artifacts/e01/`. [Bảng tổng hợp](../reproducibility/e01_e02/README.md) · [e01_refit.json](../reproducibility/metrics/e01_refit.json) | SV1 | TT | Trọng số lưu riêng tư |
| E02 | **Hoàn thành 09/12/2026 (D-118, `#130`).** Tiền tách từ không nhãn `23.855` dòng vào `data/interim/segmented_heldout_v2.parquet` ([heldout_presegment.json](../reproducibility/metrics/heldout_presegment.json)); chạy Dev (`1.589` dòng) đúng một lần ở `fp32` (tắt autocast/TF32): **`M4` s42** `T = 1,212031` (`applied = true`, NLL `0,280986 → 0,270818`), **`M5` s42** `T = 1,342032` (`applied = true`, NLL `0,335243 → 0,306936`). [Bảng tổng hợp](../reproducibility/e01_e02/README.md) · [calibration.json](../reproducibility/metrics/calibration.json) | SV1 | MT | `calibration.json` |
| E03 | **Hoàn thành 09/12/2026 (`70ff9b5`, `fp32`).** Toàn bộ registry ReviewGuard trên ViSpamReviews Test (`M4` s42 macro-F1 `0,7718`, `ECE15_top 0,0356 → 0,0112`), 11 dòng `P_raw`, 28 dòng sản phẩm mới và phân rã RQ3c Live/Anchor (`Live v1 0,3763`, `c − b = −0,1976`, `d − c = −0,1906`). [e03_guard_test.json](../reproducibility/metrics/e03_guard_test.json) · [Hồ sơ G4](../reproducibility/freeze.md#g4--sự-kiện-test-duy-nhất-09122026) | SV1 | TT (Live: MT) | Tệp dự đoán + SHA-256; chạy một lần |
| E07 | **Hoàn thành 09/12/2026 (`70ff9b5`, `fp32`).** IB, I0, I1 và I2 (3 seed) trên UIT-ViSD4SA Test (`I2` s42 `0,8411` `[0,8326; 0,8489]`) và VietTrust-Eval test (`I2` s42 gold `NO-SPAM` `0,6578` `[0,6227; 0,6935]`), kèm evidence hit và khoảng bootstrap. [e07_insight_test.json](../reproducibility/metrics/e07_insight_test.json) | SV2 | TT | Bảng pair/aspect F1, evidence hit, khoảng tin cậy |
| E04 | **Hoàn thành 09/12/2026 (`70ff9b5`).** Paired product-cluster bootstrap (`n = 2.000`, `seed = 2026`, `1.484` cụm): **C1 (`M4 − M2w`)** `+0,0515` `[+0,0222; +0,0803]`, `p_holm = 0,0020` (có ý nghĩa); **C2 (`M5 − M4`)** `−0,0160` `[−0,0351; −0,0000]`, `p_holm = 0,0500` (không có ý nghĩa); 3 seed `M4 0,7707 ± 0,0036`, `M5 0,7568 ± 0,0125`, `R1 0,6835 ± 0,0055`; khoảng Wilson recall từng lớp. [e04_guard_stats.json](../reproducibility/metrics/e04_guard_stats.json) | SV1 | TT | Bảng kết quả cuối |
| E08 | **Hoàn thành 09/12/2026 (`70ff9b5`).** Chính sách P0, P_rand (20 seed), P1, P*, P1+R, P1+R* và biến thể gold trên 30 sản phẩm test (cả `C*` và `C*_rel`): `P1 − P0` giảm `contamination −0,0915` `[−0,1502; −0,0484]`, `P1 − P_rand` giảm `contamination −0,0587` `[−0,1078; −0,0186]` và tăng `F1 +0,0643` `[+0,0293; +0,1121]`. [e08_endtoend_test.json](../reproducibility/metrics/e08_endtoend_test.json) | SV1+SV2 | TT | Bảng ML_SPEC §17.4 + ví dụ đã che PII |
| E09 | **Hoàn thành 09/12/2026 (`70ff9b5`, stress test, `display_only`).** Tự nhiên loại nhầm `1,21%` (`1` mục gold `MATCH` trên laptop do `bàn phím` theo D-114); swap recall `25,84%`, precision `85,19%`; chèn phản thực `P1+R − P1` giảm `wrong_product_evidence_share −0,0704` `[−0,1074; −0,0347]` và tăng `precision +0,0661` `[+0,0226; +0,1112]`. [e09_matchgate_test.json](../reproducibility/metrics/e09_matchgate_test.json) | SV2 | MT | Bảng ML_SPEC §17.7, ghi rõ là stress test |
| E05 | **Hoàn thành 09/12/2026 (`70ff9b5`).** Chạy 4 phép biến đổi đóng băng N18 trên Test cho `M2`, `M4`, `M5`, `M4-V`, `M4-B`: bỏ dấu giảm mạnh nhất (`M4 −0,3231`, `M4-V −0,2211`); teencode, khoảng trắng và lặp ký tự giảm nhỏ (`M4 −0,0098 / −0,0124 / −0,0017`). [e03_guard_test.json](../reproducibility/metrics/e03_guard_test.json) | SV1 | MT | Bảng robustness |
| E06 | **Hoàn thành 09/12/2026 (đọc từ dự đoán đã niêm phong, không chạy lại mô hình).** Phân tích lỗi theo cặp nhầm lẫn (`M4`/`M5`/`M2w`), 5 chiều lát cắt (nền tảng, danh mục, độ dài, số sao, tỉ lệ chép), Live/Anchor `RQ3c`, dịch chuyển miền ReviewInsight `I2`, `12` nhận định không được hỗ trợ và `9` bằng chứng nhiễm spam của `P1`, MatchGate `E09`, kèm đủ 10 ví dụ đã che và diễn đạt lại cho từng nhóm lỗi chính. [e06_error_analysis.json](../reproducibility/metrics/e06_error_analysis.json) · [Báo cáo E06](reports/E06_ERROR_ANALYSIS_VI.md) | SV1+SV2 | TT | Mục phân tích lỗi trong báo cáo |

## Mốc 5 — Đóng gói và triển khai (chuẩn bị G5; G5 qua sau khi đã diễn tập demo)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| R01 | **Hoàn thành (đã merge PR #166, `7b7e987`).** `scripts/build_bundle.py` và `scripts/smoke_test.py`: bundle `M4 + I2` phát hành `bundle_id = a94fecde69ca` (build lặp khớp byte; build lại từ commit sạch có tag trước R03), parity CPU `2,41e-8 <= 1e-4` so với G4. [Hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r01-và-r08) | SV2 | TT | `bundle_id` ổn định |
| R08 | **Hoàn thành (đã merge PR #166, `7b7e987`).** Dashboard sản phẩm với bundle `M4 + I2` thật, dropdown 12 danh mục, footer `bundle_id`, bộ lọc, kiểm phản hồi fail-closed; Playwright offline trên bundle thật và 3 ca `test_product_browser.py` đều xanh. [Hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r01-và-r08) | SV2 | TT | Playwright: sản phẩm mẫu → báo cáo, bằng chứng, `NO_CLAIMS` |
| R09 | **Xong 10/12/2026: đã merge qua [PR #168](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/168) (`15b8bfd`, đóng `#141`).** `/api/v1/product/import` (Tiki-only theo D10, mặc định tắt `VIETTRUST_ENABLE_PRODUCT_IMPORT=0` → 404, strict allow-list, lấy ID-only, ẩn PII, không lưu dữ liệu) và giao diện nhập link trên `/`; kiểm lại `tiki.vn/robots.txt` 10/12/2026 và chạy thử 1 sản phẩm Tiki thật (`23` review, `4.429 ms`, chỉ ghi số tổng hợp). [Hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r02-r09-và-r10) | SV2 | MT | Test API với phản hồi giả lập; demo nhập một sản phẩm thật |
| R02 | **Xong 10/12/2026: đã merge qua [PR #168](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/168) (`15b8bfd`, đóng `#140`).** `/api/v1/explain` (`word_mask_occlusion_v1`, 4 req/phút, deadline 30 giây giữ nguyên dự đoán khi timeout), giao diện giải thích trên `/review.html` và trang `/model.html` đọc trực tiếp `/api/v1/model` (kèm ma trận nhầm lẫn 4×4 và số liệu G4). [Hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r02-r09-và-r10) | SV2 | MT | Test API + E2E xanh |
| R10 | **Xong 10/12/2026: đã merge qua [PR #168](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/168) (`15b8bfd`, đóng `#142`).** `/api/v1/batch` (đồng bộ `multipart/form-data`, ≤ 1 MiB, ≤ 200 dòng, 2 req/5 phút, deadline 120 giây, JSON và CSV chống công thức Excel, không trả lại văn bản review) cùng trang `/batch.html` và kiểm Playwright. [Hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r02-r09-và-r10) | SV2 | MR | Test API xanh |
| R03 | **Xong 18/12/2026 (`release-3`, `ebc7b59`, thay `release-2` và giữ `release-2` làm rollback).** Image `linux/amd64` từ bundle `M4 + I2` + `vncorenlp-serving-v1` (`bundle_id = 0f54d7e49fa0`, OCI index `sha256:be8c04c5...`, `230/230` `/app` allowlist, UID `10001`, `--verify-only` & `pip check` PASS, warm-up `--network none` `16,31 s`). [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json) | SV2 | TT | `docker run` local, `/readyz` = 200 |
| R04 | **Xong 18/12/2026 (`release-3`).** Deploy Azure Container Apps `viettrust-demo` (`malaysiawest`, `2 vCPU`, `4 GiB`, `min 0 / max 2`, `spendingLimit = On`, `allowInsecure = false`, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, digest `sha256:be8c04c5...`, `bundle_id = 0f54d7e49fa0`) trên [URL công khai](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io). Cold start từ 0 replica `26,46 s <= 120 s`, Playwright Edge xanh đủ 6 trang Web App v2 (`0` lỗi trang), giữ `release-2` (`sha256:71b74121...`) làm rollback. [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json) | SV2 | TT | URL công khai chạy |
| R05 | **Xong 18/12/2026 (`release-3`).** Load test 5 phút sạch tách smoke, 2 người dùng trên Azure (`--expected-bundle 0f54d7e49fa0`): `analyze` `p95 = 0,9816 s`, `explain` `p95 = 1,8580 s`, `product_50` `p95 = 10,3853 s`, `batch_200` `2/2 HTTP 200, max = 2,9468 s`, cold start `26,46 s`, peak memory `1,2862 GiB` (`VmHWM 2,1321 GiB`), `0` lỗi mạng/`5xx` — đạt toàn bộ `SYSTEM_SPEC §7`. [Hồ sơ `release-3`](../reproducibility/release.md#phát-hành-g5--release-3-18122026) · [release3_r05_load_test.json](../reproducibility/release/release3_r05_load_test.json) | SV2 | TT | `reproducibility/release.md` |
| R06 | **Xong 17/12/2026 (`release-2`, `#146`) và xác minh lại 18–20/12/2026 (`release-3`, D-132).** Quét luồng `14` lớp (`47.147` tệp) và metadata trên `release-3` (`sha256:be8c04c5...`) cho `0` credential, `0` `testing_utils`, `0` `ensurepip`/`wheel`, `230/230` `/app` allowlist; `Dockerfile` và lockfile không đổi so với `release-2` (kế thừa phê duyệt 8 nhóm rủi ro); Huy xác minh độc lập URL công khai 6/6 trang Web App v2 ngày 20/12/2026; giữ `release-2` (`sha256:71b74121...`) làm rollback (`release-1` tiếp tục loại khỏi rollback). [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json) | SV1 | TT | Không phát hiện. [Trạng thái và bằng chứng](submission_checklist.md#24-g5--đóng-gói-triển-khai-báo-cáo-và-nộp) |
| R07 | Quay video demo dự phòng | SV1+SV2 | TT | Video theo kịch bản DELIVERABLES §6 |

## Mốc 6 — Báo cáo, nộp và bảo vệ (G5)

| Mã | Việc | Ai | Mức | Xong khi |
|---|---|---|---|---|
| W01 | **Xong 10/12/2026 ([D-123](../reproducibility/decisions.md#d-123--chỉ-nộp-báo-cáo-tiếng-anh-cho-w01)).** Nhóm không viết báo cáo tiếng Việt. Báo cáo tiếng Anh [`02-model-report.pdf`](reports/model_report/README.md) đáp ứng W01, có phụ lục khai báo công cụ AI; Huy và Minh đã duyệt (PR #171–#173). Ngày 18/12/2026, Huy xác nhận đã nộp `Model report` trên Moodle (chưa ghi ngày giờ/biên nhận trong repo); phần nộp còn lại thuộc W04 | SV1+SV2 | TT | PDF, mọi số có nguồn |
| W02 | **Đã merge `main` (PR #182, đính chính D-131 tại PR #184, đồng bộ `release-3` tại D-132) và hoàn thành engineering verification.** Bản Web Presentation và đủ 5 tệp bàn giao tĩnh/tương tác (`VietTrust-Submission-Static.{pdf,pptx}`, `VietTrust-Defense-Appendix-A-P.pdf`, `VietTrust-Submission-Complete.pdf`, `VietTrust-Presentation-Offline.html`) đã xuất lại sạch tại `presentation/deliverables/`; chờ nộp lên Moodle trong W04 ([presentation/README.md](../presentation/README.md)) | SV1+SV2 | TT | PDF + PPTX đã nghiệm thu |
| W03 | Tập demo, tập trả lời câu hỏi phản biện (DELIVERABLES §9) — **đang mở** | SV1+SV2 | TT | Tập ít nhất 2 lần |
| W04 | **Đang mở.** Đóng gói nộp: `Model report` (Huy xác nhận đã nộp Moodle, chưa lưu biên nhận), mã nguồn ZIP (tạo lại từ commit cuối sau D-131/`release-3`), mô hình (`release-3` `0f54d7e49fa0`, kênh riêng), slide, URL công khai (`release-3` hiện hành) | SV1+SV2 | TT | [Checklist nộp bài](submission_checklist.md) tick hết; đã nộp trước hạn |
