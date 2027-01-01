# Checklist nộp bài VietTrust

**Cập nhật nộp bài ngày 18/12/2026:** Huy xác nhận (`USER CONFIRMED`) đã nộp `Model report` (`02-model-report.pdf`, [ml-model.pdf](course/ml-model.pdf), hạn gia hạn **19/12/2026 lúc 23:30 giờ Việt Nam**) lên Moodle; ngày giờ nộp, tên tệp trên Moodle, biên nhận và kết quả đánh giá chưa được ghi nhận trong repo. Việc nộp `Model report` **không** đồng nghĩa toàn bộ lần nộp cuối kỳ (`W04`) đã hoàn tất: các sản phẩm cuối kỳ còn lại (ZIP mã nguồn, mô hình đã huấn luyện qua kênh riêng tư, slide bảo vệ, URL công khai) và các mục `R07`, `W03` vẫn đang mở theo hạn chính thức trên Moodle (mốc `12/12/2026 23:30` theo D-106, D-117 là lịch trước đó). Dự án không còn hạn theo tuần.

## Cách dùng

- **Thứ tự bắt buộc duy nhất là thứ tự gate** của [PROJECT_SPEC §10](PROJECT_SPEC.md#10-milestones-and-gates):
  G2a → G2 → G3 → G4 → G5. Chưa qua gate trước thì chưa làm việc nằm sau gate đó.
  Trong cùng một gate, làm theo thứ tự nào cũng được.
- **Tick một ô** khi việc đó đủ điều kiện "Xong khi" trong [ROADMAP](ROADMAP.md) và
  [PROJECT_STATUS](PROJECT_STATUS.md) đã ghi bằng chứng. Không tick dựa trên kiểm local
  của người khác hoặc lời hứa sẽ xong.
- File này chỉ gom những việc cần cho lần nộp. Phạm vi việc, người làm và điều kiện xong
  vẫn theo ROADMAP; quy tắc vẫn theo đặc tả; cách làm theo [IMPLEMENTATION_PLAN](IMPLEMENTATION_PLAN.md).
- Mức theo [PROJECT_SPEC §5](PROJECT_SPEC.md#5-scope): **TT** = Tối thiểu (phải có),
  **MT** = Mục tiêu, **MR** = Mở rộng.
- Trên GitHub, mỗi việc chưa xong có một issue, và issue ghim
  [#112](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/issues/112) liệt kê chúng
  theo gate. File này vẫn là nguồn chính.

**Đã xong trước ngày 05/12/2026** (bằng chứng ở PROJECT_STATUS): đề cương, Data report
(báo cáo tiến độ 1), G0, G1, A01–A04, N01–N04, web và API bản đầu trên Azure (B04, B05, B11).

## 1. Năm sản phẩm phải nộp

Theo [đề môn học](course/course_requirements.pdf) và [DELIVERABLES §1](DELIVERABLES.md#1-năm-sản-phẩm-bắt-buộc).

- [ ] **Báo cáo (`02-model-report.pdf`, tiếng Anh).** Nhóm duyệt báo cáo W01 theo [đề ml-model.pdf](course/ml-model.pdf) ngày 10/12 ([D-123](../reproducibility/decisions.md#d-123--chỉ-nộp-báo-cáo-tiếng-anh-cho-w01)). **Huy xác nhận (`USER CONFIRMED`, 18/12/2026) đã nộp `Model report` trên Moodle** (chưa lưu ngày giờ nộp, tên tệp trên Moodle, biên nhận và kết quả đánh giá trong repo; giữ nguyên PDF đã nộp, không chỉnh sửa hay biên dịch lại). [Hướng dẫn báo cáo](reports/model_report/README.md) liên kết bằng chứng phần API và triển khai cho phần còn lại của W04.
- [ ] **Mã nguồn (ZIP).** Đóng gói và kiểm định cục bộ `output/VietTrust-source.zip` từ commit `main` cuối cùng (sau PR #185 và đồng bộ `release-3`/slide D-132, đủ tiền xử lý/huấn luyện/web/presentation/docs, `0` dữ liệu thô, nhãn, trọng số hay secret); **chưa tải lên Moodle** (chờ hạng mục nộp tuần báo cáo theo `docs/course/course_requirements.pdf` trang 2–3). Cần: W04.
- [ ] **Mô hình đã huấn luyện.** Bundle `M4 + I2` (`safetensors` + `manifest.json`, khớp G4): bản production **`release-3`** (`bundle_id = 0f54d7e49fa0`, commit `ebc7b59`, lưu tại `models/bundles/release-3/` ngoài Git) và bản rollback `release-2` (`bundle_id = 2377ef1b19bb`) đã xác minh. **Chưa hoàn tất gửi kênh riêng tư và gắn liên kết nộp W04.** Cần: E01, R01, W04.
- [ ] **Slide bảo vệ (PDF và PPTX).** Đã chốt bản phát hành trình chiếu cuối đã thẩm định độc lập (01/01/2027) trên nền hệ thị giác Modern Academic Editorial v0.2 (`18` slide chính / `39` trạng thái reveal / `46` điểm dừng điều hướng 3 tầng + `17` phụ lục `A–Q`; điều hướng thống nhất 3 tầng `Slide -> Reveal -> Ý trực quan nội bộ` qua `routeNav.ts` trên `5` lộ trình `5p: 12 / 290s`, `10p: 20 / 560s`, `15p: 38 / 820s`, `20p: 43 / 1.120s`, `Full: 46 / 1.285s` cùng 3 kịch bản Live Demo `2–3p / 5p / 7p+`; Presenter UX 3 lớp tách lời thoại bước hiện tại, câu nối tự nhiên và tài liệu tra cứu; cải thiện khả năng đọc chiếu `1280x720`, biên tập trình bày và ghi chú PPTX cộng dồn đúng SSOT `820s` cho `15p` và `1.285s` cho `Full`; chuẩn hóa KaTeX tự chủ kèm cấu trúc `<math>` MathML `A01` được xác minh ở cả DOM lẫn Chromium AXTree `29/39/17` và `279/396/144` trên `S06a/b/c`; bảo toàn `F01–F33`, `B01–B05`, toàn vẹn `140/140` hash đóng băng, `4/4` digest trọng số `I2` riêng tư và `0` byte khác biệt trên runtime `release-3`; qua `45/45` kiểm thử đơn vị, `npm run qa` `0` lỗi và kiểm chứng ngoại tuyến `file:///` `0` yêu cầu ngoài / `8/8` bàn phím `S06`) với đủ 5 tệp bàn giao chốt cuối tại `presentation/deliverables/` (`VietTrust-Presentation-Offline.html` `SHA-256: 4eecf83e...`); **chưa nộp lên Moodle**, chưa thử nghiệm người nghe thật, chưa diễn tập người thật (`W03`), chưa kiểm tra máy chiếu/clicker vật lý và chưa kiểm tra âm thanh trình đọc màn hình thực tế. Cần: W02, W04.
- [ ] **URL ứng dụng web công khai.** Bản production hiện hành là **`release-3`** (Web App v2 + D-131, `bundle_id = 0f54d7e49fa0`, commit `ebc7b59`, `M4 + I2`, HTTPS-only, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, giữ `release-2` `2377ef1b19bb` làm rollback) chạy công khai từ 18/12/2026 tại `https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/`, đã qua R03–R06 và R08 công khai đủ 6 trang ([hồ sơ phát hành `release-3`](../reproducibility/release.md#phát-hành-g5--release-3-18122026), [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json)). **URL chưa nộp W04**.

## 2. Việc còn lại theo thứ tự gate

### 2.1 G2a — chốt quy tắc và ReviewInsight (tag `insight-freeze`, đã chốt 09/12)

Xem [bằng chứng ngày 08/12](../reproducibility/g2a/README.md) (PR #155 tại `db9b433`, CI xanh) và
[hồ sơ freeze](../reproducibility/freeze.md) (bảng đối chiếu SHA-256 trên `main` cho tag `insight-freeze`).

- [x] B09 — định tuyến, MatchGate, tổng hợp; test fixture xanh · Minh · TT (MatchGate: MT) (PR #155, `db9b433`)
- [x] B10 — `/api/v1/product/analyze` và trang Phân tích sản phẩm bản đầu · Minh · TT (PR #155, `db9b433`)
- [x] B12 — code đánh giá end-to-end, test trên dữ liệu giả · Huy + Minh · TT (MatchGate: MT) (PR #155, `db9b433`)
- [x] N13 — I2 chọn xương sống trên UIT-ViSD4SA Dev · Minh · MT (PR #155, [bảng Dev](../reproducibility/metrics/insight_i2_uit_dev_20261208.json))
- [x] N14 — mệnh đề bằng chứng và evidence hit · Minh · TT (PR #155, [bảng hit rate](../reproducibility/metrics/insight_evidence_dev_d113_20261208.json))
- [x] N15 — chọn ReviewInsight runtime · Minh · TT (PR #155, chọn I2, [quyết định](../reproducibility/metrics/insight_runtime_decision_20261208.json))
- [x] N19 — danh sách loại sản phẩm và chế độ MatchGate · Minh · MT (PR #155, `display_only`, D-114, [bảng Dev](../reproducibility/metrics/matchgate_dev_d113_20261208.json))
- [x] N20 — tạo tag `insight-freeze` theo [IMPLEMENTATION_PLAN §6.1](IMPLEMENTATION_PLAN.md#61-chốt-g2a-insight-freeze--việc-n20) · Huy + Minh · TT (09/12, PR #157 `9464533`, tag `8391b836`, [hồ sơ freeze](../reproducibility/freeze.md))

Chỉ sau tag `insight-freeze` (**đã mở khóa**):

- [x] A05 — VietTrust-Eval và VietTrust-Swap · Huy + Minh · TT (khớp sản phẩm: MT). Đã tính agreement và khóa đủ 936 nhãn tại máy local theo D-120. [Biên nhận](../reproducibility/agreement.md#khóa-nhãn-a05a06)

### 2.2 G2 — chốt thiết kế ReviewGuard (tag `design-freeze`, đã chốt 09/12)

Các việc của Huy (N05–N09, N16–N18) chỉ dùng Train nên đã hoàn tất song song với G2a.

- [x] N05 — M4 trên `gcv3_product`, ba seed; giữ trọng số fold seed 42 cho N17 · Huy · TT (xong 05/12, [số tổng hợp](../reproducibility/metrics/m4_group_cv.json))
- [x] N06 — cache cửa sổ mô tả · Huy · TT (xong 05/12, [số tổng hợp](../reproducibility/metrics/description_cache.json))
- [x] N07 — M5 trên `B*`, hai chế độ CV · Huy · TT (xong 05/12, [số tổng hợp](../reproducibility/metrics/rq1_cv.json))
- [x] N08 — đối chứng mô tả xáo và bootstrap theo cặp · Huy · TT (xong 05/12, cùng file số tổng hợp)
- [x] N17 — dự đoán OOF `gcv3_product` cho VietTrust-Eval và VietTrust-Anchor · Huy · TT (xong 05/12, [số đếm và hash](../reproducibility/metrics/eval_oof.json))
- [x] N18 — bốn phép biến đổi robustness, đóng băng cấu hình · Huy · MT (PR #153 `08df315`, [bằng chứng](../reproducibility/metrics/robustness_spot_check.json))
- [x] N09 — R1 theo công thức tác giả · Huy · MR (PR #156 `133a5d4`, [số tổng hợp](../reproducibility/metrics/r1_dev.json))
- [x] N16 — probe độ nhạy ngữ cảnh của M5 và ba đối chứng M5 còn lại · Huy · MR (PR #156 `133a5d4`, [bảng chẩn đoán](../reproducibility/metrics/context_probe.json))
- [x] N10 — quyết định promote M5; đo latency và bộ nhớ · Huy + Minh · TT (09/12, [D-116](../reproducibility/decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5): chọn **M4 + I2**, không promote M5)
- [x] N11 — tạo tag `design-freeze` theo [IMPLEMENTATION_PLAN §6.2](IMPLEMENTATION_PLAN.md#62-chốt-g2-design-freeze--việc-n11) · Huy + Minh · TT (09/12, [hồ sơ freeze](../reproducibility/freeze.md))
- [x] N12 — xác nhận báo cáo tiến độ 2 · Huy + Minh · TT (09/12, [D-117](../reproducibility/decisions.md#d-117--chốt-n12-theo-đề-docscourseml-modelpdf-và-hạn-nộp-moodle-12122026-2330): không có báo cáo tiến độ 2 riêng trước G2; `02-model-report.pdf` theo [ml-model.pdf](course/ml-model.pdf) làm sau Test trước `12/12/2026 23:30`)

Chỉ sau tag `design-freeze` (**đã mở khóa**):

- [x] A06 — gán nhãn spam VietTrust-Live cùng VietTrust-Anchor · Huy + Minh · MT. Đã tính κ riêng cho hai tập và khóa đủ 382 nhãn tại máy local theo D-120. [Biên nhận](../reproducibility/agreement.md#khóa-nhãn-a05a06)

### 2.3 G3–G4 — hiệu chỉnh và sự kiện Test duy nhất

Làm theo [IMPLEMENTATION_PLAN §6.3](IMPLEMENTATION_PLAN.md#63-sự-kiện-test). Trước sự kiện
Test: A05 đã xong; A06 đã xong nếu nhóm giữ VietTrust-Live.

- [x] E01 — huấn luyện lại trên toàn Train với `final_epochs` · Huy · TT (xong 09/12, D-118, [bảng tổng hợp](../reproducibility/e01_e02/README.md), [e01_refit.json](../reproducibility/metrics/e01_refit.json))
- [x] E02 — chạy Dev một lần, fit nhiệt độ · Huy · MT (xong 09/12, D-118, `M4 T=1,212031`, `M5 T=1,342032`, [heldout_presegment.json](../reproducibility/metrics/heldout_presegment.json), [calibration.json](../reproducibility/metrics/calibration.json))
- [x] E03 — Test ReviewGuard và VietTrust-Live một lần · Huy · TT (Live: MT) (xong 09/12, `70ff9b5`, [e03_guard_test.json](../reproducibility/metrics/e03_guard_test.json), [Hồ sơ G4](../reproducibility/freeze.md#g4--sự-kiện-test-duy-nhất-09122026))
- [x] E07 — Test ReviewInsight một lần · Minh · TT (xong 09/12, `70ff9b5`, [e07_insight_test.json](../reproducibility/metrics/e07_insight_test.json))
- [x] E04 — thống kê cuối, bootstrap, Holm · Huy · TT (xong 09/12, `70ff9b5`, `C1 p_holm=0,0020`, `C2 p_holm=0,0500`, [e04_guard_stats.json](../reproducibility/metrics/e04_guard_stats.json))
- [x] E08 — end-to-end trên VietTrust-Eval test · Huy + Minh · TT (xong 09/12, `70ff9b5`, `P1 − P0 contamination −0,0915`, [e08_endtoend_test.json](../reproducibility/metrics/e08_endtoend_test.json))
- [x] E09 — MatchGate trên VietTrust-Eval test và VietTrust-Swap test · Minh · MT (xong 09/12, `70ff9b5`, stress test `display_only`, [e09_matchgate_test.json](../reproducibility/metrics/e09_matchgate_test.json))
- [x] E05 — robustness trên Test · Huy · MT (xong 09/12, `70ff9b5`, [e03_guard_test.json](../reproducibility/metrics/e03_guard_test.json))
- [x] E06 — phân tích lỗi · Huy + Minh · TT (xong 09/12, đọc từ dự đoán G4 đã niêm phong, [e06_error_analysis.json](../reproducibility/metrics/e06_error_analysis.json), [Báo cáo E06](reports/E06_ERROR_ANALYSIS_VI.md))

### 2.4 G5 — đóng gói, triển khai, báo cáo và nộp

Bản phát hành **`release-3`** (Web App v2 + D-131, `ebc7b59`, `bundle_id = 0f54d7e49fa0`, OCI index `sha256:be8c04c5...`) đã thay thế `release-2` trên Azure ngày 18/12/2026 sau khi đạt đủ R03, R04 (cold start `26,46 s`), R05 (lượt tải trộn 5 phút sạch 4/4 ngân sách), R06 (`0` credential trên `14` lớp / `47.147` tệp) và R08 (Playwright Edge công khai đủ 6 trang Web App v2, `0` lỗi trang), giữ HTTPS-only (`allowInsecure = false`), `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0` và giữ **`release-2`** (`bundle_id = 2377ef1b19bb`, `sha256:71b74121...`) trong ACR làm phương án rollback đã duyệt (loại `release-1`). Xem [hồ sơ `release-3`](../reproducibility/release.md#phát-hành-g5--release-3-18122026) và [hướng dẫn triển khai](WEB_DEPLOYMENT_VI.md).

- [x] R01 — bundle phát hành và `card.json` · Minh · TT (đã merge PR #166 `7b7e987`, parity CPU `2,41e-8 <= 1e-4`; bản production hiện hành `release-3` `0f54d7e49fa0` trên `ebc7b59`, giữ `release-2` `2377ef1b19bb` làm rollback, [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--release-3-18122026))
- [x] R08 — dashboard sản phẩm với mô hình runtime · Minh · TT (PR #166 `7b7e987`, Web App v2 PR #182/#184 và Playwright Edge trên `release-3` `0f54d7e49fa0` Azure công khai đủ 6 trang xanh, `0` lỗi trang, xác minh độc lập bởi Huy 20/12/2026, [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json))
- [x] R02 — `/explain` và trang Mô hình · Minh · MT (xong 10/12, merge qua PR #168 tại `15b8bfd`, kiểm sống trên `release-3` `0f54d7e49fa0` ngày 20/12 xác nhận `explanation.status = "complete"` và D-131 `5,56%` trên `/model.html`, [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--release-3-18122026))
- [x] R09 — nhập từ link sản phẩm · Minh · MT (xong 10/12, merge qua PR #168 tại `15b8bfd`, mặc định tắt `VIETTRUST_ENABLE_PRODUCT_IMPORT=0` → `404` trên Azure `release-3` và `release-2`, kiểm lại `tiki.vn/robots.txt` và demo 1 sản phẩm Tiki thật local `23` review, [hồ sơ phát hành](../reproducibility/release.md#chuẩn-bị-r02-r09-và-r10))
- [x] R10 — `/batch` và trang Hàng loạt · Minh · MR (xong 10/12, merge qua PR #168 tại `15b8bfd`, test API/Node/Playwright và `release-3` Azure `batch_200` `2/2 HTTP 200` max `2,95 s` xanh, [hồ sơ phát hành](../reproducibility/release.md#phát-hành-g5--release-3-18122026))
- [x] R03 — Dockerfile với bundle phát hành · Minh · TT (cập nhật 18/12 trên `release-3` `ebc7b59`, `bundle_id = 0f54d7e49fa0`, OCI index `sha256:be8c04c5...`, `230/230` `/app`, UID `10001`, `--verify-only` & `pip check` PASS, warm-up `--network none` `16,31 s`, [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json))
- [x] R04 — deploy Azure đúng bundle đã đánh giá · Minh · TT (cập nhật 18/12 trên `release-3`, digest `sha256:be8c04c5...`, `2 vCPU / 4 GiB`, `min 0 / max 2`, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, HTTPS-only `allowInsecure = false`, `spendingLimit = On`, cold start từ 0 replica `26,46 s <= 120 s`, giữ `release-2` `sha256:71b74121...` làm rollback, [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json))
- [x] R05 — load test · Minh · TT (cập nhật 18/12 trên `release-3`: lượt tải trộn 5 phút sạch 2 người dùng `analyze p95 = 0,98 s`, `explain p95 = 1,86 s`, `product_50 p95 = 10,39 s`, `batch_200 = 2/2 HTTP 200 max 2,95 s`, peak memory `1,29 GiB` / `VmHWM 2,13 GiB`, `0` lỗi mạng/`5xx` — đạt đủ `SYSTEM_SPEC §7`, [release3_r05_load_test.json](../reproducibility/release/release3_r05_load_test.json))
- [x] R06 · Huy, Minh · TT (**xong 17/12/2026 trên `release-2`, đóng `#146`; tái xác minh 18–20/12/2026 trên `release-3`**). `release-3` (`bundle_id = 0f54d7e49fa0`, `sha256:be8c04c5...`) qua quét `0` credential trên `14` lớp / `47.147` tệp, `230/230` `/app` allowlist, `0` khác biệt `Dockerfile`/lockfile so với `release-2` nên kế thừa phê duyệt song phương **ACCEPT có điều kiện** 8 nhóm rủi ro (`17/12/2026`); ngày 20/12/2026 Huy xác minh độc lập từ mạng phía Huy vào được đủ 6 trang Web App v2, `/readyz`, `/api/v1/model` (`0f54d7e49fa0`) và `/api/v1/explain` (`complete`); giữ `release-2` (`2377ef1b19bb`) làm rollback, loại `release-1`. [Hồ sơ `release-3`](../reproducibility/release.md#phát-hành-g5--release-3-18122026) · [release3_azure_acceptance.json](../reproducibility/release/release3_azure_acceptance.json)
- [ ] R07 — video demo dự phòng · Huy + Minh · TT (chưa thực hiện)
- [x] W01 — báo cáo cuối · Huy + Minh · TT (xong 10/12 theo [D-123](../reproducibility/decisions.md#d-123--chỉ-nộp-báo-cáo-tiếng-anh-cho-w01): báo cáo tiếng Anh `02-model-report.pdf`, nhóm đã duyệt; Huy xác nhận đã nộp `Model report` trên Moodle ngày 18/12, chưa lưu biên nhận/thời điểm trong repo)
- [ ] W02 — slide · Huy + Minh · TT (đã chốt bản phát hành trình chiếu cuối đã thẩm định độc lập ngày 01/01/2027 trên nền hệ thị giác v0.2: điều hướng thống nhất 3 tầng `12 / 20 / 38 / 43 / 46`, Presenter UX 3 lớp, tối ưu khả năng đọc chiếu `720p`, ghi chú PPTX cộng dồn SSOT `820s`/`1.285s`, cấu trúc `<math>` MathML `A01` xác minh DOM & AXTree `29/39/17` và `279/396/144` trên `S06a/b/c`, bảo toàn `F01–F33`, `B01–B05`, `45/45` test, `npm run qa` 0 lỗi, kiểm chứng ngoại tuyến `file:///` `0` yêu cầu ngoài / `8/8` bàn phím `S06`, đủ 5 tệp bàn giao chốt cuối tại `presentation/deliverables/`; giữ mở cho đến khi hoàn tất diễn tập người thật `W03`, kiểm máy chiếu/clicker vật lý và nộp bài trên Moodle)
- [ ] W03 — tập demo và câu hỏi phản biện · Huy + Minh · TT (chưa thực hiện)
- [ ] W04 — đóng gói và nộp đủ năm sản phẩm trên Moodle · Huy + Minh · TT (`Model report` được Huy xác nhận đã nộp, chưa ghi biên nhận/thời điểm; `release-3` `0f54d7e49fa0` đã chạy công khai và được xác minh độc lập; còn mở đóng gói và tải lên ZIP mã nguồn từ `main` cuối, chia sẻ bundle mô hình `release-3` kênh riêng tư, nộp slide và URL công khai theo lịch tuần báo cáo trên Moodle)

## 3. Không được bỏ để kịp hạn

Các quy tắc dưới đây giữ nguyên dù thiếu thời gian ([AGENTS.md](../AGENTS.md), quy tắc 7, 10, 13 và 16):

- M5 với lưới learning rate riêng, `gcv3_product` và đối chứng mô tả xáo là mức Tối thiểu. Không cắt.
- Chỉ dùng Dev ViSpamReviews sau tag `design-freeze`, một lần cho mỗi mô hình được hiệu chỉnh.
- Các tập Test chỉ chấm trong **một** sự kiện, sau G2, trên registry đã chốt. Không chạy lại.
- Tập test VietTrust-Eval chỉ gán nhãn sau tag `insight-freeze`, vẫn đủ hai người gán độc lập.
- Không điền số ước đoán. Việc bị cắt hoặc chạy lỗi vẫn ghi trong báo cáo.

## 4. Nếu không đủ thời gian

- **Cắt theo thứ tự đã đăng ký**, không tự chọn: [PROJECT_SPEC §5](PROJECT_SPEC.md#5-scope)
  cho toàn dự án, [ML_SPEC §7.5](ML_SPEC.md) cho GPU của ReviewGuard,
  [ML_SPEC §16.7](ML_SPEC.md) cho ReviewInsight. Thứ tự bắt đầu từ mọi việc MR, rồi
  VietTrust-Live, MatchGate, I2, robustness, loss study.
- Mỗi lần cắt cần Huy và Minh cùng quyết định, ghi một mục mới trong
  [decisions.md](../reproducibility/decisions.md) **trước** khi đổi việc.
- Phương án cũ "dời sự kiện Test sang tuần dự trữ" không còn dùng được, vì hạn nộp là
  12/12. **Mặc định: chờ A05 xong rồi mới chạy sự kiện Test.** Vì vậy G2a và A05 là
  đường găng: trễ ở đây là trễ cả lần nộp.
- Chỉ khi không còn cách nào khác, Huy và Minh mới được quyết định chạy sự kiện Test khi
  A05 chưa xong, và phải ghi quyết định trước khi chạy. Cách này **làm mất các việc mức
  Tối thiểu** (VietTrust-Eval có nhãn, phần VietTrust-Eval của E07, end-to-end E08), nên
  không phải một bước cắt trong thứ tự đã đăng ký. Báo cáo phải ghi đây là việc không
  hoàn thành (AGENTS quy tắc 16). Không được chạy một sự kiện Test thứ hai.

## 5. Kiểm tra cuối trước khi bấm nộp

- [ ] Tick hết [DELIVERABLES §7](DELIVERABLES.md#7-checklist-theo-rubric) và [IMPLEMENTATION_PLAN §8](IMPLEMENTATION_PLAN.md#8-kiểm-tra-cuối-trước-khi-nộp).
- [ ] Trên commit nộp, chạy local `ruff check .`, `mypy src`, `pytest` và `python -I scripts/validate_docs.py .`; ghi lệnh và kết quả vào PROJECT_STATUS. Bài nộp không cần CI xanh (D-107).
- [ ] Tạo ZIP mã nguồn từ commit được chọn để nộp theo lệnh dưới đây. Kiểm danh sách tệp. `data/` và `models/` chỉ chứa hai tệp `README.md` công khai tương ứng. ZIP không chứa `artifacts/`, dữ liệu thô, nhãn, trọng số hoặc `.env`.
- [ ] Hash của bundle mô hình khớp `card.json` và bảng Test trong báo cáo.
- [ ] URL mở được từ một mạng khác; `/readyz` trả 200; `bundle_id` ở chân trang khớp báo cáo.
- [ ] PDF báo cáo và slide mở được; không còn chữ "TBD" hoặc số chưa có nguồn.
- [ ] Trang nộp bài trên Moodle hiện trạng thái đã nộp đúng hạn (Model report trước **19/12/2026 lúc 23:30 giờ Việt Nam**; các mục khác lấy theo hạn trên Moodle).
- [ ] Ghi ngày giờ nộp và tên file vào decisions.md và PROJECT_STATUS.

Trong Command Prompt tại gốc repo, thay `COMMIT_NOP` bằng SHA của commit đã kiểm.

```bat
if not exist output mkdir output
git archive --format=zip --output=output/VietTrust-source.zip COMMIT_NOP -- . ":(exclude)artifacts"
python -m zipfile -t output\VietTrust-source.zip
python -m zipfile -l output\VietTrust-source.zip
```
