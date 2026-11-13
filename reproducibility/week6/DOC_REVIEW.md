# Rà tài liệu Week 6

Ngày 07/11/2026. Phạm vi: toàn bộ 39 tệp Markdown được Git theo dõi trước lượt Week 6 và các tài liệu Week 6 mới. Đã đối chiếu trạng thái với mã, artifact tổng hợp, phân công, gate và kết quả kiểm local. Validator kiểm liên kết/cấu trúc; nội dung được rà riêng.

| Nhóm tệp | Kết quả rà |
|---|---|
| AGENTS, CONTRIBUTING, README, mẫu PR | Giữ quy trình D-63, không thêm required checks. CONTRIBUTING/README dẫn tới bước Week 6 và bằng chứng hiện hành |
| PROJECT_SPEC, DATA_SPEC, ML_SPEC, SYSTEM_SPEC | Giữ các hợp đồng, hash, nhãn và gate. Cập nhật trạng thái triển khai và sổ D-72/D-73; DATA_SPEC không cần sửa |
| PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, PROJECT_GUIDE_VI | Đồng bộ D05 merge, B01/D06/B02/B03 local hoàn tất, M1 bàn giao; N01/N02 GPU và các việc Minh còn chờ. Lịch và chủ sở hữu giữ nguyên |
| DELIVERABLES, WEEK6_HUY_VI, progress/PROGRESS_WEEK6_VI | Bản nháp dựa trên số thật, thêm mean/SD và F1 từng lớp. Chưa ghi đã nộp, chưa đóng gate hoặc ứng dụng |
| PREPROCESSING_VI, data/README, models/README | Phân biệt máy Minh thiếu fold trong D05 với máy Huy đủ fold. Cache v2 giữ hash; M1 chỉ dùng tích hợp G1, chưa phải bundle phát hành |
| KAGGLE_SETUP_VI, annotation/CONG_CU_GAN_NHAN, CHAY_LABEL_STUDIO_VI, HUONG_DAN_GAN_NHAN | Dẫn tới runner và bundle Week 6; không thay hướng dẫn 3.3.0, không thay nhãn. A03 cần hai bộ nhãn độc lập |
| data/DATASET_CARDS, data/DATA_UPGRADE_VI, REFERENCES | Giữ facts, nguồn và bảng lịch sử; chỉ cập nhật ghi chú trạng thái mới hơn trong DATA_UPGRADE_VI |
| docs/history, docs/proposal | Hồ sơ có ngày và đề cương đã phát hành giữ nguyên; không dùng chúng để khẳng định tiến độ hiện hành |
| writing/IT_TERMINOLOGY, STE_POLICY_VI, STE_AUDIT | Thuật ngữ và chính sách giữ nguyên; thêm audit Week 6, áp dụng STE-INSPIRED cho phần tiếng Anh mới |
| reproducibility/README, decisions, folds, week4, week5, d05 | Thêm đầu mối Week 6 và kết quả D-72/D-73. Giữ nguyên hồ sơ có ngày, frozen hashes, thất bại và job bị dừng |

Không phát hiện mâu thuẫn nội dung còn mở trong các phần bị ảnh hưởng sau sửa. Việc thực thi còn thiếu được ghi rõ trong checklist và PROJECT_STATUS: xác nhận thảo luận A03, nhãn A04, GPU N01/N02, ReviewInsight/API/web/Cloud Run của Minh, nghiệm thu nhóm và nộp B06. Không xem kết quả local là CI hoặc merge.

Các tệp bằng chứng chỉ chứa số tổng hợp và hash. Notebook sạch output; các hình mới đã kiểm trực quan. Không đưa task, nhãn, vocabulary, OOF hoặc dữ liệu corpus lên Git. Kết quả lệnh cuối nằm trong [validation.json](validation.json).

## Chuẩn bị giao diện calib SV1

Theo yêu cầu mở giao diện ngày 07/11, đã tạo project local riêng ID 2, nhập đúng bundle mù 50 câu và xác minh không có annotation/prediction. Năm task và bốn annotation đang có trong database Week 5 giữ nguyên; không thay các snapshot lịch sử về vòng thử công cụ. Cập nhật hướng dẫn Week 6, hướng dẫn mở Label Studio, PROJECT_STATUS và CHANGELOG; các phần dữ liệu, khoa học, phân công và gate không đổi.

