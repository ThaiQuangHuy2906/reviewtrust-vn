# AGENTS.md — VietTrust 4.2.0 implementation contract

The repository is `reviewtrust-vn`, the Python package is `reviewtrust`, and the product name is **VietTrust** (PROJECT_SPEC §0).

## Mission

Build the project that `docs/` describes: a product-review report (ReviewGuard → routing → ReviewInsight → MatchGate → aggregation), with ReviewGuard as the core ML study. Scientific validity is more important than benchmark score, and benchmark score is more important than UI polish. If a rule blocks you, stop and record the conflict in `reproducibility/decisions.md`. Do not work around the rule.

## Read first

Read these files in this sequence: `docs/PROJECT_SPEC.md` → `docs/DATA_SPEC.md` → `docs/ML_SPEC.md` → `docs/SYSTEM_SPEC.md`. `docs/IMPLEMENTATION_PLAN.md` (Vietnamese) contains the step-by-step tasks, the agreed module interfaces and the freeze/Test/release runbooks. It does not override the specs. If two documents conflict, these documents control:

- DATA_SPEC: data facts
- ML_SPEC: the ML protocol
- SYSTEM_SPEC: runtime behavior
- PROJECT_SPEC §6: the user-facing semantics of states, routing and claims.

## Data rules

1. Get ViSpamReviews from the author repository at the pinned commit. Get UIT-ViSD4SA from its repository. Before you use the data, do a check of each SHA-256 in DATA_SPEC §2 and §13.1. If a value is different, stop.
2. The ReviewGuard benchmark population is the rows of `full_meta_data/preprocessed/*.csv` (14,284 / 1,589 / 3,963). The inputs come from the raw columns `comment`, `description` and `category`.
3. Do not train a project model on the `clean_*` columns of the authors. Only R1 uses `clean_tokenized_comment`.
4. Read CSVs with `keep_default_na=False`. Do not drop, relabel or deduplicate official rows of the two corpora. Keep the split assignment of UIT-ViSD4SA.
5. `platform`, `product_name`, `rating`, `num_sold` and `num_review` are not ReviewGuard inputs. You can use them only in registered ablations.
6. Do not use UIT-ViSFD for training or evaluation (DATA_SPEC §13.3).
7. `scripts/insight_data_facts.py` draws VietTrust-Eval only from ViSpamReviews Train (manifest hashes in DATA_SPEC §14.2 and, for the VietTrust-Swap pairing, §14.6). Annotators must not see spam labels or predictions. Until annotation ends, no labeled-example display (EDA, error analysis) shows VietTrust-Eval rows. Until VietTrust-Live labeling ends, no such display shows VietTrust-Anchor rows (DATA_SPEC §16). The team annotates the VietTrust-Eval test subset and the test swap pairs after G2a (`insight-freeze`) and scores them one time. Do not build a MatchGate resource or a lexicon edit from VietTrust-Eval test. Do not edit the I0 lexicon from VietTrust-Eval dev or from VietTrust-Eval test.
8. Do not put these items in commits, logs, saved notebook outputs or images:
   - Raw rows
   - Annotations
   - Predictions
   - Row-level product keys.

8a. Collect VietTrust-Live only after the team records the terms check of DATA_SPEC §15.2. Drop personal data on ingestion. Do not train or tune on VietTrust-Live. VietTrust-Anchor team labels measure only annotator shift. They do not replace a corpus label. Do not use them for training or tuning.

## Protocol rules

9. Develop ReviewGuard with the frozen fold manifests on Train (`cv5_row`, `cv3_row`, `gcv5_product`, `gcv3_product`). The group manifests use product groups: products that share a description are one group (D-23). Fit each learned object inside the fitting partition.
10. Use ViSpamReviews Dev only after the design freeze. Use it one time for each calibrated model (M4 and M5, seed 42, ML_SPEC §8), for raw metrics and temperature fitting. Use the Test sets (ViSpamReviews, UIT-ViSD4SA, VietTrust-Eval test, VietTrust-Live) in one coordinated event on the frozen registry. Test labels must not influence a choice.
11. R1 (Extension tier) is the only exception to rule 10, because it reproduces the Dev early stopping of the authors. Do not use R1 to make design decisions.
12. The primary ReviewGuard metric is `f1_score(labels=[0,1,2,3], average="macro", zero_division=0)`. The primary ReviewInsight metric is pair micro-F1 on the 30 `ASPECT#POLARITY` labels (ML_SPEC §16.5).
13. For selection (with the backbone screen), promotion, seeds (production seed 42), `final_epochs` and budget cuts, obey ML_SPEC §7 and §16 accurately. Do not pick the best seed. Do not use ensembles. M5, its product-group CV and its shuffled control are Minimum tier. Do not cut them.
14. For each context claim, `cv3_row` evidence, `gcv3_product` evidence and the shuffled-description control are necessary.
15. End-to-end guard predictions for VietTrust-Eval are product-group out-of-fold predictions (ML_SPEC §17.2). Do not use predictions of a model trained on the same product.
16. Report what happened. Also report failures and cut experiments. Do not fill a missing number with a plausible one.

