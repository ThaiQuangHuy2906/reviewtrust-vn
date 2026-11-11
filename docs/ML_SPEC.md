# VietTrust — Machine Learning Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Status updated:** 2026-11-10. This file specifies the ML protocol. B01 now includes calibration, statistical inference and evidence-hit utilities tested on synthetic inputs. The Week-6 classical runner uses frozen Train CV only. Huy supplied a completed GPU smoke fold and five N02 timings; D-75 records the budget. Neural selection and calibration on real ViSpamReviews Dev remain pending. Refer to [PROJECT_STATUS](PROJECT_STATUS.md) for actual results and implementation evidence.

Minh's B07/B08 implementation and UIT Dev results were merged through PR #90 on 2026-11-09. D-77 preserves both TF-IDF input interfaces when integrating the branches. Registered vectorizers, training boundaries and saved scores remain unchanged. N14, runtime selection and Test remain separate tasks.

Implementation note, 2026-11-11: D-78 and D-79 add separate M1 case studies on the four frozen Train manifests, at C=2. They compare the TF-IDF flag and the position of lowercasing before tone normalization and segmentation. The [study report](M1_LOWERCASE_EXPERIMENT_VI.md) records results and limitations. The registered recipe in §4.1, default behavior, historical results and delivered bundle remain unchanged.

