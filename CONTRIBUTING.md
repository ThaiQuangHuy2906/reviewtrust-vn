# Quy trình làm việc nhóm

Áp dụng cho mọi thành viên và trợ lý AI viết code. Đọc [AGENTS.md](AGENTS.md) và [docs/PROJECT_GUIDE_VI.md](docs/PROJECT_GUIDE_VI.md) trước khi bắt đầu.

## 1. Cài đặt lần đầu

Dùng Python 3.11 và cài phụ thuộc từ tệp lock đã ghim (ngoại lệ build nguồn chỉ dành cho `py_vncorenlp==0.1.4` theo D-53):

```bash
git clone <repo-url> && cd reviewtrust-vn
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements.lock -e ".[ml,serve,dev,eda]" --only-binary=:all: --no-binary=py-vncorenlp
```

- **Tách từ và dữ liệu:** cài Java 17 khi chạy VnCoreNLP (D05) và tải dữ liệu riêng tư theo [data/README.md](data/README.md) và [docs/PREPROCESSING_VI.md](docs/PREPROCESSING_VI.md).
- **Lưu ý Windows (D-35):** nếu đường dẫn dự án chứa dấu tiếng Việt làm `pip install -e .` báo `UnicodeEncodeError`, không bắt buộc cài editable; `pyproject.toml` đã cấu hình `pythonpath = ["src"]` cho pytest và các script tự thêm `src/` vào `sys.path`. `.gitattributes` giữ LF cho JSON/YAML/Python để đối chiếu SHA-256 trên Windows.
- **GPU local dùng chung (D-112):** huấn luyện và đánh giá neural local trên GPU NVIDIA dùng môi trường `.venv-gpu` cài từ `requirements-cuda.lock` (`torch==2.15.0+cu132`) theo [docs/LOCAL_GPU_VI.md](docs/LOCAL_GPU_VI.md). `requirements.lock` giữ CPU cho CI và serving.
- **Web App, Presentation và gán nhãn:** xem [docs/WEB_DEPLOYMENT_VI.md](docs/WEB_DEPLOYMENT_VI.md), [presentation/README.md](presentation/README.md) và [docs/annotation/CONG_CU_GAN_NHAN.md](docs/annotation/CONG_CU_GAN_NHAN.md).

## 2. Nhánh và commit

Quy trình làm việc: **tạo nhánh → làm một việc rõ ràng → chạy kiểm tra → mở PR → merge khi được phép**.

- `main` luôn ở trạng thái chạy được; không push trực tiếp lên `main`, chỉ merge qua pull request (PR). Review chéo khuyến khích nhưng không bắt buộc (D-47).
- CI tự động chạy trên push và PR. Theo D-63, thiết lập branch protection và required status checks trên GitHub là tùy chọn, không phải điều kiện đóng task hoặc mốc.
- Tên nhánh dùng tiếng Anh dạng `<type>/<descriptive-name>` (kebab-case), ví dụ `feature/local-annotation-workflow`, `fix/annotation-offset-units`, `docs/project-tracking`, `experiment/context-sensitivity`. Không đưa mã ROADMAP (như `D03`, `A02`) vào tên nhánh (D-56).
- Commit theo chuẩn `<type>(<scope>): <description>` với loại `feat`, `fix`, `docs`, `test`, `refactor`, `exp`, `chore` (ví dụ `feat(data): load benchmark CSVs from author zip`).
- Ghi mã ROADMAP liên quan trong mô tả PR để truy vết; cập nhật [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) và đóng issue tương ứng kèm liên kết bằng chứng khi hoàn thành.

## 3. Trước khi mở pull request

- Chạy đầy đủ kiểm tra phù hợp:
  - `ruff check .`
  - `mypy src`
  - `pytest -q -m "not data and not java and not slow and not network"` (thêm test dữ liệu/Java trên máy có đủ tài nguyên)
  - `python -I scripts/validate_docs.py .` (bắt buộc khi sửa Markdown)
  - `node --test tests/web/*.test.mjs` (khi sửa `web/` hoặc API serving)
  - `npm run typecheck` và `npm test` trong `presentation/` (khi sửa Web Presentation).