## Model rules

17. Use these backbones (ML_SPEC §6.0) at pinned revisions, with ≤ 256 tokens and whole-word-unit truncation:
    - `vinai/phobert-base` (MIT, slow tokenizer, input segmented with the pinned RDRSegmenter)
    - `uitnlp/visobert` (raw normalized text)
    - `Qualcomm-AI-Research/BamiBERT` (raw normalized text).

    M4 and M5 use the backbone `B*` that the screen of ML_SPEC §7.3 selects. I2 uses its own Dev-selected backbone (§16.3). Record the backbone in each run.
18. The description encoder of M5 is frozen, and its window embeddings are cached. The window policy is `L=254, K=4` with the half-up index formula.
19. Each review has one four-class distribution. Calculate `spam_probability = 1 − p_NO`. Compute the states `NO_SPAM_TOP`, `SPAM_TOP` and `MIXED_EVIDENCE` on unrounded calibrated probabilities. Do not add a second binary model.
20. If the description is missing or unusable, use M4 and give the warning of SYSTEM_SPEC §3.3. An M5 failure is an error, not a silent fallback.
21. Routing (`routing_v1`), MatchGate (`relevance_v1` with `configs/relevance/product_types_v1.yaml`) and aggregation (`aggregate_v1`, `m_min = 2`) are deterministic code. This code implements PROJECT_SPEC §6.2–§6.3 and passes the fixtures in SYSTEM_SPEC §4. A MatchGate status does not change a spam label. Do not show `p_NO` as a product-match probability. The project has no numeric trust, product or star score. The project has no generated free-text summary. Claims use fixed templates.
22. Word explanations (whole-word mask occlusion, same temperature, `display_text` view) and evidence clauses (ReviewInsight) are different outputs. Do not identify word explanations as causal. Do not show one output as the other.

## Engineering rules

23. Put reusable logic in `src/reviewtrust/`, with type hints, docstrings and tests. Notebooks only call this logic.
24. Configs are versioned YAML files. Keep each config with each run (ML_SPEC §15). The I0 lexicon is `configs/insight/lexicon_v1.yaml` with its hash.
25. API models use `extra="forbid"`. Use the limits and errors of SYSTEM_SPEC §3 (for the product report, §3.8).
26. Do not write request text to logs. The CSV export adds a prefix to formula-like strings. Show user text with `textContent`.
27. Save weights with `safetensors`. Save classical arrays as `.npy`, and load them with `allow_pickle=False`. The app loads only the bundle that is baked into the image. Before `/readyz` returns 200, the app makes sure that the bundle hashes are correct.
28. CI runs `ruff`, `mypy src`, `pytest` and the documentation checks on each push and each pull request. Configuring or verifying GitHub branch protection and required status checks is optional (D-63). It is not a task, week or milestone completion criterion. Follow the collaboration workflow in [CONTRIBUTING](CONTRIBUTING.md#2-nhánh-và-commit).

## Before finishing any task

- Before you close a task or move to another task, week or milestone, review all tracked Markdown files for consistency with the completed work. Update the affected documents before the handoff.
- Keep `docs/PROJECT_STATUS.md`, `docs/ROADMAP.md`, `docs/IMPLEMENTATION_PLAN.md`, relevant specifications, operating guides and `README.md` consistent. Use links to the controlling document instead of repeating a full procedure or schedule.
- Record what is complete, its evidence, unresolved items, their owners and the next permitted step. Distinguish local checks, user confirmations, CI, merged work and group gates. Do not mark another person's work or a future-week task complete without evidence.
- Remove obsolete instructions from current procedures. Preserve dated decisions, published proposals and validation snapshots as historical records. Keep scientific rules, frozen hashes, labels and task ownership unless an authorized decision changes them.
- Apply `docs/writing/STE_POLICY_VI.md` to new or revised text. Record documentation changes in `CHANGELOG.md`; record contract or workflow changes in `reproducibility/decisions.md`.
- Run `ruff check .`, `mypy src` and `pytest`. If the documentation changed, also run `python -I scripts/validate_docs.py .`.
- Inspect the final diff and report documentation checks and unresolved inconsistencies. Complete this documentation review before you start the next task or week. A passing validator does not replace the content review.
- Identify unknown results, versions, hashes or latencies as pending. Do not fill them with plausible values.
- Before you change behavior, record each deviation from `docs/` in `reproducibility/decisions.md`.

## Gates

G0 data verified → G1 baselines + web slice → G2a rule and ReviewInsight freeze (`insight-freeze`) → G2 design freeze (`design-freeze`) → G3 calibration → G4 Test event → G5 release. Do not start a stage before its gate passes (PROJECT_SPEC §10).
