# Trạng thái triển khai VietTrust sau Week 5 của Huy

**Phiên bản hợp đồng:** 4.2.0 · **Ngày đối chiếu:** 01/11/2026 · **Nhánh bàn giao:** `feature/week-five-foundations`.

**Huy đã hoàn thành phần việc Week 5 và đã push nhánh:** D03, D04, phần bắt đầu B01, quyết định D-38 cùng nhóm, kiểm Kaggle và vòng thử Label Studio. Commit triển khai `0e80cfa` đã có trên remote; cả hai workflow `ci` và `docs` của commit này đều xanh. Bằng chứng ở [delivery.json](../reproducibility/week5/delivery.json). Chưa merge vào `main`; chưa xác nhận G0/G1 của nhóm.

Tài liệu này tổng hợp trạng thái và bằng chứng. Các quy tắc kỹ thuật vẫn do [PROJECT_SPEC](PROJECT_SPEC.md), [DATA_SPEC](DATA_SPEC.md), [ML_SPEC](ML_SPEC.md) và [SYSTEM_SPEC](SYSTEM_SPEC.md) quy định. Phân công và điều kiện xong nằm trong [ROADMAP](ROADMAP.md); lịch theo từng người nằm ở [IMPLEMENTATION_PLAN mục 9.2](IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).

## 1. Kết quả đã có

| Việc | Trạng thái tại ngày đối chiếu | Bằng chứng và giới hạn |
|---|---|---|
| Week 4 của Huy | Hoàn thành theo xác nhận của Huy | D01, D13, phần chung A01; D14 Mở rộng đã chạy. D-57 bỏ đề xuất Huy hỗ trợ T02; T02 vẫn thuộc Minh |
| D02 — Khung package và CI | Đã ghi nhận hoàn thành qua PR #81 ngày 30/10/2026 | ROADMAP ghi CI trên `main` ở commit `a306ee61`. CI cho kết quả Week 5 được ghi riêng theo commit bàn giao |
| D03 — Loader và nhóm sản phẩm | Hoàn thành kiểm local | Hash nguồn, schema, số tổng hợp và test dữ liệu thật qua. Giữ văn bản gốc, dòng, nhãn và chia tập |
| D04 — Bốn fold manifest | Hoàn thành kiểm local | Tái lập hai lần vào thư mục tạm; bốn hash và supports khớp. Manifest gốc và `folds.md` giữ nguyên byte |
| B01 — Hàm đánh giá | Đạt phần bắt đầu của Week 5 | Đã có metric phân loại, xác suất, cặp và khía cạnh. Calibration, bootstrap, Holm, Wilson và evidence hit còn thuộc phần Week 6 |
| D-38 — Hợp đồng tiền xử lý | Nhóm đã chốt `project_light_v2` | Giải mã HTML entity đúng một lần cho review và mô tả trước các bước cũ. Minh chưa triển khai D05; không đổi dữ liệu thô hoặc nhóm D-23 |
| Label Studio — Vòng thử của Huy | Hoàn thành kiểm công cụ | Export từ UI nhập lại đủ năm câu tự viết, gồm emoji, NFD, nhiều cặp và kết quả rỗng. Không phải nhãn corpus hoặc kết quả hiệu chỉnh A03 |
| Label Studio — Giao diện gọn D-60 | Đã tạo và kiểm preview/tương tác | Bundle `week5_compact.SV1` dùng cùng `guided_v2`. Chưa có xác nhận Huy đã dán giao diện này vào project đang dùng |
| Kaggle — GPU và Internet | Đã qua theo bằng chứng Huy cung cấp | Python 3.13.15, PyTorch 2.11.0+cu128, Tesla T4; CUDA, phép tính GPU và HTTPS đều qua. Huy xác nhận Save/Stop. Tương thích phụ thuộc dự án còn kiểm ở N01 |
| Commit/push và CI của Week 5 | Hoàn thành bàn giao nhánh theo yêu cầu Huy | Commit triển khai `0e80cfa` khớp remote; `ci` và `docs` đều thành công. Hồ sơ bàn giao ghi SHA và URL các lượt CI; chưa merge `main` |

Bằng chứng tổng hợp nằm trong [checklist Week 5](../reproducibility/week5/README.md), [validation.json](../reproducibility/week5/validation.json) và [annotation_smoke.json](../reproducibility/week5/annotation_smoke.json). Các tệp JSON chỉ chứa trạng thái, hash và số tổng hợp.

## 2. Việc còn lại và chủ sở hữu

| Phần còn lại | Người hoặc phạm vi | Thời điểm và phụ thuộc |
|---|---|---|
| PR và tích hợp kết quả Week 5 vào `main` | Chưa thực hiện | Huy đã cho phép commit/push nhánh. Yêu cầu đó chưa bao gồm merge; CI của nhánh không tự xác nhận CI sau tích hợp vào `main` |
| Áp dụng XML giao diện gọn | Huy, nếu chưa áp dụng | Là cải tiến bổ sung. Giữ năm task và annotation đã xong; không import hoặc gán lại |
| Hoàn tất B01; B02, B03; D06; N01, N02 | Huy, Week 6 | Theo điều kiện và thứ tự của kế hoạch; các bước chạy mô hình phải qua gate tương ứng |
| D07 | Huy, Week 6 nếu kịp hoặc Week 7 | Cần D05 và tokenizer ở revision đã ghim |
| D05 và các việc ReviewInsight/ứng dụng của Week 6 | Minh | D05 phải dùng hợp đồng v2 đã chốt; việc chọn v2 chưa phải bằng chứng đã có code tiền xử lý |
| A03; bắt đầu A04; B06 | Hai người, Week 6 | A03 gán 50 bình luận UIT Train và kiểm với nhãn gốc. Năm câu thử công cụ không thay vòng này |
| T02 | Minh | Giữ trạng thái xác minh quản trị đang chờ. Không đưa việc hỗ trợ T02 trở lại phần việc của Huy |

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

## 5. Cách đọc tài liệu có ngày cũ

Giữ ngày của hợp đồng 4.2.0, nguồn dữ liệu, lần thu thập, kết quả kiểm và bản đề cương đã phát hành. Ngày đồng bộ trạng thái không thay ngày tạo bằng chứng. Các ghi chú rollback ngày 26/10 mô tả thời điểm đó; D02/A02 và D03/D04 đã có bằng chứng mới như mục 1.

Các mục cũ trong CHANGELOG, sổ quyết định, audit STE và `docs/history/` là lịch sử. Không dùng số test hoặc trạng thái chờ ở các mục cũ làm kết luận cho checkout hiện tại. Đợt đồng bộ này được ghi riêng trong [DOC_SYNC.md](../reproducibility/week5/DOC_SYNC.md).

`validation.json` và `doc_sync_validation.json` giữ snapshot kiểm local trước bàn giao. Trạng thái commit/push và CI mới hơn nằm trong `delivery.json`; không viết lại snapshot cũ để làm bằng chứng mới.
