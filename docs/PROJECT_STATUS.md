# Trạng thái triển khai VietTrust

**B?n giao GitHub, D-83:** Huy ?? cho ph?p commit/push branch `experiment/m1-lowercase`. [G?i v? h??ng d?n g?i Minh](MINH_C_NONE_HANDOFF_VI.md) c? l?nh ki?m bundle, reference s?u c?u t? vi?t v? m?u k?t qu? c?n tr?. CI c?a branch theo GitHub; k?t qu? local kh?ng thay ki?m API/web c?a Minh.

**D-82, 11/11:** ?? s?a ki?m hash/ghi output c?a facts CLI v? score rule hit I0. [H??ng d?n ki?m t?ch h?p C_none](M1_CANDIDATE_INTEGRATION_VI.md) ghi bundle experimental ri?ng, b?ng ch?ng v? checklist API/web c?n ch?. D-81 gi? nguy?n snapshot; G1 v? model production ch?a ??i.

**Phiên bản hợp đồng:** 4.2.0 · **Ngày đối chiếu:** 11/11/2026 · **Nhánh Week 6 của Huy:** `feature/week-six-reviewguard`.

**Kết quả D-81:** đã chạy 64/64 fold fit và 24 khoảng bootstrap trên Train, không
fit toàn Train thêm. [Báo cáo ngắn](reports/M1_CASE_WEIGHT_REPORT_VI.md) và
[bảng đầy đủ](reports/M1_CASE_WEIGHT_TABLES_VI.md) ghi kết quả theo bốn regime.
C_none/C_balanced ổn định case trên các view đã đo; balanced đổi recall lấy nhiều
false alarm hơn và xác suất kém hơn. Chưa chọn production. 406 test local qua,
3 skip do thiếu tokenizer; [biên bản](../reproducibility/experiments/m1_case_weight_review.md)
ghi checks và giới hạn. Nhánh nghiên cứu là `experiment/m1-lowercase`, chưa commit.

**Triển khai D-81, 11/11:** đã tái hiện và sửa lỗi tương thích exporter M1; recipe không hỗ trợ bị từ chối trước khi tạo output. Contract experimental có schema riêng và adapter raw dùng chung. [Hướng dẫn nghiên cứu 2×2](M1_CASE_WEIGHT_EXPERIMENT_VI.md) ghi bốn recipe, đối chứng, giới hạn 64 fold fit và lệnh CMD. [Audit trước sửa](../reproducibility/reviews/baseline_2026_11_11.md) có coverage theo file và hai phát hiện ngoài phạm vi còn chờ: score I0 ở ranh giới runtime (Minh), công cụ tái dựng dữ liệu lịch sử (Huy/Minh). Chưa thay bundle A, chọn production hoặc kiểm API ngoài checkout. G1 và owner giữ nguyên; kết quả local không thay nghiệm thu nhóm hoặc CI.

**Lịch sử D-80, 11/11:** [báo cáo và hướng nâng cấp](REVIEW_AND_UPGRADE_PLAN_VI.md) là snapshot trước D-81. D-80 đã xóa 2.254 file tạm, 53.780.250 byte. D-81 không xóa thêm file và bảo toàn công việc chưa commit, bundle, PDF cùng bằng chứng cũ. Trạng thái sửa lỗi và nghiên cứu hiện hành theo D-81 ở trên.

