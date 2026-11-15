# Week 6 — phần của Huy và cách bàn giao

**Bổ sung bàn giao 14/11/2026:** Minh đã tích hợp bundle C_none từ `VietTrust_C_none_D82_Minh.zip` làm mặc định API local theo D-90. [Hồ sơ B04](../reproducibility/b04/README.md) giữ nhận dạng và kiểm parity. Phần M1 gốc bên dưới là bàn giao Week 6 trước đó, vẫn giữ để đối chiếu. Không cần train lại hoặc thay bundle gốc.

Hướng dẫn này giữ quy trình Week 6 và bằng chứng đã có ngày.
Dùng [PROJECT_STATUS](PROJECT_STATUS.md) cho trạng thái hiện hành và
[Week 7](WEEK7_HUY_VI.md) cho bước tiếp theo của Huy.
Các lệnh dùng Terminal **Command Prompt (CMD)** tại thư mục gốc repo.
Phân công và điều kiện hoàn thành theo [ROADMAP](ROADMAP.md).

## 1. Kết quả đã chuẩn bị

- Các nghiên cứu case/weight là phần bổ sung sau Week 6. Bundle C_none riêng và cách kiểm hiện hành ở [hướng dẫn bàn giao](MINH_C_NONE_HANDOFF_VI.md); không xuất đè bundle A.

