# Rà soát Markdown trước bàn giao D05

**Ngày:** 06/11/2026 · **Phạm vi:** 36 tệp Markdown được Git theo dõi tại đầu lượt làm, cộng tài liệu D05 mới.

Đã đọc các đặc tả theo thứ tự quy định. Đã đối chiếu nội dung của các tệp trong bảng với phạm vi D05, trạng thái công việc, dữ liệu riêng tư và bằng chứng mới. Rà soát này không dùng kết quả validator thay cho kiểm nội dung.

| Tệp hoặc nhóm tệp | Kết quả đối chiếu |
|---|---|
| `.github/pull_request_template.md`, `AGENTS.md` | Giữ quy trình, kiểm bắt buộc và gate |
| `CONTRIBUTING.md` | Thêm liên kết hướng dẫn D05; giữ nhánh, pin cũ, CI và quyền push/merge |
| `CHANGELOG.md` | Thêm mục D05 ngày 06/11; giữ lịch sử |
| `README.md` | Thay trạng thái D05 chưa làm bằng bằng chứng local; sửa bước tiếp theo |
| `data/README.md` | Thêm cache riêng tư và ghi bốn fold file thiếu trên máy |
| `models/README.md` | Phân biệt tài nguyên VnCoreNLP với trọng số VietTrust chưa huấn luyện |
| `docs/PROJECT_SPEC.md`, `docs/DATA_SPEC.md` | Chỉ cập nhật trạng thái triển khai; giữ quy tắc, số liệu và hash đóng băng |
| `docs/ML_SPEC.md` | Không cần sửa giao thức. Module và test theo §6.0–6.2, §16.4 |
| `docs/SYSTEM_SPEC.md` | Cập nhật trạng thái và sự hiện diện của module/script D05; giữ thiết kế API và fixture |
| `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md` | Ghi kết quả D05 local, người phụ trách phần còn lại, chưa CI/merge/G0/G1 |
| `docs/IMPLEMENTATION_PLAN.md` | Đồng bộ D05, điều kiện nghiệm thu và PyArrow trên Kaggle; giữ lịch theo người |
| `docs/PROJECT_GUIDE_VI.md` | Sửa trạng thái D05; giữ tổng quan thiết kế |
| `docs/KAGGLE_SETUP_VI.md` | Giữ bằng chứng tài khoản/GPU của Huy; D05 không xác nhận runtime Kaggle mới |
| `docs/DELIVERABLES.md`, `docs/REFERENCES.md` | Giữ yêu cầu nộp và ngày xác minh nguồn; không thêm điểm mô hình |
| `docs/annotation/CHAY_LABEL_STUDIO_VI.md`, `CONG_CU_GAN_NHAN.md`, `HUONG_DAN_GAN_NHAN.md` | Giữ A02 đã xong local và raw offsets. Không mở lại Label Studio hoặc làm A03 |
| `docs/data/DATASET_CARDS.md` | Giữ dữ liệu, quyền và tình trạng gán nhãn |
| `docs/data/DATA_UPGRADE_VI.md` | Chỉ sửa dòng trạng thái hiện hành. Giữ các bảng ngày 24–25/10 làm lịch sử |
| `docs/history/ADDENDUM_v3.1.0_VI.md`, `MERGE_v3.0.0_VI.md`, `REVIEW_v2.0.0_VI.md` | Giữ tài liệu lịch sử |
| `docs/proposal/README.md` | Giữ đề cương đã phát hành và phạm vi lịch sử |
| `docs/writing/IT_TERMINOLOGY.md`, `STE_POLICY_VI.md`, `STE_AUDIT.md` | Áp dụng chính sách cho văn bản mới; không viết lại audit cũ |
| `reproducibility/README.md` | Thêm mục bằng chứng D05 |
| `reproducibility/decisions.md` | Thêm D-64, không sửa D-38 hoặc quyết định cũ |
| `reproducibility/folds.md` | Giữ nguyên byte và bốn hash đóng băng |
| `reproducibility/week4/GITHUB_HANDOFF.md` | Giữ hồ sơ lịch sử, không mở lại việc quản trị GitHub |
| `reproducibility/week5/README.md`, `DOC_SYNC.md` | Giữ kết quả tại thời điểm Week 5; các câu D05 còn chờ là lịch sử có ngày |
| Tài liệu mới `docs/PREPROCESSING_VI.md`, `reproducibility/d05/README.md` và tệp này | Ghi giao diện, cách chạy, đường dẫn riêng tư, kiểm local và giới hạn |

## Nội dung còn cần phân biệt

