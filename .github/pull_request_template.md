## Việc trong ROADMAP

Mã việc: <!-- ví dụ D03 -->

## Thay đổi

-

## Kiểm tra trước khi merge

- [ ] `ruff check .`, `mypy src`, `pytest` xanh; CI chạy bộ test không cần dữ liệu riêng, Java hoặc mạng; máy có `data/` thì chạy thêm `pytest -m data`
- [ ] `python -I scripts/validate_docs.py .` xanh nếu sửa tài liệu
- [ ] Không có dữ liệu, nhãn VietTrust-Eval, trọng số, khóa, output notebook chứa văn bản review
- [ ] Giữ gate nhãn ViSpamReviews Dev/Test và UIT Test (`design-freeze`, với ngoại lệ Dev của R1); chỉ gán Eval/Swap test sau `insight-freeze`, Live/Anchor sau `design-freeze`; chạy mỗi mô hình đã đăng ký trên tập Test tương ứng đúng một lần trong sự kiện đã đóng băng
- [ ] Nếu đổi trạng thái việc, dẫn bằng chứng và phân biệt local, CI/`main`, gate của nhóm; cập nhật `docs/PROJECT_STATUS.md` khi cần
- [ ] Đã rà soát toàn bộ Markdown và đồng bộ tài liệu bị ảnh hưởng theo AGENTS trước khi đóng việc hoặc chuyển task/tuần/mốc; ghi rõ phần còn chờ và người phụ trách
- [ ] Đã ghi `reproducibility/decisions.md` nếu thay đổi so với đặc tả; sửa tài liệu trong `docs/` thì cập nhật cả `CHANGELOG.md` (CONTRIBUTING §6)
- [ ] Thí nghiệm mới có cấu hình trong `configs/` và bản ghi run
