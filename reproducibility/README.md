# reproducibility/

**D-82, 11/11:** ?? s?a ki?m hash/ghi output c?a facts CLI v? score rule hit I0. [H??ng d?n ki?m t?ch h?p C_none](../docs/M1_CANDIDATE_INTEGRATION_VI.md) ghi bundle experimental ri?ng, b?ng ch?ng v? checklist API/web c?n ch?. D-81 gi? nguy?n snapshot; G1 v? model production ch?a ??i.

This folder contains public, aggregate-only evidence that lets a person with data access reproduce the study. Do not put raw rows, review text, annotations, row IDs, row-level product keys, row-level predictions, logits, secrets or tokens here (DATA_SPEC §12).

**D-81:** [pre-change findings and coverage](reviews/baseline_2026_11_11.md) distinguish verified defects from future roadmap work. The [case/weight guide](../docs/M1_CASE_WEIGHT_EXPERIMENT_VI.md) defines the finite study and separate artifact contract. Preserve all D-78/D-79/D-80 snapshots; new evidence has new paths.

D-81 completed 64 fold fits and 24 exploratory intervals. The
[aggregate JSON](metrics/m1_case_weight_v1.json) and [final review](experiments/m1_case_weight_review.md)
record results, checks, preservation and pending decisions. Private OOF arrays
remain under `artifacts/experiments/m1_case_weight_v1/`; no production bundle was replaced.

**Audit update, 2026-11-11:** [architecture inventory and validation](reviews/architecture_2026_11_11.json) records D-80 coverage, the synthetic export probe and completed scoped cleanup. The [review](../docs/REVIEW_AND_UPGRADE_PLAN_VI.md) and [next-session prompt](../docs/CODEX_NEXT_SESSION_PROMPT_VI.md) distinguish recommendations from completed experiments. Historical JSON snapshots remain unchanged.

**Status, 2026-11-07:** Huy's Week-5 checks and Git delivery evidence are in `week5/`. The work was merged into `main` through PR #85. D-63 removes GitHub administration from active work; its older handoff is a historical record. Week-6 local Train-only results are in `week6/`, `metrics/classical_cv.json` and `runs.json`. Calibration agreement, Kaggle smoke and N02 timing now have evidence in the Week-6 record; D-75 records the budget. Group acceptance, freeze records and release artifacts remain pending. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md) for current evidence.

