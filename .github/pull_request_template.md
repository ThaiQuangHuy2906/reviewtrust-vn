## Việc trong ROADMAP

Mã việc: <!-- ví dụ D03 -->

## Thay đổi

-

## Kiểm tra trước khi merge

- [ ] `ruff check .`, `mypy src`, `pytest` xanh (khi đã có mã nguồn; CI chạy bộ test không cần dữ liệu; máy có `data/` thì chạy thêm `pytest -m data`)
- [ ] `python -I scripts/validate_docs.py .` xanh nếu sửa tài liệu
- [ ] Không có dữ liệu, nhãn VietTrust-Eval, trọng số, khóa, output notebook chứa văn bản review
- [ ] Không dùng Dev/Test trái quy tắc: chưa có tag `insight-freeze` thì không gán nhãn tập test VietTrust-Eval/Swap; chưa có tag `design-freeze` thì không đụng Dev của ViSpamReviews, các tập Test và không gán nhãn VietTrust-Live; không chấm điểm tập test nào trước sự kiện Test
- [ ] Đã ghi `reproducibility/decisions.md` nếu thay đổi so với đặc tả; sửa tài liệu trong `docs/` thì cập nhật cả `CHANGELOG.md` (CONTRIBUTING §6)
- [ ] Thí nghiệm mới có cấu hình trong `configs/` và bản ghi run
