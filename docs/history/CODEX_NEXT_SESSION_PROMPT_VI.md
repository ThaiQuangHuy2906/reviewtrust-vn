# Prompt cho phiên Codex tiếp theo — nâng cấp baseline có kiểm soát

> **Lưu trữ D-84 (13/11/2026):** tài liệu có ngày giữ nguyên phạm vi lịch sử.
> Xem [trạng thái hiện hành](../PROJECT_STATUS.md) và [hướng dẫn Week 7](../WEEK7_HUY_VI.md).

Mở phiên Codex mới tại repository `reviewtrust-vn`. Chọn **GPT-6 Astra**, mức effort **Extra High** trong giao diện nếu tài khoản có lựa chọn đó. Sao chép nội dung từ “Bắt đầu prompt” đến hết file. Việc chọn model không thay thế kiểm bằng chứng và kiểm thử.

---

## Bắt đầu prompt

Bạn làm việc trong repository `reviewtrust-vn`, package `reviewtrust`, sản phẩm VietTrust 4.2.0. Tôi muốn cải thiện baseline theo hướng bao quát nhiều trường hợp, ổn định và có trade-off được đo rõ. Hãy thực hiện công việc trong phạm vi dưới đây, không dừng ở một kế hoạch hoặc một danh sách lời khuyên.

Mục tiêu không phải “tăng một điểm bằng mọi giá”. Thứ tự ưu tiên là tính hợp lệ khoa học, tính đúng của hệ thống, chất lượng trên các lớp và sản phẩm, rồi chi phí vận hành. Không hứa một mô hình hoặc một prompt hoàn hảo. Khi bằng chứng chưa đủ, kết luận chưa đủ và chỉ rõ phần thiếu.

### A. Bối cảnh cần khôi phục từ repository

1. Đọc `AGENTS.md`, rồi theo thứ tự `docs/PROJECT_SPEC.md`, `docs/DATA_SPEC.md`, `docs/ML_SPEC.md`, `docs/SYSTEM_SPEC.md`. Đọc trạng thái, roadmap và kế hoạch triển khai hiện hành. Quy tắc khoa học do specs kiểm soát; prompt này không bỏ qua gate hoặc quyền truy cập nhãn.
2. Đọc `docs/REVIEW_AND_UPGRADE_PLAN_VI.md`, `docs/M1_LOWERCASE_EXPERIMENT_VI.md`, `docs/reports/M1_CASE_REPORT_VI.md`, D-78/D-79/D-80 trong `reproducibility/decisions.md` và hồ sơ `reproducibility/reviews/architecture_2026_11_11.json`. Chúng là bằng chứng đầu vào, không thay thế kiểm code hiện tại.
3. Chạy `git status --short`, xác minh branch/HEAD, runtime và dependency thực tế. Snapshot bàn giao ở nhánh `experiment/m1-lowercase` có nhiều file chưa commit thuộc D-78/D-79. Bảo toàn chúng; không reset, checkout đè hoặc xóa vì thấy untracked. Đừng mặc định trạng thái vẫn giống ngày 11/11.
4. M1 đã bàn giao nằm ở `models/baseline_m1_week6`: C=2, seed 42, 14.284 Train, hai TF-IDF giữ case, chưa probability calibration. SHA-256 manifest tại bàn giao: `9c7d990c280a8d2a2a64df807da499b2d678ee77cd5253ceaa222f2ade494066`. Xác minh từ file trước dùng; không ghi đè bundle.
5. `reproducibility/metrics/classical_cv.json` chọn **M2w, C=0.5**, đạt pooled Macro-F1 0.7232928721276386 trên cv5_row và 0.7217876929241751 trên gcv5_product. M1 chỉ là bàn giao xác suất tạm cho G1, không phải classical winner. M2w dùng LinearSVC, không có predict_proba. Không softmax margin để giả thành xác suất đã hiệu chỉnh.
6. Thí nghiệm D-78: A giữ case; B lowercase ở hai TF-IDF. D-79: C lowercase step-3 light text **chỉ trên nhánh word**, trước tone normalization và RDRSegmenter, đồng thời hai TF-IDF lowercase như B. Char vẫn nhận light text nguyên bản; display text giữ nguyên. C không phải M1c, vốn là baseline context đã có.
7. C có Macro-F1 cv5/gcv5/cv3/gcv3 lần lượt 0.6830353045955478 / 0.678018099614007 / 0.6752875143166241 / 0.6806315860013624. C có 0 label flip và 0 chênh xác suất trên các cặp view đã đo. Mọi khoảng Macro-F1 C−B đều chứa 0; gcv5 SPAM-1 F1 của A/B/C là 0.532051 / 0.514469 / 0.519231. Không kết luận C tốt hơn toàn diện hoặc mọi Unicode đều bất biến.
8. Các run D-78/D-79 và hash nguồn là snapshot bất biến. Run C kiểm lại ở `artifacts/experiments/m1_case_position_verified_v1` giữ `executed_case_position.py`. Một sửa Ruff sau run chỉ đổi `set(generator)` thành set comprehension trong validator; hồ sơ đã ghi khác biệt. Không “sửa” hash kết quả cũ cho khớp code mới.
9. Ảnh người kiểm thử so `tôi bị ngu` với `TÔI RẤT NGU`: khác cả từ, hai nhãn đều NO-SPAM, khác decision state. Không dùng cặp này để quy tác động riêng cho case, và không biến M1 thành toxicity detector.

