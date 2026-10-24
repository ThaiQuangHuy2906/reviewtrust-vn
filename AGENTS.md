# AGENTS.md — VietTrust 4.2.0 implementation contract

Repository `reviewtrust-vn`, Python package `reviewtrust`, product name **VietTrust** (PROJECT_SPEC §0).

## Mission

Build the project described in `docs/`: a product-review report (ReviewGuard → routing → ReviewInsight → MatchGate → aggregation) with ReviewGuard as the core ML study. Scientific validity outranks benchmark score, which outranks UI polish. When a rule blocks you, stop and record the conflict in `reproducibility/decisions.md`; do not work around it.

## Read first

`docs/PROJECT_SPEC.md` → `docs/DATA_SPEC.md` → `docs/ML_SPEC.md` → `docs/SYSTEM_SPEC.md`. Step-by-step tasks, the agreed module interfaces and the freeze/Test/release runbooks are in `docs/IMPLEMENTATION_PLAN.md` (Vietnamese); it never overrides the specs. On conflict: DATA_SPEC controls data facts, ML_SPEC the ML protocol, SYSTEM_SPEC runtime behaviour, PROJECT_SPEC §6 the user-facing semantics of states, routing and claims.

## Data rules

1. Acquire ViSpamReviews from the author repository at the pinned commit and UIT-ViSD4SA from its repository; check every SHA-256 in DATA_SPEC §2 and §13.1 before use. Mismatch → stop.
2. ReviewGuard benchmark population = rows of `full_meta_data/preprocessed/*.csv` (14,284 / 1,589 / 3,963). Inputs come from the raw columns `comment`, `description`, `category`.
3. Never train a project model on the authors' `clean_*` columns; only R1 uses `clean_tokenized_comment`.
4. Read CSVs with `keep_default_na=False`. Never drop, relabel or deduplicate official rows of either corpus; keep UIT-ViSD4SA's split assignment.
5. `platform`, `product_name`, `rating`, `num_sold`, `num_review` are not ReviewGuard inputs (ablations only, if registered).
6. Never use UIT-ViSFD for training or evaluation (DATA_SPEC §13.3).
7. VietTrust-Eval is drawn only from ViSpamReviews Train by `scripts/insight_data_facts.py` (manifest hashes in DATA_SPEC §14.2 and, for the VietTrust-Swap pairing, §14.6). Annotators never see spam labels or predictions. Until annotation ends, no labelled-example display (EDA, error analysis) shows VietTrust-Eval rows, and until VietTrust-Live labelling ends none shows VietTrust-Anchor rows (DATA_SPEC §16). The VietTrust-Eval test subset and the test swap pairs are annotated after G2a (`insight-freeze`) and scored once. No MatchGate resource or lexicon edit is built from VietTrust-Eval test, and the I0 lexicon is never edited from VietTrust-Eval at all.
8. Never commit, log, print in notebooks' saved outputs, or bake into images any raw row, annotation, prediction or product key per row.
8a. VietTrust-Live is collected only after the terms check of DATA_SPEC §15.2 is recorded; drop personal data on ingestion; never train or tune on it. VietTrust-Anchor team labels measure annotator shift only: they never replace a corpus label and never train or tune anything.

## Protocol rules

