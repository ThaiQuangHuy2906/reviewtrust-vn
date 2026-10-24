# VietTrust — Project Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Evidence status:** both datasets verified (ViSpamReviews v2, UIT-ViSD4SA); in-domain evaluation sample and annotator-shift anchor drawn and VietTrust-Live collected (v1, v3), none annotated yet; fold manifests frozen; the data layer of `src/reviewtrust/` exists and an unlabelled development pool (VietTrust-Extra v1, never a Test set) is collected; no model, serving code or deployment exists yet (status updated 2026-10-25).

## 0. Names

| Name | What it is |
|---|---|
| **VietTrust** | The product: a Vietnamese product-review analysis system that summarises a product's reviews into evidence-backed strengths and weaknesses after filtering spam and off-topic reviews |
| `reviewtrust-vn`, package `reviewtrust` | Repository and Python package (names kept from v2; decision D-12) |
| **ReviewGuard** | Module 1, the core ML study: four-class spam classification on ViSpamReviews that reads the review **together with its product context** (model ladder M0–M5, R1) |
| **ContextTrust** | Model M5 of ReviewGuard and the project's main ML contribution: review + product description + category, on the backbone chosen by the screen of ML_SPEC §7.3 |
| **Router** (`routing_v1`) | Deterministic rules that send each review to the product, service, flagged or uncertain bucket (§6.2) |
| **MatchGate** (`relevance_v1`) | Deterministic product–review match check on the product bucket; moves reviews that clearly concern another product to the `context_mismatch` bucket (§6.2) |
| **ReviewInsight** | Module 2: aspect × sentiment analysis with evidence clauses (model ladder I0–I2, trained on UIT-ViSD4SA) |
| **Aggregator** (`aggregate_v1`) | Deterministic rules that turn routed, analysed reviews into a product report (§6.3) |
| **VietTrust-Eval** | Team-annotated in-domain evaluation set (DATA_SPEC §14) |
| **VietTrust-Swap** | Reviews of VietTrust-Eval re-paired with another product and labelled for product match; a stress test for MatchGate (DATA_SPEC §14.6) |
| **VietTrust-Live** | Small set of recent public marketplace reviews collected and labelled by the team for an out-of-time check and the demo (DATA_SPEC §15) |
| **VietTrust-Anchor** | ViSpamReviews Train rows labelled by the team in the VietTrust-Live pass, to separate annotator shift from temporal shift (DATA_SPEC §16) |

## 1. Problem

Vietnamese shoppers decide using product reviews, but a product page mixes very different texts: real opinions about the product, comments only about the seller or delivery, template praise, text copied from the product page, random characters and advertisements. Star averages and positive/negative counts treat all of them alike and mix product quality with service quality. A shopper who wants to know "is the battery good, is the microphone weak?" has to read everything.

VietTrust takes one product (name, category, optional description) and its reviews and returns a **product report**: strengths and weaknesses per aspect, each backed by the reviews that state it; service comments shown separately; counts of reviews that were set aside and why; and warnings when the evidence is thin. It never invents a claim that no review supports.

The ML core is **ReviewGuard**, which learns the ViSpamReviews annotation scheme. In the v2 paper benchmark 26.4% of reviews (5,236 of 19,836) carry one of the three spam labels, so filtering matters for any summary. ReviewGuard must cope with Vietnamese user text: missing diacritics, teencode, emoji floods, word segmentation, very short reviews and a rare, important class. **ReviewInsight** then finds which aspects each kept review talks about and with which polarity.

Market and legal context in the proposal and report must be cited (REFERENCES §4, items 23–24); this specification adds no other market figures.

## 2. Users and value

| Persona | Need | What VietTrust gives |
|---|---|---|
| **Shopper (primary)** | Understand a product's strengths and weaknesses from many reviews without being misled by spam, off-topic or service-only reviews | Product report: pros/cons per aspect with evidence reviews, service section, filter statistics, warnings |
| Moderator / seller support (secondary) | Triage single reviews or many reviews | Single-review check with probabilities and word attributions; CSV batch sorted by `P(ANY-SPAM)` (Extension) |
| Analyst / researcher (secondary) | Study Vietnamese review spam and aspect opinions | Model cards, per-class metrics, error analysis, reproducible code |

These are proposed personas. No user study has been done; the report must not claim measured user benefit.

## 3. Tasks and outputs

### 3.1 Primary output: the product report

Input: product name (optional), category (optional, one of the 12 dataset categories or unknown), description (optional) and 1–100 reviews — typed or pasted, read from a CSV, or imported from a product page through the marketplace's public interface when that feature is enabled (Target, SYSTEM_SPEC §3.6). Output: the report defined in §6 and SYSTEM_SPEC §3.8. The report is a summary **of the submitted reviews**; it is not a quality test of the product.

### 3.2 T1 — ReviewGuard (primary ML task)

