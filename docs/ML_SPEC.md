# VietTrust — Machine Learning Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Evidence status:** protocol only; no VietTrust model has been trained.

This file controls the ML protocol: ReviewGuard (§1–§15), ReviewInsight (§16) and the routing, MatchGate, aggregation and end-to-end evaluation (§17). Data facts come from [DATA_SPEC](DATA_SPEC.md); serving behaviour from [SYSTEM_SPEC](SYSTEM_SPEC.md); user-facing semantics of routing and claims from [PROJECT_SPEC §6](PROJECT_SPEC.md#6-decision-semantics-shown-to-users).

Sections 1–15 concern ReviewGuard unless they say otherwise.

## 1. Metrics

### 1.1 Primary metric

```python
from sklearn.metrics import f1_score
macro_f1 = f1_score(y_true, y_pred, labels=[0, 1, 2, 3], average="macro", zero_division=0)
```

This is the unweighted mean of the four per-class F1 scores (`metric_version = macro_f1_v1`). Accuracy never selects a model.

### 1.2 Always reported

For every model and evaluation: per-class precision, recall, F1 and support; confusion matrix (counts and row-normalized); macro precision/recall; accuracy; weighted F1. For probabilistic models additionally: multiclass NLL, multiclass Brier, `ECE15_top`; and for the derived `q = 1 − p_NO`: binary log loss, Brier, `ECE15_q`, average precision (`average_precision_score`, positive = any spam) and ROC-AUC. LinearSVC (M2) has no probabilities, so these do not apply to it; never softmax its margins and call them probabilities.

Collapsed binary hard-label metrics, if shown, use `q > 0.5` and are labelled "collapsed from the four-class model"; they are not a reproduction of the papers' separately trained Task-1 models.

### 1.3 Comparability with the literature (verified)

The authors' notebooks (`meta-data/BERT/pt-vispam-transformers.ipynb`, `meta-data/BERT/pt-vispam-transformers-description.ipynb`) compute `f1_score(..., average="macro")`. Their printed per-class F1 values average exactly to the published numbers (review-only: (0.9237 + 0.5586 + 0.5207 + 0.8596)/4 = 0.7156; with description: (0.9265 + 0.6000 + 0.5521 + 0.8610)/4 = 0.7349). The equation printed in the v2 paper (harmonic mean of macro-P and macro-R) is **not** what was computed; it would give 0.7163 and 0.7364.

Consequently the published 71.56 / 73.49 are standard macro-F1 on the same 3,963 Test rows as `P_bench`, and are directly comparable in metric and population. They still differ in protocol (§12.2): single seed, Dev-based early stopping and checkpoint selection, class-weighted CE, 100-token inputs, authors' stopword-removed text.

## 2. Partitions used by the ML protocol

All ReviewGuard modelling uses `P_bench` (DATA_SPEC §5.1). ReviewInsight partitions are in §16.2.

| Partition | Rows | Allowed use |
|---|---:|---|
| Train | 14,284 | All development: CV, HPO, loss study, ablations, EDA, early stopping (inner splits) |
| Dev | 1,589 | After the design freeze only: one pass per calibrated model (§8) to store raw metrics and fit its temperature |
| Test | 3,963 | One coordinated evaluation of the frozen registry (§10) |

Exception: R1 reproduces the authors' protocol, which uses Dev for early stopping. R1 is research-only, registered before the freeze and never informs project design.

## 3. Model ladder

ReviewGuard models (the ReviewInsight ladder I0–I2 is in §16.3):

| ID | Model | Input | Probabilities | Role | Why this model | Tier |
|---|---|---|---|---|---|---|
| M0 | Majority class (`NO-SPAM`) | — | constant | Floor | Shows what accuracy means under 73% `NO-SPAM` | Minimum |
| M1 | TF-IDF word(1–2) + char_wb(3–5) → Logistic Regression | Review | Yes | Classical, interpretable | Strong text baseline; coefficients explain which n-grams signal each class | Minimum |
| M2 | Same TF-IDF → LinearSVC | Review | No | Classical, strong | Usually the strongest linear classifier on sparse n-grams | Minimum |
| M1w, M2w | M1, M2 with `class_weight="balanced"` | Review | M1w only | Fair classical comparison | Gives the classical side the same imbalance treatment the neural side gets | Minimum |
| M3 | 12 handcrafted features → LightGBM | Review | Yes | Non-linear features | Tests whether shallow style cues (emoji, repeats, length) alone separate spam | Minimum |
| M1c | M1 features + copy containment + category one-hot | Review + context | Yes | Cheap context control for RQ1 | Tells whether a simple, interpretable context signal already explains a context gain | Minimum |
| M4-P | PhoBERT-base (word-segmented input), masked mean pooling, MLP head | Review | Yes | Backbone candidate | The standard Vietnamese encoder and the authors' backbone, so results stay comparable with the published 71.56 | Minimum |
| M4-V | ViSoBERT (raw text), same head | Review | Yes | Backbone candidate | Pre-trained on Vietnamese social-media text, whose teencode, emoji and missing diacritics match marketplace reviews; best published four-class macro-F1 on ViSpamReviews (§12.2) | Minimum |
| M4-B | BamiBERT (raw text, 2026), same head | Review | Yes | Backbone candidate | Newest Vietnamese BERT; close to ViSoBERT on ViSpamReviews and best on aspect sentiment in its paper (§12.2) | Minimum |
| M4 | The selected backbone `B*` (§7.3, step 2), review only | Review | Yes | Neural baseline; runtime fallback when no description | The strongest review-only model under the project protocol | Minimum |
| M5 | ContextTrust (§6) on `B*` | Review + description + category | Yes | Proposed context model; the project's main ML contribution (RQ1) | Lets each review attend to the relevant part of the product description | Minimum |
| R1 | Authors' PhoBERT recipe on `clean_tokenized_comment` | Review | Yes | Reproduction only | Checks the published 71.56 across seeds | Extension |

LightGBM is not replaced silently; a replacement is a new model ID.

**Not in the ladder, and why.** PhoBERT-large and XLM-R-large: two to five times the parameters of the base candidates for at most +0.7 macro-F1 over PhoBERT-base on ViSpamReviews in the ViSoBERT paper, below ViSoBERT, and too slow for 2-vCPU serving (SYSTEM_SPEC §7). Generative LLMs: the task is four-class classification with 14k labelled rows, where fine-tuned encoders are the strong, cheap and servable choice; an LLM would also send user reviews to a third party. Ensembles: see §7.3, step 6.

## 4. Classical models

### 4.1 M1 / M2

- Word branch: segmented `project_light_v1` text, `TfidfVectorizer(ngram_range=(1,2), min_df=2, sublinear_tf=True, lowercase=False, token_pattern=r"(?u)\b\w+\b")`.
- Character branch: unsegmented normalized text, `TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5), min_df=2, sublinear_tf=True, lowercase=False)`.
- Horizontal concatenation, then L2 row normalization. Both vectorizers are fit inside each training fold.
- M1: `LogisticRegression(C ∈ {0.5, 1, 2}, solver="lbfgs", max_iter=2000)`; M2: `LinearSVC(C ∈ {0.5, 1, 2}, max_iter=5000)`. Canonical models use `class_weight=None`; the `class_weight="balanced"` variants `M1w` and `M2w` take part in classical selection (§7.3), so comparison C1 does not mix architecture with imbalance handling.

### 4.2 M3 features

Computed before segmentation unless stated: character count, segmented-word count, unique-word ratio, emoji count, `!` count, `?` count, uppercase ratio over letters, longest repeated-character run, share of characters in repeated runs, digit ratio, URL indicator, phone-number-like indicator. Recipe: `LGBMClassifier(objective="multiclass", n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=20, reg_lambda=1.0, random_state=42)`, no early stopping on scoring folds. Empty inputs are rejected before feature computation.

### 4.3 M1c context control

M1's sparse features plus: `copy_containment` (share of the review's lowercase, whitespace-collapsed character 5-grams present in the description; 0 when the review has fewer than 5 characters) and a one-hot of `product_category` (vocabulary fit in-fold, unknown → all zeros). It tests whether a cheap, interpretable context signal already explains a context gain.

