# Hướng dẫn gán nhãn VietTrust-Eval

**Phiên bản:** 3.1.0 · **Ngày:** 18/10/2026 · **Áp dụng cho:** vòng hiệu chỉnh (50 bình luận UIT-ViSD4SA Train), tập dev (84 review, 84 cặp ghép chéo) và tập test (302 review, 302 cặp ghép chéo) của VietTrust-Eval và VietTrust-Swap ([DATA_SPEC §14](../DATA_SPEC.md#14-in-domain-evaluation-set-viettrust-eval)).

Định nghĩa khía cạnh lấy theo hướng dẫn của UIT-ViSFD/UIT-ViSD4SA (Phan và cộng sự, KSEM 2021; Nguyen và cộng sự, PACLIC 2021 — [REFERENCES](../REFERENCES.md) mục 25–26), để nhãn của nhóm so được với dữ liệu huấn luyện của ReviewInsight. Các mục ghi **[Dự án]** là quy tắc nhóm bổ sung vì bài báo không nói rõ hoặc vì review sàn TMĐT có nhiều loại sản phẩm hơn điện thoại. Sửa hướng dẫn thì tăng phiên bản và ghi vào `reproducibility/decisions.md`; **không sửa sau khi đã bắt đầu gán tập test**.

## 1. Ba quy tắc không được vi phạm

1. **Gán nhãn mù.** Không xem nhãn spam ViSpamReviews, không xem dự đoán của bất kỳ mô hình nào, không xem nhãn của người kia cho đến khi cả hai nộp xong. Công cụ chỉ hiện: văn bản review, tên sản phẩm, danh mục.
2. **Tập test chỉ gán sau tag `design-freeze`.** Tập dev gán trước tuần 6.
3. **Không đưa văn bản review ra ngoài** (không chụp màn hình gửi nhóm chat, không dán vào issue/PR). Thảo luận bằng `row_id`.

## 2. Gán gì cho mỗi review

Với mỗi review, ghi:

| Trường | Nội dung |
|---|---|
| `pairs` | Danh sách cặp `KHÍA_CẠNH#CỰC`, mỗi cặp kèm **span**: đoạn ký tự **ngắn nhất chứa ý kiến** về khía cạnh đó (quy tắc của UIT-ViSD4SA). Một cặp có thể có nhiều span |
| `match` | Review có khớp với **sản phẩm đang xét** không — **[Dự án]**, xem §10: `MATCH` (có ý kiến về chính sản phẩm này hoặc về đặc tính nó có thể có, kể cả lời khen chung "sản phẩm tốt"), `MISMATCH` (rõ ràng nói về loại sản phẩm khác hoặc đặc tính sản phẩm này không thể có), `NONE` (không có ý kiến nào về sản phẩm: chỉ shop/giao hàng, ký tự loạn, quảng cáo; hoặc không thể quyết định). Dùng cho bản chuẩn phụ `C*_rel` và đánh giá MatchGate |
| `note` | Ghi chú tự do khi phân vân (không chép lại văn bản review) |

Review không có khía cạnh nào thì để `pairs` rỗng. (UIT-ViSFD dùng nhãn `OTHERS` cho trường hợp này; nhóm không dùng nhãn đó.)

## 3. Mười khía cạnh

| Mã | Tên hiển thị | Định nghĩa (theo hướng dẫn UIT) | Ví dụ trong bài báo | Áp dụng cho sản phẩm khác điện thoại **[Dự án]** |
|---|---|---|---|---|
| `SCREEN` | Màn hình | Chất lượng, kích thước, màu sắc, công nghệ hiển thị | "màn hình đẹp" (tích cực) | Màn hình máy tính, máy tính bảng, đồng hồ |
| `CAMERA` | Camera | Chất lượng camera, rung, độ trễ, lấy nét, màu ảnh | "chụp hình mờ" (tiêu cực) | Webcam, camera máy tính bảng |
| `FEATURES` | Tính năng | Các tính năng: cảm biến vân tay, kết nối wifi, cảm ứng, nhận diện khuôn mặt | "nhận diện khuôn mặt chậm" (tiêu cực) | Bluetooth, micro, loa, chống ồn, cổng sạc, phím, chuột bấm, tương thích |
| `BATTERY` | Pin | Dung lượng và chất lượng pin | "pin trâu" (tích cực) | Pin sạc dự phòng, pin tai nghe, chuột không dây |
| `PERFORMANCE` | Hiệu năng | RAM, chip xử lý, hiệu năng sử dụng, độ mượt | "cấu hình có thể chấp nhận được" (trung tính) | Tốc độ, độ trễ, nhiệt độ khi dùng, phần mềm chạy ổn hay lỗi |
| `STORAGE` | Bộ nhớ | Dung lượng lưu trữ, khả năng mở rộng bằng thẻ nhớ | "bộ nhớ lớn" (tích cực) | Thẻ nhớ, USB, ổ cứng: dung lượng, tốc độ đọc ghi |
| `DESIGN` | Thiết kế | Kiểu dáng, thiết kế, vỏ máy | "thiết kế thô" (tiêu cực) | Chất liệu, độ hoàn thiện, kích cỡ, độ vừa vặn của ốp lưng, cảm giác cầm/đeo |
| `PRICE` | Giá | Nhận xét về giá của sản phẩm | "giá cả ở mức trung bình" (trung tính) | Giống nhau mọi danh mục ("đáng tiền", "hơi đắt") |
| `GENERAL` | Đánh giá chung | Nhận xét chung về sản phẩm | "mọi thứ đều ok" (tích cực) | "Sản phẩm tốt", "dùng ổn", "rất hài lòng về sản phẩm" |
| `SER&ACC` | Dịch vụ & phụ kiện | Dịch vụ bán hàng, bảo hành, phụ kiện đi kèm | "nhân viên tư vấn nhiệt tình" (tích cực) | Giao hàng, đóng gói, shop phản hồi, đổi trả, quà tặng, phụ kiện kèm theo |

Quy tắc phân biệt **[Dự án]**:

- **`GENERAL` chỉ khi không quy được về khía cạnh cụ thể.** "Pin tốt, nói chung rất ổn" → `BATTERY#POSITIVE` và `GENERAL#POSITIVE` (hai ý riêng). "Tốt" đứng một mình → `GENERAL#POSITIVE`.
- **Lời khen chung cho cả đơn hàng** ("hàng tốt, giao nhanh") → `GENERAL#POSITIVE` + `SER&ACC#POSITIVE`.
- **"Đúng mô tả", "giống hình"** → `GENERAL#POSITIVE` (nói về sản phẩm), không phải `SER&ACC`.
- **"Hàng chính hãng", "hàng giả"** → `GENERAL` (về sản phẩm).
- **Phụ kiện đi kèm** (cáp, củ sạc trong hộp) → `SER&ACC`; còn nếu **sản phẩm đang bán chính là phụ kiện** (ví dụ một sợi cáp) thì đánh giá nó theo các khía cạnh của sản phẩm (`FEATURES`, `DESIGN`, `GENERAL`…).
- Khía cạnh không áp dụng được cho sản phẩm thì không bao giờ xuất hiện (ví dụ `CAMERA` cho bàn phím).

## 4. Ba cực cảm xúc

Bài báo chỉ đặt tên ba cực, không định nghĩa; nhóm dùng quy tắc sau **[Dự án]**:

| Cực | Khi nào | Ví dụ (nhóm tự viết) |
|---|---|---|
| `POSITIVE` | Đánh giá tốt, hài lòng, khen | "pin dùng cả ngày", "đeo êm" |
| `NEGATIVE` | Đánh giá kém, phàn nàn, lỗi, thất vọng | "micro hơi nhỏ", "sạc mau nóng" |
| `NEUTRAL` | Nhắc tới khía cạnh nhưng không khen không chê, hoặc khen chê ở mức "tạm", "bình thường", "chấp nhận được", hoặc chỉ mô tả sự kiện | "giá tầm trung", "pin bình thường", "máy có 2 sim" |

- **Hai cực cho cùng khía cạnh** thì ghi cả hai cặp, mỗi cặp một span: "pin lúc đầu trâu, giờ tụt nhanh" → `BATTERY#POSITIVE` + `BATTERY#NEGATIVE`.
- **Phủ định** đổi cực: "không nóng" → tích cực về `PERFORMANCE`; "chưa thấy lỗi gì" → `GENERAL#POSITIVE`.
- **Câu hỏi, mong muốn, dự định** ("không biết pin có trâu không?", "mong shop đóng gói kỹ hơn") → chỉ gán khi có đánh giá rõ; câu hỏi thuần túy → không gán.
- **Mỉa mai** rõ ràng ("pin trâu ghê, 2 tiếng hết") → theo nghĩa thật (`NEGATIVE`). Không chắc → ghi `note`.
- **Số sao** không được dùng để suy ra cực.

## 5. Span

- Span là đoạn **ngắn nhất** vẫn đủ hiểu ý kiến, gồm từ chỉ khía cạnh (nếu có) và từ đánh giá: "chống ồn tốt", không phải cả câu dài.
- Ý kiến ẩn (không nhắc tên khía cạnh, ví dụ "dùng cả ngày mới sạc" cho pin) vẫn gán, span là cụm thể hiện ý đó.
- Không gộp hai khía cạnh vào một span nếu tách được; nếu một cụm nói về hai khía cạnh ("nhỏ gọn nhẹ pin lâu") thì tách thành hai span.
- Span không bao gồm dấu câu ở hai đầu và khoảng trắng thừa.

## 6. Trường hợp đặc biệt của review sàn TMĐT **[Dự án]**

| Trường hợp | Cách gán |
|---|---|
| Chỉ nói về shop, giao hàng, đóng gói | Chỉ `SER&ACC#…`; `match = NONE` |
| Nói về sản phẩm khác (ví dụ khen màn hình 4K trên trang tai nghe) | Không gán khía cạnh cho sản phẩm này; `match = MISMATCH`; **không** coi đó là spam (nhiệm vụ này không gán nhãn spam) |
| Chuỗi emoji, ký tự loạn, quảng cáo, link | `pairs` rỗng; `match = NONE` |
| Văn bản chép từ mô tả sản phẩm (liệt kê thông số, không có ý kiến) | `pairs` rỗng, trừ khi có câu đánh giá; `match = NONE` nếu không có ý kiến |
| Lời khen khuôn mẫu ("sản phẩm tuyệt vời, chất lượng 5 sao") | Vẫn gán theo nghĩa (`GENERAL#POSITIVE`); nhiệm vụ này **không** đánh giá review thật hay giả |
| Không dấu, teencode ("pin trau", "dc", "k bik") | Gán như bình thường nếu hiểu được |
| Review rất dài nhiều ý | Gán đủ mọi cặp; mỗi cặp một span |

## 7. Quy trình

1. **Đọc hướng dẫn** và thống nhất các điểm chưa rõ trước khi bắt đầu.
2. **Vòng hiệu chỉnh:** mỗi người gán độc lập 50 bình luận UIT-ViSD4SA Train (chọn bằng seed 2026), so với nhãn gốc bằng pair F1 cấp bình luận. Dưới 0,7 thì thảo luận các chỗ sai và làm thêm một vòng 50 bình luận khác. Ghi kết quả vào `reproducibility/agreement.md`.
3. **Tập dev:** mỗi người gán độc lập 84 review (khía cạnh và `match`) và loại của 10 sản phẩm (§10); tính Cohen's κ cho sự có mặt của từng khía cạnh, κ cho từng cặp (khi đủ mẫu), tỉ lệ khớp tập cực và κ của `match`; rồi cùng thống nhất từng bất đồng (giữ cả hai bản gốc và bản thống nhất). Sau đó làm lượt ghép chéo 84 cặp (§10).
4. **Tập test (sau `design-freeze`):** như bước 3 với 302 review, 30 sản phẩm và 302 cặp ghép chéo.
5. Thời gian ước tính: khoảng 30 giây mỗi review và 10 giây mỗi cặp ghép chéo mỗi người (tổng ≈ 4,3 giờ mỗi người); nghỉ sau mỗi 50 mục để giữ chất lượng.

## 8. Định dạng lưu (riêng tư, trong `data/annotations/`)

Một tệp JSON Lines cho mỗi người và mỗi tập, ví dụ `data/annotations/test.SV1.jsonl`; bản thống nhất là `test.adjudicated.jsonl`. Mỗi dòng (ví dụ minh họa với offset tự đặt):

```json
{"row_id": "train:123", "annotator": "SV1", "guideline_version": "3.1.0",
 "pairs": [{"pair": "FEATURES#POSITIVE", "spans": [[6, 18]]},
           {"pair": "FEATURES#NEGATIVE", "spans": [[25, 40]]}],
 "match": "MATCH", "note": ""}
```

Lượt ghép chéo lưu riêng, ví dụ `data/annotations/swap_test.SV1.jsonl`, mỗi dòng `{"row_id": …, "annotator": …, "guideline_version": "3.1.0", "match": "MISMATCH", "note": ""}` (sản phẩm đích lấy từ manifest riêng tư); loại sản phẩm lưu trong `products.SV1.jsonl` với `{"product_index": …, "type": …}`, trong đó `product_index` là thứ tự sản phẩm trong mẫu (0–39, theo manifest). Giá trị `match` sau khi thống nhất chính là `match_gold` trong đặc tả.

Offset là vị trí ký tự (Unicode code point, tính từ 0, `end` không bao gồm) trên **văn bản gốc** của review. Không lưu văn bản review trong tệp nhãn; công cụ đọc văn bản từ dữ liệu gốc qua `row_id`. Mọi tệp trong `data/` bị Git bỏ qua.

## 9. Ví dụ luyện tập (nhóm tự viết, không lấy từ dữ liệu)

| Review (sản phẩm) | Nhãn |
|---|---|
| "Đeo êm, chống ồn tốt nhưng micro hơi nhỏ." (tai nghe) | `DESIGN#POSITIVE` ("Đeo êm"), `FEATURES#POSITIVE` ("chống ồn tốt"), `FEATURES#NEGATIVE` ("micro hơi nhỏ") |
| "Pin trâu, giá hơi chát." (điện thoại) | `BATTERY#POSITIVE` ("Pin trâu"), `PRICE#NEGATIVE` ("giá hơi chát") |
| "Shop giao nhanh, đóng gói kỹ, sẽ ủng hộ tiếp." (ốp lưng) | `SER&ACC#POSITIVE` ("Shop giao nhanh", "đóng gói kỹ"); `match = NONE` |
| "Ốp vừa máy, nhựa hơi mỏng, tạm ổn so với giá." (ốp lưng) | `DESIGN#POSITIVE` ("Ốp vừa máy"), `DESIGN#NEGATIVE` ("nhựa hơi mỏng"), `PRICE#NEUTRAL` ("tạm ổn so với giá") |
| "Màn hình 4K rất nét." (trang bán tai nghe) | không gán; `match = MISMATCH` |
| "Máy chạy mượt, không nóng, nói chung hài lòng." (laptop) | `PERFORMANCE#POSITIVE` ("chạy mượt", "không nóng"), `GENERAL#POSITIVE` ("nói chung hài lòng") |
| "🔥🔥🔥 mua đi mọi người" (bất kỳ) | không gán; `match = NONE` |
| "Sản phẩm tốt, đáng tiền." (bất kỳ) | `GENERAL#POSITIVE`, `PRICE#POSITIVE`; `match = MATCH` (lời khen chung vẫn là ý kiến về sản phẩm này) |

## 10. Khớp sản phẩm, loại sản phẩm và lượt ghép chéo **[Dự án]**

Phần này phục vụ MatchGate ([PROJECT_SPEC §6.2](../PROJECT_SPEC.md#62-routing-and-product-match), [ML_SPEC §17.7](../ML_SPEC.md#177-product-match-gate-rq9)). Nhãn `match` **không phải nhãn spam**: một review nói về sản phẩm khác vẫn có thể là bình luận thật.

**Quy tắc `match`.**

- `MATCH` khi review có ý kiến hợp với sản phẩm đang xét: nhắc đúng loại sản phẩm, hoặc nói về đặc tính nó có thể có (pin cho tai nghe không dây), hoặc chỉ khen/chê chung. Nhắc tới thiết bị dùng cùng hoặc phụ kiện của nó vẫn là `MATCH` ("ốp vừa iPhone" trên trang ốp lưng, "sạc nhanh" trên trang điện thoại).
- `MISMATCH` chỉ khi có **bằng chứng rõ**: nói về loại sản phẩm khác ("laptop chạy nhanh" trên trang ốp lưng) hoặc đặc tính sản phẩm không thể có ("màn hình 4K" trên trang tai nghe). Review nhắc đặc tính mà **tên sản phẩm không nói tới** chưa chắc là `MISMATCH` (tên thường không liệt kê hết).
- `NONE` khi không có ý kiến nào về sản phẩm, hoặc không thể quyết định; khi phân vân giữa `MATCH` và `MISMATCH` thì chọn `NONE` và ghi `note`.

**Loại sản phẩm.** Mỗi sản phẩm của VietTrust-Eval được gán đúng một loại trong danh sách cố định: điện thoại; máy tính bảng, máy đọc sách; laptop, máy tính để bàn; màn hình máy tính; tai nghe, loa; sạc, cáp, pin dự phòng; ốp lưng, kính cường lực, miếng dán; giá đỡ, gậy chụp ảnh; chuột, bàn phím; thẻ nhớ, USB, ổ cứng; linh kiện máy tính khác; thiết bị mạng; máy in, mực in; đĩa CD/DVD; phần mềm; đồng hồ thông minh; khác. Danh sách loại trong `configs/relevance/product_types_v1.yaml` dùng đúng các tên này.

**Lượt ghép chéo (VietTrust-Swap).** Làm sau lượt chính của cùng tập. Công cụ hiện một review kèm **tên và danh mục của một sản phẩm khác** trong cùng tập (theo manifest, seed 2027); người gán chỉ ghi `match` so với sản phẩm hiện trên màn hình, theo đúng quy tắc trên. Việc bị ghép chéo không có nghĩa là review sai sản phẩm: review khen pin điện thoại A ghép với điện thoại B vẫn là `MATCH`. Giữ nguyên ba quy tắc ở §1 (gán mù, tập test sau `design-freeze`, không đưa văn bản ra ngoài).
