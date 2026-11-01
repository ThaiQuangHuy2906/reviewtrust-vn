# Đồng bộ tài liệu sau Week 5 của Huy

VietTrust 4.2.0 · 01/11/2026 · D-61 · Hồ sơ đợt đồng bộ và kiểm local trước bàn giao Git. Trạng thái push, merge và CI về sau nằm trong [delivery.json](delivery.json).

## 1. Phạm vi và kết quả cần giữ

- [x] Đối chiếu yêu cầu Week 5 với mã đã có và bằng chứng của Huy.
- [x] Ghi một bản tổng hợp trạng thái tại [PROJECT_STATUS](../../docs/PROJECT_STATUS.md).
- [x] Đồng bộ đặc tả, kế hoạch, hướng dẫn và mô tả thư mục.
- [x] Phân biệt kết quả local, CI/`main`, gate của nhóm và kế hoạch chưa triển khai.
- [x] Áp dụng chính sách viết cho phần tiếng Anh mới và nguyên tắc rõ ràng cho tiếng Việt.
- [x] Kiểm đủ danh mục Markdown, bất biến khoa học và hồ sơ lịch sử.
- [x] Chạy Ruff, mypy, pytest, kiểm tài liệu và `git diff --check`.
- [x] Rà soát độc lập phần tài liệu, xử lý các lỗi xác nhận được.

Kết luận tại lúc kết thúc đợt đồng bộ: D03/D04 đã kiểm local; B01 mới bắt đầu; D-38 chốt v2; vòng công cụ Label Studio và Kaggle GPU/HTTPS của Huy đã qua. Khi đó, bàn giao Git chưa thực hiện. Huy đã yêu cầu push sau đợt này; hồ sơ bàn giao mới được dẫn ở trên. D05, phần còn lại của B01, gán nhãn corpus và G0/G1 vẫn giữ trạng thái chờ phù hợp.

## 2. Danh mục Markdown đã rà soát

Danh mục gồm 34 tệp đã có khi bắt đầu và hai tệp mới của đợt này. “Giữ” nghĩa là đã đối chiếu phạm vi và không cần sửa nội dung. Các tệp lịch sử giữ ngày và kết quả cũ; các tệp đang dùng dẫn tới trạng thái mới khi cần.

