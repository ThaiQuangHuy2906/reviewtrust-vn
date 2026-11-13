# Kiểm cuối D-81 — 11/11/2026

Phạm vi: C1–C4 của [prompt được cho phép](../../docs/history/CODEX_NEXT_SESSION_PROMPT_VI.md).
Nhánh local `experiment/m1-lowercase`, HEAD
`8cdd426d4d96b111947b6310d7d91e6b923fa99a`. Đây là working tree chưa commit;
hash source trong run xác định code thực thi. Không có CI mới, push, merge,
deployment, nhắn tin ngoài hoặc nghiệm thu gate trong lượt này.

## 1. Audit và sửa lỗi

[Phát hiện trước sửa](../reviews/baseline_2026_11_11.md) và
[coverage theo file](../reviews/baseline_coverage_2026_11_11.json) đã được ghi
trước thay đổi production. Ledger có 138 file đã đọc/truy caller hoặc test,
1 lexicon chỉ kiểm cấu trúc/consumer và 1 vùng API/web ngoài checkout.
Không coi AST, pytest hoặc việc đọc source là chứng minh mọi nhánh đều đúng.

F1 được tái hiện trên câu tự viết: max probability delta
0,00345191435668879. Regression từ chối recipe đã thất bại trước sửa vì exporter
không raise; sau sửa qua. Full recipe validation kiểm cả cấu hình và transformer
đã fit trước output. Loader A giữ tương thích; experimental có schema riêng,
raw adapter và kiểm hash/schema/shape/finite. Default factory không đổi trong D-81.

F2 còn chờ Minh: `apply_i0` trả polarity sum trong score, khác hợp đồng score=1
cho rule hit. Pair-F1 lịch sử không dùng trường này. F3 còn chờ Huy/Minh:
facts scripts lịch sử chưa kiểm đủ hash trước parse và có đường ghi đè manifest.
Hướng dẫn onboarding đã tránh hai đường này; chưa sửa code ngoài C1–C4.
F4 đã sửa mô tả scope của validator; không đổi checks của validator.

## 2. Nghiên cứu và đối chiếu độc lập

- Config D-81 được ghi trước fit: bốn recipe, C=2, seed 42, bốn manifest, tối đa
  64 fold fit. Canonical config SHA-256:
  `3cf743dea2a3045c5de76a934b8bab6fc7e8fe4b8b8ba1130e81c237204a88be`.
- Đã hoàn tất 64 job, đều hội tụ và không warning. Mỗi recipe/regime có đủ
  14.284 OOF, mỗi dòng được chấm đúng một scoring fold. Kiểm group disjointness,
  dữ liệu/cache/fold trước fit; balanced dùng counts của fitting partition.
- A_none/C_none khớp xác suất D-79 với max delta=0 ở cả bốn manifest.
  A_balanced khớp confusion và metric M1w C=2 ở cv5_row/gcv5_product. Lịch sử
  không có M1w C=2 trên hai manifest 3-fold; ghi not_available, không suy đoán.
- Tính lại độc lập 16 bộ metric gốc từ OOF riêng tư và Train đã kiểm hash:
  khớp nguyên report. Kiểm 64 bộ array/job, xác suất hữu hạn/chuẩn hóa, OOF coverage,
  class weights, flip counts và tổng support của reliability bins.
- Đủ 24 khoảng bootstrap, mỗi khoảng 2.000 draws hợp lệ, seed 2026. Bằng chứng
  exploratory có điều kiện trên OOF, không hiệu chỉnh nhiều so sánh.
- Resume thực tế với factory tạo model bị vô hiệu hóa: thành công, 0 fit thêm;
  cả hash và mtime của 497 file private không đổi. Thời gian trong invocation
  resume là 59,816 giây; gồm chuẩn bị lại view và kiểm evidence.
- Invocation nghiên cứu ghi 1.078,551 giây từ chuẩn bị case views đến summary;
  tổng thời gian trong 64 job là 599,667 giây. Máy local có các kiểm khác chạy
  đồng thời trong một phần lượt; đây không phải benchmark latency production.
- Python 3.11.9; NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.1, pandas 3.0.5.
  Identity giữ lock, dependency versions, 74 hash source/config, 12 nguồn corpus
  và bốn fold. Cả 74 snapshot source/config khớp file thực thi hiện hành.

Không có full-Train fit, HPO, calibration, neural screen hoặc Test event mới.
Corpus examples/row predictions/product keys không được ghi ra public report.
Các probe công khai là tám câu tự viết, không có gold. Kiểm corpus trong suite
cũ chỉ đọc held-out không nhãn để xác minh counts; không chấm mô hình trên held-out.

Public summary giống byte bản private, SHA-256
`bde2af8ce2f8b7291dfc10ad7ac530adab34a8a20d4a4622e2ef3e903689ff99`.
[Báo cáo ngắn](../../docs/reports/M1_CASE_WEIGHT_REPORT_VI.md),
[bảng đầy đủ](../../docs/reports/M1_CASE_WEIGHT_TABLES_VI.md) và
[JSON](../metrics/m1_case_weight_v1.json) tách chất lượng, xác suất, độ ổn định,
subgroup và bất định. Bảng Pareto là mô tả sau phân tích, không phải promotion rule.

