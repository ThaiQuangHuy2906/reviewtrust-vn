# Trạng thái triển khai VietTrust

**Phiên bản hợp đồng:** 4.2.0 · **Ngày đối chiếu:** 09/11/2026 · **Nhánh baseline của Minh:** `feature/reviewinsight-baselines`.

**Goal 1 ReviewInsight — hoàn thành local ngày 09/11 (D-70):** B07 có IB, khai thác Train, lexicon đã rà đủ 1.136 mục, luật I0 và bảng Dev; B08 có TF-IDF + 30 LR, chọn C/τ đúng lưới và đủ metric. Pair micro-F1 IB/I0/I1 là 0,242120 / 0,601036 / 0,711554. [Danh mục file](../reproducibility/insight/README.md) giúp đọc hiểu và kiểm lại; [hồ sơ](../reproducibility/insight/README.md) giữ nguồn, quyết định, version/hash và bằng chứng chạy. Không còn bước xác nhận riêng trong Goal 1. A03, N14, G0/G1, CI và publication theo phạm vi riêng.

**Rà lại toàn bộ Goal 1 (D-69/D-70):** đã sửa snapshot, metadata C thắng, schema YAML và kiểm convergence; config v4 ghim hash lexicon, run v4 giữ đủ ledger/dependency/code và hash dự đoán. Các sửa không đổi term, nhãn, quy tắc hoặc điểm Dev. Hướng dẫn hiện hành tập trung vào cách nhận biết và kiểm mỗi task.

**Giới hạn khi thử câu:** I1 dự đoán dư nhãn trên hai câu tự viết; điểm Dev không bảo đảm từng câu đúng. [Danh mục file Goal 1](../reproducibility/insight/README.md) ghi giới hạn này và cách giữ UTF-8 khi thử qua PowerShell. Không đổi cấu hình để khớp các câu minh họa.

**D05 đã triển khai và kiểm local:** Minh hoàn thiện tiền xử lý v2, tài nguyên Java ghim hash và cache riêng tư 23.181 dòng. [Hồ sơ D05](../reproducibility/d05/README.md) ghi từng nhóm kiểm và giới hạn. Lượt này chưa push, chưa có CI hoặc merge. Không tự đóng G0/G1 hoặc công việc khác.

**Rà soát D05 ngày 07/11:** đã sửa kiểm cấu hình thiếu hash/thứ tự xử lý, cache bảng thanh điệu cũ, đường dùng bảng theo cấu hình đã chọn và đường dẫn khi chuyển cây artifact (D-65). Kết quả mới nằm trong `reproducibility/d05/review_validation.json`; giữ snapshot kiểm ngày 06/11 và cache thật. Việc khác và gate của nhóm không đổi.

**Sửa Unicode D-66 trong lượt demo ngày 07/11:** test trực tiếp phát hiện emoji hỏng sau Java. Đã sửa bridge UTF-8 và tạo lại cache bằng `segmenter_v2`. Kiểm Unicode trên 37.465 trường đạt; cache cũ được lưu riêng trong archive. Bằng chứng hiện hành ở `unicode_cache_validation.json`, `unicode_integrity_check.json` và `demo_validation.json` trong hồ sơ D05; các kết quả D-65 phía trên là lịch sử trước sửa Unicode. [Hướng dẫn tiền xử lý](PREPROCESSING_VI.md) có các lệnh tự thử.

**Minh xác nhận D05 hoàn thành ngày 07/11:** lượt rà cuối chưa phát hiện lỗi nghiêm trọng mới trong phạm vi đã kiểm. Wheel đã build, cài tách biệt và chạy Java/cache với config tường minh; cache có đúng tập khóa của ba split, cache Unicode cũ bị từ chối. Bằng chứng ở `final_artifact_audit.json` và `final_validation.json` trong hồ sơ D05. Đây vẫn là nghiệm thu local, chưa có CI hoặc merge cho D05. Chẩn đoán JVM Windows và việc thiếu fold file trước CV giữ giới hạn đã ghi.

