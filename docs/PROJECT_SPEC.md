# VietTrust — Project Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Status updated:** 2026-11-10. The dataset checks, samples, Live collection and frozen fold manifests retain their recorded evidence. Both annotators met the calibration threshold. Huy confirmed that both annotators discussed their differences, completing A03. His A04 workbook was imported and validated; Minh's independent pass, dev agreement and adjudication remain pending. The Extra pools remain unlabeled development data.

We archived the early data layer in `archive/pre-rollback-e13f25d` on 2026-10-26. D05 was merged through PR #89 on 2026-11-07. Huy's Week-6 work adds B01 evaluation utilities, Train EDA, classical CV and neural/timing runners. His exported notebooks record a completed M4/PhoBERT smoke fold and five N02 timing jobs on Kaggle CUDA. D-75 records the Target budget and reported quotas. B04 now has a locally tested M1-only API slice. Group acceptance, the web application and deployment remain pending. Refer to [PROJECT_STATUS](PROJECT_STATUS.md) for local results, shared-delivery limits and gates.

Minh's B07/B08 implementation and UIT Dev results were merged through PR #90 on 2026-11-09, with passing test and documentation checks. D-77 records integration into Huy's branch. Evidence selection, runtime selection, group gates and Test retain their registered conditions.

## 0. Names

Local B04 update, 2026-11-14: Minh selected the C_none artifact for API trials under D-84. The [B04 record](../reproducibility/b04/README.md) identifies this uncalibrated model. This choice changes no benchmark result, final runtime rule or group gate.

| Name | What it is |
|---|---|
| **VietTrust** | The product: a Vietnamese product-review analysis system. After it filters spam and off-topic reviews, it summarizes the reviews of a product into evidence-backed strengths and weaknesses |
| `reviewtrust-vn`, package `reviewtrust` | Repository and Python package (names kept from v2, decision D-12) |
| **ReviewGuard** | Module 1, the core ML study: four-class spam classification on ViSpamReviews that reads the review **together with its product context** (model ladder M0–M5, R1) |
| **ContextTrust** | Model M5 of ReviewGuard and the primary ML contribution of the project: review + product description + category, on the backbone that the screen of ML_SPEC §7.3 selects |
| **Router** (`routing_v1`) | Deterministic rules that send each review to the product, service, flagged or uncertain bucket (§6.2) |
| **MatchGate** (`relevance_v1`) | Deterministic product–review match check on the product bucket. It moves reviews that clearly concern a different product to the `context_mismatch` bucket (§6.2) |
| **ReviewInsight** | Module 2: aspect × sentiment analysis with evidence clauses (model ladder I0–I2, trained on UIT-ViSD4SA) |
| **Aggregator** (`aggregate_v1`) | Deterministic rules that turn routed, analyzed reviews into a product report (§6.3) |
| **VietTrust-Eval** | Team-annotated in-domain evaluation set (DATA_SPEC §14) |
| **VietTrust-Swap** | Reviews of VietTrust-Eval, each paired again with a different product and labeled for product match. A stress test for MatchGate (DATA_SPEC §14.6) |
| **VietTrust-Live** | Small set of recent public marketplace reviews that the team collects and labels, for an out-of-time check and the demo (DATA_SPEC §15) |
| **VietTrust-Anchor** | ViSpamReviews Train rows that the team labels in the VietTrust-Live pass. They show which part of a shift is annotator shift and which part is temporal shift (DATA_SPEC §16) |

## 1. Problem

Vietnamese shoppers use product reviews to make decisions. But a product page mixes very different texts:

- Opinions of buyers about the product
- Comments only about the seller or delivery
- Template praise
- Text copied from the product page
- Random characters
- Advertisements.

Star averages and positive/negative counts use all these texts equally. They also mix product quality with service quality. A shopper who wants to know "is the battery good, is the microphone weak?" must read all the reviews.

VietTrust takes one product (name, category, optional description) and its reviews. It returns a **product report** with these parts:

- Strengths and weaknesses for each aspect, each with the reviews that state it as evidence
- Service comments in a different section
- Counts of the reviews that were set aside, and the causes
- Warnings when there is only a small quantity of evidence.

VietTrust does not make a claim that no review supports.

The ML core is **ReviewGuard**, which learns the ViSpamReviews annotation scheme. In the v2 paper benchmark, 26.4% of reviews (5,236 of 19,836) have one of the three spam labels. Thus, filtering is important for all summaries. ReviewGuard must operate correctly with these problems of Vietnamese user text:

- Missing diacritics
- Teencode
- Emoji floods
- Word segmentation
- Very short reviews
- A rare, important class.

Then, **ReviewInsight** finds which aspects each kept review is about, and with which polarity.

The proposal and the report must cite the sources of their market and legal context (REFERENCES §4, items 23–24). This specification adds no other market figures.

## 2. Users and value

| Persona | Need | What VietTrust gives |
|---|---|---|
| **Shopper (primary)** | Understand a product's strengths and weaknesses from many reviews without being misled by spam, off-topic or service-only reviews | Product report: pros/cons for each aspect with evidence reviews, service section, filter statistics, warnings |
| Moderator / seller support (secondary) | Triage single reviews or many reviews | Single-review check with probabilities and word attributions. CSV batch sorted by `P(ANY-SPAM)` (Extension) |
| Analyst / researcher (secondary) | Study Vietnamese review spam and aspect opinions | Model cards, per-class metrics, error analysis, reproducible code |

These are proposed personas. The team did not do a user study. Thus, the report must not claim a measured user benefit.

## 3. Tasks and outputs

### 3.1 Primary output: the product report

The input has these parts:

- Product name (optional)
- Category (optional, one of the 12 dataset categories or unknown)
- Description (optional)
- 1–100 reviews.

The user types or pastes the reviews, or the app reads them from a CSV. When the import feature is enabled (Target, SYSTEM_SPEC §3.6), the app can also import them from a product page through the public interface of the marketplace. The output is the report specified in §6 and SYSTEM_SPEC §3.8. The report is a summary **of the submitted reviews**. It is not a quality test of the product.

### 3.2 T1 — ReviewGuard (primary ML task)

