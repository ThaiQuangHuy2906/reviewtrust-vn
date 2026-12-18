# Các file cần xem — Goal 1

B07/B08 đã merge qua [PR #90](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/90) ngày 09/11/2026 tại `0bd2fc6`, với hai check `test` và `validate` thành công. Các JSON kiểm local bên dưới giữ nguyên snapshot trước bàn giao. D-77 ghi tích hợp với nhánh Huy. Mở các file sau để kiểm:

| Phần | File |
|---|---|
| Chạy baseline | [scripts/run_insight_baselines.py](../../scripts/run_insight_baselines.py) |
| Kết quả IB/I0/I1 và chín cấu hình I1 | [insight_dev.json](../metrics/insight_dev.json) |
| Tham số chạy | [baselines_v4.yaml](../../configs/insight/baselines_v4.yaml) |
| IB, khai thác term và luật I0 | [lexicon.py](../../src/reviewtrust/insight/lexicon.py) |
| Lexicon đã rà | [lexicon_v1.yaml](../../configs/insight/lexicon_v1.yaml) |
| Quyết định giữ/bỏ | `artifacts/insight/lexicon_review_v2/decisions.tsv` (riêng tư) |
| I1 và chọn C/τ | [i1.py](../../src/reviewtrust/insight/i1.py) |
| Hai nhánh TF-IDF | [tfidf.py](../../src/reviewtrust/features/tfidf.py) |
| Metric | [evaluation.py](../../src/reviewtrust/insight/evaluation.py) |
| Test logic | [test_insight_baselines.py](../../tests/test_insight_baselines.py) |

Kiểm lại kết quả đã lưu: `.venv/Scripts/python.exe -X utf8 scripts/check_insight_goal1.py --task all`.
Kết quả kiểm local nằm trong `validation.json` và `goal1_acceptance_check.json`. Corpus, dự đoán và snapshot lịch sử giữ riêng trong `artifacts/insight/`.

Khi thử câu tiếng Việt bằng PowerShell qua pipe, chạy `$OutputEncoding = [System.Text.UTF8Encoding]::new($false)` trước đoạn lệnh. Nếu evidence có dấu `?` thay dấu tiếng Việt, đầu vào đã hỏng; `python -X utf8` không khôi phục được dấu.

Giới hạn đã quan sát trên hai câu tự viết: I0 trả đúng `Pin tốt nhưng camera tệ.` và `Pin tệ.`; I1 dự đoán dư khía cạnh và cực tính ở cả hai câu. I1 quyết định 30 nhãn độc lập trên toàn review, không gắn riêng từng từ cảm xúc với khía cạnh. Điểm Dev tổng hợp không bảo đảm từng câu đúng. Giữ cấu hình đã đăng ký, không sửa ngưỡng để khớp hai ví dụ.

Hoàn thành Goal 1 nghĩa là hoàn thành baseline B07/B08 và bảng Dev. N14 (chọn evidence cho I1), lưu mô hình phục vụ, I2, chọn runtime, Test và gate nhóm thuộc các task sau trong [kế hoạch](../../docs/IMPLEMENTATION_PLAN.md).

**Sửa F2 tại D-82:** `InsightPair.score=1.0` cho mỗi I0 rule hit theo hợp đồng.
Polarity sum chỉ quyết định cực tính; pair, thứ tự và evidence offsets giữ nguyên.
Lexicon và bảng Dev cũ không đổi. [Kiểm D-82](../experiments/d82_validation.json) và [nghiên cứu M1 tổng hợp](../../docs/reports/M1_CASE_STUDY_VI.md) giữ bằng chứng riêng.
Trạng thái tích hợp runtime/API theo [PROJECT_STATUS](../../docs/PROJECT_STATUS.md).