**Thí nghiệm M1 D-78/D-79, 11/11:** đã chạy local bốn manifest Train, cố định C=2 theo bundle, so A giữ case, B lowercase tại TF-IDF và C lowercase nhánh word trước tone/segmentation. [Báo cáo gửi người kiểm thử](reports/M1_CASE_REPORT_VI.md) giải thích hai ảnh khác cả từ ngữ; [báo cáo kỹ thuật](M1_LOWERCASE_EXPERIMENT_VI.md) giữ từng lớp, confusion matrix, stress OOF và khoảng bất định. C không đổi xác suất trong các phép biến đổi case đã kiểm, nhưng khoảng Macro-F1 C−B còn chứa 0 và F1 SPAM-1 gcv5_product thấp hơn A. Giữ bundle A; ưu tiên C làm ứng viên experimental. Huy và người tích hợp còn quyết định chính sách case trước một thay đổi bundle riêng có metadata phiên bản và kiểm round-trip. Chưa có bundle B/C, CI, commit/push hoặc triển khai của thí nghiệm; không đổi G0/G1 hoặc việc của Minh.
**Goal 1 ReviewInsight — đã merge ngày 09/11 (D-70):** [PR #90](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/90) vào `main` tại `0bd2fc6`; hai check `test` và `validate` thành công. B07 có IB, khai thác Train, lexicon đã rà đủ 1.136 mục, luật I0 và bảng Dev; B08 có TF-IDF + 30 LR, chọn C/τ đúng lưới và đủ metric. Pair micro-F1 IB/I0/I1 là 0,242120 / 0,601036 / 0,711554. [Hồ sơ Goal 1](../reproducibility/insight/README.md) giữ nguồn, quyết định, version/hash và bằng chứng chạy. N14, G0/G1, lựa chọn runtime và Test theo phạm vi riêng.

**Rà lại toàn bộ Goal 1 (D-69/D-70):** đã sửa snapshot, metadata C thắng, schema YAML và kiểm convergence; config v4 ghim hash lexicon, run v4 giữ đủ ledger/dependency/code và hash dự đoán. Các sửa không đổi term, nhãn, quy tắc hoặc điểm Dev. Hướng dẫn hiện hành tập trung vào cách nhận biết và kiểm mỗi task.

**Giới hạn khi thử câu:** I1 dự đoán dư nhãn trên hai câu tự viết; điểm Dev không bảo đảm từng câu đúng. [Danh mục file Goal 1](../reproducibility/insight/README.md) ghi giới hạn này và cách giữ UTF-8 khi thử qua PowerShell. Không đổi cấu hình để khớp các câu minh họa.

**D05 đã tích hợp:** [PR #89](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/89) đã merge vào `main` tại `51359d9` ngày 07/11/2026. Hai check `test` và `validate` trên commit merge thành công. [Hồ sơ D05](../reproducibility/d05/README.md) giữ các snapshot local trước bàn giao; các trường chưa push/CI/merge trong snapshot mô tả thời điểm đó.

**Week 6 của Huy có bằng chứng thực hiện (D-72 đến D-76):** môi trường đã cài theo lock; cache D05 tái lập trên máy Huy có 23.181 dòng, đúng hash đã đăng ký. Đã bổ sung B01, code CV cổ điển, code neural/timing và công cụ A03. EDA có tám hình tổng hợp đã kiểm trực quan. [Bằng chứng G0 local](../reproducibility/week6/g0_evidence.json) ghi đủ kiểm nguồn, fold và EDA trước khi chạy baseline; chưa tuyên bố nhóm đã ký nghiệm thu G0/G1. [Checklist Week 6](../reproducibility/week6/README.md) giữ phạm vi; `synchronization_delivery` trong [validation.json](../reproducibility/week6/validation.json) ghi trạng thái bàn giao mới nhất. Snapshot kiểm cũ giữ nguyên theo ngày.

**Bàn giao nhánh Huy ngày 10/11:** `feature/week-six-reviewguard` đã push, tích hợp phần Minh và qua cả `ci`/`docs` tại `7ab0d28` và `204ad89`. CI có 332 test qua, 1 bỏ qua và 11 loại theo marker; kiểm local đầy đủ có 341 qua, 3 bỏ qua. Huy đã yêu cầu merge vào `main`; [PR #91](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/91) ghi trạng thái merge, commit và kiểm CI tương ứng. Snapshot JSON cũ giữ trạng thái tại lúc kiểm, không thay lịch sử PR. Lần CI đầu thiếu Matplotlib đã được sửa bằng extra `eda` có pin; giữ cả run lỗi và run thành công trong hồ sơ. Lệnh dọn D-77 từng bị chặn; hiện trạng và phần dọn thực sự ngày 11/11 nằm trong hồ sơ D-80. Không tính dung lượng kiểm kê lịch sử là dung lượng xóa của lượt mới.

**Rà soát D05 ngày 07/11:** đã sửa kiểm cấu hình thiếu hash/thứ tự xử lý, cache bảng thanh điệu cũ, đường dùng bảng theo cấu hình đã chọn và đường dẫn khi chuyển cây artifact (D-65). Kết quả mới nằm trong `reproducibility/d05/review_validation.json`; giữ snapshot kiểm ngày 06/11 và cache thật. Việc khác và gate của nhóm không đổi.

**Sửa Unicode D-66 trong lượt demo ngày 07/11:** test trực tiếp phát hiện emoji hỏng sau Java. Đã sửa bridge UTF-8 và tạo lại cache bằng `segmenter_v2`. Kiểm Unicode trên 37.465 trường đạt; cache cũ được lưu riêng trong archive. Bằng chứng hiện hành ở `unicode_cache_validation.json`, `unicode_integrity_check.json` và `demo_validation.json` trong hồ sơ D05; các kết quả D-65 phía trên là lịch sử trước sửa Unicode. [Hướng dẫn tiền xử lý](PREPROCESSING_VI.md) có các lệnh tự thử.

**Minh xác nhận D05 hoàn thành ngày 07/11:** wheel, Java/cache và cache Unicode cũ có kiểm local trong `final_artifact_audit.json` và `final_validation.json`. Bằng chứng Git mới hơn là PR #89 phía trên. Máy Minh thiếu bốn fold trong lượt D05; máy Huy có đủ bốn tệp đúng hash. D-73 sửa hai ranh giới đường dẫn Unicode trên máy Huy, giữ nguyên pin và đầu ra cache.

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
| B01 — Hàm đánh giá | Đã bổ sung và kiểm local trong Week 6 | Calibration, bootstrap theo cụm, Holm, Wilson và evidence hit có regression bằng dữ liệu giả. Không fit temperature trên Dev thật |
| B07 — IB, khai thác lexicon và luật I0 | Đã merge qua PR #90 ngày 09/11 | Có ledger 1.136 quyết định, lexicon_v3/hash, IB/I0 Dev và test; xem hồ sơ Goal 1 |
| B08 — I1 | Đã merge qua PR #90 ngày 09/11 | C=2, τ=0,3; bảng chín cấu hình và metric trong `reproducibility/metrics/insight_dev.json`; kiểm Train-only và convergence qua |
| D-38 — Hợp đồng tiền xử lý | Nhóm đã chốt `project_light_v2` | D05 đã triển khai quyết định này. Không đổi dữ liệu thô hoặc nhóm D-23 |
| D05 — Tiền xử lý dùng chung | Đã merge qua PR #89 | Cache trên máy Huy tái lập đúng hash ở `reproducibility/week6/cache_validation.json`; giữ nguyên ba split cho phép |
| D06 — EDA Train | Đã tạo và kiểm trực quan local | Tám hình tổng hợp trong `docs/figures/`; notebook sạch output. N-gram lọc Eval/Anchor; không lưu ví dụ thô |
| B02/B03 — Baseline | Đã chạy xong local trên Train | [Bảng CV](../reproducibility/metrics/classical_cv.json): M2w tốt nhất, `C=0.5`; M1c dùng `C=2` của M1. OOF riêng tư; M1 đã fit toàn Train để bàn giao tích hợp |
| N01/N02 — Neural và thời gian | Đã có bằng chứng hoàn tất cả hai theo notebook Huy xuất ngày 07/11 | N01: macro-F1 0,737693 trên một fold M4/PhoBERT. N02: đủ năm epoch timing trên CUDA/Tesla T4; D-75 giữ Target 97 fit với dự toán 39,809 giờ so với khoảng 48,533 giờ còn lại do Huy báo. Chưa chọn backbone hoặc nghiệm thu nhóm. [Bằng chứng](../reproducibility/week6/README.md#n02--timing-cuda-và-ngân-sách-d-75) |
| Hồ sơ gốc N02 | Đã tải và kiểm độc lập gói JSON ngày 07/11 | ZIP 17.419 byte, đủ 12 JSON; năm config/result khớp registry, hash nguồn/fold/config và code. Số đo ZIP khác snapshot notebook cũ; giữ hai nguồn riêng, D-75 ghi đối chiếu. Không cần ZIP checkpoint/cache timing |
| A03 — Hiệu chỉnh gán nhãn | Hoàn tất; Huy xác nhận đã thảo luận khác biệt ngày 07/11 | [Agreement](../reproducibility/agreement.md): F1 với nhãn UIT của SV1 là 0,883721; SV2 là 0,827815. Cả hai đạt ngưỡng 0,7; không cần vòng hai. Giữ nguyên nhãn và số đo |
| A04 — Gán nhãn dev | 10/11: đã nhập lượt SV1 của Huy từ Excel vào project 3/4/5; đủ 84 aspect, 10 type và 168 match | 310 span khớp văn bản gốc; ba JSONL qua importer, giữ nhãn do Huy cung cấp. [D-76](../reproducibility/decisions.md#d-76--import-huys-independently-annotated-a04-workbook) ghi nguồn và kiểm kỹ thuật. Còn SV2, agreement trước thống nhất và bộ adjudicated; chưa đóng A04 chung |
| Label Studio — Vòng thử của Huy | Hoàn thành kiểm công cụ | Export từ UI nhập lại đủ năm câu tự viết, gồm emoji, NFD, nhiều cặp và kết quả rỗng. Không phải nhãn corpus hoặc kết quả hiệu chỉnh A03 |
| Label Studio — Giao diện gọn D-60 | Đã tạo và kiểm preview/tương tác; lượt calib Week 6 đã nhập thành công | Bundle `week5_compact.SV1` dùng cùng `guided_v2`. Chưa xác nhận áp dụng vào project thử Week 5; project calib Week 6 dùng bundle riêng đã kiểm |
| Kaggle — GPU, Internet và notebook riêng tư | Đã qua theo bằng chứng và xác nhận của Huy | Python 3.13.15, PyTorch 2.11.0+cu128, Tesla T4; CUDA, phép tính GPU và HTTPS đều qua. Huy xác nhận Save/Stop và Private ngày 01/11/2026. Trợ lý chưa kiểm trực tiếp tài khoản; tương thích phụ thuộc dự án còn kiểm ở N01 |
| Commit/push, PR và merge của Week 5 | Đã tích hợp vào `main` theo yêu cầu Huy | PR #85 đã merge tại `b2e53a4`. Nội dung commit merge khớp nhánh đã kiểm; `ci` và `docs` của commit merge đều thành công. Hồ sơ bàn giao phân biệt CI của commit triển khai, PR và `main` |

Bằng chứng tổng hợp nằm trong [checklist Week 5](../reproducibility/week5/README.md), [validation.json](../reproducibility/week5/validation.json) và [annotation_smoke.json](../reproducibility/week5/annotation_smoke.json). Các tệp JSON chỉ chứa trạng thái, hash và số tổng hợp.

## 2. Việc còn lại và chủ sở hữu

| Phần còn lại | Người hoặc phạm vi | Thời điểm và phụ thuộc |
|---|---|---|
| Áp dụng XML giao diện gọn cho project thử Week 5 | Huy, nếu chưa áp dụng | Là cải tiến bổ sung. Project calib Week 6 đã dùng bản gọn. Giữ năm task và annotation Week 5; không import hoặc gán lại |
| Tích hợp M1 vào ứng dụng | Huy → Minh, Week 6 | CV và M1 arrays đã có local; Minh tích hợp theo [hướng dẫn Week 6](WEEK6_HUY_VI.md). Arrays đi qua kênh riêng tư; trạng thái Git/CI của code nằm trong `synchronization_delivery` ở hồ sơ kiểm Week 6 |
| D07 | Huy, Week 6 nếu kịp hoặc Week 7 | Cần D05 và tokenizer ở revision đã ghim |
| B04/B05/B11 — API, web và Cloud Run | Minh | Chưa có triển khai hoặc URL được xác nhận. B07/B08 đã merge; N14 và mô hình runtime theo lịch riêng |
| Hoàn tất A04 chung; hoàn thiện và nộp B06 | Hai người, Week 6–7 | A03 và lượt A04 của Huy đã xong. Cần SV2, agreement rồi thống nhất bất đồng theo lịch Week 7. Báo cáo đã bổ sung kết quả Minh từ PR #90; chưa có xác nhận đã nộp |

## 3. Các mốc chưa được xác nhận hoàn thành

- B01 đã có triển khai local; kết quả baseline Train, một fold neural smoke và năm số đo N02 đã có. Chưa có vòng chọn neural hoặc số Test.
- G0 đã có bằng chứng kỹ thuật local; chưa ghi nhận ký nghiệm thu nhóm. G1 đã có baseline ReviewInsight và năm số đo Kaggle; còn API/web, URL ứng dụng và nghiệm thu nhóm.
- Chưa dùng nhãn ViSpamReviews Dev/Test hoặc UIT Test trong các kiểm dữ liệu thật Week 5. Các đường có nhãn held-out được kiểm bằng dữ liệu giả và trạng thái gate giả lập.
- A03 hoàn tất theo hai bộ nhãn, điểm agreement và xác nhận đã thảo luận của Huy. Lượt A04 của Huy đã nhập và kiểm kỹ thuật; chưa có bộ SV2 dev để tính agreement hoặc thống nhất. A05/A06 giữ gate và lịch đã đăng ký. Hướng dẫn vẫn là bản 3.3.0.
- N01/N02 và việc giữ JSON gốc N02 đã có bằng chứng. ZIP metadata được kiểm độc lập; giữ riêng snapshot notebook và số đo ZIP mới. Phần kỹ thuật riêng của Huy trong Week 6 đã đủ bằng chứng; trách nhiệm chung A04/B06 và G0/G1 chưa đóng. D07 có thể sang Week 7. Trạng thái commit/push/CI mới nhất nằm trong `synchronization_delivery` ở hồ sơ kiểm Week 6; không suy ra gate nhóm từ bàn giao code.
- Chưa quan sát trực tiếp giao diện gọn trên project thử Week 5. Project calib Week 6 dùng bundle gọn riêng và export đã qua kiểm import.

## 4. Hướng dẫn dùng lại

- [Mở/dừng Label Studio bằng CMD trong VS Code](annotation/CHAY_LABEL_STUDIO_VI.md).
- [Tạo bundle, export/import nhãn và điều kiện mở tập](annotation/CONG_CU_GAN_NHAN.md).
- [Quy tắc gán nhãn hiện hành](annotation/HUONG_DAN_GAN_NHAN.md).
- [Các bước Huy còn phải làm trong Week 6](WEEK6_HUY_VI.md); [tái kiểm Kaggle GPU/Internet](KAGGLE_SETUP_VI.md).
- [Dùng tiền xử lý và cache D05 trên máy/Kaggle](PREPROCESSING_VI.md).
- [Thí nghiệm lowercase M1, kết quả và cách chạy lại bằng CMD](M1_LOWERCASE_EXPERIMENT_VI.md).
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

## Data report publication, 14 November 2026

The [English Data report](reports/data_report/README.md) reflects evidence available on 13 November. The user authorized GitHub publication on a separate branch. Its PDF and source ZIP were checked locally. A04, G0/G1 and later gates retain their existing status; this entry does not confirm submission, deployment or another member's work. Review evidence is in `reproducibility/data_report/review_20261114.json`.