### B. Rà soát trước khi sửa

Tóm tắt ngắn phạm vi và giả định đã xác minh, rồi làm. Lập coverage theo file: đã đọc và truy caller/test; chỉ kiểm cấu trúc; chưa rà; ngoài checkout. Đừng coi AST parse hoặc pytest qua là đã kiểm ngữ nghĩa từng dòng. Ưu tiên ranh giới thực sự ảnh hưởng thay đổi; ghi rõ phần chưa kiểm thay vì tuyên bố đã audit hết.

Hoàn tất phần audit code first-party còn thiếu của D-80: duyệt source, tests, scripts, cấu hình, code cell của notebooks và các hợp đồng liên quan theo inventory hiện tại. Đọc nội dung và kiểm liên kết giữa các phần; không chỉ liệt kê tên file. Không đọc toàn bộ dependencies, binary hoặc dữ liệu riêng tư để tăng số file. Giữ coverage để tiếp tục khi context bị nén. Nếu một vùng chưa thể kiểm do thiếu code/tài nguyên, chỉ rõ vùng đó và ảnh hưởng tới kết luận; không đánh dấu đã rà. Các phát hiện ngoài phạm vi sửa C1–C4 được xếp ưu tiên và bàn giao, không tự mở một đợt viết lại sản phẩm.

Đọc đầy đủ các file liên quan ở `data/`, `text/`, `features/`, `models/classical*`, `training/classical.py`, `training/cv.py`, `training/lowercase.py`, `training/case_position.py`, `training/handoff.py`, `training/registry.py`, `evaluation/`, cấu hình và tests tương ứng. Truy tới consumers ReviewInsight để bảo vệ preprocessing dùng chung. Kiểm raw text → light → tone → segmentation → TF-IDF → classifier → export/load → adapter. Nếu code ứng dụng của bạn tôi nằm ngoài checkout, ghi giới hạn này; không tự bịa nội dung hoặc tuyên bố đã sửa API đó.

Đóng danh sách phát hiện có bằng chứng trước khi sửa: mức độ, đường lỗi, file/hàm, điều kiện xảy ra, phép tái hiện, sửa nhỏ nhất. Phân biệt bug, khả năng chưa triển khai theo roadmap và giả thuyết ML. Không tạo danh sách refactor chỉ vì muốn code trông khác.