### 4.4 R1 reproduction recipe (from the authors' notebook)

`vinai/phobert-base` → `pooler_output` → `Dropout(0.3)` → `Linear(768, 4)`; input `clean_tokenized_comment`; `max_length=100`, padding to max length, truncation; batch 16, shuffled; `AdamW(lr=2e-5)` (the notebook uses the default weight decay); linear schedule without warmup over 20 epochs; `CrossEntropyLoss` with `class_weight="balanced"` weights from Train; early stopping with patience 3 on Dev loss and the best-Dev-loss checkpoint; seeds {13, 42, 2026} (the authors used 42 only). Pin the transformers version used; the notebook ran 4.27.3.

## 5. Cross-validation protocol

### 5.1 Frozen fold manifests (Train only)

| Manifest | Splitter | Used by |
|---|---|---|
| `cv5_row` | `StratifiedKFold(5, shuffle=True, random_state=42)` | Classical screening |
| `cv3_row` | `StratifiedKFold(3, shuffle=True, random_state=42)` | Neural screening and finalists; best classical model and M1c re-run here for paired comparisons |
| `gcv5_product` | `StratifiedGroupKFold(5, shuffle=True, random_state=42)`, groups = product groups | Classical group evaluation |
| `gcv3_product` | `StratifiedGroupKFold(3, shuffle=True, random_state=42)`, groups = product groups | Neural group evaluation; best classical model and M1c re-run here for paired comparisons |

**Product groups** (D-23): connected components of product keys that share a normalized description (NFC, whitespace-collapsed), computed on Train; ✔ 1,637 groups for 1,684 products (DATA_SPEC §6). A description-reading model therefore never meets the same description in its fitting and scoring folds.

✔ Verified feasibility on `P_bench` Train with scikit-learn 1.9.1 (class supports per scoring fold, order NO/S1/S2/S3): `gcv3` ≈ [3502, 70, 368, 821] each; `gcv5` ≈ [2101, 42, 221, 493] each; no product group appears in two folds. Exact supports are stored in `DATA_FACTS.json`. Regenerate the manifests with the pinned scikit-learn version and store their SHA-256; a different version may assign groups differently.

Manifests are created once, before any model comparison, and shared by all competing models.

### 5.2 What the two regimes measure

- **Row CV** mimics the official split (products shared between fit and score folds).
- **Product-group CV** scores only products never seen in fitting. It is the evidence for unseen-product generalization and for separating context benefit from product memorization.

Every neural finalist and every context claim is reported under both.

### 5.3 Fold-local fitting

Fit inside the current fitting partition only: TF-IDF vocabularies and IDF, category vocabularies, scalers, class weights, logit-adjustment priors, any threshold or calibrator. Pretrained tokenizers and the frozen description encoder are not refit, but their revisions are pinned.

### 5.4 Inner early-stopping split (neural)

Inside each fitting partition, hold out 10% for early stopping: for row manifests `train_test_split(test_size=0.1, stratify=label, random_state=1000 + fold_id)`; for group manifests a product-disjoint split (`StratifiedGroupKFold(10, shuffle=True, random_state=1000 + fold_id)`, first fold). M4, M5 and their controls use identical inner splits so comparisons stay paired. The scoring fold never influences training or stopping.

### 5.5 Honest interpretation

Hyperparameters are chosen by looking at the same outer folds, so CV scores are **development estimates with selection bias**, not nested-CV estimates. Folds and seeds are correlated, not independent samples. The Test event is the held-out assessment.

## 6. Neural architectures

### 6.0 Backbones

| Backbone | Hugging Face ID (pinned revision) | Input | Tokenizer | Size | Licence and use |
|---|---|---|---|---|---|
| PhoBERT-base | `vinai/phobert-base` | Text segmented by RDRSegmenter | BPE, slow (`use_fast=False`) | 135M parameters | MIT |
| ViSoBERT | `uitnlp/visobert` | Normalized raw text (no tone normalization, no segmentation) | SentencePiece trained on social-media text (needs `sentencepiece`) | ≈ 97M parameters | No licence on the model card; the paper says research use. Research use is fine; public serving needs the confirmation of DATA_SPEC §11 |
| BamiBERT | `Qualcomm-AI-Research/BamiBERT` | Normalized raw text (no tone normalization, no segmentation) | Its own tokenizer (20,481-token vocabulary); pin a `transformers` version the model card supports | ≈ 0.1B parameters | BSD-3-Clause-Clear plus the Qualcomm responsible-AI licence; research and educational use |

All three have hidden size 768 and are used with at most 256 tokens. **Word unit:** for PhoBERT a segmented word, for ViSoBERT and BamiBERT a whitespace-delimited token of the normalized text. The length policy (§6.1), the description windows (§6.2) and word occlusion (§14) operate on word units. `B*` denotes the backbone selected in §7.3, step 2; M4, M5 and (separately selected) I2 name their backbone in every run record.

### 6.1 M4 — review-only encoder

`raw review → project_light_v1 → tone normalization → [RDRSegmenter, PhoBERT only] → backbone tokenizer → ≤ 256 tokens → backbone (pinned revision) → masked mean pooling over non-special tokens → Linear(768,256) → LayerNorm → GELU → Dropout(0.2) → Linear(256,4)`.

**Length policy.** Content capacity `L = 256 − 2`. If the review is longer, keep the longest prefix of whole word units whose joint tokenization fits; a single word longer than `L` is truncated and flagged `PATHOLOGICAL_WORD_TRUNCATED`. Record the truncation rate (expected ≈ 0%, DATA_SPEC §8). If more than 1% of Train reviews are truncated, run a registered head+tail ablation before the freeze.

### 6.2 Description windows (M5)