- Ghi rõ lệnh và kết quả local vào mô tả PR; không gọi kiểm local là CI xanh (D-107).
- Đảm bảo `git status` không chứa dữ liệu thô, nhãn, trọng số `.safetensors`/`.npy`, secret hoặc output notebook chứa văn bản review.
- Ghi mọi thay đổi hợp đồng/quy trình vào [reproducibility/decisions.md](reproducibility/decisions.md) và cập nhật [CHANGELOG.md](CHANGELOG.md).
- Trước khi kết thúc nhiệm vụ, rà soát tài liệu canonical theo [AGENTS.md](AGENTS.md#before-finishing-any-task).

## 4. Quy tắc về dữ liệu và kết quả

1. Dữ liệu ViSpamReviews, UIT-ViSD4SA và nhãn VietTrust-Eval/Live/Anchor chỉ dùng cho nghiên cứu: không commit, không đính kèm vào issue/PR và không trích nguyên văn review vào mô tả PR hoặc tài liệu công khai.
2. Notebook commit trong `notebooks/` phải xóa output trước khi commit (`jupyter nbconvert --clear-output`) nếu output có dữ liệu hoặc văn bản review.
3. Sự kiện Test G4 đã niêm phong (`reproducibility/freeze.md`); không chạy lại Test hay dùng nhãn Test để điều chỉnh mô hình. Mọi số liệu báo cáo phải truy ngược được về run ID, commit và tệp JSON tổng hợp trong `reproducibility/metrics/`.
4. Trọng số và dự đoán theo dòng lưu trên kênh riêng tư giới hạn quyền, không đưa vào Git.
5. Cấu hình thu thập dữ liệu web trong `configs/data/` và `configs/live/` ghi rõ hash quy tắc; dữ liệu thô giữ riêng tư trong `data/` và trong Git chỉ lưu tệp facts chứa số đếm.

## 5. Phong cách code

- Python 3.11, có type hint cho hàm công khai và docstring ngắn nêu rõ mục đích.
- Logic dùng lại đặt trong `src/reviewtrust/`; notebook chỉ gọi hàm từ package.
- Hằng số (seed, đường dẫn, siêu tham số) lấy từ cấu hình YAML, không hard-code rải rác.
- Mỗi tính năng mới đi kèm test tự động; báo lỗi bằng mã lỗi rõ ràng, không nuốt ngoại lệ.

## 6. Sửa tài liệu đặc tả

Các tệp đặc tả trong `docs/` (`PROJECT_SPEC.md`, `DATA_SPEC.md`, `ML_SPEC.md`, `SYSTEM_SPEC.md`) là hợp đồng chung. Sửa đặc tả bằng PR riêng, ghi lý do vào [reproducibility/decisions.md](reproducibility/decisions.md), cập nhật [CHANGELOG.md](CHANGELOG.md) và chạy `python -I scripts/validate_docs.py .`. Không sửa đặc tả để hợp thức hóa kết quả đã quan sát trên Dev/Test.

Văn bản tiếng Anh mới hoặc viết lại áp dụng [docs/writing/STE_POLICY_VI.md](docs/writing/STE_POLICY_VI.md) (ASD-STE100 Issue 9) và danh mục thuật ngữ [docs/writing/IT_TERMINOLOGY.md](docs/writing/IT_TERMINOLOGY.md). Không commit tệp PDF bản quyền của ASD-STE100.

Văn bản tiếng Việt dùng câu chủ động, thuật ngữ nhất quán, một chỉ dẫn chính mỗi câu, đặt điều kiện trước hành động và giữ nguyên lệnh, đường dẫn, nhãn, số liệu và mức độ chắc chắn.

Đầu mối thông tin: trạng thái triển khai tại [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md), danh sách nộp bài tại [docs/submission_checklist.md](docs/submission_checklist.md), phân công tại [docs/ROADMAP.md](docs/ROADMAP.md), thứ tự việc theo người tại [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md#92-chỉ-mục-việc-theo-tuần).
