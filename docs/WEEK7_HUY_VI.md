# Week 7 — D07 và chuẩn bị vòng chọn backbone N03

Đối chiếu 13/11/2026. [PROJECT_STATUS](PROJECT_STATUS.md) giữ trạng thái nhóm;
[ML_SPEC §7](ML_SPEC.md#7-training-selection-and-budget) quy định cách chọn mô hình.
D07 đã đo local. **Cập nhật 21/11/2026:** N03 đã chạy đủ 39 fit trên laptop và chọn
B\* = PhoBERT-base, rate 2e-5, `SD_L0` = 0,011028 (D-101,
[số tổng hợp](../reproducibility/metrics/backbone_screen.json)). Mục 2–4 giữ cách
chạy và điều kiện; trạng thái readiness ghi bên dưới là của ngày 13/11.

## 1. D07 đã đo

`scripts/audit_context.py` kiểm 12 hash nguồn, bốn manifest và cache D05 trước khi
đọc ViSpamReviews Train không kèm nhãn. Tokenizer dùng đúng revision trong
`configs/backbones.yaml`; không tải encoder weights. Cửa sổ dùng L=254, K=4 và
công thức half-up đã đăng ký. [context_audit.json](../reproducibility/week7/context_audit.json)
giữ hash, phiên bản và phân bố đầy đủ.

| Backbone | E(x) | Review bị cắt | Token coverage mô tả trung bình theo review |
|---|---:|---:|---:|
| PhoBERT | 14.284/14.284 | 5/14.284 (0,0350%) | 99,4822% |
| ViSoBERT | 14.284/14.284 | 29/14.284 (0,2030%) | 93,1052% |
| BamiBERT | 14.284/14.284 | 45/14.284 (0,3150%) | 98,7469% |

Mỗi dòng Train góp một lần vào phân bố chính, kể cả khi nhiều review cùng mô tả.
Báo cáo bổ sung phân bố của 1.637 mô tả sau tiền xử lý cho mỗi backbone.
Đây là kiểm khả năng dùng ngữ cảnh và mức cắt token; không phải so sánh chất lượng ML.
E(x)=100% nên chưa cần M4_E; tỷ lệ cắt dưới 1% nên không kích hoạt head+tail.

Khả năng dùng token theo `special_tokens_mask`, cùng định nghĩa với pooling:
token `<unk>` ở vị trí nội dung vẫn được giữ. Không dùng danh sách `all_special_ids`
để loại review; D-84 ghi cách phân biệt này và giữ bản đo sơ bộ riêng tư.
PhoBERT có 42 review chỉ chứa token unknown; tất cả vẫn có vị trí nội dung và
được giữ nguyên. ViSoBERT/BamiBERT không có trường hợp đó trên Train đã đo.

Không cần chạy lại D07 để bắt đầu N03. Khi cần kiểm độc lập, ghi vào đường dẫn
mới; CLI từ chối ghi đè kết quả đã có:

```bat
".venv\Scripts\python.exe" -X utf8 scripts\audit_context.py --output artifacts\week7\context_recheck.json --local-files-only
```

`--local-files-only` yêu cầu snapshot tokenizer đã có trong cache Hugging Face.
Bỏ cờ này khi cần tải đúng revision lần đầu.

## 2. N03 đã chuẩn bị

`configs/neural_screen_v1.yaml` đăng ký kế hoạch đầy đủ: ba backbone × ba learning
rate × ba fold `cv3_row`, seed 42, loss L0. Sau lưới gốc, mỗi backbone có tối đa
một rate mở rộng biên. B* chạy thêm hai seed 13 và 2026 ở rate đã chọn.
Tổng là 33 fit nếu không mở rộng, tối đa 42 fit nếu cả ba cần mở rộng.

`training/screen.py` chọn theo pooled OOF macro-F1, áp dụng ngưỡng hơn 0,005 và
tie-break của ML_SPEC §7.3. `SD_L0` dùng SD mẫu của ba seed (`ddof=1`, D-84).
Test dùng dữ liệu giả để kiểm ngưỡng, rate, nhãn score bị ẩn, resume và hash.
Notebook `notebooks/kaggle_backbone_screen.ipynb` đã kiểm cấu trúc; chưa thực thi trên Kaggle.

Lệnh dưới chỉ in kế hoạch. Nó không đọc corpus, tải model hoặc fit:

```bat
".venv\Scripts\python.exe" -X utf8 scripts\run_backbone_screen.py
```

Trước fit, ghi bằng chứng vào một bản riêng của
[readiness.json](../reproducibility/week7/readiness.json):

1. G1 đã nghiệm thu: người, ngày, URL công khai trang một review và hồ sơ đối chiếu.
2. Tài khoản GPU hoặc chủ máy local, thời điểm kiểm khả dụng trong 24 giờ, số
   giờ có thể dùng và dự toán đủ cho kế hoạch trên chính GPU sẽ chạy. D-75 giữ
   số đo Tesla T4; D-86 giữ số đo RTX 3070. Dự toán phải gồm đánh giá,
   checkpoint, dự phòng mở rộng biên và số epoch đã đăng ký.
3. Phiên thực thi có CUDA. Giữ cấu hình đầy đủ; thiếu ngân sách thì ghi quyết định
   cắt theo ML_SPEC §7.5 trước khi sửa kế hoạch, không bỏ fit âm thầm.

Bản `readiness.json` ngày 13/11 ghi **chưa đủ** và được giữ làm hồ sơ lịch sử. CLI
`--execute` với bản này dừng trước dữ liệu và trả mã 2. Run N03 ngày 21/11 dùng bản
riêng [readiness_n03_20261121.json](../reproducibility/week7/readiness_n03_20261121.json):

```bat
.venv-gpu\Scripts\python.exe -X utf8 scripts\run_backbone_screen.py --execute --readiness reproducibility\week7\readiness_n03_20261121.json
```

Kaggle và GPU local đều được phép theo ML_SPEC §7.5. [Hướng dẫn GPU local](LOCAL_GPU_VI.md)
ghi môi trường D-85 và năm job N02 trên corpus của D-86. [Dự toán local](LOCAL_GPU_VI.md#5-n02-trên-corpus-và-dự-toán-n03--d-86)
đã có: tối đa 42 fit × 10 epoch khoảng 10,33 giờ, gồm 25% dự phòng. Run thật
có 39 fit, 3,60 giờ fit, vì early stopping dừng phần lớn fit sau 4–5 epoch. Trường `account` ghi tài
khoản nhà cung cấp hoặc chủ máy/mã máy local. Không thay batch hoặc runtime
giữa một run đang tiếp tục.

N02 dùng một công thức cố định để đo thời gian, là bước chuẩn bị bằng chứng G1
theo PROJECT_SPEC §10. Có thể đo N02 trên laptop trước G1; N03 tìm siêu tham số
và chọn backbone vẫn chờ G1. D-86 ghi việc đối chiếu này.

## 3. Gói riêng tư và notebook Kaggle

Gói đã chuẩn bị local nằm trong `artifacts/week7/kaggle/`; hash và giới hạn nằm ở
[kaggle_package.json](../reproducibility/week7/kaggle_package.json).
Gói chưa upload. Hướng dẫn chung về tài khoản, GPU và Private ở [KAGGLE_SETUP_VI](KAGGLE_SETUP_VI.md).

Khi source thay đổi, build wheel vào thư mục mới và đóng gói output mới. Ví dụ
dưới dùng hậu tố `rebuild`; không dùng lại đường dẫn nếu đã tồn tại:

```bat
".venv\Scripts\python.exe" -m build --wheel --no-isolation --outdir artifacts\week7\build_rebuild
".venv\Scripts\python.exe" -X utf8 scripts\prepare_kaggle.py --profile screen --wheel artifacts\week7\build_rebuild\reviewtrust-4.2.0-py3-none-any.whl --output artifacts\week7\kaggle_rebuild
```

Công cụ đối chiếu source trong wheel với checkout, kiểm dữ liệu/cache/fold rồi
tạo `viettrust-code.zip`, `viettrust-data.zip` và `manifest.json` tại output mới.
Gói dữ liệu chứa byte nguồn riêng tư; việc lưu byte Dev/Test không cho phép đọc
nhãn. Manifest Week 6 và các gói cũ giữ nguyên.

Khi đủ điều kiện ở mục 2:

1. Import notebook N03 vào Kaggle; giữ notebook và hai Dataset code/data ở **Private**.
2. Attach đúng một bản code và một bản data. Cell đầu cài wheel, đối chiếu version
   và xóa module cũ khỏi kernel trước khi import lại.
3. Đặt `READINESS` trỏ tới bản có bằng chứng thực tế. Giữ `EXECUTE=False` để kiểm
   kế hoạch trước; bật `EXECUTE=True` khi gate và ngân sách đã đủ.
4. Giữ `MAX_NEW_FITS=3` hoặc chọn số fit phù hợp thời gian còn lại của phiên.
   Giới hạn này chỉ dừng giữa fold; không cắt kế hoạch hoặc chọn B* sớm.
5. Chạy cell export và tải ZIP output riêng tư trước khi dừng phiên.

`BUNDLE_ID` lấy từ hash wheel, nên source mới có thư mục run riêng.
Để tiếp tục từ phiên trước, đặt `RESUME_ZIP` vào ZIP đã tải và chọn thư mục OUTPUT
chưa tồn tại. Runner so identity source, cấu hình, version, GPU, dữ liệu và fold.
Không sửa identity hoặc hash để ép resume. Làm mới quota trước mỗi phiên.

Trong fold, trainer giữ trạng thái epoch mới nhất và weights tốt nhất. Sau khi
logits cùng kết quả fold đã kiểm hash, N03 bỏ checkpoint tạm của fold đó. Dự đoán,
nhãn score, source snapshot và metadata vẫn ở output riêng tư; không commit ZIP này.
Checkpoint group-CV seed 42 phục vụ ML_SPEC §17.2 thuộc các run sau, không nằm trong
chính sách dọn N03.

## 4. Điều kiện bàn giao N03

Run dở chỉ báo `pending`; không có lựa chọn B* cuối cùng. Khi đủ mọi fit đã đăng
ký, `summary.json` ghi B*, rate, SD_L0, metrics từng fold và pooled OOF, cùng hash
identity. Đối chiếu aggregate trước khi ghi `reproducibility/metrics/backbone_screen.json`
và quyết định N03. Giữ dự đoán/nhãn từng dòng ở thư mục private.

N03 là chọn thiết kế trên Train CV, có selection bias. Không dùng điểm này làm
kết quả Test, không chọn seed tốt nhất, không calibration Dev trong bước này.
Sau khi cập nhật và rà tài liệu, mới chuyển sang task tiếp theo theo ROADMAP.
