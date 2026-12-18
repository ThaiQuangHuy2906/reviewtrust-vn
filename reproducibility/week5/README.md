# Week 5 — Huy (SV1)

Kế hoạch thực thi: `docs/IMPLEMENTATION_PLAN.md` mục D03, D04, B01 và lịch theo người ở mục 9.2. Bắt đầu 30/10/2026 trên nhánh local `feature/week-five-foundations`.

**Trạng thái 01/11/2026:** Huy đã xong phạm vi Week 5. [PR #85](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/85) đã merge kết quả vào `main` tại commit `b2e53a4`. Xem [delivery.json](delivery.json) và [PROJECT_STATUS](../../docs/PROJECT_STATUS.md) để biết bằng chứng CI và việc tiếp theo. Các lượt kiểm local bên dưới giữ kết quả của lần chạy trước bàn giao; D-61 có bằng chứng kiểm trong [doc_sync_validation.json](doc_sync_validation.json).

**Rà soát trước Week 6 (D-62):** Huy xác nhận notebook Kaggle đang Private. Không còn việc bắt buộc của Huy thuộc Week 5 chưa làm theo lịch đã thống nhất. Kết quả kiểm đồng bộ lưu trong [doc_sync_validation.json](doc_sync_validation.json). Các ghi chép kiểm dưới đây vẫn là lịch sử, không phải các lượt chạy mới.

## Ràng buộc

- Đợt triển khai ban đầu giữ các sửa đổi Week 4/D-57 và chưa có quyền commit/push. Huy sau đó yêu cầu push rồi yêu cầu merge kết quả Week 5 ngày 01/11/2026. Phần bàn giao và tích hợp được ghi riêng trong các follow-up của D-61.
- Giữ nguyên corpus, nhãn, chia tập và bốn manifest đã đóng băng. Chỉ ghi kết quả tái lập fold vào thư mục tạm riêng tư.
- Hash và commit nguồn đã kiểm trước khi đọc dữ liệu. Không ghi văn bản, nhãn riêng tư hoặc khóa sản phẩm ra nhật ký và Git.
- ViSpamReviews Dev/Test chỉ kiểm cấu trúc không nhãn; UIT-ViSD4SA Test chỉ kiểm hash/số dòng trước G2. Ngoại lệ Dev của R1 được giữ trong API và chỉ kiểm bằng fixture giả. Test loader dùng dữ liệu giả cho các đường có nhãn ngoài Train.
- D-38 đã chốt v2 sau khi Huy xác nhận nhóm thống nhất ngày 30/10/2026. D03/D04 giữ văn bản gốc và nhóm đã đóng băng; D05 thuộc Minh sẽ triển khai tiền xử lý v2.

## Checklist

- [x] Kiểm môi trường, commit nguồn và các hash corpus đã đăng ký.
- [x] D03: 10 test đơn vị (7 ca đầu và các regression); loader, schema, nhóm sản phẩm; 2 test dữ liệu thật qua. Schema map riêng tư đã ghi một lần, 14 trường chuẩn.
- [x] D04: 8 test đỏ → xanh; inner split; tái lập bốn hash hai lần trong thư mục tạm; manifest gốc không đổi.
- [x] B01: bắt đầu các hàm đo lường; 9 test công thức đỏ → xanh. Chưa chạy mô hình hoặc đánh giá Dev/Test.
- [x] D-38: nhóm chọn v2; quyết định và các đặc tả liên quan đã cập nhật, D05 vẫn chưa triển khai.
- [x] Label Studio: export UI của Huy đã nhập đủ 5 câu tự viết với `--offset-unit codepoint`; emoji, NFD, hai cặp và câu không span đều qua kiểm kỹ thuật. Bằng chứng ở `annotation_smoke.json`.
- [x] Kaggle: ảnh kết quả và JSON của Huy xác nhận GPU/CUDA, phép tính GPU và HTTPS đều qua. Huy xác nhận đã Save và Stop session. Runtime: Python 3.13.15, PyTorch 2.11.0+cu128, Tesla T4.
- [x] Chạy Ruff, mypy, toàn bộ pytest, kiểm tài liệu và review độc lập; hai lỗi review đã có regression đỏ → xanh.
- [x] D-60: bản UI gọn theo góp ý của Huy đã tạo ở `data/annotations/labelstudio/week5_compact.SV1`; kiểm tương tác và ảnh xem trước bằng frontend đã cài.

## Phụ thuộc

D04 dùng schema và nhóm sản phẩm của D03. B01 chỉ dùng số giả trong đợt này. Label Studio dùng công cụ A02 hiện có. D05 thuộc Minh; nhóm đã chốt D-38 v2 nhưng D05 chưa triển khai.

## Bằng chứng

- Python 3.11.9; pandas 3.0.5; NumPy 2.4.6; scikit-learn 1.9.1; SciPy 1.17.1.
- ViSpamReviews: `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4`.
- UIT-ViSD4SA: `0a503883101dd6ead3c55a4c4a3e382d35981c6a`.
- `verify_corpora(Path('data'))`: PASS cho các hash đã đăng ký ở `data/fingerprints.py`.
- Lần kiểm đầu không import được package qua `python -c` vì môi trường chưa cài editable. Dùng `src/` cho lệnh kiểm, theo quy ước script hiện có; không đổi bộ phụ thuộc.
- Baseline trước triển khai: 42 test qua.
- D04: `scripts/make_folds.py data/raw/vispamdetection tmp/week5-folds-20261030-1` và lần 2 với hậu tố `-2` đều PASS. Cả hai so đủ bốn hash và supports; `originals_unchanged=true` bao gồm `folds.md`.
- Giao diện manifest: giữ lớp metadata gồm `manifest`, `rule`, `sklearn_version`, `assignments_sha256`, `assignments`, giống artifact đã đóng băng. Hash so trên mapping `assignments`, không trên byte của tệp tái lập.
- Giao diện lưu: `save_manifest(..., directory=...)` yêu cầu thư mục đích tường minh, cấm thư mục manifest đã đóng băng. CLI chỉ chấp nhận thư mục tạm và không ghi đè.
- B01 Week 5 chỉ triển khai `metrics.py`. Calibration, bootstrap, Holm, Wilson và evidence hit vẫn thuộc phần hoàn tất B01 ở Week 6.
- mypy phát hiện scikit-learn không có stub/`py.typed`; thêm ngoại lệ import cho `sklearn.*` như pandas/yaml. Kiểm strict của mã dự án giữ nguyên.
- Review độc lập phát hiện hai lỗi: gate dựa trên đường dẫn source không hoạt động trong wheel/Kaggle; test gate phụ thuộc tag thật của checkout. Đã thêm verifier `has_gate(tag)` cho runner và test cố định hai trạng thái bằng dữ liệu giả. Kiểm Git mặc định dùng `refs/tags/design-freeze`; thiếu Git thì chặn nhãn. Các regression đã quan sát đỏ → xanh, 27 test tập trung qua sau sửa.
- Lượt full suite trước sửa review: 69 test qua. Sau sửa: 71 test qua; Ruff qua, mypy qua 26 tệp nguồn; kiểm tài liệu 458 qua, 0 lỗi. `git diff --check` qua. CI GitHub chưa chạy trong tác vụ local này.
- Công cụ sẵn có trong `.venv`: pytest 9.1.1, Ruff 0.17.2, mypy 2.4.0, setuptools 65.5.0; lõi dữ liệu khớp bản ghim. Để kiểm đúng bản ghim của repo, đã cài riêng pytest 9.2.0, Ruff 0.17.3 và mypy 2.4.1 vào `.cache/week5-checks`; giữ nguyên `.venv`. Kết quả lượt bản ghim ghi ở `validation.json` sau khi chạy xong.
- Lượt bản ghim: Ruff 0.17.3 PASS; mypy 2.4.1 PASS trên 26 tệp; pytest 9.2.0 PASS 71 test (56,25 giây). Sau cập nhật D-38 và hướng dẫn Kaggle, kiểm tài liệu PASS 461, 0 lỗi. Bằng chứng tổng hợp: `validation.json`.

## Label Studio và Kaggle

- Đã tạo `.venv-ls` bằng Python 3.11 và cài Label Studio 1.23.2. `pip check`: không có phụ thuộc hỏng. Môi trường này tách khỏi `.venv` nghiên cứu.
- Đã xuất bundle riêng tư `data/annotations/labelstudio/week5_smoke.SV1`: 5 câu tự viết, `--task aspect --subset calib --annotator SV1 --smoke`. Không rút hay gán corpus.
- **Server/project:** trước đó kiểm duyệt tự động từ chối hai lệnh mở server của trợ lý với lý do `blocked by policy`. Huy sau đó tự mở bằng CMD; trợ lý quan sát HTTP 200 tại trang đăng nhập. Ảnh của Huy xác nhận project có 5 task, chưa có annotation đã Submit. Không có lệnh mở server bổ sung của trợ lý.
- **Giao diện D-59:** dùng bundle mới `data/annotations/labelstudio/week5_ui.SV1`. Bản cũ và các bản thử được giữ nguyên. Preview dùng tài nguyên frontend của Label Studio 1.23.2 đang cài, ghép trong bộ nhớ qua Playwright; không mở server mới, không đăng nhập hay đổi project của Huy. Chỉ dùng câu tự viết. Chọn `trâu → Pin → Tích cực` tạo cặp `BATTERY#POSITIVE` ở `[6, 10]`; thiếu cặp bị chặn, không có đoạn vẫn hợp lệ. Kiểm bản rộng 1440 px, bản hẹp 320 px và cỡ chữ tính toán 200% ở 900 px với tên sản phẩm dài: không tràn ngang; đã kiểm ảnh và sửa khoảng cách dòng. Độ tương phản đo cho số bước, ô hướng dẫn và placeholder lần lượt 6,70 / 7,27 / 4,76. Ảnh riêng tư ở `tmp/week5-guided-preview/`.
- **PASS — vòng UI của Huy:** tệp `data/annotations/week5-guided-ui-export.SV1.json.json` đã nhập thành công 5 bản ghi vào `data/annotations/week5-guided-smoke.SV1.jsonl`. Giữ nguyên cả hai tệp. NFD dùng đoạn chọn ngắn hơn ví dụ; câu nhiều cặp cũng dùng các đoạn ngắn hơn, nhưng mọi offset đều khớp nguyên văn và các cặp mong đợi đều đủ. Đây là kiểm vận chuyển/định dạng của công cụ, không phải đánh giá chất lượng gán nhãn corpus. Không tự sửa span của Huy. Hướng dẫn tái kiểm ở `docs/annotation/CONG_CU_GAN_NHAN.md` mục 2.1.
- **PASS — Kaggle (bằng chứng do Huy cung cấp):** ảnh kết quả và JSON cho biết Python 3.13.15, PyTorch 2.11.0+cu128, GPU Tesla T4; `cuda_available`, `gpu_tensor_check`, `internet_https_ok` đều `true`. Huy xác nhận đã Save và Stop session. Đây là kiểm runtime/GPU/HTTPS trên mã tự viết, không phải kiểm tương thích wheel/phụ thuộc VietTrust hoặc kết quả mô hình. Trước đó, phiên trình duyệt của trợ lý không đăng nhập được vào tài khoản Huy; trạng thái đã cập nhật theo bằng chứng mới, không phải một lần chạy của trợ lý.
- Browser kiểm tra dùng Microsoft Edge headless qua Playwright CLI; snapshot nằm trong `.playwright-cli/` bị Git bỏ qua.
- Lần gọi `python -m build --wheel --no-isolation` không chạy vì môi trường chưa cài `build`. `pip wheel --no-deps --wheel-dir dist .` với backend build đã ghim đã qua. Wheel: `dist/reviewtrust-4.2.0-py3-none-any.whl`, SHA-256 `d035e3be7d5201a9ffd581ad2a638d074f74a4f928c6a0b774cc0560e296061d`. Import trực tiếp từ wheel qua; gate mặc định khi không có Git chặn nhãn, verifier giả trên ca synthetic và macro-F1 thử đều qua. Đây không phải kiểm GPU trên Kaggle.

## Các bước Huy đã tự kiểm và cách dùng lại

### Label Studio

**Đã hoàn tất vòng UI:** nguồn thực tế là `data/annotations/week5-guided-ui-export.SV1.json.json`; đầu ra đã kiểm là `data/annotations/week5-guided-smoke.SV1.jsonl`. Giữ nguyên cả hai tệp. Không chạy lại import vào tên đầu ra đã có và không cần gán lại năm câu.

Terminal VS Code của Huy dùng **Command Prompt (CMD)**. Cách mở/dừng server, áp dụng XML gọn và kiểm một export mới nằm trong [công cụ gán nhãn local](../../docs/annotation/CONG_CU_GAN_NHAN.md#5-chạy-nhanh-label-studio-bằng-windows-cmd-vs-code). Bản gọn đã có trong `week5_compact.SV1`; chưa có xác nhận đã áp dụng vào project của Huy. Khi mở lại, giữ thư mục database `huy-week5`; không import task lần hai. Lượt gán corpus cần bundle riêng và điều kiện A03/A04, không dùng kết quả năm câu thử.

### Kaggle

Đã qua theo kết quả Huy cung cấp và xác nhận Save/Stop session. Hướng dẫn tái kiểm Kaggle nằm trong [LOCAL_GPU_VI](../../docs/LOCAL_GPU_VI.md#6-phương-án-dự-phòng-trên-kaggle-gpu). Giữ notebook riêng tư. Runtime/PyTorch gốc của Kaggle ở trên không thay các bản ghim trong `requirements-kaggle.txt`; kiểm môi trường dự án sẽ làm ở N01. Không tải hoặc đánh giá Dev/Test trong lượt chuẩn bị tài khoản.

### D-38

Đã chốt v2 sau xác nhận của Huy: giải mã HTML entities một lần cho cả review và mô tả trước các bước cũ. Đặc tả và kế hoạch D05 đã cập nhật, gồm bản đồ offset về nguyên entity gốc và tách phiên bản cache. Chưa có bằng chứng v2 tăng F1; chưa triển khai D05 hoặc tái dùng cache cũ dưới tên v2.

## Kiểm D-59 ngày 31/10/2026

- Ruff PASS; mypy PASS trên 26 tệp nguồn; pytest PASS 86 test, gồm 15 test giao diện/chuyển nhãn mới; tài liệu PASS 461, 0 lỗi; `git diff --check` PASS.
- Test mới gồm lượt CLI xuất/nhập năm task giả, hai đơn vị offset, NFD, nhiều cặp và kiểm từ chối vùng thiếu/trùng/sai ID, đường dẫn thiếu/sai, metadata span lệch. Các test đã quan sát đỏ trước khi triển khai.
- `week5_ui.SV1/label_config.xml` khớp mã nguồn tại thời điểm tạo và hash sidecar; SDK Label Studio phân tích cấu hình thành công. Task và ánh xạ của bundle mới giống bản cũ.
- Bản xem trước tách khỏi project của Huy. Khi kiểm D-59, chưa có export từ Huy. Trạng thái vòng UI đã được cập nhật ở trên sau khi nhận export. Wheel đã ghi là bản trước D-59, chưa build lại cho giao diện mới.

## Cập nhật D-60 ngày 01/11/2026

- Huy xác nhận điểm cần sửa là quá nhiều chữ và phải cuộn nhiều. Bản gọn dùng hai vùng đọc/chọn nhãn cạnh nhau ở màn hình rộng; hướng dẫn còn một dòng; ghi chú một dòng và thêm bằng Enter.
- Chỉ bật sẵn công cụ đánh dấu `OPINION`; không chọn trước khía cạnh hoặc cảm xúc. Giao diện, bộ chuyển đổi và bản gán nhãn giữ cùng hợp đồng `guided_v2`.
- Kiểm độc lập phần mã annotation: không có finding xác nhận; 50 test annotation qua. Kiểm bố cục và tương tác bằng frontend đang cài thực hiện riêng, không dùng kết quả rà soát mã thay kiểm UI.
- Phần việc Week 5 của Huy đã có đủ bằng chứng local: D03, D04, bắt đầu B01, D-38, chuẩn bị Kaggle và vòng UI năm câu. Không đánh dấu B01 hoàn tất, không đánh dấu mốc G0/G1 hay CI trên `main` đã qua. Chưa commit hoặc push.
- So sánh cùng câu tự viết ở viewport 1440 px: panel D-59 cao 1.236 px (rộng 1.000 px), panel gọn cao 540 px (rộng 1.088 px). Màn 1280 px cũng cao 540 px; màn 320 px xếp dọc, không tràn ngang. Đây là đo bố cục trong preview, không phải đo tốc độ gán nhãn.
- Đã thử kéo chọn khi công cụ bật sẵn, chặn span thiếu cặp, chọn cặp, đổi cặp mà giữ span, thêm/sửa ghi chú đúng một giá trị, phím 1 và xóa vùng cùng taxonomy. Ghi chú thêm bằng Enter; khi sửa một ghi chú đã thêm, dùng nút Save của Label Studio.
- Kiểm chữ tính toán 200% với tên sản phẩm tự viết dài ở viewport 900 px: không tràn ngang và đã xem ảnh. Ảnh ở `tmp/week5-compact-preview/`; tất cả chỉ dùng câu tự viết.
- Preview có cảnh báo nội bộ `relationMode` và cảnh báo MobX khi xóa vùng trong frontend đang cài. Sau thao tác, vùng và taxonomy đã xóa, ghi chú giữ nguyên và kiểm hợp lệ trả true. Không sửa thư viện của Label Studio; chưa kiểm các cảnh báo này trên project đã đăng nhập của Huy.
- Để áp dụng: dán `week5_compact.SV1/label_config.xml` vào **Settings → Labeling Interface** rồi Save. Cùng `guided_v2`, cùng task và ánh xạ; không import lại task hoặc gán lại năm câu đã xong. Hướng dẫn ở `docs/annotation/CONG_CU_GAN_NHAN.md` mục 2.2.
- Kiểm cuối: Ruff PASS; mypy PASS trên 27 tệp nguồn; pytest PASS 87 test (60,97 giây); kiểm tài liệu PASS 461, 0 lỗi; `git diff --check` PASS. 16 test giao diện/chuyển nhãn qua; reviewer độc lập chạy 50 test annotation và không có finding xác nhận. GitHub CI chưa chạy. Bản export và JSONL riêng tư vẫn giữ nguyên hash sau tất cả các kiểm tra.