### C. Phạm vi triển khai được phép

**C1. Chặn sai khác export/inference.**

Audit đã tái hiện: fit M1 C=2 trên dữ liệu tự viết, đặt cả word/char `sublinear_tf=False`, exporter legacy vẫn nhận nhưng loader hardcode True; max absolute probability delta = 0.00345191435668879. Tự tái hiện bằng test trước sửa. Sửa exporter legacy để từ chối recipe không thể tái dựng, trước khi tạo output. Kiểm mọi tham số ảnh hưởng transform và classifier, không chỉ lowercase. Giữ tương thích bundle A. Không đổi thông số mặc định để “sửa” parity.

Nếu cần bundle experimental cho C/Cw, thiết kế phiên bản riêng có đủ metadata: case policy và vị trí áp dụng, feature recipe, thứ tự nhánh, L2, preprocessing/segmenter/resources, label order, class_weight, C, seed, schema version và calibration.applied=false. Dùng JSON/.npy, allow_pickle=False; kiểm hash, schema, shape và finite. Từ chối version không biết. Đặt adapter raw text ở module tái sử dụng và dùng chung giữa đường export parity và inference experimental; không sửa preprocessing toàn dự án. Test legacy A, B/C được phân biệt đúng, malformed bundle, config không hỗ trợ và parity trên Unicode/HTML/emoji/case. Nếu chưa có ứng viên đạt đánh giá, chỉ hoàn tất contract/tests; không cần tạo full-Train bundle để lấp checklist.

**C2. Một thí nghiệm hữu hạn 2×2 về case và cân bằng lớp.**

Trước khi fit, ghi quyết định tiếp theo và config versioned riêng với bốn recipe:

| ID experimental đề nghị | Case policy | class_weight |
|---|---|---|
| A_none | A, giữ case | None |
| A_balanced | A, giữ case | balanced |
| C_none | C của D-79 | None |
| C_balanced | C của D-79 | balanced |

Tên có thể theo convention repo nhưng phải phân biệt với M1w/M1c chuẩn. Không bỏ guard factory để cho mọi model nhận lowercase. Dùng factory/runner experimental opt-in với validation rõ ràng. Giữ nguyên C=2, seed 42, solver, feature definitions và các hyperparameter khác. Với balanced, tính từ **fitting partition**. Không tune threshold, C hoặc thêm recipe sau khi thấy điểm.

Fit mới vocabulary, IDF và LR cho từng recipe/fold, trên review gốc của partition. Dùng bốn manifest cv5_row, gcv5_product, cv3_row, gcv3_product; kiểm hash và product disjointness. Tổng kế hoạch tối đa 64 fold fits. Không full-Train fit để đánh giá chất lượng. Chỉ full-Train fit khi cần authored probes hoặc tạo bundle experimental riêng sau khi báo kết quả; tách rõ mục đích.

Kiểm A_none/C_none tái lập đối chứng D-78/D-79 trong dung sai công khai có lý do; không đổi số cũ. Kiểm A_balanced với kết quả M1w cũ khi cùng recipe/manifest. M2w giữ nguyên làm comparator theo kết quả đã có, không đổi hoặc fit thêm M2–M5 trong nghiên cứu này. Nếu mã hoặc phiên bản khiến đối chứng không khớp, tìm nguyên nhân trước khi kết luận.

Có thể tái dùng segmentation cache hợp lệ; không dùng vocabulary/IDF/weights fit toàn Train cho validation. Mọi learned object phải nằm trong fold. Stress views chỉ được dự đoán ở validation bởi model chưa fit các hàng đó. Không dùng Dev/Test chính thức để lựa chọn, calibration hoặc gỡ lỗi model.

**C3. Đánh giá chất lượng, độ ổn định và trade-off.**

