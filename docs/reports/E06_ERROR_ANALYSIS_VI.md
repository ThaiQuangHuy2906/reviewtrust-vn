# Báo cáo phân tích lỗi hậu Test (E06)

Tài liệu này tổng hợp phân tích lỗi hậu Test (hạng mục **E06**, issue `#137`) theo [ML_SPEC §13](../ML_SPEC.md#13-error-analysis), [ML_SPEC §17.4](../ML_SPEC.md#174-metrics) và [IMPLEMENTATION_PLAN §5 E06](../IMPLEMENTATION_PLAN.md#e06--phân-tích-lỗi--sv1--sv2--tt). Toàn bộ số liệu đọc trực tiếp từ các tệp dự đoán đã niêm phong của sự kiện Test duy nhất (Gate G4, commit `70ff9b5f32ab1757b1ea769e232030955064c13f`, `event_receipt_sha256`: `60f5d02ee38f6339b297f2a91170387f63121a11653f73c8a2bdf699f6ee3735`), không chạy lại mô hình và không thay đổi bất kỳ quyết định thiết kế nào.

- **Tệp số liệu tổng hợp công khai:** [`reproducibility/metrics/e06_error_analysis.json`](../../reproducibility/metrics/e06_error_analysis.json) (SHA-256: `0099e7374f997dc4c3768ef792d1f67147ad6e8ca787b936f83d7c9369a5f6f2`, kiểm lọc rò rỉ dữ liệu riêng tư `0` vi phạm).
- **Mã tái lập:** [`src/reviewtrust/evaluation/error_analysis.py`](../../src/reviewtrust/evaluation/error_analysis.py), [`scripts/run_error_analysis.py`](../../scripts/run_error_analysis.py), [`tests/test_error_analysis.py`](../../tests/test_error_analysis.py).
- **Quy tắc bảo mật dữ liệu ([DATA_SPEC §11–§12](../DATA_SPEC.md#11-rights-and-privacy)):** Không trích nguyên văn bình luận, không chứa `row_id`, khóa sản phẩm, tên shop, thương hiệu cụ thể, số điện thoại hay đường dẫn. Mọi ví dụ định tính bên dưới đều đã được ẩn danh và **diễn đạt lại** theo đúng hiện tượng ngôn ngữ.

---

## 1. Tóm tắt kết luận chính

1. **ReviewGuard (`M4` seed 42 trên ViSpamReviews Test, `3.963` dòng):** Tỷ lệ lỗi tổng là **`9,01%` (`357/3.963`)**, thấp hơn `M5` (`9,26%`, `367` lỗi) và thấp hơn rõ rệt so với `M2w` (`13,15%`, `521` lỗi). Hai cặp nhầm lẫn chiếm hơn nửa số lỗi là **`SPAM-2 → NO-SPAM` (`117` ca, `32,8%`)** và **`SPAM-3 → NO-SPAM` (`78` ca, `21,8%`)**. Nhánh ngữ cảnh `M5` không giúp giảm lỗi `SPAM-3 → NO-SPAM` (`77` so với `78` của `M4`) và làm tăng lỗi tự tin cao trên `SPAM-2 → NO-SPAM` (`80` so với `67` ở ngưỡng `≥ 0,80`), đặc biệt sụt mạnh trên `tiki` (`0,5572` so với `0,6366` của `M4`).
2. **Dịch chuyển Live & Anchor (`RQ3c`, chỉ mô tả):** Trên tập Anchor (`167` dòng), khi nhãn nhóm khớp nhãn corpus (`125` dòng), độ chính xác của `M4` đạt **`94,40%`**. Ngược lại, trên **`42` dòng lệch nhãn (`team ≠ corpus`)**, có tới `37/42` dòng là nhãn spam trong corpus (nhiều nhất là `19` ca `SPAM-3`) có nội dung khen sản phẩm kèm ký tự đệm/kéo dài chữ mà nhóm giữ lại là `NO-SPAM`. Trên Live `v1` (`178` dòng), **`71,4%` lỗi (`35/49`) là `NO-SPAM → SPAM-3`**, tập trung ở nhóm bình luận rất ngắn `≤ 5` từ (`n = 67`, độ chính xác `44,78%` so với `92,59%` ở nhóm `6–20` từ).
3. **ReviewInsight (`I2` seed 42, dịch chuyển `UIT-ViSD4SA Test → VietTrust-Eval primary`):** Độ chính xác vẫn giữ tốt (`0,8675 → 0,7841`), nhưng **độ phủ (`recall`) giảm mạnh (`0,8162 → 0,5665`)**, kéo pair micro-F1 giảm `-0,1833` (`0,8411 → 0,6578`). Hai nguyên nhân chính là bỏ sót khía cạnh phần cứng ngoài điện thoại (`FEATURES -0,3671`, `STORAGE 0,0000`) và dự đoán dương tính giả `PERFORMANCE` (`-0,3171`) trên thiết bị lưu trữ/mạng. Ngược lại, `SER&ACC` chuyển miền gần như nguyên vẹn (`0,8589 → 0,8560`) và `PRICE` tăng (`0,6259 → 0,7500`).
4. **Hệ thống đầu-cuối `P1` (`30` sản phẩm test, `m_min = 2`):** Trong **`12` nhận định không được hỗ trợ (`12/76`)**, có **`9/12` (`75%`)** xuất phát từ lỗi khía cạnh của `I2` (tồn tại cả trong `P*` khi dùng guard vàng), chỉ **`3/12` (`25%`)** có phần lỗi lọt spam của `M4` (`U02`, `U09`, `U10`), và **`9/12`** xảy ra ngay tại ranh giới `m_min = 2` (số bình luận vàng `NO-SPAM` đúng bằng `1`). Trong **`21` nhận định bị bỏ sót**, có **`19/21` (`90,5%`)** do `I2` bỏ sót cặp khía cạnh và **`0/21`** do riêng `M4` lọc quá tay. Tỷ lệ nhiễm spam còn lại ở mức **`4,59%` (`9/196` bằng chứng)**: `4` ca `SPAM-2` lịch sự và `5` ca `SPAM-3` ngắn hoặc pha trộn lời khen, đều đi qua với `NO_SPAM_TOP`.

---

## 2. ReviewGuard — Cặp nhầm lẫn, bất đồng mô hình và phân rã lát cắt

### 2.1 Các cặp nhầm lẫn chính trên ViSpamReviews Test (`3.963` dòng)

| Cặp nhầm lẫn (`Vàng → Dự đoán`) | `M4` số ca (`% lỗi` / `% lớp vàng`) | `M4` TB xác suất đỉnh (`≥ 0,80`) | `M5` số ca (`≥ 0,80`) | `M2w` số ca |
| --- | ---: | ---: | ---: | ---: |
| **`SPAM-2 → NO-SPAM`** | **`117`** (`32,8%` / `37,9%`) | `0,800` (`67`) | `124` (`80`) | `127` |
| **`SPAM-3 → NO-SPAM`** | **`78`** (`21,8%` / `11,3%`) | `0,774` (`42`) | `77` (`48`) | `116` |
| **`NO-SPAM → SPAM-2`** | **`70`** (`19,6%` / `2,4%`) | `0,712` (`20`) | `75` (`20`) | `118` |
| **`NO-SPAM → SPAM-3`** | **`37`** (`10,4%` / `1,3%`) | `0,745` (`15`) | `34` (`17`) | `92` |
| **`SPAM-1 → NO-SPAM`** | **`16`** (`4,5%` / `29,6%`) | `0,882` (`12`) | `18` (`14`) | `16` |
| `SPAM-3 → SPAM-2` | `14` (`3,9%` / `2,0%`) | `0,603` (`3`) | `16` (`3`) | `14` |
| `SPAM-1 → SPAM-3` | `9` (`2,5%` / `16,7%`) | `0,742` (`4`) | `10` (`7`) | `5` |
| `NO-SPAM → SPAM-1` | `8` (`2,2%` / `0,3%`) | `0,620` (`1`) | `5` (`0`) | `12` |
| Các cặp khác (`SPAM-2↔SPAM-1/3`, `SPAM-1→2`) | `8` (`2,2%`) | — | `8` | `21` |
| **Tổng lỗi / Macro-F1** | **`357` (`9,01%`) / `0,7718`** | — | **`367` (`9,26%`) / `0,7558`** | **`521` (`13,15%`) / `0,7203`** |

- **Bất đồng `M4` vs `M5`:** Hai mô hình cùng đúng trên `3.551` dòng, cùng sai một lớp trên `305` dòng, cùng sai khác lớp trên `7` dòng. `M4` đúng khi `M5` sai trên **`55` dòng** (chủ yếu `SPAM-2` `21` và `NO-SPAM` `22`), còn `M5` đúng khi `M4` sai trên **`45` dòng** (`NO-SPAM` `23`, `SPAM-2` `14`, `SPAM-3` `8`, `SPAM-1` `0`). Khi sai, `M5` tự tin quá mức hơn `M4` ở cả ba nhóm lọt spam (`SPAM-2→NO-SPAM`: `80` vs `67`, `SPAM-3→NO-SPAM`: `48` vs `42`, `SPAM-1→NO-SPAM`: `14` vs `12`).
- **Bất đồng `M4` vs `M2w`:** `M4` thắng `M2w` **`278` đối `114`** (`2,44` lần), giảm mạnh nhất ở `NO-SPAM → SPAM-2` (`-48`), `NO-SPAM → SPAM-3` (`-55`) và `SPAM-3 → NO-SPAM` (`-38`).
- **Trạng thái định tuyến hiệu chuẩn của `M4` (`T = 1,212031`):** Nhánh `MIXED_EVIDENCE` (`uncertain`) rất gọn (`21` dòng toàn Test: `8` `NO-SPAM`, `4` `SPAM-2`, `9` `SPAM-3`). Phần lớn `NO-SPAM` (`2.788/2.911 = 95,8%`) đi đúng vào `product`, trong khi `16` `SPAM-1`, `113` `SPAM-2` và `69` `SPAM-3` lọt qua `NO_SPAM_TOP`.

### 2.2 Phân rã lỗi theo 5 chiều lát cắt ([ML_SPEC §13](../ML_SPEC.md#13-error-analysis))

| Chiều lát cắt | Nhóm (`n`) | `M4` Macro-F1 (`% lỗi`) | `M5` Macro-F1 | `M2w` Macro-F1 | Cặp lỗi nhiều nhất ở `M4` |
| --- | --- | ---: | ---: | ---: | --- |
| **Nền tảng** | `shopee` (`2.186`) | `0,7965` (`9,2%`) | `0,7837` | `0,7358` | `SPAM-2→NO-SPAM` (`60`) |
| | `tiki` (`1.777`) | `0,6366` (`8,7%`) | **`0,5572`** | `0,6223` | `SPAM-2→NO-SPAM` (`57`) |
| **Độ dài (từ)** | `le_5` (`426`) | **`0,6070`** (`9,2%`) | `0,6248` | `0,6368` | `SPAM-3→NO-SPAM` (`13`) |
| | `6_20` (`1.617`) | `0,7199` (`10,5%`) | `0,7143` | `0,6866` | `SPAM-2→NO-SPAM` (`63`) |
| | `21_50` (`1.414`) | **`0,8047`** (`7,9%`) | `0,7921` | `0,7391` | `SPAM-2→NO-SPAM` (`37`) |
| | `gt_50` (`506`) | `0,7192` (`7,1%`) | `0,6737` | `0,6029` | `SPAM-2→NO-SPAM` (`9`) |
| **Số sao** | `1 sao` (`71`) / `2 sao` (`20`) | `0,3328` (`12,7%`) / `0,3286` (`15,0%`) | `0,4013` / `0,4020` | `0,2311` / `0,2955` | `NO-SPAM→SPAM-2` (`5` / `2`) |
| | `3 sao` (`59`) / `4 sao` (`95`) | `0,6567` (`6,8%`) / `0,6545` (`6,3%`) | `0,6412` / `0,6633` | `0,4150` / `0,5934` | `NO-SPAM→SPAM-2` (`2`) / `SPAM-3` (`3`) |
| | `5 sao` (`3.718`) | `0,7749` (`9,0%`) | `0,7577` | `0,7251` | `SPAM-2→NO-SPAM` (`112`) |
| **Tỉ lệ chép mô tả** | `zero` (`405`) | `0,5679` (`8,6%`) | `0,5881` | `0,6442` | `SPAM-3→NO-SPAM` (`15`) |
| | `low_0_025` (`2.782`) | `0,7835` (`9,0%`) | `0,7655` | `0,7366` | `SPAM-2→NO-SPAM` (`79`) |
| | `mid_025_050` (`706`) | `0,7234` (`8,9%`) | `0,7134` | `0,6324` | `SPAM-2→NO-SPAM` (`31`) |
| | `high_050_080` (`58`) | `0,7117` (`3,4%`) | `0,7333` | `0,5552` | `SPAM-1→SPAM-3` (`1`) |
| | `very_high_gt_080` (`12`) | **`0,3333`** (`58,3%`) | `0,3864` | `0,2917` | `SPAM-1→SPAM-3` (`3`) |
| **Danh mục (tiêu biểu)** | Cao nhất: `Giày Dép` (`95`), `Thể Thao` (`220`) | `0,9338` (`2,1%`), `0,8611` (`5,5%`) | `0,9068`, `0,8369` | `0,8218`, `0,7871` | `SPAM-2→NO-SPAM` (`2`, `3`) |
| | Mục tiêu Insight: `Điện Thoai - Máy Tính` (`454`) | `0,7466` (`9,3%`) | `0,6891` | `0,7398` | `SPAM-2→NO-SPAM` (`16`) |
| | Thấp nhất: `Sách` (`114`), `Máy Ảnh` (`166`), `Khác` (`488`) | `0,5815` (`7,9%`), `0,6029` (`11,4%`), `0,7501` (`13,5%`) | `0,5303`, `0,5822`, `0,7633` | `0,5130`, `0,5259`, `0,7114` | `SPAM-2→NO-SPAM` (`3`, `7`, `26`) |

- **Nhận xét theo lát cắt:**
  - **Nền tảng là lối tắt mạnh ([DATA_SPEC §8](../DATA_SPEC.md#8-train-only-exploratory-facts)):** Dù tỷ lệ lỗi thô trên `tiki` (`8,7%`) thấp hơn `shopee` (`9,2%`), macro-F1 trên `tiki` thấp hơn `0,160` do `SPAM-1` và `SPAM-3` hiếm trên `tiki`. Đáng chú ý, `M5` sụt `-0,0794` so với `M4` trên `tiki` (mô tả dài, nhiều thông số kỹ thuật khiến cửa sổ mô tả đông cứng nhiễu tín hiệu).
  - **Bình luận quá ngắn (`le_5`) và `copy_containment = 0`:** Các nhận xét 1–5 từ ít ngữ cảnh khiến `M4` gặp khó hơn ở ranh giới `SPAM-3 ↔ NO-SPAM`, nơi mô hình từ vựng `M2w` lại giữ F1 nhỉnh hơn (`0,6368` vs `0,6070`).
  - **Đánh giá 1–2 sao (`n = 91`):** Macro-F1 thấp chủ yếu do mẫu rất nhỏ và vắng mặt một số lớp spam (`zero_division=0`), không đồng nghĩa tỷ lệ sai trên `NO-SPAM` cao đột biến (lỗi tập trung ở một số bình luận phàn nàn giao hàng/dịch vụ bị gán `SPAM-2`).
  - **`very_high_gt_080` (`n = 12`):** Khi bình luận chép gần trọn mô tả, mô hình hay nhầm lẫn giữa hai lớp spam (`SPAM-1` vs `SPAM-3`), dẫn tới lỗi `58,3%`.

### 2.3 Phân rã lỗi dịch chuyển Live & Anchor (`RQ3c`, chỉ mô tả)

- **VietTrust-Anchor (`167` dòng):**
  - Khi nhãn nhóm trùng nhãn corpus (`125/167` dòng), độ chính xác của `M4` là **`94,40%`** (khớp hiệu năng trên benchmark).
  - Khi hai bộ nhãn bất đồng (`42/167` dòng), `M4` chỉ khớp nhãn nhóm `40,48%` nhưng khớp nhãn corpus `57,14%`. Nguyên nhân: **`37/42` (`88,1%`)** ca bất đồng là các dòng bị corpus gán spam (`19` `SPAM-3`, `13` `SPAM-2`, `5` `SPAM-1`) nhưng được nhóm gán lại thành `NO-SPAM` vì vẫn chứa nhận xét thật về sản phẩm.
  - Khi hai người gán ban đầu đồng thuận (`sv1 == sv2`, `117` dòng), `M4` đạt độ chính xác `90,60%` theo nhãn nhóm; khi hai người gán ban đầu bất đồng (`50` dòng), độ chính xác giảm còn `58,00%`.
- **VietTrust-Live `v1` (`178` dòng, `49` lỗi):**
  - **`35/49` (`71,4%`)** lỗi là **`NO-SPAM → SPAM-3`**. Lỗi tập trung nặng vào nhóm bình luận ngắn **`le_5` từ (`67` dòng)**: độ chính xác chỉ **`44,78%`**, so với **`92,59%`** ở nhóm `6–20` từ (`81` dòng) và `76,92%` ở nhóm `21–50` từ (`26` dòng).
  - Khi `sv1 == sv2` (`142` dòng), độ chính xác đạt `78,87%`; khi `sv1 != sv2` (`36` dòng), chỉ còn `47,22%`. Điều này giải thích rõ hai thành phần của độ sụt tổng `-0,3955`: một nửa đến từ độ chênh tiêu chuẩn gán nhãn (`-0,1976`) và một nửa đến từ tỷ lệ lớn bình luận siêu ngắn (`≤ 5` từ) có nghĩa thật trên sàn hiện đại bị mô hình đánh dấu `SPAM-3` theo thói quen của corpus cũ (`-0,1906`).

---

## 3. Ví dụ định tính đã che và diễn đạt lại cho ReviewGuard ([ML_SPEC §13](../ML_SPEC.md#13-error-analysis))

Mọi trường hợp dưới đây được lấy từ các lỗi tự tin cao của `M4` (và nhóm lệch nhãn trên Anchor), đã **lược bỏ toàn bộ thông tin định danh** và **diễn đạt lại** (không sao chép nguyên văn).

### 3.1 Nhóm `SPAM-1 ↔ NO-SPAM` (`10` trường hợp diễn đạt lại)

| STT | Hướng lỗi | Bối cảnh (nền tảng / nhóm hàng / độ dài) | Diễn đạt lại hiện tượng & nhận định nguyên nhân |
| --- | --- | --- | --- |
| 1 | `SPAM-1 → NO-SPAM` | Sàn TMĐT A / Thời trang / `14` từ | Khen hàng đẹp, giá hợp lý và rủ mọi người cùng mua; giọng văn tự nhiên, không có tín hiệu quảng cáo hay liên kết nên cả `M4`, `M5`, `M2w` đều chọn `NO-SPAM`. |
| 2 | `SPAM-1 → NO-SPAM` | Sàn TMĐT B / Hàng tiêu dùng / `14` từ | Khen sản phẩm tốt, chất lượng cao, hứa tiếp tục tin dùng và cảm ơn người bán; cấu trúc trang trọng giống nhận xét mẫu nhưng thiếu dấu hiệu tiếp thị rõ ràng. |
| 3 | `SPAM-1 → NO-SPAM` | Sàn TMĐT A / Thời trang / `15` từ | Nhận xét ngắn về giao nhanh, đóng gói cẩn thận, hàng đẹp giá ưu đãi kèm chuỗi biểu tượng cảm xúc; giống hệt mẫu đánh giá `NO-SPAM` phổ biến trên sàn. |
| 4 | `SPAM-1 → NO-SPAM` | Sàn TMĐT A / Đồ uống / `10` từ | Mẫu khen quen thuộc về chất lượng, đóng gói, giao hàng kèm một dãy dài dấu chấm để đủ ký tự; `M2w` bắt sang `SPAM-3`, còn `M4/M5` vẫn giữ `NO-SPAM`. |
| 5 | `SPAM-1 → NO-SPAM` | Sàn TMĐT B / Hàng tiêu dùng / `28` từ | Viết đầy đủ từ xác nhận nhận hàng, giao nhanh, gói kỹ đến lời chúc bán đắt; văn phong lịch sự kiểu mẫu bán hàng nhưng không lộ mục tiêu quảng cáo. |
| 6 | `SPAM-1 → NO-SPAM` | Sàn TMĐT A / Đồ chơi / `29` từ | Giọng khen nhiệt tình kiểu mạng xã hội, nhắc quà tặng kèm và kêu gọi mọi người mua ủng hộ; khó phân biệt với người mua thật quá hào hứng. |
| 7 | `SPAM-1 → NO-SPAM` | Sàn TMĐT A / Thời trang / `25` từ | Khen rất xứng đáng so với tầm giá, chấm 5 sao và khen giao siêu nhanh; hoàn toàn thiếu dấu hiệu chép mô tả (`copy_containment = 0,12`). |
| 8 | `NO-SPAM → SPAM-1` | Sàn TMĐT A / Thời trang / `9` từ | Câu khen khuôn mẫu đúng từng cụm gợi ý sẵn của ứng dụng (chất lượng tuyệt vời, đóng gói chắc chắn); cả `M4`, `M5`, `M2w` đều nhận là `SPAM-1`, phản ánh ranh giới nhãn mơ hồ của corpus. |
| 9 | `NO-SPAM → SPAM-1` | Sàn TMĐT A / Đồ chơi / `13` từ | Kết hợp 3 cụm khen gợi ý sẵn về chất lượng, đóng gói và tốc độ giao hàng kèm lỗi chính tả nhẹ; rất giống các mẫu `SPAM-1` trong Train. |
| 10 | `NO-SPAM → SPAM-1` | Sàn TMĐT B / Mỹ phẩm / `65` từ | Bài nhận xét dài theo văn phong quảng bá chi tiết công dụng (nhiều thuật ngữ marketing về độ thẩm thấu và chống nắng); `M4` nghi là `SPAM-1` (xác suất `0,365`), còn `M5` và `M2w` giữ `NO-SPAM`. |

### 3.2 Nhóm `SPAM-2 ↔ NO-SPAM` (`10` trường hợp diễn đạt lại)

| STT | Hướng lỗi | Bối cảnh (nền tảng / nhóm hàng / độ dài) | Diễn đạt lại hiện tượng & nhận định nguyên nhân |
| --- | --- | --- | --- |
| 1 | `SPAM-2 → NO-SPAM` | Sàn TMĐT A / Đời sống / `23` từ | Khen chất liệu sờ thích và giá rẻ, nhắc đã mua nhiều lần; người viết có nêu cảm nhận chất liệu nên mô hình coi là `NO-SPAM` (`p = 0,980`), dù nhãn corpus xếp `SPAM-2`. |
| 2 | `SPAM-2 → NO-SPAM` | Sàn TMĐT A / Đời sống / `7` từ | Câu ngắn khen giá rẻ và chê giao hơi chậm; vừa có thông tin giá vừa có dịch vụ nên dễ gây tranh cãi ranh giới `SPAM-2/NO-SPAM`. |
| 3 | `SPAM-2 → NO-SPAM` | Sàn TMĐT A / Thời trang / `15` từ | Nhận xét giao đúng mẫu, chất lượng xứng giá tiền khi săn khuyến mãi; có cụm từ về chất lượng và giá nên cả ba mô hình xếp `NO-SPAM`. |
| 4 | `SPAM-2 → NO-SPAM` | Sàn TMĐT A / Sắc đẹp / `18` từ | Khen giao nhanh, đủ món không móp méo, ghi rõ hiệu quả phải dùng hết mới biết; không chứa cụm phủ định mạnh kiểu "chưa dùng" nên `M4` bỏ lọt. |
| 5 | `SPAM-2 → NO-SPAM` | Sàn TMĐT B / Điện thoại - Máy tính / `13` từ | Khen giao nhanh trong ngày, xác nhận hàng ổn và ghi sẽ lắp thử sau; từ "hàng ổn" kéo xác suất về `NO-SPAM` (`p = 0,973`). |
| 6 | `SPAM-2 → NO-SPAM` | Sàn TMĐT B / Điện tử / `80` từ | Bình luận rất dài tập trung vào giao hàng đúng hẹn, thợ lắp đặt thân thiện và chi phí vật tư ngoài; chỉ khen ngoại hình một câu ngắn nên corpus gán `SPAM-2`, còn mô hình thấy giàu chi tiết nên gán `NO-SPAM`. |
| 7 | `NO-SPAM → SPAM-2` | Sàn TMĐT B / Khác / `23` từ | Thông cảm giao trễ, khen đóng gói cẩn thận và nói rõ chưa dùng nên chưa biết chất lượng; về định nghĩa gần `SPAM-2` nhưng nhãn vàng corpus lại là `NO-SPAM`. |
| 8 | `NO-SPAM → SPAM-2` | Sàn TMĐT A / Khác / `23` từ | Khen đóng gói sạch, nói chưa nấu thử nên chưa rõ hương vị và hẹn ủng hộ nếu ngon; cả ba mô hình đều bắt sang `SPAM-2` với độ tin cậy cao (`0,919`). |
| 9 | `NO-SPAM → SPAM-2` | Sàn TMĐT B / Đời sống / `29` từ | Khen giao sớm trước hẹn, đóng gói ổn, chưa khui hộp lắp đặt nên chưa đánh giá thêm; đây là ví dụ điển hình của nhiễu nhãn biên `NO-SPAM/SPAM-2` trong corpus. |
| 10 | `NO-SPAM → SPAM-2` | Sàn TMĐT B / Điện thoại - Máy tính / `19` từ | Xác nhận giao nhanh, đúng hàng nhưng nhờ cửa hàng hỗ trợ kích hoạt bảo hành điện tử; mô hình gắn nhãn câu hỏi dịch vụ này sang `SPAM-2` (`p = 0,863`). |

### 3.3 Nhóm `SPAM-3 ↔ NO-SPAM` (`10` trường hợp diễn đạt lại)

| STT | Hướng lỗi | Bối cảnh (nền tảng / nhóm hàng / độ dài) | Diễn đạt lại hiện tượng & nhận định nguyên nhân |
| --- | --- | --- | --- |
| 1 | `SPAM-3 → NO-SPAM` | Sàn TMĐT A / Thời trang / `21` từ | Khen đeo đẹp nhưng dây hơi rộng phải cắt bớt và giao lâu — viết dưới trang bán **hộp đựng**, không phải đồng hồ; bình luận tự nhiên nhưng lệch sản phẩm khiến `M4` lẫn `M5` đều gán `NO-SPAM` (`p = 0,981`). |
| 2 | `SPAM-3 → NO-SPAM` | Sàn TMĐT A / Khác / `37` từ | Khen đóng gói tốt, thắc mắc sao nhanh hết pin — viết dưới sản phẩm **dịch vụ nạp thẻ trực tuyến**; nội dung câu chữ giống hệt đánh giá thiết bị thật. |
| 3 | `SPAM-3 → NO-SPAM` | Sàn TMĐT A / Thời trang / `15` từ | Khen đồng hồ đẹp xứng giá — viết dưới trang bán **pin cúc áo**; một dạng lệch vật phẩm mà văn bản đơn lẻ không đủ để phát hiện. |
| 4 | `SPAM-3 → NO-SPAM` | Sàn TMĐT A / Khác / `27` từ | Khen giao nhanh, hàng dùng ổn, mùi dễ chịu kèm một chuỗi dài biểu tượng hoa lặp lại; ngữ nghĩa phần đầu tích cực che lấp phần lặp cuối câu. |
| 5 | `SPAM-3 → NO-SPAM` | Sàn TMĐT A / Thời trang / `33` từ | Khen hàng ổn hợp giá rồi chèn thẳng cụm đếm số ký tự tối thiểu cùng dãy dấu chấm kéo dài; `M2w` bắt đúng `SPAM-3`, còn `M4/M5` vẫn chọn `NO-SPAM`. |
| 6 | `SPAM-3 → NO-SPAM` | Sàn TMĐT A / Máy ảnh / `27` từ | Phàn nàn dây nguồn quá ngắn khó treo thiết bị; nội dung hoàn toàn cụ thể nhưng nhãn corpus là `SPAM-3` (khả năng cao là nhiễu gán nhãn hoặc lệch biến thể). |
| 7 | `NO-SPAM → SPAM-3` | Sàn TMĐT A / Thời trang / `16` từ | Khen chất lượng hợp túi tiền rồi gõ thêm một chuỗi ký tự ngẫu nhiên vô nghĩa ở cuối câu để nhận xu; mô hình phạt mạnh chuỗi ký tự rác sang `SPAM-3` (`p = 0,981`). |
| 8 | `NO-SPAM → SPAM-3` | Sàn TMĐT A / Thời trang / `65` từ | Khen nhiệt tình về váy và giá nhưng lặp nguyên văn cùng một câu nhiều lần liên tiếp; mô hình nhận diện lặp văn bản là `SPAM-3` (`p = 0,964`). |
| 9 | `NO-SPAM → SPAM-3` | Sàn TMĐT B / Đồ chơi / `21` từ & `33` từ | Hai bình luận viết hoàn toàn bằng **tiếng Anh** mô tả trải nghiệm thật (độ mượt đồ chơi, mong muốn có túi nạp lại dầu gội); do tỷ lệ tiếng Anh ngoài phân phối thấp trong Train tiếng Việt nên cả `M4`, `M5`, `M2w` đều gán `SPAM-3`. |
| 10 | `NO-SPAM → SPAM-3` | Sàn TMĐT A / Thời trang / `17` từ | Nhận xét thật phản ánh giao sai màu nhưng gõ sai phím dày đặc trên hầu hết các từ tiếng Việt; mô hình hiểu nhầm là chuỗi gõ loạn ký tự (`SPAM-3`, `p = 0,892`). |

### 3.4 Trường hợp nhiễu gán nhãn và dịch chuyển tiêu chuẩn (Anchor `team ≠ corpus`, `10` trường hợp)

Theo [DATA_SPEC §7](../DATA_SPEC.md#7-data-quality-and-leakage-audit), độ đồng thuận gốc `κ ≈ 0,68` cho thấy nhiễu nhãn nội tại là có thật. Trên `42` ca bất đồng giữa nhãn nhóm và nhãn corpus ở tập Anchor, `10` trường hợp tự tin cao nhất đều thuộc một mẫu hình thống nhất (`corpus = SPAM-3`, `team = NO-SPAM`, `M4` khớp corpus ở `9/10` ca):

1. **Khen sản phẩm kèm đoạn gõ phím vô nghĩa cuối câu (`6/10` ca):** Người mua viết ngắn gọn cảm nhận thật ("hàng ổn", "tiện lợi", "ốp chất lượng vượt mong đợi", "đèn dùng ổn chưa rõ pin bao lâu") rồi chèn một chuỗi ký tự gõ loạn để đạt đủ độ dài nhận xu. Corpus gán `SPAM-3`, `M4` học theo đúng quy ước corpus (`SPAM-3`), trong khi nhóm ưu tiên giữ phần nhận xét thật là `NO-SPAM`.
2. **Khen sản phẩm kèm kéo dài nguyên âm/phụ âm dày đặc (`3/10` ca):** Người mua khen hàng tốt, giao nhanh nhưng kéo dài một chữ cái hàng chục lần để lấy xu. Quy ước corpus coi đây là rác ký tự (`SPAM-3`), còn nhóm coi là nhấn mạnh cảm xúc (`NO-SPAM`).
3. **Bình luận hoàn chỉnh, sạch chữ nhưng mang nhãn corpus `SPAM-3` (`1/10` ca):** Người mua khen chi tiết độ chắc chắn của giá đỡ và chiều dài dây sạc, không có ký tự rác; cả hai người gán của nhóm lẫn `M4` đều xếp `NO-SPAM`, cho thấy một phần nhỏ nhiễu nhãn trực tiếp trong corpus gốc (tuyệt đối không tự sửa nhãn gốc theo quy tắc dữ liệu).

---

## 4. ReviewInsight — Lỗi dịch chuyển miền (`UIT-ViSD4SA Test → VietTrust-Eval`)

### 4.1 So sánh phân rã lỗi của `I2` (seed 42)

| Tập đánh giá (`n`) | Pair micro-F1 | Precision / Recall | TP / FP / FN | FN: thiếu khía cạnh / sai cực tính | FP: khía cạnh thừa / sai cực tính | Lỗi định vị bằng chứng (`misses / TP`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **UIT-ViSD4SA Test (`2.225`)** | `0,8411` | `0,8675` / `0,8162` | `5.266` / `804` / `1.186` | `823` (`69,4%`) / `363` (`30,6%`) | `506` (`62,9%`) / `298` (`37,1%`) | `236 / 5.249` (`4,50%`) |
| **VietTrust-Eval primary (`214` `NO-SPAM`)** | `0,6578` | `0,7841` / **`0,5665`** | `345` / `95` / `264` | **`200` (`75,8%`)** / `64` (`24,2%`) | **`70` (`73,7%`)** / `25` (`26,3%`) | `33 / 345` (`9,57%`) |
| VietTrust-Eval tất cả (`302`) | `0,6600` | `0,7758` / `0,5743` | `460` / `133` / `341` | `265` / `76` | `94` / `39` | `38 / 460` (`8,26%`) |

- **Bối cảnh so với baseline:** `I2` vẫn vượt xa `I1` (`0,7086 → 0,5290`) và `I0` (`0,5984 → 0,3751`) ở cả hai miền, cho thấy chuyển miền kém ở độ phủ là đặc tính chung của khoảng cách miền từ điện thoại đơn lẻ sang nhóm phụ kiện/PC đa dạng.
- **Lệch cực tính phổ biến nhất:** Trên UIT Test là các cặp liên quan tới nhãn trung tính `NEUTRAL` (`BATTERY:NEUTRAL→POSITIVE` `21`, `PERFORMANCE:NEUTRAL→POSITIVE` `17`, `PERFORMANCE:NEUTRAL→NEGATIVE` `15`). Trên VietTrust-Eval primary đứng đầu là **`GENERAL:NEUTRAL → POSITIVE` (`10` ca)**.

### 4.2 Dịch chuyển theo 10 khía cạnh (`I2` seed 42)

| Khía cạnh | UIT Test F1 (`n`) | VietTrust-Eval primary F1 (`n`) | Chênh lệch (`Δ`) | Lỗi trên Eval (`thiếu FN / thừa FP / sai cực tính FN`) |
| --- | ---: | ---: | ---: | --- |
| `BATTERY` | `0,9626` (`1.018`) | `0,7368` (`9`) | `-0,2257` | `2 / 3 / 1` |
| `CAMERA` | `0,9309` (`588`) | `0,0000` (`1`) | `-0,9309` | `1 / 2 / 0` |
| `DESIGN` | `0,8867` (`376`) | `0,7977` (`89`) | `-0,0891` | `24 / 15 / 8` |
| **`FEATURES`** | `0,8741` (`730`) | **`0,5070`** (`51`) | **`-0,3671`** | **`35`** `/ 2 / 7` |
| `GENERAL` | `0,8965` (`1.337`) | `0,7559` (`144`) | `-0,1406` | `52 / 14 / 19` |
| **`PERFORMANCE`** | `0,9033` (`1.169`) | **`0,5862`** (`24`) | **`-0,3171`** | `7 /` **`17`** `/ 3` |
| `PRICE` | `0,6259` (`252`) | **`0,7500`** (`52`) | **`+0,1241`** | `19 / 3 / 2` |
| `SCREEN` | `0,8606` (`260`) | `0,7000` (`21`) | `-0,1606` | `9 / 5 / 6` |
| `SER&ACC` | `0,8589` (`494`) | **`0,8560`** (`138`) | **`-0,0029`** | `39 / 9 / 18` |
| **`STORAGE`** | **`0,0000`** (`34`) | **`0,0000`** (`12`) | `0,0000` | **`12`** `/ 0 / 0` |

### 4.3 Năm nhóm lỗi dịch chuyển miền tiêu biểu (đã che và diễn đạt lại)

1. **Từ vựng tính năng ngoài điện thoại bị bỏ sót (`FEATURES`, `35` FN):** Bình luận về màn hình máy tính nhắc cổng kết nối hình ảnh, tính năng đồng bộ khung hình, chân đế gắn ốc; bình luận về giá đỡ máy tính xách tay nhắc nhiều nấc điều chỉnh và đệm cao su chống trượt; bình luận về máy đọc sách nhắc cách chép tài liệu. Vì UIT Train chỉ gồm điện thoại thông minh, `I2` không nhận diện được các khái niệm phần cứng này.
2. **Đánh đồng tốc độ truyền tải / sóng mạng / thao tác cài đặt sang `PERFORMANCE` (`17` FP):** Khi bình luận về ổ cứng di động khen tốc độ sao chép tệp nhanh, bộ mở rộng sóng mạng khen tín hiệu ổn định dễ cài đặt, hoặc thiết bị lưu trữ có khe trượt mượt, `I2` tự động kích hoạt `PERFORMANCE#POSITIVE` theo phản xạ từ bình luận điện thoại ("chạy mượt"), gây ra phần lớn nhận định sai trên nhóm phụ kiện.
3. **Nhầm bao bì vận chuyển sang thiết kế sản phẩm (`DESIGN#NEGATIVE` FP):** Khi người mua màn hình phàn nàn thùng đóng gói sơ sài, thiếu lớp mút đệm bảo vệ (`SER&ACC#NEGATIVE`), `I2` lại gán `DESIGN#NEGATIVE` vì các từ mô tả độ mỏng manh/sơ sài xuất hiện gần tên thiết bị.
4. **Hạn chế độ phủ ở khía cạnh hiếm `STORAGE` (`0/12` ở Eval, `0/34` ở UIT Test):** Do `STORAGE` chỉ có `93` lượt xuất hiện trên `7.785` bình luận UIT Train, xác suất đầu ra ở ngưỡng chung `0,5` không đủ vượt ngưỡng cho các bình luận về dung lượng thực của USB hoặc bộ nhớ máy.
5. **Bình luận dài nhiều mệnh đề bị sót các nhãn đa cực tính và nhãn `NEUTRAL`:** Trên nhóm bình luận dài (`4+` mệnh đề, nhiều nhất `11–19` mệnh đề ở các đánh giá màn hình và điện thoại), `I2` thường chỉ bắt `2–3` cặp nổi bật nhất, bỏ sót các nhận xét trung tính hoặc sắc thái vừa khen vừa chê cùng một khía cạnh; tỷ lệ trật mệnh đề bằng chứng cũng tăng gấp đôi trên miền sàn (`9,57%` so với `4,50%` trên UIT Test).

---

## 5. Đầu-cuối `P1` — Nhận định không được hỗ trợ, nhiễm spam còn lại và MatchGate ([ML_SPEC §17.4](../ML_SPEC.md#174-metrics))

### 5.1 Toàn bộ `12` nhận định không được hỗ trợ của `P1` (`12/76` nhận định hiển thị)

Bảng tổng hợp nguyên nhân gốc:
- **`m_min_boundary_aspect`:** **`7/12`** (`58,3%`) — số bình luận vàng `NO-SPAM` đúng bằng `1` (chưa đạt `m_min = 2`), bị đẩy vượt ngưỡng nhờ bình luận `NO-SPAM` có dự đoán khía cạnh sai từ `I2`.
- **`aspect_error`:** **`2/12`** (`16,7%`) — số bình luận vàng `NO-SPAM` bằng `0`, hoàn toàn do `I2` dự đoán nhầm khía cạnh.
- **`m_min_boundary_guard`:** **`2/12`** (`16,7%`) — số bình luận vàng `NO-SPAM` bằng `1`, bị đẩy vượt ngưỡng nhờ bình luận spam lọt qua `M4`.
- **`guard_and_aspect`:** **`1/12`** (`8,3%`) — phối hợp giữa `1` bình luận spam lọt qua `M4` và `1` lỗi khía cạnh của `I2`.

| Mã | Nhóm SP ẩn danh | Cặp nhận định | Nguyên nhân gốc | Hỗ trợ vàng (`NO-SPAM`) → `P1` | Xuất hiện ở `P*` / `P1-gold` | Diễn đạt lại nguyên nhân cụ thể (đã che thông tin) |
| --- | --- | --- | --- | :---: | :---: | --- |
| `U01` | `P03` | `GENERAL#POSITIVE` | `m_min_boundary_aspect` | `1 → 4` | Có / Không | Ba bình luận `NO-SPAM` khen ổn định theo tầm giá hoặc dùng cơ bản ổn được nhóm gán ở khía cạnh cụ thể/trung tính, nhưng `I2` gom sang `GENERAL#POSITIVE`. |
| `U02` | `P04` | `PRICE#POSITIVE` | `m_min_boundary_guard` | `1 → 2` | Không / Có | Có `1` nhận xét `NO-SPAM` khen giá rẻ; `1` nhận xét `SPAM-2` khen giá rẻ kiểu chung chung lọt qua `M4` (`p_NO = 0,970`) đẩy cặp này đạt `m_min = 2`. |
| `U03` | `P06` | `PERFORMANCE#NEGATIVE` | `m_min_boundary_aspect` | `1 → 2` | Có / Không | Hai bình luận về thiết bị lưu trữ nhắc máy hơi ấm khi cắm lâu; một ca không mang nhãn vàng `PERFORMANCE#NEGATIVE` nhưng `I2` đánh dấu tiêu cực như lỗi nóng máy điện thoại. |
| `U04` | `P14` | `DESIGN#POSITIVE` | `m_min_boundary_aspect` | `1 → 2` | Có / Không | Hai bình luận khen phụ kiện đẹp; một ca có sắc thái khác ở nhãn vàng nhưng `I2` dự đoán `DESIGN#POSITIVE`, đẩy lên ngưỡng `2`. |
| `U05` | `P20` | `FEATURES#NEGATIVE` | `m_min_boundary_aspect` | `1 → 2` | Có / Không | Bình luận dài về máy đọc sách nêu hạn chế nhỏ của một tính năng từ điển cùng nhận xét màn hình cảm ứng; `I2` gán thêm `FEATURES#NEGATIVE` ở một bình luận không có cặp vàng này. |
| `U06` | `P20` | `PERFORMANCE#POSITIVE` | `aspect_error` | `0 → 2` | Có / Không | Bình luận khen thao tác dùng máy đọc sách dễ dàng và phản hồi ổn; `I2` dự đoán `PERFORMANCE#POSITIVE` trong khi nhãn vàng không xếp vào hiệu năng. |
| `U07` | `P21` | `DESIGN#NEGATIVE` | `m_min_boundary_aspect` | `1 → 3` | Có / Không | Hai bình luận màn hình chê bao bì đóng gói sơ sài thiếu xốp đệm (`SER&ACC#NEGATIVE`) bị `I2` phân loại nhầm sang `DESIGN#NEGATIVE`. |
| `U08` | `P22` | `FEATURES#POSITIVE` | `m_min_boundary_aspect` | `1 → 2` | Có / Không | Bình luận khen điện thoại phổ thông hai SIM, nghe gọi tiện và âm thanh tốt; `I2` suy rộng sang `FEATURES#POSITIVE` trên một bình luận chỉ có nhãn vàng ở các khía cạnh khác. |
| `U09` | `P24` | `GENERAL#POSITIVE` | `m_min_boundary_guard` | `1 → 3` | Không / Có | Chỉ `1` bình luận `NO-SPAM` mang cặp vàng này; `2` bình luận `SPAM-3` dài pha trộn lời khen và câu chữ lạc đề/ký tự nhiễu lọt qua `M4` (`p_NO = 0,949` và `0,963`) kéo vượt ngưỡng `2`. |
| `U10` | `P24` | `PRICE#POSITIVE` | `guard_and_aspect` | `0 → 2` | Không / Có | Phối hợp `1` bình luận `SPAM-2` khen giá khuyến mãi lọt qua `M4` (`p_NO = 0,900`) và `1` bình luận `NO-SPAM` nhắc mua nhiều món giá rẻ mà `I2` dự đoán `PRICE#POSITIVE`. |
| `U11` | `P25` | `PERFORMANCE#POSITIVE` | `m_min_boundary_aspect` | `1 → 6` | Có / Không | Năm bình luận `NO-SPAM` khen tốc độ đọc/chép tệp của ổ cứng di động bị `I2` gán sang `PERFORMANCE#POSITIVE` thay vì khía cạnh phù hợp với thiết bị lưu trữ. |
| `U12` | `P30` | `PERFORMANCE#POSITIVE` | `aspect_error` | `0 → 4` | Có / Không | Bốn bình luận khen bộ kích sóng mạng dễ cài đặt và tín hiệu ổn định bị `I2` gán nhầm thành `PERFORMANCE#POSITIVE` (hiệu năng xử lý). |

- **Nhận định bị bỏ sót (`21/85` cặp trong `C*`):** **`19/21` (`90,5%`)** do `aspect_miss` (`I2` không phát hiện đủ `≥ 2` lượt cho các cặp `FEATURES#POSITIVE` `5`, `DESIGN#POSITIVE` `4`, `PRICE#POSITIVE` `4`, `STORAGE#POSITIVE` `3`, `DESIGN#NEGATIVE` `2`, `GENERAL#POSITIVE` `2`, `SCREEN#NEGATIVE` `1`), `2/21` do phối hợp cả hai tầng (`both`), và **`0/21`** do riêng `M4` lọc nhầm `NO-SPAM`.

### 5.2 Chín bằng chứng nhiễm spam còn lại trong `P1` (`9/196 = 4,59%`)

Tất cả `9` bằng chứng nhiễm spam (`4` `SPAM-2`, `5` `SPAM-3`, `0` `SPAM-1`) đều đi vào báo cáo qua trạng thái `NO_SPAM_TOP` với xác suất hiệu chuẩn `p_NO` trung vị `0,9490` (từ `0,6079` đến `0,9703`):

- **`4` ca `SPAM-2` (`C01`, `C02`, `C06`, `C09`):** Đều là lời khen ngắn gọn về giao hàng nhanh, giá rẻ khi săn ưu đãi hoặc khen chung độ ổn định của hãng (`p_NO` từ `0,804` đến `0,970`); `2/4` ca trực tiếp góp phần tạo nhận định không được hỗ trợ (`U02`, `U10`).
- **`3` ca `SPAM-3` siêu ngắn (`C03`, `C07`, `C08`):** Cụm khen 2–3 từ kiểu "rất hài lòng", "rất ưng ý", "rất tốt" (`p_NO = 0,608`, `0,961`, `0,962`), đúng cùng mẫu hình bình luận ngắn đã gây lỗi trên Live `v1`; cả 3 ca này đều nằm dưới nhận định đã được hỗ trợ sẵn (`GENERAL#POSITIVE`).
- **`2` ca `SPAM-3` pha trộn (`C04`, `C05` trên `P24`):** Bình luận dài kể chuyện mua đợt khuyến mãi hoặc chêm chuỗi chữ gõ lỗi vào giữa lời khen sản phẩm (`p_NO = 0,949`, `0,963`), trực tiếp tạo nhận định không được hỗ trợ `U09`.

### 5.3 Lỗi của MatchGate (`E09`, chế độ đóng băng `display_only`)

- **Từ chối nhầm trên cặp tự nhiên (`3/247 = 1,21%` vàng `MATCH`):** Gồm `1` ca `INCOMPATIBLE_ASPECT` trên nhóm thiết bị lưu trữ (`thẻ nhớ, USB, ổ cứng`), `1` ca `OTHER_PRODUCT_TYPE` trên nhóm `linh kiện máy tính khác`, và `1` ca `OTHER_PRODUCT_TYPE` trên nhóm `màn hình máy tính`. Ngoại lệ **D-114** trên hai từ `ram` và `bàn phím` chỉ kích hoạt đúng **`1` ca** trên nhóm nhãn vàng `laptop, máy tính để bàn` (do từ `bàn phím`, `0` ca do `ram`, `0` ca trên điện thoại và `0` ca trên swap).
- **Bỏ lọt lệch sản phẩm trong phép thử swap (`66/89` vàng `MISMATCH`, recall `25,84%`, precision `85,19%`):** Phần lớn ca bỏ lọt thuộc hai nhóm nguyên nhân vốn nằm ngoài phạm vi bộ quy tắc từ điển: **`37/66` (`56,1%`)** không có tín hiệu loại sản phẩm cụ thể (`NO_SIGNAL`, bình luận chỉ khen chung hoặc giao hàng), **`15/66` (`22,7%`)** chỉ nhắc khía cạnh dùng chung giữa hai loại hàng (`COMPATIBLE_ASPECT` như giá, thiết kế), **`12/66` (`18,2%`)** do sản phẩm đích không suy được loại (`PRODUCT_TYPE_UNKNOWN`), và `2/66` do bình luận vô tình chứa từ khóa trùng loại đích (`TYPE_MENTIONED`). Trong `66` ca bỏ lọt, `65` ca thuộc cặp khác loại sản phẩm và `1` ca cùng loại.

---

## 6. Hàm ý cho báo cáo mô hình và hướng cải thiện sau môn học

Không chỉnh sửa mô hình hay ngưỡng từ kết quả Test (theo quy tắc khoa học của dự án). Các phát hiện từ E06 đi thẳng vào phần hạn chế và hướng phát triển của `02-model-report.pdf` và báo cáo cuối kỳ:

1. **Giới hạn trần do nhiễu nhãn và định nghĩa `SPAM-2/3`:** Khi `M4` đạt `94,4%` trên phần Anchor đồng thuận giữa nhóm và corpus, cải thiện lớn tiếp theo không nằm ở kiến trúc phức tạp hơn (`M5` đã chứng minh không thắng `M4`) mà ở bộ hướng dẫn gán nhãn nhất quán cho hai vùng biên: bình luận khen ngắn `≤ 5` từ và bình luận có nhận xét thật kèm ký tự đệm nhận xu.
2. **Đòn bẩy lớn nhất cho hệ thống đầu-cuối là thích ứng miền ReviewInsight:** Với `75%` nhận định không được hỗ trợ và `90,5%` nhận định bị bỏ sót của `P1` đến từ `I2`, việc bổ sung dữ liệu gán nhãn khía cạnh ngoài điện thoại (phụ kiện, thiết bị mạng, lưu trữ, màn hình) và xử lý lớp hiếm `STORAGE` sẽ đem lại mức cải thiện lớn hơn nhiều so với tinh chỉnh thêm ở ReviewGuard.
3. **Khắc phục lỗ hổng không dấu (`no_diacritics`) và tiếng Anh:** E05 cho thấy `M4` giảm `-0,3231` khi mất dấu và E06 chỉ ra các bình luận tiếng Anh thật bị đánh dấu `SPAM-3`; trong bản mở rộng ngoài phạm vi đóng băng hiện tại, tăng cường dữ liệu bỏ dấu có kiểm soát hoặc tách nhánh ngôn ngữ trước khi chấm sẽ trực tiếp giảm nhóm lỗi này.
