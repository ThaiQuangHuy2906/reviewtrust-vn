# Quy trình làm việc nhóm

Áp dụng cho mọi thành viên (và trợ lý AI viết code). Đọc [docs/PROJECT_GUIDE_VI.md](docs/PROJECT_GUIDE_VI.md) và [AGENTS.md](AGENTS.md) trước.

## 1. Cài đặt lần đầu

```bash
git clone <repo-url> && cd reviewtrust-vn
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install pandas==3.0.5 numpy==2.4.6 scikit-learn==1.9.1 scipy==1.17.1   # Python 3.11; đủ cho data_facts.py và insight_data_facts.py; đúng phiên bản đã sinh các tệp facts
```

`pyproject.toml` và `requirements.lock` đã có từ D02. Dùng Python 3.11 và cài bằng `python -m pip install -r requirements.lock -e ".[ml,serve,dev]" --only-binary=:all: --no-binary=py-vncorenlp`. Ngoại lệ gói nguồn chỉ dành cho đúng `py_vncorenlp==0.1.4` (D-53). Java 17 cần khi chạy VnCoreNLP ở D05. Dữ liệu tải theo [data/README.md](data/README.md). Trạng thái từng việc nằm trong [PROJECT_STATUS](docs/PROJECT_STATUS.md). D02 đã có bằng chứng CI trên `main`; kết quả Week 5 của Huy đã được merge qua PR #85. Hồ sơ [bàn giao Week 5](reproducibility/week5/delivery.json) phân biệt CI của nhánh và CI của commit merge trên `main`.

**Lưu ý Windows (D-35):** môi trường từng báo `UnicodeEncodeError` khi cài editable trong đường dẫn có chữ tiếng Việt. Checkout hiện hành có `pythonpath = ["src"]` cho pytest; các script thêm `src/` vào `sys.path`. Các kiểm local Week 5 dùng cách này. Không coi kết quả đó là bằng chứng cài editable thành công trên mọi môi trường. `.gitattributes` giữ LF cho JSON/YAML/Python để kiểm hash trên Windows. Terminal CMD và PowerShell có cú pháp khác nhau; dùng [hướng dẫn CMD riêng](docs/annotation/CHAY_LABEL_STUDIO_VI.md) để mở Label Studio trên máy Huy.

Cho các lượt huấn luyện và đánh giá neural local trên GPU NVIDIA, hai thành viên dùng
chung `requirements-cuda.lock` (`torch==2.15.0+cu132`, D-112) trong môi trường `.venv-gpu`
theo [hướng dẫn GPU local](docs/LOCAL_GPU_VI.md). `requirements.lock` tiếp tục dùng CPU
cho CI GitHub Actions và kiểm hồi quy CPU; gọi đúng Python của môi trường cần chạy.

## 2. Nhánh và commit

Week 6 có [hướng dẫn bàn giao M1, gán nhãn và chạy Kaggle](docs/WEEK6_HUY_VI.md). EDA dùng extra `.[eda]` với matplotlib đã ghim. D-73 bổ sung xử lý đường dẫn Unicode trên Windows, giữ nguyên pin. D05 đã có [hướng dẫn chạy tiền xử lý/cache](docs/PREPROCESSING_VI.md). Hướng dẫn này bổ sung cách tải tài nguyên Java đúng hash và đọc cache trên Kaggle.

B07/B08 đã merge qua PR #90 ngày 09/11/2026 theo D-70. [Danh mục file Goal 1](reproducibility/insight/README.md) dẫn code, cấu hình và kết quả. Công việc khác và gate của nhóm theo kế hoạch riêng.