Hai lệnh tự khởi động server bị bộ duyệt tự động chặn, chỉ trả `blocked by policy`. Theo yêu cầu mới của Huy, giữ lệnh mở trực tiếp trong hướng dẫn, bỏ launcher và các script tạo một lần đã dùng xong; chưa tuyên bố đã mở giao diện hoặc bắt đầu gán. Backup database giữ riêng tư.

## Kết quả hiệu chỉnh A03

Ngày 07/11, Huy báo đã gán xong và cung cấp export tại đường dẫn đã thống nhất. Export có đủ 50 task, mỗi task đúng một annotation hoàn chỉnh; không có lượt hủy hoặc prediction. Import qua kiểm bundle, hash nguồn và span codepoint, tạo `calib.SV1.jsonl` riêng tư. Agreement với tệp SV2 gốc ghi F1 0,883721 và 0,827815; không cần vòng hai. Chỉ thêm hai artifact tổng hợp theo kế hoạch: `agreement/calib.json` và `agreement.md`; không tạo script tạm hoặc sao chép nhãn SV2.

Đã rà lại các Markdown được Git theo dõi và tài liệu Week 6 mới để tìm trạng thái A03 cũ. Đồng bộ README, PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, hướng dẫn Week 6/công cụ, bản nháp B06 và checklist. PROJECT_SPEC chỉ cập nhật trạng thái; hợp đồng dữ liệu/ML/gate giữ nguyên. SYSTEM_SPEC đưa agreement vào danh sách script hiện có. Các snapshot setup và audit có ngày vẫn giữ trạng thái tại thời điểm tạo. Chưa xác nhận thảo luận khác biệt, gán dev, GPU, gate nhóm hoặc đã nộp.

Kiểm sau nhập và tính agreement: `ruff check .` đạt; `mypy src` đạt với 57 tệp; `pytest` có 270 passed, 3 skipped trong 90,41 giây, exit 0. JVM vẫn in diagnostic Windows khi khởi tạo; suite hoàn tất. Ba kiểm tokenizer bỏ qua do thiếu tài nguyên local. Validator tài liệu có 652 kiểm đạt, 0 lỗi; `git diff --check` đạt. Nhãn và export mới đều bị Git bỏ qua.

## Sửa đường dẫn Input của notebook Kaggle

Ngày 07/11, ảnh Huy cung cấp cho thấy wheel đã gắn trong Input nhưng glob ở đường dẫn cố định trả rỗng trước khi cài package. Tái lập cùng lỗi bằng bundle giả ở đường dẫn lồng nhau. Sửa hai cell khởi động để tìm đúng một bundle code và data theo file/thư mục đi kèm; không đoán tên tài khoản hoặc chọn tùy ý khi có nhiều bản.

Rà lại Markdown theo dõi bởi Git và các tài liệu Week 6 để tìm đường dẫn cố định. Cập nhật IMPLEMENTATION_PLAN mục 4.4, hướng dẫn Week 6, CHANGELOG và ghi chú D-72. README, ROADMAP, PROJECT_STATUS và các spec vẫn phân biệt code local với smoke/timing GPU chưa hoàn tất; không cần đổi gate hoặc tiến độ. Giữ nguyên wheel, ZIP đầu vào và các snapshot kiểm có ngày. Notebook giữ chín cell, metadata/ID và output sạch; chưa chạy end-to-end trên Kaggle. Bảy regression khởi động dùng bundle giả và mock lệnh pip, không đọc dữ liệu corpus.

Kiểm sau sửa mount: `ruff check .` và `mypy src` đạt; suite có 277 passed, 3 skipped trong 89,19 giây, exit 0. Diagnostic JVM Windows vẫn xuất hiện; ba skip do tài nguyên tokenizer local chưa có. Validator notebook đạt và ghi chưa thực thi; validator tài liệu có 652 kiểm đạt, 0 lỗi. `git diff --check` đạt; hash hai ZIP vẫn khớp hồ sơ đóng gói. Không tạo helper hoặc bản sao Dataset mới.

## Bằng chứng N01 do Huy cung cấp

Ngày 07/11/2026, đọc notebook Kaggle mới: 13 cell, không có output loại `error`, đã in summary và đường dẫn ZIP smoke. Ghi N01 đạt điều kiện chạy thử một fold. Giữ N02, budget, A03/A04, việc Minh và gate nhóm theo bằng chứng riêng. Chưa tải checkpoint, dự đoán hoặc registry để kiểm byte độc lập.