## 3. Checks local và giới hạn môi trường

| Kiểm | Kết quả thực tế |
|---|---|
| Ruff `check .` | Qua |
| mypy `src` | Qua, 69 source files |
| pytest `-q -ra` | 406 qua, 3 skip, 106,02 giây; exit 0 |
| Skip | Ba tokenizer PhoBERT/ViSoBERT/BamiBERT thiếu resource trong cache local D05 |
| Java diagnostic | PyJNIus in “Windows fatal exception: access violation” khi khởi tạo JVM; suite tiếp tục đến hết. Đây là chẩn đoán đã có ở D-80, chưa sửa trong D-81 |
| CLI CMD | `run_m1_case_weight.py --help` qua CMD, exit 0; các cờ hướng dẫn có thật |
| Tài liệu | `validate_docs.py .`: 844 kiểm qua, 0 lỗi |
| Diff | `git diff --check`: exit 0 |

[Validation](../reviews/baseline_D81_validation.json) giữ lệnh, kết quả và
phạm vi khác với CI. Hướng dẫn chạy bằng CMD nằm ở
[một đầu mối](../../docs/M1_CASE_WEIGHT_EXPERIMENT_VI.md#4-chạy-bằng-windows-cmd).
Không cài thêm dependency hoặc đổi runtime để tạo số tốt hơn.

## 4. Bảo toàn và danh sách thay đổi

68/68 file được D-80 bảo vệ giữ nguyên hash, gồm bundle M1, manifest, PDF và
evidence lịch sử. Manifest bundle A vẫn là
`9c7d990c280a8d2a2a64df807da499b2d678ee77cd5253ceaa222f2ade494066`.
276/276 file trong inventory đầu phiên còn tồn tại. Không xóa file hoặc sửa
index Git. Source D-78/D-79, preprocessing dùng chung, cache/resources, dữ liệu,
annotation và registry lịch sử không được ghi đè. Các file đã dirty trước phiên
được giữ; diff với HEAD còn chứa công việc của các lượt trước.

| Nhóm | Thay đổi riêng của D-81 |
|---|---|
| Export | Sửa `models/classical_bundle.py`; thêm `models/m1_recipe.py`, `models/m1_experimental.py` |
| Nghiên cứu | Thêm `evaluation/case_weight.py`, `training/case_weight.py`, `scripts/run_m1_case_weight.py`, `configs/experiments/m1_case_weight_v1.yaml` |
| Regression | Thêm `test_m1_contract.py`, `test_m1_experimental.py`, `test_case_weight.py` |
| Bằng chứng | Thêm aggregate JSON D-81, audit/coverage/validation, biên bản này |
| Tài liệu | Hướng dẫn D-81, báo cáo ngắn/bảng đầy đủ; đồng bộ README, status/roadmap/plan, Week 6, model/preprocessing/data guides, ML_SPEC implementation note, DELIVERABLES, STE audit, CHANGELOG và decisions |
| Snapshot cũ | Thêm liên kết D-81 ở đầu hướng dẫn D-78/D-79 và báo cáo D-80; giữ nội dung/số thực nghiệm cũ |
| Validator | Chỉ sửa mô tả scope, không thay điều kiện kiểm |
| Xóa | Không có |

Danh sách path mới/sửa so với inventory đầu phiên nằm trong validation JSON;
không gán thay đổi đã có trước phiên cho D-81. Script kiểm/bảng dùng một lần và
log nội bộ nằm trong `tmp/d81_audit/`, bị Git bỏ qua; không dọn cả tmp.

## 5. Việc còn chờ và bước được phép

Huy/người tích hợp quyết định mức false spam alarm và bỏ sót chấp nhận được trước
một thay đổi bundle/API riêng. C_none là ứng viên case ổn định với false alarm
thấp hơn balanced trong nghiên cứu này; chưa chứng minh thắng mọi lớp hoặc ngoài mẫu.
Minh còn API/web/URL công khai và kiểm score I0; Huy/Minh còn nghiệm thu G1,
A04 lượt độc lập/agreement/adjudication, xác nhận nộp B06 và sửa F3 theo phạm vi riêng.

Sau G1, Huy mới chạy screen ba backbone, loss/seed study, group CV, M5 cùng
shuffled-description control, promotion và CPU latency theo ML_SPEC §7. Quota
D-75 là lịch sử; cần xác minh ngân sách mới trước thực thi. G2a → G2 → G3 → G4 → G5,
semantics spam/state/MatchGate, routing và claims giữ nguyên. Không dùng điểm
smoke một fold để tuyên bố thắng pooled OOF hoặc kết quả này để đóng việc của Minh.

## 6. Rà Markdown theo ảnh hưởng

Đã đối chiếu nội dung/hợp đồng liên quan của toàn bộ 45 Markdown theo dõi, cùng
các Markdown chưa commit có liên quan. Bảng dưới là coverage về tính nhất quán
với D-81; không tuyên bố đã xác minh lại mọi trích dẫn lịch sử hoặc ứng dụng ngoài
checkout. Validator chỉ hỗ trợ kiểm liên kết/cấu trúc, không thay rà nội dung.

| Markdown theo dõi | Kết quả rà theo ảnh hưởng |
|---|---|
| `.github/pull_request_template.md` | Giữ quy trình PR và checks; chưa mở PR. |
| `AGENTS.md` | Giữ data/protocol/gate và yêu cầu bảo toàn; không sửa. |
| `CHANGELOG.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `CONTRIBUTING.md` | Giữ nhánh, quyền commit/merge, local khác CI. |
| `README.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `data/README.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/DATA_SPEC.md` | Giữ hash, population, blind annotation và held-out. |
| `docs/DELIVERABLES.md` | Làm rõ pooled OOF chính, mean/SD fold mô tả theo ML_SPEC. |
| `docs/IMPLEMENTATION_PLAN.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/KAGGLE_SETUP_VI.md` | Giữ hướng dẫn môi trường; quota lịch sử không là ngân sách mới. |
| `docs/ML_SPEC.md` | Thêm implementation note; giữ recipe chính thức, selection, calibration và Test. |
| `docs/PREPROCESSING_VI.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/PROJECT_GUIDE_VI.md` | Dẫn status/plan; không suy từ smoke thành screen hoàn chỉnh. |
| `docs/PROJECT_SPEC.md` | Giữ semantics spam/state/claims, không thêm trust/toxicity. |
| `docs/PROJECT_STATUS.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/REFERENCES.md` | Nguồn tham khảo giữ nguyên; không xác minh lại nội dung bên ngoài. |
| `docs/ROADMAP.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/SYSTEM_SPEC.md` | Giữ API/runtime, fallback, MatchGate và export giới hạn. |
| `docs/WEEK6_HUY_VI.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/annotation/CHAY_LABEL_STUDIO_VI.md` | Giữ luồng gán nhãn độc lập, privacy, offset và gate; không đổi nhãn. |
| `docs/annotation/CONG_CU_GAN_NHAN.md` | Giữ luồng gán nhãn độc lập, privacy, offset và gate; không đổi nhãn. |
| `docs/annotation/HUONG_DAN_GAN_NHAN.md` | Giữ luồng gán nhãn độc lập, privacy, offset và gate; không đổi nhãn. |
| `docs/data/DATASET_CARDS.md` | Vai trò corpus, Train/Dev/Test và số mẫu giữ nguyên. |
| `docs/data/DATA_UPGRADE_VI.md` | Giữ hồ sơ dữ liệu theo ngày và lệnh trên tag archive; không chạy lại. |
| `docs/history/ADDENDUM_v3.1.0_VI.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `docs/history/MERGE_v3.0.0_VI.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `docs/history/REVIEW_v2.0.0_VI.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `docs/progress/PROGRESS_WEEK6_VI.md` | Giữ bản nháp B06 theo bằng chứng cũ; chưa xác nhận nộp. |
| `docs/proposal/README.md` | Giữ sản phẩm đề cương/PDF đã công bố; không dựng lại. |
| `docs/writing/IT_TERMINOLOGY.md` | Thuật ngữ nhất quán; không đổi định nghĩa. |
| `docs/writing/STE_AUDIT.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `docs/writing/STE_POLICY_VI.md` | Áp dụng mục tiếng Việt, tiếng Anh STE-INSPIRED; không sửa policy. |
| `models/README.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `reproducibility/README.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `reproducibility/agreement.md` | Giữ snapshot A03, A04 chưa đủ gold hai người. |
| `reproducibility/d05/DOC_REVIEW.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `reproducibility/d05/README.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `reproducibility/decisions.md` | Đồng bộ D-81, liên kết bằng chứng hiện hành; giữ owner và hợp đồng kiểm soát. |
| `reproducibility/folds.md` | Giữ hash frozen, kiểm đối chứng bốn manifest. |
| `reproducibility/insight/README.md` | Thêm F2 runtime score; pair-F1 và lexicon giữ nguyên. |
| `reproducibility/week4/GITHUB_HANDOFF.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `reproducibility/week5/DOC_SYNC.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `reproducibility/week5/README.md` | Giữ snapshot có ngày; không chuyển trạng thái lịch sử thành kết quả mới. |
| `reproducibility/week6/DOC_REVIEW.md` | Giữ cập nhật D-80 có trước phiên; D-81 không xóa file thêm. |
| `reproducibility/week6/README.md` | Giữ snapshot Week 6, owner, smoke/timing và pending G1. |

Markdown chưa commit: giữ prompt gốc; thêm liên kết hiện hành ở tài liệu D-78/D-79 và D-80; đọc lại báo cáo ngắn, bảng sinh từ JSON và biên bản D-81. Hồ sơ thí nghiệm cũ giữ nguyên số và hash.