**Huy đã hoàn thành phần việc Week 5 và kết quả đã được merge vào `main`:** D03, D04, phần bắt đầu B01, quyết định D-38 cùng nhóm, kiểm Kaggle và vòng thử Label Studio. [PR #85](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/85) đã merge tại commit `b2e53a4` theo yêu cầu của Huy. Hai workflow `ci` và `docs` trên commit merge đều thành công. Bằng chứng commit, merge và CI nằm trong [delivery.json](../reproducibility/week5/delivery.json). Chưa xác nhận G0/G1 của nhóm.

Tài liệu này tổng hợp trạng thái và bằng chứng. Các quy tắc kỹ thuật vẫn do [PROJECT_SPEC](PROJECT_SPEC.md), [DATA_SPEC](DATA_SPEC.md), [ML_SPEC](ML_SPEC.md) và [SYSTEM_SPEC](SYSTEM_SPEC.md) quy định. Phân công và điều kiện xong nằm trong [ROADMAP](ROADMAP.md); lịch theo từng người nằm ở [IMPLEMENTATION_PLAN mục 9.2](IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).

**Quy trình từ 02/11/2026 (D-63):** Huy yêu cầu bỏ đầu việc quản trị GitHub và yêu cầu cấu hình required checks. Các việc này đã được gỡ khỏi lịch và phần còn chờ; issue quản trị #14 đã đóng với lý do `not_planned`. CI vẫn chạy; quy trình hiện hành nằm trong [CONTRIBUTING mục 2–3](../CONTRIBUTING.md#2-nhánh-và-commit). Phần triển khai Week 6 và G0/G1 giữ nguyên trạng thái đã ghi.

## 1. Kết quả đã có

| Việc | Trạng thái tại ngày đối chiếu | Bằng chứng và giới hạn |
|---|---|---|
| Week 4 của Huy | Hoàn thành theo xác nhận của Huy | D01, D13, phần chung A01; D14 Mở rộng đã chạy. D-57 ghi phạm vi hoàn thành của Huy |
| D02 — Khung package và CI | Đã ghi nhận hoàn thành qua PR #81 ngày 30/10/2026 | ROADMAP ghi CI trên `main` ở commit `a306ee61`. CI cho kết quả Week 5 được ghi riêng theo commit bàn giao |
| D03 — Loader và nhóm sản phẩm | Hoàn thành kiểm local | Hash nguồn, schema, số tổng hợp và test dữ liệu thật qua. Giữ văn bản gốc, dòng, nhãn và chia tập |
| D04 — Bốn fold manifest | Hoàn thành kiểm local | Tái lập hai lần vào thư mục tạm; bốn hash và supports khớp. Manifest gốc và `folds.md` giữ nguyên byte |
| B01 — Hàm đánh giá | Đạt phần bắt đầu của Week 5 | Đã có metric phân loại, xác suất, cặp và khía cạnh. Calibration, bootstrap, Holm, Wilson và evidence hit còn thuộc phần Week 6 |
| B07 — IB, khai thác lexicon và luật I0 | Hoàn thành local ngày 09/11 theo D-70 | Có ledger 1.136 quyết định, lexicon_v3/hash, IB/I0 Dev và test; xem hồ sơ Goal 1 |
| B08 — I1 | Hoàn thành local ngày 09/11 | C=2, τ=0,3; bảng chín cấu hình và metric trong `reproducibility/metrics/insight_dev.json`; kiểm Train-only và convergence qua |
| D-38 — Hợp đồng tiền xử lý | Nhóm đã chốt `project_light_v2` | D05 đã triển khai quyết định này. Không đổi dữ liệu thô hoặc nhóm D-23 |
| D05 — Tiền xử lý dùng chung | Đã triển khai và kiểm local ngày 06/11 | Module text, Java thật, cache v2 và ba tokenizer ghim revision đã được kiểm. Cache chỉ gồm ViSpamReviews Train và UIT Train/Dev. Bằng chứng trong `reproducibility/d05/` |
| Label Studio — Vòng thử của Huy | Hoàn thành kiểm công cụ | Export từ UI nhập lại đủ năm câu tự viết, gồm emoji, NFD, nhiều cặp và kết quả rỗng. Không phải nhãn corpus hoặc kết quả hiệu chỉnh A03 |
| Label Studio — Giao diện gọn D-60 | Đã tạo và kiểm preview/tương tác | Bundle `week5_compact.SV1` dùng cùng `guided_v2`. Chưa có xác nhận Huy đã dán giao diện này vào project đang dùng |
| Kaggle — GPU, Internet và notebook riêng tư | Đã qua theo bằng chứng và xác nhận của Huy | Python 3.13.15, PyTorch 2.11.0+cu128, Tesla T4; CUDA, phép tính GPU và HTTPS đều qua. Huy xác nhận Save/Stop và Private ngày 01/11/2026. Trợ lý chưa kiểm trực tiếp tài khoản; tương thích phụ thuộc dự án còn kiểm ở N01 |
| Commit/push, PR và merge của Week 5 | Đã tích hợp vào `main` theo yêu cầu Huy | PR #85 đã merge tại `b2e53a4`. Nội dung commit merge khớp nhánh đã kiểm; `ci` và `docs` của commit merge đều thành công. Hồ sơ bàn giao phân biệt CI của commit triển khai, PR và `main` |

Bằng chứng tổng hợp nằm trong [checklist Week 5](../reproducibility/week5/README.md), [validation.json](../reproducibility/week5/validation.json) và [annotation_smoke.json](../reproducibility/week5/annotation_smoke.json). Các tệp JSON chỉ chứa trạng thái, hash và số tổng hợp.

## 2. Việc còn lại và chủ sở hữu

| Phần còn lại | Người hoặc phạm vi | Thời điểm và phụ thuộc |
|---|---|---|
| Áp dụng XML giao diện gọn | Huy, nếu chưa áp dụng | Là cải tiến bổ sung. Giữ năm task và annotation đã xong; không import hoặc gán lại |
| Hoàn tất B01; B02, B03; D06; N01, N02 | Huy, Week 6 | Theo điều kiện và thứ tự của kế hoạch; các bước chạy mô hình phải qua gate tương ứng |
| D07 | Huy, Week 6 nếu kịp hoặc Week 7 | Cần D05 và tokenizer ở revision đã ghim |
| Bàn giao Git của D05 | Minh, khi có yêu cầu | Code và tài liệu đang ở nhánh local. Chưa push, CI hoặc merge |
| Các việc ứng dụng còn lại của Week 6 và N14 | Minh | Theo thứ tự và gate của kế hoạch; ngoài phạm vi Goal 1 |
| Bốn fold manifest riêng tư thiếu trên máy này | Huy/nhóm quản lý dữ liệu | Khôi phục bản đúng hash trước CV. D05 không tái tạo manifest và không thay D-23 |
| A03; bắt đầu A04; B06 | Theo phân công nhóm; Huy tổng hợp A03 | A03 gán 50 bình luận UIT Train và kiểm với nhãn gốc. Năm câu thử công cụ không thay vòng này; baseline không đóng A03 |

## 3. Các mốc chưa được xác nhận hoàn thành

- Chưa hoàn tất toàn bộ B01; chưa có bảng kết quả mô hình VietTrust từ đợt Week 5 này.
- Chưa xác nhận G0 hoặc G1 của nhóm đã đạt. Hoàn thành Week 5 của một người không tự đóng gate của nhóm.
- Chưa dùng nhãn ViSpamReviews Dev/Test hoặc UIT Test trong các kiểm dữ liệu thật Week 5. Các đường có nhãn held-out được kiểm bằng dữ liệu giả và trạng thái gate giả lập.
- Chưa gán nhãn corpus cho A03–A06 trong lượt thử công cụ của Huy. Hướng dẫn gán nhãn vẫn là bản 3.3.0.
- Chưa kiểm tương thích wheel/phụ thuộc dự án trên Kaggle. Wheel đã ghi trong bằng chứng được build trước D-59/D-60.
- Chưa xác minh giao diện gọn trên project đã đăng nhập của Huy; preview tách biệt chỉ dùng câu tự viết.

## 4. Hướng dẫn dùng lại

- [Mở/dừng Label Studio bằng CMD trong VS Code](annotation/CHAY_LABEL_STUDIO_VI.md).
- [Tạo bundle, export/import nhãn và điều kiện mở tập](annotation/CONG_CU_GAN_NHAN.md).
- [Quy tắc gán nhãn hiện hành](annotation/HUONG_DAN_GAN_NHAN.md).
- [Tái kiểm Kaggle GPU/Internet](KAGGLE_SETUP_VI.md).
- [Dùng tiền xử lý và cache D05 trên máy/Kaggle](PREPROCESSING_VI.md).
- [Chạy baseline ReviewInsight và rà lexicon](../reproducibility/insight/README.md).

## 5. Cách đọc tài liệu có ngày cũ

Giữ ngày của hợp đồng 4.2.0, nguồn dữ liệu, lần thu thập, kết quả kiểm và bản đề cương đã phát hành. Ngày đồng bộ trạng thái không thay ngày tạo bằng chứng. Các ghi chú rollback ngày 26/10 mô tả thời điểm đó; D02/A02 và D03/D04 đã có bằng chứng mới như mục 1.

Các mục cũ trong CHANGELOG, sổ quyết định, audit STE và `docs/history/` là lịch sử. Không dùng số test hoặc trạng thái chờ ở các mục cũ làm kết luận cho checkout hiện tại. Đợt đồng bộ này được ghi riêng trong [DOC_SYNC.md](../reproducibility/week5/DOC_SYNC.md).

`validation.json` và `doc_sync_validation.json` giữ snapshot kiểm local trước bàn giao. Trạng thái commit/push, merge và CI mới hơn nằm trong `delivery.json`; không viết lại snapshot cũ để làm bằng chứng mới.

## 6. Đối chiếu trước Week 6 — chỉ phần của Huy

**Kết luận đối chiếu 01/11/2026:** không còn đầu việc bắt buộc thuộc Week 5 của Huy chưa hoàn thành theo lịch hiện hành ở IMPLEMENTATION_PLAN mục 9.2. D03/D04 và phần bắt đầu B01 đã qua kiểm; D-38 đã chốt; vòng công cụ Label Studio, Kaggle GPU/HTTPS và xác nhận notebook Private đã đủ trong phạm vi đã ghi. PR #85/#86 đã tích hợp kết quả; CI `ci` và `docs` trên `main` ở `665e725` đều thành công.

- XML gọn trên project đã đăng nhập vẫn chưa được trợ lý quan sát. Đây là cải tiến tùy chọn, không yêu cầu gán lại năm câu và không phải việc còn thiếu để đóng Week 5.
- D06, hoàn tất B01, B02/B03, N01/N02, A03 và phần chung A04/B06 thuộc Week 6. D07 có thể sang Week 7. Các việc này giữ điều kiện và thứ tự trong kế hoạch; đóng Week 5 cá nhân không tự đóng G0/G1.
- Khi bắt đầu Week 6, đối chiếu phụ thuộc D05 theo hợp đồng v2 và các gate của từng việc. Quy trình cộng tác hiện hành theo D-63 không có đầu việc xác minh cấu hình GitHub.

Đợt rà soát tài liệu trước khi chuyển tuần được ghi tại [DOC_SYNC mục 6](../reproducibility/week5/DOC_SYNC.md#6-rà-soát-trước-week-6-d-62). Theo AGENTS, trước khi đóng việc hoặc chuyển task/tuần/mốc tiếp theo, phải rà soát toàn bộ Markdown và đồng bộ các tài liệu bị ảnh hưởng.
