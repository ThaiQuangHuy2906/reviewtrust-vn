# Lộ trình thực hiện VietTrust

**Phiên bản:** 3.1.0 · **Ngày:** 18/10/2026

Danh sách việc theo từng mốc, có mã số để tạo GitHub Issue (mỗi dòng một issue, gắn nhãn mốc, theo dõi trên GitHub Projects). **SV1 = Thái Quang Huy (24127177)**, **SV2 = Nguyễn Văn Minh (24127205)**, theo phân công trong [PROJECT_GUIDE_VI §10](PROJECT_GUIDE_VI.md#10-phân-công-gợi-ý-cho-nhóm-2-người); đổi theo thực tế của nhóm. Chỉ đóng issue khi đạt cột "Xong khi".

Lịch tuần lấy theo đề bài; đổi sang ngày thật của học kỳ ngay khi biết. Ba nhánh chạy song song: **ReviewGuard** (mô hình spam) và **ReviewInsight + gán nhãn** (khía cạnh) từ tuần 4, **ứng dụng** (API + dashboard) từ tuần 5.

## Mốc 0 — Đề cương (tuần 3)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| T00 | Đề cương VietTrust (tiếng Việt + tiếng Anh) trong `docs/proposal/`, đã điền thông tin nhóm — **đã xong 17/10/2026** | SV1+SV2 | PDF dưới 10 trang, không còn chỗ `[...]` |
| T01 | Nộp đề cương, ghi phản hồi của thầy vào `reproducibility/decisions.md` | SV1 | Có phản hồi |
| T02 | Tạo repo GitHub **private**, bật branch protection cho `main`, mời thành viên | SV2 | Push được, `main` cần pull request |

## Mốc 1 — Dữ liệu (G0, tuần 4–5)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| D01 | Cài đúng phiên bản (pandas 3.0.5, numpy 2.5.3, scikit-learn 1.9.1), clone dữ liệu ViSpamReviews vào `data/raw/` theo commit, chạy `scripts/data_facts.py`, so với `reproducibility/DATA_FACTS.json` | SV1 | Trùng khớp hoàn toàn |
| D02 | Tạo `pyproject.toml`, `requirements.lock`, khung `src/reviewtrust/`, `tests/`, CI chạy `ruff`, `mypy`, `pytest` | SV2 | CI xanh trên `main` |
| D03 | `src/reviewtrust/data/`: đọc 3 tệp benchmark từ zip, ánh xạ cột chuẩn, sinh `row_id`, `product_key`; đọc UIT-ViSD4SA (JSON Lines, nhãn cấp review từ span); test số dòng/nhãn | SV1 | Test khớp DATA_SPEC §5.1 và §13.2 |
| D04 | `scripts/make_folds.py`: 4 fold manifest; lưu riêng tư vào `data/manifests/`, ghi SHA-256 vào `reproducibility/folds.md` | SV1 | Chạy lại ra cùng hash |
| D05 | `src/reviewtrust/text/`: `project_light_v1`, wrapper VnCoreNLP (đường dẫn tuyệt đối, khóa luồng), copy containment, tách mệnh đề `clauses_v1`; test Unicode/emoji | SV2 | Test DATA_SPEC §9.1 và SYSTEM_SPEC §8 (Unit — text, insight) xanh |
| D06 | Notebook EDA **chỉ trên Train** của cả hai corpus: các hình bắt buộc trong DATA_SPEC §8, phân bố khía cạnh UIT-ViSD4SA, che PII | SV1 | Hình lưu trong `docs/figures/` (không có văn bản thô) |
| D07 | Kiểm tra tỉ lệ đủ điều kiện ngữ cảnh `E(x)` sau tiền xử lý | SV2 | Ghi số vào `decisions.md`; nếu < 100% thì thêm M4_E vào kế hoạch |
| D08 | Clone UIT-ViSD4SA, kiểm SHA-256 (DATA_SPEC §13.1), chạy `scripts/insight_data_facts.py`, ghi commit hash vào `decisions.md` | SV1 | Khớp `reproducibility/INSIGHT_DATA_FACTS.json` |
| D09 | Sinh manifest VietTrust-Eval bằng `--eval-manifest` và manifest ghép chéo VietTrust-Swap bằng `--swap-manifest` (riêng tư), kiểm hash | SV1 | Hash khớp DATA_SPEC §14.2 và §14.6 |

## Mốc 1b — Gán nhãn VietTrust-Eval (tuần 4–6, tập test sau G2)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| A01 | Đọc và thống nhất [hướng dẫn gán nhãn](annotation/HUONG_DAN_GAN_NHAN.md) (bản 3.1.0 đã có, gồm nhãn khớp sản phẩm và lượt ghép chéo); sửa nếu cần thì tăng phiên bản | SV1+SV2 | Cả hai đồng ý trước khi gán nhãn |
| A02 | Công cụ gán nhãn chạy local (HTML tĩnh hoặc Label Studio local): chỉ hiện review + tên + danh mục sản phẩm, **ẩn nhãn spam và mọi dự đoán**; có chế độ ghép chéo (hiện sản phẩm đích theo manifest VietTrust-Swap) và màn hình gán loại sản phẩm; bộ lọc loại các dòng VietTrust-Eval khỏi mọi bảng ví dụ EDA/phân tích lỗi | SV2 | Xuất JSON nhãn + span, không có văn bản trong Git; test bộ lọc |
| A03 | Vòng hiệu chỉnh: hai người gán 50 bình luận UIT-ViSD4SA **Train**, so với nhãn gốc, thảo luận | SV1+SV2 | Pair F1 với nhãn gốc ≥ 0,7 (hoặc đã làm lại một vòng) |
| A04 | Gán nhãn độc lập tập **dev** (84 review: khía cạnh + `match`; loại 10 sản phẩm), rồi 84 cặp ghép chéo; tính κ, thống nhất bất đồng | SV1+SV2 | `reproducibility/agreement.md` có κ dev (khía cạnh, `match`); nhãn đã thống nhất lưu riêng tư |
| A05 | **Sau tag `design-freeze`**: gán nhãn độc lập tập **test** (302 review, loại 30 sản phẩm, rồi 302 cặp ghép chéo), tính κ, thống nhất | SV1+SV2 | κ test trong `agreement.md`; xong trước E07/E08/E09 |

## Mốc 2 — Baseline và web đầu tiên (G1, tuần 5–6)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| B01 | `src/reviewtrust/evaluation/metrics.py`: macro-F1, per-class, confusion, NLL, Brier, ECE15, AP; pair/aspect micro- và macro-F1 cho ReviewInsight, evidence hit; test so với công thức | SV1 | Test ML xanh |
| B02 | M0, M1, M2, M3, M1c trên `cv5_row` và `gcv5_product`, chọn `C` theo ML_SPEC §7.3 | SV1 | Bảng pooled-OOF + per-fold |
| B03 | Chạy lại baseline cổ điển tốt nhất trên `cv3_row` | SV1 | Có dự đoán OOF để so cặp với M4 |
| B04 | `src/reviewtrust/serving/`: FastAPI `/analyze`, `/model`, `/healthz`, `/readyz` với M1; schema strict; lỗi chuẩn | SV2 | Test API xanh |
| B05 | `web/`: trang Kiểm tra một review + Giới thiệu, gọi API, trạng thái tải/lỗi | SV2 | Chạy local, dùng được trên điện thoại |
| B07 | I0: khai thác từ điển khía cạnh/cảm xúc từ span Train UIT-ViSD4SA, rà tay, lưu `configs/insight/lexicon_v1.yaml` (sửa trước G2 thì tăng phiên bản; bản cuối đóng băng ở N11) | SV1 | Có hash lexicon; điểm I0 trên UIT Dev |
| B08 | I1: TF-IDF + 30 Logistic Regression, chọn `C` và ngưỡng `τ` trên UIT Dev | SV1 | Bảng pair/aspect F1 trên Dev |
| B09 | `src/reviewtrust/aggregation/`: `routing_v1`, `relevance_v1` (MatchGate), `aggregate_v1`, cảnh báo báo cáo; test fixture G1–G14, A1–A5 và bất biến (SYSTEM_SPEC §4) | SV2 | Test xanh |
| B10 | `/api/v1/product/analyze` với M1 + I0 và trang **Phân tích sản phẩm** bản đầu (sản phẩm mẫu do nhóm tự viết) | SV2 | Demo local: sản phẩm mẫu → báo cáo có điểm mạnh/yếu, bằng chứng |
| B06 | Báo cáo tiến độ 1 (DELIVERABLES §3) | SV1+SV2 | Đã nộp |

## Mốc 3 — Mô hình neural (tuần 7–10)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| N01 | `src/reviewtrust/models/`: M4, các loss L0–L4, đầu multi-label cho I2; notebook Kaggle chỉ gọi `src/`; checkpoint mỗi epoch, chạy tiếp được | SV1 | Chạy thử 1 fold thành công |
| N02 | Đo thời gian 1 epoch M4, M5 và I2 trên Kaggle, tính tổng giờ theo ML_SPEC §7.5 và §16.7 | SV1 | Ghi vào `decisions.md`, quyết định có cắt thí nghiệm không |
| N03 | M4: 3 learning rate × `cv3_row` (seed 42) | SV1 | Chọn learning rate theo quy tắc |
| N04 | M4: loss study L1–L4 | SV1 | Chọn loss theo guardrail |
| N05 | M4: seed 13 và 2026; `gcv3_product` 3 seed | SV1 | Bảng mean ± SD hai chế độ |
| N06 | Cache cửa sổ mô tả bằng PhoBERT đóng băng (1.669 mô tả) | SV2 | File cache + hash, test chọn cửa sổ `[0,3,5]` |
| N07 | M5: `cv3_row` và `gcv3_product`, 3 seed | SV2 | Bảng hai chế độ |
| N08 | M5 đối chứng: xáo mô tả, chỉ danh mục, chỉ mô tả, bỏ tín hiệu chép | SV2 | Bảng đối chứng |
| N09 | R1: công thức tác giả, 3 seed (đăng ký trước khi chốt) | SV1 | Cấu hình và log sẵn sàng cho Test |
| N10 | Quyết định promote M5 (ML_SPEC §7.4), đo latency CPU | SV2 | Ghi vào `decisions.md` |
| N13 | I2: 3 learning rate (seed 42) + seed 13, 2026 trên UIT-ViSD4SA; ngưỡng `τ` trên Dev | SV1 | Bảng Dev; trọng số lưu riêng tư |
| N14 | Mệnh đề bằng chứng (ML_SPEC §16.4) cho I0–I2, evidence hit trên UIT Dev | SV1 | Bảng hit rate |
| N15 | Chọn ReviewInsight runtime trên VietTrust-Eval dev (ML_SPEC §16.6), đo bộ nhớ khi nạp M4 + M5 + I2 | SV1+SV2 | Ghi vào `decisions.md` |
| N16 | Probe độ nhạy ngữ cảnh của M5 (ML_SPEC §17.5) trên fold `gcv3_product` | SV2 | Bảng chẩn đoán |
| N19 | Danh sách loại sản phẩm `configs/relevance/product_types_v1.yaml` (từ tên sản phẩm Train ngoài tập test VietTrust-Eval, rà trên dev); áp quy tắc runtime của MatchGate trên dev (ML_SPEC §17.7) | SV2 | Có hash; quyết định `active`/`display_only` ghi vào `decisions.md` |
| N17 | Lưu dự đoán OOF `gcv3_product` của công thức ReviewGuard runtime cho các review VietTrust-Eval (ML_SPEC §17.2) | SV1 | File riêng tư + hash |
| N18 | Cài 4 phép biến đổi robustness (ML_SPEC §11), kiểm tay 50 ví dụ Train mỗi phép, đóng băng từ điển teencode và seed | SV2 | Bảng kiểm tay; cấu hình đã freeze |
| N11 | **Chốt thiết kế G2**: danh sách freeze ML_SPEC §9 (gồm ReviewInsight, `routing_v1`, `relevance_v1` + danh sách loại sản phẩm, `aggregate_v1`, chính sách P0–P*, P1+R), commit hash | SV1+SV2 | Tag `design-freeze` trên Git |
| N12 | Báo cáo tiến độ 2 | SV1+SV2 | Đã nộp |

## Mốc 4 — Hiệu chỉnh và Test (G3–G4)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| E01 | Huấn luyện lại toàn Train với `final_epochs` (M4, M5 × 3 seed; mô hình cổ điển 1 lần) | SV1 | Trọng số lưu riêng tư |
| E02 | Dev một lần (fp32) → fit `T`, kiểm tra điều kiện hợp lệ | SV1 | `calibration.json` |
| E03 | **Test một lần** cho toàn bộ registry ReviewGuard (fp32), lưu dự đoán | SV1 | File dự đoán + hash; không chạy lại |
| E07 | **Test một lần** cho I0–I2 trên UIT-ViSD4SA Test và VietTrust-Eval test | SV1 | Bảng pair/aspect F1, evidence hit, khoảng tin cậy |
| E04 | Bootstrap theo cụm sản phẩm, Wilson cho recall, so sánh C1–C2 trên Test (C3 đã báo cáo trên CV) | SV1 | Bảng kết quả cuối |
| E08 | Đánh giá end-to-end P0, P1, P2, P* (+ biến thể gold) trên VietTrust-Eval test, so sánh C4 | SV1+SV2 | Bảng ML_SPEC §17.4 + ví dụ đã che PII |
| E09 | MatchGate (RQ9) trên VietTrust-Eval test và VietTrust-Swap test: recall/precision `MISMATCH`, tỉ lệ loại nhầm, độ phủ; P1+R, P1+R* so với P1 (tự nhiên và tiêm review sai sản phẩm) | SV2 | Bảng ML_SPEC §17.7, ghi rõ là stress test |
| E05 | Chạy robustness đã đóng băng ở N18 trên Test và các lát cắt phụ | SV2 | Bảng robustness |
| E06 | Phân tích lỗi theo lớp/nền tảng/danh mục/độ dài; lỗi khía cạnh; nhận định không được hỗ trợ | SV1+SV2 | Mục phân tích lỗi trong báo cáo |

## Mốc 5 — Đóng gói và triển khai (G5)

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| R01 | `scripts/build_bundle.py`: bundle (ReviewGuard, ReviewInsight, `aggregation.json`) + `manifest.json` + `card.json` | SV2 | `bundle_id` ổn định |
| R02 | Hoàn thiện `/explain`, `/batch`, trang Hàng loạt và Mô hình | SV2 | Test API + E2E (Playwright) xanh |
| R08 | Hoàn thiện dashboard sản phẩm (SYSTEM_SPEC §5.4) với mô hình runtime; trạng thái rỗng, cảnh báo, danh sách "có thể nói về sản phẩm khác" | SV2 | Playwright: sản phẩm mẫu → báo cáo, bằng chứng, `NO_CLAIMS`, `CONTEXT_NOT_CHECKED` |
| R03 | Dockerfile (Python 3.11, JRE 17, VnCoreNLP đã kiểm hash, chạy non-root) | SV2 | `docker run` local, `/readyz` = 200 |
| R04 | Deploy Cloud Run (2 vCPU, 4 GiB, timeout 180 s, max 2 instance), cảnh báo ngân sách | SV2 | URL công khai chạy |
| R05 | Load test (cả `/product/analyze` 50 review), đo p50/p95, cold start, bộ nhớ | SV2 | `reproducibility/release.md` |
| R06 | Quét secret/dữ liệu trên repo và image | SV1 | Không phát hiện |
| R07 | Quay video demo dự phòng | SV1+SV2 | Video theo kịch bản DELIVERABLES §6 |

## Mốc 6 — Báo cáo và bảo vệ

| Mã | Việc | Ai | Xong khi |
|---|---|---|---|
| W01 | Báo cáo cuối theo DELIVERABLES §4 (dùng lại mẫu LaTeX trong `docs/proposal/`) | SV1+SV2 | PDF, mọi số có nguồn |
| W02 | Slide theo DELIVERABLES §5 | SV1+SV2 | PDF + PPTX |
| W03 | Tập demo, tập trả lời câu hỏi phản biện (DELIVERABLES §9) | SV1+SV2 | Tập ít nhất 2 lần |
| W04 | Đóng gói nộp: báo cáo, mã nguồn ZIP (không dữ liệu), mô hình (kênh riêng), slide, URL | SV1+SV2 | Checklist DELIVERABLES §7 tick hết |