Rà Markdown được Git theo dõi và tài liệu Week 6. Đồng bộ README, PROJECT_SPEC phần trạng thái, PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, PROJECT_GUIDE_VI, hướng dẫn Huy, bản nháp B06 và checklist. Các đoạn audit có ngày giữ trạng thái tại lúc kiểm. Bổ sung ghi chú D-72 về ZIP bị Kaggle giải nén và khôi phục đúng byte từ commit ghim. Không sửa pin, hash, nhãn hoặc tiêu chí khoa học. Giữ nguyên notebook Huy xuất; không thêm file phụ.

Kiểm sau cập nhật: `mypy src` đạt với 57 file. `pytest -q` có 277 passed, 3 skipped trong 94,99 giây, exit 0. Diagnostic JVM Windows đã biết vẫn xuất hiện. Validator cấu trúc notebook đạt với 13 cell; trợ lý không thực thi notebook. `ruff check .` còn SIM117 và F811 trong bản `jupyter.ipynb` Huy tải về. Đây là lỗi lint của cặp `with` lồng nhau và import lặp, không phải exception trên Kaggle. Kiểm Ruff khi chỉ loại notebook bằng chứng đạt; kết quả đó không thay trạng thái lỗi của lệnh kiểm toàn bộ. Giữ nguyên file nguồn và output. Rà 39 Markdown được Git theo dõi; các mô tả GPU pending còn lại thuộc snapshot có ngày.

Validator tài liệu có 658 kiểm đạt, 0 lỗi. `git diff --check` đạt. Hash notebook vẫn khớp bằng chứng đã ghi. Ghi chú D-72 phân biệt trạng thái pending ban đầu với phần còn chờ sau các follow-up.

## D-74 — sửa lỗi N02 và khởi tạo notebook

Huy yêu cầu sửa toàn bộ lỗi của bản notebook timing mới. File nhận có hash `9d4a9365b82e889be2e0735433ed408d44350a3a2bcf141fa2f143f492c35f47`. Đã ghi traceback và quyết định trước khi sửa. Hai regression Rust tokenizer tái hiện cùng `AttributeError` của API builder cũ. Adapter mới dùng lời gọi tokenizer công khai, kiểm content ID giữ nguyên và giữ chính sách từ/độ dài/mask.

Đã kiểm ba tokenizer thật ở revision ghim, cả trường hợp câu dài, từ quá dài và cửa sổ mô tả. Đã chạy hết năm nhánh N02 với tokenizer thật, encoder một tầng và dữ liệu giả trên CPU. Lần thử tổng hợp đầu tiên giảm vocabulary quá mức cho fixture và gây index lỗi; dùng vocabulary của config ghim đã giải quyết lỗi fixture. Không thay model code để che lỗi đó và không dùng thời gian CPU làm số GPU.

Hai notebook giữ thứ tự và ID cell. Xóa output/count/timestamp thực thi cũ vì chúng không đại diện cho code sửa. Ghi NOT EXECUTED, giữ số tổng hợp N01 trong checklist. Bổ sung cài lại wheel, xóa import VietTrust cũ, kiểm phiên bản/tokenizer, khôi phục ZIP đúng hash và chặn xuất kết quả cũ khi fit lỗi. Tách output theo hash wheel để không sửa hoặc tái dùng sai lần chạy trước.

Đã rà Markdown được Git theo dõi và tài liệu Week 6 mới. Cập nhật quy trình IMPLEMENTATION_PLAN mục 4.4, hướng dẫn Huy, PROJECT_STATUS, ROADMAP, bản nháp B06, checklist, bảng quyết định PROJECT_SPEC, CHANGELOG và STE_AUDIT. Giữ trạng thái N01 đã có bằng chứng và N02 CUDA còn chờ. Không đổi phân công, lịch, pin, hash corpus, số liệu cũ hoặc gate.

Đã build lại wheel và code archive tại các đường dẫn cũ; ghi hash mới và hash trước sửa trong `kaggle_package.json`. Giữ nguyên data archive. Wheel khớp đủ 57 file Python và nhập đủ 57 module trong tiến trình cô lập; kiểm được ba tokenizer thật. Thiếu CUDA vẫn dừng trước dữ liệu. Không tạo launcher, bản sao data bundle hoặc kết quả GPU thay người dùng.

