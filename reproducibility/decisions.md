# Decision log

Every decision that adds to, changes or interprets the specification is recorded here **before** it affects results. Never record a decision that was chosen by looking at Dev or Test results; if that happened, say so explicitly and treat the affected split as consumed (ML_SPEC §9).

Template for a new entry:

```markdown
### D-31 — <short title>
- Date / owner: YYYY-MM-DD / <name>
- Context: <what forced the decision>
- Decision: <what was decided>
- Alternatives considered: <options and why rejected>
- Affects: <files, models, experiments>
- Evidence: <links to runs, measurements, issues>
```

## Decisions inherited from the specification (v2.0.0)

| ID | Decision | Where |
|---|---|---|
| D-01 | Benchmark = authors' preprocessed row set (19,836); inputs from its raw columns | PROJECT_SPEC §12, DATA_SPEC §5 |
| D-02 | Standard macro-F1 as primary metric | ML_SPEC §1 |
| D-03 | Iterate on Train CV only; Dev once for calibration; Test once | ML_SPEC §2 |
| D-04 | Product-group CV mandatory | ML_SPEC §5 |
| D-05 | M5 description encoder frozen and cached | ML_SPEC §6.3 |
| D-06 | Default runtime M4; M5 only if promoted | ML_SPEC §7.4 |
| D-07 | No numeric trust score | PROJECT_SPEC §3 |
| D-08 | FastAPI + static frontend in one container | SYSTEM_SPEC §1 |
| D-09 | Google Cloud Run as default host | SYSTEM_SPEC §9.2 |
| D-10 | Synchronous batch ≤ 200 rows | SYSTEM_SPEC §3.4 |
| D-11 | Explanations on the normalized/segmented view | SYSTEM_SPEC §3.2 |

## Project decisions

### D-12 to D-18, D-20, D-21 — VietTrust product scope (v3.0.0)
- Date / owner: 2026-10-17 / Thái Quang Huy, Nguyễn Văn Minh
- Context: the team merged the VietTrust product idea (product-level summary for shoppers: ReviewGuard → routing → ReviewInsight → aggregation → dashboard) with the ReviewTrust VN specification (rigorous four-class spam study). Recorded before any data was used for modelling.
- Decision: product name VietTrust, repository and package names unchanged (D-12); the product report is the primary output and ReviewGuard the core ML study (D-13); ReviewInsight trains and is tested on UIT-ViSD4SA only (D-14); in-domain set VietTrust-Eval from 40 Train products (D-15); deterministic `routing_v1`, nothing deleted, `SPAM-2` to the service section (D-16); `aggregate_v1` with counts, evidence and `m_min = 2`, no trust/product/star score, soft weighting research-only (D-17); `SER&ACC` in the service section (D-18); template sentences, no generative summary (D-20); unvalidated categories get a report with a warning (D-21).
- Alternatives considered: listed per decision in PROJECT_SPEC §12.
- Affects: every document of v3.0.0; ML_SPEC §16–§17; SYSTEM_SPEC §3.8, §5.4; DATA_SPEC §13–§14.
- Evidence: `reproducibility/INSIGHT_DATA_FACTS.json` (UIT-ViSD4SA fingerprints, UIT-ViSFD overlap, VietTrust-Eval sample).