- Review gốc: pooled OOF Macro-F1 đúng labels=[0,1,2,3], average=macro, zero_division=0; P/R/F1/support từng lớp; confusion matrix counts và normalized; fold-level metrics để mô tả, không lấy mean-fold làm selection statistic.
- Chỉ rõ NO-SPAM bị gán spam, SPAM-1/2 bị bỏ sót và mức đánh đổi. Không tự tạo weighted composite score hoặc dùng quy tắc neural-loss promotion cho classical.
- Xác suất LR: NLL/Brier/ECE và reliability khi phù hợp; gọi là chưa calibration. Không diễn giải score 0.8 thành xác suất đúng 80% nếu chưa có bằng chứng. Weighted training có thể đổi chất lượng xác suất.
- Case-only: original/lower/upper/mixed theo định nghĩa D-79. Báo denominators tổng và số đầu vào thực sự đổi; tỷ lệ label flip; mean/p95/max absolute probability delta; feature differences từng nhánh. Chẩn đoán trước TF-IDF nếu còn khác. Không mặc định invariant với mọi Unicode hoặc HTML entity.
- Authored probes giữ từ ngữ nguyên vẹn giữa cặp case. Hai câu ảnh cũ là hai nhóm riêng. Câu tự viết không có gold label; không cộng chúng vào metric benchmark.
- Định nghĩa lát cắt trước khi đọc kết quả mới: độ dài theo token/word unit, tỷ lệ chữ hoa, ký hiệu/emoji và mức OOV theo vocabulary fit trong fold. Metadata chỉ phân tích, không làm input trái protocol. Support nhỏ phải báo rõ; không báo subgroup improvement từ vài mẫu như kết luận chắc chắn.
- Nếu phân tích bất định, đăng ký trước paired product-group bootstrap với seed 2026 và 2.000 draws; các cặp chính là C_none−A_none, C_balanced−A_balanced và C_balanced−C_none cho Macro-F1/SPAM-1 F1. Ghi là exploratory conditional-on-OOF; nhiều so sánh và adaptive use of Train hạn chế kết luận. Không coi interval chứa 0 là chứng minh tương đương.
- Lập bảng Pareto/trade-off theo từng regime và lớp. Vì chưa có promotion rule cho baseline mới, đưa đề xuất có điều kiện; không tự chọn production chỉ bằng Macro-F1. Hỏi chủ dự án về mức lỗi chấp nhận được ở bước quyết định cuối nếu cần, sau khi đã có kết quả cụ thể.

**C4. Khả năng tái lập và bàn giao.**

Lưu config, source/dependency identities, hash nguồn và folds, seed, runtime, convergence warnings, trạng thái fit/resume. Dùng output riêng; không ghi đè một run khác. Private OOF/weights nằm trong ignored artifacts. Public report chỉ aggregate và câu tự viết. Không hiện review thật thuộc Eval/Anchor khi annotation còn mở; không log raw corpus rows/predictions/keys.

Viết báo cáo tiếng Việt ngắn để tôi gửi bạn, kèm bảng đầy đủ và file JSON tổng hợp. Nêu: cái gì tăng, cái gì giảm, bằng chứng nào là exploratory, ứng viên nào đáng thử, điều kiện trước export/tích hợp, giới hạn còn lại. Viết lệnh Windows CMD thực tế từ gốc repo, dùng `.venv` có sẵn, quote đường dẫn có dấu/khoảng trắng. Chạy lệnh --help và kiểm cú pháp; không đưa lệnh chưa tồn tại. Không tự gửi báo cáo ra ngoài.

### D. Ranh giới sản phẩm và kế hoạch dài hạn

Giải thích cách kết quả phục vụ ReviewGuard → routing → ReviewInsight → MatchGate → aggregation theo đúng spec. Không thêm toxicity label, numeric trust score, generated free-text claims hoặc tự sửa routing threshold. `p_NO` không phải độ phù hợp sản phẩm. Missing description dùng M4 theo contract; lỗi M5 không được silent fallback. Giữ ý nghĩa spam label, decision state và product-match status tách biệt.

