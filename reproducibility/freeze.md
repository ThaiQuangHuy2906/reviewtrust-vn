# Hồ sơ đóng băng VietTrust

## G2a — FROZEN (`insight-freeze`, 09/12/2026)

- **Ngày đóng băng:** 09/12/2026 (N20, theo [IMPLEMENTATION_PLAN §6.1](../docs/IMPLEMENTATION_PLAN.md#61-chốt-g2a-insight-freeze--việc-n20) và [ML_SPEC §9](../docs/ML_SPEC.md#9-design-freeze-gate-g2)).
- **Cơ sở xác nhận:** Minh đã bàn giao toàn bộ G2a qua [PR #155](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/155) (`db9b433`, gồm D-113 và ngoại lệ D-114 đã thống nhất); Huy đã rà soát, merge PR #155 và ủy quyền chốt N20 cùng tag `insight-freeze` ngày 09/12/2026.
- **Tag và commit trên `main`:** annotated tag `insight-freeze` (đối tượng tag `8391b836d2e4e4ad3656cb54d1591bcffe6e35a2`) gắn trên commit merge `94645334c0e45e81f5d28de8d49b2cb6ee7c75fb` ([PR #157](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/157)); toàn bộ mã nguồn, cấu hình, quy tắc, từ điển và kiểm thử G2a giữ nguyên byte-by-byte so với nền `133a5d4794248177fa3f9ac070cbf2c99c56d3eb` (PR #155 `db9b433`) theo bảng SHA-256 bên dưới. Các issue G2a (`#113–#120`) đã đóng.
- **Mở khóa sau tag:** [A05](../docs/ROADMAP.md) (gán nhãn độc lập tập test VietTrust-Eval 302 review và VietTrust-Swap 604 cặp). Từ thời điểm gắn tag, không sửa các thành phần đóng băng bên dưới; mọi thay đổi bắt buộc phải ghi vào [decisions.md](decisions.md) và báo cáo trung thực.

### Danh mục thành phần đóng băng G2a (ML_SPEC §9)

| Thành phần | Giá trị / Danh tính đóng băng | Bằng chứng |
|---|---|---|
| A04 (VietTrust-Eval dev) | 84 review (71 gold `NO-SPAM`), 168 mục match, 10 sản phẩm adjudicated (D-95) | [dev_adjudication_20261114.json](agreement/dev_adjudication_20261114.json) |
| ReviewInsight IB, I0, I1 | IB/I0/I1 trên UIT Dev (`0,242120` / `0,601036` / `0,711554`); I1 chọn `C = 2`, `τ = 0,3` (B07, B08, PR #90) | [insight_dev.json](metrics/insight_dev.json) |
| Từ điển `lexicon_v1` | `configs/insight/lexicon_v1.yaml` (SHA-256 cố định, không sửa theo VietTrust-Eval) | `c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee` |
| Quy tắc mệnh đề và bằng chứng | `clauses_v1` (`src/reviewtrust/text/clauses.py`) và bộ chọn bằng chứng theo [D-113](decisions.md#d-113--chọn-mệnh-đề-đầu-khi-điểm-bằng-nhau) (`src/reviewtrust/insight/evidence.py`, N14) | [insight_evidence_dev_d113_20261208.json](metrics/insight_evidence_dev_d113_20261208.json) |
| ReviewInsight I2 (N13) | Backbone `vinai/phobert-base` (revision `01daacda68afe13d83023d16ec647239e344a1e6`, MIT), `lr = 5e-5`, ngưỡng `τ = 0,5`, 11 lượt train trên UIT Train/Dev (`7bbd252`). Pair micro-F1 UIT Dev: seed 42 `0,833702` (`best_epoch = 8`), seed 13 `0,824322` (`7`), seed 2026 `0,831267` (`8`) | [insight_i2_uit_dev_20261208.json](metrics/insight_i2_uit_dev_20261208.json) |
| ReviewInsight runtime (N15) | Chọn **`I2`** (production seed 42, trọng số riêng tư SHA-256 `90e26e5e1bd2a6f2f8194f49398e182f40defec5025be10f7a2742aa7e3d6ebc`). Hơn I1 `+0,114179` pair micro-F1 (`[0,066037; 0,157252]`) trên 71 review gold `NO-SPAM` VietTrust-Eval dev. Benchmark CPU Linux 2 vCPU / 4 GiB theo D-113: p95 `13,60 giây <= 20 giây`, peak RSS 4 encoder `2,73 GiB <= 3,6 GiB` | [insight_runtime_decision_20261208.json](metrics/insight_runtime_decision_20261208.json) · [insight_runtime_cpu_d113_20261208.json](metrics/insight_runtime_cpu_d113_20261208.json) |
| `routing_v1`, `aggregate_v1` (B09, B10) | `m_min = 2`, 5 bucket, 19 fixture `SYSTEM_SPEC §4` (A1–A5, G1–G14) xanh; cảnh báo ngữ cảnh/M1/M4 và dashboard thử nghiệm M1 + I0 đã kiểm qua API/web | `src/reviewtrust/aggregation/`, `src/reviewtrust/product/report.py` |
| MatchGate `relevance_v1` (N19) | `configs/relevance/product_types_v1.yaml` (32 thuật ngữ Train ngoài 30 sản phẩm test) và `configs/relevance/matchgate_v1.yaml` ở chế độ **`display_only`** (loại nhầm 3/54 = `5,56% > 5%`, swap recall 5/13 = `38,46%`). Checker `scripts/audit_matchgate_terms.py` trả mã 0 với hai ngoại lệ [D-114](decisions.md#d-114--ngoại-lệ-hai-thuật-ngữ-matchgate-của-n19) (`ram` ↔ `PERFORMANCE`, `bàn phím` ↔ `FEATURES`) | [matchgate_dev_d113_20261208.json](metrics/matchgate_dev_d113_20261208.json) |
| Chính sách, tham chiếu và độ đo end-to-end (B12) | `P0`, `P_rand` (20 seed), `P1`, `P*`, `P1+R`, `P1+R*`, biến thể gold; tham chiếu `C*` và `C*_rel` cho cả sản phẩm và dịch vụ (gồm gold `SPAM-2` theo ML_SPEC §17.3–§17.4) | `src/reviewtrust/evaluation/endtoend.py` |
| Phạm vi G2a | D-104 giữ đủ I2, MatchGate và VietTrust-Swap | [g2a/README.md](g2a/README.md) |

### Bảng đối chiếu SHA-256 trên cây Git (`insight-freeze`, `9464533` / nền mã `133a5d4`)

| Tệp / Trọng số | SHA-256 |
|---|---|
| `configs/insight/lexicon_v1.yaml` | `c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee` |
| `configs/insight/baselines_v4.yaml` | `81716709a47d2186549b7bd79ddd305aeac4f8bfd7011137ada3f0e30def563e` |
| `configs/insight/i2_screen_v1.yaml` | `9092d849d0a5502b64772dcd4ec45de44f5f73951b1000e1f018d933a15a4e3b` |
| `configs/relevance/product_types_v1.yaml` | `c8923c8bc9556045382296429677873731807f828495b3c35ad3e8a4d40e95b0` |
| `configs/relevance/matchgate_v1.yaml` | `27e59a578f2a523b6fdbea72253d8785cefdbc9c273b92ac86ad8150b919671e` |
| `configs/backbones.yaml` | `f09bffe68cd4c66f7fd27c7e753cc3b0e175050b8573958de2ef81b4364c4a5a` |
| `configs/text/segmenter.yaml` | `72e1746258fb6569d87fd0dbfdb397ea43090ff7d6d56f3b11b3bdddb4d5f2ba` |
| `src/reviewtrust/text/clauses.py` | `8ff6564cffa2cbb19316c1377b911ab4bc76df086782e69358d0b8a5ad5b5dfd` |
| `src/reviewtrust/insight/lexicon.py` | `0f16192cf594fc8e046c91fc045caf8a89201ab3de9c7b53a813945c45ffe271` |
| `src/reviewtrust/insight/i1.py` | `8d1f56732ada92e0cedec8bb4606f71d2fe35c70683ad9287b965344ab1c8fd0` |
| `src/reviewtrust/insight/i2.py` | `7327070b07602eb1f0fdd37058ec7e967694d5bc89bbbfd58a2503f4ed4a35d4` |
| `src/reviewtrust/insight/evidence.py` | `8ead8ded07c4928bc2f2385992c3db75bb426047820a0b1adc03434199dd8247` |
| `src/reviewtrust/aggregation/decision.py` | `9bc3c168be6dd17272959583c60336979259ba2503409b50d17374565bd29000` |
| `src/reviewtrust/aggregation/routing.py` | `07e238c46ed70833682ca761c5a3be44cf92ca8fdb8cb68657bd2daf6fb62345` |
| `src/reviewtrust/aggregation/relevance.py` | `2005cd1c0918b847f0dc7646a6818d5f1c6f9bc95fa11faf0f533429d822e77d` |
| `src/reviewtrust/aggregation/resources.py` | `045dddc33e57dd1798cba428a236470f153d07d44d8293b36a186a7fb916d815` |
| `src/reviewtrust/aggregation/aggregate.py` | `606d71c2f76dda8ffcfde560ad9e998f5b614d50dfb5be4f293f00ffea0000e9` |
| `src/reviewtrust/evaluation/endtoend.py` | `e0dd31c4ee62dccbe917472224ba55603da2c0ad1c330f6cb39b79fc8ada1e25` |
| `reproducibility/agreement/dev_adjudication_20261114.json` | `289740afe0387258de9200f17f9bf687a7ad4237d4a730c9275a89fbd2bcfe62` |
| `reproducibility/metrics/insight_dev.json` | `ec84e706dbfa354b183f9ac12702d45bbd0b8fb6e36c59a6504cea4c3daab498` |
| `reproducibility/metrics/insight_i2_uit_dev_20261208.json` | `63e040b20528f47e038fe017c0f4ee911de4ba55dd8bccbd9c32de3dfbb6c2f9` |
| `reproducibility/metrics/insight_evidence_dev_d113_20261208.json` | `23206bd9bd3550a907bb3f55e2a927fddaf9daac02624b0e5538e2dbbefdb283` |
| `reproducibility/metrics/insight_runtime_decision_20261208.json` | `13856e4859e41b6174f31e3eb8f76ffc1c0825adcaf34f718e667a4f1e74cfd6` |
| `reproducibility/metrics/insight_runtime_cpu_d113_20261208.json` | `20dd58ffc67bae6862dbbeacfb398f371d7e4115c685425b88658d535f9dc4ca` |
| `reproducibility/metrics/matchgate_dev_d113_20261208.json` | `7a9a17224990808927437679b37e3e93e6ea1df9b6fd1611db664fbd632d69a5` |
| Trọng số riêng tư `i2-phobert-2-s42` (runtime seed 42) | `90e26e5e1bd2a6f2f8194f49398e182f40defec5025be10f7a2742aa7e3d6ebc` |
| Trọng số riêng tư `i2-phobert-2-s13` (seed lặp 13) | `5faa34a4be21a7c4c67baf6a5a6e403d5ebdcda532eb8eddc48c29196cb5c0b9` |
| Trọng số riêng tư `i2-phobert-2-s2026` (seed lặp 2026) | `570d026511cee202db2efa6d2a4c85f1386bad4a817900803a1a35f9e0ff0259` |

## G2 — FROZEN (`design-freeze`, 09/12/2026)

- **Ngày đóng băng:** 09/12/2026 (N11, theo [IMPLEMENTATION_PLAN §6.2](../docs/IMPLEMENTATION_PLAN.md#62-chốt-g2-design-freeze--việc-n11) và [ML_SPEC §9](../docs/ML_SPEC.md#9-design-freeze-gate-g2)).
- **Cơ sở xác nhận:** Toàn bộ thí nghiệm ReviewGuard trước chốt (`N01–N09`, `N16–N18`) đã hoàn tất và merge trên `main` (`eed9cf3`, CI xanh); quyết định N10 ghi tại [D-116](decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5) và làm rõ N12 ghi tại [D-117](decisions.md#d-117--chốt-n12-theo-đề-docscourseml-modelpdf-và-hạn-nộp-moodle-12122026-2330). PR đóng băng G2 chỉ cập nhật hồ sơ/tài liệu và thêm đề `docs/course/ml-model.pdf`, giữ nguyên byte-by-byte mọi tệp mã nguồn, cấu hình và bằng chứng đã kiểm trên nền `eed9cf36fd23327ccc02c4ce86e2c340681fdead` (cũng như toàn bộ 25 tệp đóng băng G2a ở trên). Annotated tag `design-freeze` gắn trực tiếp lên commit merge của PR này trên `main`.
- **Mở khóa sau tag:** [A06](../docs/ROADMAP.md) (gán nhãn spam VietTrust-Live + VietTrust-Anchor), [E01](../docs/ROADMAP.md) (huấn luyện lại trên toàn Train), [E02](../docs/ROADMAP.md) (chạy Dev một lần fp32, fit nhiệt độ `T`), và sau khi A05 + A06 hoàn tất là sự kiện Test duy nhất (`E03–E09`).

### Danh mục thành phần đóng băng G2 (ML_SPEC §9)

| Thành phần | Giá trị / Danh tính đóng băng | Bằng chứng |
|---|---|---|
| Quyết định promote M5 (N10) | **Không promote M5** (`M5 − M4`: `+0,0038` trên `cv3_row`, `−0,0093` trên `gcv3_product`, đều `< 0,01`; `SPAM-2` `gcv3_product` giảm `−0,0331 > 0,03`). **ReviewGuard runtime = M4** (`B*`, seed 42) + **ReviewInsight runtime = I2** (N15, seed 42). Ngân sách CPU Linux 2 vCPU / 4 GiB (D-113): `p95 = 13,60 giây <= 20 giây`, peak RSS 4 encoder `2,73 GiB <= 3,6 GiB`. M5 vẫn giữ trong Test registry cho RQ1 | [D-116](decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5) · [rq1_cv.json](metrics/rq1_cv.json) · [insight_runtime_cpu_d113_20261208.json](metrics/insight_runtime_cpu_d113_20261208.json) |
| Mô hình dự phòng giấy phép (DATA_SPEC §11) | **Không cần** (`B* = vinai/phobert-base` có giấy phép MIT) | `configs/backbones.yaml` |
| Tiền xử lý và tách từ (D05, D-38) | `project_light_v2` (`src/reviewtrust/text/normalize.py`, `configs/text/tone_v1.yaml`); `py_vncorenlp==0.1.4` RDRSegmenter (`configs/text/segmenter.yaml`, `src/reviewtrust/text/segment.py`, cache Train 23.181 dòng đã kiểm hash; Dev/Test/Live/robustness tiền tách từ ở E02 với đúng tài nguyên ghim) | [D05](d05/README.md) · [cache_validation.json](week6/cache_validation.json) |
| Bốn fold manifest (D04, `scikit-learn==1.9.1`, `random_state=42`) | `cv5_row`: `4b03b9d0...213`; `cv3_row`: `75ab7e96...430`; `gcv5_product`: `107ca5dd...75e`; `gcv3_product`: `5e29e0e5...d5` (1.637 nhóm sản phẩm theo D-23) | [folds.md](folds.md) |
| Ba backbone đã ghim (`configs/backbones.yaml`, ≤ 256 token, cắt nguyên đơn vị từ) | `B* = vinai/phobert-base` (`01daacda68afe13d83023d16ec647239e344a1e6`, MIT, slow tokenizer, tách từ); `uitnlp/visobert` (`196a62afad9cbe4f52a54aabad828b13f0eec59a`, research-only); `Qualcomm-AI-Research/BamiBERT` (`57bc1340debbe4e348ec549047a763caebe4a977`, BSD-3-Clause-Clear + Qualcomm) | [backbone_screen.json](metrics/backbone_screen.json) |
| Mô hình cổ điển (B02, B03) | `M0` (luôn `NO-SPAM`), `M1` (`C=2,0`), `M1w` (`C=2,0`), `M2` (`C=2,0`), `M2w` (`C=0,5`, tốt nhất cổ điển), `M3` (LightGBM cố định ML_SPEC §4.2), `M1c` (`C=2,0`) | [classical_cv.json](metrics/classical_cv.json) |
| M4 trên `B*` (N03, N04, N05) | Masked mean pooling → `Dropout(0,1) → Linear(768, 4)`, loss **`L0`** (D-103), AdamW (`betas=0,9/0,999`, `eps=1e-8`, `wd=0,01`, không decay bias/LayerNorm), `lr = 2e-5`, effective batch 16, linear decay 10% warmup, grad clip 1,0, **`final_epochs = 2`** (trung vị 9 epoch tốt nhất `cv3_row` `[2,2,2,2,2,2,2,3,3]` từ `n03/summary.json` SHA-256 `00029689...`), 3 seed `{42, 13, 2026}`, production seed **`42`** | [backbone_screen.json](metrics/backbone_screen.json) · [loss_study.json](metrics/loss_study.json) · [m4_group_cv.json](metrics/m4_group_cv.json) |
| Hai backbone không được chọn (E01 thăm dò, seed 42, loss `L0`) | `M4-V` (`uitnlp/visobert`): `lr = 1e-5`, **`final_epochs = 2`** (trung vị `[3, 2, 2]`); `M4-B` (`BamiBERT`): `lr = 5e-6`, **`final_epochs = 4`** (trung vị `[3, 4, 4]`) | [backbone_screen.json](metrics/backbone_screen.json) |
| M5 `ContextTrust` (N06, N07, N08, N16) | Nhánh review khởi tạo từ `B*` pretrained + bộ mã hóa mô tả đóng băng cache sẵn (`L=254, K=4`, công thức chỉ số half-up, `E(x) = 14.284/14.284` không cần `M4_E`) + category embedding 32 chiều + `copy_containment` → fusion `1057 → 256 → 4`; loss **`L0`**, `lr = 2e-5`, **`final_epochs = 2`** (trung vị `[2,2,2,2,2,2,3,3,3]`), 3 seed `{42, 13, 2026}` | [description_cache.json](metrics/description_cache.json) · [rq1_cv.json](metrics/rq1_cv.json) · [context_probe.json](metrics/context_probe.json) |
| R1 mở rộng (N09, D-115) | `vinai/phobert-base` trên `clean_tokenized_comment` (`max_length=100`, `fp32`, balanced CE, 3 seed `{42, 13, 2026}`, `best_epoch = 1`); 3 checkpoint `best.safetensors` lưu riêng tư trong `artifacts/n09/` sẵn sàng cho E03 (chỉ phục vụ nghiên cứu, AGENTS quy tắc 11) | [r1_dev.json](metrics/r1_dev.json) |
| Hiệu chỉnh nhiệt độ (ML_SPEC §8) | Chạy Dev ViSpamReviews (1.589 dòng) đúng **một lần** ở `fp32` cho M4 và M5 seed 42; tối ưu vô hướng `T = exp(t)` trên `t ∈ [log 0,05; log 20]` (`xatol <= 1e-6`), kiểm hội tụ, biên `> 1e-4` và NLL không tăng; không đạt thì `T = 1, applied = false` | `src/reviewtrust/evaluation/calibration.py` |
| Giải thích và ngữ nghĩa API (ML_SPEC §14, SYSTEM_SPEC §3) | Occlusion che nguyên đơn vị từ bằng mask token của `B*`, cùng nhiệt độ `T`, chế độ `display_text`, tối đa 128 từ (tách biệt với mệnh đề bằng chứng ReviewInsight); một phân phối 4 lớp, `spam_probability = 1 − p_NO`, trạng thái tính trên xác suất hiệu chỉnh chưa làm tròn, không điểm tin cậy/sản phẩm, `extra="forbid"`, không log văn bản yêu cầu | `src/reviewtrust/aggregation/decision.py` · [SYSTEM_SPEC §3](../docs/SYSTEM_SPEC.md#3-api) |
| Phép biến đổi độ bền (N18, ML_SPEC §11, D-111) | Cả 4 phép đạt kiểm tay 50/50 mục Train và `frozen`: `no_diacritics`, `teencode` (25 mục trong `teencode_v1.yaml`), `repeated_characters` (chỉ áp cho dòng gold `NO-SPAM`), `spacing_punctuation`; seed `2031` | [robustness_spot_check.json](metrics/robustness_spot_check.json) |
| Kế hoạch thống kê (ML_SPEC §12) | Bootstrap cụm nhóm sản phẩm (`n = 2.000`, `seed = 2026`), p-value hai phía `α = 0,05`, Holm–Bonferroni cho C1–C2 (C3 đã có trên CV, C4 chỉ khoảng tin cậy), khoảng Wilson cho recall từng lớp | `src/reviewtrust/evaluation/bootstrap.py` |
| Registry sự kiện Test duy nhất (ML_SPEC §10.1) | **ReviewGuard:** `M0`, `M1`, `M1w`, `M2`, `M2w`, `M3`, `M1c`, `M4 (3 seed, runtime 42)`, `M4-V (seed 42)`, `M4-B (seed 42)`, `M5 (3 seed)`, `R1 (3 seed N09)`. **ReviewInsight:** `IB`, `I0`, `I1`, `I2 (3 seed, runtime 42)`. **End-to-end:** `P0`, `P_rand (20 seed)`, `P1`, `P*`, `P1+R`, `P1+R*` + biến thể gold (logit OOF M4 từ N17 + nhiệt độ M4 từ E02). Chấm một lần trên 4 tập held-out (ViSpamReviews Test, UIT-ViSD4SA Test, VietTrust-Eval/Swap test, VietTrust-Live + Anchor) | [ML_SPEC §10.1](../docs/ML_SPEC.md#101-registry) · [eval_oof.json](metrics/eval_oof.json) |

### Bảng đối chiếu SHA-256 G2 trên cây Git (`main` tại `eed9cf3`)

| Tệp cấu hình / Mã nguồn / Bằng chứng G2 | SHA-256 |
|---|---|
| `configs/backbones.yaml` | `f09bffe68cd4c66f7fd27c7e753cc3b0e175050b8573958de2ef81b4364c4a5a` |
| `configs/text/segmenter.yaml` | `72e1746258fb6569d87fd0dbfdb397ea43090ff7d6d56f3b11b3bdddb4d5f2ba` |
| `configs/text/tone_v1.yaml` | `a66149f6979b511aa53b5122f8124c5aa2978eb3b2e400c8e0fd50980f4cf03e` |
| `configs/neural_screen_v1.yaml` | `8d644885fc262d5815eaa17f8c25cfc4bdaa67966d9dd8f354ea1e290566f64b` |
| `configs/neural_loss_v1.yaml` | `173210e58f02d57cbd314379ae205e26645fa109249979ba4ac775492dd3e074` |
| `configs/neural_group_v1.yaml` | `4a046760be14fc2d7601376292145bb8034e43781668e1fd9b70e94a33a73e0c` |
| `configs/description_cache_v1.yaml` | `73b1f60bb59e193851e6ba7a36ab36ec43cc12c33ef7ec9c0177a8b3050fea5e` |
| `configs/neural_context_v1.yaml` | `f266b5fedfd83c3f2a2476558f7e22657e46c0f5b3af204a3f45a79a7f67805d` |
| `configs/eval_oof_v1.yaml` | `b7a54c5f72494bc37d06829b2a27f323c728b3dd389cda2dda852732c731102f` |
| `configs/r1_v1.yaml` | `257b9db4ae6a04162a72476cb2b5050342476058f4575f42c867918b3f186306` |
| `configs/context_probe_v1.yaml` | `e04dcf673f73d1e55c22d72ef615f1f3d5556b55c22fd62b94d7a742c458784d` |
| `configs/robustness/robustness_v1.yaml` | `c69aad3ab0bf7c08ebafb480ea7945949d306ab206c42b88dad3d1bf2bf64559` |
| `configs/robustness/teencode_v1.yaml` | `680287f28d909cdd8ac434564e4ec877d0747ad6b05001153414a793aebb069f` |
| `src/reviewtrust/text/normalize.py` | `6783695803a57dae0be21c541e6d5cb419f74b7e066087210513d582fc73c1c7` |
| `src/reviewtrust/text/segment.py` | `f1885af08cbd0040b4a0a5d54f2aa92b558a175eb486a90d0d3443a88ba98325` |
| `src/reviewtrust/text/copy_signal.py` | `46bd1a98633147e66aaec2a4a4206c2c71b8363da0c6699d687f102d80437ed6` |
| `src/reviewtrust/models/backbones.py` | `fcd37669c0acdfd206c707cf47597f3e83dd988f4f7fc75f2cae3cf04f72b326` |
| `src/reviewtrust/models/neural.py` | `ecd5ad23571f7d281241d81cd49c872aaa6bd33b60407d4c61d201ac5ef5480e` |
| `src/reviewtrust/models/classical.py` | `392a6aeb08aaef35ca30400d70979e9feaf704c0cb75a38d07e2fe9742af27e5` |
| `src/reviewtrust/training/neural.py` | `7cacc8f5b0703718837cf58f3493682c7358a57a1c42d389ca083e70b8fa6b62` |
| `src/reviewtrust/training/selection.py` | `19bbf92e64b988a51bdd3b480b9f3f6a5877c17305c88b9ee03a4e4f0aebcaaf` |
| `src/reviewtrust/training/r1.py` | `955574fa38b50691209c0caab7275858a3bbed11b032027bd5fd7e84e31e1ede` |
| `src/reviewtrust/evaluation/metrics.py` | `d5773ba4b55ec2f10aa0bba96f5416393d9c553de1e382886c994be1fe0e8fbb` |
| `src/reviewtrust/evaluation/calibration.py` | `1cc6cbfb870cc0e78ecea4cbea1d5feeda5797ef4058f0c3bcf1fe9dc363124e` |
| `src/reviewtrust/evaluation/bootstrap.py` | `c1f250968fdb5ffaf4b7afb9401ef384e5615aaf0ee59fd115231793c2855804` |
| `src/reviewtrust/evaluation/robustness.py` | `9eed7325f3d6c405b10f220c089f2a8e97d79cfd2b230cdd3eb7604aef61704a` |
| `reproducibility/metrics/classical_cv.json` | `e418b708c4826b797ad38d905e60f17381c9ef00e97bfb93a7759d9f6ae236d7` |
| `reproducibility/metrics/backbone_screen.json` | `4c29fff201aa5872356ea6824ced65b64911ee5b552ad7bf1e477cdc0aba220d` |
| `reproducibility/metrics/loss_study.json` | `6b7462398a50ca85ba5d390c11922830e4d6dbf15fbf406a13675b177e57fcd1` |
| `reproducibility/metrics/m4_group_cv.json` | `358f2fdf9e97c8c80f4fb5386c193e6c4815ce622d5c6f44417ee08955caec91` |
| `reproducibility/metrics/description_cache.json` | `d20708469d59698c15ca6f5b48329b8842a1f2ebce9b3aab5f8c53c2d9f1af74` |
| `reproducibility/metrics/rq1_cv.json` | `efb1df6c664719f70b90d87e13d9f79bd6c90b0868f9f4e36ea95e5bb2e114e7` |
| `reproducibility/metrics/eval_oof.json` | `4d9f4b2b7c95cd28b128fd4ea5eae393e5ee4de85c640847da5db723027d2dd9` |
| `reproducibility/metrics/robustness_spot_check.json` | `045c0cd77dad28231f66b1691170981f646710d358567c1a595fc5a463cb1262` |
| `reproducibility/metrics/r1_dev.json` | `6f95a00e0883618911c4ea8344bc247eaec4a1e67436003694c9c5f06fc9b80c` |
| `reproducibility/metrics/context_probe.json` | `eef6cc08f7b4846f04f50737717905bbc78701b6813161e19c3aa427250f3793` |

## G4 — Sự kiện Test duy nhất (`09/12/2026`)

- **Thời gian thực thi:** `2026-12-09T14:56:29+00:00` → `2026-12-09T15:51:05+00:00` (`21:56:29 → 22:51:05` giờ Việt Nam; một lần duy nhất theo [IMPLEMENTATION_PLAN §6.3](../docs/IMPLEMENTATION_PLAN.md#63-sự-kiện-test) và [D-121](decisions.md#d-121--điều-phối-script-và-notebook-cho-một-sự-kiện-test)).
- **Commit trên `main`:** `70ff9b5f32ab1757b1ea769e232030955064c13f` (`70ff9b5`, `git status` trống trước khi chạy; CI và docs trên `main` xanh).
- **Môi trường thực thi:** lượt classical và finalize chạy trên `.venv` (CPU + Java 17); lượt neural chạy ở `fp32` thuần (tắt autocast và TF32) trên `.venv-gpu` (`torch==2.15.0+cu132`, NVIDIA GeForce RTX 3070 Laptop GPU) qua các cell mã của `notebooks/kaggle_test_event.ipynb` (giữ nguyên tệp notebook sạch output trên đĩa).
- **Biên nhận riêng tư (`artifacts/predictions/test_event/event_receipt.json`):** SHA-256 `60f5d02ee38f6339b297f2a91170387f63121a11653f73c8a2bdf699f6ee3735`.
- **Biên nhận công khai (`reproducibility/metrics/test_event_manifest.json`):** SHA-256 `cf5912b6f6450bea76aa16a1ecd2a597fb4faec886c4c928becd8de3ef21e293`.
- **Toàn vẹn:** toàn bộ `61/61` mục đóng băng G2a/G2 (`59` tệp duy nhất) giữ nguyên byte-for-byte; toàn bộ `72` tệp đầu ra riêng tư (`24` classical, `43` neural, `5` replay) lưu ngoài Git trong `artifacts/predictions/test_event/`; chỉ xuất `6` tệp JSON tổng hợp đã qua bộ lọc chống rò rỉ vào `reproducibility/metrics/`.

### Bảng SHA-256 sáu tệp tổng hợp công khai (`reproducibility/metrics/`)

| Tệp tổng hợp công khai | SHA-256 |
|---|---|
| `reproducibility/metrics/e03_guard_test.json` | `286d4208054eb407c140f39003f7b24d9059b02fd6c87b399387f5f5984de2d4` |
| `reproducibility/metrics/e04_guard_stats.json` | `ec1c7cc342707d207abb3242139e135fdd7e9ca525ba6b1c24a23652c1033ba1` |
| `reproducibility/metrics/e07_insight_test.json` | `b6f6ae16fcf12e28c169d9e6254b2338ffc3d845d4c8c3f6119d89dc3c2f617b` |
| `reproducibility/metrics/e08_endtoend_test.json` | `8d631061bf4c5a8b6cb25d91f6b35b2aa1594701944ad83374ef432f0c895eea` |
| `reproducibility/metrics/e09_matchgate_test.json` | `ff9235516e0df71cc0b6befec90d237bd7d01872f2d47d8efa6badb30c1aed8a` |
| `reproducibility/metrics/test_event_manifest.json` | `cf5912b6f6450bea76aa16a1ecd2a597fb4faec886c4c928becd8de3ef21e293` |

### Bảng SHA-256 bảy mươi hai tệp đầu ra riêng tư (`artifacts/predictions/test_event/`)

| Pha | Tệp riêng tư | SHA-256 |
|---|---|---|
| `classical` | `guard-benchmark.M0.seed42.jsonl` | `a68c967cd59a8c0ff582cbb057f690794c6b1b2fb9d951a367e1260666b7bf30` |
| `classical` | `guard-benchmark.M1.seed42.jsonl` | `9b93e038de951196a5ba34a4fd2e669db5e57f8c112bafd4d6ac93510fc9f018` |
| `classical` | `guard-benchmark.M1c.seed42.jsonl` | `964893f1b964f1090e9afc970d3320d01a2b203423731bc2b0ad22367e83a276` |
| `classical` | `guard-benchmark.M1w.seed42.jsonl` | `90f0f1e05ff351321a90beca0a37102e95368add72f44fe98713efd4b6d083e0` |
| `classical` | `guard-benchmark.M2.seed42.jsonl` | `12ae5f1eb1174537fdfa07e361e6fc8684d48836faf2a2102aaa50900493993b` |
| `classical` | `guard-benchmark.M2w.seed42.jsonl` | `94e05760021b560c90315ecb83fcc08745e79ae9393fd1b19693ffcedfb0b5db` |
| `classical` | `guard-benchmark.M3.seed42.jsonl` | `6e6ee2fb3cbb56e46d409bd1f051c9978b485fb37d2df2ea2a83f2641eedad63` |
| `classical` | `guard-raw-only.M0.seed42.jsonl` | `7a31aa357519a76da63aa514c607bbee6fcb84eecf4a92eeb301e6a38fe9d990` |
| `classical` | `guard-raw-only.M1.seed42.jsonl` | `ba72067b195d015e0c962fd02cbe96c7523362942aa66b6c24295cc75fb97a8a` |
| `classical` | `guard-raw-only.M1c.seed42.jsonl` | `1ccf2bde19e3ab16a8d65efc9944925dc632dd15abfa1bb6de1229001940b6d2` |
| `classical` | `guard-raw-only.M1w.seed42.jsonl` | `b5e03ab2ab983320b782b8ef019a3b4b5e755b755df5da71248f6627cc6eb588` |
| `classical` | `guard-raw-only.M2.seed42.jsonl` | `f28548ca2884ec65c9cb95aa2e3b1d4ec07b53ab9d26c8f63ee5dd0ffe201f4f` |
| `classical` | `guard-raw-only.M2w.seed42.jsonl` | `a895685120f01d8d7e33f046d4266be57d5a526ee6dbacd58b3cb0cecf9db244` |
| `classical` | `guard-raw-only.M3.seed42.jsonl` | `4e69efe79666300216090047f9a8bfff05a3220db1f88462df2862a9874fa1e3` |
| `classical` | `guard-robustness-no_diacritics.M2.seed42.jsonl` | `7c4b89bb9f84ed603c8f3bc625436e7da536ac92f94f3eecd2b1c32ff5073ad0` |
| `classical` | `guard-robustness-repeated_characters.M2.seed42.jsonl` | `fccfa953e725e75a76b1a63b70d8ce0270bb1b2b9bf897c3181b0554e153195e` |
| `classical` | `guard-robustness-spacing_punctuation.M2.seed42.jsonl` | `277402478a15b965f4d5e9dd00872bb082ef90e474cf71b862b69c717df3ff09` |
| `classical` | `guard-robustness-teencode.M2.seed42.jsonl` | `641d197ed5af6930f990efb1e3ca43c8cb2023d4b90f4e02d1ad721f794ffba3` |
| `classical` | `insight_I0_uit.jsonl` | `f9125333845f5368cd8aa5cb6f687698c711f8a02f1528d2316e3b9148d763e6` |
| `classical` | `insight_I0_viettrust_eval.jsonl` | `45409965aee0880a24565801d2e7ba75538f459040b81f64a6742bc65cdb624a` |
| `classical` | `insight_I1_uit.jsonl` | `a7cd238c6aff3eb43c419dee7ea18c09aea6fdfa63a7a84c73b86408709c8412` |
| `classical` | `insight_I1_viettrust_eval.jsonl` | `00a5372a0c2076a7eee31e383ce23affd57d2eb09b964e40ab206ff5255d6f56` |
| `classical` | `insight_IB_uit.jsonl` | `4e85fffd391a264d580d88d159041de483361a6c60cd69a7b72b950503d1fc58` |
| `classical` | `insight_IB_viettrust_eval.jsonl` | `9a4258d514b50fee6fc6290391d775ede7bd929fec1ee612e75af4e89f302fc2` |
| `neural` | `guard-anchor.M4.seed42.jsonl` | `19634f92158b676290244cf1146854e3ac46822936617002bd45623f83f89b80` |
| `neural` | `guard-benchmark.M4-B.seed42.jsonl` | `26a8a3488f52c09e42c1573df838a96ffc6b417098115b0507323cd84429aaa3` |
| `neural` | `guard-benchmark.M4-V.seed42.jsonl` | `6b4b73c95641e4f51ca9011cb31c29c7d4e38bc22efe8ee19f296508712566e9` |
| `neural` | `guard-benchmark.M4.seed13.jsonl` | `01995b64216d1984f15999d2f542a5e620e32423812c5927d323f346da8af939` |
| `neural` | `guard-benchmark.M4.seed2026.jsonl` | `035bd9cd40a04ba5e74d8003241295046e042c804aac2cf3e8f75c99b1e3f8b1` |
| `neural` | `guard-benchmark.M4.seed42.jsonl` | `90a268ce513ad67a95a1a357501769367a73c7600c5754e639ce5d7f29c3c7d2` |
| `neural` | `guard-benchmark.M5.seed13.jsonl` | `ccffb644d5b8770ef7e193445deb77b0935ab3d0248cd9e5919723a67bbf37fb` |
| `neural` | `guard-benchmark.M5.seed2026.jsonl` | `97ff59858e0492213b325d8f8f6ec8e98085cb7763c14876f035203fc075857d` |
| `neural` | `guard-benchmark.M5.seed42.jsonl` | `e91c140687c41b9b062febbb8b7cc0e4d0c30aa15984475c0451382f0dc33d01` |
| `neural` | `guard-benchmark.R1.seed13.jsonl` | `d88f13f6b6c44953dd714d0587c29e53f31f5b05a23b2849fe5ade254c901972` |
| `neural` | `guard-benchmark.R1.seed2026.jsonl` | `8972e3bba15436d088406b0cb71e2a64ba7104674b5d3deacb5cb57ad95afcc2` |
| `neural` | `guard-benchmark.R1.seed42.jsonl` | `c3692e62246b55f2328a12cc7fcfc31c8c289ab057d586a9952e319e3007a097` |
| `neural` | `guard-live.M4.seed42.jsonl` | `ac910f7744035ebc431aa0a1d79e585fd562bd1df7c2e1fe2d075c8d20fbf9bb` |
| `neural` | `guard-raw-only.M4-B.seed42.jsonl` | `0ba7136ce18551d5744a422fe93bff1d83ccf86c8ed916d3722b6fa98ec8eed8` |
| `neural` | `guard-raw-only.M4-V.seed42.jsonl` | `9990a3d10576d854f6399eef60ec995a0bd7184220e852635c031f6662b91433` |
| `neural` | `guard-raw-only.M4.seed13.jsonl` | `877f076c22a6d2eb6a7edb5de0ea7930b305ce5e7bbe98eea212979bec727d22` |
| `neural` | `guard-raw-only.M4.seed2026.jsonl` | `3b0abd25b5a6b7cf0fec017eadc723b8754f5be6d9f3e6c8491d14dd5a55d8d9` |
| `neural` | `guard-raw-only.M4.seed42.jsonl` | `8b56bf0fb4d908ef47de093c82451a2be970171bdef51d6cd75366699e94641b` |
| `neural` | `guard-raw-only.M5.seed13.jsonl` | `c9f58b9cc867c33f7d57043b274c051737b0590cb1706553f64259f32f59424c` |
| `neural` | `guard-raw-only.M5.seed2026.jsonl` | `7aaa499b76e2eb10f77bc886bbc4871bf528df5b3ea74808241524dc35eebfec` |
| `neural` | `guard-raw-only.M5.seed42.jsonl` | `8eba80bcd93e614d98e163678b4c18669d1bac129c607b432e4090650d3bdc90` |
| `neural` | `guard-robustness-no_diacritics.M4-B.seed42.jsonl` | `ffe139ac017ebc26aed6c83a1ac7d5ed473256043a87315d42da277e22f40216` |
| `neural` | `guard-robustness-no_diacritics.M4-V.seed42.jsonl` | `fea117fac44e4e058a25d2599417f1be5d55cf72e8331524f04cc813dbdaab97` |
| `neural` | `guard-robustness-no_diacritics.M4.seed42.jsonl` | `1043bd271f745574205076b20f9aaf494cc00804b7c6dfa9bc1d8c844ce5352b` |
| `neural` | `guard-robustness-no_diacritics.M5.seed42.jsonl` | `23e3595ffbc9daf29550ac53b25be0be82012b31fc5e9097d5cad58b3bd54674` |
| `neural` | `guard-robustness-repeated_characters.M4-B.seed42.jsonl` | `662daf65bbd958bfdbab22740d644bf6522ddc49b2dd5e06f6522569e79dd492` |
| `neural` | `guard-robustness-repeated_characters.M4-V.seed42.jsonl` | `a7bbe48befdb58fdd7702e75f8acb80be0e175fba440796adf473cf8dd9dce4a` |
| `neural` | `guard-robustness-repeated_characters.M4.seed42.jsonl` | `012b18bb7a7e83272a147bef8091a2bec79bad4b9334bae42f2bb0cffeb0557a` |
| `neural` | `guard-robustness-repeated_characters.M5.seed42.jsonl` | `4b360cfa879cf37df4ff2fdebd0c595ba3307b9594e35eba240fbf7254c458be` |
| `neural` | `guard-robustness-spacing_punctuation.M4-B.seed42.jsonl` | `d3815cd7cb46ef10dc416d2befe57fcf774183515ea3c782614e6d526f039aed` |
| `neural` | `guard-robustness-spacing_punctuation.M4-V.seed42.jsonl` | `dcb9a304232ebbdb53b397d5fab47a2c7fcecacf13fac6be4642e8637eb4dcf7` |
| `neural` | `guard-robustness-spacing_punctuation.M4.seed42.jsonl` | `5e23abb36de85c15b88b935b3dac49188b5dcbc5c0c576a69d6b23ba6a4dbdd2` |
| `neural` | `guard-robustness-spacing_punctuation.M5.seed42.jsonl` | `21cc1bfb103b6b782bad96eb794f88f9a32d6a071e24d25a9ac8fa4f8ac1f014` |
| `neural` | `guard-robustness-teencode.M4-B.seed42.jsonl` | `79d7c5af954a29ba8e63b12f8c6ab95b005e823afbede6e246f057552ff16cec` |
| `neural` | `guard-robustness-teencode.M4-V.seed42.jsonl` | `095b2b9dbc3f0e39519d658b687515382398aa8301b8918f8aea56fdbdb743ee` |
| `neural` | `guard-robustness-teencode.M4.seed42.jsonl` | `b3e8eb5cabfb00510c110b8dc6336a05e149c8929a0f9c294cbdf0d67a079118` |
| `neural` | `guard-robustness-teencode.M5.seed42.jsonl` | `c56ddc4fe63c645346764cbf6ab9e367def37cd978d660a2325194fa0fbfd6d3` |
| `neural` | `insight_I2_13_uit.jsonl` | `aae19170349bfb1efd81b98d0b99616ace6e789ec04c193a59338105780ceb3f` |
| `neural` | `insight_I2_13_viettrust_eval.jsonl` | `2edfc8706d586f5c8f89f4eb9f1bf854bd53547f50c409dc733faca37c88bd0f` |
| `neural` | `insight_I2_2026_uit.jsonl` | `ad002db23d7b1227c5f3c48d752e824fce49355e21afaf3d04c5f7605a9ee4ca` |
| `neural` | `insight_I2_2026_viettrust_eval.jsonl` | `a8d4acf6299abdb1a56d162d1499e9cda378e41e78352341b5335c92635c7b21` |
| `neural` | `insight_I2_42_uit.jsonl` | `cba48789e8233d10518b0d393fd9703c607add63a73d2d2488002ebcd439bba9` |
| `neural` | `insight_I2_42_viettrust_eval.jsonl` | `3975a1122b213fbc310173a4c82f97029c2d7fe5f89ad8aa316a7bc5aa85e292` |
| `replay` | `e03_guard_metrics.json` | `00aa18f717361888b1a26230586806558f3128aa7fec453f8b46c997a6a74c58` |
| `replay` | `e07_insight_metrics.json` | `e6e9db573fc2f2ddd083753931393d0a635537d78840f5893c8af588931b3297` |
| `replay` | `e08_policy_metrics.json` | `54ff2068ca630250c29cc46c58a99300dd531f876c72a586f350b9a79b242521` |
| `replay` | `e09_matchgate_metrics.json` | `dc609696ab040edfc4ccf2dea4d338adfa2edcf31e3421a2617d2a0b1fe4673b` |
| `replay` | `e09_matchgate_predictions.jsonl` | `b370e008c5a1a4c97691d149b5dd9b3a2ed8a1270d611dc66e1d63cfcb5a3c71` |
