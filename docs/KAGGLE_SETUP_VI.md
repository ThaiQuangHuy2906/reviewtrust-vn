# Chuẩn bị Kaggle — Week 5 của Huy

VietTrust 4.2.0 · Hướng dẫn lập 30/10/2026; trạng thái đối chiếu 01/11/2026. Mục tiêu: tài khoản của Huy bật được GPU và Internet, rồi chạy một phép tính tự viết. Chưa chạy mô hình VietTrust hoặc đọc corpus.

**Đã qua theo bằng chứng Huy cung cấp:** Python 3.13.15, PyTorch 2.11.0+cu128, Tesla T4; ba phép kiểm CUDA, tensor GPU và HTTPS đều `true`. Huy xác nhận đã Save và Stop session; ngày 01/11/2026, Huy xác nhận notebook đang **Private**. Kết quả runtime cũ nằm trong `reproducibility/week5/validation.json`; xác nhận mới nằm trong PROJECT_STATUS. Hướng dẫn dưới đây dùng để tái kiểm khi cần.

Đây là kiểm GPU/HTTPS trên runtime có sẵn, chưa phải kiểm tương thích package hoặc phụ thuộc của VietTrust. Trạng thái còn lại và N01 nằm trong [PROJECT_STATUS](PROJECT_STATUS.md). Quyền riêng tư được ghi theo xác nhận của Huy, không phải kiểm trực tiếp tài khoản bởi trợ lý. JSON CUDA xác nhận lượt chạy có quyền dùng GPU; nó không cho biết chi tiết hồ sơ xác minh điện thoại.