Kiểm code: `ruff check .` đạt trên cả notebook sửa, `mypy src` đạt 57 file. `pytest -q` có 288 passed, 3 skipped trong 80,20 giây, exit 0. Diagnostic JVM Windows đã biết vẫn xuất hiện. Kiểm cuối cấu trúc notebook, tài liệu và diff ghi trong `validation.json` mục `d69_repair`.

Huy phát hiện phần Markdown mới trong hai notebook bị lưu thành dấu hỏi thay cho chữ tiếng Việt. Đã khôi phục văn bản bằng UTF-8 và kiểm lại dấu tiếng Việt. Giữ nguyên toàn bộ code cell, ID, metadata và output; cập nhật hash notebook trong `artifact_audit.json`. Đã rà các Markdown được Git theo dõi: đây là sửa cách hiển thị chữ, không đổi quy trình, trạng thái Week 6, giao thức hoặc gate. CHANGELOG ghi nhận sửa lỗi. Kết quả kiểm lần này nằm trong `validation.json` mục `notebook_text_repair`; notebook vẫn NOT EXECUTED.

## N02 — bằng chứng CUDA và ngân sách D-75

Huy cung cấp `viettrust-week6-huy.ipynb` với hash `6249318b456660b1d563cec7fd4dc73fd623816e6a4bc8f97cbdfe0a606d9d09`. Đã kiểm đủ năm job timing, thứ tự thực thi, CUDA/Tesla T4, batch 16, counts fit/stop/score và phép cộng thời gian. Không có output loại error; không chọn backbone hoặc đánh giá held-out. Giữ nguyên notebook và output do Huy cung cấp, không thực thi lại hoặc chỉnh metadata. File `jupyter.ipynb` cũ không còn trong workspace; quy trình tái lập nay dẫn tới notebook mẫu hiện có.

Đã tính bảng Target 97 fit từ số đo thật, dùng 10 epoch làm kịch bản dự toán và hệ số refit toàn Train 1,7. Tính riêng 33 lần tạo cache M5 cùng khoản dự phòng 25%. D-75 ghi 39,809 giờ so với khoảng 48,533 giờ còn lại do Huy báo, quyết định chưa cắt Target và giới hạn ngoại suy. Không suy ra `final_epochs`, backbone hay kết quả chọn mô hình từ timing. Chưa xác nhận tải ZIP riêng tư hoặc kiểm byte checkpoint/config/registry độc lập.

Đã đọc lại 39 Markdown được Git theo dõi và tài liệu Week 6 mới, đồng bộ các phần trạng thái hiện hành, hướng dẫn, bảng quyết định và bản nháp B06. Giữ snapshot, quyết định và audit cũ theo thời điểm tạo; ghi rõ pending trước D-75 khi cần. Không đổi giao thức khoa học, corpus, pin, hash nguồn, phân công hoặc gate. Kết quả kiểm lần này nằm trong `validation.json` mục `n02_cuda_evidence`. Không tạo tệp helper, bản sao dữ liệu hoặc bản sao kết quả.

Kiểm suite đầu tiên có 2 lỗi FileNotFoundError do hai regression guard đọc tên tải xuống `jupyter.ipynb` đã không còn. Đã chuyển nguyên các kiểm hành vi sang notebook mẫu, tách preflight khỏi cell fit để guard session chạy trước import hoặc truy cập dữ liệu. Notebook mẫu có 10 cell, giữ mọi ID cũ và thêm một ID cho preflight; file kết quả Huy gửi vẫn giữ nguyên. Không bỏ test, bỏ assertion, tạo lại bản tải xuống hoặc đổi code mô hình để làm test qua.

Khi Huy hỏi có cần tải ZIP lớn hay không, đối chiếu lại ML_SPEC §15 và đầu ra runner. N02 đã có số đo và ngân sách; cần giữ JSON gốc về run/config/result, không cần tải checkpoint một epoch và cache mô tả tạm. Sửa các hướng dẫn hiện hành để ZIP metadata nhỏ thay được ZIP đầy đủ của riêng lượt timing này. Giữ yêu cầu artifact cho các thí nghiệm và release sau. Đã rà lại 39 Markdown được Git theo dõi, cập nhật D-75, CHANGELOG và hướng dẫn/trạng thái liên quan; snapshot cũ giữ theo thời điểm. Kết quả kiểm và xác minh gói metadata bằng fixture giả ghi trong `validation.json` mục `n02_metadata_retention`.

## Nhận JSON gốc N02 và xác nhận A03

