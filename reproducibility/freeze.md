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

## G2 — NOT READY (chờ N10 và N11)

Toàn bộ thí nghiệm ReviewGuard trước chốt (`N01–N09`, `N16–N18`) đã hoàn tất và merge trên `main` (`133a5d4`). Mục G2 (`design-freeze`) sẽ được điền đầy đủ theo [ML_SPEC §9](../docs/ML_SPEC.md#9-design-freeze-gate-g2) và [IMPLEMENTATION_PLAN §6.2](../docs/IMPLEMENTATION_PLAN.md#62-chốt-g2-design-freeze--việc-n11) sau khi ghi quyết định N10 vào [decisions.md](decisions.md).