### D-19 — Proposal length
- Date / owner: 2026-10-17 / Thái Quang Huy
- Context: the course brief (week 3) asks for a "đề cương sơ bộ (1-2 trang)".
- Decision: the instructor, asked directly by the team, allowed 2 to under 10 pages; the proposal in `docs/proposal/` follows that answer (9 pages including the cover).
- Alternatives considered: a separate 1–2-page version (unnecessary after the instructor's answer; two versions would drift apart).
- Affects: `docs/proposal/`, PROJECT_SPEC §10, DELIVERABLES §2.
- Evidence: the instructor's reply to the team (keep the message or email for the record).

### D-22 — Product-match gate MatchGate (v3.1.0)
- Date / owner: 2026-10-18 / Thái Quang Huy, Nguyễn Văn Minh
- Context: a team member's addendum ("Context-Aware Product–Review Relevance") pointed out that a fluent review about another product is not one of the four ViSpamReviews labels and that `p_NO` is not a product-match probability. The ViSpamReviews guideline does put "praise unrelated to the actual product" under `SPAM-1`, so part of the problem is already covered by ReviewGuard, but not all of it. Recorded before any data was used for modelling.
- Decision: add MatchGate `relevance_v1` (rule-based, no learned parameters, product-type list frozen at G2) on the product bucket; `MISMATCH` → new bucket `context_mismatch`, counted and shown, never evidence; `MATCH`/`UNCERTAIN` stay in the product bucket; runtime mode `active` only if the dev rule of ML_SPEC §17.7 passes, else `display_only`. Ground truth: a three-way `match_gold` label on the 386 VietTrust-Eval reviews and the VietTrust-Swap stress test (386 re-paired reviews, seed 2027). New research question (number 9 in v3.1.0, RQ5b since v3.2.0), policies P1+R and P1+R*, exploratory end-to-end comparison; C4 stays the only pre-registered end-to-end comparison.
- Not adopted from the addendum: a separate train/dev/test relevance corpus and a trained pairwise model (C2) — no labelled pairs at scale and beyond the two-person budget (kept under "Later"); sending `UNCERTAIN` reviews out of the product bucket — generic reviews would be lost and the report starved.
- Alternatives considered: listed in PROJECT_SPEC §12 (D-22).
- Affects: PROJECT_SPEC §0, §3.4, §4, §5, §6.2–§6.3, §7, §12–§13; DATA_SPEC §14; ML_SPEC §9, §17; SYSTEM_SPEC §1–§5, §8; annotation guideline 3.1.0; proposal.
- Evidence: `reproducibility/INSIGHT_DATA_FACTS.json` (`viettrust_swap_*`), `docs/history/ADDENDUM_v3.1.0_VI.md`.

### D-23 to D-27 — Third review: methodology fixes, scope tiers, own data (v3.2.0)
- Date / owner: 2026-10-18 / Thái Quang Huy, Nguyễn Văn Minh
- Context: an independent strict review (course rubric, ML methodology, proposal readability) before submitting the proposal. Recorded before any data was used for modelling.
- Decision: product groups for group CV (D-23); five RQs and Minimum / Target / Extension tiers, with R1, P2, losses L3/L4 and three M5 controls moved to Extension (D-24); VietTrust-Live recent-review set and product-page import, gated by a terms check (D-25); early freeze G2a so test labelling happens in weeks 8–10 (D-26); product-evidence contamination, the P_rand control and pooled claim precision for C4 (D-27). Also: M5 gets its own learning-rate grid; M1w/M2w join classical selection; the best classical model and M1c run on the 3-fold manifests; loss replaces L0 only beyond seed variation; the shuffled-description control recomputes the copy signal and has a pre-registered bootstrap criterion; RQ2 gets a paired product-cluster bootstrap under CV; bootstrap p-values with α = 0.05 and Holm for C1–C2; the I0 lexicon is edited from UIT data only; a majority-pair baseline IB; MatchGate's type list and its runtime rule use separate halves of dev; match labels are given in one shuffled pass mixing natural and swap items; realistic annotation times.
- Alternatives considered: listed per decision in PROJECT_SPEC §12; cutting MatchGate entirely was considered and rejected (it stays in Target, removable by the cut order).
- Affects: PROJECT_SPEC §4–§5, §7–§13; DATA_SPEC §6, §14–§15; ML_SPEC §3, §5, §7–§12, §16–§17; SYSTEM_SPEC §3.6; annotation guideline 3.2.0; ROADMAP; proposal.
- Evidence: `reproducibility/DATA_FACTS.json` (`product_groups`, regenerated group-fold supports).

### D-28 to D-30 — Backbone screen, product context as the headline, calendar (v4.0.0)
- Date / owner: 2026-10-18 / Thái Quang Huy, Nguyễn Văn Minh
- Context: comparison with the team's two VietTrust idea documents showed that v3.2.0 had moved the main ML contribution (context-aware ReviewGuard) to the Target tier and to RQ2; the course brief grades "performance of the final model against baselines"; a literature check found stronger Vietnamese backbones than PhoBERT-base for this dataset. Recorded before any data was used for modelling.
- Decision: (D-28) screen PhoBERT-base, ViSoBERT and BamiBERT for M4 on `cv3_row` (seed 42, same learning-rate grid), build M5 on the winner `B*`, screen the same three for I2 on UIT-ViSD4SA Dev; (D-29) RQ1 becomes the context question, RQ2 the model/backbone/imbalance question, M5 with product-group CV and the shuffled control moves to the Minimum tier and is never cut, the proposal title names product context; (D-30) milestones mapped to the faculty calendar 2026–2027.
- Safeguards (independent review, same day): PhoBERT-base stays unless a challenger wins by more than 0.005; RQ1's CV comparison and the shuffled control use seeds 13 and 2026; ViSoBERT is served publicly only after the licence confirmation of ROADMAP D12.
- Alternatives considered: PhoBERT only; large encoders; LLMs; ensembles (PROJECT_SPEC §12, D-28); keeping context as RQ2 in Target.
- Affects: PROJECT_SPEC §0, §4, §5, §8–§10, §12; ML_SPEC §3, §6, §7, §10–§12, §14, §16; DATA_SPEC §9–§11; SYSTEM_SPEC §2, §7, §9; AGENTS rules 13 and 17; ROADMAP; PROJECT_GUIDE_VI; DELIVERABLES; proposal.
- Evidence: ViSoBERT paper Table 4 and BamiBERT paper Table 2 (REFERENCES V19–V20); faculty calendar "Kế hoạch năm học 2026-2027".

### D-31 — VietTrust-Anchor, rules for the Live comparison, claim metrics per polarity (v4.2.0)
- Date / owner: 2026-10-23 / Thái Quang Huy
- Context: a review of the datasets before any modelling, annotation or labelled-example display (EDA D06 has not started) found three gaps. (1) RQ3c compares team-labelled 2026 reviews (VietTrust-Live, products new to the model) with corpus-labelled 2021 Test rows whose products are 99.3% in Train, so a drop would mix temporal shift with annotator shift and unseen-product shift; DATA_SPEC §15.4 could only name the confound. (2) 93.3% of Train reviews have 5 stars and 361 (2.5%) have 1–2 stars, so weaknesses may be too rare in VietTrust-Eval for the pooled claim metrics to say anything about them. (3) The Live rule fixed no minimum number of reviews per product, no category input for M5, and no Test slice for a single-platform comparison.
- Decision:
  1. **VietTrust-Anchor** (DATA_SPEC §16): 167 `P_bench` Train rows of "Điện Thoai - Máy Tính" outside the 40 VietTrust-Eval products, stratified by corpus label (NO-SPAM 80, SPAM-1 all 7 available, SPAM-2 40, SPAM-3 40), seed 2028, drawn by `scripts/insight_data_facts.py --anchor-manifest`; manifest SHA-256 `4a509cbc2147c6d81075ca5e8c1f6f0f9aa5ddfa944c91b24776796dfb9e78b3`. Both annotators label it blind after G2, in one shuffled pass with the VietTrust-Live items (≈ 42 min per person). Its labels measure annotator shift only: they never replace a corpus label and never train or tune anything. It is labelled only if VietTrust-Live is labelled.
  2. RQ3c is read through a four-step decomposition (DATA_SPEC §15.4): Test (corpus labels, seen products) → anchor with product-group out-of-fold predictions against corpus labels → the same predictions against team labels → Live against team labels. Descriptive, with product-cluster bootstrap intervals; H3c is unchanged.
  3. Anchor rows join the VietTrust-Eval rows in the exclusion filter of every labelled-example display until anchor labelling ends (AGENTS rule 7).
  4. VietTrust-Live: products need at least 5 reviews with text (the VietTrust-Eval threshold); the category input is "Điện Thoai - Máy Tính"; if Live comes from one platform, Test and anchor results are also reported on that platform's rows.
  5. End-to-end: claim precision and recall are also reported separately for strengths and weaknesses (secondary, exploratory), each only when its pool holds at least 10 claims; the number of gold weakness claims on VietTrust-Eval dev is recorded here when dev adjudication ends. C4 is unchanged.
- Alternatives considered: no anchor (RQ3c stays confounded, and the fix costs ≈ 42 min per person); an anchor with the natural label distribution (about one SPAM-1 row, so no per-class agreement); an anchor from every category (adds category shift); labelling the anchor in a separate, earlier pass (annotator state would differ from the Live pass); correcting corpus labels from the anchor (forbidden, AGENTS rule 4). Left to the team and **not** adopted here: extending VietTrust-Eval test by about 20 of the 120 unused eligible products (≈ 3.4 h per person; must be decided and drawn before test annotation starts) and an in-domain ReviewInsight training set from the unused products (≈ 400 reviews; Later tier unless decided before G2a).
- Affects: AGENTS rules 7 and 8a; PROJECT_SPEC §0, §4, §5, §7, §10, §12; DATA_SPEC §12, §15, §16; ML_SPEC §10.2, §17.2, §17.4; annotation guideline 3.3.0; ROADMAP D13, A06, N17, E03; IMPLEMENTATION_PLAN; `scripts/insight_data_facts.py`, `scripts/validate_docs.py`; README and data/README commands.
- Evidence: `reproducibility/INSIGHT_DATA_FACTS.json` (`viettrust_anchor_*`, regenerated 2026-10-23; every earlier key unchanged), `reproducibility/DATA_FACTS.json` (`train_only_rating_by_label`).

### ROADMAP D08, D09 — UIT-ViSD4SA clone and manifests verified
- Date / owner: 2026-10-23 / Thái Quang Huy (on SV1's machine; SV2 may re-run)
- UIT-ViSD4SA cloned with `core.autocrlf=false` at commit `0a503883101dd6ead3c55a4c4a3e382d35981c6a` (2022-10-04); the three `.jsonl` hashes and the `UIT-ViSFD.zip` hash match DATA_SPEC §13.1 and §13.3. `scripts/insight_data_facts.py` regenerated `INSIGHT_DATA_FACTS.json` byte-identically before D-31 was added; the VietTrust-Eval and VietTrust-Swap manifest hashes match DATA_SPEC §14.2 and §14.6.
- Environment: first checked in a throw-away Python 3.14 environment with numpy 2.5.3; after D-32, `INSIGHT_DATA_FACTS.json` and `DATA_FACTS.json` were regenerated in the project `.venv` (Python 3.11.9, pandas 3.0.5, numpy 2.4.6, scikit-learn 1.9.1, scipy 1.17.1): every count and all three manifest hashes are unchanged, only `numpy_version` now reads 2.4.6, and `DATA_FACTS.json` is byte-identical.

### D-32 — Python 3.11 with numpy 2.4.6 and scipy 1.17.1; Kaggle runs Python 3.13
- Date / owner: 2026-10-23 / Thái Quang Huy (SV2 applies it in D02)
- Context: the pinned `numpy==2.5.3` (README, CONTRIBUTING, IMPLEMENTATION_PLAN 3.1 and D02) declares `Requires-Python >=3.12`, while the project pins Python 3.11 (IMPLEMENTATION_PLAN 3.1 and D02, CI, SYSTEM_SPEC §9.1). It cannot be installed in the project `.venv`, so the facts files could only be regenerated outside the project environment. Kaggle's current image is built on the Colab runtime with Python 3.13 (Kaggle/docker-python `Dockerfile.tmpl`, checked 2026-10-23), so the GPU environment differs from the local one in any case; `scipy` was unpinned and resolves to 1.17.1 on 3.11 but 1.18.1 on 3.13.
- Decision: keep Python 3.11 for the laptops, CI and Docker; pin `numpy==2.4.6` (newest numpy with Python 3.11 wheels) and `scipy==1.17.1`, with `pandas==3.0.5` and `scikit-learn==1.9.1` unchanged. `pip install --dry-run --only-binary=:all:` resolves this exact set for CPython 3.11 and 3.13 on `win_amd64` and `manylinux_2_28_x86_64`. Every later pin (D02: torch, transformers, tokenizers, lightgbm…) must also have wheels for both 3.11 and 3.13. `INSIGHT_DATA_FACTS.json` is regenerated in the project `.venv`; only its `numpy_version` field changes (2.5.3 → 2.4.6).
- Alternatives considered: move to Python 3.12 or 3.13 everywhere (both laptops reinstall Python, Docker base image changes, `py_vncorenlp`'s Java bridge needs wheels for the new version, and nothing in the project needs numpy 2.5); keep numpy 2.5.3 and regenerate facts in a separate environment (the documented environment could no longer reproduce its own facts files).
- Affects: README and CONTRIBUTING install commands; IMPLEMENTATION_PLAN 3.1, 3.2 and D02; `reproducibility/INSIGHT_DATA_FACTS.json` (`numpy_version`).
- Evidence: regenerated facts compared with `diff` and `cmp` (this entry and the D08/D09 entry); the dry-run resolutions above.

### ROADMAP D10 — Marketplace terms and robots check: Tiki allowed with conditions, Shopee not allowed
- Date / owner: 2026-10-23 / Thái Quang Huy (decision). Until this entry was written, only the public terms pages, the operating-rules PDF and the `robots.txt` files below were read; no listing, product, review or API request was sent.
- **Shopee** — Terms of Service <https://help.shopee.vn/portal/article/77243> (posted 22/9/2026, effective 5 days later). Clause 3.1 forbids using robots, spiders or other automated or manual tools to track, collect or copy Shopee content without Shopee's prior written consent (consent deemed only for basic search engines) and forbids copying or modifying any part of the site; clause 6.2(k) forbids access through automated software. `robots.txt` (<https://shopee.vn/robots.txt>) does not disallow `/api/` for `User-agent: *`, but the terms prevail. Conclusion: **not allowed** without written consent.
- **Tiki** — Terms of use <https://hotro.tiki.vn/knowledge-base/post/850-dieu-khoan-su-dung> ("Cập nhật lần cuối: 1 năm trước", read in a browser): no clause mentions robots, crawlers or automated collection; section 5 (Quyền sở hữu trí tuệ) forbids changing, modifying, distributing or commercially exploiting any material on the site, including text, without Tiki's prior written permission. Operating rules (Quy chế hoạt động, No. 01/2023/QC of 11/05/2023, 83 pages; PDF <https://tiki.vn/_desktop-next/static/docs/TIKI_Quy_che_hoat_dong_Website_110523.pdf>, linked from <https://tiki.vn/quy-che-hoat-dong-sgdtmdt>): no clause on robots, crawlers or reading public data; pp. 49 and 74 forbid customers and sellers from using any program or tool to interfere with the system or alter its data structure, and any activity meant to interfere with, sabotage or intrude into it; p. 75 (v) reserves Tiki's ownership and lawful use of content created on the platform. `robots.txt` (<https://tiki.vn/robots.txt>, `User-agent: *`) disallows `/api/v2/me/`, `/api/v2/reviews/writable`, `/customer/review`, `/v1/private/` and account/checkout paths, but not `/api/v2/reviews`, `/api/v2/products` or product pages; no crawl delay.
- Conclusion: **Tiki allowed, with conditions** — the non-commercial course study of DATA_SPEC §15.2 only: ≤ 300 reviews of 20 products, ≥ 1 s between requests, descriptive User-Agent without personal data, public endpoints without login or cookies, nothing modified, reviewer identity dropped on ingestion, rows never redistributed, only aggregates published. Reading about a hundred public pages at that rate neither interferes with the system nor changes its data. **Shopee not allowed.**
- Consequences: VietTrust-Live and the import feature (R09) use Tiki only. Tiki is also where 155 of the 219 corpus products of "Điện Thoai - Máy Tính" come from, and per DATA_SPEC §15.4 the Live result is also compared with the Tiki rows of Test and of VietTrust-Anchor (label shares differ strongly by platform, DATA_SPEC §6). R09 shows a user the reviews of a product page the user chooses and stores nothing; it follows the same conditions (SYSTEM_SPEC §3.6).
- Private copies of the documents as read are kept in `data/live/terms/` (not in Git).

### ROADMAP D11 — VietTrust-Live selection rule (fixed and committed before the first collection request)
- Date / owner: 2026-10-23 / Thái Quang Huy. Implemented by `scripts/collect_live.py`.
- **Products: 20**, split over three public Tiki category listings in proportion to the product types of the corpus category "Điện Thoai - Máy Tính" (`P_bench` Train, 219 products; product-name keywords give 83 accessories, 62 phones or tablets, 18 computers and 56 unmatched; largest-remainder rounding over the 163 matched): **8** from "Điện Thoại - Máy Tính Bảng" (category 1789), **2** from "Laptop - Máy Vi Tính - Linh kiện" (1846), **10** from "Thiết Bị Số - Phụ Kiện Số" (1815). If an ID names a different category, the category with that exact name is used and the correction is noted here before any review request.
- **Order:** each listing sorted "Bán chạy" (`top_seller`), walked in listed order over at most 3 pages of 40 items; sponsored items, repeated product IDs and repeated normalized names are skipped.
- **Eligibility and reviews:** a product is taken when at least 5 reviews with non-empty text, written on or after 2025-01-01, are found among its 100 most recent reviews (newest first, pages of 20); it keeps the 15 most recent of them. A category stops once its quota is filled; a shortfall is recorded, never filled by relaxing the rule.
- **Kept fields:** product ID, name, URL, Tiki category path, description (HTML removed); per review: text, star rating, date. Reviewer names and IDs, avatars, images, review IDs, order data and seller replies are dropped before anything is written to disk; phone numbers, emails and URLs in review text become `<PHONE>`, `<EMAIL>`, `<URL>`. Listing and product responses are kept raw; review responses are kept only in that sanitized form, which is how DATA_SPEC §15.2 items 3 (keep raw responses) and 4 (drop personal data on ingestion) are reconciled.
- **Model input:** category "Điện Thoai - Máy Tính" for every product (DATA_SPEC §15.2).
- **Politeness:** at least 1 s between requests, a descriptive User-Agent without personal data, no login or cookies; stop at the first HTTP 403 or 429.
- **Blindness:** the script prints counts only; nobody reads the collected reviews before A06, where they are labelled blind and mixed with VietTrust-Anchor.
- **Outputs:** `data/live/` (private), `reproducibility/LIVE_FACTS.json` (counts, dates, hash, no text).
- **Result (2026-10-23, after the rule above was committed in `1b25946` (pull request #3) and pushed):** 87 requests, none refused; the category names matched the IDs. 16 products and 178 reviews (2025-02 to 2026-10); "Điện Thoại - Máy Tính Bảng" yielded 4 of its 8 products (92 of 106 listed items had fewer than 5 reviews, 8 had fewer than 5 recent text reviews, 2 were repeats), the two other categories filled their quotas. The shortfall stays: the set is 4 phones or tablets, 2 computers and 10 accessories. Stored review files keep only text, rating and time; no phone number, email or URL remained in the kept texts. Dataset SHA-256 `3768cb000acb25c71bc18ff77d4be3545a64b248e45ebd56e2bc20cdb585684a` (DATA_SPEC §15.6). The set cannot be re-collected identically, so the private file must be backed up.

### D-33 — VietTrust-Live v2: a supplementary phone/tablet slice inside the D10 cap (fixed before the first v2 request)
- Date / owner: 2026-10-24 / Thái Quang Huy (prepared with an AI coding assistant). This entry and `configs/live/live_v2.yaml` are committed before any v2 request; no review text, label or model output was looked at to write them.
- Context: v1 has 4 phones or tablets instead of the 8 its rule targeted. The stored v1 listing responses (no new request) show why: Tiki's "Điện Thoại - Máy Tính Bảng" listing (category 1789) held only 106 items on 2026-10-23 (`paging.total` = 106, 3 pages), v1 examined all of them, 12 had at least 5 listed reviews, and only 4 had 5 text reviews since 2025-01-01. The type is therefore missing by structure, not by chance, and no rerun of the v1 rule can fill it. The v1 stored review pages also confirm the order assumption of the rule: `sort=id|desc` returned non-increasing creation times in all 279 adjacent pairs.
- Terms re-check (2026-10-24, before any request): Tiki's terms page (rendered in a browser; version effective 28/06/2023, "Cập nhật lần cuối: 1 năm trước") still has no clause on robots, crawlers or automated reading, and the intellectual-property clause of section 5 is unchanged. `robots.txt` (SHA-256 `c229d37cccdf2753dbb5282645b03ae6d9cce579fb568201104aa83ede24cfe9`, private copy in `data/live/terms/`) still disallows `/customer/review`, `/api/v2/reviews/writable`, `/api/v2/me/` and `/v1/private/`, not `/api/v2/reviews`, `/api/v2/products` or `/api/personalish/`. The D10 conditions are read as a cap on every Live version together: at most 20 products and 300 reviews, ≥ 1 s between requests, a descriptive User-Agent, no login or cookies, identity dropped on ingestion, no redistribution. A larger collection is **not** covered by D10 or by robots.txt and needs Tiki's written permission first.
- Decision: collect VietTrust-Live v2 with `configs/live/live_v2.yaml` (file SHA-256 `4093f43b81f2bbc1130211395bb63795c0c5fe30c8bd6f71de2ee447468ff8b5`) through `scripts/collect_live_v2.py` and `src/reviewtrust/data/tiki.py`: category 1789 only, quota 4 products; the same listing frame as v1 (best sellers, at most 3 pages of 40); v1 products excluded by ID and normalized name; a product needs at least 5 listed reviews and at least 5 text reviews dated on or after **2024-01-01** among its 100 most recent; it keeps the 15 most recent of them; at most 80 requests, robots.txt checked first, stop at the first HTTP 403 or 429, network errors and 5xx retried twice. v1 + v2 stay within the cap (16 + 4 products, at most 178 + 60 reviews). A shortfall is recorded, never filled by relaxing the rule further. Output: `data/live/v2/` (private) and `reproducibility/LIVE_V2_FACTS.json` (counts and hashes only).
- Use (fixed now): v1 stays the primary RQ3c set exactly as DATA_SPEC §15 defines it. v2 items join the single blind A06 pass (shuffled with v1 and the anchor; at most 60 more items, about 15 minutes per person). v2 is reported separately: v2 alone (descriptive), and v1 ∪ v2 as a secondary sensitivity analysis with product-cluster bootstrap intervals. Every Live analysis is also split by review year, because v2 admits 2024 reviews. Never training, tuning or any choice before the Test event (AGENTS rule 8a).
- Alternatives considered: fill the 4 slots with computers or accessories under the 2025 rule (keeps the recency window but moves the type mix further from the corpus category, 62 phones/tablets of 163 matched products); lower the review threshold (fewer reviews per product, weaker per-product summaries); a second platform (Shopee forbidden by D10; Lazada and others have no recorded terms check and third-party reports describe CAPTCHA and IP limits, which the project must not work around); a larger collection (outside the D10 conditions; a permission request to Tiki is drafted in `docs/data/DATA_UPGRADE_VI.md`).
- Affects: `configs/live/live_v2.yaml`, `src/reviewtrust/data/tiki.py`, `src/reviewtrust/data/live.py`, `scripts/collect_live_v2.py`, `scripts/collect_live.py` (now refuses to overwrite v1), `reproducibility/LIVE_V2_FACTS.json`; DATA_SPEC §15 and the annotation guideline §11 are updated after the collection with the real counts.
- **Result (2026-10-24, after the rule was committed in `1468352`):** 13 requests (robots.txt, 3 listing pages, 1 product, 8 review pages), none refused, no retry. The listing held 110 items: 95 had fewer than 5 listed reviews, 4 were v1 products, 3 were repeats, and the other 8 (the same 8 that v1 rejected) had at most 4 text reviews since 2024-01-01. **v2 is empty by rule** (0 products, 0 reviews; file SHA-256 `ff2d770d6973ec8bdb343f8bb5d4fb140b8c71ff766bff9e79d5c9b0b2ad5506`). Order check: 0 newer-after-older in 37 adjacent pairs. Conclusion: Tiki cannot supply phones or tablets with enough text reviews, even with a 2024 window; the v1 type shortfall is structural and is reported as a limitation, not filled.

### D-34 — VietTrust-Live v3: complete the product count with the v1 rule unchanged (fixed before the first v3 request)
- Date / owner: 2026-10-24 / Thái Quang Huy (prepared with an AI coding assistant). Recorded and committed before any v3 request. Only collection yields (counts of listed items and text reviews) were seen; no review text, label or model output.
- Context: D-33 showed that no phone or tablet can be added; the D10 cap still leaves 4 products and at most 122 reviews. D-33 listed "fill the slots with computers or accessories under the 2025 rule" as the alternative.
- Decision: collect v3 with `configs/live/live_v3.yaml` (file SHA-256 `c7bf7481abaa53bbc46cf714c4f391339760f112b907d1d646d15f90235597c0`): exactly the v1 eligibility (at least 5 listed reviews; at least 5 text reviews dated on or after 2025-01-01 among the 100 most recent; keep the 15 most recent), on the two other v1 listings, quota 1 from "Laptop - Máy Vi Tính - Linh kiện" (1846) and 3 from "Thiết Bị Số - Phụ Kiện Số" (1815). The allocation re-splits the 16 non-phone slots of the cap in the corpus ratio of accessories to computers (83 : 18 → 13 : 3 by largest remainder; v1 has 10 : 2). v1 and v2 products are excluded by ID and normalized name. Same politeness, budget (80 requests) and stop rules as v2.
- Use (fixed now): v1 stays the primary RQ3c set unchanged. Because v3 applies the v1 eligibility to listing snapshots one day later, v1 ∪ v3 is the secondary Live set (20 products), reported with product-cluster bootstrap intervals next to v1 alone; v3 items join the single blind A06 pass. Never training, tuning or any choice before the Test event.
- Alternatives considered: stop at 16 products (fewer product clusters for RQ3c; the cap allows 4 more); give all 4 slots to accessories (moves the type mix further from the corpus); relax eligibility for phones again (D-33 already showed no product qualifies with 2024; going lower would mean products with fewer than 5 text reviews).
- Affects: `configs/live/live_v3.yaml`, `src/reviewtrust/data/live.py` (v3 path), `reproducibility/LIVE_V3_FACTS.json`, `data/live/v3/` (private).

### Pending entries (fill in when they happen)

- D-31: number of gold weakness claims on VietTrust-Eval dev (after dev adjudication).
- ROADMAP D07: context-eligibility count `E(x)` after preprocessing.
- ROADMAP N02: measured epoch times and any budget cut.
- ROADMAP D12: ViSoBERT public-serving confirmation (or the fallback taken).
- ROADMAP N03 and N13: the selected ReviewGuard backbone `B*` and the I2 backbone, with their learning rates and screen tables.
- ROADMAP N10: M5 promotion decision with the numbers of ML_SPEC §7.4.
- ROADMAP N15: runtime ReviewInsight model choice (ML_SPEC §16.6).
- ROADMAP N19: MatchGate runtime mode (`active` or `display_only`) with the dev numbers of ML_SPEC §17.7.
- ROADMAP T01: instructor feedback on the proposal, and a written copy of the page-limit permission (D-19).
