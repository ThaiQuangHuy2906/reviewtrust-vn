# VietTrust — Project Specification

**Contract version:** 3.1.0 · **Date:** 2026-10-18 · **Evidence status:** both datasets verified (ViSpamReviews v2, UIT-ViSD4SA); in-domain evaluation sample drawn but not yet annotated; no model, code or deployment exists yet.

## 0. Names

| Name | What it is |
|---|---|
| **VietTrust** | The product: a Vietnamese product-review analysis system that summarises a product's reviews into evidence-backed strengths and weaknesses after filtering spam and off-topic reviews |
| `reviewtrust-vn`, package `reviewtrust` | Repository and Python package (names kept from v2; decision D-12) |
| **ReviewGuard** | Module 1, the core ML study: four-class spam classification on ViSpamReviews (model ladder M0–M5, R1) |
| **ContextTrust** | Model M5 of ReviewGuard: review + product description + category |
| **Router** (`routing_v1`) | Deterministic rules that send each review to the product, service, flagged or uncertain bucket (§6.2) |
| **MatchGate** (`relevance_v1`) | Deterministic product–review match check on the product bucket; moves reviews that clearly concern another product to the `context_mismatch` bucket (§6.2) |
| **ReviewInsight** | Module 2: aspect × sentiment analysis with evidence clauses (model ladder I0–I2, trained on UIT-ViSD4SA) |
| **Aggregator** (`aggregate_v1`) | Deterministic rules that turn routed, analysed reviews into a product report (§6.3) |
| **VietTrust-Eval** | Team-annotated in-domain evaluation set (DATA_SPEC §14) |

## 1. Problem

Vietnamese shoppers decide using product reviews, but a product page mixes very different texts: real opinions about the product, comments only about the seller or delivery, template praise, text copied from the product page, random characters and advertisements. Star averages and positive/negative counts treat all of them alike and mix product quality with service quality. A shopper who wants to know "is the battery good, is the microphone weak?" has to read everything.

VietTrust takes one product (name, category, optional description) and its reviews and returns a **product report**: strengths and weaknesses per aspect, each backed by the reviews that state it; service comments shown separately; counts of reviews that were set aside and why; and warnings when the evidence is thin. It never invents a claim that no review supports.

The ML core is **ReviewGuard**, which learns the ViSpamReviews annotation scheme. In the v2 paper benchmark 26.4% of reviews (5,236 of 19,836) carry one of the three spam labels, so filtering matters for any summary. ReviewGuard must cope with Vietnamese user text: missing diacritics, teencode, emoji floods, word segmentation, very short reviews and a rare, important class. **ReviewInsight** then finds which aspects each kept review talks about and with which polarity.

Market and legal context in the proposal and report must be cited (REFERENCES §4, items 23–24); this specification adds no other market figures.

## 2. Users and value

| Persona | Need | What VietTrust gives |
|---|---|---|
| **Shopper (primary)** | Understand a product's strengths and weaknesses from many reviews without being misled by spam, off-topic or service-only reviews | Product report: pros/cons per aspect with evidence reviews, service section, filter statistics, warnings |
| Moderator / seller support (secondary) | Triage single reviews or many reviews | Single-review check with probabilities and word attributions; CSV batch sorted by `P(ANY-SPAM)` |
| Analyst / researcher (secondary) | Study Vietnamese review spam and aspect opinions | Model cards, per-class metrics, error analysis, reproducible code |

These are proposed personas. No user study has been done; the report must not claim measured user benefit.

## 3. Tasks and outputs

### 3.1 Primary output: the product report

Input: product name (optional), category (optional, one of the 12 dataset categories or unknown), description (optional) and 1–100 reviews. Output: the report defined in §6 and SYSTEM_SPEC §3.8. The report is a summary **of the submitted reviews**; it is not a quality test of the product.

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

