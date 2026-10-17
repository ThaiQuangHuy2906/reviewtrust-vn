# Gộp ý tưởng VietTrust vào ReviewTrust VN (v3.0.0)

**Ngày:** 17/10/2026 · **Đầu vào:** hai tài liệu thảo luận của nhóm, `VietTrust_Tong_Quan_Idea_Va_Cai_Tien.md` (ý tưởng sản phẩm) và `VietTrust_Doi_Chieu_Hai_Huong_Va_Dinh_Huong_Sua_Repo.md` (đối chiếu với repo v2.1.0, đề xuất S1–S10, checklist nghiệm thu). Hai tài liệu đó không nằm trong repo; tệp này ghi lại phần nào được đưa vào, ở đâu, và phần nào được sửa so với đề xuất ban đầu.

## 1. Đề xuất S1–S10 → quyết định trong repo

| Đề xuất | Nội dung | Trong repo | Ghi chú |
|---|---|---|---|
| S1 | Tên sản phẩm VietTrust, giữ tên repo | D-12, PROJECT_SPEC §0 | Giữ cả package `reviewtrust` |
| S2 | Người dùng chính là người mua | PROJECT_SPEC §2 | Moderator, nhà nghiên cứu là người dùng phụ |
| S3 | Đầu ra chính là báo cáo sản phẩm | D-13, PROJECT_SPEC §3.1, SYSTEM_SPEC §3.8, §5.4 | Trang chủ là dashboard sản phẩm |
| S4 | Đóng góp ML chính là ReviewGuard có ngữ cảnh | PROJECT_SPEC §3.2, ML_SPEC §1–§15 | Giao thức v2.1.0 giữ nguyên |
| S5 | Bắt đầu 1–2 danh mục | D-15, D-21, DATA_SPEC §14 | Một danh mục được kiểm định ("Điện Thoai - Máy Tính"); danh mục khác có cảnh báo |
| S6 | Định tuyến minh bạch, giữ nhóm chưa rõ | D-16, PROJECT_SPEC §6.2 | Bốn nhóm, không xóa review |
| S7 | Không có Trust Score dạng số | D-07, D-17 | Chỉ số đếm và bằng chứng |
| S8 | Dữ liệu ReviewInsight (chưa chốt) | D-14, DATA_SPEC §13–§14 | Chốt: UIT-ViSD4SA để huấn luyện, VietTrust-Eval tự gán nhãn để kiểm tra trong miền |
| S9 | Input sản phẩm + danh sách review | SYSTEM_SPEC §3.8 | 1–100 review/lần; CSV đọc ở trình duyệt |
| S10 | Đề cương bao quát toàn bộ VietTrust | `docs/proposal/` | Bản VI và EN, 9 trang mỗi bản |

## 2. Những điểm đã sửa so với hai tài liệu

1. **Số trang đề cương.** Tài liệu đề xuất làm thêm bản 1–2 trang theo đề bài. Thầy đã cho phép từ 2 đến dưới 10 trang khi nhóm hỏi trực tiếp, nên chỉ giữ một bản (D-19).
2. **Nguồn dữ liệu khía cạnh.** Kiểm tra trên tệp thật cho thấy UIT-ViSFD và UIT-ViSD4SA chung 10.093 bình luận nhưng chỉ 5.398 có bản nằm ở tập cùng tên; gộp hai bộ sẽ rò rỉ dữ liệu Test. Chỉ dùng UIT-ViSD4SA (DATA_SPEC §13.3).
3. **Công thức trọng số `w_i = r_i(1 − s_i)`.** Không dùng trong ứng dụng vì `r_i` không có dữ liệu chuẩn để kiểm định. Thay bằng quy tắc đếm có ngưỡng `m_min = 2` kèm bằng chứng; trọng số mềm `w_i = p_NO` chỉ là chính sách P2 trong nghiên cứu (ML_SPEC §17.1).
4. **"Context-Aware Relevance".** Không làm mô hình riêng (không có nhãn). Việc "review nói về sản phẩm khác" chỉ được đo như một chẩn đoán độ nhạy của M5 (ML_SPEC §17.5), không hứa phát hiện.
5. **Khía cạnh `SER&ACC`.** Khía cạnh này của UIT gộp dịch vụ và phụ kiện, nên được đưa vào phần dịch vụ thay vì điểm mạnh/yếu của sản phẩm (D-18).
6. **Đánh giá end-to-end.** Thêm chính sách oracle P* dùng nhãn spam thật, thêm bản chuẩn phụ theo cờ "liên quan sản phẩm", và nói rõ: với cùng dự đoán khía cạnh, recall của P1 không thể cao hơn P0 (ML_SPEC §17).
7. **Thứ tự gán nhãn.** Tập test VietTrust-Eval chỉ gán sau khi chốt thiết kế, vì hai người gán nhãn cũng là người chọn mô hình.
8. **Tên đề tài.** Tên đề xuất ("…với bộ lọc review nhận biết ngữ cảnh sản phẩm") hứa quá mức: ứng dụng mặc định chạy M4 chỉ đọc review, còn M5 có ngữ cảnh chỉ được dùng nếu qua điều kiện của ML_SPEC §7.4. Tên mới: "VietTrust: Hệ thống phân tích và tổng hợp review sản phẩm tiếng Việt có lọc spam và kiểm chứng vai trò ngữ cảnh sản phẩm".

## 3. Checklist nghiệm thu của tài liệu đối chiếu

| Mục | Trạng thái |
|---|---|
| README và PROJECT_SPEC nêu mục tiêu cấp sản phẩm | Đã làm |
| Đề cương trình bày input → guard → insight → tổng hợp → dashboard | Đã làm (Hình 1 trong đề cương) |
| Giữ đúng 4 nhãn gốc, không đánh đồng spam với gian lận | Đã làm (PROJECT_SPEC §6.2, DATA_SPEC §4) |
| Quy tắc promote M5 nhất quán giữa README, ML_SPEC, đề cương | Đã làm (ML_SPEC §7.4; đề cương nêu đủ ngưỡng 0,01, giới hạn 0,03 cho SPAM-1/2 và ngân sách độ trễ) |
| Schema cấp sản phẩm, output có bằng chứng; batch không bị gọi là báo cáo sản phẩm | Đã làm (SYSTEM_SPEC §3.4, §3.8) |
| Quy tắc cho SPAM-1/2/3, `MIXED_EVIDENCE`, review không có khía cạnh | Đã làm (PROJECT_SPEC §6.2) |
| Kế hoạch dữ liệu ReviewInsight riêng | Đã làm (DATA_SPEC §13–§14, hướng dẫn gán nhãn trong `docs/annotation/`) |
| Chỉ số insight, tổng hợp, end-to-end, có/không guard | Đã làm (ML_SPEC §16–§17) |
| Không có ReviewTrust Score | Đã làm (D-07, D-17) |
| Dashboard trong roadmap và deliverables | Đã làm (ROADMAP B10, R08; DELIVERABLES §6) |
| Bản đề cương 1–2 trang | Không làm, có lý do (D-19) |
| Ghi rõ trạng thái đề xuất / đang làm / đã đánh giá | Đã làm: README ghi "chưa có mô hình, chưa có mã"; mọi số là số liệu dữ liệu đã kiểm chứng |