Four-class classification: `NO-SPAM`, `SPAM-1`, `SPAM-2`, `SPAM-3` with the label definitions in [DATA_SPEC §4](DATA_SPEC.md#4-labels). Primary metric: standard macro-F1, the mean of the four per-class F1 scores ([ML_SPEC §1](ML_SPEC.md#1-metrics)).

Secondary research view: collapse the three spam types into `ANY-SPAM` for AP, ROC-AUC and binary calibration. Production runs no separate binary model.

Derived outputs from the single calibrated distribution `p = [p_NO, p_S1, p_S2, p_S3]`:

- `spam_probability = q = 1 − p_NO`;
- `predicted_class = argmax(p)` with ties broken by the fixed label order;
- `decision_state` as defined in §6.1.

v1.3.0's "ReviewTrust Score" is removed (D-07); v3 adds no numeric trust, product or star score either (D-17).

### 3.3 T2 — ReviewInsight

Comment-level aspect × sentiment detection: for each review, the set of `ASPECT#POLARITY` pairs over the ten UIT-ViSD4SA aspects and three polarities (30 binary labels; a review may hold two polarities for one aspect), plus one evidence clause per predicted pair. Primary metric: pair micro-F1 ([ML_SPEC §16](ML_SPEC.md#16-reviewinsight-aspect--sentiment)).

### 3.4 T3 — Routing, product match and aggregation

Deterministic, versioned rules with no learned parameters (§6.2, §6.3), evaluated end to end against human annotation ([ML_SPEC §17](ML_SPEC.md#17-routing-aggregation-and-end-to-end-evaluation)). T3 includes **MatchGate** (`relevance_v1`): a fluent review about another product need not carry any of the four spam labels, and `p_NO` measures the ViSpamReviews scheme, not product match, so the match check is a separate, explicit step with its own labels and metrics (ML_SPEC §17.7).

## 4. Research questions and hypotheses

Five questions, each with sub-hypotheses. The proposal uses the same numbering.

| RQ | Question | Hypotheses | Evidence |
|---|---|---|---|
| RQ1 | Does product context (description, category) help ReviewGuard once product memorization is controlled? | H1: M5 beats M4 on row CV, the gain shrinks or vanishes on product-group CV, and real descriptions beat shuffled ones | M5 vs M4 under both CV regimes with a paired product-cluster bootstrap; shuffled-description control; the cheap context control M1c; Test (C2) |
| RQ2 | Which models work best: classical models or pretrained encoders, which Vietnamese backbone, and which imbalance treatment helps the rare spam classes? | H2a: M4 on the selected backbone beats the best classical model (M1–M3 and the class-weighted M1w/M2w) on macro-F1. H2b: balanced class weights or logit adjustment raise SPAM-1 and SPAM-2 F1 over plain cross-entropy by more than the seed variation of M4. H2c (exploratory): a backbone pre-trained on social-media text (ViSoBERT) or the newer BamiBERT beats PhoBERT-base under the project protocol | Backbone screen of PhoBERT-base, ViSoBERT and BamiBERT; M0–M3, M1w/M2w and M4 on row CV, product-group CV and Test (comparison C1); loss study (C3) ([ML_SPEC §7](ML_SPEC.md#7-training-selection-and-budget)) |
| RQ3 | Are the predictions reliable enough to show to users? | H3a: temperature scaling lowers Test NLL and ECE (it cannot change the predicted class, so accuracy is not tested). H3b: removing diacritics costs the most macro-F1 among the noise transforms. H3c: macro-F1 is lower on recent marketplace reviews (VietTrust-Live) than on the 2021-era Test set | Dev-fitted temperature and Test reliability ([ML_SPEC §8](ML_SPEC.md#8-calibration-rq3a)); label-preserving perturbations (§11); VietTrust-Live ([DATA_SPEC §15](DATA_SPEC.md#15-recent-review-set-viettrust-live)), read with the VietTrust-Anchor decomposition ([DATA_SPEC §16](DATA_SPEC.md#16-annotator-shift-anchor-viettrust-anchor)) |
| RQ4 | How well does aspect analysis learned on smartphone feedback transfer to marketplace reviews? | H4: the fine-tuned encoder (I2) beats TF-IDF (I1), the lexicon (I0) and the majority-pair baseline; every model loses F1 on the gold-NO-SPAM reviews of VietTrust-Eval test relative to UIT-ViSD4SA Test | I0–I2 on UIT-ViSD4SA Test and VietTrust-Eval test, with the annotators' own F1 against UIT gold as a human reference point, not a ceiling ([ML_SPEC §16](ML_SPEC.md#16-reviewinsight-aspect--sentiment)) |
| RQ5 | Does filtering make product reports more faithful? (a) spam routing; (b) the product-match check | H5a: P1 lowers product-evidence contamination and raises claim precision against both P0 and a random filter that removes the same share of reviews (P_rand); claim recall cannot rise (P1's claims are a subset of P0's), so the question is whether precision gains outweigh the recall loss. H5b: on VietTrust-Swap, MatchGate flags gold-MISMATCH pairs that P1 keeps, mostly pairs of different product types, while false rejections of gold-MATCH reviews stay rare | Policies P0, P_rand, P1, P* (and P1+R, P1+R*) on VietTrust-Eval test and VietTrust-Swap test ([ML_SPEC §17](ML_SPEC.md#17-routing-aggregation-and-end-to-end-evaluation)) |

Hypotheses are predictions to test, not promised results. A negative answer reported honestly is a valid result. The reproduction of the authors' recipe (R1: does it reach about 71.56 across seeds, and is the published +1.93 context gain larger than seed variation?) is an Extension item (§5), reported only if done.

## 5. Scope

| Tier | Contains | Answers |
|---|---|---|
| **Minimum** (must ship; the course requirements are met with this alone) | Data audits; Train EDA; ReviewGuard M0–M3, M1w/M2w, M1c, the backbone screen, M4 and **M5 with its own learning-rate grid, product-group CV and the shuffled-description control** with one Test event; ReviewInsight I0, I1 and the majority-pair baseline; VietTrust-Eval annotated; `routing_v1` + `aggregate_v1`; end-to-end P0, P_rand, P1 and the oracle P*; product report page, single-review page and REST API deployed publicly; the five deliverables | RQ1, RQ2a, RQ2c, RQ4 (I0/I1), RQ5a |
| **Target** (this plan) | Minimum + loss study L1, L2; calibration; robustness; VietTrust-Live collection, its spam labels with the VietTrust-Anchor sample, and the product-page import in the app; I2; MatchGate with VietTrust-Swap; word explanations | RQ2b, RQ3, RQ4 (I2), RQ5b |
| **Extension** (only after every Target item is done) | R1 reproduction; P2 soft weighting; losses L3 (focal) and L4 (bounded square-root weights); M5 controls category-only, description-only and no-copy-signal; the M5 context-sensitivity probe; the CSV batch page; `M5-ft` | — |
| **Later** (not in this course) | Span tagger for ReviewInsight, more annotated categories, learned pairwise relevance model, large backbones beyond the three screened, multi-product comparison | — |

Cut order when time runs short (GPU-specific cuts inside ReviewGuard: ML_SPEC §7.5): all Extension items, then VietTrust-Live and VietTrust-Anchor annotation (keep the import for the demo), MatchGate and VietTrust-Swap, I2, robustness, the loss study. M5 is never cut: it answers RQ1, the project's main question. Rule: an honest smaller study beats an unfinished larger one. If M5 is not promoted (ML_SPEC §7.4), the runtime ships M4 and the report still answers RQ1; if I2 is late, ship I1.

**Non-goals.** VietTrust does not prove that a review is false, identify reviewers, sanction users or sellers, rate or certify a product, verify a buyer, give causal explanations of intent, write free-text summaries with a generative model (D-20), or collect personal data. It never rates a product from a single review.

## 6. Decision semantics shown to users

### 6.1 Review states

Let `c = argmax(p)` and `q = 1 − p_NO`, computed on unrounded calibrated probabilities.

| Condition | `decision_state` | Vietnamese headline |
|---|---|---|
| `c = NO-SPAM` and `q ≤ 0.5` | `NO_SPAM_TOP` | "Mô hình nghiêng về: review bình thường" |
| `c ≠ NO-SPAM` | `SPAM_TOP` | "Mô hình nghiêng về: {tên loại spam}" |
| `c = NO-SPAM` and `q > 0.5` | `MIXED_EVIDENCE` | "Kết quả chưa rõ ràng" |

`MIXED_EVIDENCE` happens when `NO-SPAM` is the single most likely class but the three spam classes together hold more than half the probability (only possible when `0.25 ≤ p_NO < 0.5`). The UI then says:

> **Kết quả chưa rõ ràng.** `NO-SPAM` là lớp đơn có xác suất cao nhất, nhưng tổng xác suất của ba loại spam lớn hơn 50%. Hãy xem toàn bộ phân phối; đây là tín hiệu hỗ trợ, không phải kết luận.

States describe where probability mass lies. They are not confidence levels and not validated moderation thresholds.

### 6.2 Routing and product match

Rules `routing_v1` (the table) and `relevance_v1` (MatchGate, below). Every valid review lands in exactly one bucket. No review is deleted; every bucket is counted and can be expanded in the UI.

| ReviewGuard result | Bucket | What the report does with it | Vietnamese label |
|---|---|---|---|
| `NO_SPAM_TOP` (MatchGate `MATCH`, `UNCERTAIN`, `NOT_CHECKED`, or any status in `display_only` mode) | `product` | ReviewInsight runs; product aspects feed pros/cons, `SER&ACC` feeds the service section; reviews with no detected aspect are counted as "no aspect evidence" | "Dùng để tổng hợp" |
| `SPAM_TOP`, `c = SPAM-2` | `service` | Service section only (its `SER&ACC` pairs and the review list) | "Nói về shop/giao hàng" |
| `SPAM_TOP`, `c ∈ {SPAM-1, SPAM-3}` | `flagged` | Counted by class, listed collapsed, never used as evidence | "Cần thận trọng" |
| `MIXED_EVIDENCE` | `uncertain` | Counted, listed collapsed, never used as evidence | "Chưa rõ ràng" |
| `NO_SPAM_TOP` and MatchGate `MISMATCH` (`active` mode) | `context_mismatch` | Counted, listed collapsed with the reason, never used as evidence | "Có thể nói về sản phẩm khác" |

`SPAM-2` is not treated as dishonest: a review about fast delivery can be true and useful, it just says nothing about the product (D-16).

**MatchGate (`relevance_v1`, D-22).** "Review about another product" is not one of the four ViSpamReviews labels. The guideline's `SPAM-1` covers praise unrelated to the actual product, so some wrong-product texts already leave the product bucket, but a fluent, honest-sounding review of another product may be predicted `NO-SPAM`, and `p_NO` is not a product-match probability. MatchGate therefore runs on the `product` bucket, after ReviewInsight, and never changes a spam label. It has no learned parameters; its only resource is a hand-written product-type list, `configs/relevance/product_types_v1.yaml` (hashed), built from product names of ViSpamReviews Train products outside VietTrust-Eval test and checked on VietTrust-Eval dev, frozen at G2a (`insight-freeze`, ML_SPEC §9). Each type `t` has name terms, the aspects `A(t)` it can have (`GENERAL`, `PRICE`, `DESIGN` and `SER&ACC` always included) and the types `O(t)` that a genuine review of `t` may name: the devices an accessory serves (a case review may name the phone) and the accessories and parts of a device (a phone review may name its charger or case). Term rules: a type term is a product noun, never a `lexicon_v1` aspect term (the monitor type uses "màn hình máy tính", not "màn hình"; the charger type "củ sạc", not "sạc"); terms match as whole words in the lowercased step-3 text of DATA_SPEC §9.1; only when the text contains no Vietnamese diacritic at all are terms of two or more syllables also matched with diacritics stripped from both sides (`đ` → `d`), so "dien thoai" finds the phone type while a review typed with diacritics is matched only on its exact words.

1. **Target type.** `τ` = the type whose term starts earliest in the product name, ignoring everything from a bundle marker on (`tặng`, `kèm`, `quà`, `+`): "Ốp lưng iPhone 12" → case; "Điện thoại iPhone 12 tặng ốp lưng" → phone. With no type in the name, the description is used the same way; the category is never used (too broad). If no type is found, every review gets `NOT_CHECKED` (`PRODUCT_TYPE_UNKNOWN`) and the report carries `CONTEXT_NOT_CHECKED`; nothing is moved.
2. **Per review**, with `M` = types named in the review:
   - `MATCH` (`TYPE_MENTIONED`) if `τ ∈ M`;
   - else `MISMATCH` if the review names a type outside `{τ} ∪ O(τ)` (`OTHER_PRODUCT_TYPE`, checked first) or ReviewInsight predicts an aspect outside `A(τ)` whose evidence clause contains a `lexicon_v1` term of that aspect (`INCOMPATIBLE_ASPECT`, for example "màn hình" for earphones);
   - else `MATCH` (`COMPATIBLE_ASPECT`) if some predicted aspect lies in `A(τ)` other than the always-included `GENERAL`, `PRICE`, `DESIGN` and `SER&ACC`;
   - else `UNCERTAIN` (`NO_SIGNAL`).
3. **Routing.** `MISMATCH` → bucket `context_mismatch` ("Có thể nói về sản phẩm khác"): counted, listed collapsed with its reason and the matched term or clause, never evidence. `MATCH` and `UNCERTAIN` stay in `product`, because missing overlap with the product text is not evidence of a mismatch and the gate must not starve the report. Service, flagged and uncertain reviews keep their routes.

The gate only acts at runtime if it passes the dev rule of ML_SPEC §17.7; otherwise it runs in `display_only` mode (statuses shown, no review moved, so a `MISMATCH` review stays in `product`). A `MISMATCH` flag is a reading aid, not proof of fraud or a corpus label.

### 6.3 Product claims (`aggregate_v1`)

Let `P` be the product bucket and `Ŷ_i` the predicted pairs of review `i`. Product aspects `A_prod` are the nine aspects other than `SER&ACC`; `GENERAL` is displayed as "Đánh giá chung".

- `n(a, π) = |{i ∈ P : (a, π) ∈ Ŷ_i}|` and `n(a) = |{i ∈ P : a appears in Ŷ_i}|`. For the service aspect `SER&ACC` the same counts are taken over `P ∪ S`, where `S` is the service bucket.
- A **strength** `(a, +)` is shown iff `n(a, +) ≥ m_min`; a **weakness** `(a, −)` iff `n(a, −) ≥ m_min`; `m_min = 2`, fixed before any evaluation. Neutral pairs are counted but never form a claim. An aspect shown both as a strength and as a weakness (in the product or the service section) is badged "ý kiến trái chiều".
- Each claim shows `n(a, π) / n(a)` as counts ("3/4 review"); a percentage is added only when `n(a) ≥ 10`. Claims are ordered by `n(a, π)` descending, then by the aspect order of DATA_SPEC §13.2 (`SCREEN, CAMERA, FEATURES, BATTERY, PERFORMANCE, STORAGE, DESIGN, PRICE, GENERAL, SER&ACC`).
- Each claim lists `min(n(a, π), 3)` evidence reviews — highest ReviewInsight score for that pair, that is, the review-level probability (I1, I2) or 1 for every rule hit (I0), ties by input order — each with its evidence clause highlighted.
- Claim text is a fixed template, for example "Pin: 3/4 review có nhận xét tích cực". No generated sentences (D-20).
- Service section: reviews in the `service` bucket plus service claims from `SER&ACC` pairs counted over `product ∪ service`, with the same `m_min`, evidence, `LOW_SUPPORT` and percentage rules.
- Report warnings: `FEW_USABLE_REVIEWS` (`|P| < 5`), `HIGH_FILTER_SHARE` (more than half of valid reviews are `flagged`, `uncertain` or `context_mismatch`; service reviews are used, not filtered), `CONTEXT_NOT_CHECKED` (MatchGate found no product type, §6.2), `NO_CLAIMS` (no product strength or weakness; service claims do not count), `ASPECT_MODEL_UNVALIDATED_CATEGORY` (category other than "Điện Thoai - Máy Tính", or unknown), and per claim `LOW_SUPPORT` (`n(a) < 5`, computed over the claim's own pool).
- Never shown: a numeric trust score, a product score, a predicted star rating, or a claim with no evidence review (D-17).

Report disclaimer (always visible):

> Báo cáo tổng hợp từ các review bạn cung cấp, sau khi mô hình học máy phân loại và phân tích từng review. Đây không phải kiểm định chất lượng sản phẩm hay xác minh người mua; mỗi nhận định đều kèm review làm bằng chứng để bạn tự kiểm tra.

## 7. Success criteria

**Scientific** — all of:

- For ReviewGuard: primary metric with per-class P/R/F1, support and confusion matrix for every model, CV mean ± SD across folds and seeds, one Test event after the design freeze, product-group results for M4 and M5, paired uncertainty for the pre-registered comparisons, error analysis by class, platform, category and length
- For ReviewInsight: pair and aspect F1 with per-aspect supports on UIT-ViSD4SA Test and VietTrust-Eval test, annotator agreement, evidence hit rate
- For the product report: claim precision/recall, evidence support and product-evidence contamination for P0, P_rand, P1 and P* with product-bootstrap intervals
- For MatchGate (Target): MISMATCH precision/recall, false-rejection rate and coverage on VietTrust-Eval test and VietTrust-Swap test, and P1+R vs P1
- For VietTrust-Live (Target): macro-F1 with agreement and intervals, read through the VietTrust-Anchor decomposition
- Every number traceable to a stored run.

**Engineering** — all of:

- Deterministic preprocessing, routing and aggregation with tests
- `pytest` suite green in CI
- Strict API validation
- No raw data, secrets or review text in Git, logs or the image
- The deployed app loads exactly the evaluated bundle (hash shown in the UI)
- Measured p50/p95 latency on the deployment hardware for every endpoint.

**Course** — the seven workflow steps and five deliverables in [DELIVERABLES](DELIVERABLES.md) are complete and submitted on time.

## 8. Course requirement traceability

Source: course brief pages 2–3 ([course/course_requirements.pdf](course/course_requirements.pdf)).

| Course step | Where specified | Evidence in the report |
|---|---|---|
| 1. Problem definition | §1–§4 | Product-level problem, Vietnamese context with citations, users, RQ1–RQ5 |
| 2. Data acquisition & preparation | DATA_SPEC §2–§9, §13–§15 | Public sources with fingerprints and schema maps; the team's own data: VietTrust-Eval annotation, VietTrust-Swap, VietTrust-Live (recent reviews collected through a marketplace's public interface after a terms check, anonymized, labelled) and the VietTrust-Anchor re-annotation, with agreement |
| 3. Preprocessing & EDA | DATA_SPEC §8–§10, §13.2 | Train-only EDA figures, leakage audits (product overlap, UIT-ViSFD overlap), length/copy statistics |
| 4. Model selection & training (≥3 models) | ML_SPEC §3–§7, §16 | ReviewGuard ladder M0–M5 with the reason for each model, including the three-backbone screen and why large models and LLMs were not used (ML_SPEC §3); ReviewInsight ladder I0–I2; configs, training curves |
| 5. Evaluation & tuning | ML_SPEC §1, §8–§10, §16, §17 | CV tables, tuning grids, calibration, Test results, in-domain and end-to-end evaluation |
| 6. Web application | SYSTEM_SPEC §2–§6 | Product report dashboard, product-page import through the marketplace's public API, single-review page, own REST API with OpenAPI docs |
| 7. Deployment & demo | SYSTEM_SPEC §9 | Public URL, Dockerfile, load measurements |

## 9. Rubric mapping

| Rubric (weight) | Evaluated on | Highest-value actions |
|---|---|---|
| Scientific report (30%) | Sharp problem analysis, theory, complete and logical steps, deep result analysis | Explain the Transformer encoders (PhoBERT, ViSoBERT, BamiBERT) and why their tokenizers differ, segmentation, class weighting and logit adjustment, temperature scaling, multi-label aspect classification; product-memorization analysis; three-tier evaluation with an oracle and a random-filter control; out-of-time check on recent reviews; error taxonomy |
| Code & model (30%) | Clean, efficient, commented code; data effort; performance vs baselines | Final model compared with M0–M3, with the other backbones and with the published 71.56/73.49 under stated protocol differences; `src/` package with tests, fold manifests, two model ladders under fixed protocols, 386 double-annotated reviews plus swap pairs and a recent labelled review set, deterministic routing/aggregation with fixtures |
| Web application (30%) | Model + API integration, stability, friendly UI, solves the problem | Product report dashboard with evidence; import of a product page and its reviews through the marketplace's public API (no manual pasting); single-review check; REST API + OpenAPI; Vietnamese UI; error states; readiness checks |
| Creativity (10%) | Breakthrough, practical value | Evidence-backed product summary without a trust score, service/product separation, guard-vs-oracle summary study with a random-filter control, product-match gate with a swap stress test, context vs memorization test, out-of-time check on 2026 reviews, copy-paste signal, `MIXED_EVIDENCE`, no-diacritics robustness |

Rubric weights are not a predicted grade.

## 10. Milestones and gates

Course weeks follow the faculty's 2026–2027 calendar (semester 1: week 1 starts 28/09/2026; week 12, 14–19/12, is a reserve week; weeks 13–14, 21/12/2026–02/01/2027, are the exam period). The brief names no final date; the "report week" is assumed to fall in weeks 13–14 and is confirmed with the instructor.

| When | Gate | Deliverable | Pass evidence |
|---|---|---|---|
| Week 3 (12–17/10) | — | Proposal (2 to under 10 pages, per the instructor — D-19; done: `docs/proposal/`) | Product, data sources, RQs, both model ladders, evaluation tiers, plan ([DELIVERABLES §2](DELIVERABLES.md#2-đề-cương-tuần-3)) |
| Week 6 (02–07/11) | **G0 data**, **G1 baselines** | Progress report 1 | Both facts files regenerated, fold manifests frozen, Train EDA, M0–M3 and M1c CV tables, I0 on UIT-ViSD4SA Dev, VietTrust-Live terms check recorded, first backbone timings, API slice (single review with M1) deployed publicly as a smoke test |
| Week 8 (16–21/11) | **G2a rule and insight freeze** | — | VietTrust-Eval dev annotated; I1/I2 Dev results with the I2 backbone screen; runtime ReviewInsight choice; lexicon, clause rules, `relevance_v1` with its type list and mode, `routing_v1`, `aggregate_v1`, end-to-end policies and metrics frozen with a commit hash; product report slice (M1 + I0) running |
| Week 10 (30/11–05/12) | **G2 design freeze** | Progress report 2 | Backbone screen, M4/M5 CV and group-CV tables, shuffled-description control, loss study, the selected best model, ReviewGuard freeze record with commit hash |
| Weeks 8 → 11 (to 12/12) | **G3 calibration**, **G4 Test** | — | VietTrust-Eval test and VietTrust-Swap test annotated in weeks 8–10, **after** G2a (no rule or ReviewInsight choice can see them; ReviewGuard never uses VietTrust-Eval labels); VietTrust-Live and VietTrust-Anchor labelled in one pass; Dev temperatures after G2; one Test event in week 11 covering ViSpamReviews Test, UIT-ViSD4SA Test, VietTrust-Eval test and VietTrust-Live; stored predictions |
| Week 12 (14–19/12) | — | Reserve week | Error analysis, deployment, load test, report draft; absorbs slippage |
| Weeks 13–14 (21/12/2026–02/01/2027) | **G5 release** | Report, slides, code ZIP, model, URL | Deployed bundle hash = evaluated hash, load test, rehearsed demo |

Gate failures stop the next stage: no neural HPO before G1, no VietTrust-Eval test or VietTrust-Swap test labels before G2a, no ViSpamReviews Dev or any Test set before G2, no "production" wording before G5.

The application is built alongside the research: single-review slice at G1 (week 6), product report slice at G2a (week 8), not after the research ends.

## 11. Roles

Data owner (acquisition, fingerprints, leakage audit, annotation logistics) · ML owner (folds, run registry, freeze, Test event) · App owner (API, UI, deployment, privacy) · Report owner (traceability, report, slides). One person may hold several roles; the assignment is in [PROJECT_GUIDE_VI §10](PROJECT_GUIDE_VI.md#10-phân-công-gợi-ý-cho-nhóm-2-người).

## 12. Decision register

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
| D-16 | Deterministic `routing_v1`; nothing deleted; `SPAM-2` → service section | Transparent, testable, matches the label definitions | Hard delete of every spam-labelled review; learned relevance model (no training labels) |
| D-17 | `aggregate_v1`: counts and evidence, `m_min = 2`; no trust, product or star score; soft weighting research-only | Every number has a direct meaning; nothing to calibrate | Weighted trust score such as "8.9/10" |
| D-18 | `SER&ACC` goes to the service section, not to product pros/cons | It mixes service and accessories, which are not product quality | Treat as a product aspect |
| D-19 | Proposal of 2 to under 10 pages | The course brief says 1–2 pages; the instructor confirmed 2 to under 10 pages when asked | A separate 1–2-page version |
| D-20 | Template claim sentences only; no generative summary | Every sentence must be traceable to counts and evidence | LLM-written summary |
| D-21 | Unvalidated categories still get a report, with `ASPECT_MODEL_UNVALIDATED_CATEGORY` | Generic aspects (general, price, design) still help; the warning keeps it honest | Refuse non-validated categories |
| D-22 | MatchGate `relevance_v1`: rule-based product–review match check on the product bucket; `MISMATCH` → `context_mismatch`; evaluated on a three-way match label and the VietTrust-Swap stress test | Wrong-product reviews are not a ViSpamReviews label and `p_NO` is not a match probability; rules are explainable and need no training pairs; moving only on explicit contradiction protects recall | Relabel wrong-product reviews as `SPAM-3`; read `p_NO` as relevance; low text similarity as mismatch evidence; trained pairwise model (no labelled pairs at scale) |
| D-23 | Product-group CV groups = connected components of product keys that share a normalized description | One description is shared by up to 19 products; grouping by product key alone would let M5 see the same description in fitting and scoring | Product key only; product name similarity (fuzzy, not reproducible) |
| D-24 | Five research questions and three scope tiers (Minimum / Target / Extension); R1, P2 and three of the five losses move to Extension | Two people, one semester; the Minimum tier alone meets the course requirements | Nine separate RQs with every item required |
| D-25 | VietTrust-Live: a small set of recent public reviews collected through a marketplace's public interface, used only for an out-of-time check and the demo, and a product-page import in the app | The brief asks for the team's own data collection and API integration; 2026 reviews test temporal shift | Bulk scraping; training on collected data; no collection |
| D-26 | Early freeze G2a (week 8) for ReviewInsight, rules and end-to-end metrics, so VietTrust-Eval test is labelled in weeks 8–10 | ReviewGuard never uses VietTrust-Eval labels; labelling after week 10 put every Tier B/C result at the very end | One freeze at week 10 |
| D-27 | End-to-end contamination counts product-claim evidence only; a random filter P_rand with P1's removal rate is a registered control; pooled claim precision is the C4 primary | Service evidence is SPAM-2 by design; removing reviews alone can raise precision when a claim needs two reviews | Contamination over all evidence; no matched-removal control |
| D-28 | ReviewGuard backbone chosen by a pre-registered screen of PhoBERT-base, ViSoBERT and BamiBERT on `cv3_row` (PhoBERT-base stays unless a challenger wins by > 0.005); M5 built on the winner; the RQ1 CV comparison uses seeds that chose nothing; I2 screens the same three on UIT-ViSD4SA Dev | ViSoBERT reports 79.06 vs 76.18 macro-F1 for PhoBERT-base on ViSpamReviews and is pre-trained on social-media text; BamiBERT (2026) is close on spam and best on aspect sentiment; choosing by the project's own CV keeps the choice honest | PhoBERT only (likely weaker); large models (2–5× parameters, ≤ +0.7, too slow on 2 vCPU); LLMs (classification task with 14k labels, privacy); ensembles (3× latency) |
| D-29 | Product context is the headline: RQ1 is the context question, M5 with its controls moves to the Minimum tier and is never cut, and the proposal title names it | The team's product idea makes context-aware filtering its main ML contribution; v3.2.0 had placed it in Target | Keep context as RQ2 in the Target tier |
| D-30 | Milestones mapped to the faculty calendar 2026–2027 (weeks 6, 8, 10, 11, reserve week 12, report in weeks 13–14) | The brief gives week numbers only | Undated plan |
| D-31 | VietTrust-Anchor: 167 Train rows of the Live category, stratified by corpus label, labelled blind in the VietTrust-Live pass; RQ3c read through a four-step decomposition; Live products need ≥ 5 text reviews; claim metrics also per polarity | A Test-vs-Live drop mixes temporal, annotator and unseen-product shift; weaknesses may be rare (93.3% five-star) | No anchor; natural-distribution or all-category anchor; correcting corpus labels from it |
| D-32 | Python 3.11 for laptops, CI and Docker with `numpy==2.4.6` and `scipy==1.17.1`; every pin needs wheels for Python 3.11 and Kaggle's 3.13 | numpy 2.5 needs Python ≥ 3.12; the project environment must reproduce its own facts files | Python 3.12/3.13 everywhere; a separate environment for the facts files |
| D-33 | VietTrust-Live v2: a phone/tablet slice under the v1 rule with a 2024 window, inside the D10 cap; rule committed first (result: 0 products, empty by rule) | v1 had 4 phones/tablets instead of 8 | Fill with other types under the 2025 rule; a larger collection (needs Tiki's written permission) |
| D-34 | VietTrust-Live v3: the 4 free slots go to computers and accessories under the unchanged v1 rule (result: 4 products, 37 reviews) | v2 found no eligible phone; v1 ∪ v3 is one rule on two snapshots | A 2024 window for v3; lower thresholds |
| D-35 | Data slice of `src/reviewtrust/` with the agreed module names, write-once storage, one fingerprint module; fold manifests frozen (D04); Windows editable-install workaround | Reproducible, tested data layer before any model | Notebook code; regenerating folds per run |
| D-36 | κ, calibration F1 and the oracle policy are human reference points, not ceilings (wording only) | Agreement is not an upper bound on model F1 | Keep "ceiling" |
| D-37 | ViLexNorm (Train split) only for an informal-word lexicon; ViOCD audited and not used; other corpora rejected | Licence, label mapping and overlap with ViSpamReviews Test | Training on external corpora |
| D-38 | **Proposal, awaiting the team:** `project_light_v2` decodes HTML entities in reviews and descriptions | 145 of 1,669 descriptions hold entities | Keep v1 and document; decode descriptions only |
| D-39 | **Proposal, awaiting the team:** VietTrust-InDomain (400 in-domain reviews for ReviewInsight training); do not extend VietTrust-Eval test | Anchor stratification makes any Eval-test extension label-biased | Extending VietTrust-Eval test |
| D-40 | VietTrust-Shopee-Extra v1, an unlabelled development pool, by the user's scope change (no Shopee permission); stopped by a login wall and a CAPTCHA, 0 records | Stop rules forbid passing challenges | Login, proxies, CAPTCHA solving |
| D-41 | VietTrust-Extra v1: multi-source unlabelled development pool (never Test); robots.txt, ≥ 3 s pacing and stop rules are hard rules; rule file committed before each pilot (procedure simplified by D-45). Tiki and Thế Giới Di Động collected; FPT Shop, CellphoneS, Lazada not | More in-domain unlabelled text for annotation candidates and later D-39 studies | Circumventing Lazada's signed review API; Shopee |
| D-42 | Fill the first runs' shortfalls within the D-41 caps; a seeded sample of Thế Giới Di Động's robots-declared sitemap as a second frame | Category pages exhausted | Changing endpoints or review views |
| D-43 | By the user's choice: no product/review/request caps or quotas per source; robots.txt read per RFC 9309; Hoàng Hà Mobile added (`/ajax/review`) | The user asked to relax collection; every other rule kept | Removing the access, privacy, protocol or redistribution rules |
| D-44 | Thế Giới Di Động review-API code 10004 ("invalid input parameter") skips that product; five in a row still stop the source | The code concerns one product URL, not access | Stopping the source on every 10004 |
| D-45 | Simpler procedure for the unlabelled Extra pools: no rule-file commit or decision entry before a run (the config hash is recorded automatically), optional pilot, no terms record; an API error skips the product | The user found the confirmation steps excessive for a course project | Removing the access protections or Live's pre-committed rule |

Every new decision gets an ID, reason, alternatives, date and owner in `reproducibility/decisions.md`.

## 13. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| SPAM-1 metrics swing with a few examples | High | Report support, Wilson intervals for recall, seed variation |
| Context gain is product memorization | High | Product-group CV on product+description groups, shuffled-description control, paired bootstrap, honest RQ1 answer |
| ReviewInsight transfers poorly from smartphone feedback to marketplace reviews | High | Measure on VietTrust-Eval; keep I0/I1 as transparent fallbacks; `ASPECT_MODEL_UNVALIDATED_CATEGORY` |
| Annotation takes longer than planned or agreement is low | Medium | Calibration round first; realistic budget ≈ 7.6 h per person for VietTrust-Eval and VietTrust-Swap with calibration, plus ≈ 1.95 h for VietTrust-Live with VietTrust-Anchor (DATA_SPEC §14.3, §15, §16); test labelling starts at G2a (week 8), not at the end; report κ honestly; adjudicate |
| MatchGate rejects valid reviews or misses same-type mismatches | Medium | Moves a review only on an explicit contradiction; `display_only` unless the dev rule passes; false-rejection rate and same-type results reported (ML_SPEC §17.7) |
| Scope grows beyond two people | Medium | Minimum / Target / Extension tiers and cut order in §5; deterministic routing/aggregation instead of new models; run budget in ML_SPEC §7.5 and §16.7 |
| Marketplace terms or interface do not allow collecting recent reviews | Medium | Terms and robots check recorded before any request (DATA_SPEC §15); if not allowed, VietTrust-Live and the import feature are dropped, RQ3c is reported as untested and the demo uses team-written products |
| Kaggle GPU quota runs out | Medium | Measure one fit first; budget in ML_SPEC §7.5; checkpoint every epoch |
| Several base-size encoders exceed the 4 GiB container | Medium | Memory budget in SYSTEM_SPEC §7; I1 replaces I2 at runtime if needed |
| Java/VnCoreNLP issues in Docker | Medium | Bake models at build time; readiness check runs the segmenter |
| Cold start too slow on demo day | Medium | Set minimum instances to 1 for the defense window; recorded backup video |
| Annotation noise (κ = 0.68, conflicting duplicates) | Certain | Discuss as label noise that limits how finely metrics can be read (not a numerical ceiling); never relabel |
| Dataset terms change | Low | Record commit and hashes; keep raw data private |

## 14. Definition of done

Done means all of: data facts regenerated and matching DATA_SPEC; VietTrust-Eval annotated with agreement recorded; all registered experiments run from frozen configs; every Test set evaluated exactly once after freeze; report numbers generated from stored artifacts; deployed app serving the exact evaluated bundle; limitations and rights stated in the report and UI; five deliverables submitted.
