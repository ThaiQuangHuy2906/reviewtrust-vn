# Quy trình làm việc nhóm

Áp dụng cho mọi thành viên (và trợ lý AI viết code). Đọc [docs/PROJECT_GUIDE_VI.md](docs/PROJECT_GUIDE_VI.md) và [AGENTS.md](AGENTS.md) trước.

## 1. Cài đặt lần đầu

```bash
git clone <repo-url> && cd reviewtrust-vn
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install pandas==3.0.5 numpy==2.4.6 scikit-learn==1.9.1 scipy==1.17.1   # Python 3.11; đủ cho data_facts.py và insight_data_facts.py; đúng phiên bản đã sinh các tệp facts
```

`pyproject.toml` đã được triển khai ở D02. Dùng Python 3.11 và cài bằng `python -m pip install -e ".[ml,serve,dev]" --only-binary=:all: --no-binary=py-vncorenlp`. Ngoại lệ gói nguồn chỉ dành cho đúng `py_vncorenlp==0.1.4`, đã được Minh duyệt ở D-53. Java 17 cần khi chạy VnCoreNLP ở D05. Dữ liệu tải theo [data/README.md](data/README.md). Chỉ đóng D02 khi đủ tiêu chí kiểm tra trong plan.

**Lưu ý Windows (D-35):** với Python 3.11, `pip install -e .` báo lỗi `UnicodeEncodeError` khi đường dẫn thư mục repo có chữ tiếng Việt (setuptools ghi tệp `.pth` theo bảng mã ANSI). Bản làm sớm (đã lưu trữ) tránh lỗi này bằng `pythonpath = ["src"]` cho pytest và cho các script tự thêm `src/` vào `sys.path`; D02 cần chọn lại cách xử lý. Tệp `.gitattributes` giữ LF cho JSON/YAML/Python để so hash facts từng byte trên Windows.

## 2. Nhánh và commit

- `main` luôn chạy được; không push thẳng, chỉ merge qua pull request (PR). Review không bắt buộc (branch protection của `main` trên GitHub yêu cầu 0 lượt duyệt), nhưng PR phải qua các kiểm tra ở mục 3 trước khi merge.
- Tên nhánh: `<type>/<descriptive-name>`, dùng tiếng Anh và kebab-case, ví dụ `feature/local-annotation-workflow`, `fix/annotation-offset-units`, `docs/project-tracking`, `experiment/context-sensitivity`. Không đưa mã ROADMAP như A02/T02 vào tên nhánh (D-56).
- Commit theo dạng `<loại>(<phạm vi>): <mô tả>`; loại gồm `feat`, `fix`, `docs`, `test`, `refactor`, `exp`, `chore`. Ví dụ: `feat(data): load benchmark CSVs from author zip`.
- Một PR tập trung vào một mục tiêu rõ ràng; có thể gộp các việc liên quan để review thống nhất. Tiêu đề mô tả thay đổi bằng từ ngữ rõ nghĩa; ghi các mã ROADMAP liên quan trong mô tả PR để truy vết (D-56).

## 3. Trước khi mở pull request

- `ruff check .`, `mypy src`, `pytest` đều xanh (khi D02 đã tạo lại `ci.yml`, CI chạy `pytest -q -m "not data and not java and not slow and not network"`; máy có `data/` hoặc Java thì chạy thêm các test đó).
- `python -I scripts/validate_docs.py .` xanh nếu có sửa tài liệu.
- Không có tệp dữ liệu, trọng số, khóa API, đầu ra notebook chứa văn bản review (`git status` sạch các tệp đó).
- Thay đổi so với đặc tả đã ghi vào [reproducibility/decisions.md](reproducibility/decisions.md).
- Thí nghiệm mới: cấu hình YAML trong `configs/`, bản ghi run theo [ML_SPEC §15](docs/ML_SPEC.md#15-run-records-and-reproducibility).

## 4. Quy tắc về dữ liệu và kết quả

1. Dữ liệu ViSpamReviews và UIT-ViSD4SA chỉ dùng cho nghiên cứu: không commit, không đính kèm vào issue/PR, không dán văn bản review vào mô tả PR. Ví dụ minh họa phải tự viết hoặc che thông tin cá nhân. Nhãn VietTrust-Eval cũng là dữ liệu riêng tư.
2. Notebook: xóa output trước khi commit nếu output có văn bản review (`jupyter nbconvert --clear-output`).
3. Không mở Dev của ViSpamReviews và các tập Test (ViSpamReviews, UIT-ViSD4SA, VietTrust-Eval test, VietTrust-Live) trước tag `design-freeze`; không gán nhãn tập test VietTrust-Eval/VietTrust-Swap trước tag `insight-freeze` (G2a), không gán nhãn VietTrust-Live trước tag `design-freeze` (G2), và không chấm điểm bất kỳ tập test nào trước sự kiện Test; không chạy lại Test sau khi đã chạy. Khi gán nhãn VietTrust-Eval, không xem nhãn spam hay dự đoán của mô hình.
4. Mọi số trong báo cáo phải truy được về run ID và commit.
5. Trọng số và dự đoán lưu ở Kaggle Dataset riêng tư hoặc Drive giới hạn quyền, không lưu trong Git.
6. Thu thập dữ liệu web: kho Extra chạy theo config trong `configs/data/` (sửa tự do; hash của config tự ghi vào mỗi lượt chạy, D-45; collector đã lưu trữ ở tag `archive/pre-rollback-e13f25d`, chỉ chạy trên bản checkout của tag); VietTrust-Live là tập Test nên luật chọn mẫu phải commit trước khi thu. Review thu được, checkpoint và bằng chứng nằm trong `data/` (không commit); trong Git chỉ có tệp facts chứa số đếm.

## 5. Phong cách code

- Python 3.11, có type hint cho hàm công khai, docstring ngắn nói "làm gì" và "vì sao" khi không hiển nhiên.
- Logic dùng lại đặt trong `src/reviewtrust/`; notebook chỉ gọi hàm.
- Hằng số (seed, đường dẫn, siêu tham số) lấy từ cấu hình, không viết cứng rải rác.
- Mỗi tính năng có test; lỗi được báo bằng mã lỗi rõ ràng, không nuốt ngoại lệ.

## 6. Sửa tài liệu đặc tả

Các tệp trong `docs/` là hợp đồng chung. Sửa chúng bằng PR riêng, ghi lý do vào `reproducibility/decisions.md`, cập nhật [CHANGELOG.md](CHANGELOG.md) và chạy `scripts/validate_docs.py`. Không sửa đặc tả để hợp thức hóa một kết quả đã nhìn thấy trên Dev/Test.

Văn bản tiếng Anh mới hoặc viết lại theo [docs/writing/STE_POLICY_VI.md](docs/writing/STE_POLICY_VI.md) (ASD-STE100 Issue 9) và danh mục thuật ngữ [docs/writing/IT_TERMINOLOGY.md](docs/writing/IT_TERMINOLOGY.md). Không commit PDF của ASD-STE100. Spec ràng buộc chỉ sửa theo quy trình ở trên.