| Tệp | Cách xử lý | Nội dung kiểm |
|---|---|---|
| `.github/pull_request_template.md` | Sửa | Lệnh kiểm hiện hành, gate nhãn và trạng thái local/CI |
| `AGENTS.md` | Giữ | Thứ tự thẩm quyền, bảo vệ dữ liệu, ngoại lệ R1 và các lệnh kiểm |
| `CHANGELOG.md` | Thêm mục mới | D-61; không viết lại các mục cũ |
| `CONTRIBUTING.md` | Sửa | Lockfile, môi trường Windows, CI, gate và cách viết |
| `README.md` | Sửa | Trạng thái Week 5, công cụ đã có, bước tiếp theo, clone đúng revision/LF |
| `data/README.md` | Sửa | D04 đã có code; kiểm vào thư mục tạm; dữ liệu Label Studio hiện hành |
| `docs/DATA_SPEC.md` | Sửa trạng thái | D03/D04 đã kiểm; D05 chưa triển khai; giữ số và hash |
| `docs/DELIVERABLES.md` | Sửa trạng thái | Phân biệt kết quả local và năm sản phẩm nộp cuối kỳ |
| `docs/IMPLEMENTATION_PLAN.md` | Sửa | Giao diện đã triển khai, cache v2, A02, lịch ban đầu và lịch theo người |
| `docs/KAGGLE_SETUP_VI.md` | Sửa trạng thái | Bằng chứng GPU/HTTPS; tương thích package chưa kiểm |
| `docs/ML_SPEC.md` | Sửa trạng thái | Metric đã có; chưa có mô hình hoặc bảng kết quả mới |
| `docs/PROJECT_GUIDE_VI.md` | Sửa | Trạng thái Week 5, bố cục đích, liên kết hướng dẫn chạy |
| `docs/PROJECT_SPEC.md` | Sửa trạng thái; thêm quyết định | D-59–D-61; giữ các định nghĩa, RQ và điều kiện gate |
| `docs/PROJECT_STATUS.md` | Tạo mới | Tổng hợp trạng thái, bằng chứng, người phụ trách và việc còn lại |
| `docs/REFERENCES.md` | Thêm ghi chú | Ngày cập nhật triển khai không thay ngày kiểm nguồn |
| `docs/ROADMAP.md` | Sửa | Rollback là lịch sử; cập nhật sau rollback mới là trạng thái hiện hành |
| `docs/SYSTEM_SPEC.md` | Sửa trạng thái/bố cục | Công cụ đã có và phần runtime còn là hợp đồng thiết kế |
| `docs/annotation/CHAY_LABEL_STUDIO_VI.md` | Thêm liên kết trạng thái | Giữ lệnh CMD và thư mục database của Huy |
| `docs/annotation/CONG_CU_GAN_NHAN.md` | Sửa | Vòng UI đã xong; mặc định legacy và tùy chọn guided; hướng dẫn ghi chú |
| `docs/annotation/HUONG_DAN_GAN_NHAN.md` | Thêm ghi chú công cụ | Giữ nguyên quy tắc và phiên bản 3.3.0 |
| `docs/data/DATASET_CARDS.md` | Thêm ghi chú trạng thái | Giữ phiên bản, số liệu và ngày kiểm dữ liệu |
| `docs/data/DATA_UPGRADE_VI.md` | Thêm phạm vi hiện hành | Kết quả ngày 24–25/10 vẫn là lịch sử; không coi là lần chạy mới |
| `docs/history/ADDENDUM_v3.1.0_VI.md` | Giữ nguyên byte | Hồ sơ hợp đồng cũ |
| `docs/history/MERGE_v3.0.0_VI.md` | Giữ nguyên byte | Hồ sơ hợp nhất cũ |
| `docs/history/REVIEW_v2.0.0_VI.md` | Giữ nguyên byte | Hồ sơ rà soát cũ |
| `docs/proposal/README.md` | Giữ nguyên byte | Bản đề cương tuần 3 đã phát hành |
| `docs/writing/IT_TERMINOLOGY.md` | Giữ nguyên byte | Dùng lại thuật ngữ đã có; không tạo nghĩa mới |
| `docs/writing/STE_AUDIT.md` | Thêm mục 15 | Phạm vi D-61, nguồn tiêu chuẩn và giới hạn kiểm |
| `docs/writing/STE_POLICY_VI.md` | Làm rõ phạm vi | STE cho tiếng Anh; nguyên tắc rõ ràng cho tiếng Việt |
| `models/README.md` | Sửa trạng thái | Thư mục dành cho model/bundle tương lai, chưa có model huấn luyện |
| `reproducibility/README.md` | Sửa | Công cụ D04 hiện hành, bằng chứng tuần 4/5, artifact còn là kế hoạch |
| `reproducibility/decisions.md` | Thêm D-61 | Giữ quyết định cũ và các mục thực sự còn chờ |
| `reproducibility/folds.md` | Giữ nguyên byte | Hash fold đã đóng băng |
| `reproducibility/week4/GITHUB_HANDOFF.md` | Thêm phạm vi thời gian | T02 thuộc Minh; ghi nhận ngày 30/10 không phải kiểm GitHub mới |
| `reproducibility/week5/README.md` | Sửa | Vòng UI đã xong; dùng hướng dẫn mở lại; giữ các kết quả kiểm có ngày |
| `reproducibility/week5/DOC_SYNC.md` | Tạo mới | Danh mục và kết quả kiểm của đợt đồng bộ này |

## 3. Những chỗ sửa có chủ đích

- Giữ phiên bản hợp đồng 4.2.0 và ngày 23/10/2026; thêm ngày cập nhật trạng thái 01/11/2026.
- Gỡ các câu mô tả D02/A02/D03/D04 đang chờ làm khỏi phần trạng thái hiện hành. Giữ ghi nhận rollback với ngày cũ.
- Cập nhật bảng module theo chữ ký loader, verifier gate và `save_manifest(..., directory=...)` đã có. Không đổi hành vi code.
- Đồng bộ các đường dẫn cache dự kiến từ `segmented_v1` sang `segmented_v2` theo D-38. D05 vẫn chưa tạo cache.
- Giữ mặc định CLI `pairs_v1`; hướng dẫn tạo lượt aspect mới có tùy chọn `guided_v2` tường minh và tên bundle mới.
- Giữ nguyên source export, JSONL và bundle riêng tư của lượt UI đã xong. Không chạy lại gán nhãn, server hoặc mô hình.
- Sửa khối sơ đồ README/SYSTEM_SPEC để phân biệt bố cục hiện có và bố cục đích. Các fixture, công thức và khối code khoa học của đặc tả được giữ nguyên.
- Ghi rõ ngoại lệ Dev của R1 và kiểm cấu trúc không nhãn theo protocol hiện có; không mở thêm quyền đọc held-out.