Rà các mục còn chờ trong toàn bộ Markdown hiện hành phát hiện README vẫn yêu cầu hoàn tất B01, chuẩn bị EDA/baseline/Kaggle và gán calib. Đã thay bằng A04, B06, phần Minh và D07 theo lịch. Bảng chỉ mục reproducibility đã bỏ câu cũ phủ nhận bằng chứng GPU của hồ sơ Week 6.

Đã nhận ZIP metadata 17.419 byte trong đúng thư mục riêng tư. Kiểm đủ 12 JSON, CRC, cấu hình, kết quả và năm bản ghi registry, các hash corpus/fold/config cùng hash runtime source. So sánh trực tiếp đầu tiên với notebook cũ không đạt vì các số đo thời gian khác nhau. Đối chiếu tiếp cho thấy ZIP tự nhất quán và giữ cùng cấu hình/nguồn; ghi thành nguồn bằng chứng riêng, không thay số cũ hoặc bỏ qua sai khác. Dự toán theo ZIP là 39,424 giờ, vẫn trong quota Huy đã báo; giữ quyết định D-75 và dự toán ban đầu. Giá trị Git commit trên Kaggle vẫn chưa biết. Không giải nén, sao chép dữ liệu hoặc nhập các run có cùng ID nhưng số đo khác vào registry cũ.

Huy xác nhận đã thảo luận A03 và chưa bắt đầu A04; chưa có trả lời xác nhận nộp B06. Đóng A03, giữ A04/B06 và gate nhóm theo bằng chứng. Phân biệt phần kỹ thuật riêng của Huy đã hoàn tất với toàn bộ trách nhiệm chung Week 6. D07 giữ lịch có thể sang Week 7; không bắt đầu N03 trước G1. Rà lại 39 Markdown theo dõi bởi Git và tài liệu Week 6 mới; đồng bộ trạng thái, ROADMAP, kế hoạch, hướng dẫn gán nhãn, checklist và báo cáo. Snapshot cũ giữ nguyên theo thời điểm. Kiểm lần này ghi trong `validation.json` mục `week6_huy_completion_review`.

## Hướng dẫn CMD và tính độc lập A04 — 09/11/2026

Đối chiếu read-only database local: project aspect ID 3 có đúng 84 task và 0 task đã Submit, XML khớp bundle. Chưa thấy project type/match hoặc JSONL dev cuối trong lần kiểm. Cập nhật hướng dẫn Week 6 hiện có sang CMD, chỉ rõ dùng tiếp project ID 3, ba lượt gán, export/import và phần B06. Giữ nguyên database, bundle, nhãn và dữ liệu; không tạo helper hoặc bản gán AI.

Huy hỏi AI gán trước rồi người duyệt có tính là tự gán hay không. Đối chiếu DATA_SPEC §14.3 và guideline §1/§7: cách đó là nhãn AI hỗ trợ có người duyệt, không đáp ứng lượt độc lập SV1 hiện hành. Giải thích hệ quả theo giao thức đã có; không đổi hợp đồng, không đặt ngoại lệ hoặc biến kiểm định dạng thành kiểm chất lượng. Không yêu cầu gán xong toàn bộ A04 ngay trong Week 6; lịch hoàn tất vẫn Week 7. Ngày 09/11 đã thuộc Week 7 theo kế hoạch, N03 vẫn chờ G1. B06 chưa có xác nhận nộp.

Rà Markdown hiện hành và snapshot cũ; thay đổi tập trung vào hướng dẫn CMD, trạng thái A04, CHANGELOG và audit này. Các tài liệu lịch, guideline và spec tiếp tục điều khiển phạm vi. Kết quả kiểm lần này ghi trong `validation.json` mục `a04_cmd_guidance`.

## Nhập Excel A04 của Huy — 10/11/2026

Đã rà 39 Markdown được Git theo dõi cùng các tài liệu Week 6 local. Sửa trạng thái hiện hành tại README, PROJECT_SPEC, PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, hướng dẫn gán nhãn, hướng dẫn Week 6, báo cáo tiến độ và checklist. Giữ các xác nhận chưa bắt đầu A04 ngày 07–09/11 trong CHANGELOG và audit cũ làm lịch sử. Thay quy trình tạo lại project và gán lại bằng cách xem ba lượt đã nhập.

