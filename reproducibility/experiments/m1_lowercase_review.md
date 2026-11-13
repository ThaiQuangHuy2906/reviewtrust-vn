# Rà soát thí nghiệm M1 lowercase — 11/11/2026

Định danh lượt thực nghiệm: `m1_lowercase_v1`. Thiết bị: CPU, hai native thread cho fitting và inference của LR. Kết quả đầy đủ ở [báo cáo tiếng Việt](../../docs/M1_LOWERCASE_EXPERIMENT_VI.md) và [JSON tổng hợp](../metrics/m1_lowercase_v1.json). [Kiểm độc lập artifact](m1_lowercase_validation.json) xác minh lại tám mảng OOF, tính lại đúng toàn bộ metric gộp trên review gốc và kiểm source snapshot còn khớp. Mỗi cặp model/manifest/fold trong JSON định danh một fit độc lập của lượt này. Snapshot cấu hình giữ commit thực tế và trạng thái dirty. Đây là bằng chứng local, chưa có CI hoặc commit bàn giao cho thay đổi này.

## Rà nội dung và tài liệu

Đã rà phạm vi M1, TF-IDF, preprocessing, bundle, protocol, trạng thái và hướng dẫn trong toàn bộ 45 Markdown được Git theo dõi trước lượt này. Đã đọc và đối chiếu báo cáo mới với JSON của lượt chạy, gồm bảng từng lớp, tám confusion matrix, ba cặp case view và sáu câu tự viết. Không có ảnh hoặc giao diện mới cần kiểm render.

Các nhóm tài liệu được đối chiếu:

- Hợp đồng: `AGENTS.md`, PROJECT_SPEC, DATA_SPEC, ML_SPEC, SYSTEM_SPEC và DATASET_CARDS. Recipe chính thức vẫn giữ case. ML_SPEC chỉ thêm ghi chú triển khai về experimental, không sửa §4.1 hoặc protocol chọn mô hình. Các luật corpus, Dev/Test và làm mù Eval/Anchor giữ nguyên.
- Tài liệu hiện hành: README, PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, PREPROCESSING_VI, WEEK6_HUY_VI, models/README và reproducibility/README. Đã thêm liên kết tới báo cáo, cập nhật giao diện opt-in và ghi rõ baseline chưa đổi. PROJECT_GUIDE_VI, DELIVERABLES, CONTRIBUTING, data/README, KAGGLE_SETUP_VI và hướng dẫn gán nhãn vẫn phù hợp với phạm vi này.
- Lịch sử và bằng chứng: CHANGELOG, decisions, folds, STE_AUDIT, STE_POLICY_VI, IT_TERMINOLOGY, các hồ sơ week4/week5/week6, d05, insight, progress, proposal và history. Chỉ thêm mục mới vào changelog, D-78 và STE_AUDIT. Giữ snapshot lịch sử, số cũ và phân công. Bản nháp tiến độ Week 6 không được viết lại thành báo cáo của thí nghiệm mới.
- Hướng dẫn Git và PR: giữ `CONTRIBUTING` và `.github/pull_request_template.md`. Nhánh local là `experiment/m1-lowercase`; chưa commit, push, merge hoặc tạo PR trong lượt này.

Tiếng Việt theo mục 10 của STE_POLICY_VI. Tiếng Anh mới mang nhãn `STE-INSPIRED`, không tuyên bố tuân thủ đầy đủ tiêu chuẩn.

## Kiểm thực nghiệm và tương thích

- Đã kiểm 12 hash nguồn DATA_SPEC §2/§13.1 trước khi nạp Train. Giữ đủ 14.284 dòng và bốn manifest gốc.
- Live preprocessing của toàn bộ Train gốc khớp cache đã ghim. Không đổi v2, tone table hoặc segmentation resources.
- A tái hiện chính xác Macro-F1 lịch sử trên hai manifest năm fold. Hai cấu hình đều fit mới trong từng fitting partition, không có reuse vocabulary hoặc hệ số giữa A/B.
- A refit tái hiện chính xác xác suất bundle đã bàn giao trên 18 view câu tự viết. Bundle qua kiểm hash trước/sau, manifest bytes không đổi. Không tạo bundle B.
- Dự đoán OOF ở `artifacts/experiments/m1_lowercase_v1/private/`; file `.npy` không chứa object, dùng `allow_pickle=False`, hash nằm trong từng JSON manifest. Không đưa chúng hoặc corpus lên Git. Các câu và dự đoán minh họa trong báo cáo do người dùng cung cấp hoặc tự viết, không lấy từ corpus.
- Registry `reproducibility/runs.json`, bảng classical lịch sử, dữ liệu, manifest, cache và bundle đã bàn giao không có thay đổi trong Git diff.