1. Preprocess the description with the same pipeline as the review; its word units `w_1…w_M` (§6.0) are the units.
2. Greedily pack consecutive whole words into windows, re-tokenizing the candidate window without special tokens, closing it before a word that would exceed `L`.
3. Let `J` be the number of windows and `K = 4` the maximum used. If `J ≤ K` use all; otherwise use indices `q_t = floor(t·(J−1)/(K−1) + 0.5)`, `t = 0…K−1` (zero-based, half-up). For a `K = 1` ablation use index 0.
4. Record `windows_total = J`, `windows_used = min(J,K)` and `token_coverage = encoded content tokens / total content tokens`. Never claim full coverage when `J > K`. Because tokenizers differ, report the Train distribution of `token_coverage` for each backbone at G1 (no labels needed) and state the coverage of `B*` as a limitation of the RQ1 answer.

Example: `J = 6, K = 3` selects `[0, 3, 5]`.

### 6.3 M5 — ContextTrust

| Component | Definition |
|---|---|
| Review branch | Same architecture as M4's encoder, initialized from pretrained `B*` (never from a trained M4, which would leak scoring-fold information) and fine-tuned with M5 → masked mean `h_r ∈ R^768` → `r = Dropout(GELU(LN(W_r h_r + b_r))) ∈ R^256` |
| Description branch | **Frozen** pretrained `B*` (same revision) encodes each selected window → masked mean `h_{d,j} ∈ R^768`, cached per (description hash, preprocess version, encoder revision, window policy). Trainable projection `d_j = Dropout(GELU(LN(W_d h_{d,j} + b_d))) ∈ R^256` |
| Review-conditioned attention | `a_j = softmax_j(r·d_j / √256)`, `d = Σ_j a_j d_j` |
| Category | Embedding table of size `|V_fold| + 1`, dimension 32; index 0 = missing/unseen, fixed zero vector excluded from updates |
| Copy signal | `s = copy_containment ∈ [0,1]` (§4.3) |
| Fusion | `z = [r; d; |r − d|; r ⊙ d; c; s] ∈ R^1057` → `Linear(1057,256) → LN → GELU → Dropout(0.3) → Linear(256,4)` |

Why a frozen, cached description encoder: there are only 1,669 distinct descriptions, so encoding them once makes M5 cost about the same as M4 instead of up to 5×, keeps serving latency low, and gives the model less capacity to memorize individual products. A fine-tuned, weight-tied description encoder is an optional ablation (`M5-ft`) only if budget remains.

Attention weights are diagnostics, not explanations.

### 6.4 Missing context

Missing description, or one that yields no content token after preprocessing → route to M4 with a warning. Missing or unseen category → index 0. Never fabricate context.

If context eligibility `E(x)` (DATA_SPEC §10) holds for fewer than 100% of Train rows, add `M4_E`: the M4 recipe trained only on eligible rows with the same folds and inner splits, as the matched review-only control for M5 (+9 fits per CV regime). With 100% eligibility, M4 itself is the matched control.

## 7. Training, selection and budget

### 7.1 Recipe (M4, M5 and their controls)

The recipe has these parts:

- AdamW (betas 0.9/0.999, eps 1e-8, weight decay 0.01, no decay on bias/LayerNorm)
- Learning rate grid `{1e-5, 2e-5, 3e-5}`, searched separately for every backbone candidate and for M5 (M5's fusion head is new, so reusing M4's rate could bias RQ1 against context)
- If the best rate is at an edge of the grid, also run the next rate beyond it (5e-5 above 3e-5, 5e-6 below 1e-5) for that model (edge rule, +3 fits each)
- Effective batch 16 (gradient accumulation allowed, recorded)
- Max 10 epochs
- Linear decay with 10% warmup over optimizer steps
- Gradient clipping 1.0
- Mixed precision on CUDA for all paired runs
- Early stopping on unweighted NLL of unadjusted logits on the inner split, patience 2, restore best
- Dynamic padding
- Dataloader seeds fixed.

Screening seed: 42. Finalist seeds: {13, 42, 2026}.

### 7.2 Imbalance study (RQ2b)

All other settings fixed at the selected learning rate:

| ID | Loss | Definition | Tier |
|---|---|---|---|
| L0 | CE | Plain cross-entropy | Minimum |
| L1 | CE + balanced weights | `w_k = N / (4·n_k)` from the fitting partition — the authors' recipe (`class_weight="balanced"`) | Target |
| L2 | Logit adjustment | Train with `z_k + τ·log π_k` inside CE, τ = 1, `π_k` from the fitting partition; predict with unadjusted `z_k` | Target |
| L3 | Focal | `−(1−p_y)^γ log p_y`, γ = 2, α = 1 | Extension |
| L4 | CE + bounded sqrt weights | `w_k ∝ n_k^{-1/2}`, scaled to mean 1 over classes, clipped to [0.5, 5] | Extension |

PyTorch's weighted `CrossEntropyLoss(reduction="mean")` divides by the sum of sample weights, so only relative weights matter. Weighting, focal loss and logit adjustment can distort probabilities; calibration is evaluated afterwards, not assumed.

### 7.3 Selection rules (deterministic)

Selection statistic: macro-F1 of pooled out-of-fold predictions (one value per seed), averaged over seeds where several exist. Fold-level scores are shown but not averaged into the selector.

1. **Classical**: per model (M1, M2, M1w, M2w, M3), choose `C` on `cv5_row`, smaller `C` on exact ties. Best classical = highest of these (ties: the order M1, M1w, M2, M2w, M3). Re-run it, and M1c, on `cv3_row` and `gcv3_product` so that C1 and RQ1 use the same folds as the neural models.
2. **Backbone screen and learning rate**: under L0, seed 42, on `cv3_row`, run M4-P, M4-V and M4-B over the learning-rate grid. PhoBERT-base is the default; a challenger (ViSoBERT, BamiBERT) replaces it only if its score at its best rate exceeds PhoBERT-base's by more than 0.005, the same minimum margin the loss study uses. If both challengers qualify, the higher one is `B*`, and ViSoBERT wins ties within 0.005 because of its published evidence. This favours the comparable, well-documented default and keeps a one-seed screen from switching backbones on noise. M4 from here on means M4 on `B*`; M5 is built on `B*` and searches its own rate. The non-selected candidates keep their screen results and get one seed-42 Train refit each for an exploratory Test comparison (§10.1). Highest score, smaller rate on ties, for every rate choice.
3. **Seed variation first**: run M4 with L0 at seeds 13 and 2026 on `cv3_row`; `SD_L0` = standard deviation of the three seed-level pooled macro-F1 values.
4. **Loss**: each Target candidate (L1, L2) is run with seed 42. It is eligible if its SPAM-1 F1 and SPAM-2 F1 are each no more than 0.05 below L0's (seed 42) on the same rows. The best eligible candidate replaces L0 only if its macro-F1 exceeds L0's (seed 42) by more than `max(0.005, SD_L0)`; otherwise L0 stays. If a loss replaces L0, M4 seeds 13 and 2026 are re-run with it (6 contingent fits). M5 uses the selected loss. Store every candidate including failures.
5. **Final epochs**: separately for M4 and M5, the median of the best epochs of the frozen recipe across the three seeds × three `cv3_row` folds, rounded half-up, bounded to [1, 10]. For each non-selected backbone (exploratory refit, §10.1): the median of the best epochs of its three seed-42 `cv3_row` folds at its selected learning rate, with the same rounding and bounds. The full-Train refit then makes about 1.7× as many optimizer steps per epoch (it sees all of Train instead of 60%) as a fold fit; this standard carry-over is stated as a limitation.
6. **Seed**: production seed 42, fixed in advance. No best-seed picking. No ensembles: averaging three seeds would triple CPU latency for a gain the protocol could not separate from seed variation, and would make the evaluated and served model harder to keep identical.