D-76 ghi việc Huy cung cấp Excel tự gán, nhập 84/10/168 annotation vào project hiện có và kiểm JSONL với nguồn đóng băng. Giữ nhãn gốc, 310 span, phiên bản guideline 3.3.0, thứ tự trộn và gate. Số hoàn tất thuộc lượt SV1; SV2, agreement trước thống nhất và bộ adjudicated còn chờ. B06 chưa có xác nhận nộp; không đóng G0/G1 hoặc việc của Minh. Nhãn và dữ liệu thô không được thêm vào tài liệu hoặc Git. Bằng chứng kiểm nằm trong `validation.json` mục `a04_excel_import`.

## Tích hợp hai nhánh và bàn giao — 10/11/2026

Rà 45 Markdown được Git theo dõi sau khi tích hợp `main` tại `0bd2fc6`. B07/B08 của Minh đã merge qua PR #90 và CI qua, vì vậy bỏ các dòng hiện hành còn coi baseline ReviewInsight là chưa có. Bản nháp B06 đã có IB/I0/I1 thật; việc nộp vẫn chưa được xác nhận. Giữ nguyên kết quả Huy, lịch, chủ sở hữu và các điều kiện G0/G1. D-77 ghi lỗi giao diện TF-IDF khi ghép code và kiểm tương đương hai dạng đầu vào; không chạy lại thí nghiệm để thay số đã ghi.

Minh giữ mã đã công bố D-67–D-71; Huy dùng D-72–D-76. JSON và notebook lịch sử không đổi byte vì đổi số quyết định; ánh xạ nằm trong D-77 và hồ sơ kiểm mới. Giữ nguyên notebook Huy xuất và gói N02 đã chạy; chúng không đại diện bản build mới của toàn bộ nhánh đã tích hợp. Các snapshot mô tả cache hoặc thư mục tạm cũ giữ giá trị tại ngày kiểm.

Đã đối chiếu năm thư mục tạm ngày 10/11: 3.204 file, 95.224.572 byte. Lệnh xóa bị duyệt tự động từ chối với thông báo `blocked by policy`; không file nào bị xóa trong lượt D-77. Đây là snapshot lịch sử, không phải dung lượng đã giải phóng.

**Cập nhật 11/11, D-80:** các lệnh xóa toàn bộ tmp cũ không còn áp dụng vì nội dung thư mục đã đổi. Bốn đường tạm khác đã vắng mặt khi kiểm lại; D-80 chỉ xóa những mục tmp được kiểm kê mới, giữ PDF renderer. [Báo cáo hiện hành](../../docs/history/REVIEW_AND_UPGRADE_PLAN_VI.md) và [inventory trước/sau](../reviews/architecture_2026_11_11.json) ghi phạm vi và kết quả thật. Không chạy lại lệnh dọn theo inventory cũ.

Ruff, mypy trên 63 source file và 341 test qua; ba test tài nguyên tokenizer bỏ qua. JVM vẫn có diagnostic Windows đã ghi trước đây nhưng pytest kết thúc exit 0. Hồ sơ `synchronization_delivery` trong `validation.json` ghi riêng kiểm local, push và CI; không coi chúng là nghiệm thu nhóm hoặc đã nộp B06.

Đã push phần tích hợp và sửa cài phụ thuộc CI. Tại `7ab0d28`, cả `ci` và `docs` qua; CI có 332 test qua, 1 bỏ qua, 11 loại theo marker. Run đầu mypy thiếu Matplotlib vẫn được lưu làm bằng chứng lỗi. Ghi trạng thái Git/CI mới vào hồ sơ thay vì viết lại snapshot cũ. Rà thêm chỉ mục dữ liệu và hướng dẫn Kaggle/A02: database hiện có cả nhãn calib/A04, không còn chỉ năm câu thử. Các thay đổi sau commit kiểm CI này chỉ là cập nhật hồ sơ/tài liệu, không đổi source hoặc workflow đã kiểm.

## Yêu cầu merge của Huy — 10/11/2026

Huy yêu cầu merge nhánh đã push vào `main`. Rà lại 45 Markdown; sửa trạng thái hiện hành và chỉ mục Week 6 để dẫn PR #91 làm nguồn commit/merge/CI. Các dòng chưa merge trong snapshot có ngày được giữ theo thời điểm; không coi đó là trạng thái hiện hành của PR. Không thay code hoặc quy tắc gán nhãn. G0/G1, B06, A04 chung và dọn thư mục tạm giữ trạng thái và chủ sở hữu đã ghi. Kiểm local và GitHub trước bàn giao được ghi riêng trong `validation.json` mục `authorized_merge`.
