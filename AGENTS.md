# AGENTS.md - VietTrust 4.2.0 implementation contract

The repository is `reviewtrust-vn`, the Python package is `reviewtrust`, and the product name is **VietTrust** (PROJECT_SPEC §0).

## Mission

Build and maintain the project that `docs/` describes: a product-review report (`ReviewGuard -> routing -> ReviewInsight -> MatchGate -> aggregation`), with ReviewGuard as the core ML study. Scientific validity is more important than benchmark score, and benchmark score is more important than UI polish. If a rule blocks you, stop and record the conflict in `reproducibility/decisions.md`. Do not work around the rule.

## Entry points and progressive context

Read only what the current task requires; do not scan historical records unless your task touches them:

1. **Current state & active priorities:** read the local external Project State (via the configured project-state helper), [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md), and [docs/submission_checklist.md](docs/submission_checklist.md).
2. **Binding specifications (read when changing contracts, ML logic, data, or APIs):** `docs/PROJECT_SPEC.md` -> `docs/DATA_SPEC.md` -> `docs/ML_SPEC.md` -> `docs/SYSTEM_SPEC.md`. When documents conflict, precedence is:
   - `DATA_SPEC`: data facts
   - `ML_SPEC`: ML protocol
   - `SYSTEM_SPEC`: runtime behavior
   - `PROJECT_SPEC §6`: user-facing semantics of states, routing, and claims.
3. **Domain guides (read just in time):**
   - Web App, `M4 + I2` bundle build, Docker, Azure: [docs/WEB_DEPLOYMENT_VI.md](docs/WEB_DEPLOYMENT_VI.md)
   - Web Presentation & defense deliverables: [presentation/README.md](presentation/README.md)
   - CUDA/Kaggle training & preprocessing: [docs/LOCAL_GPU_VI.md](docs/LOCAL_GPU_VI.md), [docs/PREPROCESSING_VI.md](docs/PREPROCESSING_VI.md)
   - Annotation guidelines & tooling: [docs/annotation/HUONG_DAN_GAN_NHAN.md](docs/annotation/HUONG_DAN_GAN_NHAN.md), [docs/annotation/CONG_CU_GAN_NHAN.md](docs/annotation/CONG_CU_GAN_NHAN.md)
   - Step-by-step runbooks (does not override specs): [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md)
   - Evidence index & freeze hashes: [reproducibility/README.md](reproducibility/README.md), [reproducibility/freeze.md](reproducibility/freeze.md).

## Protected zones (do not alter without explicit authorization)

- **67 tracked SHA-256 entries in `reproducibility/freeze.md`** (G2a `insight-freeze`, G2 `design-freeze`, G4 public exports) and **72 private G4 files** in `artifacts/predictions/test_event/`.
- **Frozen facts, agreement records, and published deliverables:** `reproducibility/*FACTS*.json`, `reproducibility/folds.md`, `reproducibility/metrics/*.json`, `reproducibility/agreement/*`, `docs/course/*`, `docs/proposal/*`, `docs/reports/data_report/*`, `docs/reports/model_report/02-model-report.pdf`.
- **External/local protected files:** `viettrust-week6-huy.ipynb` (SHA-256 recorded in `decisions.md`), `VietTrust_A04.xlsx` (private annotation source), `models/bundles/release-2-final-20261211/`, `output/independent-review/*.zip`, `UniSearch-SimCSE-Presentation-Ready-V5.zip`, `ASD-STE100_ISSUE9.pdf`.

## Data rules

1. Get ViSpamReviews from the author repository at the pinned commit. Get UIT-ViSD4SA from its repository. Before you use the data, verify each SHA-256 in DATA_SPEC §2 and §13.1. If a value differs, stop.
2. The ReviewGuard benchmark population is the rows of `full_meta_data/preprocessed/*.csv` (14,284 / 1,589 / 3,963). Inputs come from raw columns `comment`, `description`, and `category`.
3. Do not train a project model on the authors' `clean_*` columns. Only R1 uses `clean_tokenized_comment`.
4. Read CSVs with `keep_default_na=False`. Do not drop, relabel, or deduplicate official rows of the two corpora. Keep UIT-ViSD4SA split assignments.
5. `platform`, `product_name`, `rating`, `num_sold`, and `num_review` are not ReviewGuard inputs. Use them only in registered ablations.
6. Do not use UIT-ViSFD for training or evaluation (DATA_SPEC §13.3).
7. `scripts/insight_data_facts.py` draws VietTrust-Eval only from ViSpamReviews Train (manifest hashes in DATA_SPEC §14.2 and §14.6). Do not build a MatchGate resource or lexicon edit from VietTrust-Eval test. Do not edit the I0 lexicon from VietTrust-Eval dev or test.
8. Never put these items in commits, logs, saved notebook outputs, or images:
   - Raw rows
   - Annotations
   - Predictions
   - Row-level product keys.

8a. Collect VietTrust-Live only after recording the terms check (DATA_SPEC §15.2). Drop personal data on ingestion. Do not train or tune on VietTrust-Live. VietTrust-Anchor team labels measure only annotator shift and never replace corpus labels.

## Protocol rules