- B01: các hàm đánh giá và kiểm thống kê đã có test bằng dữ liệu giả.
- D06: tám hình EDA Train trong `docs/figures/`; notebook `notebooks/eda_train.ipynb` không lưu output riêng tư.
- B02/B03: CV Train đã chạy xong. Bảng pooled OOF và từng fold nằm ở `reproducibility/metrics/classical_cv.json`; dự đoán từng dòng nằm riêng trong `artifacts/week6/classical/predictions/`.
- M1 đã fit lại trên 14.284 dòng Train với `C=2`, xuất JSON và `.npy` tại `models/baseline_m1_week6/`. Loader đã kiểm khớp xác suất với pipeline gốc. Đây là mô hình chưa hiệu chỉnh để Minh tích hợp B04/B05/B11; chưa phải bundle phát hành.
- N01 đã qua theo notebook Huy xuất: M4/PhoBERT chạy một fold trên CUDA/Tesla T4. N02 đã có đủ năm epoch timing; [bằng chứng và D-75](../reproducibility/week6/README.md#n02--timing-cuda-và-ngân-sách-d-75) ghi dự toán 39,809 giờ, hạn mức khoảng 48,533 giờ do Huy báo và quyết định giữ Target.
- N02: đã tải gói JSON gốc 17.419 byte, kiểm đủ 12 file và đối chiếu registry/config/hash; không cần tải ZIP checkpoint/cache timing.
- A03: đã hoàn tất. Huy đã gán và nhập đủ 50 câu SV1; [agreement](../reproducibility/agreement.md) hai người đạt ngưỡng và Huy xác nhận đã thảo luận khác biệt. Lượt A04 của Huy cũng đã nhập và kiểm đủ ngày 10/11. Đã nhận đủ SV2 và tính agreement ngày 14/11. Huy xác nhận hai người thống nhất dùng SV1; bộ adjudicated đã kiểm, A04 hoàn tất (D-95).

## 2. Huy tự hoàn thành A03

**A03 hoàn tất ngày 07/11/2026.** File cuối là `data/annotations/calib.SV1.jsonl`, nhập từ `data/annotations/week6_calib_export.SV1.json`. Cả SV1 (0,883721) và SV2 (0,827815) đạt ngưỡng F1 với nhãn UIT là 0,7; không cần gán lại vòng hai. Huy xác nhận hai người đã thảo luận khác biệt theo DATA_SPEC §14.3. Kết quả tổng hợp ở [agreement.md](../reproducibility/agreement.md); nhãn gốc của corpus và nhãn độc lập không bị sửa.

**Project SV1 đã chuẩn bị ngày 07/11/2026:** `VietTrust - Week 6 - Calib - Huy SV1`, ID 2, trong database local `huy-week5`. Đã nhập đúng 50 câu, không có annotation hoặc prediction lúc bàn giao. Năm task Week 5 và các annotation cũ được giữ nguyên; database đã có bản sao lưu riêng tư. Không tạo project hoặc import lại 50 task này.

Để mở trên máy Huy, chọn **Terminal → New Terminal → Command Prompt** trong VS Code rồi chạy:

```bat
cd /d "D:\TAI_LIEU_HCMUS_K24\Năm 3 - Kì 1\Nhập môn học máy\Project-ML\reviewtrust-vn"
set "LABEL_STUDIO_BASE_DATA_DIR=%CD%\data\annotations\labelstudio\huy-week5"
set "LABEL_STUDIO_HOST=http://127.0.0.1:8081"
set "DEBUG=false"
set "COLLECT_ANALYTICS=false"
.venv-ls\Scripts\label-studio.exe start --no-browser --internal-host 127.0.0.1 --port 8081
```

Khi server báo sẵn sàng, mở [project calib SV1](http://127.0.0.1:8081/projects/2/data?labeling=1) để xem lượt đã hoàn tất, hoặc project dev ở mục 3 để làm tiếp. Giữ Terminal mở trong lúc gán nhãn. Nếu hiện trang đăng nhập, dùng tài khoản local cũ. [Hướng dẫn Label Studio](annotation/CHAY_LABEL_STUDIO_VI.md#1-mở-lại-hằng-ngày) ghi cách dừng/mở lại và xử lý lỗi. Dùng lệnh trực tiếp, không tạo file launcher. Hai lệnh trợ lý thử khởi động trước lượt calib từng bị bộ duyệt tự động chặn; đây là lịch sử trước khi Huy hoàn tất calib, không phải trạng thái của phiên hiện tại.

Các bước dưới mô tả cách thực hiện lần đầu. Lượt hiện tại đã xong gán và tính điểm; không import task, ghi đè nhãn hoặc chạy lại để thay kết quả đã lưu:

1. Mở Label Studio theo [hướng dẫn CMD](annotation/CHAY_LABEL_STUDIO_VI.md). Tạo project riêng cho calib SV1.
2. Dùng `label_config.xml` và import `tasks.json` từ bundle `data/annotations/labelstudio/week6_calib.SV1/`. Bundle có 50 câu, dùng giao diện `guided_v2`.
3. Gán độc lập theo [hướng dẫn hiện hành](annotation/HUONG_DAN_GAN_NHAN.md). Trong lượt gán, không xem nhãn của Minh hoặc nhãn gold. Câu không có ý kiến vẫn Submit với tập nhãn trống.
4. Export JSON của Label Studio, giữ riêng tư trong `data/annotations/`. Thay đường dẫn `--input` bên dưới bằng tệp export thật của Huy.

```bat
.venv\Scripts\python.exe -X utf8 -I scripts\annotation_import.py --task aspect --subset calib --annotator SV1 --data data --bundle data\annotations\labelstudio\week6_calib.SV1 --input data\annotations\week6_calib_export.SV1.json --offset-unit codepoint
.venv\Scripts\python.exe -X utf8 -I scripts\agreement.py calib data --sv2 D:\Downloads\calib.SV2.jsonl
```

Lệnh import mặc định ghi `data/annotations/calib.SV1.jsonl` và từ chối ghi đè. Agreement cần đủ hai bộ nhãn, đúng 50 câu đã đăng ký. Khi thiếu SV1, lệnh trả trạng thái pending và không tính điểm. Khi đủ, chỉ lưu số tổng hợp vào `reproducibility/agreement/calib.json` và `reproducibility/agreement.md`. Nếu kết quả yêu cầu vòng hiệu chỉnh bổ sung, thực hiện theo DATA_SPEC §14.3; không tự sửa nhãn để tăng điểm.

## 3. Bắt đầu A04

**Lượt SV1 của Huy đã hoàn tất ngày 10/11/2026.** Huy cung cấp Excel tự gán ngoài Label Studio và yêu cầu nhập vào ứng dụng. Đã nhập vào ba project hiện có, xuất lại bằng Label Studio và chạy importer gốc thành công. Giữ nguyên nhãn Huy cung cấp và văn bản task gốc; đủ 310 span khớp nguyên văn, hai review có tập cặp rỗng. [D-76](../reproducibility/decisions.md#d-76--import-huys-independently-annotated-a04-workbook) ghi nguồn và giới hạn kiểm kỹ thuật. Không cần gán lại hoặc import lại task.

| Lượt | Project hiện có | Đã hoàn tất | JSONL cuối trong `data/annotations/` |
|---|---|---:|---|
| Khía cạnh | [Aspect ID 3](http://127.0.0.1:8081/projects/3/data?labeling=1) | 84/84 | `dev.SV1.jsonl` |
| Loại sản phẩm | [Type ID 4](http://127.0.0.1:8081/projects/4/data?labeling=1) | 10/10 | `products_dev.SV1.jsonl` |
| Khớp sản phẩm | [Match ID 5](http://127.0.0.1:8081/projects/5/data?labeling=1) | 168/168 | `match_dev.SV1.jsonl` |

**Tính độc lập của nhãn:** [DATA_SPEC §14.3](DATA_SPEC.md#143-annotation-protocol) yêu cầu hai người gán độc lập, không xem dự đoán mô hình. Nếu AI gán trước và Huy duyệt, đó là nhãn AI hỗ trợ có người duyệt; không đáp ứng lượt SV1 độc lập theo giao thức hiện hành. Trợ lý có thể giải thích quy tắc bằng câu tự viết và kiểm kỹ thuật export, nhưng không gán sẵn các mục A04 để ghi thành nhãn độc lập của Huy.

1. Nếu server đã chạy, tải lại trang để xem nhãn vừa nhập. Nếu đã dừng, mở CMD thứ nhất và chạy server theo mục 2. Mở CMD thứ hai tại cùng thư mục repo để mở từng project:

   ```bat
   start "" "http://127.0.0.1:8081/projects/3/data?labeling=1"
   start "" "http://127.0.0.1:8081/projects/4/data?labeling=1"
   start "" "http://127.0.0.1:8081/projects/5/data?labeling=1"
   ```

2. Giữ bản Excel gốc và ba JSON export `week6_dev_aspect_export.SV1.json`, `week6_dev_type_export.SV1.json`, `week6_dev_match_export.SV1.json` trong khu vực riêng tư. Ba JSONL trong bảng đã qua kiểm nguồn đóng băng, sidecar, XML, schema và đối chiếu lại nhãn Excel. Đây là kiểm kỹ thuật, không thay adjudication hoặc chứng minh chất lượng ngữ nghĩa. Không chạy lại importer vào các JSONL đã có vì công cụ từ chối ghi đè.

3. Ngày 14/11 đã nhận và kiểm đủ SV2, đồng thời tính [agreement dev](../reproducibility/agreement/dev_20261114.json). Huy đã xác nhận hai người thống nhất dùng bộ SV1. Ba file `dev.adjudicated.jsonl`, `match_dev.adjudicated.jsonl` và `products_dev.adjudicated.jsonl` đã lưu trong `data/annotations/`, kiểm đủ 84/168/10 mục. [Hồ sơ D-95](../reproducibility/agreement/dev_adjudication_20261114.json) ghi nguồn và hash. A04 hoàn tất; hai bộ độc lập giữ nguyên. Ngày 15/11, Huy xác nhận hai người đã cùng rà nội dung, thảo luận và chốt nhãn ([D-98](../reproducibility/decisions.md#d-98--clarify-joint-annotation-review-in-the-data-report)); xác nhận này bổ sung phương pháp, không đổi nhãn hoặc số agreement. Không mở tập test trước `insight-freeze`; B06 và nghiệm thu nhóm giữ trạng thái ở PROJECT_STATUS.

## 4. Chạy N01/N02 trên Kaggle

**Lượt hiện tại đã hoàn tất và giữ hồ sơ:** `viettrust-week6-huy.ipynb` chứa đủ năm số đo N02 trên CUDA/Tesla T4, không có exception. D-75 đã ghi ngân sách. Gói JSON gốc đã tải vào `artifacts/week6/kaggle/` và kiểm đủ 12 file. Không cần chạy lại hoặc tải ZIP checkpoint/cache timing. Các bước sau dùng khi tái lập.

Gói Week 6 gốc nằm ở `artifacts/week6/kaggle/`; `reproducibility/week6/kaggle_package.json` là snapshot bất biến của gói đó. Khi tạo gói mới, `scripts/prepare_kaggle.py` ghi `manifest.json` vào thư mục output mới và không sửa snapshot Week 6. Cách đóng gói N03 theo hướng dẫn Week 7. Công cụ không upload.

1. Cập nhật Dataset **Private** `viettrust-code` bằng `artifacts/week6/kaggle/viettrust-code.zip` bản D-74. Giữ Dataset `viettrust-data` hiện có. Lần đầu mới cần tạo cả hai Dataset từ hai archive cùng tên.
2. Nhập `notebooks/kaggle_reviewguard_cv.ipynb` vào notebook Kaggle. Bản mẫu mặc định `smoke` để tái lập N01; đặt `MODE = "timing"` tại cell cấu hình khi cần tái lập N02. Giữ bản xuất có kết quả `viettrust-week6-huy.ipynb` làm bằng chứng.
3. Gắn đúng một bản của mỗi Dataset. Cập nhật Input code sang phiên bản vừa upload. Giữ notebook **Private**, bật GPU và Internet. Bấm **Run All** ở thanh công cụ. Phiên mới cần chạy lại từ đầu.
4. Chờ `INSTALL_OK`, `TOKENIZERS_OK`, `IMPORT_OK | CUDA_OK` và `DATA_HASH_OK`. Notebook cài lại wheel, xóa import VietTrust cũ và kiểm ba tokenizer trên từ tự viết trước khi fit. Bộ dữ liệu và code được tìm theo file đi kèm, không đoán đường dẫn mount.
5. Runner N02 đo một epoch cho M4 với ba xương sống, M5 và I2. Output ở `/kaggle/working/viettrust-week6/<BUNDLE_ID>/timing/`; `BUNDLE_ID` là 12 ký tự đầu SHA-256 của wheel. Đường dẫn in ở cell cấu hình. Mỗi wheel có thư mục riêng để giữ kết quả cũ và kiểm identity khi chạy tiếp.
6. Khi N02 chạy xong, giữ notebook cùng `summary.json`, `runs.json` và `config.json`/`result.json` của từng job theo ML_SPEC §15. Có thể nén riêng 12 JSON này thành `viettrust-week6-timing-records-<BUNDLE_ID>.zip`, tải vào `artifacts/week6/kaggle/` rồi dừng phiên. Không cần tải checkpoint/cache tạm của N02. ZIP đầy đủ có hậu tố `<MODE>-<BUNDLE_ID>` vẫn là lựa chọn nếu muốn giữ toàn bộ. Các run smoke/chọn mô hình và run sau giữ artifact theo yêu cầu tương ứng; mọi artifact riêng tư nằm ngoài Git.
7. Dùng số đo thật để tính `Σ(số fit × số epoch trung bình × giây/epoch) / 3600`. Số fit và thứ tự cắt theo [ML_SPEC §7.5](ML_SPEC.md#75-run-budget) và [§16.7](ML_SPEC.md#167-budget): Target có 86 fit ReviewGuard và 11 fit I2, chưa gồm phần contingent. Ghi rõ số epoch dùng để dự toán và quota hiện có; ghi quyết định ngân sách vào `decisions.md`. Chưa có số đo thì để pending.

`prepare_kaggle_data` tự khôi phục ZIP bị Kaggle giải nén vào `/kaggle/working/viettrust-data-runtime`. Hàm lấy đúng byte từ commit tác giả ở [DATA_SPEC mục 2](DATA_SPEC.md#2-acquisition-and-fingerprints) và kiểm hash trước khi dùng. Hàm giữ cache, manifest và dữ liệu UIT đã upload. Hàm không tạo lại ZIP từ CSV hoặc ghi đè byte khác. Không cần chèn cell khôi phục thủ công.

Lỗi N02 trước sửa: `XLMRobertaTokenizer` thiếu `build_inputs_with_special_tokens` trên Transformers 5.5.0. D-74 sửa adapter dùng API gọi tokenizer và kiểm content ID giữ nguyên. Hai regression đã tái hiện lỗi trước sửa; kiểm CPU và lần N02 CUDA mới đều đã qua. Giữ bằng chứng N01 của bản trước và kết quả N02 theo D-75.

Archive data chứa các byte nguồn đã kiểm hash, gồm cả tập held-out để giữ cấu trúc kiểm toàn vẹn. Việc lưu byte riêng tư không cho phép đọc nhãn held-out. Runner Week 6 chỉ dùng Train và UIT Dev cho I2. Không bắt đầu vòng chọn xương sống N03 trước G1.

## 5. Phần còn thiếu để đóng Week 6

Phần kỹ thuật riêng của Huy (B01, B02/B03, D06, N01/N02) đã có bằng chứng hoàn tất; JSON gốc N02 đã lưu và kiểm. A03 và lượt dev A04 của Huy cũng đã hoàn tất. A04 chung đã hoàn tất ngày 14/11: có hai bộ độc lập, agreement và bộ adjudicated theo xác nhận của nhóm (D-95). B06 là việc chung, chưa có xác nhận đã nộp. D07 đã đo ngày 13/11; kết quả ở hướng dẫn Week 7. B07/B08 của Minh đã merge qua PR #90, B04 qua PR #94. Minh đã xác nhận QA B05 local; B11 đã có URL Azure qua smoke HTTP/model thật theo D-93; số đo startup và giới hạn theo hồ sơ thử. Goal 4 đã merge qua PR #95; hồ sơ thử giữ giới hạn nghiệm thu. Gói M1 ở mục 1 là đầu vào bàn giao cho các việc ứng dụng.

Bản nháp [báo cáo tiến độ 1](progress/PROGRESS_WEEK6_VI.md) có kết quả Train thật và các ô đang chờ. Hai người bổ sung phần còn thiếu, xác nhận G0/G1 theo hợp đồng và nộp B06. Các kiểm local và bản nháp không tự xác nhận gate, CI, merge, triển khai hoặc đã nộp báo cáo.

Mở báo cáo bằng CMD:

```bat
code -r "docs\progress\PROGRESS_WEEK6_VI.md"
```

Huy rà số liệu và phần gán nhãn của mình, ghi tiến độ thực tế. Minh bổ sung ReviewInsight và ứng dụng bằng bằng chứng của Minh; nhóm kiểm yêu cầu [DELIVERABLES §3](DELIVERABLES.md#3-báo-cáo-tiến-độ), rồi nộp qua kênh môn học. Kênh và tình trạng nộp chưa được xác nhận trong repo; không suy ra đã nộp từ việc lưu bản nháp. N03 chỉ bắt đầu sau G1.