### 7.4 M5 promotion to runtime

Promote M5 to the runtime bundle only if, before Dev is touched: its seed-averaged pooled macro-F1 exceeds M4's by ≥ 0.01 on **both** `cv3_row` and `gcv3_product`; its SPAM-1 and SPAM-2 F1 do not fall more than 0.03 below M4's on either; and its measured p95 CPU latency meets the SYSTEM_SPEC budget. Otherwise the runtime is M4 alone and M5 stays a research comparator evaluated at Test. These thresholds are engineering policy, not significance tests; the RQ1 answer rests on the bootstrap of §12.1, not on this rule.

If M5 helps only on `cv3_row`, the report concludes that the gain is consistent with product memorization.

### 7.5 Run budget

Target tier (the Minimum tier is every row except the loss study: 80 fits):

| Block | Fits |
|---|---:|
| M4 backbone screen (M4-P, M4-V, M4-B × 3 rates × 3 folds, seed 42) | 27 |
| M4 seeds 13, 2026 under L0 (× 3 folds) | 6 |
| M4 loss study, seed 42 (L1, L2 × 3 folds) | 6 |
| M4 on `gcv3_product` (3 seeds × 3 folds) | 9 |
| M5 learning rate on `cv3_row` (3 rates × 3 folds, seed 42) | 9 |
| M5 seeds 13, 2026 on `cv3_row` (× 3 folds) | 6 |
| M5 on `gcv3_product` (3 seeds × 3 folds) | 9 |
| M5 shuffled-description control on `cv3_row`, seeds 13 and 2026 (× 3 folds) | 6 |
| Final Train refits: M4 and M5 × 3 seeds | 6 |
| Final Train refits of the two non-selected backbones, seed 42 | 2 |
| **Total ReviewGuard neural fits (Target)** | **86** |

Contingent: +3 per model if the edge rule of §7.1 fires, +6 if a loss replaces L0 (§7.3), +9 per CV regime for `M4_E` (§6.4). Extension: R1 (3 seeds), L3/L4 (6), the M5 controls category-only, description-only and no-copy-signal (9), `M5-ft`.

Classical: about 100 CPU fits in total (5 models × 3 values of `C` × 5 folds on `cv5_row`, the selected `C` on `gcv5_product`, the best classical model and M1c on both 3-fold manifests) — minutes each.

ReviewInsight adds 11 small neural fits (I2, §16.7), so the Target project total is **97** neural fits.

Before committing, time one fold-epoch of each backbone and of M5 on the Kaggle GPU, then estimate `Σ fits × mean epochs × epoch time` against the weekly quota (users report about 30 GPU hours/week; Kaggle publishes no fixed number). Reviews are short, so a base-size fold fit is expected to take minutes, not hours — measure before relying on it. If short, cut in this order: L2; then L1 (the whole loss study, as in PROJECT_SPEC §5); M4-B from the screen; the edge-rule runs. Never cut, because they answer RQ1: M5 with its learning-rate grid, M4 and M5 on `gcv3_product` with three seeds, M4's seeds 13 and 2026, and the shuffled control. Record every cut. Kaggle sessions stop after 12 hours, so checkpoint every epoch and make runs resumable.

### 7.6 Shuffled-description control

Permute descriptions among Train product groups within the same category (fixed seed 42), keep labels and reviews. Procedure (deterministic, no product keeps its own description): each group's canonical description is its most frequent normalized description (ties: first row in file order); within each category, sort the groups by group label, shuffle that list with `numpy.random.default_rng(42)` (categories processed in sorted order with one generator), and give every row of a group the canonical description of the next group in the shuffled list (cyclic shift by one); a category with a single group keeps its descriptions and is counted in the report. Then **recompute the copy signal `s` against the shuffled description**, otherwise the real description would leak back through `s`. Pre-registered criterion, on `cv3_row` with seeds 13 and 2026 for both models (the seeds not used for any rate choice; predictions averaged over the two): description content is said to help only if the 95% paired product-cluster bootstrap interval (§12.1) of macro-F1(M5) − macro-F1(M5 shuffled) lies above 0. Otherwise any M5 gain is attributed to category or product priors.

## 8. Calibration (RQ3a)

After the freeze, for M4 and M5 (and the licence-fallback model of DATA_SPEC §11 if one was recorded at G2), seed 42, whether or not M5 is promoted (seeds 13 and 2026 report raw metrics only):

1. Run it once on Dev in fp32 (all 1,589 rows; M5 on eligible rows) and store logits and uncalibrated metrics.
2. Fit one scalar temperature `T = exp(t)` minimizing multiclass NLL on those logits with a bounded scalar optimizer over `t ∈ [log 0.05, log 20]` (`xatol ≤ 1e-6`).
3. The fit is valid if the optimizer converged, `t` is not within 1e-4 of a bound, and Dev NLL at `T` ≤ NLL at `T = 1`. If invalid, use `T = 1` and set `calibration.applied = false`.
4. Compute NLL from logits with log-sum-exp. Metrics that consume probabilities clip at 1e-12.

`ECE15`: 15 equal-width bins `[b/15, (b+1)/15)`, last bin closed; empty bins skipped; gaps weighted by bin count. `ECE15_top` uses top-class confidence vs correctness; `ECE15_q` uses `q` vs any-spam outcome. Report reliability diagrams for Dev (in-sample once `T` is fitted on Dev, and labelled so) and Test.

A positive temperature preserves the argmax, but it changes `q` and can switch `MIXED_EVIDENCE` on or off. Temperature scaling does not fix class-specific bias or shift to new shops, years or platforms; say so in the report and UI.

## 9. Design freeze (gate G2)

Two freezes, each recorded with a commit hash.

- **G2a (week 8), rules and ReviewInsight:** the ReviewInsight models, lexicon file, thresholds, clause rules and runtime choice (§16); `routing_v1`, `relevance_v1` with `product_types_v1.yaml` and its runtime mode, `aggregate_v1` with `m_min`; the end-to-end policies, references and metrics (§17). After G2a the VietTrust-Eval and VietTrust-Swap test items may be labelled.
- **G2 (week 10), ReviewGuard:** the M5 promotion decision (§7.4) and, if the ViSoBERT licence is unconfirmed and `B*` is ViSoBERT, the licence-fallback model (DATA_SPEC §11); preprocessing and segmenter versions; fold manifests; backbone revision; architectures; loss and all hyperparameters; `final_epochs`; window policy; calibration method; explanation method; API semantics; the Test registry (§10.1); the robustness transforms (§11); the bootstrap and testing plan (§12). After the freeze, no design change may use Dev or Test observations in the same cycle. If redesign is unavoidable, declare Dev/Test consumed and describe the new cycle honestly.