9. Develop ReviewGuard with the frozen fold manifests on Train (`cv5_row`, `cv3_row`, `gcv5_product`, `gcv3_product`). Group manifests use product groups: products sharing a description form one group (D-23). Fit each learned object inside the fitting partition.
10. Use ViSpamReviews Dev only after `design-freeze`, once per calibrated model (`M4` and `M5`, seed 42, ML_SPEC §8). The single coordinated G4 Test event is sealed (`ef3649e`, 2026-12-09). Never re-run Test or tune on Test labels.
11. R1 (Extension tier) is the sole exception to rule 10 because it reproduces the authors' Dev early stopping. Do not use R1 for design decisions.
12. Primary ReviewGuard metric: `f1_score(labels=[0,1,2,3], average="macro", zero_division=0)`. Primary ReviewInsight metric: pair micro-F1 on the 30 `ASPECT#POLARITY` labels (ML_SPEC §16.5).
13. Follow ML_SPEC §7 and §16 for selection, promotion, seeds (production seed 42), `final_epochs`, and budget cuts. Do not cherry-pick seeds or use ensembles. M5, its product-group CV, and its shuffled control are Minimum tier.
14. Every context claim requires `cv3_row`, `gcv3_product`, and shuffled-description control evidence.
15. End-to-end guard predictions for VietTrust-Eval are product-group out-of-fold predictions (ML_SPEC §17.2).
16. Report what happened, including failures and cut experiments. Never fill a missing number with a plausible one.

## Model rules

17. Use the pinned backbones (ML_SPEC §6.0) with `<= 256` tokens and whole-word-unit truncation: `vinai/phobert-base` (MIT, slow tokenizer, pinned RDRSegmenter), `uitnlp/visobert`, and `Qualcomm-AI-Research/BamiBERT`. Selected runtime models are `M4` (PhoBERT-base, seed 42, `T = 1.212031`, D-116) and `I2` (PhoBERT-base, seed 42, N15).
18. The description encoder of M5 is frozen with cached window embeddings (`L=254, K=4`, half-up index formula).
19. Each review has one four-class distribution (`spam_probability = 1 - p_NO`). Compute `NO_SPAM_TOP`, `SPAM_TOP`, and `MIXED_EVIDENCE` on unrounded calibrated probabilities. Do not add a second binary model.
20. If the description is missing or unusable, use M4 with the SYSTEM_SPEC §3.3 warning. An M5 failure is an error, not a silent fallback.
21. Routing (`routing_v1`), MatchGate (`relevance_v1`, `display_only`), and aggregation (`aggregate_v1`, `m_min = 2`) are deterministic code matching PROJECT_SPEC §6.2–§6.3 and SYSTEM_SPEC §4 fixtures. MatchGate does not change spam labels; `p_NO` is never a product-match probability. No numeric trust/product/star score and no generated free-text summary; claims use fixed templates.
22. Word explanations (whole-word mask occlusion, same temperature, `display_text`) and ReviewInsight evidence clauses are distinct outputs. Never present word explanations as causal or interchange the two.

## Engineering rules

23. Put reusable logic in `src/reviewtrust/` with type hints, docstrings, and tests. Notebooks only call this logic.
24. Configs are versioned YAML files kept with each run (ML_SPEC §15). `configs/insight/lexicon_v1.yaml` and `configs/relevance/product_types_v1.yaml` keep their frozen hashes.
25. API models use `extra="forbid"` and obey SYSTEM_SPEC §3 limits and error codes.
26. Never log request text. CSV exports prefix formula-like strings. Web UI uses strict CSP (`default-src 'self'`, zero inline styles, zero `innerHTML`, zero `localStorage`, zero external CDNs) and renders user text via `textContent`. Shared JS/Python simulation math lives in `web/js/sim-math.mjs`.
27. Save neural weights with `safetensors` and classical arrays as `.npy` loaded with `allow_pickle=False`. Verify bundle hashes before `/readyz` returns 200.
28. Public-facing UI copy, presentation slides, and public READMEs avoid Em Dash (U+2014) and decorative Middle Dot (U+00B7); hyphen and En Dash are permitted. Follow [CONTRIBUTING.md](CONTRIBUTING.md#2-nhánh-và-commit) for branches and commits (branch protection/required checks remain optional per D-63).

## Before finishing any task

- Review affected canonical Markdown files (`README.md`, `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/submission_checklist.md`, relevant guides, and `presentation/README.md`) for consistency with verified work. Link to canonical sources rather than duplicating schedules or procedures.
- Distinguish local checks, user confirmations, CI, merged work, and group gates. Preserve dated decisions, frozen hashes, and historical records unchanged.
- Apply `docs/writing/STE_POLICY_VI.md` to new or revised prose. Record documentation changes in `CHANGELOG.md`; record contract or workflow changes in `reproducibility/decisions.md`.
- Run verification relevant to changed files:
  - Python & docs: `ruff check .`, `mypy src`, `pytest -q -m "not data and not java and not slow and not network"`, `python -I scripts/validate_docs.py .`
  - Web frontend (when `web/` or serving changes): `node --test tests/web/*.test.mjs`
  - Presentation (when `presentation/` changes): `npm run typecheck` and `npm test` inside `presentation/`
  - Integrity check: verify 67/67 SHA-256 entries in `reproducibility/freeze.md` when touching configs, `src/`, or `reproducibility/`.
- Identify unknown results, versions, hashes, or latencies as pending or not verified. Never invent plausible values.

## Gates

G0 data verified -> G1 baselines + web slice -> G2a rule and ReviewInsight freeze (`insight-freeze`) -> G2 design freeze (`design-freeze`) -> G3 calibration -> G4 Test event (sealed) -> G5 release (in progress). Do not start a stage before its gate passes (PROJECT_SPEC §10).
