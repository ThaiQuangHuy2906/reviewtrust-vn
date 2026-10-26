# reproducibility/

This folder contains public, aggregate-only evidence that lets a person with data access reproduce the study. Do not put raw rows, review text, annotations, row IDs, row-level product keys, row-level predictions, logits, secrets or tokens here (DATA_SPEC §12).

| File | Content | Created by |
|---|---|---|
| `DATA_FACTS.json` | ViSpamReviews fingerprints and aggregate facts | `scripts/data_facts.py` (present) |
| `INSIGHT_DATA_FACTS.json` | UIT-ViSD4SA fingerprints and facts, UIT-ViSFD overlap, VietTrust-Eval sample design and manifest hash, VietTrust-Swap pairing design, counts and manifest hash | `scripts/insight_data_facts.py` (present) |
| `decisions.md` | Decision log: each deviation from or addition to the specification | Team (present) |
| `folds.md` | SHA-256 of each fold manifest, scikit-learn version (frozen 2026-10-24) | `scripts/make_folds.py` (archived; the hashes stay frozen) |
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