- Bằng chứng D04 cũ xác nhận tái lập hash. Bốn tệp riêng tư hiện không có trên máy này. Huy/nhóm khôi phục đúng bản trước CV. Đây là giới hạn môi trường hiện tại, không phủ nhận D04 cũ.
- Kết quả không rỗng sau bước 3 chưa xác nhận `E(x)` hoặc coverage theo tokenizer trên corpus. D07 giữ trạng thái riêng.
- Script D05 chỉ nhận ba split được phép. Lượt mở rộng cache ở tuần 11 chưa được triển khai; hướng dẫn hiện hành nói rõ ranh giới này.
- Không còn trạng thái D05 chưa triển khai trong thủ tục hiện hành. Các snapshot Week 5 và audit cũ giữ ngày và nội dung lịch sử.
- Văn bản mới dùng câu chủ động, thuật ngữ nhất quán, một chỉ dẫn chính mỗi câu. Phần tiếng Anh là `STE-INSPIRED`; không tuyên bố tuân thủ STE đầy đủ.

Kết quả validator và kiểm toàn repo nằm trong [validation.json](validation.json). Chưa có CI, push hoặc merge cho nhánh D05.

## Rà soát D-65 ngày 07/11/2026 — trước sửa Unicode

Đã đối chiếu lại 36 Markdown được Git theo dõi và các tài liệu D05 mới với bốn sửa lỗi của D-65. PROJECT_STATUS, hướng dẫn tiền xử lý, CHANGELOG và hồ sơ D05 ghi kết quả rà soát mới. README, ROADMAP và IMPLEMENTATION_PLAN tiếp tục dẫn trạng thái và hướng dẫn hiện hành; các giao diện đã thỏa thuận giữ khả năng dùng lại.

Không đổi đặc tả khoa học, số liệu corpus, hash đóng băng hoặc quyền thực hiện task. Bảng thanh điệu, cấu hình tài nguyên và cache thật giữ nguyên byte. Các số kiểm ngày 06/11 phía trên là snapshot lịch sử. Kết quả mới nằm trong [review_validation.json](review_validation.json). Giới hạn JVM Windows và thiếu fold file tiếp tục được ghi, không coi là việc đã giải quyết trong rà soát này.

Kiểm tài liệu cuối lượt đạt 584/584. Diff không có lỗi whitespace. Đã xác minh các module dữ liệu, revision backbone và `reproducibility/folds.md` không có thay đổi trong lượt D05.

## Rà soát demo và sửa Unicode — D-66, ngày 07/11/2026

Đã đối chiếu lại Markdown hiện hành với lỗi mới được tái hiện bằng câu tự viết. Hướng dẫn tiền xử lý thêm mục 6 cho demo từng ca. PROJECT_STATUS, hồ sơ D05 và CHANGELOG ghi việc sửa bridge, phiên bản wrapper, cache mới và sự thay thế bằng chứng cũ cho nghiệm thu Unicode. Các snapshot JSON trước sửa và đoạn lịch sử D-65 giữ nguyên.

Không đổi raw corpus, nhãn, source hash, nhóm D-23, fold hash hoặc dependency pin. Cache là artifact phát sinh, đã thay bằng bản sửa Unicode; bản cũ và config cũ được lưu riêng trong vùng dữ liệu riêng tư. Chỉ tạo lại ba split đã được phép. Kiểm lại 36 Markdown được theo dõi và các tài liệu D05 mới; không mở A03, mô hình hoặc web.

Kiểm cuối sau D-66: validator đạt 588/588, Ruff và mypy qua, pytest đạt 143 test và Java riêng đạt 2 test. Không có test bị skip. Đã chạy các lệnh demo mặc định, demo Java và ba câu tự nhập trong hướng dẫn. Cache hiện hành cùng archive đều được Git bỏ qua; không có corpus text trong tệp bàn giao công khai.

## Rà cuối sau xác nhận hoàn thành của Minh — ngày 07/11/2026

Đã đối chiếu lại 36 Markdown được Git theo dõi và các tài liệu D05 mới với trạng thái hoàn thành local. PROJECT_STATUS, IMPLEMENTATION_PLAN, CHANGELOG và hồ sơ D05 ghi xác nhận của Minh cùng kiểm wheel thực tế. Các hướng dẫn dùng config tường minh và giới hạn môi trường tiếp tục đúng. README/ROADMAP dẫn hồ sơ hiện hành; đặc tả và thủ tục khác không cần đổi.

Không phát hiện mâu thuẫn tài liệu hiện hành mới trong phạm vi D05. Giữ các snapshot trước đây theo ngày và phạm vi lịch sử. `final_validation.json` ghi kiểm toàn repo của lượt rà cuối. Không ghi hoàn thành công việc khác hoặc gate của nhóm.

Kiểm cuối lượt này đạt 143 test, 2 test Java riêng và 590 kiểm tài liệu, không skip. Ruff, mypy và kiểm whitespace đều qua. Các tệp dữ liệu, dependency pin và code xử lý không đổi trong lượt nghiệm thu cuối.