| RQ | Question | Hypothesis | Evidence |
|---|---|---|---|
| RQ1 | How far do classical text models go? | — (descriptive) | M0–M3 on row CV, product-group CV and Test |
| RQ2 | Does PhoBERT beat the best classical model, especially on SPAM-1/SPAM-2? | H2: yes on macro-F1 | M4 vs best of M1–M3, paired bootstrap |
| RQ3 | Does product context help after controlling for product memorization? | H3: gain on the official split; smaller or no gain on unseen products | M5 vs M4 on row CV, product-group CV and Test; shuffled-description control |
| RQ4 | Which imbalance treatment helps minority classes without hurting the rest? | H4: some reweighting or logit adjustment beats plain CE on SPAM-1/2 F1 | Loss study on row CV |
| RQ5 | How robust are finalists to Vietnamese noise? | H5: removing diacritics hurts most | Label-preserving perturbations ([ML_SPEC §11](ML_SPEC.md#11-robustness-study-rq5)) |
| RQ6 | Are probabilities well calibrated for display? | H6: temperature scaling lowers NLL/ECE without changing argmax | Dev-fitted temperature, Test reliability |
| RQ7 | How well does aspect × sentiment analysis learned on smartphone feedback transfer to marketplace reviews? | H7: PhoBERT (I2) beats TF-IDF (I1) and the lexicon (I0); every model loses F1 on the gold-NO-SPAM reviews of VietTrust-Eval test relative to UIT-ViSD4SA Test | I0–I2 on UIT-ViSD4SA Test and VietTrust-Eval test ([ML_SPEC §16](ML_SPEC.md#16-reviewinsight-aspect--sentiment)) |
| RQ8 | Does routing through ReviewGuard make product summaries more faithful than summarising every review? | H8: hard routing lowers evidence contamination and raises claim precision versus no guard; oracle routing bounds the gain. With the same aspect predictions P1's claims are a subset of P0's, so recall cannot rise — the question is whether the precision and contamination gains outweigh the recall loss | Policies P0/P1/P2/P* on VietTrust-Eval test ([ML_SPEC §17](ML_SPEC.md#17-routing-aggregation-and-end-to-end-evaluation)) |
| RQ9 | Does an explicit product-match check catch wrong-product reviews that ReviewGuard lets through, without discarding valid reviews? | H9: on VietTrust-Swap the gate flags gold-MISMATCH pairs that P1 keeps, mostly pairs of different product types; same-type pairs stay hard; false rejections of gold-MATCH reviews stay rare | `relevance_v1` on VietTrust-Eval test and VietTrust-Swap test; P1+R vs P1 ([ML_SPEC §17.7](ML_SPEC.md#177-product-match-gate-rq9)) |

Plus one reproduction check: does the authors' recipe (R1) give a macro-F1 near 71.56 across seeds, and is the published +1.93 context gain larger than the seed variation measured for R1 and M4?

Hypotheses are predictions to test, not promised results. A negative answer reported honestly is a valid result.

## 5. Scope

| Level | Must contain | May be dropped if blocked |
|---|---|---|
| **Course floor** | Data audits; Train EDA; ReviewGuard M0–M4 with Test evaluation; ReviewInsight I0 and I1 on UIT-ViSD4SA; VietTrust-Eval annotated; `routing_v1` + `aggregate_v1`; end-to-end comparison P0 vs P1 (and the free oracle P*); product report page, single-review page and API deployed publicly; all five submission items | M5, I2, P2, MatchGate and VietTrust-Swap (RQ9 then reported as untested), explanations, robustness, context probe |
| **Target (this plan)** | Floor + M5 with product-group control, loss study, calibration, robustness, R1 reproduction, I2, all end-to-end policies, context-sensitivity probe, MatchGate with VietTrust-Swap (RQ9), word explanations, CSV batch | — |
| **Later** | Span tagger for ReviewInsight, more annotated categories, learned pairwise relevance model, fine-tuned description encoder, other backbones, multi-product comparison, marketplace import | Needs a new frozen protocol |

Rule: an honest smaller study beats an unfinished larger one. If M5 is late, ship M4 and report RQ3 as untested. If I2 is late, ship I1.

**Non-goals.** VietTrust does not prove that a review is false, identify reviewers, sanction users or sellers, rate or certify a product, verify a buyer, give causal explanations of intent, write free-text summaries with a generative model (D-20), or scrape personal data. It never rates a product from a single review.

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

**MatchGate (`relevance_v1`, D-22).** "Review about another product" is not one of the four ViSpamReviews labels. The guideline's `SPAM-1` covers praise unrelated to the actual product, so some wrong-product texts already leave the product bucket, but a fluent, honest-sounding review of another product may be predicted `NO-SPAM`, and `p_NO` is not a product-match probability. MatchGate therefore runs on the `product` bucket, after ReviewInsight, and never changes a spam label. It has no learned parameters; its only resource is a hand-written product-type list, `configs/relevance/product_types_v1.yaml` (hashed), built from product names of ViSpamReviews Train products outside VietTrust-Eval test and checked on VietTrust-Eval dev, frozen at G2. Each type `t` has name terms, the aspects `A(t)` it can have (`GENERAL`, `PRICE`, `DESIGN` and `SER&ACC` always included) and the types `O(t)` that a genuine review of `t` may name: the devices an accessory serves (a case review may name the phone) and the accessories and parts of a device (a phone review may name its charger or case). Term rules: a type term is a product noun, never a `lexicon_v1` aspect term (the monitor type uses "màn hình máy tính", not "màn hình"; the charger type "củ sạc", not "sạc"); terms match as whole words in the lowercased step-3 text of DATA_SPEC §9.1; only when the text contains no Vietnamese diacritic at all are terms of two or more syllables also matched with diacritics stripped from both sides (`đ` → `d`), so "dien thoai" finds the phone type while a review typed with diacritics is matched only on its exact words.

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
- Each claim lists `min(n(a, π), 3)` evidence reviews — highest ReviewInsight score for that pair, i.e. the review-level probability (I1, I2) or 1 for every rule hit (I0), ties by input order — each with its evidence clause highlighted.
- Claim text is a fixed template, for example "Pin: 3/4 review có nhận xét tích cực". No generated sentences (D-20).
- Service section: reviews in the `service` bucket plus service claims from `SER&ACC` pairs counted over `product ∪ service`, with the same `m_min`, evidence, `LOW_SUPPORT` and percentage rules.
- Report warnings: `FEW_USABLE_REVIEWS` (`|P| < 5`), `HIGH_FILTER_SHARE` (more than half of valid reviews are `flagged`, `uncertain` or `context_mismatch`; service reviews are used, not filtered), `CONTEXT_NOT_CHECKED` (MatchGate found no product type, §6.2), `NO_CLAIMS` (no product strength or weakness; service claims do not count), `ASPECT_MODEL_UNVALIDATED_CATEGORY` (category other than "Điện Thoai - Máy Tính", or unknown), and per claim `LOW_SUPPORT` (`n(a) < 5`, computed over the claim's own pool).
- Never shown: a numeric trust score, a product score, a predicted star rating, or a claim with no evidence review (D-17).

Report disclaimer (always visible):

> Báo cáo tổng hợp từ các review bạn cung cấp, sau khi mô hình học máy phân loại và phân tích từng review. Đây không phải kiểm định chất lượng sản phẩm hay xác minh người mua; mỗi nhận định đều kèm review làm bằng chứng để bạn tự kiểm tra.

## 7. Success criteria

**Scientific** — all of: for ReviewGuard, primary metric with per-class P/R/F1, support and confusion matrix for every model, CV mean ± SD across folds and seeds, one Test event after the design freeze, product-group results for M4 and M5, paired uncertainty for the pre-registered comparisons, error analysis by class, platform, category and length; for ReviewInsight, pair and aspect F1 with per-aspect supports on UIT-ViSD4SA Test and VietTrust-Eval test, annotator agreement, evidence hit rate; for the product report, claim precision/recall, evidence support and contamination for P0/P1/P2/P* with product-bootstrap intervals; for MatchGate, MISMATCH precision/recall, false-rejection rate and coverage on VietTrust-Eval test and VietTrust-Swap test, and P1+R vs P1; every number traceable to a stored run.

**Engineering** — all of: deterministic preprocessing, routing and aggregation with tests; `pytest` suite green in CI; strict API validation; no raw data, secrets or review text in Git, logs or the image; the deployed app loads exactly the evaluated bundle (hash shown in the UI); measured p50/p95 latency on the deployment hardware for every endpoint.

**Course** — the seven workflow steps and five deliverables in [DELIVERABLES](DELIVERABLES.md) are complete and submitted on time.

## 8. Course requirement traceability

Source: course brief pages 2–3 ([course/course_requirements.pdf](course/course_requirements.pdf)).

| Course step | Where specified | Evidence in the report |
|---|---|---|
| 1. Problem definition | §1–§4 | Product-level problem, Vietnamese context with citations, users, RQ1–RQ9 |
| 2. Data acquisition & preparation | DATA_SPEC §2–§9, §13, §14 | Sources, fingerprints, schema maps, labelling of both corpora, VietTrust-Eval sampling and annotation with agreement |
| 3. Preprocessing & EDA | DATA_SPEC §8–§10, §13.2 | Train-only EDA figures, leakage audits (product overlap, UIT-ViSFD overlap), length/copy statistics |
| 4. Model selection & training (≥3 models) | ML_SPEC §3–§7, §16 | ReviewGuard ladder M0–M5 + R1; ReviewInsight ladder I0–I2; configs, training curves |
| 5. Evaluation & tuning | ML_SPEC §1, §8–§10, §16, §17 | CV tables, tuning grids, calibration, Test results, in-domain and end-to-end evaluation |
| 6. Web application | SYSTEM_SPEC §2–§6 | Product report dashboard, single-review and batch pages, API contract, OpenAPI docs |
| 7. Deployment & demo | SYSTEM_SPEC §9 | Public URL, Dockerfile, load measurements |

## 9. Rubric mapping

| Rubric (weight) | Evaluated on | Highest-value actions |
|---|---|---|
| Scientific report (30%) | Sharp problem analysis, theory, complete and logical steps, deep result analysis | Explain PhoBERT, segmentation, focal/logit adjustment, temperature scaling, multi-label aspect classification; product-memorization analysis; three-tier evaluation with an oracle; error taxonomy |
| Code & model (30%) | Clean, efficient, commented code; data effort; performance vs baselines | `src/` package with tests, fold manifests, two model ladders under fixed protocols, 386 double-annotated reviews, deterministic routing/aggregation with fixtures |
| Web application (30%) | Model + API integration, stability, friendly UI, solves the problem | Product report dashboard with evidence, single-review check, CSV batch, REST API + OpenAPI, Vietnamese UI, error states, readiness checks |
| Creativity (10%) | Breakthrough, practical value | Evidence-backed product summary without a trust score, service/product separation, guard-vs-oracle summary study, product-match gate with a swap stress test, context vs memorization test, copy-paste signal, `MIXED_EVIDENCE`, no-diacritics robustness |

Rubric weights are not a predicted grade.

## 10. Milestones and gates

Map course weeks to the real calendar at kickoff; the brief gives no final date.

| When | Gate | Deliverable | Pass evidence |
|---|---|---|---|
| Week 3 | — | Proposal (2 to under 10 pages, per the instructor — D-19; done: `docs/proposal/`) | Product, data sources, RQs, both model ladders, evaluation tiers, plan ([DELIVERABLES §2](DELIVERABLES.md#2-đề-cương-tuần-3)) |
| Week 6 | **G0 data**, **G1 baselines** | Progress report 1 | Both facts files regenerated, fold manifests frozen, Train EDA, M0–M3 CV table, I0/I1 on UIT-ViSD4SA Dev, VietTrust-Eval dev annotated, API+UI slice (single review with M1; product report with M1 + I0) |
| Week 10 | **G2 design freeze** | Progress report 2 | M4/M5 CV and group-CV tables, loss study, I2 Dev results, runtime ReviewInsight choice, final lexicon, freeze record with commit hash |
| Week 10 → final | **G3 calibration**, **G4 Test** | — | VietTrust-Eval test annotated **after** the freeze (so no design choice can see its labels); Dev temperatures; one Test event covering ViSpamReviews Test, UIT-ViSD4SA Test and VietTrust-Eval test; stored predictions |
| Final week | **G5 release** | Report, slides, code ZIP, model, URL | Deployed bundle hash = evaluated hash, load test, rehearsed demo |

Gate failures stop the next stage: no neural HPO before G1, no ViSpamReviews Dev or any Test set before G2, no "production" wording before G5.

The application slice (M1 and I0 behind the real API) is built in weeks 5–6 and delivered at G1, not after the research ends.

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
| D-11 | Explanations on the normalized/segmented view | PhoBERT's slow tokenizer has no offsets | Raw-offset mapping (fragile) |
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

Every new decision gets an ID, reason, alternatives, date and owner in `reproducibility/decisions.md`.

## 13. Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| SPAM-1 metrics swing with a few examples | High | Report support, Wilson intervals for recall, seed variation |
| Context gain is product memorization | High | Product-group CV, shuffled-description control, honest RQ3 answer |
| ReviewInsight transfers poorly from smartphone feedback to marketplace reviews | High | Measure on VietTrust-Eval; keep I0/I1 as transparent fallbacks; `ASPECT_MODEL_UNVALIDATED_CATEGORY` |
| Annotation takes longer than planned or agreement is low | Medium | Calibration round first; 386 reviews + 386 swap pairs ≈ 4.3 h per person (≈ 4.7 h with calibration); report κ honestly; adjudicate |
| MatchGate rejects valid reviews or misses same-type mismatches | Medium | Moves a review only on an explicit contradiction; `display_only` unless the dev rule passes; false-rejection rate and same-type results reported (ML_SPEC §17.7) |
| Scope grows beyond two people | Medium | Course floor in §5; deterministic routing/aggregation instead of new models; cut order in ML_SPEC §7.5 and §16.7 |
| Kaggle GPU quota runs out | Medium | Measure one fit first; budget in ML_SPEC §7.5; checkpoint every epoch |
| Several PhoBERT models exceed the 4 GiB container | Medium | Memory budget in SYSTEM_SPEC §7; I1 replaces I2 at runtime if needed |
| Java/VnCoreNLP issues in Docker | Medium | Bake models at build time; readiness check runs the segmenter |
| Cold start too slow on demo day | Medium | Set minimum instances to 1 for the defense window; recorded backup video |
| Annotation noise (κ = 0.68, conflicting duplicates) | Certain | Discuss as a performance ceiling; never relabel |
| Dataset terms change | Low | Record commit and hashes; keep raw data private |

## 14. Definition of done

Done means all of: data facts regenerated and matching DATA_SPEC; VietTrust-Eval annotated with agreement recorded; all registered experiments run from frozen configs; every Test set evaluated exactly once after freeze; report numbers generated from stored artifacts; deployed app serving the exact evaluated bundle; limitations and rights stated in the report and UI; five deliverables submitted.
