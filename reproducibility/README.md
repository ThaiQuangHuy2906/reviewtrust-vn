# reproducibility/

This folder contains public aggregate evidence for reproducibility.
Keep raw rows, review text, annotations, row IDs, product keys, predictions,
logits and secrets in private ignored directories (DATA_SPEC §12).

[PROJECT_STATUS](../docs/PROJECT_STATUS.md) records current completion, delivery and gates.
Dated snapshots keep the state observed at their original checks.
New checks use new evidence paths; they do not replace frozen reports.

| File | Content | Created by |
|---|---|---|
| `DATA_FACTS.json` | ViSpamReviews fingerprints and aggregate facts | `scripts/data_facts.py` (present) |
| `data_report/` | Train aggregates and local Data-report validation; no corpus rows. `presentation_20261115.json` records the current layout and wording checks. `kappa_revision_20261115.json` preserves the preceding report revision; `kappa_verification_20261115.json` checks formula values against the reporting rule. `editorial_20261115.json` preserves the earlier joint-review clarification. `layout_20261114.json` preserves the preceding layout checks. `publication_20261114.json` and `adjudication_20261114.json` preserve the preceding publication and dev-adjudication checks; earlier English and Vietnamese validation remains historical | `scripts/data_report_stats.py`; [report sources and checks](../docs/reports/data_report/README.md). Historical facts stay unchanged |
| `INSIGHT_DATA_FACTS.json` | UIT-ViSD4SA fingerprints and facts, UIT-ViSFD overlap, VietTrust-Eval sample design and manifest hash, VietTrust-Swap pairing design, counts and manifest hash | `scripts/insight_data_facts.py` (present) |
| `decisions.md` | Decision log: each deviation from or addition to the specification | Team (present) |
| `folds.md` | SHA-256 of each fold manifest, scikit-learn version (frozen 2026-10-24) | Original script archived. The rebuilt D04 CLI checks temporary reconstructions and never changes this file |
| `week4/` | Minh's local annotation-tool evidence and historical GitHub observations | A02 evidence. The GitHub record contains no pending administration task under D-63 |
| `week5/` | Huy's checklist, local validation, synthetic UI round trip and documentation synchronization audit | D03, D04, start of B01, D-38, D-59–D-61. No model results or corpus annotations |
| `week6/` | Local G0 evidence, eight EDA figures, classical CV, private M1 handoff hashes, Kaggle evidence and A04 import validation | D-72–D-77. Current Git/CI status is in `validation.json`, section `synchronization_delivery`. Group acceptance was unconfirmed in that snapshot; G0 and G1 were accepted on 2026-11-21 under D-103 |
| `week7/` | D07 aggregates, the historical pending N03 readiness (2026-11-13), the dated N03 readiness used on 2026-11-21 (`readiness_n03_20261121.json`, D-101) and D-84 package/validation; D-85 synthetic GPU checks; D-86 `local_timing.json` and `local_timing_validation.json` for five N02 corpus jobs and the local N03 estimate | [Week-7 guide](../docs/WEEK7_HUY_VI.md), [local GPU guide](../docs/LOCAL_GPU_VI.md). N03 results are in `metrics/backbone_screen.json` |
| `reviews/week7_2026_11_13.md` | Pre-change D-84 findings and review scope | Local review, 2026-11-13 |
| `reviews/main_integration_20261114.json` | Authorized main integration, local checks and verified temporary-file cleanup | Publication evidence; scientific gates remain unchanged |
| `metrics/m1_case_weight_v1.json`, `experiments/m1_case_weight_review.md` | D-81: 64 fold fits, 24 exploratory intervals and preservation checks | Completed Train-only study |
| `experiments/d82_validation.json` | D-82 fixes and separate C_none bundle | [Integration guide](../docs/M1_CANDIDATE_INTEGRATION_VI.md) |
| `d05/` | Minh's preprocessing handoff, cache counts/hashes, tokenizer checks and documentation review | D05 local evidence, 2026-11-06. No corpus text, labels or model scores |
| `insight/`, `metrics/insight_dev.json` | Goal 1: IB/I0/I1 Dev results, review counts/hashes, audit and task guide | B07/B08 merged through PR #90 under D-70. Row-level data and predictions stay private |
| `LIVE_FACTS.json`, `LIVE_V2_FACTS.json`, `LIVE_V3_FACTS.json` | VietTrust-Live v1/v2/v3: rule hash, requests, counts, dataset SHA-256 | `scripts/collect_live.py` (present), `scripts/collect_live_v2.py` (archived) |
| `DATA_AUDIT.json`, `CANDIDATE_POOLS.json` | Extended data audit (duplicates, overlap, quality flags) and candidate in-domain pools, counts only | `scripts/data_audit.py`, `scripts/candidate_pools.py` (archived) |
| `diagnostics/` (archived) | Train-only diagnostics (DX1 character-LR, row vs group CV). Decision D-35 keeps the results | `scripts/diagnostic_cv.py` (archived) |
| `SHOPEE_EXTRA_V1_FACTS.json`, `TIKI_EXTRA_V1_FACTS.json`, `TGDD_EXTRA_V1_FACTS.json`, `HOANGHA_EXTRA_V1_FACTS.json` | VietTrust-Extra v1 unlabeled pools (D-40 to D-45): rule hash, runs, requests, stops, counts, overlap audit | `scripts/shopee_extra.py`, `scripts/extra_pool.py` (archived) |
| `agreement/<pass>.json`, `agreement.md` | Statistics for each pass, written by `scripts/agreement.py`, and the human summary for the report: Calibration-round F1 and VietTrust-Eval annotator agreement: Cohen's κ for each aspect and for each pair, polarity-set exact match, κ of the product-match label (natural and swap), with supports (DATA_SPEC §14.3) | ROADMAP A03–A05 |
| `runs.json` | Run index: run ID, model, manifest, fold, seed, config hash, commit, metrics | Training scripts |
| `metrics/` | Aggregate metrics for each model and evaluation (JSON) | Evaluation scripts |
| `metrics/loss_study.json` | D-103: N04 pooled `cv3_row` OOF aggregates of L1/L2 against the N03 L0 baseline and the `choose_loss` decision. No predictions or logits | `scripts/run_loss_study.py`; private outputs stay in `artifacts/week8/n04/` |
| `metrics/backbone_screen.json` | D-101: N03 pooled `cv3_row` OOF aggregates for 39 fits, `B*`, learning rate, `SD_L0` and run identity. No predictions or logits | `scripts/run_backbone_screen.py`; private outputs stay in `artifacts/week7/n03/` |
| `metrics/m1_lowercase_v1.json`, `experiments/m1_lowercase_review.md` | D-78: paired Train OOF aggregates, authored case probes and verification. No corpus examples or row-level predictions | `scripts/run_m1_lowercase.py`; [report and CMD commands](../docs/M1_LOWERCASE_EXPERIMENT_VI.md) |
| `metrics/m1_lowercase_bootstrap_v1.json` | Exploratory B-minus-A percentile intervals from existing OOF, paired by product group. No model refit | `scripts/analyze_m1_lowercase.py`; D-78 |
| `metrics/m1_case_position_v1.json`, `experiments/m1_case_position_review.md`, `experiments/m1_case_position_validation.json` | D-79: A/B/C Train OOF aggregates, mixed-case stress, C-minus-B cluster intervals and local verification. Private arrays stay ignored | `scripts/run_m1_case_position.py`; [shareable report](../docs/reports/M1_CASE_REPORT_VI.md) |
| `metrics/m4_group_cv.json` | N05: M4 pooled `gcv3_product` OOF aggregates across 3 seeds against `cv3_row`, plus kept seed-42 fold checkpoint hashes. No predictions or logits | `scripts/run_m4_group_cv.py`; private outputs stay in `artifacts/n05/` |
| `metrics/description_cache.json` | N06: frozen `B*` Train description-window cache counts, token coverage and manifest hash (`E(x) = 14,284/14,284`). No raw text or embeddings | `scripts/run_description_cache.py`; private arrays stay in `artifacts/n06/` |
| `metrics/rq1_cv.json` | D-108: N07/N08 M5 learning-rate screen, `cv3_row`/`gcv3_product` 3-seed OOF aggregates, shuffled-description control, paired product-cluster bootstrap and N10 promotion inputs. No predictions or logits | `scripts/run_context_cv.py`; private outputs stay in `artifacts/n07/` |
| `metrics/eval_oof.json` | N17: counts and hashes for seed-42 `gcv3_product` uncalibrated OOF logits of M4 and M5 on VietTrust-Eval (386 rows) and VietTrust-Anchor (167 rows). No logits or labels | `scripts/run_eval_oof.py`; private logits stay in `artifacts/n17/` |
| `metrics/robustness_spot_check.json` | D-111: N18 Train spot-check summary (200 pairs, 50 per transform) and frozen `robustness_v1.yaml` / `teencode_v1.yaml` hashes. No raw reviews | `scripts/robustness_spot_check.py`; private sheets stay in `artifacts/n18/` |
| `metrics/r1_dev.json` | D-115: N09 aggregate Train/Dev metrics, epoch learning curves and kept checkpoint hashes for R1 (3 seeds under the registered Dev exception). No raw rows, predictions or Test use | `scripts/run_r1.py`; private outputs stay in `artifacts/n09/` |
| `metrics/context_probe.json` | D-115: N16 M5 context-sensitivity probe on `gcv3_product` seed 42 and three M5 control ablations (`category_only`, `description_only`, `no_copy_signal`) on `cv3_row` seed 42 with bootstrap intervals. No raw rows, predictions or Dev/Test use | `scripts/run_context_probe.py`; private outputs stay in `artifacts/n16/` |
| [`g2a/`](g2a/README.md), `metrics/insight_i2_uit_dev_20261208.json`, `metrics/insight_evidence_dev_d113_20261208.json`, `metrics/insight_runtime_decision_20261208.json`, `metrics/insight_runtime_cpu_d113_20261208.json`, `metrics/matchgate_dev_d113_20261208.json` | G2a product-report checks, I2 UIT Dev screen (11 fits on RTX 4060), D-113 evidence hit, runtime decision (I2), CPU benchmark and MatchGate Dev decision (`display_only`, D-114; merged to `main` at `db9b433`) | G2a work (B09, B10, B12, N13, N14, N15, N19) |
| [`freeze.md`](freeze.md) | Frozen G2a record with 25 verified SHA-256 hashes for annotated tag `insight-freeze` (`8391b836` on `main` `9464533`, PR #157). G2 design freeze pending N10 and N11 | ROADMAP N20; ROADMAP N11 records the later design freeze |
| [`release.md`](release.md), `b11/` | B05 manual local acceptance, passing B11 Linux container checks and public Azure deployment under D-93 and passing real-model HTTP checks. Final G5 release measurements remain pending | ROADMAP B05/B11; R05 later |

Archived: the file is in the Git tag `archive/pre-rollback-e13f25d` (cleanup of 2026-10-26 in `decisions.md`). It is not in the active tree.

The repository `.gitignore` ignores `*.csv`. Thus, keep tables here as Markdown or JSON.