This file controls the ML protocol: ReviewGuard (§1–§15), ReviewInsight (§16) and the routing, MatchGate, aggregation and end-to-end evaluation (§17). The data facts come from [DATA_SPEC](DATA_SPEC.md). The serving behavior comes from [SYSTEM_SPEC](SYSTEM_SPEC.md). The user-facing semantics of routing and claims come from [PROJECT_SPEC §6](PROJECT_SPEC.md#6-decision-semantics-shown-to-users).

Implementation note, D-81: the separate [four-arm Train study](M1_CASE_WEIGHT_EXPERIMENT_VI.md) fixes C=2 and seed 42 while comparing A/C with None/balanced class weights. It does not change §4.1, the classical winner, neural promotion rules or held-out gates. Experimental array serialization has its own version; the delivered M1 bundle remains unchanged.

Unless a section of 1–15 names a different module, it is about ReviewGuard.

## 1. Metrics

### 1.1 Primary metric

```python
from sklearn.metrics import f1_score
macro_f1 = f1_score(y_true, y_pred, labels=[0, 1, 2, 3], average="macro", zero_division=0)
```

This is the unweighted mean of the four per-class F1 scores (`metric_version = macro_f1_v1`). Do not use accuracy to select a model.

### 1.2 Always reported

For each model and evaluation, report:

- Per-class precision, recall, F1 and support
- Confusion matrix (counts and row-normalized)
- Macro precision/recall
- Accuracy
- Weighted F1.

For probabilistic models, also report multiclass NLL, multiclass Brier and `ECE15_top`. For the derived `q = 1 − p_NO`, also report binary log loss, Brier, `ECE15_q`, average precision (`average_precision_score`, positive = one of the three spam classes) and ROC-AUC. LinearSVC (M2) has no probabilities. Thus, these metrics do not apply to it. Do not apply softmax to its margins and identify the results as probabilities.

If the report shows collapsed binary hard-label metrics, they use `q > 0.5` and have the label "collapsed from the four-class model". They are not a reproduction of the Task-1 models that the papers trained as different models.

### 1.3 Comparability with the literature (verified)

The notebooks of the authors (`meta-data/BERT/pt-vispam-transformers.ipynb`, `meta-data/BERT/pt-vispam-transformers-description.ipynb`) calculate `f1_score(..., average="macro")`. The mean of their printed per-class F1 values is equal to the published numbers (review-only: (0.9237 + 0.5586 + 0.5207 + 0.8596)/4 = 0.7156 · with description: (0.9265 + 0.6000 + 0.5521 + 0.8610)/4 = 0.7349). The equation in the v2 paper (harmonic mean of macro-P and macro-R) is **not** what the notebooks calculated. This equation gives 0.7163 and 0.7364.

As a result, the published 71.56 / 73.49 are standard macro-F1 on the same 3,963 Test rows as `P_bench`. They are directly comparable in metric and population. But their protocol is different (§12.2):

- Single seed
- Dev-based early stopping and checkpoint selection
- Class-weighted CE
- 100-token inputs
- Stopword-removed text of the authors.

## 2. Partitions used by the ML protocol

All ReviewGuard modeling uses `P_bench` (DATA_SPEC §5.1). ReviewInsight partitions are in §16.2.

| Partition | Rows | Permitted use |
|---|---:|---|
| Train | 14,284 | All development: CV, HPO, loss study, ablations, EDA, early stopping (inner splits) |
| Dev | 1,589 | Only after the design freeze: one pass for each calibrated model (§8), to keep raw metrics and to fit its temperature |
| Test | 3,963 | One coordinated evaluation of the frozen registry (§10) |

Exception: R1 reproduces the protocol of the authors, which uses Dev for early stopping. R1 is research-only, and it is registered before the freeze. Do not use R1 to make project design decisions.

## 3. Model ladder

ReviewGuard models (the ReviewInsight ladder I0–I2 is in §16.3):

| ID | Model | Input | Probabilities | Role | Why this model | Tier |
|---|---|---|---|---|---|---|
| M0 | Majority class (`NO-SPAM`) | — | constant | Floor | Shows what accuracy means with 73% `NO-SPAM` | Minimum |
| M1 | TF-IDF word(1–2) + char_wb(3–5) → Logistic Regression | Review | Yes | Classical, interpretable | Strong text baseline. Coefficients explain which n-grams signal each class | Minimum |
| M2 | Same TF-IDF → LinearSVC | Review | No | Classical, strong | Usually the strongest linear classifier on sparse n-grams | Minimum |
| M1w, M2w | M1, M2 with `class_weight="balanced"` | Review | M1w only | Fair classical comparison | Gives the classical side the same imbalance treatment the neural side gets | Minimum |
| M3 | 12 handcrafted features → LightGBM | Review | Yes | Non-linear features | Tests if shallow style cues (emoji, repeats, length) alone can identify spam | Minimum |
| M1c | M1 features + copy containment + category one-hot | Review + context | Yes | Cheap context control for RQ1 | Shows if a simple, interpretable context signal alone explains a context gain | Minimum |
| M4-P | PhoBERT-base (word-segmented input), masked mean pooling, MLP head | Review | Yes | Backbone candidate | The standard Vietnamese encoder and the authors' backbone, so results stay comparable with the published 71.56 | Minimum |
| M4-V | ViSoBERT (raw text), same head | Review | Yes | Backbone candidate | Pre-trained on Vietnamese social-media text. Its teencode, emoji and missing diacritics are like those of marketplace reviews. Best published four-class macro-F1 on ViSpamReviews (§12.2) | Minimum |
| M4-B | BamiBERT (raw text, 2026), same head | Review | Yes | Backbone candidate | Newest Vietnamese BERT. Close to ViSoBERT on ViSpamReviews and best on aspect sentiment in its paper (§12.2) | Minimum |
| M4 | The selected backbone `B*` (§7.3, step 2), review only | Review | Yes | Neural baseline, runtime fallback when there is no description | The strongest review-only model with the project protocol | Minimum |
| M5 | ContextTrust (§6) on `B*` | Review + description + category | Yes | Proposed context model, the primary ML contribution of the project (RQ1) | Lets each review attend to the relevant part of the product description | Minimum |
| R1 | PhoBERT recipe of the authors on `clean_tokenized_comment` | Review | Yes | Reproduction only | Does a check of the published 71.56 across seeds | Extension |

Do not replace LightGBM silently. A replacement gets a new model ID.

**Not in the ladder, and why.**

- PhoBERT-large and XLM-R-large: they have two to five times the parameters of the base candidates. In the ViSoBERT paper, they give a maximum of +0.7 macro-F1 compared with PhoBERT-base on ViSpamReviews. Their scores are also less than the score of ViSoBERT. Also, they are too slow for 2-vCPU serving (SYSTEM_SPEC §7).
- Generative LLMs: the task is four-class classification with 14k labeled rows. For this task, fine-tuned encoders are the strong, cheap and servable choice. Also, an LLM sends user reviews to a third party.
- Ensembles: refer to §7.3, step 6.

## 4. Classical models

### 4.1 M1 / M2

- Word branch: segmented `project_light_v2` text, `TfidfVectorizer(ngram_range=(1,2), min_df=2, sublinear_tf=True, lowercase=False, token_pattern=r"(?u)\b\w+\b")`.
- Character branch: unsegmented normalized text, `TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5), min_df=2, sublinear_tf=True, lowercase=False)`.
- Horizontal concatenation, then L2 row normalization. Fit the two vectorizers inside each training fold.
- M1: `LogisticRegression(C ∈ {0.5, 1, 2}, solver="lbfgs", max_iter=2000)`. M2: `LinearSVC(C ∈ {0.5, 1, 2}, max_iter=5000)`. Canonical models use `class_weight=None`. The `class_weight="balanced"` variants `M1w` and `M2w` are part of classical selection (§7.3). Thus, comparison C1 does not mix architecture with imbalance handling.

### 4.2 M3 features

Calculate these features before segmentation, unless the feature name identifies a different step:

- Character count
- Segmented-word count
- Unique-word ratio
- Emoji count
- `!` count
- `?` count
- Ratio of uppercase letters to all letters
- Longest repeated-character run
- Share of characters in repeated runs
- Digit ratio
- URL indicator
- Phone-number-like indicator.

Recipe: `LGBMClassifier(objective="multiclass", n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=20, reg_lambda=1.0, random_state=42)`, no early stopping on scoring folds. Reject empty inputs before the feature calculation.

### 4.3 M1c context control

The sparse features of M1, plus:

- `copy_containment`: the share of the lowercase, whitespace-collapsed character 5-grams of the review that are present in the description. It is 0 when the review has fewer than 5 characters.
- A one-hot of `product_category` (vocabulary fit in-fold, unknown → all zeros).

M1c tests if a cheap, interpretable context signal alone explains a context gain.

### 4.4 R1 reproduction recipe (from the authors' notebook)

- `vinai/phobert-base` → `pooler_output` → `Dropout(0.3)` → `Linear(768, 4)`
- Input `clean_tokenized_comment`
- `max_length=100`, padding to max length, truncation
- Batch 16, shuffled
- `AdamW(lr=2e-5)` (the notebook uses the default weight decay)
- Linear schedule without warmup for 20 epochs
- `CrossEntropyLoss` with `class_weight="balanced"` weights from Train
- Early stopping with patience 3 on Dev loss, and the best-Dev-loss checkpoint
- Seeds {13, 42, 2026} (the authors used 42 only).

Pin the version of transformers that you use. The notebook ran 4.27.3.

## 5. Cross-validation protocol

### 5.1 Frozen fold manifests (Train only)

| Manifest | Splitter | Used by |
|---|---|---|
| `cv5_row` | `StratifiedKFold(5, shuffle=True, random_state=42)` | Classical screening |
| `cv3_row` | `StratifiedKFold(3, shuffle=True, random_state=42)` | Neural screening and finalists. Best classical model and M1c run again here for paired comparisons |
| `gcv5_product` | `StratifiedGroupKFold(5, shuffle=True, random_state=42)`, groups = product groups | Classical group evaluation |
| `gcv3_product` | `StratifiedGroupKFold(3, shuffle=True, random_state=42)`, groups = product groups | Neural group evaluation. Best classical model and M1c run again here for paired comparisons |

**Product groups** (D-23): connected components of product keys that share a normalized description (NFC, whitespace-collapsed), calculated on Train. ✔ 1,637 groups for 1,684 products (DATA_SPEC §6). Thus, a description that occurs in the scoring folds does not occur in the fitting folds.

✔ Feasibility check on `P_bench` Train with scikit-learn 1.9.1 (class supports for each scoring fold, order NO/S1/S2/S3):

- `gcv3` ≈ [3502, 70, 368, 821] for each fold
- `gcv5` ≈ [2101, 42, 221, 493] for each fold.

No product group occurs in two folds. `DATA_FACTS.json` keeps the accurate supports. Regenerate the manifests with the pinned scikit-learn version, and keep their SHA-256. A different version can assign groups differently.

The team makes the manifests one time, before the first model comparison. All competing models use the same manifests.

### 5.2 What the two regimes measure

- **Row CV** is like the official split (products shared between fit and score folds).
- **Product-group CV** scores only products that the fitting partition does not contain. It is the evidence for unseen-product generalization, and it keeps the context benefit apart from product memorization.

Report each neural finalist and each context claim with the two regimes.

### 5.3 Fold-local fitting

Fit these objects only inside the current fitting partition:

- TF-IDF vocabularies and IDF
- Category vocabularies
- Scalers
- Class weights
- Logit-adjustment priors
- Thresholds
- Calibrators.

Do not refit pretrained tokenizers or the frozen description encoder, but pin their revisions.

### 5.4 Inner early-stopping split (neural)

Inside each fitting partition, keep 10% apart for early stopping:

- For row manifests: `train_test_split(test_size=0.1, stratify=label, random_state=1000 + fold_id)`
- For group manifests: a product-disjoint split (`StratifiedGroupKFold(10, shuffle=True, random_state=1000 + fold_id)`, first fold).

M4, M5 and their controls use identical inner splits. Thus, comparisons stay paired. The scoring fold must not influence training or stopping.

### 5.5 Honest interpretation

The team selects hyperparameters on the same outer folds. Thus, CV scores are **development estimates with selection bias**, not nested-CV estimates. Folds and seeds are correlated, not independent samples. The Test event is the held-out assessment.

## 6. Neural architectures

### 6.0 Backbones

| Backbone | Hugging Face ID (pinned revision) | Input | Tokenizer | Size | License and use |
|---|---|---|---|---|---|
| PhoBERT-base | `vinai/phobert-base` | Text segmented by RDRSegmenter | BPE, slow (`use_fast=False`) | 135M parameters | MIT |
| ViSoBERT | `uitnlp/visobert` | Normalized raw text (no tone normalization, no segmentation) | SentencePiece trained on social-media text (`sentencepiece` is necessary) | ≈ 97M parameters | No license on the model card. The paper says research use. Research use is permitted. For public serving, the confirmation of DATA_SPEC §11 is necessary |
| BamiBERT | `Qualcomm-AI-Research/BamiBERT` | Normalized raw text (no tone normalization, no segmentation) | Its own tokenizer (20,481-token vocabulary). Pin a `transformers` version that the model card supports | ≈ 0.1B parameters | BSD-3-Clause-Clear plus the Qualcomm responsible-AI license. Research and educational use |

The three backbones have hidden size 768, and the project uses them with a maximum of 256 tokens. **Word unit:** for PhoBERT, a segmented word. For ViSoBERT and BamiBERT, a whitespace-delimited token of the normalized text. The length policy (§6.1), the description windows (§6.2) and word occlusion (§14) operate on word units. `B*` is the backbone selected in §7.3, step 2. M4, M5 and I2 (selected independently) name their backbone in each run record.

### 6.1 M4 — review-only encoder

`raw review → project_light_v2 → tone normalization → [RDRSegmenter, PhoBERT only] → backbone tokenizer → ≤ 256 tokens → backbone (pinned revision) → masked mean pooling over non-special tokens → Linear(768,256) → LayerNorm → GELU → Dropout(0.2) → Linear(256,4)`.

**Length policy.** Content capacity: `L = 256 − 2`. If the review is longer, keep the longest prefix of whole word units with a joint tokenization that fits in `L`. If one word is longer than `L`, truncate it and flag it `PATHOLOGICAL_WORD_TRUNCATED`. Record the truncation rate (expected ≈ 0%, DATA_SPEC §8). If more than 1% of Train reviews are truncated, run a registered head+tail ablation before the freeze.

### 6.2 Description windows (M5)

1. Preprocess the description with the same pipeline as the review. Its word units `w_1…w_M` (§6.0) are the units.
2. Greedily pack consecutive whole words into windows. To measure the candidate window, tokenize it again without special tokens. Close the window before a word that makes it longer than `L`.
3. Let `J` be the number of windows, and `K = 4` the maximum number of windows used. If `J ≤ K`, use all windows. If not, use the indices `q_t = floor(t·(J−1)/(K−1) + 0.5)`, `t = 0…K−1` (zero-based, half-up). For a `K = 1` ablation, use index 0.
4. Record `windows_total = J`, `windows_used = min(J,K)` and `token_coverage = encoded content tokens / total content tokens`. Do not claim full coverage when `J > K`. The tokenizers are different. Thus, at G1, report the Train distribution of `token_coverage` for each backbone (labels are not necessary). Also give the coverage of `B*` as a limitation of the RQ1 answer.

Example: `J = 6, K = 3` selects `[0, 3, 5]`.

### 6.3 M5 — ContextTrust

| Component | Definition |
|---|---|
| Review branch | Same architecture as M4's encoder, initialized from pretrained `B*` (not from a trained M4, which can leak scoring-fold information) and fine-tuned with M5 → masked mean `h_r ∈ R^768` → `r = Dropout(GELU(LN(W_r h_r + b_r))) ∈ R^256` |
| Description branch | **Frozen** pretrained `B*` (same revision) encodes each selected window → masked mean `h_{d,j} ∈ R^768`, cached for each (description hash, preprocess version, encoder revision, window policy). Trainable projection `d_j = Dropout(GELU(LN(W_d h_{d,j} + b_d))) ∈ R^256` |
| Review-conditioned attention | `a_j = softmax_j(r·d_j / √256)`, `d = Σ_j a_j d_j` |
| Category | Embedding table of size `|V_fold| + 1`, dimension 32. Index 0 = missing/unseen, fixed zero vector, not updated |
| Copy signal | `s = copy_containment ∈ [0,1]` (§4.3) |
| Fusion | `z = [r; d; |r − d|; r ⊙ d; c; s] ∈ R^1057` → `Linear(1057,256) → LN → GELU → Dropout(0.3) → Linear(256,4)` |

Why a frozen, cached description encoder: there are only 1,669 distinct descriptions. If the encoder encodes them one time, M5 costs approximately the same as M4, not up to 5×. Also, serving latency stays low, and the model has less capacity to memorize individual products. A fine-tuned, weight-tied description encoder is an optional ablation (`M5-ft`), only if budget remains.

Attention weights are diagnostics, not explanations.

### 6.4 Missing context

If the description is missing, or if it gives no content token after preprocessing, send the request to M4 with a warning. If the category is missing or unseen, use index 0. Do not add context that the input does not contain.

If context eligibility `E(x)` (DATA_SPEC §10) holds for less than 100% of Train rows, add `M4_E`. `M4_E` is the M4 recipe trained only on eligible rows with the same folds and inner splits. It is the matched review-only control for M5 (+9 fits for each CV regime). With 100% eligibility, M4 is the matched control.

## 7. Training, selection and budget

### 7.1 Recipe (M4, M5 and their controls)

The recipe has these parts:

- AdamW (betas 0.9/0.999, eps 1e-8, weight decay 0.01, no decay on bias/LayerNorm)
- Learning rate grid `{1e-5, 2e-5, 3e-5}`, searched independently for each backbone candidate and for M5 (the fusion head of M5 is new. If M5 uses the rate of M4 again, this can bias RQ1 against context)
- If the best rate is at an edge of the grid, also run the next rate after that edge (5e-5 above 3e-5, 5e-6 below 1e-5) for that model (edge rule, +3 fits each).
- Effective batch 16 (gradient accumulation permitted, recorded)
- Max 10 epochs
- Linear decay with 10% warmup across the optimizer steps
- Gradient clipping 1.0
- Mixed precision on CUDA for all paired runs
- Early stopping on unweighted NLL of unadjusted logits on the inner split, patience 2, restore best
- Dynamic padding
- Dataloader seeds fixed.

Screening seed: 42. Finalist seeds: {13, 42, 2026}.

### 7.2 Imbalance study (RQ2b)

All other settings are fixed, at the selected learning rate:

| ID | Loss | Definition | Tier |
|---|---|---|---|
| L0 | CE | Plain cross-entropy | Minimum |
| L1 | CE + balanced weights | `w_k = N / (4·n_k)` from the fitting partition — the authors' recipe (`class_weight="balanced"`) | Target |
| L2 | Logit adjustment | Train with `z_k + τ·log π_k` inside CE, τ = 1, `π_k` from the fitting partition. Predict with unadjusted `z_k` | Target |
| L3 | Focal | `−(1−p_y)^γ log p_y`, γ = 2, α = 1 | Extension |
| L4 | CE + bounded sqrt weights | `w_k ∝ n_k^{-1/2}`, scaled to mean 1 across classes, clipped to [0.5, 5] | Extension |

The weighted `CrossEntropyLoss(reduction="mean")` of PyTorch divides by the sum of sample weights. Thus, only relative weights are important. Weighting, focal loss and logit adjustment can distort probabilities. Thus, evaluate calibration after training. Do not assume it.

### 7.3 Selection rules (deterministic)

Selection statistic: macro-F1 of pooled out-of-fold predictions (one value for each seed), averaged across seeds when there is more than one seed. Show fold-level scores, but do not include them in the average that selects.

1. **Classical**: for each model (M1, M2, M1w, M2w, M3), select `C` on `cv5_row`. If two values of `C` have the same score, select the smaller `C`. The best classical model is the highest of these (ties: the order M1, M1w, M2, M2w, M3). Run it again, and M1c, on `cv3_row` and `gcv3_product`. Thus, C1 and RQ1 use the same folds as the neural models.
2. **Backbone screen and learning rate**: with L0, seed 42, on `cv3_row`, run M4-P, M4-V and M4-B on the learning-rate grid. PhoBERT-base is the default. A challenger (ViSoBERT, BamiBERT) replaces it only if its score at its best rate is higher than the score of PhoBERT-base by more than 0.005. This is the same minimum margin that the loss study uses. If the two challengers qualify, the higher one is `B*`. If the difference between their scores is 0.005 or less, ViSoBERT wins, because of its published evidence. This rule prefers the comparable, well-documented default, and it prevents a backbone change that only noise in a one-seed screen causes. From this step, M4 means M4 on `B*`. M5 is built on `B*` and searches its own rate. The non-selected candidates keep their screen results. Each gets one seed-42 Train refit for an exploratory Test comparison (§10.1). For each rate choice, select the highest score, and the smaller rate if there is a tie.
3. **Seed variation first**: run M4 with L0 at seeds 13 and 2026 on `cv3_row`. `SD_L0` is the standard deviation of the three seed-level pooled macro-F1 values.
4. **Loss**: run each Target candidate (L1, L2) with seed 42. Compare each candidate with L0 (seed 42) on the same rows. A candidate is eligible if its SPAM-1 F1 and its SPAM-2 F1 are each not more than 0.05 below those of L0. The best eligible candidate replaces L0 only if its macro-F1 is higher than that of L0 (seed 42) by more than `max(0.005, SD_L0)`. If not, L0 stays. If a loss replaces L0, run M4 seeds 13 and 2026 again with it (6 contingent fits). M5 uses the selected loss. Keep the results of each candidate, also of the failed candidates.
5. **Final epochs**: calculate the value for M4 and for M5 independently. Each value is the median of the best epochs of the frozen recipe across the three seeds × three `cv3_row` folds. Round the median half-up. Then, keep the value in the range [1, 10]. A value less than 1 becomes 1. A value more than 10 becomes 10. For each non-selected backbone (exploratory refit, §10.1), use the median of the best epochs of its three seed-42 `cv3_row` folds at its selected learning rate. Use the same rounding and limits. The full-Train refit trains on all of Train, not on 60%. Thus, each epoch of the refit makes approximately 1.7× as many optimizer steps as a fold epoch. The report gives this standard carry-over as a limitation.
6. **Seed**: production seed 42, fixed in advance. Do not pick the best seed. Do not use ensembles. An average of three seeds makes CPU latency three times larger, for a gain that the protocol cannot separate from seed variation. Also, it makes it harder to keep the evaluated model and the served model identical.

### 7.4 M5 promotion to runtime

Promote M5 to the runtime bundle only if, before the team uses Dev, M5 has all these results:

- Its seed-averaged pooled macro-F1 is higher than that of M4 by ≥ 0.01 on `cv3_row` **and** on `gcv3_product`.
- On each of these two manifests, its SPAM-1 F1 and its SPAM-2 F1 are not more than 0.03 below those of M4.
- Its measured p95 CPU latency is in the SYSTEM_SPEC budget.

If not, the runtime is M4 alone, and M5 stays a research comparator evaluated at Test. These thresholds are engineering policy, not significance tests. The RQ1 answer uses the bootstrap of §12.1, not this rule.

If M5 helps only on `cv3_row`, the report concludes that the gain is consistent with product memorization.

### 7.5 Run budget

Target tier (the Minimum tier is all rows except the loss study: 80 fits):

| Block | Fits |
|---|---:|
| M4 backbone screen (M4-P, M4-V, M4-B × 3 rates × 3 folds, seed 42) | 27 |
| M4 seeds 13, 2026 with L0 (× 3 folds) | 6 |
| M4 loss study, seed 42 (L1, L2 × 3 folds) | 6 |
| M4 on `gcv3_product` (3 seeds × 3 folds) | 9 |
| M5 learning rate on `cv3_row` (3 rates × 3 folds, seed 42) | 9 |
| M5 seeds 13, 2026 on `cv3_row` (× 3 folds) | 6 |
| M5 on `gcv3_product` (3 seeds × 3 folds) | 9 |
| M5 shuffled-description control on `cv3_row`, seeds 13 and 2026 (× 3 folds) | 6 |
| Final Train refits: M4 and M5 × 3 seeds | 6 |
| Final Train refits of the two non-selected backbones, seed 42 | 2 |
| **Total ReviewGuard neural fits (Target)** | **86** |

Contingent fits:

- +3 for each model if the edge rule of §7.1 applies
- +6 if a loss replaces L0 (§7.3)
- +9 for each CV regime for `M4_E` (§6.4).

Extension: R1 (3 seeds), L3/L4 (6), the M5 controls category-only, description-only and no-copy-signal (9), `M5-ft`.

Classical: approximately 100 CPU fits in total (5 models × 3 values of `C` × 5 folds on `cv5_row`, the selected `C` on `gcv5_product`, the best classical model and M1c on the two 3-fold manifests). Each fit takes minutes.

ReviewInsight adds 11 small neural fits (I2, §16.7). Thus, the Target project total is **97** neural fits.

Before you commit to this budget, measure the time of one fold-epoch of each backbone and of M5 on the Kaggle GPU. Then, compare `Σ fits × mean epochs × epoch time` with the weekly quota (users report approximately 30 GPU hours/week, and Kaggle publishes no fixed number). Reviews are short. Thus, we expect a base-size fold fit to take minutes, not hours. Measure this before you use it. If the time is not sufficient, cut in this sequence:

1. L2
2. L1 (this cuts the full loss study, as in PROJECT_SPEC §5)
3. M4-B from the screen
4. The edge-rule runs.

Do not cut these items, because they answer RQ1:

- M5 with its learning-rate grid
- M4 and M5 on `gcv3_product` with three seeds
- The seeds 13 and 2026 of M4
- The shuffled control.

Record each cut. Kaggle sessions stop after 12 hours. Thus, checkpoint each epoch, and make runs resumable.

### 7.6 Shuffled-description control

Permute descriptions between Train product groups of the same category (fixed seed 42). Keep the labels and the reviews. The procedure is deterministic, and no product keeps its own description:

1. The canonical description of each group is its most frequent normalized description (ties: first row in file order).
2. In each category, sort the groups by group label. Shuffle this list with `numpy.random.default_rng(42)` (process the categories in sorted order with one generator).
3. Give each row of a group the canonical description of the next group in the shuffled list (cyclic shift by one).
4. A category with a single group keeps its descriptions. The report counts these categories.
5. Then, **calculate the copy signal `s` again against the shuffled description**. If you do not, the correct description leaks back through `s`.

Pre-registered criterion: on `cv3_row`, with seeds 13 and 2026 for the two models (the seeds that the team did not use for a rate choice, with predictions averaged across the two seeds). The team can claim that description content helps only if the 95% paired product-cluster bootstrap interval (§12.1) of macro-F1(M5) − macro-F1(M5 shuffled) is above 0. If not, the report attributes each M5 gain to category or product priors.

## 8. Calibration (RQ3a)

After the freeze, do these steps for M4 and M5, seed 42, also if M5 is not promoted. Also do them for the license-fallback model of DATA_SPEC §11, if the team recorded one at G2. Seeds 13 and 2026 report only raw metrics:

1. Run the model one time on Dev in fp32 (all 1,589 rows, M5 on eligible rows). Keep the logits and the uncalibrated metrics.
2. Fit one scalar temperature `T = exp(t)` that minimizes the multiclass NLL on these logits. Use a bounded scalar optimizer on `t ∈ [log 0.05, log 20]` (`xatol ≤ 1e-6`).
3. The fit is valid if the optimizer converged, `t` is more than 1e-4 from each bound, and Dev NLL at `T` ≤ NLL at `T = 1`. If the fit is not valid, use `T = 1` and set `calibration.applied = false`.
4. Calculate NLL from logits with log-sum-exp. Metrics that use probabilities clip at 1e-12.

`ECE15`: 15 equal-width bins `[b/15, (b+1)/15)`, last bin closed. Skip empty bins. Weight the gaps by bin count. `ECE15_top` uses top-class confidence vs correctness. `ECE15_q` uses `q` vs the any-spam outcome.

Report reliability diagrams for Dev and Test. The Dev diagram is in-sample after `T` is fitted on Dev, and it must have a label that tells the reader this.

A positive temperature keeps the argmax, but it changes `q` and can add or remove the `MIXED_EVIDENCE` state. Temperature scaling does not correct class-specific bias or shift to new shops, years or platforms. Tell the reader this in the report and in the UI.

## 9. Design freeze (gate G2)

There are two freezes. The team records each freeze with a commit hash.

- **G2a (week 8), rules and ReviewInsight.** This freeze includes:
  - The ReviewInsight models, lexicon file, thresholds, clause rules and runtime choice (§16)
  - `routing_v1`, `relevance_v1` with `product_types_v1.yaml` and its runtime mode, `aggregate_v1` with `m_min`
  - The end-to-end policies, references and metrics (§17).

  After G2a, the team can label the VietTrust-Eval and VietTrust-Swap test items.
- **G2 (week 10), ReviewGuard.** This freeze includes:
  - The M5 promotion decision (§7.4)
  - The license-fallback model (DATA_SPEC §11), if the ViSoBERT license is unconfirmed and `B*` is ViSoBERT
  - Preprocessing and segmenter versions, fold manifests, backbone revision, architectures
  - Loss and all hyperparameters, `final_epochs`, window policy
  - Calibration method, explanation method, API semantics
  - The Test registry (§10.1), the robustness transforms (§11), the bootstrap and testing plan (§12).

  After the freeze, a design change must not use Dev or Test observations in the same cycle. If a new design is necessary, identify Dev/Test as consumed, and describe the new cycle honestly.

## 10. Final evaluation (gates G3–G4)

### 10.1 Registry

The registry has these models:

- M0
- M1, M1w, M2, M2w and M3 at their selected `C`
- M1c
- M4 on `B*` (seeds 13/42/2026, runtime seed 42)
- The two non-selected backbone candidates (seed 42, exploratory)
- M5 (seeds 13/42/2026)
- R1 (3 seeds), only if the team did the Extension.

Refit each model on the full `P_bench` Train for its fixed `final_epochs` (classical models: one fit). R1 is different: it uses the protocol of the authors.

ReviewInsight: the majority-pair baseline, I0, I1 and I2 on its selected backbone (seeds 13/42/2026, runtime seed 42), all as selected on UIT-ViSD4SA Dev (§16). End-to-end: policies P0, P_rand, P1, P*, and P1+R, P1+R* if the team built MatchGate (P2 only if the team did the Extension) (§17.1).

### 10.2 Test event

The Test event covers four held-out sets, each one time:

- ViSpamReviews Test (ReviewGuard)
- UIT-ViSD4SA Test (ReviewInsight)
- VietTrust-Eval test with VietTrust-Swap test (ReviewInsight in-domain, MatchGate and the end-to-end policies, §17)
- VietTrust-Live, if collected (runtime ReviewGuard only, RQ3c, DATA_SPEC §15), read with the VietTrust-Anchor decomposition of DATA_SPEC §15.4.

Run each registered model one time on Test in fp32 (no autocast, so CPU serving can reproduce it). Keep the probabilities and labels one time. Calculate each metric from the recorded predictions. Report raw and calibrated metrics for M4/M5.

You can plot again from recorded predictions. Do not train again, set new thresholds or select again. Then, evaluate the registered secondary slices:

- The 11 `P_raw`-only Test rows (DATA_SPEC §5.2)
- Robustness transforms
- Platform/category/length breakdowns
- The 28 Test rows from products unseen in Train (descriptive only: too small for conclusions).

### 10.3 What the runtime ships

The runtime ships the seed-42 model(s) and temperature(s) evaluated in the Test event, and no other model. A subsequent Train+Dev refit is a different, unevaluated model, and it is out of scope.

## 11. Robustness study (RQ3b)

These transforms are frozen before Test. Apply them with fixed seeds to Test reviews:

| Transform | Definition | Intensity |
|---|---|---|
| No diacritics | Remove tone marks and vowel diacritics (ă, â → a · ê → e · ô, ơ → o · ư → u), map đ → d, keep case | Each character |
| Teencode | Replace common words with teencode forms from a frozen dictionary ("không"→"ko", "được"→"dc", "quá"→"wa", …) | Each matching word |
| Repeated characters | Lengthen the final vowel of 10% of words by 2 characters. Applied only to gold-`NO-SPAM` rows and reported independently (`NO-SPAM` recall), because long character runs are a `SPAM-3` cue and the transform can change other labels | 10% of words |
| Spacing/punctuation | Remove spaces after punctuation. Double 10% of punctuation marks | As stated |

Before the freeze, a person does a spot check of 50 transformed examples for each transform (on Train). Reject each transform that can change the label. Report the macro-F1 decrease for each transform for M2, M4 and M5. Also report it (exploratory) for the two non-selected backbones, because a social-media vocabulary can be more robust to missing diacritics and teencode. Do not add emoji insertion, because emoji floods define SPAM-3.

## 12. Statistical reporting

### 12.1 Rules

- CV: mean ± SD across folds × seeds, plus the pooled-OOF selector. Describe the variability. Do not use t-tests across correlated folds.
- Test: paired **product-cluster bootstrap** (resample products with replacement, keep all their Test rows), 2,000 replicates, seed 2026, percentile 95% intervals for Δmacro-F1. Flag the replicates that do not contain a class. If fewer than 1,900 replicates are valid, report `not_estimable`.
- Pre-registered primary comparisons:
  - **C1**: M4 (on `B*`) vs best classical (Test)
  - **C2**: M5 vs M4 (Test, plus the CV analysis below)
  - **C3**: selected loss vs L0 (CV only, §7.3)
  - **C4**: end-to-end policy P1 vs P0 and P1 vs P_rand on product-evidence contamination and pooled claim precision (§17.4).

  All other comparisons are exploratory, also `B*` vs the other backbones on Test.
- Testing plan, fixed now: the primary model in C1 and C2 is the seed-42 refit. The other seeds are secondary. For C1 and C2, use a two-sided bootstrap p-value (two times the share of replicates on the other side of 0) at α = 0.05, with Holm–Bonferroni across C1–C2. Use the words "significant" and "better" only with this rule. Report C4 only with intervals (30 products are too few for testing).
- RQ1 with cross-validation: do a paired product-cluster bootstrap (resampling product groups, 2,000 replicates, seed 2026) on pooled out-of-fold predictions averaged across seeds 13 and 2026. Bootstrap two quantities: macro-F1(M5) − macro-F1(M4) in each regime, and the difference between the gains of the two regimes. Seeds 13 and 2026 are primary, because they did not select a backbone or a learning rate. Thus, the comparison gives no selection advantage to the 9-setting screen of M4 or to the 3-rate grid of M5. The report gives the three-seed average as secondary. This bootstrap, and not the seed SD alone, decides if the data support "the gain shrinks on unseen products".
- Per-class recall: Wilson 95% interval with its support.
- Seed variation on Test: mean ± SD across the three seed refits of M4 and M5 (secondary).
- Do not claim superiority from a difference that is smaller than seed variation, if there are no supporting intervals.

### 12.2 Literature reference values

| Source | Split / population | Model | Four-class macro-F1 | Notes |
|---|---|---|---:|---|
| v1 paper | v1 split (different rows) | PhoBERT | 72.17 | Not comparable with v2 |
| v2 paper + notebook | `P_bench` Test | PhoBERT review-only | 71.56 | Single seed 42, balanced-weight CE, lr 2e-5, max length 100, Dev early stopping (patience 3) and best-Dev-loss checkpoint, pooler output |
| v2 paper + notebook | `P_bench` Test | PhoBERT + SBERT description embedding | 73.49 | Same. Description encoder trained with comment–description pairs and a softmax classification loss |
| ViSoBERT paper (EMNLP 2023, Table 4) | ViSpamReviews, the paper's own split and protocol | ViSoBERT / PhoBERT-base / PhoBERT-large / XLM-R-large | 79.06 / 76.18 / 76.88 / 76.75 | Four-class, no preprocessing. The paper does not state that the split is `P_bench`. Thus, these values give a reason for the backbone screen, and the report does not put them next to our Test numbers |
| BamiBERT paper (2026, Table 2) | Same numbers as the ViSoBERT paper for the other models | BamiBERT | 78.20 | F1 averaging not stated. Same caveat |

Recipe differences between paper and notebooks:

- Classifier epochs: 10 (paper) vs 20 (code)
- SBERT epochs: 20 (paper) vs 10 (code)
- Class weighting: not mentioned in the paper.

R1 uses the recipe of the code. The published +1.93 is a single-run difference.

In the Test confusion matrices of the notebooks, SPAM-1 F1 increased from 0.5586 to 0.6000. The cause: false positives decreased from 26 to 16, while true positives decreased from 31 to 30. Also, SPAM-2 true positives increased from 151 to 180. Seed variation alone can cause changes of this size. Thus, the report must identify the gain as unproven until the multi-seed, product-group evidence of RQ1 exists.

## 13. Error analysis

Do the error analysis on Train OOF predictions during development, and on Test after the event. It has these parts:

- Confusion pairs (especially SPAM-1↔NO-SPAM and SPAM-2↔NO-SPAM)
- Breakdown by platform, category, review length bucket, rating and copy-containment bucket
- Ten redacted examples for each major confusion
- Annotation-noise cases (DATA_SPEC §7).

Before the Test event, examples come only from Train OOF.

## 14. Explainability

- **Classical**: top positive/negative n-grams for each class from M1 coefficients. LightGBM gain importance for M3. SHAP only if the team uses and cites it.
- **Neural (runtime)**: whole-word mask occlusion on the review:
  1. For each retained word unit (§6.0), replace all its subword IDs with the mask token of the backbone (positions unchanged).
  2. Calculate the calibrated probabilities again with the same temperature.
  3. Attribution = original target probability − occluded target probability.

  Target: `p_NO` for `NO_SPAM_TOP`, the predicted class for `SPAM_TOP`, `q` for `MIXED_EVIDENCE`. The `NO-SPAM` effect is the negative of the `q` effect, and the output does not list it again. Evaluate a maximum of 128 words in batches. If there are more words, return `partial` with counts. Return a maximum of 5 positive and 5 negative words. M5 caches description windows during occlusion, but it calculates attention and fusion again for each masked review.
- Attributions refer to word-unit positions in the normalized review returned as `display_text` (segmented for PhoBERT, and the UI shows underscores as spaces), not to raw character offsets (D-11).
- Wording: "từ ảnh hưởng đến dự đoán của mô hình". Do not use "lý do người viết spam".

## 15. Run records and reproducibility

Each run keeps these items:

- Run ID, model ID, manifest name and hash, fold, seed
- Dataset file hashes, preprocessing and segmenter versions, backbone revision
- Full config, loss, learning rate, epochs run and best epoch
- Metrics (pooled and for each fold)
- Runtime, GPU type, library versions (lock file), code commit.

Predictions and logits are private artifacts. Seeded CUDA runs are not bitwise reproducible across hardware. Thus, record the device.

## 16. ReviewInsight: aspect × sentiment

### 16.1 Task and labels

Labels: the 30 pairs `ASPECT#POLARITY` of UIT-ViSD4SA (10 aspects × positive/neutral/negative, DATA_SPEC §13.2). Comment-level gold `Y_i` = the set of span tags of comment `i`. A comment with no spans has `Y_i = ∅`. The task is multi-label: 30 independent binary decisions. Thus, a review can have `BATTERY#POSITIVE` and `BATTERY#NEGATIVE` together, as 515 Train comments have. Each predicted pair also gets one **evidence clause** (§16.4).

### 16.2 Partitions

| Set | Permitted use |
|---|---|
| UIT-ViSD4SA Train (7,785) | Fitting. Building the I0 lexicon |
| UIT-ViSD4SA Dev (1,112) | All ReviewInsight selection: learning rate, `C`, threshold, epochs (it is the benchmark's validation split) |
| UIT-ViSD4SA Test (2,225) | One time, in the Test event |
| VietTrust-Eval dev (84 reviews) | Runtime model choice (§16.6). Free examination |
| VietTrust-Eval test (302 reviews) | One time, in the Test event |

ReviewInsight does not use ViSpamReviews labels as inputs or training targets. The runtime choice of §16.6 uses them only to select the gold-NO-SPAM reviews. ReviewGuard does not use UIT-ViSD4SA or the aspect annotations of VietTrust-Eval for training, selection or tuning. VietTrust-Eval rows are ViSpamReviews Train rows. Thus, the ReviewGuard predictions on them are only product-group out-of-fold predictions (§17.2).

### 16.3 Models

| ID | Model | Training data | Role |
|---|---|---|---|
| IB | Majority pair: predict `GENERAL#POSITIVE` (the most frequent Train pair) for each comment. Evidence = the full review | None | Trivial baseline: shows how much a model adds |
| I0 | Lexicon + rules: aspect terms and polarity terms with negation, applied to each clause | Lexicon mined from UIT-ViSD4SA Train spans, then reviewed item by item with recorded decisions | Transparent floor, no GPU |
| I1 | TF-IDF word(1–2) + char_wb(3–5), as in M1 → 30 one-vs-rest Logistic Regressions | UIT-ViSD4SA Train | Classical baseline |
| I2 | Pretrained encoder (PhoBERT-base, ViSoBERT or BamiBERT, selected on Dev) → masked mean pooling → Dropout(0.1) → Linear(768, 30), sigmoid outputs | UIT-ViSD4SA Train | Neural model |

**I0 lexicon (`lexicon_v1`).** On segmented Train text:

- An aspect term is a word or word bigram that occurs inside spans of aspect `a` a minimum of 20 times. Its in-span precision for `a` must also be ≥ 0.6.
- Mine polarity terms in the same way, for each polarity.
- Review both lists item by item (remove names, numbers, store names). Record each keep/drop decision and reason. Keep the reviewed resource in `configs/insight/lexicon_v1.yaml` with its hash. Recorded review decisions and Dev validation satisfy B07 under D-70; no separate personal-signature gate applies.
- Edits can use only UIT-ViSD4SA Train and Dev. Do not use VietTrust-Eval, which selects the runtime model (§16.6). Each edit gets a new version and hash. The final version is frozen at G2a.

Rule for each clause, on the segmented text of the clause (D-49):

- An aspect term identifies the aspect.
- A polarity term `w` is a word or a word bigram of the mined polarity lists. Each `w` has a value: +1 (positive), −1 (negative) or 0 (neutral).
- Matching: read the clause from left to right. If a bigram term and a word term start at the same token, use the bigram term. Each token is in a maximum of one matched term. Thus, if two bigram terms have a common token, the left bigram term wins.
- Negators: `không, chẳng, chả, chưa, ko, hông`, and `k` only as a standalone token that does not come after a digit, because "500k" means thousand. A token is a negator only if the full token (NFC, lowercase) is equal to an item of this list. Thus, joined tokens such as `không_khí` or `chẳng_hạn` are not negators. In the two-token sequences `không những`, `chẳng những` and `không chỉ` ("not only"), the first token is not a negator. A negator inside a matched term is part of that term, and it is not in a negation window.
- The negation window of `w` contains a maximum of three tokens immediately before the first token of `w`, in the same clause. Count only tokens that contain a letter or a digit. The window stops at the last token of the nearest matched term before `w`. Thus, a negator acts only on the first matched term after it.
- If the window contains an odd number of negators, the value of `w` changes sign. If the number is even, the value does not change. A value of 0 stays 0.
- A negator after `w` does not change `w` (for example, the question word in "tốt không?").
- Polarity = the sign of the sum of the values in the clause. Zero → neutral.
- A negator alone is not a polarity term. In the itemwise lexicon review, remove each one-word negator from the mined polarity lists. Keep the bigram terms that contain a negator (for example `không ổn`) with their mined value.

Examples of the rule. In the two tables, each syllable is one token. The tables give the expected output of the rule, not the gold sentiment. The unit tests of `apply_i0` use the examples of the two tables. In the first table, `tốt`, `đẹp` and `bền` are positive word terms, and there are no other polarity terms:

| Clause | Values after negation | Expected rule output |
|---|---|---|
| `pin không tốt` | `tốt` −1 | negative |
| `không được tốt lắm` | `tốt` −1 | negative |
| `không phải không tốt` | `tốt` +1 (two negators) | positive |
| `không đẹp không bền` | `đẹp` −1, `bền` −1 (the window of `bền` stops at `đẹp`) | negative |
| `không có màu nào đẹp` | `đẹp` +1 (`không` is not in the three-token window) | positive |
| `không những tốt` | `tốt` +1 (`không những` means "not only") | positive |
| `không :( tốt` | `tốt` −1 (`:(` does not count as a token) | negative |
| `có tốt không` | `tốt` +1 (the negator comes after `tốt`) | positive |

Two rows show known limits of I0:

- `không có màu nào đẹp`: a reader understands this clause as negative. I0 gives positive, because the negator is more than three tokens before `đẹp`.
- `có tốt không`: a reader understands this clause as a question, not as praise. I0 gives positive, because I0 uses only the negators before a polarity term.

The rule does not change for these examples (D-49).

Examples with bigram terms. Here the polarity terms are `tốt` +1, `rất tốt` +1, `tốt quá` +1, `đáng tiền` +1, `ổn` +1 and `không ổn` −1:

| Clause | Values after negation | Expected rule output |
|---|---|---|
| `không đáng tiền` | `đáng tiền` −1 (the window starts before `đáng`) | negative |
| `pin rất tốt` | `rất tốt` +1 (`tốt` is not a second term) | positive |
| `rất tốt quá` | `rất tốt` +1 (the left bigram term wins, and `tốt quá` does not match) | positive |
| `không ổn` | `không ổn` −1 (the negator is part of the term) | negative |
| `không phải không ổn` | `không ổn` +1 (one negator in the window: the first `không`) | positive |

**I1.** Fit the vectorizers only on Train. `LogisticRegression(C ∈ {0.5, 1, 2}, solver="liblinear")` for each label, with `C` shared across labels. Select `C` and the threshold `τ` below **jointly** on Dev: the pair with the highest pair micro-F1 (ties → smaller `C`, then `τ = 0.5`). Select the backbone, learning rate and `τ` of I2 in the same way (tie rule in **I2** below).

**I2.** Preprocessing, tokenizer and length policy of its backbone (§6.0, §6.1). Loss: `BCEWithLogitsLoss` (mean across the 30 labels). AdamW as in §7.1, with learning rate grid `{2e-5, 3e-5, 5e-5}`, batch 16, max 10 epochs, linear decay with 10% warmup, early stopping on Dev BCE (patience 2, restore best). **Backbone screen:** the three backbones of §6.0 × the grid at seed 42. Select the backbone, rate and threshold `τ` with the best Dev pair micro-F1 jointly (ties, a difference of 0.002 or less → order PhoBERT, ViSoBERT, BamiBERT, then the smaller rate, then `τ = 0.5`). This selection does not depend on `B*`, because aspect detection is a different task (BamiBERT reports the best aspect-sentiment scores, and ViSoBERT the best spam scores). Seeds 13 and 2026 for the selected configuration (same backbone, rate and `τ`).

**Threshold.** For I1 and I2, select one global threshold `τ ∈ {0.3, 0.4, 0.5}` on Dev by pair micro-F1. Select it jointly with `C` (I1) or with the backbone and rate (I2), as above. Do not use a different threshold for each label (`STORAGE` has too few positives).

### 16.4 Evidence clauses

Clause segmentation (`clauses_v1`) operates on the step-3 text of DATA_SPEC §9.1. It keeps a map from normalized to raw character offsets, including entity decoding. Thus, each clause also has raw-text offsets. Unit tests use HTML entities, NFD and multi-space input. The rules are:

- Split at `. ! ? ; ,` and at line breaks, and before the whole words `nhưng`, `tuy nhiên`, `mà`, `song`.
- Drop clauses with no letter.

For each predicted pair, the evidence clause is the clause with the highest score for that pair when the model scores each clause alone (I0: the first clause with a rule that produced the pair). A one-clause review is its own evidence.

**Evidence hit.** On UIT-ViSD4SA Test and VietTrust-Eval test, a correctly predicted pair has an evidence hit if these two conditions are true:

- Its clause (mapped back to raw-text offsets) and a gold span with the same tag have an overlap.
- The length of the overlap is a minimum of half the length of the shorter item (the clause or the span).

Report the hit rate on correctly predicted pairs. Skip spans with invalid offsets (DATA_SPEC §13.4).

### 16.5 Metrics

- **Primary:** pair micro-F1 on all 30 labels and all comments.
- Other metrics:
  - Pair macro-F1 on the 30 labels (`zero_division=0`)
  - Aspect-detection micro- and macro-F1 on the 10 aspects (a predicted aspect counts if the model predicts one or more of its polarities)
  - Polarity-set exact match on correctly detected aspects (polarity is a set, because an aspect can have two)
  - Per-aspect precision/recall/F1 with supports
  - Evidence hit rate.
- Score VietTrust-Eval test on its 214 gold-NO-SPAM reviews (primary for RQ4, so that domain shift does not mix with spam content) and on all 302 reviews (secondary).
- The decrease from UIT-ViSD4SA Test to VietTrust-Eval mixes domain shift with a different annotator team and a different label mix. Thus, RQ4 also reports these values:
  - Per-aspect F1
  - Pair micro-F1 without `GENERAL`
  - The annotators' own pair F1 against UIT gold from the calibration round (DATA_SPEC §14.3), as a human reference point. This is not an upper bound: a model trained on UIT-ViSD4SA can agree more with its gold than a different annotator team.
- Report the evidence hit rate by number of clauses (1, 2–3, ≥ 4), next to the full-review baseline IB, because a one-clause review is its own evidence.
- Uncertainty: 95% bootstrap intervals (2,000 replicates, seed 2026) resampling comments for UIT-ViSD4SA and products for VietTrust-Eval.
- Literature: the UIT-ViSD4SA paper reports span-detection scores, and the UIT-ViSFD paper reports scores on overlapping texts in other splits. These scores are not comparable with these comment-level metrics. Thus, the report puts no literature number next to ours.

### 16.6 Runtime choice

Before the team scores a Test set, let `F` = pair micro-F1 on VietTrust-Eval dev (gold-NO-SPAM reviews):

1. `simple` = I1 if `F(I1) ≥ F(I0)`. If not, `simple` = I0.
2. Ship I2 if `F(I2) − F(simple) ≥ 0.02` **and** I2 is in the memory and latency budget (SYSTEM_SPEC §7). If not, ship `simple`.

With 10 products, there is much random noise in the difference. Report its product-bootstrap interval next to the decision. The 0.02 margin is engineering policy, not a significance test. Record the choice in `reproducibility/decisions.md`.

### 16.7 Budget

I2: 3 backbones × 3 learning rates × seed 42 + 2 extra seeds = **11** neural fits (approximately 7,800 short comments each). We expect each fit to take much less than an hour on a Kaggle GPU. Measure this first. I1: 3 CPU fits. I0: none. If the time is not sufficient, cut in this sequence:

1. The I2 extra seeds
2. The screen, to one backbone (PhoBERT-base, or `B*` if the team selected it before)
3. All of I2 (ship I1).

Then, IB, I0 and I1 answer RQ4.

## 17. Routing, aggregation and end-to-end evaluation

### 17.1 Policies

All policies use the same ReviewInsight runtime model and the same `aggregate_v1` (PROJECT_SPEC §6.3). Only the treatment of reviews is different.

| ID | Policy | Role |
|---|---|---|
| P0 | No guard: each review goes to the product bucket | Baseline: summarize all reviews |
| P_rand | Random filter: in each product, move a random subset of reviews out of the product bucket, of the same size as P1 moves there (flagged + uncertain + service), averaged across 20 seeds (seed 2026 + i, i = 0…19) | Control: keeps the effect of *which* reviews are removed apart from the effect of the removal of reviews (with `m_min = 2`, fewer reviews alone give fewer claims) |
| P1 | `routing_v1` with ReviewGuard predictions (PROJECT_SPEC §6.2) | Runtime policy |
| P2 | Soft weighting: no buckets. Each review stays in one pool with weight `w_i = p_NO(x_i)` (calibrated). Counts and supports become sums of weights. A claim is formed only with a weighted count ≥ 2. `SER&ACC` continues to form service claims. Evidence = top 3 by `w_i × score` | Research only. Extension tier. Not shown to users |
| P* | Oracle routing with the ViSpamReviews gold label (NO-SPAM → product, SPAM-2 → service, SPAM-1/SPAM-3 → flagged) | Oracle reference for a perfect guard — not a guaranteed upper bound (with predicted aspects, a guard error can raise precision in some cases), and a spam-label oracle only, not a product-match oracle |
| P1+R | P1, then MatchGate `relevance_v1` on the product bucket (PROJECT_SPEC §6.2) | Runtime policy if the gate passes the dev rule of §17.7 |
| P1+R* | P1, then gold `match_gold = MISMATCH` → `context_mismatch` | Oracle reference for a perfect match check |

Diagnostic variants P0-gold and P1-gold replace ReviewInsight predictions with the adjudicated gold aspect labels (evidence ties by input order). Thus, they keep guard errors apart from aspect errors. P*-gold reproduces the reference by construction (§17.3). Run it only as an implementation check. Do not report it as a result.

### 17.2 Guard predictions for VietTrust-Eval

VietTrust-Eval rows are ViSpamReviews Train rows. Their guard predictions are the `gcv3_product` out-of-fold predictions of the runtime ReviewGuard recipe (seed 42). For each product, the fold model that did not train on that product gives the prediction.

Keep the **unscaled** logits of the fold models when the CV runs (§7). Apply the runtime temperature `T` from §8 only after the design freeze, when `T` exists. Keep the weights of the three seed-42 `gcv3_product` fold models of M4 and M5 until the Test event. These models score the swap pairs of §17.7.

Do not use the predictions of the runtime model on these rows, because it trained on them. Score the VietTrust-Anchor rows (DATA_SPEC §16), which are also Train rows, in the same way (step (b) of DATA_SPEC §15.4). The report gives these limitations:

- The fold models train on two thirds of Train, with early stopping and not with `final_epochs`.
- `T` was fitted for the runtime model.
- These 386 rows (2.7% of Train) were part of the CV that selected the ReviewGuard recipe: a small selection effect.

### 17.3 Gold product summary

For each VietTrust-Eval product, take the reviews with the ViSpamReviews gold label NO-SPAM. Apply `aggregate_v1` to their adjudicated gold aspect labels (`SER&ACC` → service) with `m_min = 2`. The resulting set of product claims `C*` is the reference. This reference encodes the definition of a faithful summary of the project: "claims that at least two genuine product reviews make". The report gives it as a definition, not as ground truth about the product.

A second reference `C*_rel` uses the reviews with the adjudicated `match_gold` value `MATCH` (DATA_SPEC §14.3), not the spam label. Thus, the conclusion does not depend only on the ViSpamReviews labels. Report each metric against the two references.

### 17.4 Metrics

Claims are product claims (strengths and weaknesses), unless the text identifies a different type. Score service claims independently, with the same definitions, on the service section.

| Metric | Definition |
|---|---|
| Claim precision (primary, pooled) | `Σ_p |Ĉ_p ∩ C*_p| / Σ_p |Ĉ_p|` on all test products (micro-average). The per-product mean is secondary |
| Claim recall (pooled) | `Σ_p |Ĉ_p ∩ C*_p| / Σ_p |C*_p|` |
| Claim F1 | Harmonic mean of the pooled precision and recall |
| Abstention rate | Share of products with `Ĉ_p = ∅`, for each policy |
| Evidence support | Share of displayed product-claim evidence reviews with the gold label NO-SPAM **and** with gold aspect labels that contain the claimed pair |
| Product-evidence contamination | Share of displayed **product-claim** evidence reviews with the gold label SPAM-1, SPAM-2 or SPAM-3 (service-claim evidence is SPAM-2 by design, and it is not counted) |
| Coverage | Share of valid reviews in the product bucket (P2: mean weight) |

Uncertainty: product-cluster bootstrap (2,000 replicates, seed 2026) for each metric and for the paired differences P1 − P0, P1 − P_rand and P* − P1. Calculate the paired differences in precision on the products where the two policies each make a minimum of one claim. Report the abstention rates next to these differences. With 30 products, the intervals will be wide. Report them as they are.

Pre-registered comparison **C4** (H5a, intervals only):

- Comparisons: P1 vs P0 and P1 vs P_rand
- Metrics: product-evidence contamination and pooled claim precision
- Secondary metrics: claim recall and F1.

All other comparisons are exploratory, also these:

- An `m_min` sensitivity check at `m_min ∈ {1, 3}`
- Claim precision and recall, calculated independently for strengths and for weaknesses (D-31). Weaknesses can be rare, because 93.3% of Train reviews have 5 stars (DATA_SPEC §8). Thus, calculate each per-polarity value only when its pool (displayed claims for precision, reference claims for recall) has a minimum of 10 claims across the test products. If not, report only the counts.

Error analysis: list (redacted, paraphrased) the unsupported claims and their cause (guard miss, aspect error, `m_min` effect).

The report gives these interpretation limits:

- The reference uses the corpus spam labels. Thus, P* has zero contamination by construction.
- Only a small number of spam reviews have product aspects. Thus, P0 and P1 can be only a little different on 30 products.

`C*_rel` (§17.3) gives a second reference that does not depend on the spam labels.

### 17.5 Context-sensitivity probe (M5, diagnostic, Extension)

Use the `gcv3_product` scoring folds of Train (pre-Test, seed 42 models). For each NO-SPAM review, replace its description and category with those of a random product from a different category (seed 42). Record the change in `p_S3` and `q`, and the share of reviews with a decision state that changes.

By construction, this change has no effect on M4. This probe measures if M5 reacts to a product mismatch. It is not an accuracy, because ViSpamReviews has no "review about another product" label. §17.7 evaluates mismatch detection with human labels.

### 17.6 Timing

Routing, MatchGate, aggregation, `m_min`, policies and metrics are frozen at G2a. The end-to-end evaluation runs after the Test event, from recorded predictions. Do not tune after this evaluation.

### 17.7 Product-match gate (RQ5b)

MatchGate (`relevance_v1`, PROJECT_SPEC §6.2) has no learned parameters. The team builds its product-type list from Train product names outside VietTrust-Eval test. Until G2a (`insight-freeze`), the team can revise the list only on VietTrust-Eval dev (natural reviews and swap pairs). Then, the team freezes it with its hash, before it labels the first test item (§9).

Its type names are the same as those of the annotation guideline (§10 of `docs/annotation/HUONG_DAN_GAN_NHAN.md`). Gold labels: `match_gold` and the product types (DATA_SPEC §14.3, §14.6). Positive class = `MISMATCH`.

**Runtime rule (decided on dev before G2a).** The team can revise the type list only on the first 5 dev products, in the sample order of DATA_SPEC §14.2 (product indices 0–4). The last 5 dev products are indices 5–9. Then, apply the rule to the last 5 dev products, with the gate run on each item (natural reviews and swap pairs together, independently of the guard result). Ship P1+R only if all these conditions are true on these items:

- The false-rejection rate on gold-`MATCH` items is ≤ 5%.
- There are a minimum of 10 gold-`MISMATCH` swap pairs.
- Mismatch recall on these pairs is ≥ 0.30.

If not, ship P1 with the gate in `display_only` mode. The two thresholds are engineering policy, not significance tests. With approximately 40 decision items, the rule is not precise, and the reported numbers are the test numbers. Record the decision in `reproducibility/decisions.md`.

**Detection metrics** (gate run on each item, independently of the guard result, so that detection does not mix with routing):

| Metric | Set | Definition |
|---|---|---|
| Mismatch recall | VietTrust-Swap test | Share of gold-`MISMATCH` pairs marked `MISMATCH`. Also divided into different-type and same-type pairs |
| Mismatch precision | VietTrust-Swap test. VietTrust-Eval test independently | Share of items marked `MISMATCH` with gold `MISMATCH`. Do not pool across the two sets (the mismatch share of the swap set is artificial) |
| False-rejection rate | Each set independently | Share of gold-`MATCH` items marked `MISMATCH` |
| Coverage | Each set independently | Share of items not `NOT_CHECKED`. Target-type accuracy against the annotated product type (40 products) |
| Beyond the guard | VietTrust-Swap test | Share of gold-`MISMATCH` pairs that P1 alone routes out of `product`, vs P1+R |

**Guard scores for swap pairs** (one rule for each use, also for the injected stress test below):

- With the review-only runtime recipe (M4), the guard score is the out-of-fold prediction of §17.2 for the source review, unchanged. M4 does not read the product.
- If M5 is deployed, the `gcv3_product` fold model that did not train on the **source** product scores the pair. This model uses the description and category of the target product. If that model trained on the target product (source and target in different folds), flag the pair.

Also report the results without the flagged pairs.

Baseline: no gate (recall 0, false-rejection rate 0). Report natural `MISMATCH` reviews as a count, with their share of VietTrust-Eval test. If there are fewer than 10, do not calculate natural precision or recall.

**End-to-end** (exploratory, and C4 stays the only pre-registered end-to-end comparison):

1. **Natural:** P1+R and P1+R* vs P1 on the §17.4 metrics for the 30 test products. This measures what the gate costs (coverage, claim recall) and what it gains.
2. **Injected stress test:** for each test product, add as extra reviews the gold-`MISMATCH` swap pairs with that product as target (guard scores as above). Keep the reference `C*` unchanged. Run P0, P1, P1+R and P1+R*. Metrics: **wrong-product evidence share** (share of displayed evidence reviews that are injected pairs) and claim precision, with product-cluster bootstrap intervals for P1+R − P1.

Reporting rules: VietTrust-Swap results are a controlled stress test, not a prevalence estimate. A `MISMATCH` flag is not a spam label and not proof of fraud. The timing is as in §17.6. Cost: CPU only, no GPU run.
