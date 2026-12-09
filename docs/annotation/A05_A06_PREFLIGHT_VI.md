# Kiểm chuẩn bị A05 và A06 của Minh

Ngày 09/12/2026, tại `1b5c6e7`, kiểm đủ 25 mục SHA-256 của `insight-freeze`
và 36 mục của `design-freeze` trên cây Git. Cả hai tag trỏ tới commit tổ
tiên của HEAD và khớp đối tượng tag trên GitHub.

## Gói gán nhãn mù

Bốn gói SV2 trong `data/annotations/labelstudio/` đã nhập vào hồ sơ Label
Studio local của Minh. Kiểm đếm tổng cộng 1.318 task.

| Lượt | Thư mục | Mục | Project local |
|---|---|---:|---|
| Khía cạnh và sắc thái | `aspect_test_guided.SV2` | 302 | [Mở](http://127.0.0.1:8080/projects/10/data?labeling=1) |
| Loại sản phẩm | `type_test.SV2` | 30 | [Mở](http://127.0.0.1:8080/projects/11/data?labeling=1) |
| Khớp sản phẩm | `match_test.SV2` | 604 | [Mở](http://127.0.0.1:8080/projects/12/data?labeling=1) |
| Spam Live và Anchor | `spam_live.SV2` | 382 | [Mở](http://127.0.0.1:8080/projects/13/data?labeling=1) |

Label Studio 1.23.2 đã cài trong `.venv-ls`. Trang đăng nhập local đã
trả HTTP 200. Minh mở các project đã tạo bằng tài khoản local của mình.
Cách khởi động có trong [hướng dẫn công cụ](CONG_CU_GAN_NHAN.md#1-hai-môi-trường-riêng).
Giữ `items.json` riêng cho bước nhập nhãn và kiểm định dạng.

Hai tệp VietTrust-Live đã khớp hash đã đăng ký. Gói A06 trộn 178 mục
Live v1, 37 mục Live v3 và 167 mục Anchor trong một lượt mù.
[Facts v1](../../reproducibility/LIVE_FACTS.json) · [Facts v3](../../reproducibility/LIVE_V3_FACTS.json)

## Kiểm công cụ nháp bằng mẫu tự viết

Trình kiểm prediction của Label Studio chấp nhận cả bốn tệp mẫu tự viết.
Cách xử lý bản nháp tham khảo tại máy Minh được ghi trong
[hồ sơ quyết định](../../reproducibility/decisions.md).

### Bản nháp tham khảo bằng Ollama local

Lượt thử ngày 09/12 dùng Qwen2.5 7B Q4_K_M qua Ollama trên
`127.0.0.1:11435`. Log khởi động xác nhận cloud đã tắt. Mô hình đọc
bốn gói mù và không dùng ánh xạ nguồn hoặc nhãn của Huy.

`scripts/annotation_local_drafts.py` tạo hai lượt nháp độc lập về đầu vào
và ghi batch riêng trong `data/annotations/llm_drafts/`. Khi bất đồng, model
đọc lại review và các đề xuất rồi ghi kết quả tham khảo. Các ca bất đồng
hoặc không chắc được đánh dấu ưu tiên rà. Model có thể lặp cùng một lỗi ở
hai lượt, vì vậy Minh cần xem lại từng task trước khi Submit.

`scripts/annotation_ready_drafts.py` lấy các batch đã có cả hai lượt và
đã xử lý bất đồng. `scripts/annotation_attach_local_drafts.py` đồng bộ
chúng vào các task SV2 dưới dạng gợi ý. Minh có thể mở project và rà từng
mục đã có gợi ý trong khi máy tiếp tục xử lý các batch sau.

Đối chiếu tệp xuất với gợi ý đang hiển thị trong cơ sở dữ liệu local.

| Lượt | Gợi ý đã kiểm và nạp | Mục ưu tiên rà | Minh đã Submit khi kiểm |
|---|---:|---:|---:|
| Khía cạnh và sắc thái | 302 | 202 | 0 |
| Loại sản phẩm | 30 | 8 | 0 |
| Khớp sản phẩm | 604 | 183 | 0 |
| Spam Live và Anchor | 382 | 63 | 0 |
| Tổng | 1.318 | 456 | 0 |

Hồ sơ nháp riêng tư lưu hash model, phiên bản hướng dẫn và các batch đã kiểm.
Danh sách ưu tiên nằm trong `priority.json` của từng lượt. Dùng `item_id`
để tìm mục tương ứng khi cần rà trước.

- `scripts/annotation_draft_import.py` nhận `tasks.json` mù và một hoặc
  nhiều batch trong `data/annotations/llm_drafts/`. Mỗi batch chứa
  `tasks_sha256` là hash JSON canonical của `tasks.json` và mảng `drafts`.
  Giữ batch đạt kiểm khi tạm dừng. Khi tiếp tục, bổ sung batch cho các
  `item_id` còn thiếu.
- Mỗi draft choice có `item_id` và `label` theo ontology. Mỗi draft aspect
  có `item_id` và `pairs`. Một cặp dùng `pair` và mảng `evidence`
  chứa bản ghi `text`. Khi cụm lặp, ghi thêm `occurrence` tính từ 1 theo
  thứ tự xuất hiện. Dùng `pairs: []` nếu xác định review không có cặp.
- Công cụ kiểm hash, độ phủ, ID và offset Unicode code point. Đầu ra là JSON
  mới với `predictions` cho Label Studio. `--model-version` ghi tên nguồn
  nháp. `--output` trỏ tới một tệp mới trong `llm_drafts/`.
- `annotation_agreement()` nhận hai bộ bản ghi đã xác nhận cùng danh sách
  task gốc. Phần aspect áp dụng quy tắc báo cáo κ của D-99. Phần match báo
  riêng natural và swap. Phần spam báo riêng Live và Anchor.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_annotation_drafts.py tests/test_annotation_agreement.py
```

## Bàn giao nhãn SV2

Ngày 09/12/2026, Minh chấp nhận các gợi ý A05/A06 và yêu cầu chốt hàng loạt
bốn project. Label Studio đã lưu 1.318 annotation theo phiên bản dự đoán
đang chọn. Importer của repo kiểm đủ 302 aspect, 30 type, 604 match và 382
spam. Biên nhận ghi đây là nhãn AI hỗ trợ do Minh duyệt hàng loạt. Lượt
kiểm xác nhận định dạng, định danh và độ phủ. Chất lượng theo từng mục
còn phụ thuộc vào việc rà nhãn.

Gói riêng tư `data/annotations/VietTrust_A05_A06_SV2_20261209.zip` chứa
bốn tệp JSONL, `SV2.provenance.json` và `SHA256SUMS.txt`. Minh gửi file
ZIP qua kênh riêng sau khi Huy xác nhận đã khóa nhãn SV1. Huy kiểm hash và
số mục trước khi hai người mở hai bộ nhãn để đối chiếu.

Nhóm thống nhất cách báo cáo agreement với lượt SV2 có AI hỗ trợ trước
khi tính. Sau đó, hai thành viên xử lý từng bất đồng và lưu bản nhãn đã
thống nhất trước sự kiện Test.
