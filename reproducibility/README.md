# reproducibility/

This folder contains public, aggregate-only evidence that lets a person with data access reproduce the study. Do not put raw rows, review text, annotations, row IDs, row-level product keys, row-level predictions, logits, secrets or tokens here (DATA_SPEC §12).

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
| `freeze.md` | Design-freeze record (ML_SPEC §9) and its commit/tag | ROADMAP N11 |
| `release.md` | Deployed image digest, bundle ID, load-test results | ROADMAP R05 |

Archived: the file is in the Git tag `archive/pre-rollback-e13f25d` (cleanup of 2026-10-26 in `decisions.md`). It is not in the active tree.

The repository `.gitignore` ignores `*.csv`. Thus, keep tables here as Markdown or JSON.