## 4. Áp dụng ASD-STE100

Bản local Issue 9 có hash trùng hồ sơ trong [STE_POLICY_VI](../../docs/writing/STE_POLICY_VI.md). Phần sửa tiếng Anh dùng câu ngắn, chủ thể rõ và thuật ngữ nhất quán. Phần tiếng Việt áp dụng nguyên tắc về độ rõ ràng, giữ điều kiện, ngoại lệ và mức bắt buộc. Chỉ ghi `STE-INSPIRED` cho phần viết mới; không tuyên bố tuân thủ đầy đủ.

Chi tiết phạm vi, nguyên tắc đã đối chiếu và các phần loại trừ nằm trong [STE_AUDIT mục 15](../../docs/writing/STE_AUDIT.md#15-đồng-bộ-sau-week-5-của-huy-d-61).

## 5. Kết quả kiểm

| Kiểm | Kết quả |
|---|---|
| Danh mục Markdown | PASS — 34 tệp ban đầu và hai tệp mới đều có trong mục 2; sửa 27 tệp đã có, thêm hai tệp |
| Bốn đặc tả | PASS — giữ tiêu đề, hash, các dòng bảng cũ, công thức và fixture API; chỉ sơ đồ bố cục SYSTEM_SPEC thay theo phạm vi đã ghi |
| Hồ sơ lịch sử | PASS — ba tệp history, đề cương README, danh mục thuật ngữ, AGENTS và `folds.md` giữ nguyên byte; các mục quyết định/changelog/audit cũ giữ nguyên nội dung |
| Quy tắc và dữ liệu gán nhãn | PASS — giữ bản 3.3.0 và quy tắc; hash export/JSONL riêng tư của Huy không đổi |
| Ruff 0.17.3 | PASS |
| mypy 2.4.1 | PASS — 27 tệp nguồn |
| pytest 9.2.0 | PASS — 87 test, 51,01 giây |
| Kiểm tài liệu và whitespace diff | PASS — số kiểm và trạng thái cuối ghi trong tệp bằng chứng bên dưới |
| Review độc lập | Một P2 đã sửa và được kiểm lại; không còn finding xác nhận trong phạm vi review |

Reviewer phát hiện câu rút gọn trong CONTRIBUTING chỉ cấm chạy lại Test để chọn mô hình, chưa giữ trọn lệnh cấm. Đã sửa CONTRIBUTING, mẫu PR và PROJECT_SPEC để yêu cầu mỗi mô hình đã đăng ký chạy trên tập Test tương ứng đúng một lần. Metric và biểu đồ được tính lại từ dự đoán đã lưu, theo ML_SPEC §10.2. Reviewer đã xác minh sửa này.

Chi tiết máy đọc: [doc_sync_validation.json](doc_sync_validation.json). Các kết quả Week 5 trước đợt đồng bộ vẫn được giữ trong `validation.json` và `annotation_smoke.json`.

Giới hạn: không xác minh lại GitHub settings/CI, phiên Kaggle hoặc project Label Studio đã đăng nhập của Huy. Không tuyên bố tuân thủ STE đầy đủ. Không chạy mô hình hoặc gán corpus trong đợt đồng bộ tài liệu.

## 6. Rà soát trước Week 6 (D-62)

**Ngày:** 01/11/2026. **Mốc đối chiếu:** `665e725` trên `main`, sau PR #85/#86. Đây là lượt rà soát mới; mục 1–5 và các JSON kiểm local cũ giữ kết quả của đợt trước.

**Phạm vi:** toàn bộ 36 tệp Markdown được Git theo dõi trong danh mục mục 2; phần việc còn thiếu chỉ xét Huy theo lịch hiện hành. Đã đối chiếu kế hoạch, code và test liên quan D03/D04/B01, hồ sơ vòng UI, kết quả Kaggle và bằng chứng merge. Không bắt đầu nhiệm vụ Week 6, mở nhãn held-out hoặc kiểm thay phần T02 của Minh.

| Vấn đề đã xác nhận | Cách xử lý |
|---|---|
| Dàn ý báo cáo còn dùng `project_light_v1` | Dùng v2 theo D-38 và DATA_SPEC §9.1 |
| Hai bảng trong chỉ mục tuần ghi khác phạm vi Week 5 | Hợp nhất thành một lịch theo người ở IMPLEMENTATION_PLAN §9.2, giữ đủ mã việc ROADMAP; bản cũ còn trong Git |
| Kế hoạch và hướng dẫn tổng quan còn dùng trạng thái chỉ local hoặc chưa kiểm CI trên main | Dẫn bằng chứng PR #85/#86 và CI ở `665e725`; dùng PROJECT_STATUS làm đầu mối |
| Đề xuất Huy hỗ trợ R05 chưa được duyệt nằm cuối lịch đang dùng | Chuyển ghi chú sang D-62 để truy vết; không áp dụng đề xuất, R05 vẫn thuộc Minh |
| Câu lệnh AI yêu cầu mã việc trong tiêu đề PR và cấm đồng bộ docs ngoài danh sách file | Sửa theo D-56 và quy tắc bàn giao mới trong AGENTS |
| Checklist AI bỏ sót ngoại lệ R1/ablation và phân biệt gate gán nhãn với chấm Test | Sửa đúng AGENTS và ML_SPEC; không nới quyền đọc nhãn |
| Hướng dẫn guided lặp quy trình UI cũ và dùng lại tên bundle bất biến | Dẫn về hướng dẫn thao tác hiện hành; dùng tên mới khi thực sự cần tái kiểm; giữ bản cũ |
| Quyền riêng tư notebook chưa có xác nhận | Huy xác nhận Private trong lượt rà soát; ghi rõ nguồn là xác nhận của Huy |

Không có tệp Markdown nào được xác định là hoàn toàn không liên quan. Ba tệp `docs/history/`, hồ sơ đề cương, các quyết định và audit có ngày vẫn cần cho truy vết. Nội dung thừa được xử lý tại các hướng dẫn hiện hành; không xóa lịch sử hoặc kết quả khoa học để rút ngắn tài liệu.

**Kết luận riêng Huy:** đủ điều kiện đóng phạm vi Week 5 theo lịch đã thống nhất. Việc áp dụng XML gọn trên project đã đăng nhập vẫn là tùy chọn chưa được quan sát. Toàn bộ B01, D06, A03 và tương thích phụ thuộc dự án trên Kaggle giữ lịch Week 6. G0/G1 là gate của nhóm, không tự được đóng bởi kết luận cá nhân này.

| Kiểm trên các sửa đổi D-62 | Kết quả |
|---|---|
| Danh mục Markdown | PASS — đủ 36 tệp; một lịch hiện hành theo người, đủ mã việc ROADMAP |
| Ruff; mypy | PASS; PASS trên 27 tệp nguồn |
| pytest | PASS — 87 test, 51,25 giây, gồm hai test dữ liệu riêng |
| `python -I scripts/validate_docs.py .` | PASS — 546 kiểm qua, 0 lỗi |
| `git diff --check` | PASS |
| Bất biến nội dung | PASS — 17 tệp được bảo vệ không đổi; DATA_SPEC, ML_SPEC, SYSTEM_SPEC giữ nguyên, PROJECT_SPEC chỉ thêm dòng đăng ký D-62 |
| Artifact đóng băng và vòng UI | PASS — bốn manifest đều có 14.284 dòng và hash mapping đúng; hash export/JSONL của Huy không đổi |
| Hồ sơ cũ | PASS — giữ nội dung quyết định và audit cũ; không sửa snapshot kiểm trước bàn giao |

Các kết quả ở bảng trên là kiểm local trước bàn giao D-62. Đợt sửa này được bàn giao qua PR từ `docs/week-five-readiness-review`, nối tiếp yêu cầu push/merge Week 5 của Huy; trạng thái Git và CI được đối chiếu riêng theo commit của PR. CI ở `665e725` là bằng chứng của lần merge trước, không thay kết quả kiểm local ở bảng trên. Báo cáo kiểm bất biến riêng tư nằm trong `tmp/week5-readiness-review/`; không chứa văn bản hoặc nhãn từng dòng.

Kiểm tĩnh không chứng minh mọi câu chữ đều hoàn hảo; các giới hạn về tài khoản Kaggle và project Label Studio ở trên vẫn được giữ. Phần tiếng Anh mới dùng `STE-INSPIRED`, phần tiếng Việt áp dụng nguyên tắc rõ ràng theo chính sách của repo.
