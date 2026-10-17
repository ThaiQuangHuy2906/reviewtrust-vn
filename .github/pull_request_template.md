## Việc trong ROADMAP

Mã việc: <!-- ví dụ D03 -->

## Thay đổi

-

## Kiểm tra trước khi merge

- [ ] `ruff check .`, `mypy src`, `pytest` xanh (khi đã có mã nguồn)
- [ ] `python -I scripts/validate_docs.py .` xanh nếu sửa tài liệu
- [ ] Không có dữ liệu, nhãn VietTrust-Eval, trọng số, khóa, output notebook chứa văn bản review
- [ ] Không dùng Dev/Test trái quy tắc (chưa có tag `design-freeze` thì không đụng Dev của ViSpamReviews, các tập Test; không gán nhãn hay chấm điểm VietTrust-Eval test)
- [ ] Đã ghi `reproducibility/decisions.md` nếu thay đổi so với đặc tả
- [ ] Thí nghiệm mới có cấu hình trong `configs/` và bản ghi run