## 10. Final evaluation (gates G3–G4)

### 10.1 Registry

M0; M1, M1w, M2, M2w and M3 at their selected `C`; M1c; M4 on `B*` (seeds 13/42/2026, runtime seed 42); the two non-selected backbone candidates (seed 42, exploratory); M5 (seeds 13/42/2026); R1 (3 seeds) only if the Extension was done. Each is refit on the full `P_bench` Train for its fixed `final_epochs` (classical models: one fit), except R1, which follows the authors' protocol.

ReviewInsight: the majority-pair baseline; I0; I1; I2 on its selected backbone (seeds 13/42/2026, runtime seed 42), all as selected on UIT-ViSD4SA Dev (§16). End-to-end: policies P0, P_rand, P1, P*, and P1+R, P1+R* if MatchGate was built (P2 only if the Extension was done) (§17.1).

### 10.2 Test event

The Test event covers four held-out sets, each once: ViSpamReviews Test (ReviewGuard), UIT-ViSD4SA Test (ReviewInsight), VietTrust-Eval test with VietTrust-Swap test (ReviewInsight in-domain, MatchGate and the end-to-end policies, §17) and, if collected, VietTrust-Live (runtime ReviewGuard only, RQ3c, DATA_SPEC §15), read with the VietTrust-Anchor decomposition of DATA_SPEC §15.4. Run every registered model once on Test in fp32 (no autocast, so CPU serving can reproduce it), store probabilities/labels once, compute every metric from the stored predictions. Report raw and calibrated metrics for M4/M5. Re-plotting from stored predictions is allowed; retraining, re-thresholding or re-selecting is not. Then evaluate the registered secondary slices: the 11 `P_raw`-only Test rows (DATA_SPEC §5.2), robustness transforms, platform/category/length breakdowns, and the 28 Test rows from products unseen in Train (descriptive only: too small for conclusions).

### 10.3 What the runtime ships

The exact seed-42 model(s) and temperature(s) evaluated in the Test event. A later Train+Dev refit would be a different, unevaluated model and is out of scope.

## 11. Robustness study (RQ3b)

Frozen before Test, applied with fixed seeds to Test reviews:

| Transform | Definition | Intensity |
|---|---|---|
| No diacritics | Remove tone marks and vowel diacritics (ă, â → a; ê → e; ô, ơ → o; ư → u), map đ → d, keep case | Every character |
| Teencode | Replace common words with teencode forms from a frozen dictionary ("không"→"ko", "được"→"dc", "quá"→"wa", …) | Every matching word |
| Repeated characters | Lengthen the final vowel of 10% of words by 2 characters; applied to gold-`NO-SPAM` rows only and reported separately (`NO-SPAM` recall), because long character runs are a `SPAM-3` cue and the transform may not preserve other labels | 10% of words |
| Spacing/punctuation | Remove spaces after punctuation; double 10% of punctuation marks | As stated |

Human spot-check 50 transformed examples per transform before the freeze (on Train) and reject any transform that could change the label. Report macro-F1 drop per transform for M2, M4 and M5, and (exploratory) for the two non-selected backbones, since a social-media vocabulary may be more robust to missing diacritics and teencode. Do not add emoji insertion: emoji floods define SPAM-3.

## 12. Statistical reporting

### 12.1 Rules

- CV: mean ± SD over folds × seeds plus the pooled-OOF selector; describe variability; no t-tests over correlated folds.
- Test: paired **product-cluster bootstrap** (resample products with replacement, keep all their Test rows), 2,000 replicates, seed 2026, percentile 95% intervals for Δmacro-F1. Replicates missing a class are flagged; if fewer than 1,900 are valid, report `not_estimable`.
- Pre-registered primary comparisons: **C1** M4 (on `B*`) vs best classical (Test); **C2** M5 vs M4 (Test, plus the CV analysis below); **C3** selected loss vs L0 (CV only, §7.3); **C4** end-to-end policy P1 vs P0 and P1 vs P_rand on product-evidence contamination and pooled claim precision (§17.4). Everything else is exploratory, including `B*` vs the other backbones on Test.
- Testing plan, fixed now: the primary model in C1 and C2 is the seed-42 refit; the other seeds are secondary. For C1 and C2, a two-sided bootstrap p-value (twice the share of replicates on the other side of 0) at α = 0.05 with Holm–Bonferroni across C1–C2; the words "significant" and "better" are used only under this rule. C4 is reported with intervals only (30 products are too few for testing).
- RQ1 under cross-validation: on pooled out-of-fold predictions averaged over seeds 13 and 2026 (primary: these seeds never chose a backbone or learning rate, so the comparison carries no selection advantage for M4's 9-setting screen or M5's 3-rate grid; the three-seed average is reported as secondary), a paired product-cluster bootstrap (resampling product groups, 2,000 replicates, seed 2026) of macro-F1(M5) − macro-F1(M4) in each regime and of the difference between the two regimes' gains. This, not the seed SD alone, decides whether "the gain shrinks on unseen products" is supported.
- Per-class recall: Wilson 95% interval with its support.
- Seed variation on Test: mean ± SD over the three seed refits of M4 and M5 (secondary).
- Never claim superiority from a difference smaller than seed variation without supporting intervals.

### 12.2 Literature reference values

| Source | Split / population | Model | Four-class macro-F1 | Notes |
|---|---|---|---:|---|
| v1 paper | v1 split (different rows) | PhoBERT | 72.17 | Not comparable with v2 |
| v2 paper + notebook | `P_bench` Test | PhoBERT review-only | 71.56 | Single seed 42; balanced-weight CE; lr 2e-5; max length 100; Dev early stopping (patience 3) and best-Dev-loss checkpoint; pooler output |
| v2 paper + notebook | `P_bench` Test | PhoBERT + SBERT description embedding | 73.49 | Same; description encoder trained with comment–description pairs and a softmax classification loss |
| ViSoBERT paper (EMNLP 2023, Table 4) | ViSpamReviews, the paper's own split and protocol | ViSoBERT / PhoBERT-base / PhoBERT-large / XLM-R-large | 79.06 / 76.18 / 76.88 / 76.75 | Four-class, no preprocessing; the split is not stated as `P_bench`, so these motivate the backbone screen and are not placed next to our Test numbers |
| BamiBERT paper (2026, Table 2) | Same numbers as the ViSoBERT paper for the other models | BamiBERT | 78.20 | F1 averaging not stated; same caveat |