ReviewGuard does four-class classification into `NO-SPAM`, `SPAM-1`, `SPAM-2` and `SPAM-3`, with the label definitions in [DATA_SPEC §4](DATA_SPEC.md#4-labels). The primary metric is standard macro-F1, the mean of the four per-class F1 scores ([ML_SPEC §1](ML_SPEC.md#1-metrics)).

Secondary research view: for AP, ROC-AUC and binary calibration, put the three spam types into one type, `ANY-SPAM`. Production does not use a second binary model.

These outputs come from the one calibrated distribution `p = [p_NO, p_S1, p_S2, p_S3]`:

- `spam_probability = q = 1 − p_NO`
- `predicted_class = argmax(p)`. If two or more classes have the same probability, the fixed label order selects the class.
- `decision_state`, as specified in §6.1.

The "ReviewTrust Score" of v1.3.0 is removed (D-07). v3 also adds no numeric trust, product or star score (D-17).

### 3.3 T2 — ReviewInsight

ReviewInsight does comment-level aspect × sentiment detection. For each review, it finds the set of `ASPECT#POLARITY` pairs from the ten UIT-ViSD4SA aspects and the three polarities (30 binary labels). A review can have two polarities for one aspect. ReviewInsight also gives one evidence clause for each predicted pair. The primary metric is pair micro-F1 ([ML_SPEC §16](ML_SPEC.md#16-reviewinsight-aspect--sentiment)).

### 3.4 T3 — Routing, product match and aggregation

T3 uses deterministic, versioned rules with no learned parameters (§6.2, §6.3). The evaluation compares them end to end with human annotation ([ML_SPEC §17](ML_SPEC.md#17-routing-aggregation-and-end-to-end-evaluation)). T3 includes **MatchGate** (`relevance_v1`). A fluent review about a different product does not always have one of the four spam labels. Also, `p_NO` measures the ViSpamReviews scheme, not product match. Thus, the match check is an explicit step of its own, with its own labels and metrics (ML_SPEC §17.7).

## 4. Research questions and hypotheses

There are five questions, each with sub-hypotheses. The proposal uses the same numbering.

| RQ | Question | Hypotheses | Evidence |
|---|---|---|---|
| RQ1 | Does product context (description, category) help ReviewGuard when product memorization is controlled? | H1: M5 is better than M4 on row CV, the gain decreases or becomes zero on product-group CV, and the correct descriptions are better than shuffled descriptions | M5 vs M4 with the two CV regimes and a paired product-cluster bootstrap. Shuffled-description control. The cheap context control M1c. Test (C2) |
| RQ2 | Which models are the best: classical models or pretrained encoders, which Vietnamese backbone, and which imbalance treatment helps the rare spam classes? | H2a: on macro-F1, M4 on the selected backbone is better than the best classical model (M1–M3 and the class-weighted M1w/M2w). H2b: balanced class weights or logit adjustment increase SPAM-1 and SPAM-2 F1, compared with plain cross-entropy, by more than the seed variation of M4. H2c (exploratory): with the project protocol, a backbone pre-trained on social-media text (ViSoBERT) or the newer BamiBERT is better than PhoBERT-base | Backbone screen of PhoBERT-base, ViSoBERT and BamiBERT. M0–M3, M1w/M2w and M4 on row CV, product-group CV and Test (comparison C1). Loss study (C3) ([ML_SPEC §7](ML_SPEC.md#7-training-selection-and-budget)) |
| RQ3 | Is the reliability of the predictions sufficient to show them to users? | H3a: temperature scaling lowers Test NLL and ECE (it cannot change the predicted class, thus the study does not test accuracy). H3b: of all the noise transforms, the removal of diacritics causes the largest macro-F1 decrease. H3c: macro-F1 is lower on recent marketplace reviews (VietTrust-Live) than on the 2021-era Test set | Dev-fitted temperature and Test reliability ([ML_SPEC §8](ML_SPEC.md#8-calibration-rq3a)). Label-preserving perturbations (§11). VietTrust-Live ([DATA_SPEC §15](DATA_SPEC.md#15-recent-review-set-viettrust-live)), read with the VietTrust-Anchor decomposition ([DATA_SPEC §16](DATA_SPEC.md#16-annotator-shift-anchor-viettrust-anchor)) |
| RQ4 | How well does aspect analysis learned on smartphone feedback transfer to marketplace reviews? | H4: the fine-tuned encoder (I2) is better than TF-IDF (I1), the lexicon (I0) and the majority-pair baseline. Each model has a lower F1 on the gold-NO-SPAM reviews of VietTrust-Eval test than on UIT-ViSD4SA Test | I0–I2 on UIT-ViSD4SA Test and VietTrust-Eval test, with the annotators' own F1 against UIT gold as a human reference point, not a ceiling ([ML_SPEC §16](ML_SPEC.md#16-reviewinsight-aspect--sentiment)) |
| RQ5 | Does filtering make product reports more faithful? (a) spam routing, (b) the product-match check | H5a: P1 lowers product-evidence contamination and increases claim precision, compared with P0 and with a random filter that removes the same share of reviews (P_rand). Claim recall cannot increase (the claims of P1 are a subset of the claims of P0). Thus, the question is if the precision gain is larger than the recall loss. H5b: on VietTrust-Swap, MatchGate flags gold-MISMATCH pairs that P1 keeps, most of them pairs of different product types, while false rejections of gold-MATCH reviews stay rare | Policies P0, P_rand, P1, P* (and P1+R, P1+R*) on VietTrust-Eval test and VietTrust-Swap test ([ML_SPEC §17](ML_SPEC.md#17-routing-aggregation-and-end-to-end-evaluation)) |

Hypotheses are predictions to test, not promised results. A negative answer that the team reports honestly is a valid result. The reproduction of the recipe of the authors (R1) is an Extension item (§5). R1 asks if the recipe gets approximately 71.56 across seeds, and if the published +1.93 context gain is larger than the seed variation. The report gives R1 only if the team does it.

## 5. Scope

| Tier | Contains | Answers |
|---|---|---|
| **Minimum** (must ship. This tier alone meets the course requirements) | Data audits. Train EDA. ReviewGuard M0–M3, M1w/M2w, M1c, the backbone screen, M4 and **M5 with its own learning-rate grid, product-group CV and the shuffled-description control** with one Test event. ReviewInsight I0, I1 and the majority-pair baseline. VietTrust-Eval annotated. `routing_v1` + `aggregate_v1`. End-to-end P0, P_rand, P1 and the oracle P*. Product report page, single-review page and REST API deployed publicly. The five deliverables | RQ1, RQ2a, RQ2c, RQ4 (I0/I1), RQ5a |
| **Target** (this plan) | Minimum + loss study L1, L2. Calibration. Robustness. VietTrust-Live collection, its spam labels with the VietTrust-Anchor sample, and the product-page import in the app. I2. MatchGate with VietTrust-Swap. Word explanations | RQ2b, RQ3, RQ4 (I2), RQ5b |
| **Extension** (only after each Target item is done) | R1 reproduction. P2 soft weighting. Losses L3 (focal) and L4 (bounded square-root weights). M5 controls category-only, description-only and no-copy-signal. The M5 context-sensitivity probe. The CSV batch page. `M5-ft` | — |
| **Later** (not in this course) | Span tagger for ReviewInsight, more annotated categories, learned pairwise relevance model, large backbones other than the three screened, multi-product comparison | — |

If there is not sufficient time, cut items in this sequence (for GPU-specific cuts inside ReviewGuard, refer to ML_SPEC §7.5):

1. All Extension items
2. VietTrust-Live and VietTrust-Anchor annotation (keep the import for the demo)
3. MatchGate and VietTrust-Swap
4. I2
5. Robustness
6. The loss study.

Do not cut M5: it answers RQ1, the primary question of the project. Rule: an honest smaller study is better than an unfinished larger study. If M5 is not promoted (ML_SPEC §7.4), the runtime ships M4, and the report answers RQ1 also in this case. If I2 is late, ship I1.

**Non-goals.** VietTrust does not do these things:

- Prove that a review is false
- Identify reviewers
- Sanction users or sellers
- Give a rating or an approval to a product
- Make sure that a reviewer bought the product
- Give causal explanations of intent
- Write free-text summaries with a generative model (D-20)
- Collect personal data.

VietTrust does not rate a product from one review.

## 6. Decision semantics shown to users

### 6.1 Review states

Let `c = argmax(p)` and `q = 1 − p_NO`, computed on unrounded calibrated probabilities.

| Condition | `decision_state` | Vietnamese headline |
|---|---|---|
| `c = NO-SPAM` and `q ≤ 0.5` | `NO_SPAM_TOP` | "Mô hình nghiêng về: review bình thường" |
| `c ≠ NO-SPAM` | `SPAM_TOP` | "Mô hình nghiêng về: {tên loại spam}" |
| `c = NO-SPAM` and `q > 0.5` | `MIXED_EVIDENCE` | "Kết quả chưa rõ ràng" |

`MIXED_EVIDENCE` occurs when `NO-SPAM` is the class with the highest probability, but the three spam classes together have more than half the probability. This condition is possible only when `0.25 ≤ p_NO < 0.5`. Then, the UI shows this text:

> **Kết quả chưa rõ ràng.** `NO-SPAM` là lớp đơn có xác suất cao nhất, nhưng tổng xác suất của ba loại spam lớn hơn 50%. Hãy xem toàn bộ phân phối; đây là tín hiệu hỗ trợ, không phải kết luận.

States show where the probability mass is. They are not confidence levels, and they are not validated moderation thresholds.

### 6.2 Routing and product match

The rules are `routing_v1` (the table) and `relevance_v1` (MatchGate, below). Each valid review goes into one bucket only. The routing does not delete a review. The report counts each bucket, and the user can expand each bucket in the UI.

| ReviewGuard result | Bucket | What the report does with it | Vietnamese label |
|---|---|---|---|
| `NO_SPAM_TOP` (MatchGate `MATCH`, `UNCERTAIN`, `NOT_CHECKED`, or all statuses in `display_only` mode) | `product` | ReviewInsight runs. Product aspects go to pros/cons, and `SER&ACC` goes to the service section. Reviews with no detected aspect are counted as "no aspect evidence" | "Dùng để tổng hợp" |
| `SPAM_TOP`, `c = SPAM-2` | `service` | Service section only (its `SER&ACC` pairs and the review list) | "Nói về shop/giao hàng" |
| `SPAM_TOP`, `c ∈ {SPAM-1, SPAM-3}` | `flagged` | Counted by class, listed collapsed, not used as evidence | "Cần thận trọng" |
| `MIXED_EVIDENCE` | `uncertain` | Counted, listed collapsed, not used as evidence | "Chưa rõ ràng" |
| `NO_SPAM_TOP` and MatchGate `MISMATCH` (`active` mode) | `context_mismatch` | Counted, listed collapsed with the reason, not used as evidence | "Có thể nói về sản phẩm khác" |

The report does not identify `SPAM-2` reviews as dishonest. A review about fast delivery can be correct and useful. But it gives no information about the product (D-16).

**MatchGate (`relevance_v1`, D-22).** "Review about another product" is not one of the four ViSpamReviews labels. The `SPAM-1` label of the guideline includes praise that is not related to the actual product. Thus, some wrong-product texts leave the product bucket before MatchGate. But ReviewGuard can predict `NO-SPAM` for a fluent, honest-sounding review of a different product, and `p_NO` is not a product-match probability. Thus, MatchGate runs on the `product` bucket, after ReviewInsight. It does not change a spam label.

MatchGate has no learned parameters. Its only resource is a hand-written product-type list, `configs/relevance/product_types_v1.yaml` (hashed). The team builds this list from the product names of ViSpamReviews Train products outside VietTrust-Eval test. The team does a check of the list on VietTrust-Eval dev and freezes it at G2a (`insight-freeze`, ML_SPEC §9). Each type `t` has:

- Name terms
- The aspects `A(t)` that it can have (`GENERAL`, `PRICE`, `DESIGN` and `SER&ACC` are always included)
- The types `O(t)` that a genuine review of `t` can name. These are the devices that an accessory serves (a case review can name the phone), and the accessories and parts of a device (a phone review can name its charger or case).

The term rules are:

- A type term is a product noun, not a `lexicon_v1` aspect term. For example, the monitor type uses "màn hình máy tính", not "màn hình", and the charger type uses "củ sạc", not "sạc".
- Terms match as whole words in the lowercased step-3 text of DATA_SPEC §9.1.
- If the text contains no Vietnamese diacritic, terms of two or more syllables also match with the diacritics stripped from the two sides (`đ` → `d`). This rule does not apply to a text that contains a diacritic. Thus, "dien thoai" finds the phone type, but a review typed with diacritics matches only on its exact words.

MatchGate has these steps:

1. **Target type.** `τ` is the type with the term that starts first in the product name. The rule ignores all text from a bundle marker (`tặng`, `kèm`, `quà`, `+`) to the end of the name. For example, "Ốp lưng iPhone 12" → case, and "Điện thoại iPhone 12 tặng ốp lưng" → phone. If the name has no type, the rule uses the description in the same way. The rule does not use the category (it is too broad). If the rule finds no type, each review gets `NOT_CHECKED` (`PRODUCT_TYPE_UNKNOWN`), and the report has `CONTEXT_NOT_CHECKED`. No review moves.
2. **For each review**, let `M` be the set of types that the review names. Do these checks in this sequence:
   - `MATCH` (`TYPE_MENTIONED`) if `τ ∈ M`
   - If not, `MISMATCH` in one of these two cases (do the checks in this sequence):
     - The review names a type outside `{τ} ∪ O(τ)` (`OTHER_PRODUCT_TYPE`)
     - ReviewInsight predicts an aspect outside `A(τ)` with an evidence clause that contains a `lexicon_v1` term of that aspect (`INCOMPATIBLE_ASPECT`, for example "màn hình" for earphones)
   - If not, `MATCH` (`COMPATIBLE_ASPECT`) if a predicted aspect is in `A(τ)` and is not one of the always-included `GENERAL`, `PRICE`, `DESIGN` and `SER&ACC`
   - If not, `UNCERTAIN` (`NO_SIGNAL`).
3. **Routing.** `MISMATCH` → bucket `context_mismatch` ("Có thể nói về sản phẩm khác"). The report counts these reviews and lists them collapsed, with the reason and the matched term or clause. They are not evidence. `MATCH` and `UNCERTAIN` reviews stay in `product`, because missing overlap with the product text is not evidence of a mismatch. Also, the gate must not remove the evidence that is necessary for the report. Service, flagged and uncertain reviews keep their routes.

The gate acts at runtime only if it passes the dev rule of ML_SPEC §17.7. If it does not pass, it runs in `display_only` mode. In this mode, the UI shows the statuses, but no review moves. Thus, a `MISMATCH` review stays in `product`. A `MISMATCH` flag is a reading aid, not proof of fraud or a corpus label.

### 6.3 Product claims (`aggregate_v1`)

Let `P` be the product bucket and `Ŷ_i` the predicted pairs of review `i`. Product aspects `A_prod` are the nine aspects other than `SER&ACC`. The UI shows `GENERAL` as "Đánh giá chung".

- `n(a, π) = |{i ∈ P : (a, π) ∈ Ŷ_i}|` and `n(a) = |{i ∈ P : a appears in Ŷ_i}|`. For the service aspect `SER&ACC`, the same counts use `P ∪ S`, where `S` is the service bucket.
- The report shows a **strength** `(a, +)` if and only if `n(a, +) ≥ m_min`. It shows a **weakness** `(a, −)` if and only if `n(a, −) ≥ m_min`. `m_min = 2`, fixed before the first evaluation. Neutral pairs are counted, but they do not form a claim. If the report shows an aspect as a strength and also as a weakness (in the product or the service section), the aspect gets the badge "ý kiến trái chiều".
- Each claim shows `n(a, π) / n(a)` as counts ("3/4 review"). The claim also shows a percentage, but only when `n(a) ≥ 10`. The report puts the claims in sequence by `n(a, π)` from high to low, then by the aspect order of DATA_SPEC §13.2 (`SCREEN, CAMERA, FEATURES, BATTERY, PERFORMANCE, STORAGE, DESIGN, PRICE, GENERAL, SER&ACC`).
- Each claim lists `min(n(a, π), 3)` evidence reviews, each with its evidence clause highlighted. The claim selects the reviews with the highest ReviewInsight score for that pair. This score is the review-level probability (I1, I2), or 1 for each rule hit (I0). If two reviews have the same score, the input order selects.
- Claim text is a fixed template, for example "Pin: 3/4 review có nhận xét tích cực". The report has no generated sentences (D-20).
- Service section: the reviews in the `service` bucket, and service claims from `SER&ACC` pairs counted on `product ∪ service`. The same `m_min`, evidence, `LOW_SUPPORT` and percentage rules apply.
- Report warnings:
  - `FEW_USABLE_REVIEWS` (`|P| < 5`)
  - `HIGH_FILTER_SHARE`: more than half of the valid reviews are `flagged`, `uncertain` or `context_mismatch`. Service reviews are used, not filtered.
  - `CONTEXT_NOT_CHECKED`: MatchGate found no product type (§6.2)
  - `NO_CLAIMS`: no product strength or weakness. Service claims do not count.
  - `ASPECT_MODEL_UNVALIDATED_CATEGORY`: the category is not "Điện Thoai - Máy Tính", or it is unknown
  - For each claim, `LOW_SUPPORT` (`n(a) < 5`, computed on the pool of the claim).
- The report does not show a numeric trust score, a product score, a predicted star rating or a claim with no evidence review (D-17).

The report disclaimer is always visible:

> Báo cáo tổng hợp từ các review bạn cung cấp, sau khi mô hình học máy phân loại và phân tích từng review. Đây không phải kiểm định chất lượng sản phẩm hay xác minh người mua; mỗi nhận định đều kèm review làm bằng chứng để bạn tự kiểm tra.

## 7. Success criteria

**Scientific** — all of:

- For ReviewGuard:
  - Primary metric with per-class P/R/F1, support and confusion matrix for each model
  - CV mean ± SD across folds and seeds
  - One Test event after the design freeze
  - Product-group results for M4 and M5
  - Paired uncertainty for the pre-registered comparisons
  - Error analysis by class, platform, category and length
- For ReviewInsight: pair and aspect F1 with per-aspect supports on UIT-ViSD4SA Test and VietTrust-Eval test, annotator agreement, evidence hit rate
- For the product report: claim precision/recall, evidence support and product-evidence contamination for P0, P_rand, P1 and P* with product-bootstrap intervals
- For MatchGate (Target): MISMATCH precision/recall, false-rejection rate and coverage on VietTrust-Eval test and VietTrust-Swap test, and P1+R vs P1
- For VietTrust-Live (Target): macro-F1 with agreement and intervals, read through the VietTrust-Anchor decomposition
- Each number traceable to a recorded run.

**Engineering** — all of:

- Deterministic preprocessing, routing and aggregation with tests
- `pytest` suite green in CI
- Strict API validation
- No raw data, secrets or review text in Git, logs or the image
- The deployed app loads the same bundle that the team evaluated (hash shown in the UI).
- Measured p50/p95 latency on the deployment hardware for each endpoint.

**Course** — the seven workflow steps and five deliverables in [DELIVERABLES](DELIVERABLES.md) are complete and submitted on time.

## 8. Course requirement traceability

Source: course brief pages 2–3 ([course/course_requirements.pdf](course/course_requirements.pdf)).

| Course step | Where specified | Evidence in the report |
|---|---|---|
| 1. Problem definition | §1–§4 | Product-level problem, Vietnamese context with citations, users, RQ1–RQ5 |
| 2. Data acquisition & preparation | DATA_SPEC §2–§9, §13–§15 | Public sources with fingerprints and schema maps. The team's own data: VietTrust-Eval annotation, VietTrust-Swap, VietTrust-Live (recent reviews collected through a marketplace's public interface after a terms check, anonymized, labeled) and the VietTrust-Anchor re-annotation, with agreement |
| 3. Preprocessing & EDA | DATA_SPEC §8–§10, §13.2 | Train-only EDA figures, leakage audits (product overlap, UIT-ViSFD overlap), length/copy statistics |
| 4. Model selection & training (≥3 models) | ML_SPEC §3–§7, §16 | ReviewGuard ladder M0–M5 with the reason for each model, with the three-backbone screen and why the project does not use large models and LLMs (ML_SPEC §3). ReviewInsight ladder I0–I2. Configs, training curves |
| 5. Evaluation & tuning | ML_SPEC §1, §8–§10, §16, §17 | CV tables, tuning grids, calibration, Test results, in-domain and end-to-end evaluation |
| 6. Web application | SYSTEM_SPEC §2–§6 | Product report dashboard, product-page import through the marketplace's public API, single-review page, own REST API with OpenAPI docs |
| 7. Deployment & demo | SYSTEM_SPEC §9 | Public URL, Dockerfile, load measurements |

## 9. Rubric mapping

| Rubric (weight) | Evaluated on | Highest-value actions |
|---|---|---|
| Scientific report (30%) | Sharp problem analysis, theory, complete and logical steps, deep result analysis | Explain the Transformer encoders (PhoBERT, ViSoBERT, BamiBERT) and why their tokenizers differ, segmentation, class weighting and logit adjustment, temperature scaling, multi-label aspect classification. Product-memorization analysis. Three-tier evaluation with an oracle and a random-filter control. Out-of-time check on recent reviews. Error taxonomy |
| Code & model (30%) | Clean, efficient, commented code. Data effort. Performance vs baselines | Final model compared with M0–M3, with the other backbones and with the published 71.56/73.49, with the protocol differences stated. `src/` package with tests, fold manifests, two model ladders with fixed protocols, 386 double-annotated reviews plus swap pairs and a recent labeled review set, deterministic routing/aggregation with fixtures |
| Web application (30%) | Model + API integration, stability, friendly UI, solves the problem | Product report dashboard with evidence. Import of a product page and its reviews through the public API of the marketplace (no manual pasting). Single-review check. REST API + OpenAPI. Vietnamese UI. Error states. Readiness checks |
| Creativity (10%) | Breakthrough, practical value | Evidence-backed product summary without a trust score, service/product separation, guard-vs-oracle summary study with a random-filter control, product-match gate with a swap stress test, context vs memorization test, out-of-time check on 2026 reviews, copy-paste signal, `MIXED_EVIDENCE`, no-diacritics robustness |

Rubric weights are not a predicted grade.

## 10. Milestones and gates

Course weeks agree with the 2026–2027 calendar of the faculty. In semester 1, week 1 starts on 28/09/2026. Week 12 (14–19/12) is a reserve week. Weeks 13–14 (21/12/2026–02/01/2027) are the exam period. The brief gives no final date. The plan assumes that the "report week" is in weeks 13–14, and the team confirms this with the instructor.

| When | Gate | Deliverable | Pass evidence |
|---|---|---|---|
| Week 3 (12–17/10) | — | Proposal (2 pages to less than 10 pages, as the instructor said — D-19. Done: `docs/proposal/`) | Product, data sources, RQs, the two model ladders, evaluation tiers, plan ([DELIVERABLES §2](DELIVERABLES.md#2-đề-cương-tuần-3)) |
| Week 6 (02–07/11) | **G0 data**, **G1 baselines** | Progress report 1 | The two facts files regenerated, fold manifests frozen, Train EDA, M0–M3 and M1c CV tables, I0 on UIT-ViSD4SA Dev, VietTrust-Live terms check recorded, first backbone timings, API slice (single review with M1) deployed publicly as a smoke test |
| Week 8 (16–21/11) | **G2a rule and insight freeze** | — | VietTrust-Eval dev annotated. I1/I2 Dev results with the I2 backbone screen. Runtime ReviewInsight choice. Lexicon, clause rules, `relevance_v1` with its type list and mode, `routing_v1`, `aggregate_v1`, end-to-end policies and metrics frozen with a commit hash. Product report slice (M1 + I0) running |
| Week 10 (30/11–05/12) | **G2 design freeze** | Progress report 2 | Backbone screen, M4/M5 CV and group-CV tables, shuffled-description control, loss study, the selected best model, ReviewGuard freeze record with commit hash |
| Weeks 8 → 11 (to 12/12) | **G3 calibration**, **G4 Test** | — | VietTrust-Eval test and VietTrust-Swap test annotated in weeks 8–10, **after** G2a (no rule or ReviewInsight choice can use them, and ReviewGuard does not use VietTrust-Eval labels). VietTrust-Live and VietTrust-Anchor labeled in one pass. Dev temperatures after G2. One Test event in week 11 for ViSpamReviews Test, UIT-ViSD4SA Test, VietTrust-Eval test and VietTrust-Live. Recorded predictions |
| Week 12 (14–19/12) | — | Reserve week | Error analysis, deployment, load test, report draft. Time for delays |
| Weeks 13–14 (21/12/2026–02/01/2027) | **G5 release** | Report, slides, code ZIP, model, URL | Deployed bundle hash = evaluated hash, load test, rehearsed demo |

If a gate fails, the next stage does not start. These rules apply:

- No neural HPO before G1
- No VietTrust-Eval test labels and no VietTrust-Swap test labels before G2a
- ViSpamReviews Dev labels require G2, with R1's registered Dev exception.
- ViSpamReviews and UIT-ViSD4SA Test labels require G2.
- Each registered model runs once on its Test sets in the coordinated Test event after G2.
- No "production" wording before G5.

Hash checks and label-free structural checks do not constitute model selection or evaluation. They do not permit access to held-out labels.

The team builds the application together with the research, not after the research ends. The single-review slice comes at G1 (week 6), and the product report slice comes at G2a (week 8).

## 11. Roles

Data owner (acquisition, fingerprints, leakage audit, annotation logistics) · ML owner (folds, run registry, freeze, Test event) · App owner (API, UI, deployment, privacy) · Report owner (traceability, report, slides). One person can have more than one role. The assignment is in [PROJECT_GUIDE_VI §10](PROJECT_GUIDE_VI.md#10-phân-công-gợi-ý-cho-nhóm-2-người).

## 12. Decision register

This register retains historical decisions. D-63 controls the current collaboration workflow; its steps are in [CONTRIBUTING](../CONTRIBUTING.md#2-nhánh-và-commit).

| ID | Decision | Reason | Alternatives rejected |
|---|---|---|---|
| D-01 | Benchmark = the authors' preprocessed row set (19,836); inputs taken from its raw columns | Same Test rows as the paper; deployable preprocessing | Raw 19,870 as primary (breaks comparability); authors' `clean_*` text (not reproducible at inference) |
| D-02 | Standard macro-F1 as primary ReviewGuard metric | Equals the authors' implemented metric; standard | Accuracy (73.45% for "always NO-SPAM") |
| D-03 | Iterate on Train CV only; Dev once for calibration; Test once | Dev has 17 SPAM-1 rows | Dev-based early stopping and checkpoint selection, as in the authors' notebooks |
| D-04 | Product-group CV is mandatory | 99.3% of Test rows share a product with Train | Trusting official-split gains |
| D-05 | M5 description encoder frozen and cached | 1,669 unique descriptions; cost ≈ M4; less memorization capacity | Tied fine-tuned dual encoder (≈5× compute) kept as optional ablation |
| D-06 | Default runtime model M4; M5 only if promoted by ML_SPEC §7.4 | Users rarely have the description at hand | Always-M5 |
| D-07 | No numeric trust score | Duplicated `p_NO`, needed its own gate | Keep score |
| D-08 | FastAPI + static frontend in one container | One deployable unit, no Node build | Next.js + separate API |
| D-09 | Google Cloud Run as default host | Free monthly allowance, scale to zero; HF Docker Spaces now need a paid plan | Render free (512 MB too small), HF PRO (paid) |
| D-10 | Synchronous batch ≤ 200 rows | Stateless autoscaled hosts lose in-memory jobs | Async job store (needs a database) |
| D-11 | Explanations on the normalized (and, for PhoBERT, segmented) view | PhoBERT's slow tokenizer has no offsets; one view for every backbone keeps the UI simple | Raw-offset mapping (fragile) |
| D-12 | Product name VietTrust; repository `reviewtrust-vn` and package `reviewtrust` unchanged | Merge of the VietTrust product idea with the ReviewTrust VN ML design; renaming code buys nothing | Rename repository and package |
| D-13 | Primary output = product report; ReviewGuard is the core ML study and also a standalone tool | Shoppers need product-level answers; the spam study is the deepest ML contribution | Review-level output only (v2); summary without a guard |
| D-14 | ReviewInsight trains and is tested on UIT-ViSD4SA only | Spans for evidence scoring; UIT-ViSFD shares most texts across different splits (DATA_SPEC §13.3) | UIT-ViSFD, or both combined (leakage) |
| D-15 | VietTrust-Eval: 40 Train products of "Điện Thoai - Máy Tính", double-annotated, 10 dev / 30 test | Only way to measure in-domain aspect quality and summary faithfulness; Train rows keep Dev/Test untouched | No in-domain evaluation; annotating Test rows |
| D-16 | Deterministic `routing_v1`; nothing deleted; `SPAM-2` → service section | Transparent, testable, matches the label definitions | Hard delete of every spam-labeled review; learned relevance model (no training labels) |
| D-17 | `aggregate_v1`: counts and evidence, `m_min = 2`; no trust, product or star score; soft weighting research-only | Every number has a direct meaning; nothing to calibrate | Weighted trust score such as "8.9/10" |
| D-18 | `SER&ACC` goes to the service section, not to product pros/cons | It mixes service and accessories, which are not product quality | Treat as a product aspect |
| D-19 | Proposal of 2 to under 10 pages | The course brief says 1–2 pages; the instructor confirmed 2 to under 10 pages when asked | A separate 1–2-page version |
| D-20 | Template claim sentences only; no generative summary | Every sentence must be traceable to counts and evidence | LLM-written summary |
| D-21 | Unvalidated categories still get a report, with `ASPECT_MODEL_UNVALIDATED_CATEGORY` | Generic aspects (general, price, design) still help; the warning keeps it honest | Refuse non-validated categories |
| D-22 | MatchGate `relevance_v1`: rule-based product–review match check on the product bucket; `MISMATCH` → `context_mismatch`; evaluated on a three-way match label and the VietTrust-Swap stress test | Wrong-product reviews are not a ViSpamReviews label and `p_NO` is not a match probability; rules are explainable and need no training pairs; moving only on explicit contradiction protects recall | Relabel wrong-product reviews as `SPAM-3`; read `p_NO` as relevance; low text similarity as mismatch evidence; trained pairwise model (no labeled pairs at scale) |
| D-23 | Product-group CV groups = connected components of product keys that share a normalized description | One description is shared by up to 19 products; grouping by product key alone would let M5 see the same description in fitting and scoring | Product key only; product name similarity (fuzzy, not reproducible) |
| D-24 | Five research questions and three scope tiers (Minimum / Target / Extension); R1, P2 and three of the five losses move to Extension | Two people, one semester; the Minimum tier alone meets the course requirements | Nine separate RQs with every item required |
| D-25 | VietTrust-Live: a small set of recent public reviews collected through a marketplace's public interface, used only for an out-of-time check and the demo, and a product-page import in the app | The brief asks for the team's own data collection and API integration; 2026 reviews test temporal shift | Bulk scraping; training on collected data; no collection |
| D-26 | Early freeze G2a (week 8) for ReviewInsight, rules and end-to-end metrics, so VietTrust-Eval test is labeled in weeks 8–10 | ReviewGuard never uses VietTrust-Eval labels; labeling after week 10 put every Tier B/C result at the very end | One freeze at week 10 |
| D-27 | End-to-end contamination counts product-claim evidence only; a random filter P_rand with P1's removal rate is a registered control; pooled claim precision is the C4 primary | Service evidence is SPAM-2 by design; removing reviews alone can raise precision when a claim needs two reviews | Contamination over all evidence; no matched-removal control |
| D-28 | ReviewGuard backbone chosen by a pre-registered screen of PhoBERT-base, ViSoBERT and BamiBERT on `cv3_row` (PhoBERT-base stays unless a challenger wins by > 0.005); M5 built on the winner; the RQ1 CV comparison uses seeds that chose nothing; I2 screens the same three on UIT-ViSD4SA Dev | ViSoBERT reports 79.06 vs 76.18 macro-F1 for PhoBERT-base on ViSpamReviews and is pre-trained on social-media text; BamiBERT (2026) is close on spam and best on aspect sentiment; choosing by the project's own CV keeps the choice honest | PhoBERT only (likely weaker); large models (2–5× parameters, ≤ +0.7, too slow on 2 vCPU); LLMs (classification task with 14k labels, privacy); ensembles (3× latency) |
| D-29 | Product context is the headline: RQ1 is the context question, M5 with its controls moves to the Minimum tier and is never cut, and the proposal title names it | The team's product idea makes context-aware filtering its main ML contribution; v3.2.0 had placed it in Target | Keep context as RQ2 in the Target tier |
| D-30 | Milestones mapped to the faculty calendar 2026–2027 (weeks 6, 8, 10, 11, reserve week 12, report in weeks 13–14) | The brief gives week numbers only | Undated plan |
| D-31 | VietTrust-Anchor: 167 Train rows of the Live category, stratified by corpus label, labeled blind in the VietTrust-Live pass; RQ3c read through a four-step decomposition; Live products need ≥ 5 text reviews; claim metrics also per polarity | A Test-vs-Live drop mixes temporal, annotator and unseen-product shift; weaknesses may be rare (93.3% five-star) | No anchor; natural-distribution or all-category anchor; correcting corpus labels from it |
| D-32 | Python 3.11 for laptops, CI and Docker with `numpy==2.4.6` and `scipy==1.17.1`; every pin needs wheels for Python 3.11 and Kaggle's 3.13 | numpy 2.5 needs Python ≥ 3.12; the project environment must reproduce its own facts files | Python 3.12/3.13 everywhere; a separate environment for the facts files |
| D-33 | VietTrust-Live v2: a phone/tablet slice under the v1 rule with a 2024 window, inside the D10 cap; rule committed first (result: 0 products, empty by rule) | v1 had 4 phones/tablets instead of 8 | Fill with other types under the 2025 rule; a larger collection (needs Tiki's written permission) |
| D-34 | VietTrust-Live v3: the 4 free slots go to computers and accessories under the unchanged v1 rule (result: 4 products, 37 reviews) | v2 found no eligible phone; v1 ∪ v3 is one rule on two snapshots | A 2024 window for v3; lower thresholds |
| D-35 | Data slice of `src/reviewtrust/` with the agreed module names, write-once storage, one fingerprint module; fold manifests frozen (D04); Windows editable-install workaround | Reproducible, tested data layer before any model | Notebook code; regenerating folds per run |
| D-36 | κ, calibration F1 and the oracle policy are human reference points, not ceilings (wording only) | Agreement is not an upper bound on model F1 | Keep "ceiling" |
| D-37 | ViLexNorm (Train split) only for an informal-word lexicon; ViOCD audited and not used; other corpora rejected | License, label mapping and overlap with ViSpamReviews Test | Training on external corpora |
| D-38 | **Adopted 2026-10-30:** `project_light_v2` decodes HTML entities once in reviews and descriptions before the unchanged v1 steps | Huy confirmed team agreement; 145 of 1,669 descriptions hold entities | Keep v1 and document; decode descriptions only |
| D-39 | **Proposal, awaiting the team:** VietTrust-InDomain (400 in-domain reviews for ReviewInsight training); do not extend VietTrust-Eval test | Anchor stratification makes any Eval-test extension label-biased | Extending VietTrust-Eval test |
| D-40 | VietTrust-Shopee-Extra v1, an unlabeled development pool, by the user's scope change (no Shopee permission); stopped by a login wall and a CAPTCHA, 0 records | Stop rules forbid passing challenges | Login, proxies, CAPTCHA solving |
| D-41 | VietTrust-Extra v1: multi-source unlabeled development pool (never Test); robots.txt, ≥ 3 s pacing and stop rules are hard rules; rule file committed before each pilot (procedure simplified by D-45). Tiki and Thế Giới Di Động collected; FPT Shop, CellphoneS, Lazada not | More in-domain unlabeled text for annotation candidates and later D-39 studies | Circumventing Lazada's signed review API; Shopee |
| D-42 | Fill the first runs' shortfalls within the D-41 caps; a seeded sample of Thế Giới Di Động's robots-declared sitemap as a second frame | Category pages exhausted | Changing endpoints or review views |
| D-43 | By the user's choice: no product/review/request caps or quotas per source; robots.txt read per RFC 9309; Hoàng Hà Mobile added (`/ajax/review`) | The user asked to relax collection; every other rule kept | Removing the access, privacy, protocol or redistribution rules |
| D-44 | Thế Giới Di Động review-API code 10004 ("invalid input parameter") skips that product; five in a row still stop the source | The code concerns one product URL, not access | Stopping the source on every 10004 |
| D-46 | English writing policy from ASD-STE100 Issue 9, with the project terminology (`docs/writing/`) | The English documents had long sentences, many semicolons and passive sentences. The team asked for STE with no change of meaning | A full STE rewrite at that time (risk to meaning). A CI check for STE (a heuristic is not an official checker) |
| D-47 | STE review items applied, American spelling, optional pull-request review | The owner delegated the open review items. The branch protection of `main` has an approval count of 0 | British spelling. Open review items |
| D-48 | Full STE pass on the English Markdown files, with invariant checks against `main` | The owner asked for a full pass | Audit only. A global replacement of words |
| D-49 | Explicit I0 negation rule (window, double negation, bigram terms, examples). Precise wording for "see" | The old rule did not define the window. At this time, `apply_i0` is not implemented | One sign change for one or more negators. Parity on a fixed window of three tokens. Value 0 for two or more negators. Each matched term counted. Removal of each term that contains a negator |
| D-50 | The documentation agrees with the current state: no references to removed tasks, correct counts and statuses | Readers found references to the tasks T01 and D12 (removed in PR #2), and old counts | Add the removed tasks again |
| D-51 | Correct export command for the calibration round (IMPLEMENTATION_PLAN A03 step 1) | The step gave a flag (`--subset`) that the script does not have | A new `--subset` flag in the script |
| D-45 | Simpler procedure for the unlabeled Extra pools: no rule-file commit or decision entry before a run (the config hash is recorded automatically), optional pilot, no terms record; an API error skips the product | The user found the confirmation steps excessive for a course project | Removing the access protections or Live's pre-committed rule |
| D-52 | Week-4 implementation: package foundations, annotation seeds and CLI, private manifest recovery and GitHub verification | Minh requested D02, A02 and the remaining T02 work | Restore all archived code; implement later-week tasks |
| D-53 | Allow the official source distribution for exactly `py_vncorenlp==0.1.4`; keep wheels for other third-party dependencies | Minh explicitly approved the exception after the wheel-only check failed | Change the pin; allow source builds for all packages |
| D-54 | Track tasks in ROADMAP without mandatory GitHub issues, issue labels or assignee maintenance; Project is optional | Minh requested a simpler T02 workflow | Continue mandatory issue tracking for every task |
| D-55 | Declare annotation source offsets explicitly; validate both code-point and UTF-16 inputs against raw text | The real Label Studio UI export uses code points; the old UTF-16 assumption rejected a valid emoji-adjacent span | Guess the unit; shift or repair annotations |
| D-56 | Consolidate the related annotation and tracking work in one PR; use descriptive English branch names | Minh requested one coherent delivery without task-code branch names | Keep separate task-code branches and PRs for this delivery |
| D-57 | Remove Huy's proposed T02 support task and record his Week-4 completion; T02 remains assigned to Minh | Huy explicitly removed the support task from his work | Keep the support task outstanding; reassign or close Minh's T02 without evidence |
| D-58 | Implement D03, reconstruct D04 only in temporary storage and start B01 metrics; preserve held-out gates and frozen hashes | Huy requested his Week-5 implementation | Restore all archived code; replace frozen manifests; score held-out data |
| D-59 | Add opt-in `guided_v2` aspect selection with strict region links and raw-offset checks | Huy requested sequential aspect/polarity selection | Thirty visible pair buttons as the only interface; independent selectors that create unintended pair combinations |
| D-60 | Compact the guided workspace and select only the generic marking tool by default | Huy reported excessive text and scrolling | Repeated instruction cards; automatic aspect or polarity selection |
| D-61 | Synchronize current documentation after Huy's local Week-5 completion and record the applicable STE review | Huy requested consistent, current documents | Claim complete B01, group gates, shared Git delivery or full STE compliance without evidence |
| D-62 | Review Huy's Week-5 readiness and synchronize affected Markdown before each task, week or milestone handoff | Huy requested a final scope and documentation review before Week 6 | Keep conflicting schedules or obsolete procedures; move to the next task before documentation review |
| D-63 | Remove T02 from active work; GitHub administration and required-check configuration are optional; keep CI and local checks | Huy requested a simpler collaboration workflow | Keep or rename the administration checklist; remove automated quality checks |
| D-72 | Implement Huy's Week-6 scope and shared annotation tools, preserving held-out gates and private artifacts | Huy requested execution after the readiness review | Fabricated human labels or GPU timings; closing Minh's remaining tasks without evidence |
| D-73 | Resolve invalid Windows snapshot paths through wide APIs; stage verified Java resources at a safe runtime path when necessary | Pinned runtimes failed at non-ASCII path boundaries | Remove thread limits, change pins or corrupt scientific inputs |
| D-74 | Repair pinned tokenizer API compatibility and Kaggle session setup; retain source hashes and separate run identities | Huy's N02 attempt stopped in XLM-RoBERTa tokenization | Change model pins, bypass fingerprints or reuse incompatible completed runs |
| D-75 | Retain the Target plan after five measured N02 CUDA jobs and a budget comparison with reported quotas | Huy supplied the completed timing notebook and remaining GPU hours | Treat estimates as measurements, select a backbone from timing or bypass G1 |

Each new decision gets an ID, a reason, alternatives, a date and an owner in `reproducibility/decisions.md`.

## 13. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| SPAM-1 metrics swing with a few examples | High | Report support, Wilson intervals for recall, seed variation |
| Context gain is product memorization | High | Product-group CV on product+description groups, shuffled-description control, paired bootstrap, honest RQ1 answer |
| ReviewInsight transfers poorly from smartphone feedback to marketplace reviews | High | Measure on VietTrust-Eval. Keep I0/I1 as transparent fallbacks. `ASPECT_MODEL_UNVALIDATED_CATEGORY` |
| Annotation takes longer than planned or agreement is low | Medium | Calibration round first. Realistic budget ≈ 7.6 h per person for VietTrust-Eval and VietTrust-Swap with calibration, plus ≈ 1.95 h for VietTrust-Live with VietTrust-Anchor (DATA_SPEC §14.3, §15, §16). Test labeling starts at G2a (week 8), not at the end. Report κ honestly. Adjudicate |
| MatchGate rejects valid reviews or misses same-type mismatches | Medium | Moves a review only on an explicit contradiction. `display_only` unless the dev rule passes. False-rejection rate and same-type results reported (ML_SPEC §17.7) |
| The scope becomes too large for two people | Medium | Minimum / Target / Extension tiers and cut order in §5. Deterministic routing/aggregation, not new models. Run budget in ML_SPEC §7.5 and §16.7 |
| Marketplace terms or interface do not let the team collect recent reviews | Medium | Terms and robots check recorded before the first request (DATA_SPEC §15). If collection is not permitted, the team drops VietTrust-Live and the import feature, reports RQ3c as untested and uses team-written products in the demo |
| Kaggle GPU quota runs out | Medium | Measure one fit first. Budget in ML_SPEC §7.5. Checkpoint each epoch |
| Two or more base-size encoders use more memory than the 4 GiB container | Medium | Memory budget in SYSTEM_SPEC §7. If necessary, I1 replaces I2 at runtime |
| Java/VnCoreNLP issues in Docker | Medium | Bake models at build time. The readiness check runs the segmenter |
| Cold start too slow on demo day | Medium | Set minimum instances to 1 for the defense window. Recorded backup video |
| Annotation noise (κ = 0.68, conflicting duplicates) | Certain | Discuss as label noise that limits how finely metrics can be read (not a numerical ceiling). Do not relabel |
| Dataset terms change | Low | Record commit and hashes. Keep raw data private |

## 14. Definition of done

Done means all of these:

- The data facts are regenerated and agree with DATA_SPEC.
- VietTrust-Eval is annotated, and the agreement is recorded.
- All registered experiments ran from frozen configs.
- Each Test set was evaluated one time only, after the freeze.
- The report numbers come from recorded artifacts.
- The deployed app serves the evaluated bundle and no other bundle.
- The report and the UI give the limitations and rights.
- The five deliverables are submitted.
