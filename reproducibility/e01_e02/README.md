# Bảng tổng hợp E01 (full-Train refit) và E02 (hiệu chỉnh Dev `fp32`, G3)

**Ngày thực hiện:** 09/12/2026 · **Gate mở khóa:** `design-freeze` (`717cb55`) · **Quyết định liên quan:** [D-116](../decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5), [D-118](../decisions.md#d-118--quy-cách-lưu-trữ-e01-tách-cache-held-out-e02-và-sửa-đường-dẫn-live-v3-cho-a06).

Tệp này chỉ chứa số liệu tổng hợp và mã SHA-256. Toàn bộ trọng số `.safetensors`, mảng cổ điển, cache tách từ và logit Dev nằm trong thư mục riêng tư bị Git bỏ qua (`artifacts/e01/`, `artifacts/e02/`, `data/interim/`). Không có dữ liệu thô, định danh dòng, nhãn hay kết quả tập Test nào được đọc hoặc đánh giá (`test_used = false`).

Nguồn JSON công khai:

- E01: [e01_refit.json](../metrics/e01_refit.json) (`artifacts/e01/summary.json` SHA-256 `de0b256d79572a4cea2db8a2ddb57604ac8f3def262e907893eae2c36a784e1e`, commit `df7f9c2`, `code_dirty: false`).
- Tiền tách từ không nhãn E02: [heldout_presegment.json](../metrics/heldout_presegment.json) (cache riêng tư `data/interim/segmented_heldout_v2.parquet` SHA-256 `85d4f48c8819f5683028e11859e43261d384a133ec5d87c1dc3fa664e5de70db`).
- Hiệu chỉnh Dev E02: [calibration.json](../metrics/calibration.json) (`artifacts/e02/summary.json` SHA-256 `5160df92bb2ae5bc083fc00a0f941821cde63984bacb4094abe43e7edb55518e`, commit `93ad34f`, `code_dirty: false`).

## 1. E01 — Huấn luyện lại toàn bộ `P_bench` Train (14.284 dòng)

Phần cứng: GPU `NVIDIA GeForce RTX 3070 Laptop GPU` (8 GB VRAM, `.venv-gpu`, `torch==2.15.0+cu132`, `transformers==5.5.0`, `scikit-learn==1.9.1`, `lightgbm==4.7.0`, `safetensors==0.8.0`). Tổng thời gian fit: `2.309,07 giây` (`0,6414 giờ`: `51,73 giây` cổ điển + `2.257,34 giây` neural). Không dùng early stopping và không đọc Dev/Test (`held_out_used = false`).

Lưu ý theo [ML_SPEC §7.3 bước 5](../../docs/ML_SPEC.md#73-selection-rules-deterministic): mỗi epoch toàn Train chạy `893` lô batch 16 (`≈ 1,67×` so với `≈ 536` lô trên 60% Train ở `cv3_row`). Do `fp16` `GradScaler` bỏ qua `1–5` bước đầu khi tràn gradient (và bỏ qua `scheduler.step()` tương ứng), số bước optimizer thực tế là `1.781–1.785` cho 2 epoch và `3.568` cho 4 epoch.

### 1.1 Bảy mô hình cổ điển (lưu không dùng `pickle`, kiểm parity trên 64 dòng Train)

| Mô hình | `C` | Hỗ trợ xác suất | Thời gian fit (giây) | Sai lệch parity tối đa | SHA-256 `manifest.json` (`artifacts/e01/classical/<id>/`) |
|---|---:|---|---:|---:|---|
| `M0` | — | Có | 0,06 | `0,0` | `a0e2f4b02213e2a70cf0fb15bc4e71bd0e2622c9cb6944cdf42648d553e3f482` |
| `M1` | 2,0 | Có | 10,28 | `0,0` | `0122d9b9b3075c910b1e7c05f9f30e06f83029dafbdbf92449bc6624db2836ec` |
| `M1w` | 2,0 | Có | 9,80 | `0,0` | `90b8314ea3b4ca352627d7bddc7e29a81b54410d0f1913691c46020fd2470ab3` |
| `M2` | 2,0 | Không (`LinearSVC`) | 4,66 | `0,0` | `f1094850eafb1ce7d76400db4f57f014b8911c9ec110f65e7f150f4ed1e898e6` |
| `M2w` (tốt nhất CV) | 0,5 | Không (`LinearSVC`) | 5,04 | `0,0` | `36527a5a4878a48ced927aa3a5d072e5338f73b370669ce2c8bedaad9728c44c` |
| `M3` (LightGBM) | — | Có | 10,05 | `0,0` | `48681774afea4b0aa91bf422937b0d189377e880deb36c2480c4ba2596ae45b3` |
| `M1c` | 2,0 | Có | 11,84 | `0,0` | `00644363f9a79cce0f25e5fb98726f2255dd7dbfa5b6c7eca58b7b79a4456ea8` |

### 1.2 Tám mô hình neural toàn Train (`loss = L0`, trọng số lưu `float32` `.safetensors`)

Từ vựng danh mục `M5` toàn Train (`12` danh mục, chỉ số `0` cho `unknown`): `artifacts/e01/m5_category_vocabulary.json`, SHA-256 `6708edb566efd133d0acbe5d4ea7d59aa859a02a05146b206a27789752f18f5d`. Cache cửa sổ mô tả Train tái dùng từ N06 (`artifacts/n06/`, manifest SHA-256 `d51397c9bb8dd5840fb78b84459c61803f9d4029794587e74e54cccc0c0d8066`). Toàn bộ tệp tạm `trainer-*.pt` và `epoch-*.safetensors` đã dọn sau khi xác minh `final.safetensors` (`0` tệp còn sót).

| Run ID | Backbone | `lr` | `final_epochs` | Seed | Bước opt | Train loss theo epoch | Thời gian (giây) | SHA-256 `final.safetensors` |
|---|---|---:|---:|---:|---:|---|---:|---|
| `E01.M4.phobert.lr2e-05.ep2.seed42` | `vinai/phobert-base` | `2e-5` | 2 | 42 | 1.783 | `0,41520 → 0,24298` | 230,05 | `b0a325251fe38acc7f9db68eb0f6909ca8318983bc0eeada5941981b8dd4de8e` |
| `E01.M4.phobert.lr2e-05.ep2.seed13` | `vinai/phobert-base` | `2e-5` | 2 | 13 | 1.781 | `0,40828 → 0,24283` | 240,10 | `a97a6ad08156517187a116296d694fabda22709d43dabc280836530190407ab6` |
| `E01.M4.phobert.lr2e-05.ep2.seed2026` | `vinai/phobert-base` | `2e-5` | 2 | 2026 | 1.782 | `0,42471 → 0,24672` | 245,47 | `0ed0a7efb3de10038c2af7f57e25db57230c559430afa2cd2f48eb0c3501bf11` |
| `E01.M5.phobert.lr2e-05.ep2.seed42` | `vinai/phobert-base` | `2e-5` | 2 | 42 | 1.781 | `0,46219 → 0,26006` | 238,97 | `3d7b3728dc9170480bc3874513405ead70fd3034c7cc6edb6106a728bd589cef` |
| `E01.M5.phobert.lr2e-05.ep2.seed13` | `vinai/phobert-base` | `2e-5` | 2 | 13 | 1.782 | `0,45975 → 0,26501` | 291,61 | `dd31185328d8e0c7cccdc1337c6fcdfdb9bcb858dab6da1017b91c03d1ad450d` |
| `E01.M5.phobert.lr2e-05.ep2.seed2026` | `vinai/phobert-base` | `2e-5` | 2 | 2026 | 1.781 | `0,45973 → 0,26854` | 289,90 | `02f266e1428d601e7371a6bada428b7afe44346c297c60dde55b89f48391bb13` |
| `E01.M4-V.visobert.lr1e-05.ep2.seed42` | `uitnlp/visobert` | `1e-5` | 2 | 42 | 1.785 | `0,45179 → 0,26070` | 248,76 | `ee6939c85a55fd0e2cdf18b8504a6802675bfe7dab02e4465e3d9d86de185317` |
| `E01.M4-B.bamibert.lr5e-06.ep4.seed42` | `Qualcomm-AI-Research/BamiBERT` | `5e-6` | 4 | 42 | 3.568 | `0,53210 → 0,30330 → 0,25797 → 0,22735` | 472,48 | `465eae7a14984c8f8687d65f147a94748f7c22086615ff1edd61e541ea7acad1` |

Kiểm đối chiếu 3 checkpoint `R1` tái dùng từ N09 (`artifacts/n09/jobs/*/checkpoints/best.safetensors`, `best_epoch = 1`, khớp [r1_dev.json](../metrics/r1_dev.json)):

- `N09.R1.phobert.seed42`: `091472863edcc6b59df13da6de38c3d43fc5efd5cc34ae3930f8d728ff4ec2dc`
- `N09.R1.phobert.seed13`: `24e961019b0eb93aa5b8e729e056b4b3420fd10812d9327a3beb9adfafc79e88`
- `N09.R1.phobert.seed2026`: `1a7c126141083e0d807e022cb13550e3ad5e524b54cf81e2da1b1e01f37302fb`

## 2. E02 — Tiền tách từ không nhãn và hiệu chỉnh nhiệt độ trên Dev (`fp32`)

### 2.1 Cache tách từ held-out riêng biệt (`data/interim/segmented_heldout_v2.parquet`)

- Tài nguyên tách từ giữ nguyên bản ghim `configs/text/segmenter.yaml` (`py_vncorenlp==0.1.4`, Java 17 VnCoreNLP 1.2, `tone_v1.yaml`). Cả `configs/text/segmenter.yaml` và cache D05 (`data/interim/segmented_v2.parquet`, 23.181 dòng) cùng toàn bộ `data/manifests/*` giữ nguyên byte-by-byte.
- Tổng số dòng: **`23.855`** (`29.633` trường đã xác minh round-trip, `22.874` đầu vào duy nhất, `0` trường rỗng, `92.979` mệnh đề đã kiểm offset).
- Phân rã: `vispam:dev` (`1.589`), `vispam:test` (`3.963`), `vispam_raw_only:test` (`11`), `uit:test` (`2.225`), `live:v1` (`178`), `live:v3` (`37`), và 4 phép biến đổi độ bền trên toàn `3.963` dòng `vispam:test` (`no_diacritics`: 3.779 dòng đổi, `teencode`: 2.521 dòng đổi, `repeated_characters`: 3.933 dòng đổi, `spacing_punctuation`: 3.159 dòng đổi; `repeated_characters` tách sẵn cho cả 3.963 dòng mà **không đọc nhãn**, E05 sẽ lọc riêng dòng gold `NO-SPAM` theo [ML_SPEC §11](../../docs/ML_SPEC.md#11-robustness-study-rq3b)).

### 2.2 Hiệu chỉnh Dev ViSpamReviews đúng một lần ở `fp32` (`1.589` dòng)

- Thiết lập suy luận: `float32` thuần (`autocast_enabled = false`, `tf32_disabled = true`), không đọc tập Test (`test_used = false`), khóa ghi một lần đã kiểm chặn lượt chạy thứ hai (`FrozenArtifactError`).
- Cache mô tả Dev (`artifacts/e02/dev-description-cache/`, manifest SHA-256 `665cf8810e38026236eee854a6155a7a19dd94446b8c5ab7687b9da1c9562018`): `985` mô tả duy nhất, `2.070` cửa sổ, `E(x) = 1.589/1.589` (`0` dòng loại, `0` danh mục lạ); đối chiếu `975` mô tả trùng với cache N06 cho **`max_abs_diff = 0,0`**.
- Cả hai mô hình đều đạt mọi điều kiện hợp lệ của [ML_SPEC §8](../../docs/ML_SPEC.md#8-calibration-rq3a): hội tụ (`xatol = 1e-7 <= 1e-6`), `t = log(T)` nằm xa hai biên `[log 0,05; log 20]` (`> 2,70 >> 1e-4`), NLL sau hiệu chỉnh giảm nghiêm ngặt và `argmax` giữ nguyên 100%. Không cần mô hình dự phòng giấy phép vì `B* = vinai/phobert-base` dùng giấy phép MIT (D-116).

| Mô hình (seed 42) | `T` | `applied` | NLL trước → sau | Brier trước → sau | `ECE15_top` trước → sau | `ECE15_q` trước → sau | Dev macro-F1 | `MIXED_EVIDENCE` trước → sau | SHA-256 `logits.npy` (riêng tư) |
|---|---:|---|---|---|---|---|---:|---|---|
| **`M4` (runtime)** | **`1,212031`** | `true` | `0,280986 → 0,270818` (`−0,010168`) | `0,141166 → 0,137506` (`−0,003660`) | `0,041002 → 0,022507` (`−0,018495`) | `0,035934 → 0,024136` (`−0,011798`) | `0,682440` | `6 → 8` (`+2` từ `NO_SPAM_TOP`) | `2ec6da390f52a982413f58c472e766ccb0d1345bc299c6a10d40e3205600b052` |
| `M5` (so sánh RQ1) | `1,342032` | `true` | `0,335243 → 0,306936` (`−0,028307`) | `0,162554 → 0,153672` (`−0,008882`) | `0,059338 → 0,040626` (`−0,018712`) | `0,054988 → 0,038815` (`−0,016173`) | `0,668695` | `4 → 6` (`+2` từ `NO_SPAM_TOP`) | `96b7e0822997b05089e48a6b832059d77792712e9dfee91c6c445e0b10e68605` |

*Lưu ý diễn giải ([ML_SPEC §8](../../docs/ML_SPEC.md#8-calibration-rq3a)):* Các chỉ số sau hiệu chỉnh và bảng 15 bin reliability diagram trong [calibration.json](../metrics/calibration.json) được đánh dấu `in_sample_after_dev_fit = true` vì `T` fit trên chính Dev. Đánh giá hiệu chỉnh không thiên lệch được thực hiện một lần trên tập Test ở E03 sau khi A05 và A06 hoàn tất. Hiệu chỉnh nhiệt độ giữ nguyên `argmax` nhưng không sửa lệch theo từng lớp hay dịch chuyển miền/thời gian.