Recipe differences found between paper and notebooks: classifier epochs 10 (paper) vs 20 (code), SBERT epochs 20 (paper) vs 10 (code), class weighting not mentioned in the paper. R1 follows the code. The published +1.93 is a single-run difference. In the notebooks' Test confusion matrices, SPAM-1 F1 rose from 0.5586 to 0.6000 because false positives fell from 26 to 16 while true positives fell from 31 to 30, and SPAM-2 true positives rose from 151 to 180. Changes of this size can come from seed variation alone, so the report must treat the gain as unproven until RQ1's multi-seed, product-group evidence exists.

## 13. Error analysis

On Train OOF predictions during development and on Test after the event: confusion pairs (especially SPAM-1↔NO-SPAM and SPAM-2↔NO-SPAM); breakdown by platform, category, review length bucket, rating and copy-containment bucket; ten redacted examples per major confusion; annotation-noise cases (DATA_SPEC §7). Pre-Test examples come from Train OOF only.

## 14. Explainability

- **Classical**: top positive/negative n-grams per class from M1 coefficients; LightGBM gain importance for M3. SHAP only if actually used and cited.
- **Neural (runtime)**: whole-word mask occlusion on the review. For each retained word unit (§6.0), replace all its subword IDs with the backbone's mask token (positions unchanged), recompute calibrated probabilities with the same temperature, attribution = original target probability − occluded target probability. Target: `p_NO` for `NO_SPAM_TOP`, the predicted class for `SPAM_TOP`, `q` for `MIXED_EVIDENCE` (the `NO-SPAM` effect is its exact negative and is not listed again). Evaluate at most 128 words in batches; if more exist, return `partial` with counts. Return up to 5 positive and 5 negative words. M5 caches description windows during occlusion but recomputes attention and fusion for every masked review.
- Attributions refer to word-unit positions in the normalized review returned as `display_text` (segmented for PhoBERT; the UI renders underscores as spaces), not to raw character offsets (D-11).
- Wording: "từ ảnh hưởng đến dự đoán của mô hình" — never "lý do người viết spam".

## 15. Run records and reproducibility

Every run stores: run ID, model ID, manifest name and hash, fold, seed, dataset file hashes, preprocessing and segmenter versions, backbone revision, full config, loss, learning rate, epochs run and best epoch, metrics (pooled and per fold), runtime, GPU type, library versions (lock file), code commit. Predictions and logits are private artifacts. Seeded CUDA runs are not bitwise reproducible across hardware; record the device.

## 16. ReviewInsight: aspect × sentiment

### 16.1 Task and labels

Labels: the 30 pairs `ASPECT#POLARITY` of UIT-ViSD4SA (10 aspects × positive/neutral/negative; DATA_SPEC §13.2). Comment-level gold `Y_i` = the set of span tags of comment `i`; a comment without spans has `Y_i = ∅`. The task is multi-label: 30 independent binary decisions, so a review may hold `BATTERY#POSITIVE` and `BATTERY#NEGATIVE` together, as 515 Train comments do. Each predicted pair also gets one **evidence clause** (§16.4).

### 16.2 Partitions

