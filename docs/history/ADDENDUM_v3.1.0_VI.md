# Gộp bản bổ sung "Context-Aware Product–Review Relevance" (v3.1.0)

**Phiên bản:** 3.1.0 · **Ngày:** 18/10/2026 · **Quyết định:** D-22 ([PROJECT_SPEC §12](../PROJECT_SPEC.md#12-decision-register), [`reproducibility/decisions.md`](../../reproducibility/decisions.md))

Tài liệu này ghi lại cách nhóm xử lý tệp `VietTrust_Context_Aware_Relevance_Addendum.md`: phần nào được đưa vào, phần nào được sửa lại, phần nào chưa làm, và lý do.

## 1. Đánh giá chung

Ý chính của bản bổ sung là đúng. Một review viết trôi chảy nhưng nói về sản phẩm khác (ví dụ khen "màn hình 4K" trên trang tai nghe) không tự động là `SPAM-3`. Xác suất `p_NO` của ReviewGuard cũng không phải xác suất "đúng sản phẩm". Trước v3.1.0, đặc tả chỉ thăm dò hiện tượng này bằng một phép chẩn đoán trên M5 ([ML_SPEC §17.5](../ML_SPEC.md#175-context-sensitivity-probe-m5-diagnostic-extension)) và ghi một cờ `product_relevant` khi gán nhãn. Hệ thống chưa có bước nào xử lý trường hợp này.

Có hai điểm cần sửa lại cho chính xác:

1. **Hướng dẫn gán nhãn ViSpamReviews xếp "lời khen không liên quan đến sản phẩm thật" vào `SPAM-1`** ([DATA_SPEC §4](../DATA_SPEC.md#4-labels)). Vì vậy một phần review sai sản phẩm đã có nhãn spam trong dữ liệu và ReviewGuard có thể đã lọc chúng. Bản bổ sung nói review sai sản phẩm "không thuộc định nghĩa spam nào", điều này chỉ đúng một phần. RQ9 vì thế đo riêng phần MatchGate bắt được **thêm** so với ReviewGuard.
2. **Làm đầy đủ như bản bổ sung thì thành bài toán thứ tư.** Đầy đủ nghĩa là có tập dữ liệu riêng chia train/dev/test, hai mô hình C1/C2 và tầng đánh giá A2. Với hai người và một học kỳ, nhóm chọn bản gọn: vẫn có nhãn thật và phép đo thật, nhưng không thêm mô hình học máy.

## 2. Đối chiếu từng mục

| Mục trong bản bổ sung | Trong repo v3.1.0 | Ghi chú |
|---|---|---|
| §1 Phân biệt spam, khớp sản phẩm và khía cạnh | [PROJECT_SPEC §3.4, §6.2](../PROJECT_SPEC.md#62-routing-and-product-match) | Trạng thái khớp không bao giờ đổi nhãn spam; `MISMATCH` không phải `SPAM-3` |
| §2 MATCH / MISMATCH / UNCERTAIN | MatchGate trả `MATCH`, `MISMATCH`, `UNCERTAIN`, `NOT_CHECKED` kèm lý do | Thêm `NOT_CHECKED` khi không nhận ra loại sản phẩm (đúng ý "context_not_checked" của bản bổ sung) |
| §2 Không dùng độ tương đồng thấp làm bằng chứng | Quy tắc chỉ dựa trên loại sản phẩm được nhắc và khía cạnh không thể có, có từ khóa rõ | Không dùng cosine hay TF-IDF |
| §3 Gate sau nhóm sản phẩm, trước tổng hợp | Chạy sau ReviewInsight (cần khía cạnh dự đoán), trước `aggregate_v1` | Nhóm dịch vụ, cần thận trọng, chưa rõ giữ nguyên |
| §3 `UNCERTAIN` → nhóm chưa rõ | **Sửa:** `UNCERTAIN` vẫn ở nhóm sản phẩm | Review chung chung ("sản phẩm tốt") phần lớn là `UNCERTAIN`. Nếu đẩy chúng ra ngoài thì báo cáo mất gần hết dữ liệu, và việc thiếu từ khóa không chứng minh review sai sản phẩm. Chỉ mâu thuẫn rõ mới bị để riêng |
| §3 C0 / C1 | C0 = không có gate (P1), C1 = `relevance_v1` (P1+R) | C1 dùng quy tắc giải thích được, chọn và sửa chỉ trên dev |
| §3 Tránh loại nhầm | Gate chỉ được chuyển review khi trên dev tỉ lệ loại nhầm ≤ 5% và recall ≥ 0,30 ([ML_SPEC §17.7](../ML_SPEC.md#177-product-match-gate-rq5b)); nếu không thì chỉ hiển thị trạng thái (`display_only`) | Tên loại sản phẩm không được trùng từ khóa khía cạnh; bỏ phần sau "tặng/kèm" trong tên để không nhận nhầm quà tặng là sản phẩm chính |
| §3 C2 (mô hình cặp được huấn luyện) | **Chưa làm**, để ở "Later" (PROJECT_SPEC §5) | Không có đủ cặp gán nhãn để huấn luyện |
| §4 Tập VietTrust-Relevance-Eval riêng | **Thay bằng:** nhãn `match_gold` trên 386 review sẵn có + **VietTrust-Swap** (386 cặp ghép chéo, seed 2027, có người kiểm) | Cùng lượt gán nhãn, thêm khoảng 1,1 giờ mỗi người; số cặp và hash manifest do script tính ([DATA_SPEC §14.6](../DATA_SPEC.md#146-viettrust-swap-controlled-product-mismatch-pairs)) |
| §4 Hard negatives cùng loại | Cặp ghép trong cùng danh mục; tách cặp cùng loại và khác loại theo loại sản phẩm do người gán nhãn xác định | Không chọn cặp khó bằng mô hình để tránh vòng lặp |
| §4 Chống rò rỉ | Ghép chéo trong từng tập (dev với dev, test với test); danh sách loại sản phẩm không lấy từ sản phẩm test; tập test chỉ gán sau G2 | Gate không có tham số học nên không có rò rỉ qua huấn luyện |
| §4 Không coi ghép chéo là dữ liệu tự nhiên | Ghi rõ ở DATA_SPEC §14.6, ML_SPEC §17.7, README, proposal | Kết quả là stress test, không phải tần suất |
| §5 Tầng A2 | [ML_SPEC §17.7](../ML_SPEC.md#177-product-match-gate-rq5b): recall/precision `MISMATCH`, tỉ lệ loại nhầm, độ phủ, phần bắt được thêm so với ReviewGuard | Đặt trong tầng C (end-to-end) cho gọn |
| §5 P1+R, P1+R\*; P\* chỉ là oracle spam | Có cả hai; P\* được ghi rõ là oracle của nhãn spam | So sánh P1+R với P1 là thăm dò; C4 vẫn là so sánh duy nhất đăng ký trước |
| §5 Chèn review sai sản phẩm vào báo cáo | Có: cặp `MISMATCH` đã được người gán nhãn xác nhận được chèn vào sản phẩm đích, đo tỉ lệ bằng chứng sai sản phẩm | — |
| §6 Đổi tiêu đề proposal | **Không đổi** | Tiêu đề hiện tại đã nói đúng trọng tâm; gate là một bước của T3 |
| §6 RQ9 | Có | — |
| §6 Dashboard | Danh sách "Có thể nói về sản phẩm khác" kèm lý do; cảnh báo `CONTEXT_NOT_CHECKED` | Ghi rõ là kiểm tra tự động, không phải kết luận gian lận |

## 3. Những gì không đổi

- Bốn nhãn ViSpamReviews, benchmark 19.836 dòng, M0–M5, R1, mọi quy tắc chọn mô hình.
- Bốn dòng định tuyến theo ReviewGuard của `routing_v1`, quy tắc nhận định của `aggregate_v1` và `m_min = 2`, P0/P1/P2/P\*, so sánh C4. (Cảnh báo của `aggregate_v1` được mở rộng trước khi chốt thiết kế: `HIGH_FILTER_SHARE` tính cả nhóm `context_mismatch`, thêm `CONTEXT_NOT_CHECKED`.)
- Không có điểm tin cậy, không sinh tóm tắt tự do, không có crawler.

## 4. Chi phí thêm

- **Gán nhãn:** khoảng 10 giây mỗi cặp ghép chéo → tổng ≈ 4,3 giờ mỗi người (trước đây 3,2 giờ). Riêng phần test ≈ 3,4 giờ, làm ngay sau G2.
- **Mã:** một module quy tắc, một tệp YAML loại sản phẩm, các fixture G1–G14 và A5. Không cần GPU.
- **Phạm vi:** MatchGate thuộc mức "Target". Nếu thiếu thời gian, có thể bỏ và báo cáo RQ9 là chưa kiểm chứng (PROJECT_SPEC §5).
