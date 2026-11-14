# VietTrust — Dataset cards

**Date:** 2026-10-25 · **Scope:** each dataset or data-derived resource that the project has, grouped by role. The numbers come from `reproducibility/*.json` (made by the scripts that each card names). The team did a check of them again on 2026-10-24. No number in this file is a model result. Rows, texts, row IDs and product keys stay private (DATA_SPEC §12).

The storage path, the version and the source of each dataset are in the dataset catalog of [`data/README.md`](../../data/README.md#dataset-catalog).

Dataset versions and counts retain their original evidence dates. [PROJECT_STATUS](../PROJECT_STATUS.md) records annotation progress, implementation evidence and pending gates.

Roles (do not mix them into one "bigger benchmark"):

| Role | Datasets | Rule |
|---|---|---|
| **A. Benchmark** (reproduce and compare) | ViSpamReviews v2 `P_bench`, UIT-ViSD4SA | Official files, splits, labels and row order not changed |
| **B. Development additions** (training, coverage, method) | Informal lexicon v0 (from ViLexNorm). VietTrust-Extra v1 unlabeled pools (Shopee stopped · Tiki, Thế Giới Di Động, Hoàng Hà: 20,726 reviews). Proposed VietTrust-InDomain (D-39, not drawn) | Own provenance and version. Each training use is an "additional data" condition |
| **C. Independent evaluation / challenge** | VietTrust-Eval (dev/test), VietTrust-Swap, VietTrust-Live v1 (+ v3), VietTrust-Anchor | Used only in their registered roles (DATA_SPEC §14–§16) |
| Audited, not used | UIT-ViSFD, ViOCD, ViSpamReviews v1, the Kaggle Shopee 10k sentiment set (candidate) | Overlap, label mismatch or provenance (D-14, D-37, DATA_UPGRADE_VI §17.5) |

---

## A1. ViSpamReviews v2 (`P_bench`)

- **Purpose:** train and evaluate ReviewGuard (four spam classes). **Source:** author repository `sonlam1102/vispamdetection`, commit `01a965c7…`, `full_meta_data/preprocessed/{train,dev,test}.csv`. Inputs come from the raw columns `comment`, `description`, `category` (DATA_SPEC §2–§5).
- **Size:** 14,284 / 1,589 / 3,963 rows. SPAM-1: 211 / 17 / 54. `P_raw` has 34 more rows (22 / 1 / 11). Do not use them silently.
- **Labels:** three annotators, majority vote. κ 0.68 (four classes) in the v1 paper. Label noise is visible: 2 exact-duplicate groups and 18 near-duplicate pairs in Train have different labels (`DATA_AUDIT.json`).
- **Structure:** 1,684 Train products in 1,637 description groups. 99.3% of Dev/Test rows share a product with Train. The label mix of Shopee is very different from that of Tiki (DATA_SPEC §6).
- **Quality (2026-10-24 audit):** 215 Train reviews and 988 of 1,669 unique descriptions are not NFC. 145 descriptions contain HTML entities. 56 Train reviews have no letter (emoji or symbols only). 53 of 3,824 eligible Test reviews have a near-duplicate in Train (DATA_SPEC §7).
- **Use:** CV on Train with the frozen manifests of `reproducibility/folds.md`. Dev one time after the design freeze. Test one time. Do not use the `clean_*` columns (R1 only). Do not use `platform`, `product_name`, `rating`, `num_sold` or `num_review` as inputs.
- **Rights:** research use, as the authors state. No redistribution.

## A2. UIT-ViSD4SA

- **Purpose:** train and evaluate ReviewInsight (30 `ASPECT#POLARITY` labels, spans). **Source:** `kimkim00/UIT-ViSD4SA`, commit `0a503883…`. 7,785 / 1,112 / 2,225 comments. Smartphone feedback from one retailer.
- **Known defects, kept as published:** 122 spans with `end > len(text)` (no comment has more than one). They keep their comment-level tag, but evidence scoring ignores them (DATA_SPEC §13.4). 2 Train–Test exact duplicates, 11 near duplicates.
- **Domain gap (measured):** 2% of its comments contain shop/delivery words vs 47% of ViSpamReviews Train. 47% contain informal tokens vs 28% (`docs/figures/eda09_domain_gap_signals.png`, archived in the Git tag `archive/pre-rollback-e13f25d`).
- **Rights:** research use. No redistribution.

## B1. Informal lexicon v0 (`configs/text/informal_lexicon_v0.yaml`)

- **Purpose:** count teencode/abbreviation tokens in each corpus. Candidate substitutions for the robustness transform (ML_SPEC §11, chosen by hand in N18). It is not a model input.
- **Source:** ViLexNorm (EACL 2024) train split only, commit `1070c6b9…`, file SHA-256 `61675708…`. Rule: positional token alignment of equal-length pairs, ≥ 5 occurrences, changed in ≥ 80% of them. 265 entries.
- **Rights:** CC BY-NC-SA 4.0. The derived list has the same license and the citation in its header.

## B2. VietTrust-InDomain (proposed, D-39; not drawn)

- **Purpose:** in-domain aspect training data for ReviewInsight ("additional data" models I1-D/I2-D). **Pool:** 1,053 Train reviews of 171 "Điện Thoai - Máy Tính" products, after the removal of these items (`CANDIDATE_POOLS.json`):
  - The 40 Eval products
  - 7 products that share their description groups
  - Each anchor row
  - 2 exact copies of Eval test texts.
- **Planned sample:** 400 reviews, seeded, with low ratings over-represented on purpose (training coverage of weaknesses). Thus, it does not estimate a distribution. Labels follow the guideline. 20% double-annotated for κ.

## B3. VietTrust-Shopee-Extra v1 (D-40) — status: source stopped, 0 records

- **Purpose:** unlabeled development pool from public Shopee reviews (coverage, annotation candidates, later "additional data" studies). It is not a benchmark, Test set or holdout. The user requested a scope change: D10 does not block this task now. **Shopee has not granted permission** (its Terms of Service, clause 3.1, forbid automated collection without written consent).
- **Rule and budget** (`configs/data/shopee_extra_v1.yaml`, committed before the first request):
  - Pilot: 5 products × 20 reviews
  - Target: approximately 60 products and 3,000 unique reviews (25 phones/tablets, 15 computer items, 20 accessories)
  - Maximum: 100 products, 5,000 reviews, 2,000 data requests
  - One thread, ≥ 3 s between requests
  - Component A = newest reviews with text (≤ 40). Component B = the low-rating filter of the source (≤ 15 extra). ≤ 55 unique reviews for each product.
- **What happened on 2026-10-24:** the search page redirected a visitor who was not logged in to a login wall (`/verify/traffic/error?...is_logged_in=false`). The home page redirected the visitor to a slider CAPTCHA (`/verify/captcha?...scene=crawler_item`). The API call of the page itself had security headers that the script of Shopee made. The source was stopped, because the rule makes this mandatory. 2 robots.txt requests and 2 page loads were sent, and no product or review request. Counts: `reproducibility/SHOPEE_EXTRA_V1_FACTS.json`.
- **Pipeline for a source that passes the access checks (archived in the Git tag `archive/pre-rollback-e13f25d` on 2026-10-26):** `src/reviewtrust/data/extra_pool.py` (schema `extra_review_v1`, `description_text_v1`, A/B merge, checkpoints, overlap audit, annotation batch, CSV guard), `access.py` (pacing, budgets, stop rules), `scripts/shopee_extra.py`. Tested only with fixtures.

## B4. VietTrust-Tiki-Extra v1 (D-41–D-43) — status: frozen snapshot `d43`, unlabeled

- **Purpose:** unlabeled development pool (coverage, annotation candidates, later "additional data" studies of D-39). It is not a benchmark, Test set or holdout. It has the same platform and period as VietTrust-Live. Thus, do not use a model trained with it for the RQ3c comparison. **Tiki has not granted permission**. The decision of the user recorded in D-41 sets aside the condition of D-33 (written permission before a collection larger than D10).
- **Frame:** Tiki category listings 1789 / 1846 / 1815 sorted `top_seller`, each page that the site served (D-43). ≤ 2 products for each seller and for each normalized name. For each product: A = newest text reviews (`sort=id|desc`, ≤ 40), B = 1–3-star filter (≤ 15 extra), ≤ 55 unique. The collector skipped these items before it sent a request for them:
  - Advertisement items
  - Products with a listing that shows fewer than 5 reviews
  - Each VietTrust-Live product
  - The 950 Tiki products of the ViSpamReviews benchmark.
- **Collected (2026-10-24):** 151 products (2 phones/tablets, 59 computer items, 90 accessories), 3,792 reviews (A 2,812, A+B 607, B 373), ratings 1–5: 515/148/317/404/2,408, years 2018–2026, median 36 characters. The newest-first order is kept. 1,030 requests. All answers were HTTP 200, with one exception: a transient network error.
- **Quality and leakage:** 729 records quarantined from training candidates (exact or near text of ViSpamReviews Train/Dev/Test, Live or Eval/Anchor, or of an earlier record of the pool, mostly short generic texts) → 3,063 usable. 87 records belong to products with a **name** that is equal to the name of a benchmark product, and 44 share a description (different ID, flagged only).
- **Privacy:** review ID only as a hash. Text with phones/emails/URLs masked. The collector did not write names, user IDs, avatars, images, seller replies or purchase data. Private files are in `data/external/tiki/v1/`. Counts are in `reproducibility/TIKI_EXTRA_V1_FACTS.json`.

## B5. VietTrust-TGDD-Extra v1 (D-41–D-44) — status: frozen snapshot `d43`, resumable, unlabeled

- **Purpose and limits:** as B4, from a single retailer (Thế Giới Di Động) that moderates reviews before display. No permission granted. Its user agreement forbids copying posted content for commercial purposes or for third parties.
- **Frame:** first, category pages from the site menu (first page, display order). Then, a seeded random order of each page of the robots.txt-declared product sitemap (seed 2042, D-42, D-43). ≤ 1 product for each model (memory variants share reviews). For each product, A = the first 20 reviews of the default view (**not chronological**). B = the 1-, 2- and 3-star views (page 0 of each). A and B together give ≤ 35 unique reviews. 5 s between requests (Crawl-delay). If the review API gives an error code (for example 10004, "invalid input parameter"), the collector skips the product. Five such errors in sequence stop the source (D-44, D-45).
- **Collected (2026-10-24/25):** 394 products (148 phones/tablets, 233 computer items, 13 accessories · 36 from category pages, 358 from the sitemap), 5,768 reviews (A 2,983, A+B 1,780, B 1,005), ratings 1–5: 1,069/686/1,056/950/2,007, years 2018–2026, median 71 characters. 3,849 requests. Code 10004 caused 72 skipped products. The last run stopped at the 240-minute limit (resumable).
- **Quality and leakage:** 647 records quarantined → 5,121 usable. Descriptions are short schema.org summaries (flag `schema_org_summary`).
- **Privacy:** as B4 (comment ID hashed, and no names, gender, purchase dates, attachments or shop replies written). Private files are in `data/external/tgdd/v1/`. Counts are in `reproducibility/TGDD_EXTRA_V1_FACTS.json`.

## B6. VietTrust-HoangHa-Extra v1 (D-43) — status: frozen snapshot `d43`, resumable, unlabeled

- **Purpose and limits:** as B4, from a single retailer (Hoàng Hà Mobile). Its operating rules forbid commercial use without written permission, and they call customer comments the property of the site. No permission granted. robots.txt disallows `/Ajax/`. In the matching rules of RFC 9309, `/ajax/review` is permitted (D-43).
- **Frame:** the robots.txt-declared `/sitemap.xml`, in-scope categories shuffled with seed 2043. For each product: A = the default view (≤ 40, pages from the "next page" link of the answer, no rating, relative times only), B = 1-, 2- and 3-star filters (page 1 of each), ≤ 55 unique.
- **Collected (2026-10-24/25):** 428 products, **all phones/tablets** (the collector reads product types in sequence, and the run stopped at the 240-minute limit in the phone frame), 11,166 reviews (A 11,091, B 75). Ratings are known only for the 75 star-filtered reviews. No review dates. Median 42 characters. 4,439 requests. All answers were HTTP 200, with one exception: a transient error.
- **Quality and leakage:** 80 records quarantined (duplicates in the pool, no overlap with a protected set) → 11,086 usable. The record ID is a hash of the text (the page has no review ID), although the value of `id_basis` is `source_review_id`.
- **Privacy:** the pool keeps only the review text (contacts masked). The collector did not write names, avatars, times or shop replies. Private files are in `data/external/hoangha/v1/`. Counts are in `reproducibility/HOANGHA_EXTRA_V1_FACTS.json`.

## C1. VietTrust-Eval and C2. VietTrust-Swap

- **Purpose:** in-domain ReviewInsight evaluation, end-to-end report evaluation, MatchGate (DATA_SPEC §14). 40 Train products (10 dev, 30 test), 386 reviews, 386 swap pairs. Manifests frozen (hashes in DATA_SPEC).
- **Status, 2026-11-14:** A03 calibration is complete. Both dev passes contain 84 aspect items, 10 products and 168 match items. [Dev agreement](../../reproducibility/agreement/dev_20261114.json) is recorded. Huy subsequently confirmed the joint decision to adopt SV1; [validated adjudicated files](../../reproducibility/agreement/dev_adjudication_20261114.json) complete dev annotation. Code blocks test exports until the `insight-freeze` tag; test annotation remains pending.
- **Limits:** only 4 SPAM-1 reviews. 30 test products give wide intervals. We recommend that you do not extend the test set (D-39: the anchor sample makes each remaining pool spam-depleted).

## C3. VietTrust-Live (v1, v2, v3)

- **Purpose:** out-of-time check of the runtime ReviewGuard (RQ3c) and private demo material. Do not use it for training or tuning (AGENTS rule 8a).
- **Collection:** Tiki public interface, after the terms checks of D10 (2026-10-23) and D-33 (2026-10-24). Maximum 20 products / 300 reviews across all versions. ≥ 1.1 s between requests. Identity dropped before writing. Placeholders replace phone numbers, emails and URLs. Rules committed before each run.

| Version | Rule | Requests | Products | Reviews | Ratings 1/2/3/4/5★ | Review dates | Role |
|---|---|---:|---:|---:|---|---|---|
| v1 | D11: 8 phones/tablets, 2 computers, 10 accessories. Text reviews since 2025 | 87 | 16 | 178 | 10/1/3/13/151 | 2025-02 – 2026-10 | Primary RQ3c set |
| v2 | D-33: phones/tablets only, since 2024 | 13 | 0 | 0 | — | — | Pilot: phone frame exhausted |
| v3 | D-34: v1 eligibility, 1 computer + 3 accessories | 34 | 4 | 37 | 2/0/1/1/33 | 2025-02 – 2026-10 | With v1: secondary set (20 products, 215 reviews) |

- **Known biases:**
  - One platform
  - Best-seller listings
  - Products must have ≥ 5 text reviews (popular products)
  - 85.6% five-star reviews (v1 ∪ v3)
  - Only 4 phones/tablets. On 2026-10-23, the phone and tablet listing of Tiki had 106 items (110 the next day), and 12 of them had a minimum of 5 reviews.
  - Short reviews (v1 median 38 characters vs 93 in ViSpamReviews Train).
- **Leakage checks:** no product ID in ViSpamReviews. 2 products have the same name as a corpus product (sensitivity analysis pre-registered). The 31 exact text matches with the corpus are short reviews (27 of one or two words, the longest 26 characters).
- **Status:** unlabeled. The team will label it blind with the anchor rows in one pass after `design-freeze` (382 items).

## C4. VietTrust-Anchor

- **Purpose:** keep annotator shift apart from temporal shift in RQ3c (DATA_SPEC §16). 167 Train rows stratified by corpus label (all 7 SPAM-1 rows of the pool). It does not correct a corpus label.
- **Side effect (measured):** it is label-stratified. Thus, it includes rows of 95 more products of the category. Each later sample that protects its blindness is spam-depleted (D-39).

## Audited, not used

| Corpus | Finding | Decision |
|---|---|---|
| UIT-ViSFD | 10,093 texts shared with UIT-ViSD4SA, split assignment is different | Overlap check only (D-14) |
| ViOCD (HF `tarudesu/ViOCD`) | Complaint label (no mapping to spam or aspect). 80 rows are equal to ViSpamReviews texts, 40 of them Test texts. 432 internal duplicate rows | Rejected for training and evaluation (D-37) |
| ViSpamReviews v1 | Same texts, different split assignment (v1 Train contains v2 Test texts) | Literature context only (DATA_SPEC §5.3) |