## Kiểm code và phần còn lại

- `python -m ruff check .`: đạt.
- `python -m mypy src`: đạt, 64 source files.
- Bộ tập trung M1: 18 passed.
- `python -m pytest -q`: 350 passed, 3 skipped, 121,53 giây, exit 0. Có diagnostic PyJNIus/JVM Windows đã ghi trong D05; diagnostic không làm suite thất bại.
- `python -I scripts/validate_docs.py .`: đạt trong lượt rà tài liệu. Số kiểm cuối ghi trong phản hồi bàn giao sau khi hoàn tất hồ sơ này.
- `git diff --check`: đạt trong lượt rà.

Không có xung đột mới giữa thí nghiệm và recipe canonical: D-78 giới hạn khác biệt ở opt-in, ngoài lịch sử baseline đã công bố. Lượt bổ sung cùng ngày đã tính khoảng phân vị 95% cho Macro-F1 và SPAM-1 từ OOF đã kiểm hash, với 2.000 paired product-group bootstrap, seed 2026. Hai khoảng Macro-F1 group CV đều chứa 0. Giữ baseline; chưa có kiểm định ưu thế xác nhận hoặc định dạng export B. Người phụ trách tiếp theo là Huy. Thay preprocessing hoặc tích hợp B cần phạm vi riêng. Không mở Dev/Test, không thay việc của Minh hoặc tự đóng gate nhóm.

Đã rà lại 45 Markdown theo dõi bởi Git và hai Markdown mới khi bổ sung khoảng tin cậy. Cập nhật báo cáo, PROJECT_STATUS, ROADMAP, mục lục reproducibility, D-78, changelog và STE_AUDIT. Các tài liệu khác còn phù hợp. Giữ JSON validation gốc như snapshot của lượt trước. Kiểm sau bổ sung: Ruff/mypy đạt, pytest 350 passed và 3 skipped trong 82,54 giây, exit 0. Không đổi source huấn luyện, xác suất OOF, bundle hoặc registry cũ.

## Danh sách tệp của lượt thay đổi

Tệp mới:

- `configs/experiments/m1_lowercase_v1.yaml`
- `configs/experiments/m1_lowercase_bootstrap_v1.yaml`
- `src/reviewtrust/training/lowercase.py`
- `scripts/run_m1_lowercase.py`
- `scripts/analyze_m1_lowercase.py`
- `tests/test_m1_lowercase.py`
- `docs/M1_LOWERCASE_EXPERIMENT_VI.md`
- `reproducibility/metrics/m1_lowercase_v1.json`
- `reproducibility/metrics/m1_lowercase_bootstrap_v1.json`
- `reproducibility/experiments/m1_lowercase_review.md`
- `reproducibility/experiments/m1_lowercase_validation.json`

Tệp đã sửa:

- `src/reviewtrust/features/tfidf.py`
- `src/reviewtrust/models/classical.py`
- `src/reviewtrust/models/classical_bundle.py`
- `README.md`
- `CHANGELOG.md`
- `docs/ML_SPEC.md`
- `docs/IMPLEMENTATION_PLAN.md`
- `docs/PREPROCESSING_VI.md`
- `docs/PROJECT_STATUS.md`
- `docs/ROADMAP.md`
- `docs/WEEK6_HUY_VI.md`
- `docs/writing/STE_AUDIT.md`
- `models/README.md`
- `reproducibility/README.md`
- `reproducibility/decisions.md`

Artifact local bị Git bỏ qua: thư mục `artifacts/experiments/m1_lowercase_v1/`, gồm summary, snapshot YAML/JSON và tám mảng xác suất OOF. Không có trọng số mới được lưu. Các script tạm tạo bảng và kiểm đối chiếu đã xóa sau khi dùng.
