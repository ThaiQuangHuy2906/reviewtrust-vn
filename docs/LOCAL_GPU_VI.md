# GPU laptop — môi trường CUDA chung và số đo N02

Đối chiếu 18/12/2026. Trang này hướng dẫn môi trường huấn luyện CUDA dùng chung theo
[D-112](../reproducibility/decisions.md#d-112--unify-the-local-cuda-environment-on-torch-2150cu132-and-keep-cpu-serving-and-ci),
phương án dự phòng trên Kaggle GPU, và giữ hồ sơ đo laptop của Huy (D-85/D-86) cùng tóm tắt D07/N03.
[PROJECT_STATUS](PROJECT_STATUS.md) giữ trạng thái nhóm và bằng chứng hiện hành.

## 1. Mục đích và phạm vi

Từ D-112 (08/12/2026), nhóm thống nhất một phiên bản PyTorch CUDA duy nhất cho các
lượt huấn luyện và đánh giá neural local trên hai máy:
`torch==2.15.0+cu132` (CUDA 13.2) qua tệp `requirements-cuda.lock` ở thư mục gốc repo.

- Máy Huy: Ryzen 7 6800H, NVIDIA RTX 3070 Laptop GPU (VRAM 8.192 MiB), driver `621.01`,
  đã xác minh chạy qua D-85, D-86, N03–N09, N16 và N17.
- Máy Minh: NVIDIA RTX 4060 Laptop GPU (VRAM 8 GiB, compute capability 8.9, tương thích nhị phân
  với `sm_86` trong wheel `cu132`, yêu cầu NVIDIA display driver `>= 580`), đã xác minh chạy đủ
  11 lượt N13 (`torch==2.15.0+cu132`, [bảng kết quả](../reproducibility/metrics/insight_i2_uit_dev_20261208.json)).

Môi trường `.venv` mặc định và `requirements.lock` tiếp tục dùng PyTorch CPU cho CI
GitHub Actions (`ubuntu-latest`) và kiểm hồi quy CPU. Web công khai trên Azure Container
Apps giữ cấu hình CPU 2 vCPU / 4 GiB theo D-93. Việc `.venv` báo không có CUDA không có
nghĩa máy thiếu GPU NVIDIA.

D-85 tạo `.venv-gpu` riêng và kiểm bằng đầu vào tổng hợp, với trọng số pretrained
đúng revision trong `configs/backbones.yaml`. Phép kiểm không đọc corpus hoặc
chọn backbone. Nó không đóng G1, không thay N03 và không chứng minh mọi job dài
đều chạy được trên laptop. Kaggle vẫn là lựa chọn cho các lượt cần máy riêng
hoặc bộ nhớ lớn hơn; phải ghi phần cứng và runtime thực tế của từng lượt.

## 2. Cài và kiểm môi trường CUDA chung

Tạo `.venv-gpu` bằng Python 3.11 và cài từ tệp lock CUDA dùng chung ở thư mục gốc repo
(`requirements-cuda.lock`, giống mọi pin của `requirements.lock` trừ index `cu132` và
`torch==2.15.0+cu132`, giữ ngoại lệ nguồn D-53 cho `py_vncorenlp==0.1.4`):

```powershell
python -m venv .venv-gpu
.venv-gpu\Scripts\python.exe -m pip install -r requirements-cuda.lock
```

Nếu trên Windows đường dẫn thư mục có chữ tiếng Việt và `pip install -e .` báo
`UnicodeEncodeError` (D-35), không cần cài editable; pytest dùng `pythonpath = ["src"]`
và các script tự thêm `src/` vào `sys.path`.

Kiểm tra driver NVIDIA (`>= 580` theo tài liệu CUDA 13.x của NVIDIA), PyTorch CUDA và
tính nhất quán gói bằng đường dẫn tường minh để tránh gọi nhầm `.venv`:

```powershell
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
.venv-gpu\Scripts\python.exe -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)"
.venv-gpu\Scripts\python.exe -m pip check
```

CUDA runtime đi kèm wheel `torch==2.15.0+cu132` từ
[kho wheel chính thức](https://download.pytorch.org/whl/cu132/torch/); không cần cài
CUDA Toolkit hệ thống. Nếu `driver_version` dưới `580` hoặc `torch.cuda.is_available()`
trả `False`, cập nhật NVIDIA display driver trên máy rồi kiểm tra lại lệnh trên. Không
chạy lệnh nâng cấp CUDA vào môi trường `.venv` CPU và không sửa `requirements.lock`.

Bản chụp lịch sử của D-85 giữ nguyên tại `artifacts/local_gpu_d85/requirements-gpu.lock`
(cùng bộ pin với `requirements-cuda.lock`). Kiểm tra tự động trong
`tests/test_cuda_lock.py` giữ `requirements-cuda.lock` khớp mọi pin còn lại của
`requirements.lock`.

## 3. Phép đo và cách đọc

Kế hoạch cố định trước phép đo nằm trong [D-85](../reproducibility/decisions.md#d-85--isolated-laptop-cuda-environment-and-authored-input-feasibility).
Mỗi điều kiện dùng hai bước khởi động và năm bước đo. Đo cả forward, backward,
AMP FP16, clipping và AdamW bằng vòng lặp huấn luyện hiện có. Mỗi bước có 16
ví dụ tổng hợp, độ dài 128 hoặc 256 token; không dùng nhãn corpus.
Probe thời gian giữ learning rate 2e-5. Hai bước khởi động phép đo không phải
warmup learning rate 10% của công thức corpus. Phép kiểm resume dùng đúng lịch
warmup/linear decay của trainer và cùng tổng số epoch ở cả hai nhánh.

M4, M5 và I2 được kiểm trên cả ba backbone với batch 4, tích lũy gradient 4 bước.
M4 được kiểm thêm batch 16 ở 256 token, đúng cách chia batch của cấu hình N03
hiện hành. Hai cách chia batch có thể cho quỹ đạo huấn luyện khác nhau.
Không đổi cấu hình một run đang tiếp tục chỉ vì batch hiệu dụng cùng bằng 16.

Số đo thời gian chờ CUDA hoàn tất trước và sau mỗi bước. Peak allocated là
bộ nhớ tensor; peak reserved là bộ nhớ bộ cấp phát PyTorch giữ lại. Cả hai
khác tổng VRAM mà Windows và ứng dụng khác đang dùng. Xem
[tài liệu CUDA của PyTorch 2.15](https://docs.pytorch.org/docs/2.15/notes/cuda.html).
Thời gian tải model, tạo cache mô tả và ghi checkpoint được tách khỏi thời gian
cập nhật trọng số. Không ngoại suy các bước ngắn thành số giờ N03 đã đo.

Ba backbone M4 đều qua batch 16 ở 256 token. Bảng dưới dùng năm bước đo, đơn vị
GiB = 2³⁰ byte; thời gian là một cập nhật 16 ví dụ, không phải một epoch:

| Backbone | Trung vị | Khoảng min–max | Peak tensor | Peak reserved |
|---|---:|---:|---:|---:|
| PhoBERT | 156,8 ms | 154,4–157,8 ms | 3,27 GiB | 3,75 GiB |
| ViSoBERT | 147,7 ms | 147,3–150,3 ms | 2,85 GiB | 3,00 GiB |
| BamiBERT | 149,1 ms | 147,5–149,5 ms | 2,90 GiB | 3,15 GiB |

Trong 21 điều kiện ban đầu, 18 đạt tiêu chí năm bước cập nhật đầy đủ. Ba điều
kiện còn lại có một bước bị GradScaler bỏ qua: BamiBERT/M4/256,
PhoBERT/M5/256 và BamiBERT/M5/128, đều batch 4. Loss hữu hạn; scale giảm từ
65.536 xuống 32.768. Giữ các lượt này trong hồ sơ.

Chẩn đoán riêng dùng 10 lượt khởi động rồi 5 bước đo. Cả ba tái hiện chính xác
chuỗi loss/update/scale ban đầu. Hai trường hợp BamiBERT có một lượt bỏ qua,
scale ổn định ở 32.768 trong năm bước đo. PhoBERT/M5 có hai lượt bỏ qua, scale
ổn định ở 16.384 trong năm bước đo. Cả ba hoàn tất đủ năm cập nhật sau đó. Đây
là bằng chứng về cơ chế AMP trong probe; không sửa trainer hoặc thay kết quả gốc.

Kiểm checkpoint dùng M4/PhoBERT thật, 32 ví dụ fit, 8 stop, 8 score tổng hợp,
batch 4/tích lũy 4 và cùng lịch 3 epoch. Một nhánh chạy liền; nhánh kia dừng sau
epoch 1 rồi chạy tiếp. Lịch sử loss/số update khớp chính xác, sai lệch logits
lớn nhất bằng 0; hash trọng số epoch 1, epoch 3 và checkpoint tốt nhất đều khớp.
Thời gian toàn lượt gồm tải/lưu/khôi phục lớn hơn nhiều thời gian cập nhật ở
probe nhỏ này; dự toán corpus phải tính cả chi phí đó.

[Số đo gốc và runtime](../reproducibility/week7/local_gpu.json) giữ mọi mẫu,
hash model, lượt không đạt ban đầu và chẩn đoán sau đó.
[Kiểm D-85](../reproducibility/week7/local_gpu_validation.json) ghi bộ test và
bảo toàn môi trường/artifact. Harness và checkpoint tổng hợp nằm riêng tư ở
`artifacts/local_gpu_d85/`; tệp đã có được giữ nguyên khi kiểm lại.

Phạm vi D-85 hỗ trợ chuẩn bị huấn luyện CUDA trên laptop. D-86 đã bổ sung phép
đo fold-epoch corpus ở mục 5. Chưa có phép đo chạy liên tục đủ dài để kết luận
về nhiệt/hiệu năng dài hạn. Không dùng thời gian để chọn B* hoặc thay tiêu chí
chất lượng.

## 4. Trước lượt huấn luyện corpus

N02 đo một epoch với công thức cố định để chuẩn bị bằng chứng G1; có thể đo
trước khi G1 đóng theo PROJECT_SPEC §10. G1 vẫn là điều kiện trước vòng tìm
siêu tham số/chọn backbone N03. D-86 sửa cách đặt timing sau G1 quá chặt ở
hướng dẫn D-85; không đổi gate trong đặc tả. Ngày 21/11, Huy báo nhóm đã nghiệm thu
G1 và N03 đã chạy (D-101).

Lập dự toán trên máy sẽ thực sự chạy, gồm epoch, đánh giá, checkpoint và dự
phòng. Laptop cần thời gian máy khả dụng; Kaggle cần quota hiện hành.
Ghi nguồn dự toán và danh tính runtime vào hồ sơ readiness. Không dùng quota
Kaggle cũ hoặc một phép tính tensor nhỏ để xác nhận đủ tài nguyên.

Giữ máy cắm nguồn và cấu hình nguồn phù hợp trước khi chạy dài. D-85 không đổi
cài đặt điện, nhiệt hoặc chế độ ngủ của Windows. Nếu phiên dừng giữa epoch,
trainer tiếp tục từ checkpoint epoch đã hoàn tất; phần epoch chưa lưu có thể
phải chạy lại. Thay môi trường hoặc cấu hình cần run identity mới.

G1, cấu hình đầy đủ, dữ liệu/fold đúng hash và ngân sách đủ vẫn là điều kiện
trước `--execute`. M1 C_none vẫn là baseline experimental riêng; các probe
neural không thay bundle đó hoặc tạo kết quả nghiên cứu mới. Điều kiện này
áp dụng cho `run_backbone_screen.py --execute`, không chặn N02 cố định.

## 5. N02 trên corpus và dự toán N03 — D-86

Ngày 13/11/2026, cả năm job cố định hoàn tất trên `.venv-gpu`: seed 42, rate
2e-5, batch 16, tích lũy 1, một epoch mỗi job. Lịch học vẫn tính theo tối đa
10 epoch; không thêm epoch khởi động. Runner giữ nguyên công thức N02 và ghi
runtime thực tế. Đã kiểm 12 hash nguồn, bốn manifest và cache D05 trước khi đọc
corpus. ReviewGuard dùng `cv3_row` fold 0: 8.569 fit, 953 stop, không chấm score.
I2 dùng UIT Train/Dev chính thức: 7.785 fit, 1.112 stop. Không đọc nhãn
ViSpamReviews Dev/Test hoặc UIT Test.

| Job | Train + stop / epoch | Chuẩn bị đầu vào | Toàn job | Peak tensor |
|---|---:|---:|---:|---:|
| M4/PhoBERT | 56,43 s | 55,23 s | 117,33 s | 3,31 GiB |
| M4/ViSoBERT | 61,86 s | 43,26 s | 116,83 s | 2,88 GiB |
| M4/BamiBERT | 57,56 s | 32,64 s | 94,20 s | 2,95 GiB |
| M5/PhoBERT | 56,51 s | 819,60 s | 880,78 s | 3,32 GiB |
| I2/PhoBERT | 48,12 s | 46,00 s | 119,20 s | 3,21 GiB |

Toàn lượt mất 1.344,56 giây, khoảng 22,41 phút, gồm chuẩn bị và tải/lưu model.
Riêng cache M5 mất 767,93 giây cho 1.637 mô tả, 3.402 cửa sổ. Encoder mô tả
giữ đóng băng; PhoBERT của M5/I2 chỉ phục vụ timing. Cả năm job có cập nhật
trọng số và không gặp OOM. Số update AMP bỏ qua lần lượt là 5/1/4/5/0; giữ số
thực tế trong báo cáo, không chạy lại để bỏ các lượt này khỏi kết quả.

Mỗi job chỉ có một mẫu epoch. Không suy ra độ biến thiên, độ ổn định dài hạn
hoặc mức tăng tốc so với Kaggle từ lượt này. Số đo không chọn B* hay I2 backbone.

| Kịch bản N03 | Dự toán cơ sở | Có 25% dự phòng |
|---|---:|---:|
| 33 fit × 5 epoch | 3,46 giờ | 4,33 giờ |
| 42 fit × 5 epoch | 4,39 giờ | 5,49 giờ |
| 33 fit × 10 epoch | 6,52 giờ | 8,15 giờ |
| 42 fit × 10 epoch | 8,26 giờ | 10,33 giờ |

Công thức ở [D-86](../reproducibility/decisions.md#d-86--registered-n02-timing-on-the-local-cuda-machine)
tính lại chuẩn bị cho từng fit và tính toàn bộ chi phí tải/lưu mỗi epoch để
dự phòng. Sáu fit seed bổ sung dùng chi phí backbone lớn nhất khi B* chưa có.
Năm epoch là kịch bản dừng sớm, không đổi `max_epochs=10`. Phần dự phòng 25%
là giả định lập kế hoạch, không phải khoảng tin cậy hoặc trần thời gian bảo đảm.
N02 chưa đo riêng chi phí chấm OOF và ghi dự đoán của N03; phần dự phòng cũng
dành cho các chi phí chưa đo này. Chưa lập lại ngân sách toàn bộ Target 97 fit
trên laptop.

[Số đo và phép tính](../reproducibility/week7/local_timing.json) giữ giá trị
chưa làm tròn, runtime và hash. [Kiểm D-86](../reproducibility/week7/local_timing_validation.json)
giữ kết quả đối chiếu và bảo toàn. Artifact riêng tư nằm ở
`artifacts/local_timing_d86/`. Readiness đã ghi dự toán N03 tối đa 10,3294 giờ;
thời gian máy khả dụng còn `null`, G1 còn `false`, N03 đã chạy 0 fit.

Cập nhật 21/11/2026 (D-101): N03 đã chạy trên máy này với bản readiness riêng
ngày 21/11 (`reproducibility/week7/readiness_n03_20261121.json`). Run có 39 fit, 3,60 giờ fit và kết thúc sau khoảng 3 giờ 40 phút,
chọn `B* = vinai/phobert-base` (`lr = 2e-5`, `SD_L0 = 0,011028`; chi tiết ở [`backbone_screen.json`](../reproducibility/metrics/backbone_screen.json) và [`context_audit.json`](../reproducibility/week7/context_audit.json)).
Thời gian thật thấp hơn dự toán vì phần lớn fit dừng sớm sau 4–5 epoch.

## 6. Phương án dự phòng trên Kaggle GPU

Nhóm giữ các notebook sạch output dưới `notebooks/` (`kaggle_backbone_screen.ipynb`, `kaggle_reviewguard_cv.ipynb`, `kaggle_test_event.ipynb`) và tệp phụ thuộc `requirements-kaggle.txt` cho trường hợp cần chạy trên GPU Tesla T4 của Kaggle:

1. Xác minh tài khoản Kaggle, tạo notebook ở chế độ **Private**, bật **Accelerator = GPU** và **Internet**.
2. Kiểm tra nhanh runtime bằng một ô kiểm `torch.cuda.is_available()`, phép tính tensor trên GPU và kết nối HTTPS tới PyPI trước khi cài phụ thuộc ghim từ `requirements-kaggle.txt`.
3. Đóng gói dữ liệu/mã vào các Kaggle Dataset **Private** (`viettrust-data`, `viettrust-code`, `viettrust-artifacts`) bằng `scripts/prepare_kaggle.py`; không công khai dữ liệu thô, nhãn hoặc trọng số nghiên cứu.
4. Khi hoàn tất phiên, dùng **Quick Save** để lưu output tổng hợp và **Stop session** để không tiêu tốn thêm quota GPU.

Bằng chứng kiểm môi trường Kaggle (Tesla T4, PyTorch CUDA) lưu tại `reproducibility/week5/validation.json` và `reproducibility/week6/README.md` (N01/N02). Toàn bộ các lượt huấn luyện chính thức từ N03 đến sự kiện Test G4 đã hoàn tất trên GPU local theo `.venv-gpu` ở mục 2.