| File | Content | Created by |
|---|---|---|
| `DATA_FACTS.json` | ViSpamReviews fingerprints and aggregate facts | `scripts/data_facts.py` (present) |
| `INSIGHT_DATA_FACTS.json` | UIT-ViSD4SA fingerprints and facts, UIT-ViSFD overlap, VietTrust-Eval sample design and manifest hash, VietTrust-Swap pairing design, counts and manifest hash | `scripts/insight_data_facts.py` (present) |
| `decisions.md` | Decision log: each deviation from or addition to the specification | Team (present) |
| `folds.md` | SHA-256 of each fold manifest, scikit-learn version (frozen 2026-10-24) | Original script archived. The rebuilt D04 CLI checks temporary reconstructions and never changes this file |
| `week4/` | Minh's local annotation-tool evidence and historical GitHub observations | A02 evidence. The GitHub record contains no pending administration task under D-63 |
| `week5/` | Huy's checklist, local validation, synthetic UI round trip and documentation synchronization audit | D03, D04, start of B01, D-38, D-59–D-61. No model results or corpus annotations |
| `week6/` | Local G0 evidence, eight EDA figures, classical CV, private M1 handoff hashes, Kaggle evidence and A04 import validation | D-72–D-77. Current Git/CI status is in `validation.json`, section `synchronization_delivery`. Group acceptance remains unconfirmed |
| `d05/` | Minh's preprocessing handoff, cache counts/hashes, tokenizer checks and documentation review | D05 local evidence, 2026-11-06. No corpus text, labels or model scores |
| `insight/`, `metrics/insight_dev.json` | Goal 1: IB/I0/I1 Dev results, review counts/hashes, audit and task guide | B07/B08 merged through PR #90 under D-70. Row-level data and predictions stay private |
| `LIVE_FACTS.json`, `LIVE_V2_FACTS.json`, `LIVE_V3_FACTS.json` | VietTrust-Live v1/v2/v3: rule hash, requests, counts, dataset SHA-256 | `scripts/collect_live.py` (present), `scripts/collect_live_v2.py` (archived) |
| `DATA_AUDIT.json`, `CANDIDATE_POOLS.json` | Extended data audit (duplicates, overlap, quality flags) and candidate in-domain pools, counts only | `scripts/data_audit.py`, `scripts/candidate_pools.py` (archived) |
| `diagnostics/` (archived) | Train-only diagnostics (DX1 character-LR, row vs group CV). Decision D-35 keeps the results | `scripts/diagnostic_cv.py` (archived) |
| `SHOPEE_EXTRA_V1_FACTS.json`, `TIKI_EXTRA_V1_FACTS.json`, `TGDD_EXTRA_V1_FACTS.json`, `HOANGHA_EXTRA_V1_FACTS.json` | VietTrust-Extra v1 unlabeled pools (D-40 to D-45): rule hash, runs, requests, stops, counts, overlap audit | `scripts/shopee_extra.py`, `scripts/extra_pool.py` (archived) |
| `agreement/<pass>.json`, `agreement.md` | Statistics for each pass, written by `scripts/agreement.py`, and the human summary for the report: Calibration-round F1 and VietTrust-Eval annotator agreement: Cohen's κ for each aspect and for each pair, polarity-set exact match, κ of the product-match label (natural and swap), with supports (DATA_SPEC §14.3) | ROADMAP A03–A05 |
| `runs.json` | Run index: run ID, model, manifest, fold, seed, config hash, commit, metrics | Training scripts |
| `metrics/` | Aggregate metrics for each model and evaluation (JSON) | Evaluation scripts |
| `metrics/m1_lowercase_v1.json`, `experiments/m1_lowercase_review.md` | D-78: paired Train OOF aggregates, authored case probes and verification. No corpus examples or row-level predictions | `scripts/run_m1_lowercase.py`; [report and CMD commands](../docs/M1_LOWERCASE_EXPERIMENT_VI.md) |
| `metrics/m1_lowercase_bootstrap_v1.json` | Exploratory B-minus-A percentile intervals from existing OOF, paired by product group. No model refit | `scripts/analyze_m1_lowercase.py`; D-78 |
| `metrics/m1_case_position_v1.json`, `experiments/m1_case_position_review.md`, `experiments/m1_case_position_validation.json` | D-79: A/B/C Train OOF aggregates, mixed-case stress, C-minus-B cluster intervals and local verification. Private arrays stay ignored | `scripts/run_m1_case_position.py`; [shareable report](../docs/reports/M1_CASE_REPORT_VI.md) |
| `freeze.md` | Design-freeze record (ML_SPEC §9) and its commit/tag | ROADMAP N11 |
| `release.md` | Deployed image digest, bundle ID, load-test results | ROADMAP R05 |

Archived: the file is in the Git tag `archive/pre-rollback-e13f25d` (cleanup of 2026-10-26 in `decisions.md`). It is not in the active tree.

The repository `.gitignore` ignores `*.csv`. Thus, keep tables here as Markdown or JSON.

## Course Data report

`data_report/train_statistics.json` contains aggregate-only Train statistics. [Report sources and checks](../docs/reports/data_report/README.md) explain reproduction and artifact scope. `data_report/review_20261114.json` records the publication review; earlier validation snapshots remain historical. The already-computed `week7/context_audit.json` is included as the frozen source for the report's token/coverage table. No new D07, calibration or Test run is implied.