| Set | Allowed use |
|---|---|
| UIT-ViSD4SA Train (7,785) | Fitting; building the I0 lexicon |
| UIT-ViSD4SA Dev (1,112) | All ReviewInsight selection: learning rate, `C`, threshold, epochs (it is the benchmark's validation split) |
| UIT-ViSD4SA Test (2,225) | Once, in the Test event |
| VietTrust-Eval dev (84 reviews) | Runtime model choice (§16.6); free inspection |
| VietTrust-Eval test (302 reviews) | Once, in the Test event |

ReviewInsight never sees ViSpamReviews labels. ReviewGuard never sees UIT-ViSD4SA or any VietTrust-Eval aspect annotation; VietTrust-Eval rows are ViSpamReviews Train rows, so its predictions on them are product-group out-of-fold only (§17.2).

### 16.3 Models

| ID | Model | Training data | Role |
|---|---|---|---|
| IB | Majority pair: predict `GENERAL#POSITIVE` (the most frequent Train pair) for every comment; evidence = the whole review | None | Trivial baseline: shows how much any model adds |
| I0 | Lexicon + rules: aspect terms and polarity words with negation, applied per clause | Lexicon mined from UIT-ViSD4SA Train spans, then reviewed by hand | Transparent floor, no GPU |
| I1 | TF-IDF word(1–2) + char_wb(3–5), as in M1 → 30 one-vs-rest Logistic Regressions | UIT-ViSD4SA Train | Classical baseline |
| I2 | Pretrained encoder (PhoBERT-base, ViSoBERT or BamiBERT, chosen on Dev) → masked mean pooling → Dropout(0.1) → Linear(768, 30), sigmoid outputs | UIT-ViSD4SA Train | Neural model |

**I0 lexicon (`lexicon_v1`).** On segmented Train text: an aspect term is a word or word bigram that occurs inside spans of aspect `a` at least 20 times with in-span precision ≥ 0.6 for `a`; polarity words are mined the same way per polarity. Both lists are reviewed by hand (remove names, numbers, store names) and stored in `configs/insight/lexicon_v1.yaml` with their hash. Edits may use UIT-ViSD4SA Train and Dev only — never VietTrust-Eval, which chooses the runtime model (§16.6) — and each gets a new version and hash; the final version is frozen at G2a. Rule per clause: an aspect term marks the aspect; polarity = sign of the summed polarity words in the clause, flipped by a negator (`không, chẳng, chả, chưa, ko, hông`, and `k` only as a standalone token not preceded by a digit, since "500k" means thousand) within the three preceding words; zero → neutral.

**I1.** Vectorizers fit on Train only; `LogisticRegression(C ∈ {0.5, 1, 2}, solver="liblinear")` per label, `C` shared across labels. `C` and the threshold `τ` below are chosen **jointly** on Dev (the pair with the highest pair micro-F1; ties → smaller `C`, then `τ = 0.5`); likewise I2's backbone, learning rate and `τ` (tie rule under **I2** below).

**I2.** Preprocessing, tokenizer and length policy of its backbone (§6.0, §6.1). Loss: `BCEWithLogitsLoss` (mean over the 30 labels). AdamW as in §7.1 with learning rate grid `{2e-5, 3e-5, 5e-5}`, batch 16, max 10 epochs, linear decay with 10% warmup, early stopping on Dev BCE (patience 2, restore best). **Backbone screen:** the three backbones of §6.0 × the grid at seed 42; the backbone, rate and threshold `τ` with the best Dev pair micro-F1 are selected jointly (ties within 0.002 → order PhoBERT, ViSoBERT, BamiBERT, then the smaller rate, then `τ = 0.5`), independently of `B*`, because aspect detection is a different task (BamiBERT reports the best aspect-sentiment scores, ViSoBERT the best spam scores). Seeds 13 and 2026 for the selected configuration (same backbone, rate and `τ`).

**Threshold.** For I1 and I2 one global threshold `τ ∈ {0.3, 0.4, 0.5}` is chosen on Dev by pair micro-F1, jointly with `C` (I1) or with the backbone and rate (I2) as above. No per-label thresholds (too few positives for `STORAGE`).

### 16.4 Evidence clauses

Clause segmentation (`clauses_v1`, on the step-3 text of DATA_SPEC §9.1, keeping a map from normalized to raw character offsets so every clause also has raw-text offsets; unit-tested with NFD and multi-space input): split at `. ! ? ; ,` and line breaks, and before the whole words `nhưng`, `tuy nhiên`, `mà`, `song`; drop clauses without a letter. For every predicted pair, the evidence clause is the clause with the highest score for that pair when the model scores each clause alone (I0: the first clause whose rule produced the pair). A one-clause review is its own evidence.

**Evidence hit.** On UIT-ViSD4SA Test and VietTrust-Eval test, a correctly predicted pair has an evidence hit if its clause, mapped back to raw-text offsets, overlaps a gold span with the same tag by at least half of the shorter of the two. Report the hit rate over correctly predicted pairs; spans with invalid offsets are skipped (DATA_SPEC §13.4).

### 16.5 Metrics

- **Primary:** pair micro-F1 over all 30 labels and all comments.
- Pair macro-F1 over the 30 labels (`zero_division=0`); aspect-detection micro- and macro-F1 over the 10 aspects (a predicted aspect counts if any polarity of it is predicted); polarity-set exact match on correctly detected aspects (polarity is a set because an aspect can carry two); per-aspect precision/recall/F1 with supports; evidence hit rate.
- VietTrust-Eval test is scored on its 214 gold-NO-SPAM reviews (primary for RQ4, so domain shift is not mixed with spam content) and on all 302 reviews (secondary).
- Because the drop from UIT-ViSD4SA Test to VietTrust-Eval mixes domain shift with a different annotator team and a different label mix, RQ4 also reports per-aspect F1, pair micro-F1 without `GENERAL`, and, as a human reference point (not an upper bound: a model trained on UIT-ViSD4SA can match its gold more closely than a different annotator team), the annotators' own pair F1 against UIT gold from the calibration round (DATA_SPEC §14.3).
- Evidence hit rate is reported by number of clauses (1, 2–3, ≥ 4), next to the whole-review baseline IB, since a one-clause review is its own evidence.
- Uncertainty: 95% bootstrap intervals (2,000 replicates, seed 2026) resampling comments for UIT-ViSD4SA and products for VietTrust-Eval.
- Literature: the UIT-ViSD4SA paper reports span-detection scores and the UIT-ViSFD paper scores on overlapping texts in other splits; neither is comparable with these comment-level metrics, so no literature number is placed next to ours.

### 16.6 Runtime choice

Before any Test set is scored, with `F` = pair micro-F1 on VietTrust-Eval dev (gold-NO-SPAM reviews):

1. `simple` = I1 if `F(I1) ≥ F(I0)`, else I0.
2. Ship I2 if `F(I2) − F(simple) ≥ 0.02` **and** I2 meets the memory and latency budget (SYSTEM_SPEC §7); otherwise ship `simple`.

With 10 products the difference is noisy: report its product-bootstrap interval next to the decision. The 0.02 margin is engineering policy, not a significance test. The choice is recorded in `reproducibility/decisions.md`.

### 16.7 Budget

I2: 3 backbones × 3 learning rates × seed 42 + 2 extra seeds = **11** neural fits (about 7,800 short comments each; expected well under an hour each on a Kaggle GPU — measure first). I1: 3 CPU fits; I0: none. Cut order if short: I2 extra seeds, then the screen to one backbone (PhoBERT-base, or `B*` if already selected), then I2 entirely (ship I1). RQ4 is then answered with IB, I0 and I1.

## 17. Routing, aggregation and end-to-end evaluation

### 17.1 Policies

All policies use the same ReviewInsight runtime model and the same `aggregate_v1` (PROJECT_SPEC §6.3); only the treatment of reviews differs.

| ID | Policy | Role |
|---|---|---|
| P0 | No guard: every review goes to the product bucket | Baseline: summarise everything |
| P_rand | Random filter: in each product, move a random subset of reviews out of the product bucket, of the same size as P1 moves there (flagged + uncertain + service), averaged over 20 seeds (seed 2026 + i, i = 0…19) | Control: separates the effect of *which* reviews are removed from the effect of removing reviews at all (with `m_min = 2`, fewer reviews alone means fewer claims) |
| P1 | `routing_v1` with ReviewGuard predictions (PROJECT_SPEC §6.2) | Runtime policy |
| P2 | Soft weighting: no buckets; every review stays in one pool with weight `w_i = p_NO(x_i)` (calibrated); counts and supports become sums of weights; a claim needs a weighted count ≥ 2; `SER&ACC` still forms service claims; evidence = top 3 by `w_i × score` | Research only; Extension tier; not shown to users |
| P* | Oracle routing with the ViSpamReviews gold label (NO-SPAM → product, SPAM-2 → service, SPAM-1/SPAM-3 → flagged) | Oracle reference for a perfect guard — not a guaranteed upper bound (with predicted aspects a guard error can occasionally raise precision), and a spam-label oracle only, not a product-match oracle |
| P1+R | P1, then MatchGate `relevance_v1` on the product bucket (PROJECT_SPEC §6.2) | Runtime policy if the gate passes the dev rule of §17.7 |
| P1+R* | P1, then gold `match_gold = MISMATCH` → `context_mismatch` | Oracle reference for a perfect match check |

Diagnostic variants P0-gold and P1-gold replace ReviewInsight predictions with the adjudicated gold aspect labels (evidence ties by input order), separating guard errors from aspect errors. P*-gold reproduces the reference by construction (§17.3) and is run only as an implementation check, never reported as a result.

### 17.2 Guard predictions for VietTrust-Eval

VietTrust-Eval rows are ViSpamReviews Train rows. Their guard predictions come from the `gcv3_product` out-of-fold predictions of the runtime ReviewGuard recipe (seed 42): every product is predicted by the fold model that never saw it. The fold models' **unscaled** logits are stored when the CV runs (§7), and the runtime temperature `T` from §8 is applied only after the design freeze, when `T` exists. The weights of the three seed-42 `gcv3_product` fold models of M4 and M5 are kept until the Test event, because the swap pairs of §17.7 are scored with them. The runtime model's own predictions on these rows are never used, because it trained on them. The VietTrust-Anchor rows (DATA_SPEC §16), also Train rows, are scored the same way (step (b) of DATA_SPEC §15.4). Limitations stated in the report: the fold models train on two thirds of Train with early stopping rather than `final_epochs`; `T` was fitted for the runtime model; and these 386 rows (2.7% of Train) were part of the CV that selected the ReviewGuard recipe, a mild selection effect.

### 17.3 Gold product summary

For each VietTrust-Eval product: take the reviews whose ViSpamReviews gold label is NO-SPAM, apply `aggregate_v1` to their adjudicated gold aspect labels (`SER&ACC` → service) with `m_min = 2`. The resulting set of product claims `C*` is the reference. This reference encodes the project's definition of a faithful summary — "claims that at least two genuine product reviews make" — and the report states it as a definition, not as ground truth about the product. A second reference `C*_rel` uses the reviews whose adjudicated `match_gold` is `MATCH` (DATA_SPEC §14.3) instead of the spam label, so the conclusion does not rest on the ViSpamReviews labels alone; every metric is reported against both.

### 17.4 Metrics

Claims are product claims (strengths and weaknesses) unless stated; service claims are scored separately with the same definitions over the service section.

| Metric | Definition |
|---|---|
| Claim precision (primary, pooled) | `Σ_p |Ĉ_p ∩ C*_p| / Σ_p |Ĉ_p|` over all test products (micro-average); the per-product mean is secondary |
| Claim recall (pooled) | `Σ_p |Ĉ_p ∩ C*_p| / Σ_p |C*_p|` |
| Claim F1 | Harmonic mean of the pooled precision and recall |
| Abstention rate | Share of products with `Ĉ_p = ∅`, per policy |
| Evidence support | Share of displayed product-claim evidence reviews whose gold label is NO-SPAM **and** whose gold aspect labels contain the claimed pair |
| Product-evidence contamination | Share of displayed **product-claim** evidence reviews whose gold label is SPAM-1, SPAM-2 or SPAM-3 (service-claim evidence is SPAM-2 by design and is not counted) |
| Coverage | Share of valid reviews in the product bucket (P2: mean weight) |

Uncertainty: product-cluster bootstrap (2,000 replicates, seed 2026) for each metric and for the paired differences P1 − P0, P1 − P_rand and P* − P1. Paired differences in precision are computed on the products where both policies make at least one claim, with the abstention rates reported next to them. With 30 products the intervals will be wide; report them as they are. Pre-registered comparison **C4**: P1 vs P0 and P1 vs P_rand on product-evidence contamination and pooled claim precision (H5a), with claim recall and F1 as secondary, intervals only. Everything else is exploratory, including an `m_min` sensitivity check at `m_min ∈ {1, 3}` and claim precision and recall computed separately for strengths and for weaknesses (D-31): weaknesses may be rare because 93.3% of Train reviews have 5 stars (DATA_SPEC §8), so each per-polarity value is computed only when its pool (displayed claims for precision, reference claims for recall) holds at least 10 claims over the test products; otherwise only the counts are reported. Error analysis: list (redacted, paraphrased) unsupported claims and their cause (guard miss, aspect error, `m_min` effect).

Interpretation limits stated in the report: the reference uses the corpus spam labels, so P* has zero contamination by construction; spam reviews rarely carry product aspects, so P0 and P1 may differ little on 30 products. `C*_rel` (§17.3) gives a second reference that does not rest on the spam labels.

### 17.5 Context-sensitivity probe (M5, diagnostic, Extension)

On the `gcv3_product` scoring folds of Train (pre-Test, seed 42 models): for every NO-SPAM review, replace its description and category with those of a random product from a different category (seed 42) and record the change in `p_S3` and `q` and the share of reviews whose decision state changes. M4 is unaffected by construction. This measures whether M5 reacts to a product mismatch; it is not an accuracy, because ViSpamReviews has no "review about another product" label. Mismatch detection with human labels is evaluated in §17.7.

### 17.6 Timing

Routing, MatchGate, aggregation, `m_min`, policies and metrics are frozen at G2a. The end-to-end evaluation runs after the Test event from stored predictions; nothing is tuned afterwards.

### 17.7 Product-match gate (RQ5b)

MatchGate (`relevance_v1`, PROJECT_SPEC §6.2) has no learned parameters. Its product-type list is built from Train product names outside VietTrust-Eval test and revised only on VietTrust-Eval dev (natural reviews and swap pairs) until G2a (`insight-freeze`); then it is frozen with its hash, before any test item is labelled (§9). Its type names are exactly those of the annotation guideline (§10 of `docs/annotation/HUONG_DAN_GAN_NHAN.md`). Gold labels: `match_gold` and the product types (DATA_SPEC §14.3, §14.6). Positive class = `MISMATCH`.

**Runtime rule (decided on dev before G2a).** The type list may be revised on the first 5 dev products only (sample order of DATA_SPEC §14.2: product indices 0–4; the last 5 are indices 5–9); the rule is then applied, with the gate run on every item (natural reviews and swap pairs together, whatever the guard says), to the last 5 dev products. Ship P1+R if, on those items, the false-rejection rate on gold-`MATCH` items is ≤ 5%, there are at least 10 gold-`MISMATCH` swap pairs, **and** mismatch recall on them is ≥ 0.30; otherwise ship P1 with the gate in `display_only` mode. Both thresholds are engineering policy, not significance tests; with about 40 decision items the rule is coarse, and the reported numbers are the test ones. The decision is recorded in `reproducibility/decisions.md`.

**Detection metrics** (gate run on every item, whatever the guard says, so detection is not mixed with routing):

| Metric | Set | Definition |
|---|---|---|
| Mismatch recall | VietTrust-Swap test | Share of gold-`MISMATCH` pairs marked `MISMATCH`; also split into different-type and same-type pairs |
| Mismatch precision | VietTrust-Swap test; VietTrust-Eval test separately | Share of items marked `MISMATCH` whose gold is `MISMATCH`, never pooled across the two sets (the swap set's mismatch share is artificial) |
| False-rejection rate | Each set separately | Share of gold-`MATCH` items marked `MISMATCH` |
| Coverage | Each set separately | Share of items not `NOT_CHECKED`; target-type accuracy against the annotated product type (40 products) |
| Beyond the guard | VietTrust-Swap test | Share of gold-`MISMATCH` pairs already routed out of `product` by P1 alone vs by P1+R |

**Guard scores for swap pairs** (one rule for every use, including the injected stress test below): the review-only runtime recipe (M4) gives the source review's out-of-fold prediction of §17.2 unchanged, since it never reads the product. If M5 is deployed, the pair is scored by the `gcv3_product` fold model that did not see the **source** product, with the target product's description and category; when that model trained on the target product (source and target in different folds), the pair is flagged and its results are also reported without the flagged pairs.

Baseline: no gate (recall 0, false-rejection rate 0). Natural `MISMATCH` reviews are reported as a count with their share of VietTrust-Eval test; if fewer than 10, no natural precision or recall is computed.

**End-to-end** (exploratory; C4 stays the only pre-registered end-to-end comparison):

1. **Natural:** P1+R and P1+R* vs P1 on the §17.4 metrics over the 30 test products, to measure what the gate costs (coverage, claim recall) and gains.
2. **Injected stress test:** for each test product, add the gold-`MISMATCH` swap pairs whose target is that product as extra reviews (guard scores as above), keep the reference `C*` unchanged, and run P0, P1, P1+R and P1+R*. Metrics: **wrong-product evidence share** (share of displayed evidence reviews that are injected pairs) and claim precision, with product-cluster bootstrap intervals for P1+R − P1.

Reporting rules: VietTrust-Swap results are a controlled stress test, not a prevalence estimate; a `MISMATCH` flag is not a spam label and not proof of fraud. Timing follows §17.6. Cost: CPU only, no GPU run.
