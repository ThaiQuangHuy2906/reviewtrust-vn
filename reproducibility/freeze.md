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