Quy trình: **tạo nhánh → làm một việc → chạy kiểm tra → mở PR → merge khi được phép**. Ghi tiến độ và bằng chứng trong ROADMAP; issue và GitHub Project là tùy chọn. Từ 05/12/2026, mỗi việc còn lại có một issue, và issue ghim [#112](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/issues/112) liệt kê chúng theo gate. Khi xong một việc, đóng issue của việc đó, kèm link bằng chứng.

- `main` luôn chạy được; không push thẳng, chỉ merge qua pull request (PR). Các kiểm tra local ở mục 3 phải qua; ghi kết quả trong PR. Theo D-47, review chéo không bắt buộc.
- CI tự chạy trên push và PR để báo kết quả kiểm tra. Theo D-63, không có đầu việc cấu hình hoặc xác minh bảo vệ nhánh và required checks trên GitHub. Không dùng các thiết lập đó làm điều kiện đóng việc, tuần hoặc mốc.
- Tên nhánh: `<type>/<descriptive-name>`, dùng tiếng Anh và kebab-case, ví dụ `feature/local-annotation-workflow`, `fix/annotation-offset-units`, `docs/project-tracking`, `experiment/context-sensitivity`. Không đưa mã ROADMAP như D03/A02 vào tên nhánh (D-56).
- Commit theo dạng `<loại>(<phạm vi>): <mô tả>`; loại gồm `feat`, `fix`, `docs`, `test`, `refactor`, `exp`, `chore`. Ví dụ: `feat(data): load benchmark CSVs from author zip`.
- Một PR tập trung vào một mục tiêu rõ ràng; có thể gộp các việc liên quan để review thống nhất. Tiêu đề mô tả thay đổi bằng từ ngữ rõ nghĩa; ghi các mã ROADMAP liên quan trong mô tả PR để truy vết (D-56).

## 3. Trước khi mở pull request

- Chạy `ruff check .`, `mypy src`, `pytest` và kiểm kết quả. CI hiện hành chạy `pytest -q -m "not data and not java and not slow and not network"`; trên máy có dữ liệu hoặc Java, chạy thêm các test tương ứng. Kết quả local không thay trạng thái CI của PR. Khi GitHub Actions không chạy (D-107), ghi lệnh và kết quả local vào mô tả PR, và gọi chúng là kiểm local, không gọi là CI.
- `python -I scripts/validate_docs.py .` xanh nếu có sửa tài liệu.
- Không có tệp dữ liệu, trọng số, khóa API, đầu ra notebook chứa văn bản review (`git status` sạch các tệp đó).
- Thay đổi so với đặc tả đã ghi vào [reproducibility/decisions.md](reproducibility/decisions.md).
- Trước khi đóng việc hoặc chuyển task/tuần/mốc, rà soát toàn bộ Markdown theo [AGENTS.md](AGENTS.md#before-finishing-any-task). Đồng bộ các tài liệu bị ảnh hưởng, dẫn bằng chứng và ghi rõ phần còn chờ cùng người phụ trách.
- Thí nghiệm mới: cấu hình YAML trong `configs/`, bản ghi run theo [ML_SPEC §15](docs/ML_SPEC.md#15-run-records-and-reproducibility).

## 4. Quy tắc về dữ liệu và kết quả

1. Dữ liệu ViSpamReviews và UIT-ViSD4SA chỉ dùng cho nghiên cứu: không commit, không đính kèm vào issue/PR, không dán văn bản review vào mô tả PR. Ví dụ minh họa phải tự viết hoặc che thông tin cá nhân. Nhãn VietTrust-Eval cũng là dữ liệu riêng tư.
2. Notebook: xóa output trước khi commit nếu output có văn bản review (`jupyter nbconvert --clear-output`).
3. Nhãn ViSpamReviews Dev/Test và UIT Test cần gate `design-freeze`; R1 giữ ngoại lệ Dev đã đăng ký. Kiểm hash/số dòng không nhãn không phải đánh giá mô hình. Chỉ gán nhãn VietTrust-Eval/VietTrust-Swap test sau `insight-freeze` (G2a); chỉ gán nhãn Live/Anchor sau `design-freeze` (G2). Chạy mỗi mô hình đã đăng ký trên tập Test tương ứng đúng một lần trong sự kiện đã đóng băng. Tính lại metric và biểu đồ từ dự đoán đã lưu; không chạy lại mô hình trên Test. Khi gán nhãn VietTrust-Eval, không xem nhãn spam hay dự đoán.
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

Khi viết tiếng Việt, dùng câu chủ động, thuật ngữ nhất quán và một chỉ dẫn chính mỗi câu. Đặt điều kiện trước hành động. Giữ nguyên số liệu, ngoại lệ, lệnh và mức bắt buộc. Đây là áp dụng nguyên tắc về độ rõ ràng, không phải tuyên bố tiếng Việt tuân thủ STE.

Trạng thái triển khai dùng [PROJECT_STATUS](docs/PROJECT_STATUS.md) làm đầu mối; hạn nộp duy nhất và việc còn lại dùng [checklist nộp bài](docs/submission_checklist.md); thứ tự việc theo người dùng [IMPLEMENTATION_PLAN mục 9.2](docs/IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần). Khi sửa quy trình, cập nhật hướng dẫn đang dùng và dẫn về nguồn này. Giữ hồ sơ có ngày cũ với phạm vi lịch sử; không dùng kết quả cũ làm bằng chứng kiểm mới.