9. ReviewGuard development happens with the frozen fold manifests on Train (`cv5_row`, `cv3_row`, `gcv5_product`, `gcv3_product`); group manifests use product groups (products sharing a description are one group, D-23). Every learned object is fit inside the fitting partition.
10. ViSpamReviews Dev: after the design freeze only, once per calibrated model (M4 and M5, seed 42; ML_SPEC §8), for raw metrics and temperature fitting. Test sets (ViSpamReviews, UIT-ViSD4SA, VietTrust-Eval test, VietTrust-Live): one coordinated event over the frozen registry. Test labels never influence any choice.
11. R1 (Extension tier) is the only exception to rule 10 (it reproduces the authors' Dev early stopping) and never informs design.
12. Primary ReviewGuard metric: `f1_score(labels=[0,1,2,3], average="macro", zero_division=0)`. Primary ReviewInsight metric: pair micro-F1 over the 30 `ASPECT#POLARITY` labels (ML_SPEC §16.5).
13. Selection (including the backbone screen), promotion, seeds (production seed 42), `final_epochs` and budget cuts follow ML_SPEC §7 and §16 exactly. No best-seed picking, no ensembles. M5, its product-group CV and its shuffled control are Minimum tier and never cut.
14. Every context claim needs both `cv3_row` and `gcv3_product` evidence plus the shuffled-description control.
15. End-to-end guard predictions for VietTrust-Eval are product-group out-of-fold predictions (ML_SPEC §17.2), never predictions of a model trained on the same product.
16. Report what happened, including failures and cut experiments. Never fill a missing number with a plausible one.

## Model rules

17. Backbones (ML_SPEC §6.0) at pinned revisions, ≤ 256 tokens, whole-word-unit truncation: `vinai/phobert-base` (MIT; slow tokenizer, input segmented with the pinned RDRSegmenter), `uitnlp/visobert` and `Qualcomm-AI-Research/BamiBERT` (raw normalized text). M4 and M5 use the backbone `B*` chosen by the screen of ML_SPEC §7.3; I2 uses its own Dev-selected backbone (§16.3). Record the backbone in every run.
18. M5's description encoder is frozen and its window embeddings cached; window policy `L=254, K=4`, half-up index formula.
19. One four-class distribution per review; `spam_probability = 1 − p_NO`; states `NO_SPAM_TOP`, `SPAM_TOP`, `MIXED_EVIDENCE` computed on unrounded calibrated probabilities. No second binary model.
20. Missing/unusable description → M4 with the warning in SYSTEM_SPEC §3.3. An M5 failure is an error, never a silent fallback.
21. Routing (`routing_v1`), MatchGate (`relevance_v1` with `configs/relevance/product_types_v1.yaml`) and aggregation (`aggregate_v1`, `m_min = 2`) are deterministic code that implements PROJECT_SPEC §6.2–§6.3 and passes the fixtures in SYSTEM_SPEC §4. A MatchGate status never changes a spam label, and `p_NO` is never presented as a product-match probability. No numeric trust, product or star score anywhere. No generated free-text summary; claims use fixed templates.
22. Word explanations (whole-word mask occlusion, same temperature, `display_text` view, never called causal) and evidence clauses (ReviewInsight) are separate outputs; never present one as the other.

## Engineering rules

23. Reusable logic lives in `src/reviewtrust/` with type hints, docstrings and tests; notebooks only call it.
24. Configs are YAML, versioned, and stored with each run (ML_SPEC §15); the I0 lexicon is `configs/insight/lexicon_v1.yaml` with its hash.
25. API models use `extra="forbid"`; limits and errors as in SYSTEM_SPEC §3 (product report: §3.8).
26. No request text in logs; CSV export prefixes formula-like strings; user text rendered with `textContent`.
27. Weights saved with `safetensors` (classical arrays as `.npy` loaded with `allow_pickle=False`); the app loads only the bundle baked into the image and verifies its hashes before `/readyz` returns 200.
28. CI runs `ruff`, `mypy src`, `pytest` (and the documentation checks) on every push and pull request.

## Before finishing any task

- Run `ruff check .`, `mypy src`, `pytest` and, if documentation changed, `python -I scripts/validate_docs.py .`.
- Leave unknown results, versions, hashes or latencies marked as pending; never fill them with plausible values.
- Record any deviation from `docs/` in `reproducibility/decisions.md` before changing behaviour.

## Gates

G0 data verified → G1 baselines + web slice → G2a rule and ReviewInsight freeze (`insight-freeze`) → G2 design freeze (`design-freeze`) → G3 calibration → G4 Test event → G5 release. Do not start a stage before its gate passes (PROJECT_SPEC §10).