**Cập nhật 10/11/2026:** N01/N02 đã có kết quả CUDA và ngân sách ghi trong [hồ sơ Week 6](../reproducibility/week6/README.md). [Hướng dẫn N01/N02](WEEK6_HUY_VI.md#4-chạy-n01n02-trên-kaggle) và `notebooks/kaggle_reviewguard_cv.ipynb` phục vụ tái lập khi cần; không yêu cầu chạy lại để đóng việc đã có bằng chứng. Phần bên dưới giữ kiểm chuẩn bị Week 5 theo ngày. N03 dùng [hướng dẫn Week 7](WEEK7_HUY_VI.md), chờ G1 và ngân sách GPU hiện hành.

**GPU local — D-85 / D-112:** [LOCAL_GPU_VI](LOCAL_GPU_VI.md) hướng dẫn môi trường CUDA
dùng chung (`requirements-cuda.lock`, `torch==2.15.0+cu132`, D-112) cho hai máy và giữ
hồ sơ đo D-85/D-86 trên laptop Huy. Khi chạy trên Kaggle thì kiểm quota; khi chạy trên
laptop thì ghi thời gian máy khả dụng. Các số N01/N02 ở trên vẫn là bằng chứng Tesla T4,
không phải số đo của laptop.

## 1. Đăng nhập và xác minh

1. Mở [Kaggle](https://www.kaggle.com/) trong trình duyệt của Huy. Đăng nhập tài khoản sẽ dùng cho dự án.
2. Mở [Settings](https://www.kaggle.com/settings). Tìm phần xác minh số điện thoại (`Phone Verification`, nhãn có thể thay đổi theo giao diện).
3. Nếu chưa xác minh, chọn Việt Nam (+84), nhập số điện thoại theo định dạng ô nhập, nhận mã và hoàn tất xác minh. Nếu ô đã có +84 thì không nhập lặp +84.
4. Nếu hệ thống từ chối xác minh, ghi đúng thông báo và dùng [kênh hỗ trợ xác minh điện thoại](https://www.kaggle.com/contact#/account/activate/phone). Nhân viên Kaggle cung cấp kênh này trong [phản hồi chính thức](https://www.kaggle.com/discussions/product-feedback/506377).

Không cần API token cho các bước trên.

## 2. Tạo notebook kiểm tra riêng tư

1. Chọn `Create` → `New Notebook`.
2. Đặt tên `viettrust-week5-gpu-check` và dùng Python.
3. Kiểm phần `Share`/`Sharing`: giữ `Private`. Trong lượt kiểm này, chưa thêm người cộng tác hoặc dữ liệu.
4. Mở `Settings`/`Session options`, chọn một `GPU` đang được cung cấp trong `Accelerator`, rồi bật `Internet`. Chờ phiên khởi động hoặc khởi động lại.

Vị trí bảng có thể là thanh bên phải hoặc tab khi giao diện thu gọn. Các mục tạo notebook, quyền chia sẻ và tùy chọn phiên được mô tả trong [tài liệu Kaggle Notebooks](https://www.kaggle.com/docs/notebooks). Ghi loại GPU thực tế đang được cấp; không giả định số GPU, hạn mức hoặc Python runtime.

## 3. Chạy phép kiểm tự viết

Dán mã dưới đây vào một ô code rồi chạy bằng Shift+Enter. Mã chỉ kiểm runtime, tính toán trên GPU và kết nối HTTPS tới PyPI; không cài hay nâng cấp gói.

```python
import json
import platform
from pathlib import Path
from urllib.request import urlopen

import torch

result = {
    "python": platform.python_version(),
    "torch": torch.__version__,
    "cuda_available": torch.cuda.is_available(),
    "gpu_tensor_check": False,
    "internet_https_ok": False,
}
if result["cuda_available"]:
    result["gpu"] = torch.cuda.get_device_name(0)
    values = torch.tensor([1.0, 2.0, 3.0], device="cuda")
    result["gpu_tensor_check"] = (values * 2).cpu().tolist() == [2.0, 4.0, 6.0]

try:
    with urlopen("https://pypi.org/simple/pip/", timeout=15) as response:
        result["internet_https_ok"] = response.status == 200
except Exception as error:
    result["internet_error"] = type(error).__name__

report = json.dumps(result, ensure_ascii=False, indent=2)
print(report)
Path("/kaggle/working/week5_environment.json").write_text(report + "\n", encoding="utf-8")
assert result["cuda_available"], "Chưa có GPU CUDA: kiểm Accelerator và xác minh tài khoản."
assert result["gpu_tensor_check"], "Phép tính GPU chưa qua."
assert result["internet_https_ok"], "Chưa xác minh HTTPS tới PyPI: kiểm Internet và thông báo lỗi."
```

Các giá trị trong kết quả là số đo của phiên Huy chạy. Huy đã cung cấp kết quả CUDA/GPU/HTTPS qua; việc tạo tệp `week5_environment.json` trong mẫu này chưa được xác minh. Dòng `torch` chỉ ghi bản có sẵn trong lượt kiểm; công thức N01 về sau cài phụ thuộc đã ghim theo `requirements-kaggle.txt`.

## 4. Lưu bằng chứng và dừng phiên

1. Kiểm ba giá trị `cuda_available`, `gpu_tensor_check`, `internet_https_ok` đều là `true`.
2. Ghi Python, PyTorch và tên GPU thực tế. Tải `week5_environment.json` từ phần Output nếu cần gửi kết quả kiểm.
3. Chọn `Save Version` và dùng `Quick Save` để lưu lượt đang hiển thị; giữ notebook riêng tư. `Save & Run All` chạy lại toàn bộ trong phiên mới, theo [tài liệu về phiên bản notebook](https://www.kaggle.com/docs/notebooks).
4. Khi đã lưu bằng chứng, dừng phiên đang hoạt động để không tiếp tục dùng hạn mức GPU.

## 5. Điều kiện đóng phần Kaggle của Week 5

- Tài khoản đã qua xác minh mà Kaggle yêu cầu.
- Notebook giữ riêng tư, bật được GPU và Internet.
- Phép kiểm ở mục 3 qua và có runtime/GPU thực tế.
- Không đọc hoặc đánh giá ViSpamReviews Dev/Test hay UIT Test trong lượt chuẩn bị.

Việc tạo các dataset riêng tư `viettrust-data`, `viettrust-code`, `viettrust-artifacts` làm theo IMPLEMENTATION_PLAN §3.2 khi chuẩn bị N01 và cache D05. Chúng chưa phải điều kiện của lượt xác minh tài khoản này. Không đặt dữ liệu nghiên cứu thành public.