Đánh giá việc còn thiếu để đạt G1 và các gate tiếp theo, giữ owner Huy/Minh. Không đánh dấu nhiệm vụ của người khác xong từ việc tests local qua. Không coi screen/gpu runner đã hoàn chỉnh chỉ vì N01/N02 smoke/timing có số.

Trong phiên này, không chạy neural screen/M4/M5, Test event hoặc deployment. Đề xuất bước tiếp theo theo ML_SPEC §7: screen ba backbone, chọn loss/seed, group CV, shuffled-description control, promotion và CPU latency. Quota D-75 là lịch sử; ngân sách hiện hành phải được xác minh trước khi thực thi ở một phạm vi sau. Không dùng smoke một fold 0.737693 để tuyên bố thắng pooled OOF.

### E. Dọn dẹp, kiểm thử và điều kiện hoàn tất

Chỉ xóa file có bằng chứng hết giá trị và không là đầu vào/bằng chứng của run: kiểm caller, Git status, hash/reference và đường dẫn thực tế trước. Bảo toàn dữ liệu, annotation, segmentation resources/cache, model A, artifact thí nghiệm, frozen manifests/registry, lịch sử quyết định và tài liệu có ngày. Không xóa file chỉ vì “cũ”, untracked hoặc tên có v1/v2. Không xóa cả tmp/caches theo lệnh lịch sử. D-80 đã dọn file một lần; kiểm hiện trạng trước khi nhận là đã xóa thêm.

Thêm unit/regression tests cho hành vi sửa: opt-in/default compatibility, full recipe export validation, raw/prepared parity, thiếu lớp hoặc sai class order, fold isolation, OOF coverage, determinism và integrity/resume của nghiên cứu mới. Không sửa tests hoặc giảm tolerance để che lỗi. Không đổi M2–M5/ReviewInsight ngoài compatibility test cần thiết.

Chạy:

```bat
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -q -ra
.venv\Scripts\python.exe -I scripts\validate_docs.py .
git diff --check
```

Rà toàn bộ Markdown hiện hành theo ảnh hưởng, đồng bộ README, PROJECT_STATUS, ROADMAP, IMPLEMENTATION_PLAN, operating guides và CHANGELOG. Ghi deviation trước khi đổi behavior; dùng ID quyết định tiếp theo còn trống. Giữ nghĩa, fixture, số/hashes và lịch sử. Áp dụng STE_POLICY_VI cho văn bản mới. Không ghi lại full protocol vào nhiều nơi nếu liên kết đủ.

Bàn giao phải có:

1. Phát hiện có bằng chứng và coverage còn thiếu.
2. Code và config tái lập, kết quả kiểm compatibility, những gì không thay đổi.
3. Bảng bốn recipe theo cả row/group CV, per-class metrics, confusion matrix và case stability.
4. Bất định, trade-off và kết luận không vượt dữ liệu.
5. Báo cáo gửi bạn, danh sách file đổi/xóa và lệnh CMD.
6. Kết quả checks thực tế, skip/failure/environment limits, local khác CI.
7. Việc còn chờ, owner và bước tiếp theo được phép.

Nếu thiếu dữ liệu/cache/dependency, triển khai phần có thể kiểm bằng synthetic fixtures, báo chính xác thứ thiếu và lệnh chuẩn bị. Không tạo số thực nghiệm giả. Nếu có đủ điều kiện, chạy hết nghiên cứu hữu hạn đã mô tả, không dừng ở stub. Không tự commit, push, merge, triển khai, thay baseline, truy cập held-out hoặc gửi tin nhắn cho người khác. Không cần hỏi lại các bước đọc, sửa local và kiểm đã được phép; chỉ hỏi khi quyết định còn thiếu thực sự thay đổi phạm vi hoặc đụng gate.
