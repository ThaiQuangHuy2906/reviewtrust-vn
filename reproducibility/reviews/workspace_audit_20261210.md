# Kiểm toán workspace VietTrust ngày 10–11/12/2026

**PASS WITH DOCUMENTED LIMITATIONS.** Baseline là `f465dda27dc793629ab2af2636146dfddba8a91f`. Đối tượng chính là checkout local. Các tag, nhánh remote và bằng chứng phát hành dùng để đối chiếu. Phần R06 cần quyền truy cập image đã triển khai để hoàn tất.

Kết luận trên ghi nhận lượt đầu. [Lượt kiểm toán độc lập](#tái-xác-minh-độc-lập-ngày-11122026) ghi các phát hiện bổ sung và trạng thái hiện hành.

## Baseline và ranh giới

- Git bắt đầu với `main` sạch. `git ls-remote` trả cùng SHA cho `origin/main`. Hai workflow `ci` và `docs` thành công trên SHA đó. `insight-freeze` trỏ tới `94645334c0e45e81f5d28de8d49b2cb6ee7c75fb`. `design-freeze` trỏ tới `717cb557de5155dc0a7934a936ea0dec0a5c46ba`. `release-1` trỏ tới `4cab208899815c3597bf053b95d0fb900d2dbd28`.
- G0 và G1 có bằng chứng nghiệm thu. G2a và G2 có tag, G3 có calibration niêm phong, G4 có biên nhận một lần và E06 đã công bố. R03–R05 là bằng chứng lịch sử của `release-1`. R06, R07 và W02–W04 vẫn mở. Issue #138 và #139 còn mở khi đối chiếu GitHub. [Trạng thái dự án](../../docs/PROJECT_STATUS.md) · [Hồ sơ phát hành](../release.md)
- Nguồn có thẩm quyền theo AGENTS.md. DATA_SPEC kiểm soát sự kiện dữ liệu, ML_SPEC kiểm soát giao thức, SYSTEM_SPEC kiểm soát runtime, PROJECT_SPEC §6 kiểm soát ngữ nghĩa hiển thị. Quyết định đã ghi có phạm vi và ngày riêng. [Checklist nộp bài](../../docs/submission_checklist.md) · [Quyết định](../decisions.md)
- Baseline có 674 tệp theo dõi, gồm 130 tệp `src/`, 97 tệp `tests/`, 60 tệp `scripts/`, 43 tệp `configs/`, 14 tệp `web/`, 138 tệp `docs/` và 168 tệp `reproducibility/`. Có 76 tệp Markdown, 17 PDF và 5 notebook. `data/` có khoảng 0,30 GB. `artifacts/` có khoảng 32,19 GB. Các số kích thước loại thư mục cache ẩn và chỉ thống kê tên loại tệp. Ba venv, cache, dữ liệu, nhãn, trọng số, kết quả theo dòng và thư mục build được kiểm kê qua tên, metadata, trạng thái ignore và hash theo phạm vi liên quan.
- Môi trường kiểm gồm Windows 11, PowerShell 5.1, Python 3.11.9, Ruff 0.17.3, mypy 2.4.1, pytest 9.2.0 và Node 24.14.1. Có Docker 29.10.1 Linux/amd64, RTX 3070 Laptop và PyTorch 2.15.0+cu132 trong venv GPU. Bộ kiểm runtime cục bộ dùng dữ liệu tự viết. Playwright 1.65.3 dùng Edge 158.
- Lượt pytest chung đầu tiên bị xen với sửa file. Một số fixture import script sau khi script đã đổi, nên kết quả lượt đó không dùng làm baseline. Baseline của CI chạy lại từ snapshot ZIP của đúng HEAD với thư mục pytest riêng. Browser baseline ghi 2 đạt, 6 lỗi do các module `.mjs` không khởi tạo.

## Checklist phát hiện

Có 28 phát hiện đã xác minh. Mức High có 6, Medium có 14 và Low có 8. Có 27 mục đã xử lý và xác minh. Hai pin của VT-A12 được sửa và kiểm trên image kế tiếp. Phần xác minh image đã triển khai còn vướng quyền truy cập bản phát hành. Các hạn chế kiểm toán và công việc theo kế hoạch nằm trong bảng độ phủ.

| ID | Severity | Loại và trạng thái | Mong đợi, lỗi và nguyên nhân | Sửa và bằng chứng |
|---|---|---|---|---|
| VT-A01 | Medium | Frontend · Đã sửa | Khi import thay dữ liệu, giao diện phải mở lại nút Phân tích. `web/js/product.js:318` bỏ lượt phân tích cũ nhưng cleanup bị ràng buộc với lượt đó. Nút và `aria-busy` bị kẹt. | Dùng chung thao tác đặt lại báo cáo. Trước sửa Node ghi 3 đạt, 1 lỗi. Sau sửa ca hoán đổi thứ tự hai phản hồi đạt trong nhóm Node. |
| VT-A02 | Medium | API · Đã sửa | JSON Pointer của OpenAPI phải giải được. `src/reviewtrust/serving/app.py:822` từng chèn schema Pydantic có bốn tham chiếu `#/$defs/` ở sai gốc. Client sinh từ OpenAPI có thể lỗi. | Dùng schema do FastAPI sinh và khai báo thêm CSV. Ca kiểm mọi tham chiếu OpenAPI đỏ rồi xanh. |
| VT-A03 | Medium | Quyền riêng tư · Đã sửa | SYSTEM_SPEC §3.6 yêu cầu luồng Tiki gửi yêu cầu không kèm cookie hay thông tin đăng nhập. Client tại `src/reviewtrust/serving/importer.py:239` dùng jar chung cho nhiều trang. HTTPX mặc định giữ cookie. | Xóa jar trong luồng tuần tự trước lượt kế tiếp. Fixture kiểm header giữa các trang. Các ca liên quan kiểm phân trang và dữ liệu cá nhân. Ca hồi quy đỏ rồi xanh. |
| VT-A04 | Low | API docs · Đã sửa | `/docs` dùng cho mọi bundle. `src/reviewtrust/serving/openapi_docs.py:8` từng ghi tên B04/M1 của bản thử mặc dù route là chung. | Dùng tiêu đề VietTrust API. Kiểm tra HTML trên endpoint đỏ rồi xanh. |
| VT-A05 | Medium | Truyền đạt khoa học · Đã sửa | M4 được chọn từ Train CV theo D-116 trước G2. `src/reviewtrust/serving/model_card.py:11` từng gán lựa chọn đó cho C2 trên Test. | Nêu nguồn Train CV và thời điểm quyết định. Assertion nêu D-116 đỏ rồi xanh. Các số C2 giữ theo bảng công khai. |
| VT-A06 | High | Bằng chứng triển khai · Đã sửa | Lượt R05 phải đo một bundle nhất quán. `scripts/load_test.py:155` từng tin ID readiness và đếm HTTP 200 từ bundle khác. Bằng chứng độ trễ có thể bị gắn nhầm release. | Kiểm trạng thái readiness, model card, ID dự kiến và mọi phản hồi thành công. Hủy worker còn lại nếu không khớp. 4 lỗi đỏ trước sửa, 6 test đạt sau sửa. Smoke 2 worker xác nhận hủy. |
| VT-A07 | Medium | Runbook · Đã sửa | Cần đổi revision theo digest trước khi đo R05. `docs/WEB_DEPLOYMENT_VI.md:28` từng đi từ đẩy image sang đo URL mà thiếu cập nhật và kiểm định danh. | Ghi bước cập nhật, xác nhận digest và truyền `--expected-bundle`. Đối chiếu SYSTEM_SPEC §9.3 và CLI. Receipt R05 lịch sử được bảo toàn. |
| VT-A08 | Low | Hồ sơ freeze · Đã đính chính | `reproducibility/freeze.md:74` ghi nhầm head M4 là dropout 0,1 và một lớp tuyến tính. ML_SPEC §6.1 và header safetensors E01 xác nhận head 768 → 256, LayerNorm, GELU, dropout 0,2 rồi 256 → 4. | Bổ sung đính chính trong chỉ mục reproducibility. Giữ byte hồ sơ freeze và checkpoint. |
| VT-A09 | Medium | Tái lập LaTeX · Đã sửa | Style và TeX đã khai báo hash phải có byte ổn định. Windows checkout đổi LF thành CRLF ở style và 6/24 tệp TeX có hash do thiếu thuộc tính EOL. | Ghim LF trong `.gitattributes`. Hai kiểm tra byte đỏ trước, xanh sau. XeLaTeX/BibTeX build 30 trang, không có lỗi TeX, tham chiếu thiếu hoặc overfull box trong log. |
| VT-A10 | Low | Đóng gói · Đã sửa | ZIP phải giữ tài liệu bootstrap và loại dữ liệu riêng tư. `docs/submission_checklist.md:149` từng không khớp với `git archive`. Hai README dưới data/models là công khai và có 9 liên kết tới chúng. | Sửa điều kiện kiểm archive và loại `artifacts/`. Thử ZIP trong bộ nhớ có 746 mục gồm thư mục, CRC hợp lệ và chỉ có hai README dưới data/models. |
| VT-A11 | Low | Tài liệu hiện hành · Đã sửa | `docs/DELIVERABLES.md:126` từng dùng tình trạng CI cũ. GitHub ghi hai workflow thành công trên baseline. | Giữ yêu cầu kiểm local D-107. Bỏ nhận định cũ về CI trong rubric hiện hành. Kiểm liên kết và so nội dung với GitHub. |
| VT-A12 | High | Phụ thuộc · Đã sửa local, phát hành còn chặn | Baseline `requirements-serving.lock` ghim filelock 4.2.4 và Transformers 5.5.0. `pip-audit` báo 32 advisory. Hai advisory Transformers liên quan đường xử lý tokenizer hoặc mã sinh tùy biến. Runtime dùng encoder và tokenizer ngoại tuyến từ bundle đã kiểm hash. | D-124 ghim filelock 4.3.0 và Transformers 5.10.2 riêng cho serving. PyPI đã rút bản thử 5.10.0. Hai phiên bản Transformers cho token ID, xác suất, logits M4 và I2, decision state và evidence giống nhau trên 19 review tự viết cho mỗi nền tảng CPU Windows và Linux/amd64. Báo cáo sản phẩm cũng giống nhau. Quét lock cuối ghi 0 advisory trong các gói scanner tra được. Scanner bỏ qua wheel PyTorch `+cpu`. Image `release-1` cần xác minh riêng theo digest. [D-124](../decisions.md#d-124--sửa-pin-bảo-mật-cho-image-kế-tiếp) |
| VT-A13 | Medium | Truyền đạt khoa học · Đã sửa | RQ4 dùng 214 gold-NO-SPAM làm tập chính. `src/reviewtrust/serving/model_card.py:213` chỉ chọn nhánh all 302. Trang Mô hình vì vậy thiếu kết quả chính. | Thêm cấu trúc và bảng gold-NO-SPAM. Giữ bảng đủ 302. Test dùng aggregate E07 đỏ rồi xanh, Edge kiểm số lượng hai tập. |
| VT-A14 | Medium | Tái lập bundle · Đã sửa | Cùng code và lock phải cho hash nguồn giống nhau. `scripts/build_bundle.py` đọc byte checkout vốn có thể chuyển EOL ở web và lock trên Windows. Sai khác đi vào card và ID. | Ghim LF ở phạm vi nguồn bị hash. So byte Git blob, bộ lọc checkout và file. Các file chỉ chuyển EOL giữ nội dung Git. |
| VT-A15 | Medium | Runtime · Đã sửa | Sau 504, worker cần dừng trước bước tiếp theo và giữ slot cho phép gọi đang chạy. `src/reviewtrust/product/report.py:42` từng không nhận deadline, nên cả năm review tiếp tục được xử lý. | Truyền một deadline, kiểm giữa các bước và giữ lease hiện tại. Test giữ review đầu bằng Event đỏ vì review sau chạy, rồi xanh. |
| VT-A16 | Medium | Tái lập nghiên cứu · Đã sửa | Hai lần append thành công phải giữ cả hai run. `src/reviewtrust/training/registry.py:89` dùng read–modify–replace ngoài khóa nên lần ghi sau làm mất lần trước. | Khóa theo đường dẫn registry quanh thao tác đọc và ghi. Red-check trên HEAD bằng mã nạp trong bộ nhớ tái hiện mất run. Sau sửa 3 tiến trình Windows ghi đủ 60 run tổng hợp. |
| VT-A17 | High | Giao thức · Đã sửa | Mỗi checkout chỉ được bắt đầu E02 một lần khi đủ điều kiện. `src/reviewtrust/training/calibration_run.py:563` từng kiểm đường dẫn người gọi đưa, và chưa đặt trước lần chạy khi hai lệnh đồng thời. | Kiểm receipt chuẩn của checkout. Ghi marker độc quyền trước tải nhãn và giữ marker khi gián đoạn. Hai ca synthetic đỏ rồi xanh và red-check trên mã HEAD. Không chạy E02 thật. |
| VT-A18 | Medium | Báo cáo khoa học · Đã sửa | ML_SPEC §8 yêu cầu biểu đồ reliability của cả Dev và Test. W01 có biểu đồ Dev. Dev và Test có cách diễn giải khác nhau. | Tạo hình Test từ hai tệp dự đoán G4 niêm phong. Đối chiếu ECE và support với E03. Fixture synthetic kiểm bins và từ chối số lệch. Poppler và kiểm trực quan đạt. Hai lần xuất ghép cùng SHA-256 `bd66da405b17f4aeaa340bb88bfc583a7cb76d42d7d5ce48535462013f0565c4`. [Hình bổ sung](../../docs/reports/model_report/figures/reliability_test_g4.pdf) |
| VT-A19 | High | Windows runtime · Đã sửa | Trình duyệt cần MIME JavaScript cho `.mjs`. StaticFiles theo registry Windows trả `text/plain`, làm hỏng khởi tạo product, batch và import dù Node unit xanh. `src/reviewtrust/serving/app.py:99`. | Gán `text/javascript` cho `.mjs` tại mount. Giữ ETag, HEAD, 304 và `nosniff`. Hai ca HTTP đỏ rồi xanh, Edge từ 2/8 đạt lên 8/8. |
| VT-A20 | High | Provenance và đóng gói · Đã sửa | Context release phải dùng cùng nguồn với card. `src/reviewtrust/serving/packaging.py:68` từng ghép bundle cũ với code hiện hành mà không kiểm tập hash. Việc quét thư mục theo đuôi tệp có thể gom tệp local ngoài Git. | Card ghi hash từ ứng dụng do Git theo dõi, script build và hai lock CPU. Context từ chối nguồn sai trước khi stage. Test đổi một trang hợp lệ sang bản khác đỏ rồi xanh. Fixture xác nhận `web/scratch.js` không được sao chép. |
| VT-A21 | Medium | Frontend CSV · Đã sửa | Chọn CSV mới phải vô hiệu kết quả và liên kết tải của CSV cũ. `web/js/batch.js` từng chỉ đổi ticket và nút Phân tích. Người dùng có thể tải nhầm kết quả cũ. | Đặt lại dữ liệu và điều khiển khi đổi tệp. Ca Edge R10 đỏ trước sửa, đạt sau sửa. |
| VT-A22 | High | Niêm phong và quyền riêng tư · Đã sửa | E06 cần đích ghi tách riêng với G4 và báo cáo công khai. `src/reviewtrust/evaluation/error_analysis.py:1160` từng kiểm biên nhận trước khi phát hiện đích trùng, hoặc cho alias private/public. | Chặn đường dẫn chồng lấn, alias và ghi đè báo cáo niêm phong trước khi đọc receipt. Đích replay riêng hợp lệ vẫn ghi nguyên tử. 8 ca đỏ trên HEAD, toàn bộ 14 test E06 đạt sau sửa. Smoke ghi và thay thế dùng dữ liệu tổng hợp. |
| VT-A23 | Low | Frontend import · Đã sửa | Sửa form hoặc URL khi import đang chạy phải hủy yêu cầu và trạng thái chờ. `web/js/product.js:327` có thể để lại dòng đang tải. URL đổi giữa chừng chưa hủy import. | Dùng cùng thao tác hủy cho form và URL. Node xác nhận không thay văn bản nhập tay và xóa trạng thái. Ca trạng thái đỏ rồi xanh. |
| VT-A24 | Low | Báo cáo khoa học · Đã đính chính | W01 §5.3 ghi chỉ metric xác suất đổi. Calibration giữ argmax nhưng kết quả Dev ghi hai decision state đổi cho mỗi mô hình. | Chú thích ở chỉ mục Model report từ aggregate Dev. Không thay PDF đã duyệt. |
| VT-A25 | Low | Checklist W04 · Đã sửa | Checklist từng nói PDF W01 bao phủ đủ bảy bước đề môn học. Poppler cho thấy thiếu định danh bundle phát hành và nội dung API/triển khai. | Ghi đúng phạm vi duyệt W01 và liên kết bằng chứng cho rubric API/triển khai ở W04. Tiếp tục giữ W04 mở. |
| VT-A26 | Low | Báo cáo metric · Đã bổ sung | ML_SPEC §1.2 yêu cầu ma trận nhầm lẫn thô và chuẩn hóa theo hàng. E03 công bố ma trận đếm cho mọi run. Hình báo cáo chỉ biểu diễn chuẩn hóa cho ba mô hình. | Tính 18 ma trận bên dưới trực tiếp từ E03 đã công bố. Kiểm mỗi hàng có đúng support và các ma trận raw/calibrated dùng chung quyết định argmax. |
| VT-A27 | Medium | Unicode Windows · Đã sửa | `scripts/annotation_export.py` và `scripts/annotation_import.py` ghi tệp thành công rồi in đường dẫn có dấu qua stdout dùng code page Windows khi chạy `python -I`. Lệnh có thể trả lỗi sau khi đã ghi tệp. Log công cụ xuất metric cũng có thể gặp khác biệt code page giữa tiến trình cha và con. | Chỉ cấu hình UTF-8 tại điểm chạy CLI. Hai test annotation lỗi trên snapshot sạch và trên workspace trước sửa. Test mới kiểm stdout giữ nguyên tên thư mục tiếng Việt và kiểm hash, span, định dạng aggregate như cũ. 20 test liên quan đạt sau sửa. |
| VT-A28 | Medium | Deadline trong hàng chờ · Đã sửa | Lượt rà đối kháng phát hiện bản sửa VT-A15 bắt đầu deadline product khi yêu cầu còn chờ inference slot. Batch và explain đã có cùng lỗi cách tính từ trước. `src/reviewtrust/serving/app.py:257` từng đếm timeout ở worker sau lúc lấy slot, khác thời điểm các route tính deadline. | Helper chung tính một deadline ngay sau khi lấy slot và truyền cho worker. Test giữ yêu cầu ở hàng chờ lâu hơn ngân sách inference tái hiện 504 trước sửa. Edge tái hiện lỗi khi retry. Sau sửa, 85 test product, batch, explain và Edge đạt. |

## Độ phủ kiểm toán

| Phạm vi | Đã kiểm | Phần giới hạn |
|---|---|---|
| Data, nhãn và lineage | Commit corpora, 3 ZIP ViSpamReviews, 6 CSV benchmark/raw trong ZIP và 3 JSONL UIT theo fingerprint. Ba manifest Eval/Swap/Anchor, ba version Live và bốn hash nhãn đã chốt. Train-only xác nhận 14.284 dòng, 1.684 sản phẩm và 1.637 nhóm, fold đầy đủ. Không có product group nằm trong nhiều group fold. Kiểm kết nối giữa Eval/Anchor, nguồn đích Swap và phân bổ 4 tập OOF N17. | Tệp holdout dùng hash và metadata, kết quả do G4 đã lưu. Kiểm toán không chấm lại nhãn. Các chính sách thu thập Live theo hồ sơ có ngày. |
| Nghiên cứu và model | Loader, chuẩn hóa, tokenizer và segmentation, fold-local fitting, M0–M5 và I0–I2 cùng baseline/control theo đặc tả. Đối chiếu chọn M4/M5, I2, seed, nhiệt độ, bootstrap và RQ1–RQ5 với aggregate hiện có. E06 replay, calibration và registry có regression synthetic. Ba tokenizer ghim revision đạt kiểm policy theo word unit. M4 seed 42 trên một review tự viết cho sai khác xác suất CPU/CUDA tối đa `1.7857353595829295e-08` và cùng argmax. | Các fit lịch sử dùng bằng chứng và hash. Hai lượt annotator có hạn chế AI hỗ trợ đã ghi D-119/D-120. Không suy ra độc lập gán nhãn từ checksum. |
| API, UI, nghiệp vụ | Contract analyze/explain/batch/import/product, OpenAPI, readiness, validation body, deadline, rate limit, routing, MatchGate, aggregation và cảnh báo. Node và Edge chạy UI có Vietnamese, error, timeout, loading, mobile và các đầu ra download. Uvicorn và Java chạy model M1 thật với input tự viết. | Tiki upstream dùng transport fixture. Kiểm static + hợp đồng defensive cho ranh giới mạng, log và bí mật. Không có điều kiện làm load test Azure trong lượt này. |
| Đóng gói và biên dịch | Build Python sdist/wheel, package staging, manifest, Docker Linux, load-test helper, kiểm CI, kho Git và tag. Kiểm ZIP nguồn bằng bộ nhớ. Bundle audit `6e89678c3878` dùng trọng số M4 + I2 và biên nhận G4 đã kiểm. Smoke ngoại tuyến ghi 8 review hợp lệ, 2 điểm mạnh, 1 điểm yếu và 2 review dịch vụ trên sản phẩm tự viết. | Image ACR chính thức cần xác minh riêng theo digest đã triển khai. `docker image inspect` xác nhận digest này chưa có trên máy. Bundle kiểm toán local chứa code và lock của workspace. |
| Markdown, PDF, LaTeX, notebooks | Docs validator toàn repo. Review tài liệu hiện hành và hồ sơ lịch sử theo nhu cầu của từng nhóm. Poppler kiểm 4 PDF chính 9, 9, 29, 30 trang. Các khóa trích dẫn ở đề cương, báo cáo dữ liệu và báo cáo mô hình giải được. ZIP Data report có 19/19 tệp khớp byte. Build lại Model report độc lập. Notebook lịch sử Week 6 có 44 output dạng stream/widget view. Kiểm cấu trúc và mẫu nhận diện không tìm dấu hiệu theo dòng hoặc credential. | Bốn PDF chính qua kiểm cấu trúc, trích xuất văn bản và rà bố cục toàn bộ 77 trang ở dạng thumbnail. Hình bổ sung qua kiểm trực quan toàn trang. Slide, video, diễn tập và Moodle thuộc các bước còn mở. |
| Git, quyền riêng tư | Scope local refs có 3.033 đối tượng có đường dẫn. Không có tệp dạng dữ liệu, nhãn, prediction array hoặc trọng số theo bộ đuôi kiểm tra. Kiểm tra định danh trong notebook, quét secret tracked và kiểm danh sách stage cho image audit. | Các ref GitHub chưa lấy, private Drive và image ACR không nằm trong quét trực tiếp. Kết quả scanner theo chữ ký và phiên bản tại lượt chạy. |

## Bảo toàn giao thức

- 61/61 mục freeze tương ứng 59 đường dẫn duy nhất khớp tại tag và workspace. D-116 chọn M4 PhoBERT seed 42 cùng I2 seed 42. Ba checkpoint I2 khớp SHA-256 đã ghi cho ba seed trong N13. M5 giữ vai trò nghiên cứu RQ1.
- Biên nhận G4 SHA-256 `60f5d02ee38f6339b297f2a91170387f63121a11653f73c8a2bdf699f6ee3735`. Kiểm 72/72 đầu ra private theo byte và 6/6 tệp aggregate công khai gồm manifest. E06 SHA-256 `0099e7374f997dc4c3768ef792d1f67147ad6e8ca787b936f83d7c9369a5f6f2`.
- Hình reliability dùng hai tệp G4 đã niêm phong sau khi kiểm biên nhận. Chỉ đầu ra theo bin đi vào PDF. Appendix ma trận dùng riêng các bảng đếm E03 đã công bố. Giữ nguyên tag, config, fold, nhãn, file metric và PDF W01 lịch sử. [Báo cáo mô hình](../../docs/reports/model_report/README.md#5-release-evidence-and-supplement)

## Trạng thái kiểm chứng

| Phép kiểm | Kết quả |
|---|---|
| Baseline `ruff check .`, `mypy src`, `python -I scripts/validate_docs.py .` | Mã 0 cho ba lệnh. mypy kiểm 129 tệp nguồn. Docs ghi 1.414 đạt, 0 lỗi. |
| Checkout cuối `ruff check .`, `mypy src`, `python -I scripts/validate_docs.py .` | Mã 0 cho ba lệnh. mypy kiểm 129 tệp nguồn. Docs ghi 1.441 đạt, 0 lỗi. |
| Baseline từ snapshot `pytest -q -m "not data and not java and not slow and not network"` | Mã 1, 1.024 đạt, 3 lỗi, 1 skip do snapshot thiếu bundle M1 riêng tư, 19 deselected. Hai lỗi Unicode ở VT-A27. Test khởi động server đạt khi chạy riêng trên cùng snapshot, mã 0, 1 đạt. |
| Kiểm tích hợp trước VT-A27 | Mã 1, 1.069 đạt và 2 lỗi cùng nguyên nhân Unicode. Hai lỗi có regression đỏ riêng. |
| Kiểm tích hợp sau VT-A27 | Mã 1, 1.070 đạt. Edge phát hiện một hồi quy thử lại sau timeout. Ca API VT-A28 tái hiện 504 với hàng chờ có điều khiển. |
| `pytest tests/test_product_report.py tests/test_product_browser.py tests/test_batch_api.py tests/test_explain.py` sau VT-A28 | Mã 0, 85 đạt, 6 warning. Ca hàng chờ mới đạt cùng ca retry trên Edge. |
| Kiểm tích hợp sau VT-A28 `python -X utf8 -m pytest -q -rs --basetemp tmp/viettrust-audit-pytest-final2` | Mã 0, 1.072 đạt, 24 warning, 0 lỗi và 0 skip. Lượt này chạy trước khi bổ sung pin Transformers vào lock phục vụ. |
| Kiểm tích hợp `python -X utf8 -m pytest -q -rs --basetemp tmp/viettrust-audit-pytest-final4` chạy cùng Docker build | Mã 1, 1.071 đạt, 1 lỗi và 24 warning. `tests/test_serving_server.py` báo `The local test server did not start.` Ca này cũng lỗi trên baseline và đạt khi chạy riêng ở baseline. Lượt xác minh tiếp theo chạy pytest riêng. |
| Kiểm tích hợp cuối `python -X utf8 -m pytest -q -rs --basetemp %TEMP%\viettrust-audit-pytest-20261211-isolated` | Mã 0, 1.072 đạt, 0 lỗi, 0 skip, 24 warning, 339,38 s. Lượt chạy riêng dùng Transformers 5.5.0 và filelock 4.2.4 trong môi trường nghiên cứu. Ca Uvicorn chạy riêng trước đó đạt trong 6,47 s với các assertion và timeout ban đầu. Pytest ghi một chẩn đoán `access violation` khi nạp PyJNIus. Tiến trình tiếp tục và hoàn tất với mã 0. |
| `node --test` cho 4 tệp trong `tests/web/` | Mã 0, 20/20 đạt ở baseline và sau sửa. Một assertion mới cho hai đường hủy import dùng đầu vào tự viết. |
| Edge baseline và kiểm fixture | Mã 1 trước sửa, 2 đạt và 6 lỗi MIME. Sau sửa mã 0, 8 đạt. Ca thay CSV mới có kiểm Edge đỏ rồi xanh riêng. |
| `pytest tests/test_text_tokenizers.py` | Mã 0, 3 đạt khi nạp tokenizer đúng revision qua cache cục bộ. |
| `pytest tests/test_annotation_cli.py tests/test_annotation_guided.py` và ca CLI Test metric | Mã 0, 20 đạt sau khi sửa UTF-8. |
| `python -m build` | Mã 0 trên checkout cuối. Tạo `reviewtrust-4.2.0-py3-none-any.whl` và `reviewtrust-4.2.0.tar.gz`. Sdist chứa test đúng pin serving cuối. Một bản wheel được cài vào thư mục riêng và qua smoke chuẩn hóa tiếng Việt và decision state. |
| `docker build --platform linux/amd64` và smoke `--network none --cpus 2 --memory 4g` | Build mã 0. `pip check` và `--verify-only` đạt. Image `sha256:7da31796ecd8b327d9247721ee9f376eac6b01ffbe9fb03a0838712f635a5ee4` chứa bundle `6e89678c3878`, 189 tệp khớp manifest và UID/GID 10001. `filelock` 4.3.0, Transformers 5.10.2 và PyTorch 2.15.0+cpu đã được kiểm trong container. Readiness 16,59 s tính từ lúc bắt đầu dò. Các endpoint model, analyze, explain, batch, product cùng trả 200 và đúng ID. Docs trả 200, import tắt trả 404 và static module có MIME JavaScript. |
| `scripts/smoke_test.py --bundle models/bundles/workspace-audit-20261211-serving5102 --offline` và Edge thật | Mã 0 trên bundle `6e89678c3878`. Smoke dùng 8 review tự viết. Edge 158 trên Uvicorn loopback tại viewport 390 px hiển thị đủ báo cáo và tập chính 214 review trên trang Mô hình. Có 0 lỗi JavaScript. |
| `pytest` với overlay chỉ có Transformers 5.10.2 | Mã 0, 149 test release bundle, packaging, API, batch, explain và product đạt, 24 warning. Test pin kiểm đúng hai ngoại lệ serving theo D-124. So sánh Docker đánh giá cùng 19 đầu vào trên hai image ngoại tuyến và ghi sai khác tối đa 0,0 cho M4 logits, I2 logits và xác suất. |
| Đo tải ngắn với container audit | `scripts/load_test.py --duration 30 --users 2 --expected-bundle beb2bd7eadb4` mã 0. 13 yêu cầu gồm 9 HTTP 200 và 4 HTTP 429. Readiness 26,59 s. Một mẫu product 50 review mất 16,10 s, một batch 200 dòng mất 5,80 s. Bằng chứng R05 chính thức vẫn lấy từ lượt đo `release-1`. |
| Registry đa tiến trình | Ba worker ghi 60/60 run trên Windows. Kiểm độc lập trên Docker Linux cũng ghi đúng 60/60 ID khác nhau. |
| XeLaTeX ↔ BibTeX và Poppler | Mã 0, Model report build 30 trang A4, 0 lỗi, tham chiếu thiếu hay overfull box. Hình Test tạo lại đúng byte và qua kiểm trực quan. |
| `detect-secrets==1.5.0` trên tệp do Git theo dõi | Mã 0. 133 tệp bị heuristic đánh dấu, 2.546 ứng viên khớp mẫu digest 40/64 hex và 1 hit keyword trong fixture `test_explain.py`. Chỉ ghi số đếm và vị trí, không xuất giá trị scan. |
| `pip-audit==2.9.0 --no-deps --disable-pip` trên các lock | CPU và CUDA research lock ghi 32 advisory mỗi lock, mã 1 và bỏ qua hai wheel PyTorch `+cpu` và `+cu132`. Tệp pin Kaggle có hai advisory Transformers trong tám gói ghim, mã 1. Serving lock giảm từ 32 xuống 2 sau pin filelock và xuống 0 sau pin Transformers, mã 0 cho các gói tra được. Lượt tra riêng `torch==2.15.0` trên PyPI trả 0 advisory cho phiên bản cơ sở. Bản wheel `+cpu`, gói hệ điều hành và image ACR đã triển khai cần bằng chứng riêng. |
| Git và SHA-256 | `git diff --check` mã 0. Index khớp HEAD. HEAD và remote main vẫn `f465dda`. Có 50 tệp theo dõi đổi nội dung, cùng hai tệp mới là ledger và PDF bổ sung. Các thư mục dữ liệu/config, nhãn, mô hình, lock nghiên cứu và metric đã chốt có diff nội dung bằng 0. Stash `33de3009` của R06 khớp SHA trước kiểm toán. |

Ba thư mục kiểm E06 dùng fixture tự viết còn dưới `tmp/audit-e06-*` và được Git bỏ qua. Bộ xét duyệt tự động từ chối thao tác dọn thư mục.

Lượt rà đối kháng kiểm test oracle, caller của deadline, đối chiếu source fingerprint, và điều kiện ghi E02/E06. Lượt rà cuối kiểm lại phạm vi Git, các hash khoa học, lock phục vụ, PDF, package build, Edge và container. R07, W02–W04 và phần còn lại của R06 giữ trạng thái mở theo [checklist nộp bài](../../docs/submission_checklist.md).

## Tái xác minh độc lập ngày 11/12/2026

Baseline là `f465dda27dc793629ab2af2636146dfddba8a91f`. Index rỗng ở thời điểm tiếp nhận. `git diff f465dda` có 50 tệp đổi nội dung, cộng 2 tệp mới. Có thêm 27 tệp hiện trên `git status` sau cập nhật `.gitattributes`. Byte của cả 27 tệp khớp Git blob tại baseline. Rà soát giữ từng thay đổi trong phạm vi tương ứng với danh mục dưới đây.

| Phạm vi | Tệp có nội dung đổi khi tiếp nhận | Nguồn và lý do |
|---|---|---|
| Chính sách checkout và hồ sơ | `.gitattributes`, `.gitignore`, `CHANGELOG.md`, `docs/DELIVERABLES.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/PROJECT_STATUS.md`, `docs/WEB_DEPLOYMENT_VI.md`, `docs/reports/model_report/README.md`, `docs/submission_checklist.md`, `docs/writing/STE_AUDIT.md`, `reproducibility/README.md`, `reproducibility/decisions.md` | Chuẩn LF cho byte đi vào hash, loại output tạm, đối chiếu quy trình G5, ghi đính chính và giữ hồ sơ W01. |
| Release và kiểm tải | `requirements-serving.lock`, `scripts/build_bundle.py`, `scripts/load_test.py`, `src/reviewtrust/serving/packaging.py`, `tests/test_load_test.py`, `tests/test_serving_packaging.py` | D-124 và D-125. Khóa nghiên cứu khớp Git blob. |
| Giao thức và đầu ra khoa học | `scripts/annotation_export.py`, `scripts/annotation_import.py`, `scripts/export_test_metrics.py`, `scripts/run_error_analysis.py`, `src/reviewtrust/evaluation/error_analysis.py`, `src/reviewtrust/evaluation/test_event_guard_metrics.py`, `src/reviewtrust/training/calibration_run.py`, `src/reviewtrust/training/registry.py`, `tests/test_annotation_cli.py`, `tests/test_annotation_guided.py`, `tests/test_calibration_run.py`, `tests/test_error_analysis.py`, `tests/test_model_report.py`, `tests/test_run_registry.py`, `tests/test_test_event_guard_metrics.py` | Mã bảo vệ đích ghi, CLI và thống kê reliability. Các giá trị bao gồm chỉ số công khai hoặc fixture tổng hợp. |
| Runtime và giao diện | `src/reviewtrust/product/report.py`, `src/reviewtrust/serving/app.py`, `src/reviewtrust/serving/importer.py`, `src/reviewtrust/serving/model_card.py`, `src/reviewtrust/serving/openapi_docs.py`, `tests/test_explain.py`, `tests/test_product_import.py`, `tests/test_product_report.py`, `tests/test_r02_browser.py`, `tests/test_r10_browser.py`, `tests/test_serving_api.py`, `tests/test_serving_web.py`, `tests/web/product.test.mjs`, `web/js/batch.js`, `web/js/model.js`, `web/js/product.js`, `web/model.html` | OpenAPI, MIME, trạng thái import và CSV, deadline, độ đúng của model card. |
| Tệp mới | `docs/reports/model_report/figures/reliability_test_g4.pdf`, `reproducibility/reviews/workspace_audit_20261210.md` | Biểu đồ bổ sung D-126 và hồ sơ kiểm toán này. |

### Checklist 28 phát hiện ban đầu

| ID | Mức xác minh | Bằng chứng và phần còn thiếu |
|---|---|---|
| VT-A01 | Medium · Đạt local | Node trên JS baseline tái hiện nút Phân tích kẹt. Ca hiện tại kiểm nút, `aria-busy` và phản hồi cũ đến trễ. |
| VT-A02 | Medium · Đạt local | Oracle tham chiếu OpenAPI đỏ trên baseline vì `$defs` sai gốc. Workspace kiểm cả JSON schema và kiểu CSV. |
| VT-A03 | Medium · Đạt local | Mock upstream đặt cookie qua nhiều trang. Baseline gửi lại cookie. Workspace giữ header sạch. Hai lỗi phân trang và deadline được ghi ở VT-A36–A37. |
| VT-A04 | Low · Đạt local | HTML baseline có tiêu đề B04. Kiểm `/docs` hiện tại xác nhận tiêu đề API chung. |
| VT-A05 | Medium · Đạt local | Baseline gán chọn M4 cho C2. D-116 và ML_SPEC §7.4 xác nhận Train CV trước G2. Ca chữ và số công khai đạt. |
| VT-A06 | High · Đạt local | Bốn ca trên bản baseline trả số đo hoặc tiếp tục dù có readiness hỏng hoặc ID lệch. Cả bốn đỏ với oracle hiện tại. Đo ngoài production cần quyền riêng. |
| VT-A07 | Medium · Đã sửa tiếp | Runbook ban đầu dùng cờ ở CLI mới khi checkout tag cũ. Gọi `--help` tại tag xác nhận thiếu cờ. Runbook kiểm đúng checkout CLI và tách thao tác release kế tiếp. |
| VT-A08 | Low · Đính chính đúng | Kiến trúc và kích thước tensor công khai từ header E01 khớp chuỗi 768 → 256 → 4 trong ML_SPEC. Đính chính chỉ mục giữ byte hồ sơ freeze. |
| VT-A09 | Medium · Đạt local | Bộ lọc Git `core.autocrlf=true` tại baseline tạo CRLF cho style và TeX sinh tự động. Thuộc tính hiện tại cho kết quả LF khớp blob. |
| VT-A10 | Low · Đạt kiểm phạm vi ZIP | `git archive f465dda` có 674 tệp, CRC hợp lệ. Hai README bootstrap là nội dung duy nhất trong các gốc hạn chế `data/`, `models/`, `artifacts/`. ZIP nộp bài còn thuộc W04. |
| VT-A11 | Low · Đã xác minh GitHub | `ci` và `docs` xanh tại đúng SHA `f465dda`. `docs/DELIVERABLES.md` giữ kiểm local theo D-107. |
| VT-A12 | High · Đạt pin local, release bị chặn | Fresh `pip-audit` và OSV xác nhận pin phục vụ mới. Kiểm riêng PyTorch và điều kiện R06 ở phần dưới. |
| VT-A13 | Medium · Đạt local | Oracle đọc aggregate E07 và bắt baseline thiếu nhóm gold-NO-SPAM. Workspace trả đủ I0, I1, I2 cho 214 review và giữ bảng đủ 302. |
| VT-A14 | Medium · Đạt local | Kiểm byte `requirements.lock` và module `.mjs` qua thuộc tính cũ và mới. Tái dựng manifest release bằng thuộc tính checkout Windows cũ. |
| VT-A15 | Medium · Đạt local | Baseline chạy thêm lượt guard sau khi request hết hạn. Ca dùng Event đặt deadline tại bước đầu và kiểm lượt tiếp theo sau khi drain. |
| VT-A16 | Medium · Đạt local | Red-check dùng mã baseline làm mất một run. Lượt độc lập 3 tiến trình Windows giữ 60/60 run tổng hợp. |
| VT-A17 | High · Đạt synthetic | Hai ca baseline qua được biên nhận chuẩn hoặc tới stub đọc Dev ở lần hai. Ca hiện tại đỏ rồi xanh. |
| VT-A18 | Medium · Đạt kiểm hình và oracle | PDF bổ sung khớp 8 giá trị ECE, support và biên nhận công khai. Thử đổi bin trong bộ nhớ cho thấy test cũ bỏ lọt. Test bổ sung bắt được bin sai. |
| VT-A19 | High · Đạt local | Hai ca mô phỏng MIME Windows đỏ trên baseline. Workspace xác minh GET, HEAD, ETag và 304. Linux cần đối chiếu riêng với image. |
| VT-A20 | High · Đã sửa tiếp | Đổi nguồn web làm stage từ chối card cũ. Ca sau đó tái hiện thay manifest/payload sau verify. VT-A32 bổ sung ràng buộc cho bản sao. |
| VT-A21 | Medium · Đạt local | Probe Node nạp `batch.js` đúng hai snapshot. Baseline giữ kết quả và tải được CSV cũ. Workspace xóa cả hai khi chọn tệp mới. |
| VT-A22 | High · Đã sửa tiếp | Tám ca overlap và alias đỏ với mã baseline. VT-A33 và VT-A34 xử lý đích overwrite và lỗi chuẩn bị đầu ra tùy chọn. |
| VT-A23 | Low · Đạt local | Baseline giữ thông báo chờ khi form đổi và thiếu listener cho URL. Test hiện tại kiểm cả `AbortSignal` và phản hồi đến muộn. |
| VT-A24 | Low · Đính chính đúng | Aggregate Dev cho thấy mỗi mô hình có 2 lượt `NO_SPAM_TOP` → `MIXED_EVIDENCE`. Argmax giữ nguyên. Phần giải thích bổ sung dẫn từ README của báo cáo W01. |
| VT-A25 | Low · Đạt rà tài liệu | Đề môn học có mục ứng dụng và triển khai. PDF W01 đã duyệt thiếu release ID và API. Checklist W04 nối hồ sơ phát hành đúng phạm vi. |
| VT-A26 | Low · Đã xác minh aggregate | Tính lại 18 ma trận chuẩn hóa và support từng hàng. Hai cặp raw/calibrated giữ cùng ma trận. |
| VT-A27 | Medium · Đạt local | Hai CLI baseline phát `cp1252` làm bộ đọc UTF-8 lỗi. Tên fixture gốc biểu diễn được trong `cp1252`. Lỗi tên ngoài code page được tái hiện riêng ở VT-A35. |
| VT-A28 | Medium · Đạt local | Thử tính deadline trước lấy slot trong tiến trình cô lập cho 504. Ca hiện tại kiểm nhận ngân sách đầy đủ sau khi chờ. Các ca hủy mới kiểm lease riêng. |

### Phát hiện mới và bản sửa

| ID | Mức | Trạng thái và bằng chứng |
|---|---|---|
| VT-A29 | Medium | **Đã sửa.** Python 3.11 có thể nuốt hủy khi semaphore vừa rảnh. Test hủy đúng vòng của event loop đỏ với `wait_for`. Chờ trực tiếp trong `asyncio.timeout` giữ hủy và trả slot. [CPython #86296](https://github.com/python/cpython/issues/86296) |
| VT-A30 | Medium | **Đã sửa.** Khi executor đầy, hàm suy luận cũ vẫn bắt đầu sau 504 hoặc hủy task. Hai ca Event đỏ trước sửa. Worker kiểm deadline và cờ hủy trước gọi mô hình. Lease của lời gọi native vẫn có hiệu lực đến lúc nó kết thúc. |
| VT-A31 | Medium | **Đã sửa.** Hủy startup bỏ qua cleanup ở cả legacy và release. Hai ca đỏ rồi xanh. Lifespan theo dõi startup và drain trước khi đóng tài nguyên. |
| VT-A32 | High | **Đã sửa.** Stage từng tin manifest đọc lại và tự ghi hash cho payload đã đổi sau verify. Hai ca sửa manifest và payload tổng hợp đều đỏ trước sửa. Stage yêu cầu manifest chính xác và kiểm hash bản sao trước khi ghi `runtime-manifest.json`. |
| VT-A33 | High | **Đã sửa.** E06 `--overwrite` từng chấp nhận đích tùy ý. Hai sentinel báo cáo, một JSON thiếu field và một replay sai receipt tái hiện lỗi. Lệnh hiện xác thực cấu trúc và biên nhận của aggregate replay trước khi ghi. |
| VT-A34 | Medium | **Đã sửa.** Lỗi đọc nguồn để tạo private candidates từng xảy ra sau khi ghi aggregate. Hai ca tổng hợp kiểm đích mới và đích replay cũ. Chuẩn bị hai đầu ra trước khi ghi. Hai lượt ghi vẫn độc lập. |
| VT-A35 | Medium | **Đã sửa.** E06 CLI từng trả mã 1 khi in đường dẫn có ký tự ngoài code page sau khi ghi file thành công. Stub tệp và console ASCII đỏ rồi xanh khi entry point dùng UTF-8. |
| VT-A36 | Medium | **Đã sửa.** ID review Tiki lặp ở hai trang có thể được tính hai bằng chứng. Mock nhiều trang xác nhận khử trùng theo ID giữ đủ review duy nhất và giữ hai review khác ID dù cùng văn bản. |
| VT-A37 | Medium | **Đã sửa.** Chờ import slot có thể vượt deadline tổng. Mock giữ slot tái hiện yêu cầu treo. Context timeout bao hàng chờ và phần gọi Tiki, giữ timeout từng request. |
| VT-A38 | Medium | **Đã sửa.** Notice Tiki từng báo sai nguồn sau khi thay review và có thể biến mất khi import lại thất bại. Các ca Node phân biệt form, CSV, mẫu và giữ nguồn Tiki khi dữ liệu chưa đổi. |
| VT-A39 | Medium | **Đã sửa.** Timeout báo cáo cũ từng hủy lượt import mới. Ca Node hai phản hồi trễ kiểm hai vòng đời độc lập. |
| VT-A40 | Medium | **Đã sửa.** Runbook trộn tag release lịch sử với CLI hiện tại và có thể đẩy lại cùng tag. Checklist ảnh cũ cấm cả trọng số runtime cần thiết. Hướng dẫn hiện yêu cầu digest cụ thể và chỉ cho payload đã duyệt đi vào image. |
| VT-A41 | Low | **Đã sửa.** Oracle reliability không kiểm bin có dữ liệu và thủ tục tạo hình trỏ tới thư mục có thể chưa tồn tại. Mutation đỏ với assertion mới. Runbook tạo thư mục đầu ra và giữ PDF W01 đã duyệt. |

### Bảo toàn và giới hạn

- Đối chiếu 61 hàng freeze trên 59 tệp duy nhất. Kiểm SHA-256 của 72 đầu ra pha G4 và biên nhận `60f5d02e…3735`. Sáu tệp G4 công khai khớp hash đã niêm phong. E06 JSON `0099e737…5f6f2` và PDF W01 `1f647df8…155b9` khớp byte baseline. Markdown E06 và freeze có CRLF của checkout và khớp blob Git sau chuẩn hóa.
- Ba thư mục ignored `tmp/audit-e06-base-red`, `tmp/audit-e06-green`, `tmp/audit-e06-red` có lần lượt 6, 7, 6 tệp. Cả 19 hash khớp fixture tổng hợp. Không ghi vào các thư mục này.
- Lượt kiểm dùng dữ liệu tự viết cho runtime và các test đỏ, aggregate công khai cho metric, hash và metadata cho đầu ra G4 riêng tư. Nó không phát sinh lượt Test, train, E02 hay E06 thật.

### Kiểm tra snapshot sau sửa

| Phép kiểm | Kết quả |
|---|---|
| `ruff check .` và `mypy src` | Mã 0. Mypy kiểm 129 tệp nguồn. |
| `pytest -q -rs` trên Windows, không chạy cùng Docker build | Mã 0, 1.088 đạt, 0 lỗi, 0 skip, 24 cảnh báo trong 448,06 giây. Edge 158.0.4370.61 qua Playwright 1.65.3. Các phụ thuộc Playwright ở thư mục tạm và giữ pin của môi trường nghiên cứu. |
| 24 cảnh báo pytest | 1 `StarletteDeprecationWarning` do TestClient dùng HTTPX. 23 `DeprecationWarning` do khởi tạo BERT WordPiece từ tệp trong fixture, gồm 1 batch, 4 explain và 18 neural bundle. Cả hai nhóm thuộc công cụ test. Chẩn đoán Windows `access violation` từ `jnius/reflect.py:19` xuất hiện khi JVM khởi tạo. Tiến trình tiếp tục và trả mã 0. Chẩn đoán này nằm ngoài 24 cảnh báo. |
| Node `--test` trên bốn bộ web | Mã 0, 25 đạt, 0 lỗi, 0 skip. |
| `python -m build --no-isolation --sdist --wheel` | Mã 0 trên snapshot cô lập. Wheel có 134 mục và qua CRC. `data/`, `models/`, `artifacts/` nằm ngoài wheel. |
| Bundle và parity trên Windows | Bundle `9ca0542f9937`, manifest `9ca0542f9937cbdf51bf35f8be0eecd875d45930de8f5f4c260b38131bea4004`, stage 189 tệp. Hai lượt CPU trên 19 review tự viết cho cùng hash token ID, logits M4, logits I2, xác suất và trạng thái, evidence và báo cáo. Phiên bản so sánh là Transformers 5.5.0 với filelock 4.2.4 và Transformers 5.10.2 với filelock 4.3.0. Cả hai dùng `torch==2.15.0+cpu`. Analyze, explain, product, CSV, docs và MIME đều đạt. |
| Uvicorn Windows với bundle thật | Mã 0. `/readyz` sau 16,578 giây tính từ lúc dò. Tám URL GET và các ca analyze, explain, product, CSV và import tắt đạt. Đủ 190 tệp kể cả `runtime-manifest.json`. |
| Docker Linux/amd64 ngoại tuyến | `viettrust:independent-audit-verified-20261211`, image ID `sha256:e3edaefe4d36bba0f76849d1ef8742a4c0599c0e85c98df59781249749a12592`. `--network none --cpus 2 --memory 4g`, UID 10001, `pip check` và `--verify-only` mã 0. `/readyz` sau 18,462 giây tính từ lúc dò. Tám URL GET và các API đã nêu đạt. `/app` khớp 190/190 tệp. Fixture gắn card sai bị từ chối với mã 1 và lỗi `Runtime hash mismatch.` |
| Parity Linux/amd64 | Image local `6b4f1045bab0` dùng Transformers 5.5.0. Image local `9ca0542f9937` dùng 5.10.2. Cả hai dùng filelock 4.3.0 và Torch 2.15.0+cpu. Hai lượt ngoại tuyến có cùng sáu hash trên 19 review tự viết. |
| `python -I scripts/validate_docs.py .` và `git diff --check` | Mã 0. Đối chiếu liên kết toàn repo và kiểm nội dung tài liệu đang áp dụng theo D-124–D-127. |
| Quét repo và định danh | `detect-secrets 1.5.0` trên tệp Git theo dõi cờ 162 tệp. Các nhóm là 2.913 ứng viên hex, một đường dẫn tokenizer snapshot và bốn marker credential/keyword từ fixture. Duyệt tên lịch sử trên các ref local có 3.104 đối tượng có đường dẫn, 0 tên trùng danh sách đuôi dữ liệu, trọng số và khóa kiểm. Đây là quét theo mẫu, không bao phủ các ref hoặc dữ liệu riêng tư ngoài checkout. |

### Kiểm lỗi startup Uvicorn

Ca `tests/test_serving_server.py` giữ ngân sách 15 giây. Phép đo riêng trên baseline trả `/healthz` 200 sau 9,687 giây. Chồng lấn lúc nạp Docker context trả 200 sau 10,094 giây. Chồng lấn lúc Docker export layer, tiến trình con vẫn chạy sau 15 giây, chưa hoàn tất startup sau 55 giây và không ghi lỗi bind. Trace ghi khoảng 38,17 giây cộng dồn riêng ở `fastapi.params` và các import của nó. Lỗi tái hiện ở thời điểm import thư viện, trước suy luận. Tài nguyên host là yếu tố trong lượt tái hiện, chưa đo riêng ảnh hưởng CPU và đĩa. Ca gốc trên baseline đạt khi chạy riêng sau build trong 8,58 giây. Pytest cuối cũng qua ca này với cùng timeout và assertion.

Dockerfile của repo build xong với mã 0. Lúc export, VHD Docker nằm trên ổ D: và ổ chỉ còn khoảng 14 MB. Kernel WSL báo mất ghi trang. Docker Desktop hoạt động lại sau khi thu hồi tệp tạm do lượt kiểm tạo và khởi động lại VM WSL chỉ có distro `docker-desktop`. Image của lượt export đầu có manifest 0 byte và 8 payload sai hash. Tag của image lỗi đã được gỡ. Image local đã kiểm được dựng từ `workspace-audit-serving5102` còn nguyên hash, với cùng dependency layer và các byte app, card, bundle manifest và runtime manifest từ context cuối. `--verify-only` đối chiếu cả 189 mục, gồm hai trọng số. Quy trình phục hồi chỉ áp dụng cho bằng chứng local.

## R06 và bundle phát hành

- **R06 BLOCKED.** Issue #146 còn mở. Azure trả `bundle_id = 8d0004773519` tại `/readyz` và `/api/v1/model`. Phiên Azure CLI hiện tại không đọc được nhóm tài nguyên `rg-viettrust-demo`. Docker không có image theo digest và yêu cầu manifest tại ACR trả `UNAUTHORIZED`. Huy và Minh cần quyền đọc repository trong ACR hoặc bản xuất OCI trên kênh riêng có thể đối chiếu digest `sha256:dc88bb24d459bb9722620c4b1eeab00bb7b2b35e3662868c28096b105f2209cc`. Xác minh revision đang nhận traffic trước khi kết luận R06. [Issue #146](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/issues/146) · [Bằng chứng phát hành](../release.md)
- `/openapi.json` trên Azure còn `$defs` sai gốc ở schema batch. `/api/v1/model` thiếu nhóm chính RQ4 `viettrust_eval_gold_no_spam`. GET module `.mjs` trả `application/javascript`. Lượt kiểm dùng HTTP GET. Các đường ghi và suy luận trên Azure nằm ngoài kiểm này.
- Kiểm bundle `6e89678c3878` local và tái dựng manifest `release-1` bằng `git cat-file --filters` với thuộc tính tại tag và `core.autocrlf=true`. SHA-256 tái dựng khớp `8d000477351912ff0c798bc33a7358572d1d1510c08874be238cad2d06d8d5b8`. Trong 32 mục, 31 mục khớp byte, gồm M4/I2 weights, tokenizer, model config, calibration và aggregate G4. Chỉ `card.json` đổi ở `code`. Card audit có 147 source hash so với 145 của release. Nó thêm `requirements-serving.lock` và `py.typed`. EOL và mã thay đổi ảnh hưởng các source hash chung. Manifest không đại diện cho các package đã cài trong OCI image.
- `pip-audit` đọc 59 pin phục vụ, tra được 58 pin, báo 0 advisory và bỏ qua `torch==2.15.0+cpu` vì bản này không có trên PyPI. Truy vấn OSV với cả `2.15.0+cpu` và `2.15.0` không trả advisory PyPI. Advisory upstream `GHSA-v32g-mr63-3j83` ghi bản vá `2.15.0`. Serving đọc safetensors từ bundle đã kiểm và không nhận checkpoint qua API. Các kết quả này có phạm vi Python, không xác nhận toàn bộ thư viện native, Debian hoặc Java. [OSV](https://osv.dev/) · [PyTorch advisory](https://github.com/pytorch/pytorch/security/advisories/GHSA-v32g-mr63-3j83)
- OSV tra hai lock của workspace và tag release. `filelock==4.2.4` có 30 advisory. `transformers==5.5.0` có 4 bản ghi OSV cho 2 advisory sau khi gộp alias. `filelock==4.3.0` và `transformers==5.10.2` không có kết quả khớp trong lượt tra. Hai pin sửa chỉ thuộc image kế tiếp theo D-124. [filelock](https://pypi.org/project/filelock/4.3.0/) · [Transformers](https://pypi.org/project/transformers/5.10.2/)

## Nghiệm thu trước tích hợp

Giai đoạn này dùng bằng chứng đỏ–xanh của hai lượt audit và kiểm lại snapshot trước commit. Đã đối chiếu đủ VT-A01–A41 với bản sửa, test và giới hạn trong bảng trên. VT-A12 còn phần xác minh image production thuộc R06. Hai lượt audit đóng ở checkout local. Việc tích hợp và phát hành chờ phê duyệt riêng.

- `git fetch origin --no-tags --no-prune` xác nhận `main` và `origin/main` cùng ở `f465dda`. Nhánh đồ án của Minh chứa hồ sơ R03–R05 đã nằm trong lịch sử `main`. GitHub `ci` và `docs` xanh trên commit gốc. Tag `release-1`, `design-freeze`, `insight-freeze` và stash R06 `33de30096fa7…c1087` giữ nguyên.
- Đã kiểm 55 tệp có diff nội dung và hai tệp chưa theo dõi. Đối chiếu byte từng tệp EOL với HEAD và index. Sau khi thử bằng index riêng, chỉ ghi lại stat cho đúng 27 tệp. Diff binary và toàn bộ bản ghi stage giữ nguyên. `git status` còn 57 mục và index rỗng.
- Kiểm lại SHA-256 của 61 mục freeze trên 59 đường dẫn, biên nhận và 72 tệp G4, sáu tệp công khai, E06, W01 và PDF reliability bổ sung. Tác vụ nghiệm thu dùng đầu vào tự viết khi chạy mô hình.
- Quét 56 tệp text dự kiến tích hợp bằng `detect-secrets` không xác minh qua mạng. Có 16 định danh hay checksum hex và một keyword trong fixture `tests/test_explain.py`. Các vị trí PII heuristic trong diff test là decorator. PDF bổ sung là một trang aggregate công khai, không có tệp đính kèm hay JavaScript. Payload riêng, generated build context, lock registry và kết quả test thuộc các gốc Git ignore. `pip-audit` tra 58/59 pin phục vụ, trả 0 advisory trong phạm vi tra được và bỏ qua `torch==2.15.0+cpu`.
- Probe Windows tái hiện chẩn đoán `access violation` tại `jnius/reflect.py:19` khi bật `faulthandler`. Probe PyJNIus 1.9.0 hoàn tất lời gọi Java 17.0.17 và thoát mã 0 ở cả hai chế độ. Ba test Java của repo đều đạt ở cả hai chế độ, gồm ca Unicode bổ sung qua adapter của dự án. Đây là chẩn đoán native mà tiến trình tiếp tục xử lý. Chưa xác định instruction native phát sinh exception. Lượt pytest cuối giữ `faulthandler` mặc định. [Python faulthandler](https://docs.python.org/3.11/library/faulthandler.html)
- GET Azure tiếp tục trả `8d0004773519`. Quan sát thấy `$defs` sai ở OpenAPI batch, `/docs` ghi tên B04 và model card thiếu nhóm chính RQ4. MIME của `.mjs` hợp lệ. Đối chiếu mã tag `release-1` cho thấy tag đó chưa có các sửa runtime về deadline, cancellation, import Tiki, trạng thái CSV và provenance ở model card. Hành vi production của các đường ghi và inference chưa được đo lại trong lượt này. ACR tiếp tục trả `UNAUTHORIZED` với digest chính thức và control plane trả `ResourceGroupNotFound` trong context hiện tại.
- CLI build bundle local ở `f465dda` tái tạo `9ca0542f9937`. Manifest khớp từng byte trong image `viettrust:independent-audit-verified-20261211`. Trên image đó, `pip check`, `--verify-only` và `scripts/smoke_test.py --offline` đạt. Smoke có 8 review tự viết, 2 điểm mạnh, 1 điểm yếu và 2 review dịch vụ. Hash bundle giữ nguyên bằng chứng parity 19 review trên Windows và Linux của lượt trước. ID phát hành chính thức chỉ có sau khi tích hợp và build từ tag được duyệt. Dùng [runbook release-2](../../docs/WEB_DEPLOYMENT_VI.md#kế-hoạch-release-2-chờ-phê-duyệt) để nghiệm thu R03–R06 và R08 cho revision mới.
- Kiểm cuối local đạt `ruff check .`, `mypy src` trên 129 tệp, Node 25 test, `python -I scripts/validate_docs.py .` và `git diff --check f465dda`. Pytest đầy đủ với Playwright Edge đạt 1.088 test, 0 lỗi, 0 skip và 24 cảnh báo trong 355,34 giây. Lượt pytest chạy riêng với pha Docker. Chẩn đoán PyJNIus xuất hiện và tiến trình hoàn tất mã 0. Đây là bằng chứng local trước commit. CI của PR chờ push head đã được phê duyệt.

### Dung lượng và artifact tạm

Lúc kiểm trước build bundle, C: trống khoảng 26,51 GB và D: trống khoảng 16,17 GB. `TEMP` và `TMP` trỏ tới `D:\TempSys`. `build/` cũng nằm ở D:. VHD Docker trỏ tới `D:\DockerData\wsl-disk\docker_data.vhdx`, với 40,70 GB đã cấp phát trên NTFS. Số trống trong VM là dung lượng ảo. Build cần dựa vào ổ Windows chứa VHD. Máy có context thực tế 1,12 GB, bundle 1,12 GB và image 4,79 GB. Kế hoạch release dự trù khoảng 14 GB trên D: nếu cả ba cùng ở D:. Lượt này chỉ build bundle local và chạy lại image đã xác minh.

Các ứng viên dọn dưới đây cần được chủ workspace xác nhận. Số liệu là byte tệp thường, không tính qua reparse point.

| Đường dẫn | Dung lượng | Điều kiện trước khi dọn |
|---|---:|---|
| `tmp/viettrust-audit-pytest-baseline-clean`, `tmp/viettrust-audit-pytest-final`, `tmp/viettrust-audit-pytest-final2`, `tmp/viettrust-audit-pytest-final4`, `tmp/viettrust-audit-pytest-integrated` | Khoảng 7,27 GB | Xác nhận đã lưu bằng chứng cần thiết và không còn tiến trình dùng. Giới hạn thao tác vào đúng năm thư mục. Dùng cách xóa không đi theo reparse point. |
| `build/viettrust-audit-neural`, `build/viettrust-audit-neural-final`, `build/viettrust-audit-serving510`, `build/viettrust-audit-serving5102` | Khoảng 4,47 GB | Chỉ dọn context audit cũ sau khi xác nhận có nguồn build và image đối chiếu cần giữ. Không xóa các bundle hoặc trọng số gốc. |
| `tmp/audit-e06-base-red`, `tmp/audit-e06-green`, `tmp/audit-e06-red` | 528 byte, 19 tệp thường | Có 10 liên kết `*current`. Đã xác minh mỗi liên kết trỏ trong chính thư mục fixture của nó. Giữ đến khi người review chấp nhận bằng chứng. Khi được phép, chỉ gỡ liên kết và đúng ba thư mục đã kiểm. |

### Kế hoạch commit và PR

Đã tạo ref local `fix/workspace-audit-remediation` ở `f465dda`. Working tree đang trên `main`. Sau phê duyệt, đưa các thay đổi đã kiểm lên ref tích hợp và mở PR vào `main` theo thứ tự sau. Tách đặc tả vào PR riêng trên nhánh `docs/system-runtime-contract` theo [CONTRIBUTING §6](../../CONTRIBUTING.md#6-sửa-tài-liệu-đặc-tả). Phiên bản `release-2` chờ kết quả của cả hai PR và một lượt phê duyệt phát hành.

| PR | Commit message | Tệp và phụ thuộc |
|---|---|---|
| 1 · Commit 1 | `fix(reproducibility): protect scientific writes and CLI output` | `.gitignore`, `scripts/annotation_export.py`, `scripts/annotation_import.py`, `scripts/run_error_analysis.py`, `src/reviewtrust/evaluation/error_analysis.py`, `src/reviewtrust/training/calibration_run.py`, `src/reviewtrust/training/registry.py`, `tests/test_annotation_cli.py`, `tests/test_annotation_guided.py`, `tests/test_calibration_run.py`, `tests/test_error_analysis.py`, `tests/test_run_registry.py`. Các test dùng synthetic. |
| 1 · Commit 2 | `fix(serving): bound inference and repair API and web state` | `src/reviewtrust/product/report.py`, `src/reviewtrust/serving/{app,importer,model_card,openapi_docs,ratelimit,release_bundle}.py`, `tests/test_{explain,product_import,product_report,r02_browser,r10_browser,serving_api,serving_ratelimit,serving_web}.py`, `tests/web/product.test.mjs`, `web/js/{batch,model,product}.js`, `web/model.html`. Giữ test và thay đổi kiểu `NeuralBundle` cùng commit. |
| 1 · Commit 3 | `fix(release): verify staged bundle provenance and serving pins` | `.gitattributes`, `requirements-serving.lock`, `scripts/build_bundle.py`, `scripts/load_test.py`, `src/reviewtrust/serving/packaging.py`, `tests/test_load_test.py`, `tests/test_serving_packaging.py`. Dùng `manifest_sha256` từ commit 2. |
| 1 · Commit 4 | `fix(report): generate and verify sealed G4 reliability figure` | `docs/reports/model_report/figures/reliability_test_g4.pdf`, `scripts/export_test_metrics.py`, `src/reviewtrust/evaluation/test_event_guard_metrics.py`, `tests/test_model_report.py`, `tests/test_test_event_guard_metrics.py`. Dùng thuộc tính LF từ commit 3. |
| 1 · Commit 5 | `docs(release): record final acceptance and prepare release-2` | `CHANGELOG.md` phần thay đổi triển khai, `docs/{DELIVERABLES,IMPLEMENTATION_PLAN,PROJECT_STATUS,ROADMAP,WEB_DEPLOYMENT_VI,submission_checklist}.md`, `docs/reports/model_report/README.md`, `docs/writing/STE_AUDIT.md`, `reproducibility/{README,decisions}.md`, `reproducibility/reviews/workspace_audit_20261210.md`. README báo cáo, D-126 và Ledger vào cùng commit để các liên kết mới giải được. PDF bổ sung đến từ commit 4. |
| 2 · Commit 1 | `docs(system): clarify import and inference deadlines` | `docs/SYSTEM_SPEC.md` và mục `CHANGELOG.md` về hợp đồng runtime theo D-127. Lấy `main` sau khi PR 1 merge làm gốc. |

#### Mô tả PR 1

Viết cho: Người review PR trên GitHub

```text
Harden VietTrust runtime and prepare release acceptance

Giải quyết các phát hiện local về inference, OpenAPI, CSV, Tiki, provenance và niêm phong dữ liệu. Bổ sung bằng chứng reliability từ aggregate G4 và runbook release-2. Giữ nguyên các artifact khoa học đã khóa và PDF W01.

Kiểm local theo mục Nghiệm thu trước tích hợp trong reproducibility/reviews/workspace_audit_20261210.md. Kiểm CPU bằng review tự viết. CI của head PR cần chạy sau khi push.

Tham chiếu R03–R06, R08 và Issue #146. R06 production còn BLOCKED vì cần đúng image OCI đang phục vụ. Bản cập nhật SYSTEM_SPEC theo D-127 có PR riêng sau PR này.
```

#### Mô tả PR 2

Viết cho: Người review PR trên GitHub

```text
Clarify the VietTrust runtime deadline contract

Cập nhật SYSTEM_SPEC về deadline tổng khi import Tiki, khử trùng theo ID review qua các trang và thời điểm tính deadline inference. Quy tắc đã được kiểm trên mã của PR tích hợp trước đó theo D-127. Giữ nguyên đặc tả dữ liệu, mô hình và giao thức Test.

Chạy docs validator và đối chiếu các ca hồi quy về import slot, executor và native inference lease. Tham chiếu R09 và D-127.
```

## Ma trận nhầm lẫn chuẩn hóa theo hàng

Đầu vào là `metrics.registry` của [E03 công khai](../metrics/e03_guard_test.json), các mục `guard-benchmark.*`. Mỗi ô bằng số dự đoán chia cho tổng nhãn gốc ở hàng đó, làm tròn 5 chữ số. Thứ tự các cột trong mỗi ô là NO-SPAM, SPAM-1, SPAM-2, SPAM-3. Support theo hàng là 2.911, 54, 309 và 689. Với các run có calibration, ma trận đếm raw và calibrated trùng nhau.

| Run | Gold NO-SPAM | Gold SPAM-1 | Gold SPAM-2 | Gold SPAM-3 |
|---|---|---|---|---|
| `M0.seed42` | 1.00000 0.00000 0.00000 0.00000 | 1.00000 0.00000 0.00000 0.00000 | 1.00000 0.00000 0.00000 0.00000 | 1.00000 0.00000 0.00000 0.00000 |
| `M1.seed42` | 0.96702 0.00137 0.01099 0.02061 | 0.48148 0.42593 0.00000 0.09259 | 0.63107 0.00000 0.34628 0.02265 | 0.23222 0.00290 0.00871 0.75617 |
| `M1c.seed42` | 0.96702 0.00172 0.01305 0.01821 | 0.53704 0.42593 0.00000 0.03704 | 0.63107 0.00000 0.34951 0.01942 | 0.23512 0.00000 0.00871 0.75617 |
| `M1w.seed42` | 0.84301 0.00962 0.09000 0.05737 | 0.20370 0.57407 0.11111 0.11111 | 0.26861 0.00647 0.68932 0.03560 | 0.12046 0.00581 0.02758 0.84615 |
| `M2.seed42` | 0.95156 0.00240 0.02061 0.02542 | 0.40741 0.44444 0.01852 0.12963 | 0.53722 0.00000 0.42071 0.04207 | 0.19158 0.00145 0.02032 0.78665 |
| `M2w.seed42` | 0.92374 0.00412 0.04054 0.03160 | 0.29630 0.55556 0.03704 0.11111 | 0.41100 0.00324 0.54369 0.04207 | 0.16836 0.00581 0.02032 0.80552 |
| `M3.seed42` | 0.97252 0.00206 0.00137 0.02405 | 0.57407 0.24074 0.00000 0.18519 | 0.96440 0.00324 0.00000 0.03236 | 0.27286 0.00435 0.00000 0.72279 |
| `M4-B.seed42` | 0.96187 0.00172 0.02611 0.01031 | 0.29630 0.48148 0.00000 0.22222 | 0.38188 0.00647 0.60194 0.00971 | 0.13498 0.00145 0.01451 0.84906 |
| `M4-V.seed42` | 0.95259 0.00103 0.02954 0.01683 | 0.31481 0.44444 0.03704 0.20370 | 0.47896 0.00324 0.49191 0.02589 | 0.12772 0.00000 0.01887 0.85341 |
| `M4.seed13` | 0.95981 0.00206 0.02679 0.01134 | 0.35185 0.44444 0.01852 0.18519 | 0.33981 0.00324 0.63430 0.02265 | 0.10595 0.00000 0.01887 0.87518 |
| `M4.seed2026` | 0.96324 0.00137 0.02370 0.01168 | 0.31481 0.48148 0.01852 0.18519 | 0.38188 0.00324 0.59871 0.01618 | 0.12482 0.00000 0.01306 0.86212 |
| `M4.seed42` | 0.96049 0.00275 0.02405 0.01271 | 0.29630 0.51852 0.01852 0.16667 | 0.37864 0.00324 0.60194 0.01618 | 0.11321 0.00145 0.02032 0.86502 |
| `M5.seed13` | 0.96084 0.00103 0.02645 0.01168 | 0.33333 0.46296 0.01852 0.18519 | 0.36893 0.00000 0.61165 0.01942 | 0.11611 0.00145 0.02032 0.86212 |
| `M5.seed2026` | 0.95569 0.00103 0.03057 0.01271 | 0.44444 0.37037 0.01852 0.16667 | 0.35922 0.00647 0.62783 0.00647 | 0.11030 0.00145 0.01887 0.86938 |
| `M5.seed42` | 0.96084 0.00172 0.02576 0.01168 | 0.33333 0.46296 0.01852 0.18519 | 0.40129 0.00971 0.57929 0.00971 | 0.11176 0.00145 0.02322 0.86357 |
| `R1.seed13` | 0.91240 0.00859 0.06664 0.01237 | 0.33333 0.50000 0.07407 0.09259 | 0.41424 0.00324 0.56634 0.01618 | 0.14949 0.01306 0.03628 0.80116 |
| `R1.seed2026` | 0.86603 0.00618 0.11061 0.01718 | 0.31481 0.48148 0.09259 0.11111 | 0.28155 0.00000 0.69903 0.01942 | 0.13498 0.00581 0.03774 0.82148 |
| `R1.seed42` | 0.84335 0.00824 0.10203 0.04638 | 0.27778 0.48148 0.05556 0.18519 | 0.27508 0.00324 0.67638 0.04531 | 0.07837 0.00290 0.02903 0.88970 |
