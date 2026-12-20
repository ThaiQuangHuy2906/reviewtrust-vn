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
- **Result (2026-10-24, after the rule was committed in `5b5da9c`):** 34 requests, none refused, no retry; quotas filled (computers: 8 listed items examined, 1 selected; accessories: 31 examined, 3 selected, 10 skipped as v1 products). 4 products, 37 reviews (5–14 per product; 2025: 24, 2026: 13; ratings 1★ 2, 3★ 1, 4★ 1, 5★ 33); order check 0 newer-after-older in 87 adjacent pairs; dataset SHA-256 `9aa6e75a248f4e93bb8f52fe44c942a29815090cfbdf081388cb122a7501893a`. v1 ∪ v3: 20 products, 215 reviews; the single A06 pass now holds 178 + 37 + 167 = 382 items (≈ 1.6 hours per person at 15 s per item).
- **Leakage audit of all Live versions** (`reproducibility/DATA_AUDIT.json`, counts only): no Live product ID occurs in ViSpamReviews; 2 of the 20 products (1 in v1, 1 in v3) have exactly the normalized name of a corpus product under a different Tiki ID; 31 Live reviews (24 v1, 7 v3) exactly match a corpus text, all short (27 have one or two words, the longest 26 characters); 4 Live reviews have a near-duplicate (Jaccard ≥ 0.8) in the corpus; none matches UIT-ViSD4SA. **Pre-registered sensitivity analysis** (fixed now, before any Live label exists): every RQ3c Live number is also reported without the 2 same-name products.

### D-35 — Data pipeline in `src/reviewtrust`, frozen fold manifests (D04) and environment findings
- Date / owner: 2026-10-24 / Thái Quang Huy (prepared with an AI coding assistant on branch `data/upgrade-20261024`).
- Decision: implement the data slice of IMPLEMENTATION_PLAN §4.2 with its agreed names (`data/vispam.py`, `groups.py`, `visd4sa.py`, `manifests.py`, `eval_sets.py`, `text/normalize.py`, `text/copy_signal.py`) plus `data/storage.py` (atomic, write-once files), `fingerprints.py` (every recorded hash in one place, tested against the facts files and DATA_SPEC), `quality.py`, `dedup.py`, `live.py`, `tiki.py`, `annotations.py`, `annotation_io.py` and `text/informal.py`, each with tests (77 tests; `pytest -m "not data"` needs no private data).
- Deviations from the plan, recorded here: (1) `load_benchmark` keeps its name and canonical columns but loads Train only by default and has `with_labels=False` for label-free Dev/Test checks, and never returns the authors' `clean_*` columns unless asked for R1 (AGENTS rules 3 and 10); (2) `pyproject.toml` pins only the core and `dev`/`eda` extras — ROADMAP D02 (SV2) still adds the `ml`, `serve` and `e2e` extras, the torch/transformers/tokenizers/lightgbm/safetensors/py_vncorenlp pins after the backbone loading check, `configs/backbones.yaml` and `requirements.lock`; (3) the week-4 note asked for no code in `src/` before D02 merges; this branch creates the skeleton, so D02 must be rebased onto it (only `pyproject.toml` can conflict).
- Environment findings: `pip install -e .` fails on Windows with Python 3.11 when the checkout path holds characters outside the ANSI code page (setuptools writes the editable `.pth` file in that encoding; both team laptops use Vietnamese folder names), so pytest uses `pythonpath = ["src"]` and scripts put `src/` on `sys.path` (they run with `python -I`, which ignores `PYTHONPATH`); CI on Linux installs the package normally. With `core.autocrlf=true` and no `.gitattributes`, the working copy of `reproducibility/INSIGHT_DATA_FACTS.json` had CRLF endings, so a byte comparison with a regenerated file failed although both facts files regenerate byte-identically to the committed blobs; `.gitattributes` now keeps JSON, YAML, Python and TOML files LF.
- D04 done: the four fold manifests were created once on 2026-10-24 with scikit-learn 1.9.1 and stored privately in `data/manifests/`; `reproducibility/folds.md` holds their SHA-256 and class supports; the group supports equal `group_fold_support` of `DATA_FACTS.json`; a second run was a no-op. They are never regenerated.
- DX1 diagnostic (Train only, frozen `cv5_row` and `gcv5_product`): a fixed character TF-IDF + logistic regression measures (a) the gap between row CV and product-group CV and (b) raw vs `project_light_v1` text. It is not a registered model and chooses nothing; results in `reproducibility/diagnostics/dx1_char_lr.json`. Pooled out-of-fold macro-F1 (ML_SPEC §1.1): `cv5_row` raw 0.6605, normalized 0.6662; `gcv5_product` raw 0.6619, normalized 0.6638; fold-level SD ≈ 0.013. Reading: (a) for a review-only model, product overlap does not inflate the row-CV estimate (gap −0.001 raw, +0.002 normalized), so a row-vs-group gap of M5 can be attributed to the description context — product-group CV is the decisive RQ1 control, not a formality; (b) `project_light_v1` changes macro-F1 by +0.006 (row) and +0.002 (group), within fold variation: its demonstrated benefit is training–serving consistency (NFC: 215 Train reviews and 988 of 1,669 descriptions are not NFC), not accuracy.

### D-36 — Wording: agreement and oracle numbers are reference points, not ceilings (no rule changes)
- Date / owner: 2026-10-24 / Thái Quang Huy.
- Context: DATA_SPEC §4, PROJECT_SPEC §4 (RQ4) and §13, ML_SPEC §16.5, IMPLEMENTATION_PLAN A03, ROADMAP A03 and PROJECT_GUIDE_VI called the corpus κ (0.68), the annotators' calibration F1 or the oracle policy P* a "ceiling". Cohen's κ between annotators is chance-corrected agreement, not an upper bound on a model's F1 against majority-vote labels; a model trained on UIT-ViSD4SA can match UIT gold more closely than a different annotator team; ML_SPEC §17.1 already states that P* is not a guaranteed upper bound.
- Decision: replace "ceiling"/"mức trần" by "human reference point"/"mốc tham chiếu" in those eight places; no number, rule or metric changes.

### D-37 — External corpora screened on 2026-10-24 (source ledger; details in `docs/data/DATA_UPGRADE_VI.md`)
- Accepted: **ViLexNorm** (Nguyen, Le, Nguyen, EACL 2024; GitHub `ngxtnhi/ViLexNorm` commit `1070c6b9`; CC BY-NC-SA 4.0; 10,467 informal/normalized comment pairs from social media) — only its train split, only to derive `configs/text/informal_lexicon_v0.yaml` (265 informal tokens with counts) for coverage counts and as candidates for the robustness teencode dictionary (ROADMAP N18 still chooses and freezes it by hand). It is never a model input; it shares no text with ViSpamReviews (0 exact, 0 near).
- Audited and rejected for training and evaluation: **ViOCD** (Hugging Face `tarudesu/ViOCD` revision `25e18516`; research use only; 5,484 reviews, binary complaint label, domains app/fashion/cosmetic/mobile). Its label does not map to any VietTrust label; 80 ViOCD rows exactly match 40 ViSpamReviews texts, 40 of them **Test** texts, and 51 have a near-duplicate in ViSpamReviews; 432 rows are internal duplicates. Kept privately for the record only.
- Rejected without download: UIT-ViSFD for training (D-14); ViSpamReviews v1 for training (same texts in another split assignment, its Train holds v2 Test texts); VLSP 2018 ABSA (restaurant/hotel, other aspect scheme, registration); VLSP 2023 ComOM (comparative quintuples); Vi-CloABSA and the lipstick ABSA set (other aspect schemes; licence not confirmed); AIVIVN 2019 (sentence-level sentiment, unclear licence); scraped Shopee/Tiki dumps on Kaggle or Hugging Face (unclear provenance; Shopee's terms forbid scraping). Not attempted: Lazada and other marketplaces (no terms check recorded; third-party reports of CAPTCHA and IP limits, which the project does not work around).

### D-38 — Decode HTML entities before preprocessing (adopted 2026-10-30)
- Date / owner: 2026-10-24 / Thái Quang Huy (proposal for the team; decide before D05 is merged and before N06 builds the description cache).
- Evidence (`reproducibility/DATA_AUDIT.json`): 145 of 1,669 unique ViSpamReviews descriptions contain HTML entities (`&amp;` 186 times, `&gt;` 56, `&lt;` 39, and escaped Vietnamese letters such as `&agrave;` 31, `&ecirc;` 19, `&aacute;` 11); 5 contain control characters, 7 zero-width characters and 1 a replacement character; no review contains an HTML remnant. VietTrust-Live and the product-page import decode entities (`html_to_text`), so the same product text would reach M5 differently in training and at serving time.
- Proposal: `project_light_v2` = `html.unescape` before step 1 of `project_light_v1`, applied identically to reviews and descriptions; preprocessing version recorded in every run (DATA_SPEC §9.3). Alternatives: keep v1 and document the mismatch; decode descriptions only.
- Adoption / owner: 2026-10-30 / Thái Quang Huy confirmed that the team agreed to v2 in this session. Apply `html.unescape` exactly once before the unchanged steps 1–3, to both reviews and descriptions in training and serving. Keep raw corpus bytes, group construction and frozen folds unchanged. Record `project_light_v2` in future runs, caches and bundles; never reuse a v1 text cache as v2. Clause offset maps must include entity decoding and point to the full original entity range. This is a consistency decision, not an observed F1 improvement. D05 remains Minh's implementation task.

### D-39 — Proposal, not adopted: in-domain ReviewInsight training set; recommendation against extending VietTrust-Eval test
- Date / owner: 2026-10-24 / Thái Quang Huy (proposal; D-31 left both items to the team; decide before G2a, week 8).
- Evidence (`reproducibility/CANDIDATE_POOLS.json`, label-free pool sizes; one aggregate design check with Train labels): after removing the 40 VietTrust-Eval products, the 7 products that share a description group with them (D-23) and every VietTrust-Anchor row, the "Điện Thoai - Máy Tính" Train pool holds **1,053 reviews of 171 products** (2 rows that exactly copy an Eval test text removed; ratings 1–3★: 56 rows). Removing whole products that hold an anchor row instead leaves only 34 eligible products (282 rows).
- Recommendation 1 — **do not extend VietTrust-Eval test** from this pool: because the anchor sample was stratified by spam label, both ways of protecting anchor blindness are label-correlated. The eligible pool has 25.1% spam rows; excluding anchor products leaves 17.0% and no SPAM-1, excluding anchor rows leaves 20.5% and no SPAM-1. An extension would bias the end-to-end metrics (C4) toward cleaner products. Keep the 30-product test set and report its wide intervals.
- Proposal 2 — **VietTrust-InDomain** (additional training data for ReviewInsight, model IDs I1-D/I2-D): 400 reviews drawn from the 1,053-row pool by a seeded sampler written before the draw (all 1–4★ rows, the rest 5★ with at most 3 reviews per product), aspect labels by the guideline, single annotation split between the two annotators with a 20% double-annotated overlap for κ (≈ 3 h per person at 45 s per review), annotated before G2a. Experiment registered before training: I1 vs I1-D (same C/τ grid on UIT-ViSD4SA Dev) on VietTrust-Eval test (gold NO-SPAM, primary) and UIT-ViSD4SA Test (to show no regression), with product-cluster bootstrap intervals; I1-D runs as an "additional data" condition and never replaces the registered ladder unless the runtime rule of ML_SPEC §16.6 is amended before G2a. Sampling bias toward low ratings is stated; the set is never used to estimate any distribution.

### D-40 — VietTrust-Shopee-Extra v1: unlabelled Shopee development pool (scope change requested by the user)
- Date / owner: 2026-10-24 / Thái Quang Huy (decision by the user, implemented with an AI coding assistant on branch `data/shopee-extra-v1-20261024`). Recorded and committed before any request to Shopee.
- Context: D10 (2026-10-23) found that Shopee's Terms of Service, clause 3.1, forbid using robots, spiders or other automated or manual tools to track, collect or copy Shopee content without Shopee's prior written consent, and concluded "not allowed". That finding is unchanged: **Shopee has not granted permission.** The user directly instructed that D10 no longer blocks this task, for internal, non-commercial study and research, with the dataset never sold or published. The legal and terms risk of that choice rests with the user's decision; this entry records it, it does not reinterpret the terms.
- Decision: build and run a Shopee collector under `configs/data/shopee_extra_v1.yaml`: public content a visitor sees without logging in; one thread; at least 3 s between active requests; budget pilot 5 products × 20 reviews, main target about 60 products and 3,000 unique reviews, hard cap 100 products, 5,000 reviews, 2,000 data requests; stop the source at HTTP 403, a CAPTCHA/verification page or a login wall; at a 429 wait `Retry-After` once, stop at the next; no account, proxy, signature forging, replayed tokens or guessed endpoints. The 20-product/300-review cap of D10/D-33 applies to VietTrust-Live only, not to this pool.
- Role: an unlabelled development pool (data group B), kept apart from both benchmarks, the frozen folds, VietTrust-Eval/Swap/Anchor, every VietTrust-Live version and every Dev/Test set; never an independent holdout. Training use stays pending under D-39. Reviewer identity is dropped on ingestion; rows stay private (`data/external/shopee/v1/`); only aggregate facts are published.
- Method record (2026-10-24, 14:50–14:53 ICT, after this entry was committed in `525aa16`; evidence kept privately in `data/external/shopee/v1/probe/`, header values removed):
  1. `robots.txt` (2 requests; the first response could not be written to disk by curl, so it was fetched again; SHA-256 `4b813628672ad7a6598d25a492caeff294117245b2494794788a58497489f141`): for `User-Agent: *` it disallows cart, checkout, user, order and similar-product paths and `/search*searchPrefill`, not `/api/`, product pages or `/search?keyword=`.
  2. One page load of `https://shopee.vn/search?keyword=điện thoại` in a normal Chrome browser driven by Playwright, not logged in. The page itself called `GET /api/v4/search/search_items` (HTTP 200) with headers generated by Shopee's security script (`x-sap-sec`, `x-sap-ri`, `af-ac-enc-dat`, `x-sz-sdk-version`), then redirected to `/verify/traffic/error?...&is_logged_in=false&type=4`, which showed "Cần đăng nhập — Có vẻ như bạn chưa đăng nhập. Đăng nhập để tiếp tục". Classification: **login wall** (not an environment, URL, parser, JavaScript or endpoint-change error: the network worked, the page rendered and its own API call returned 200).
  3. One page load of `https://shopee.vn/` (after a 5 s pause), redirected to `/verify/captcha?...&scene=crawler_item` showing a slider CAPTCHA ("Xác nhận để tiếp tục — Vui lòng xác thực bạn không phải người máy"). Classification: **CAPTCHA, crawler detection**.
  4. A planned single load of one product page (URL found through a web search engine) was not sent: the session's permission guard refused it as bot-check circumvention after the CAPTCHA, which matches this entry's stop rule.
- **Result: the Shopee source is stopped.** 0 products, 0 reviews collected; no CAPTCHA was attempted, no login, account, proxy, other browser profile or signature replay was tried. A plain HTTP client would need the security headers that only Shopee's script produces, i.e. forged or replayed signatures, which this decision forbids. Seed URLs would not remove the CAPTCHA observed on the home page; they are useful only if the same unauthenticated browser access is later shown to work without a challenge. The source-agnostic pool pipeline (`src/reviewtrust/data/extra_pool.py`, `access.py`) is built and tested with fixtures only and is ready for any source that is verified as accessible.

### D-41 — VietTrust-Extra v1: multi-source unlabelled development pool (user's request to enrich the data from any site)
- Date / owner: 2026-10-24 / Thái Quang Huy (decision by the user after D-40 stopped Shopee: "find every way to enrich the dataset, Lazada, Shopee or any other site"), implemented with an AI coding assistant on branch `data/extra-pool-v1-20261024`. Recorded and committed before the first data request to any new source.
- Scope: the D-40 pool design (role, schema `extra_review_v1`, components A/B, budgets, stop rules) applied to every source that a visitor who is not logged in can read without a challenge: Tiki (endpoints verified on 2026-10-23/24), Thế Giới Di Động, CellphoneS, FPT Shop, Hoàng Hà Mobile and Lazada, phones/tablets, computers and accessories only. Terms of use were read (summaries, links and dates in `docs/data/DATA_UPGRADE_VI.md` §17); several forbid copying or automated collection without consent (Lazada, FPT Shop) or allow only personal or internal non-commercial use (Thế Giới Di Động): as in D-40, the user decided these clauses do not block this internal, non-commercial study; **no site has granted permission**. Kept as hard rules: every request must be allowed by the site's `robots.txt` (wildcards included) and respect its `Crawl-delay`; at least 3 s between requests; no login, account, proxy, CAPTCHA solving, forged or replayed signatures or guessed endpoints; stop a source at HTTP 403, a challenge or a login wall, at a second HTTP 429.
- Budget per source: pilot 5 products × 20 reviews, then target about 60 products and 3,000 unique reviews (25 phones/tablets, 15 computer items, 20 accessories), cap 100 products, 5,000 reviews, 2,000 data requests; overall cap 15,000 reviews. A source's rule file `configs/data/<source>_extra_v1.yaml` (selection frame, order, endpoints as observed) is committed before its pilot.
- Separation: never part of the benchmarks, folds, VietTrust-Eval/Swap/Anchor or any Dev/Test set; never a holdout. The Tiki pool excludes every VietTrust-Live product. Because Tiki-Extra comes from the platform and period of VietTrust-Live, any model trained with it is an "additional data" condition that is never used for the RQ3c out-of-time comparison; the registered ladder stays ViSpamReviews-only. Training use stays pending under D-39.
- Access record (2026-10-24, written after the observation step and before any pilot request; evidence in the private `data/external/<source>/v1/probe/` folders, details in `docs/data/DATA_UPGRADE_VI.md` §17):
  - **Tiki: verified.** Listing, product and newest-first review requests are those of the Live collector; component B uses `sort=id|desc,stars|1|3|2`, the value the product page sent when the 1-, 3- and 2-star filters were ticked. robots.txt disallows only `/api/v2/reviews/writable` and account paths among `/api/`. Rule file `configs/data/tiki_extra_v1.yaml`; the pool also excludes the 950 Tiki products of the ViSpamReviews benchmark (all splits), not only Live products.
  - **Thế Giới Di Động: verified.** Category and product pages (HTML, schema.org JSON-LD) and the review list the product's review page loads (`POST api.thegioididong.com/.../Comment/Product/Code`, `pageIndex` 0, `pageSize` 20, `score` 0 for the default newest-first view, 1/2/3 for the star filters — all four values observed). No other `pageIndex` was observed, so at most 20 reviews per view are read. `www` robots.txt sets `Crawl-delay: 5`, applied to every request; the API host has no robots.txt. Rule file `configs/data/tgdd_extra_v1.yaml`.
  - **FPT Shop: not collected.** The product page server-renders the rating summary and one or two comments (29 ratings shown on the observed phone); scrolling and the review section triggered no review request and there is no load-more control. About 1 text review per 1.2 MB page is too little to justify the requests.
  - **CellphoneS: not collected (not verified).** Three phone pages had no reviews in their page state, so no review-list request was observed. The pages also issue a `subscriptions` GraphQL query that returns customers' names and phone numbers; it is never called.
  - **Hoàng Hà Mobile: not collected.** The review list loads from `POST /ajax/review`; robots.txt disallows `/Ajax/`. Path matching is case-sensitive under RFC 9309, but the site itself serves `/Ajax/…` and `/ajax/…` as one folder, so the rule is treated as covering the review endpoint.
  - **Lazada: not collected.** Search and product pages loaded without a challenge, but the review list comes from a signed `mtop` request (`acs-m.lazada.vn`, `sign=…`, `AntiCreep=true`, `isSec=1`); a script cannot reproduce it without generating the signature, which this decision forbids, and driving a browser page by page (or screenshots with OCR, which the user proposed twice on 2026-10-24) would go around that anti-collection measure. Declined; the alternative offered is a published Lazada/Shopee corpus with a clear licence.
  - **Correction to the scope paragraph above.** The terms summaries it cites were not yet written when D-41 was committed, and they came from site-restricted web searches (2026-10-24), not from reading each page. Thế Giới Di Động's main user agreement (`/thoa-thuan-su-dung-trang-mxh`) was read directly before any pilot request: it forbids copying or selling posted content (comments included) **for commercial purposes** and copying or distributing it **to third parties** without consent, and it has no clause on robots. The "personal or internal non-commercial use" wording belongs to the terms of `vieclam.thegioididong.com`, a sub-site. Lazada (English terms: no data-mining or scraping software, no automated bots), FPT Shop (unauthorised copying of site content forbidden) and CellphoneS (no commercial use without written permission; no program that interferes with the system) are recorded from those searches only. As before, no site has granted permission; the user's decision covers internal, non-commercial, non-redistributed use only. For Tiki this decision also sets aside D-33's condition that a collection larger than the D10 cap first needs Tiki's written permission: that permission has not been asked for (the draft letter is still unsent), in the same way D-40 set aside D10 for Shopee.
  - Pilot findings (2026-10-24, before the main runs; rule files unchanged): Tiki's `sort=id|desc` is newest first (0 of 84 adjacent pairs inverted). Thế Giới Di Động's default view (`score` 0, `orderBy` 0) is **not** chronological despite its "Xếp theo: Mới nhất" label (49 of 97 adjacent pairs newer after older); no other sort value was observed, so none is sent. Component A of TGDD-Extra is therefore "the first 20 reviews of the site's default view", not a recency sample, and is reported that way; the selection itself is the one fixed in the rule file.
  - Engineering found on the way: `ruff`'s `extend-exclude = ["data"]` also matched `src/reviewtrust/data/`, so CI never linted the data package; the exclusion is now anchored (`./data`) and the 102 findings it hid are fixed (no behaviour change; all tests pass).

### D-42 — VietTrust-Extra v1: fill the shortfalls of the first main runs within the D-41 caps (recorded before any further request)
- Date / owner: 2026-10-24 / Thái Quang Huy (the user asked to enrich the data as far as the rules allow), implemented with an AI coding assistant. Committed before the first request it allows.
- Context: the first main runs (D-41 rule files unchanged) gave Tiki 37 products and 917 reviews (quotas 25/15/20 filled 2/15/20; category 1789 cannot supply phones, as D-33 found) and Thế Giới Di Động 36 products and 534 reviews (filled 11/12/13; every category page was read to its end, and most products there have fewer than 5 text reviews: 243 skipped). Both are far from the D-41 target of about 3,000 reviews per source and inside its caps (100 products, 5,000 reviews, 2,000 requests per source). No label, model output or review text was looked at; only the counts above.
- Decision: (1) Tiki quotas become 25/30/45 (phones unchanged and expected to stay short; 100 slots in all). (2) Thế Giới Di Động quotas become 35/30/35 and a second discovery frame is added after the category pages: the product sitemap that robots.txt declares (`/newsitemap/sitemap-product`, an index of about 360 pages of 50 product URLs; one page was fetched once to learn the format): 24 pages drawn uniformly without replacement with `numpy.random.default_rng(2042)`, read in index order, product URLs kept when their first path segment is one of the menu slugs of the rule file (plus `hub-chuyen-doi`), each product type shuffled with the same generator and examined in that order (`TgddSource.sitemap_frame`). (3) The 2,000-request cap is enforced per source over all runs together (`scripts/extra_pool.py` subtracts the requests of earlier runs). Everything else of the D-41 rule files is unchanged: same endpoints, review views, limits per product, exclusions and stop rules; products already finished are read from their checkpoints and cost no request.
- Consequences: the sitemap frame is a random sample of the catalogue rather than the category pages' display order, so TGDD-Extra products have two discovery labels (`category:…` and `sitemap:seed2042:…`), reported separately. Random catalogue products are older on average and the keep rate is low (about 1 in 8 has 5 text reviews), which costs requests rather than changing the method.
- Result (2026-10-24): Tiki completed: 77 products (2/30/45), 1,853 reviews, 482 requests in all, every answer HTTP 200, newest-first order held (0 of 1,660 pairs inverted); pool frozen (`pool.jsonl` SHA-256 `23cc7f5c29f90e3ec8a47767f7d27c41ecb241677f6046a6ac24c2b670397f4b`). Thế Giới Di Động **stopped by rule** after 126 requests of the fill run: the review API answered `code` 10004 instead of 0 (no message was recorded; the adapter now records the server's own error text). It holds 46 products (21/12/13; 10 from the sitemap frame), 666 reviews, 569 requests in all; not frozen. Resuming it needs a new entry that says what 10004 means; no request was sent to find out. Overlap audit: 354 Tiki and 53 TGDĐ records quarantined (exact or near text of a protected set, or an earlier record of the same pool). Counts: `reproducibility/TIKI_EXTRA_V1_FACTS.json`, `reproducibility/TGDD_EXTRA_V1_FACTS.json`.

### D-43 — VietTrust-Extra v1: collection caps and quotas removed, RFC robots reading, Hoàng Hà Mobile added (recorded before any further request)
- Date / owner: 2026-10-24 / Thái Quang Huy. The user asked to remove every dataset rule ("only for study, not commercial"); after the consequences of each group were shown, the user chose one change: **relax collection** (recorded option text: "remove the 100-product / 5,000-review / 2,000-request caps and the quotas of each source; read robots.txt to the RFC (opens Hoàng Hà /ajax/review); keep Crawl-delay and stop when blocked"). Every other rule of AGENTS.md, DATA_SPEC and D-23…D-42 stays as written, and so does the decision history.
- Decision: (1) `configs/data/tiki_extra_v1.yaml` and `tgdd_extra_v1.yaml`: quotas and caps become `null` (no limit); Tiki reads every listing page it serves (50); Thế Giới Di Động's sitemap frame uses every page of the index (seed 2042 unchanged, a new frame file). The 240-minute limit per run stays as an operational safeguard; a later run resumes from the checkpoints. (2) robots.txt is read as RFC 9309 says (case-sensitive paths), which `RobotsRules` already does; the stricter reading of D-41 for Hoàng Hà is withdrawn: `Disallow: /Ajax/` does not cover `/ajax/review`. (3) Hoàng Hà Mobile becomes a source under `configs/data/hoangha_extra_v1.yaml` and `src/reviewtrust/data/hoangha.py`: frame = the robots-declared `/sitemap.xml`, in-scope categories shuffled with seed 2043; product page for `ModelID`/`SystemTypeID`, name and meta description; review list `POST /ajax/review` exactly as the page sent it (default view page 1, later pages from the answer's own "Trang sau" link, star filters 1/2/3 page 1). Its operating rules (`/dieu-khoan-mua-ban-hang-hoa`, read directly on 2026-10-24) forbid commercial use without written permission and call posted content, customer comments included, the site's property; no permission was granted; the user's D-41 decision (internal, non-commercial, never redistributed) applies. (4) Thế Giới Di Động is resumed once after the D-42 stop at `code` 10004; any further `code` ≠ 0 stops it again, now with the server's own message recorded.
- Kept unchanged (not part of the user's choice, or not changeable by it): pacing (≥ 3 s, Crawl-delay), one thread, the stop rules (401/403, challenge, login wall, robots disallow, second 429), no login/cookies/proxy/CAPTCHA solving/forged signatures/guessed endpoints, privacy on ingestion, exclusions, per-product limits, pilot before main, separation from every benchmark, fold, Eval/Swap/Anchor, Live and Dev/Test set, and the requirement that a rule file is committed before its pilot. The AI assistant states that it will not circumvent CAPTCHAs, login walls or anti-collection mechanisms whatever the repository's rules say.
- Hoàng Hà data limits (known before collection): the default view shows no star rating and only relative times, and blocks carry no review ID; a record's rating is known only when a star filter returns it, `review_time` is missing, and the record ID is a hash of the text (identical texts of one product merge).
- Result (2026-10-25): Tiki read every listing page and completed (151 products, 3,792 reviews, 1,030 requests in all); Hoàng Hà stopped at the 240-minute run limit inside the phone frame (428 products, all phones/tablets, 11,166 reviews, 4,439 requests). Each product type is read in turn, so removing the quotas left Hoàng Hà without computers or accessories; balancing them needs a new entry before any further run. Snapshots `snapshots/d43/` frozen; counts in the `*_EXTRA_V1_FACTS.json` files.

### D-44 — VietTrust-TGDD-Extra v1: what review-API code 10004 means (recorded before the source is resumed)
- Date / owner: 2026-10-24 / Thái Quang Huy, implemented with an AI coding assistant; D-43 required this entry before any resumption.
- Evidence: the D-43 run (started 20:41, 561 requests, 558 answered HTTP 200) stopped again at `code` 10004, and this time the server's own message was recorded: "Tham số truyền vào không hợp lệ." (invalid input parameter) for `may-tinh-bang/samsung-galaxy-tab-s6`, a sitemap product. The D-42 stop was the same code on another sitemap product. Hundreds of other review requests in the same runs answered `code` 0, so the code concerns one product URL the API does not accept, not access to the source.
- Decision: code 10004 skips that product (no review list; it is checkpointed as skipped and counted as `review_api_invalid_parameter` in the run record) instead of stopping the source; **5 such answers in a row still stop it** (a systematic fault); every other `code` ≠ 0 still stops the source with the server's message. Nothing else changes; `TgddSource` and `tests/test_extra_sources.py` implement and test it.
- Result (2026-10-25): the resumed run sent 2,719 requests, skipped 72 products on code 10004 (never five in a row) and stopped at the 240-minute run limit; Thế Giới Di Động holds 394 products (148 phones/tablets, 233 computer items, 13 accessories), 5,768 reviews, 3,849 requests in all; snapshot `d43` frozen.

### D-45 — Simpler collection procedure for the unlabelled Extra pools
- Date / owner: 2026-10-25 / Thái Quang Huy ("bỏ mấy cái rườm rà về mấy điều cần xác nhận thu thập data": the project is a course project), implemented with an AI coding assistant.
- Decision, for VietTrust-Extra collection (unlabelled development data, never Test): no rule file has to be committed and no decision entry written before a run or before a config is changed — the config's SHA-256 is recorded automatically in every run record and facts file; the pilot is optional; no terms-of-use record is required; any review-API error code skips its product and is counted (five errors in a row still stop the source). This replaces the procedural parts of D-41 to D-44 for future runs; their records stay as history.
- Kept (protection, not confirmation): robots.txt and Crawl-delay, ≥ 3 s between requests, one thread; stop at HTTP 401/403, a challenge, a login wall or a robots-disallowed URL, and at a second 429; no login, cookies, proxies, CAPTCHA solving or forged signatures; personal data dropped on ingestion; the pools are never Dev/Test and are not redistributed; training use still waits for D-39.
- Not changed: VietTrust-Live is a Test set, so its selection rule is still committed before collection (otherwise the Test sample could be questioned); its D10 cap and AGENTS rule 8a stay.

### D-46 — English writing policy from ASD-STE100 Issue 9 (no change of meaning)
- Date / owner: 2026-10-25 / Thái Quang Huy (request), implemented with an AI coding assistant.
- Context: The English documents contain long sentences, many semicolons and passive sentences. The team asked for ASD-STE100 Issue 9 (Simplified Technical English), with rules checked against the source PDF and with no change of meaning.
- Decision: New and rewritten English text obeys `docs/writing/STE_POLICY_VI.md`. The project terminology list is `docs/writing/IT_TERMINOLOGY.md`, and the audit record is `docs/writing/STE_AUDIT.md`. The binding documents (AGENTS.md, PROJECT_SPEC, DATA_SPEC, ML_SPEC, SYSTEM_SPEC, dataset cards) get an audit only. A change to them needs its own pull request under CONTRIBUTING section 6. Normative words (must, should, may) in these documents stay as they are. The ASD-STE100 PDF stays out of Git, because ASD does not permit redistribution.
- Alternatives considered: (a) A full STE rewrite of all English documents. Rejected, because the risk to meaning is too high and the specifications are contracts. (b) A CI check for STE. Rejected, because a heuristic is not an official STE checker and false alarms would block valid work.
- Affects: `data/README.md`, `models/README.md` and `reproducibility/README.md` get changes of structure and wording, with the same meaning. `README.md` and `CONTRIBUTING.md` get links to the policy. `.gitignore` gets the pattern `ASD-STE100*.pdf`. There is no change to code, data, models, metrics, protocols or API.
- Evidence: `docs/writing/STE_AUDIT.md` (rule and printed page for each change, check results).

### D-47 — STE review items applied, American spelling, optional pull-request review
- Date / owner: 2026-10-25 / Thái Quang Huy ("Sửa hết cho tôi đi … làm tốt nhất": the owner delegated the open review items), implemented with an AI coding assistant.
- Context: The D-46 audit left review items (`docs/writing/STE_AUDIT.md` sections 5 and 7) and one open choice of spelling (ASD-STE100 Rule 1.14).
- Decision: Apply the fixes in `STE_AUDIT.md` section 11. These include changes of sentence structure and punctuation in binding documents (AGENTS rule 7, PROJECT_SPEC §6.3 and §7, ML_SPEC §7.1, SYSTEM_SPEC §3.6 and §9.3, dataset card B5). The clauses, numbers, conditions and normative words stay the same. English prose uses American spelling. Code, JSON/YAML keys, quotations, history files and Vietnamese documents do not change. The project terminology list (`docs/writing/IT_TERMINOLOGY.md`) is adopted. The README quick start no longer asks for a freeze of the fold manifests, because ROADMAP D04 froze them on 2026-10-24. A review of a pull request is optional, because the branch protection of `main` requires 0 approvals. The checks of CONTRIBUTING section 3 still apply.
- Alternatives considered: (a) British spelling as the project directive. Rejected, because STE and its dictionary use American spelling (Merriam-Webster), and the repository already used American forms such as "normalized" and "analyze". (b) Keep the review items open. Rejected, because the owner asked for a decision.
- Affects: `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `data/README.md`, `models/README.md`, `reproducibility/README.md`, `docs/PROJECT_SPEC.md`, `docs/DATA_SPEC.md`, `docs/ML_SPEC.md`, `docs/SYSTEM_SPEC.md`, `docs/REFERENCES.md`, `docs/data/DATASET_CARDS.md`, `docs/writing/`. There is no change to code, data, models, metrics, protocols or API.
- Evidence: `docs/writing/STE_AUDIT.md` section 11 (each change with its rule and page, check results).

### D-48 — Full ASD-STE100 pass on the English Markdown documents
- Date / owner: 2026-10-25 / Thái Quang Huy ("rà soát toàn bộ các file markdown … đảm bảo không sai sót"), implemented with an AI coding assistant.
- Context: After D-47, the English specifications still had 430 lines with semicolons (prose and tables) and 163 sentences of more than 25 words (heuristic counts, `docs/writing/STE_AUDIT.md` sections 10 and 12.3). D-46 had rejected a full rewrite.
- Decision: Rewrite the English prose of the 11 English Markdown files sentence by sentence to agree with ASD-STE100 Issue 9. The rules are: no semicolons, a maximum of 25 words in a sentence (20 in procedures), a maximum of 6 sentences in a paragraph, vertical lists, active voice with a known agent, and approved words (each replacement with its dictionary page in `docs/writing/IT_TERMINOLOGY.md` section 4). Normative words change by the meaning of each sentence: a prohibition becomes "do not" or "must not", a permission or a possibility becomes "can", and a requirement becomes "must". The level of obligation does not change. These items do not change: headings and anchors, code blocks, JSON fixtures, validator strings, code spans, numbers, hashes, labels, links, quotations, Vietnamese text and the PROJECT_SPEC §12 decision register. Each file has an invariant check against `main` and a word-diff review.
- Alternatives considered: (a) Keep the D-46 rule (only an audit of the binding documents). Rejected, because the owner asked for a full pass. (b) A global replacement of words. Rejected, because one word can have different meanings in different sentences (for example "may" as a permission or as a possibility).
- Affects: the 11 files of `docs/writing/STE_AUDIT.md` section 12.1, and `docs/writing/`. There is no change to code, data, models, metrics, thresholds, protocols, API behavior or the meaning of a rule.
- Open review items: `docs/writing/STE_AUDIT.md` section 12.5 (for example the window of the I0 negation rule, and "forbid" in the dataset cards).
- Evidence: `docs/writing/STE_AUDIT.md` section 12 (method, metrics before and after, invariant results, check results).

### D-49 — D-48 review items closed, explicit I0 negation rule
- Date / owner: 2026-10-25 / Thái Quang Huy (decisions 1–4 of the task, and the choice of the double-negation and edge rules from the proposed options), implemented with an AI coding assistant.
- Context: D-48 left review items (`docs/writing/STE_AUDIT.md` section 12.5). The I0 rule of ML_SPEC §16.3 did not say which three words the negation window contains, and it had no rule for double negation. `apply_i0` (ROADMAP B07) is not implemented, and no I0 result exists.
- Decision:
  - I0: a polarity term is a word or a word bigram, with a value of +1, −1 or 0. Matching goes from left to right. At each token, a bigram term has priority, and each token is in a maximum of one matched term. The negation window of a term contains a maximum of three tokens immediately before the first token of the term, in the same clause. Only tokens with a letter or a digit count, and the window stops at the last token of the nearest matched term before it. An odd number of negators changes the sign, and an even number does not. A token is a negator only if the full token (NFC, lowercase) is in the list. The first token of "không những", "chẳng những" and "không chỉ" is not a negator. A one-word negator is not a polarity term. Bigram terms that contain a negator (for example "không ổn") stay, and their negator is not in a window. ML_SPEC §16.3 gives 13 examples for the unit tests. The examples are the expected output of the rule, not gold sentiment. Two of them are known limits of I0 (a negator more than three tokens before the term, and a question), and the rule does not change for them.
  - VietTrust does not verify the purchase of a reviewer. The non-goal in PROJECT_SPEC §5 does not change.
  - Research and legal terms stay when they keep the meaning ("honest", "genuine", "forbid"). "See" about models or data becomes "train on", "occur in", "use" or "measure" (11 sentences and one column header).
  - The project does not require 100% STE compliance. No scientific constraint changes only to agree with STE.
- Alternatives considered (double negation): (a) one or more negators change the sign one time; (b) parity on exactly three tokens; (c) two or more negators give 0. Rejected: (a) gives the wrong sign for "không phải không tốt", (b) gives the wrong sign for "không đẹp không bền", and (c) discards clear double negations.
- Alternatives considered (bigram terms, after the review of PR #8): (d) count each matched word and bigram, also when they have a common token; (e) remove each term that contains a negator. Rejected: (d) counts one word two times and can change the sign ("pin rất tốt camera kém"), and (e) removes idioms such as "không sao".
- Data used: none. The rule comes from the rule text and Vietnamese grammar. The examples are hand-written, not corpus rows (ML_SPEC §16.3: lexicon edits only from UIT-ViSD4SA Train and Dev; AGENTS rule 7).
- Affects: `docs/ML_SPEC.md` §5.1, §7.3, §16.2, §16.3, §17.2, §17.7; `docs/IMPLEMENTATION_PLAN.md` B07; `docs/SYSTEM_SPEC.md` §8; `docs/DATA_SPEC.md` §6, §14.3, §15.4; `docs/PROJECT_SPEC.md` §10; `README.md`; `docs/writing/`. The I0 rule changes before G2a (`insight-freeze`), the gate that freezes it (ML_SPEC §9). There is no change to code, data, metrics or other protocol rules.
- Evidence: `docs/writing/STE_AUDIT.md` section 13.

### D-50 — Documentation agrees with the current state of the repository
- Date / owner: 2026-10-25 / Thái Quang Huy ("Sửa lại toàn bộ tài liệu sao cho khớp"), implemented with an AI coding assistant. The owner chose to keep the annotation guideline at version 3.3.0 (see below).
- Context: A review of all 29 Markdown files found these problems:
  - References to the tasks T01 and D12 (PR #2 removed them from ROADMAP)
  - Counts from before VietTrust-Live v3
  - Statuses from before the merge of the data branches (PR #4)
  - Lists without P_rand or VietTrust-Live, and a Minimum tier without M5
  - Text that made the pull-request review mandatory (D-47 made it optional).
- Decision: Correct each of these items, with no change to a rule, a number of the specifications or the protocol. The live documents do not refer to T01 or D12. The pending list names the license fallback of DATA_SPEC §11 at G2. The instructor-feedback entry is removed, as PR #2 decided. The VietTrust-Live labeling pass is 382 items (≈ 1.6 hours for each person, DATA_SPEC §15.7) in all documents. DATA_SPEC §15.6 keeps the v1 count (345 items, ≈ 1.44 hours) as a v1-only value. The PROJECT_SPEC §12 register gets D-46 to D-50. English text follows `docs/writing/STE_POLICY_VI.md`. The annotation guideline keeps version 3.3.0: only its time estimate in section 7 changes, no annotation rule changes, and the tools pin 3.3.0 (`GUIDELINE_VERSION`, `configs/annotation.yaml`).
- Alternatives considered: (a) Add the tasks T01 and D12 again. Rejected, because PR #2 removed them on purpose. (b) Increase the guideline version to 3.3.1. Rejected by the owner, because the change is only a time estimate and a version change also changes code and config. (c) Change old decision entries (for example D-28, which names "ROADMAP D12"). Rejected, because the log is history.
- Affects: `README.md`, `CONTRIBUTING.md`, `.github/pull_request_template.md`, `data/README.md`, `models/README.md`, `reproducibility/README.md`, `docs/PROJECT_SPEC.md` §12, `docs/DATA_SPEC.md` §11 and §15.6, `docs/SYSTEM_SPEC.md` §1.1, `docs/PROJECT_GUIDE_VI.md`, `docs/DELIVERABLES.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/ROADMAP.md`, `docs/data/DATA_UPGRADE_VI.md`, `docs/annotation/HUONG_DAN_GAN_NHAN.md` (section 7 only), `docs/writing/STE_AUDIT.md`. There is no change to code, data, models, metrics, thresholds or protocol rules.
- Evidence: `docs/writing/STE_AUDIT.md` section 14 (the list of corrections and the check results).

### D-51 — Correct export command for the calibration round (A03)
- Date / owner: 2026-10-25 / Thái Quang Huy ("sửa luôn cái lỗi nhỏ trong repo"), implemented with an AI coding assistant.
- Context: IMPLEMENTATION_PLAN A03 step 1 gave the flag `--subset calib` for the export. `scripts/annotation_export.py` has no flags. Its three arguments are the task, the subset and the data folder (`aspect calib data`). The step also told the team to record the sampling rule in `configs/annotation.yaml`, but the `calibration` section of that file already contains the rule.
- Decision: Step 1 gives the command `python -X utf8 -I scripts/annotation_export.py aspect calib data`. It also gives the location of the sampling rule: the `calibration` section of `configs/annotation.yaml`. There is no change to code, data, the calibration sample or the protocol.
- Alternatives considered: Add a `--subset` flag to the script. Rejected, because the script usage text and IMPLEMENTATION_PLAN A02 use positional arguments.
- Affects: `docs/IMPLEMENTATION_PLAN.md` A03 step 1, `docs/PROJECT_SPEC.md` §12.
- Evidence: the usage text of `scripts/annotation_export.py` (lines 3–5) and the "Đã có" list of IMPLEMENTATION_PLAN A02.

### Cleanup 2026-10-26 — Selective rollback to the week-4 implementation state (no decision number)
- Date / owner: 2026-10-26 / Thái Quang Huy (request, approval and delegation of the open choices), implemented with an AI coding assistant. This entry has no D-number. Thus, D-52 stays free for the next team decision.
- Context: On 2026-10-24 and 2026-10-25, an AI assistant wrote code for tasks that the team did not assign (D-35). These tasks are part of D02, D03, D04, part of D05, the D06 script, most of A02, the DX1 diagnostic and the data audits. The team must write and explain each task itself. The data collection (D11 v2 and v3, D14) and the ASD-STE100 work (D-46 to D-51) were requested work, and they stay.
- Decision:
  - The annotated Git tag `archive/pre-rollback-e13f25d` keeps commit `e13f25d` without change. A private backup on drive D: keeps the data, a Git bundle, the code and the configs, with a SHA-256 check of each file.
  - The active tree does not contain 70 files. They are `src/` (30), `tests/` (14), `pyproject.toml`, `.github/workflows/ci.yml`, `configs/annotation.yaml`, 12 scripts, the 10 EDA files of `docs/figures/` and `reproducibility/diagnostics/dx1_char_lr.json`.
  - ROADMAP D02, D03, D04, D05, D06 and A02 are not done. T02 is partly done. The tasks that the team finished before `ec6a856` keep their status.
  - These items do not change: all data in `data/`, the facts files, `DATA_AUDIT.json`, `CANDIDATE_POOLS.json`, the four fold manifests, `reproducibility/folds.md`, the collection configs and `configs/text/informal_lexicon_v0.yaml`.
  - ROADMAP D04: the team script writes only to a temporary folder. Its hashes must be equal to the hashes in `reproducibility/folds.md`.
  - IMPLEMENTATION_PLAN gets back the detailed steps of D02, A02, D03, D04, D05 and D06 from `ec6a856`. These task headings get back their `ec6a856` text, and a status line follows each heading.
  - The owner delegated the open choices between the `ec6a856` steps and the early code. D02 uses the dependency list of `ec6a856`. The A02 export command uses the flags of `ec6a856`. `load_benchmark` reads only Train by default (D-35). D05 keeps the module list of `ec6a856`. D06 is a notebook. The team selects the shuffle seeds of A02.
  - The Live v2/v3 and Extra collectors are in the tag only. They cannot run on the active tree, because they use the removed data modules.
  - DX1 is a historical diagnostic of the AI assistant, not a team experiment. D-35 keeps its numbers.
  - The configs that made the Extra pools are in Git history (table below). The facts files record each hash.
- Alternatives considered: (a) A reset to `ec6a856`. Rejected, because it removes the data records and the documentation work. (b) Keep the code and mark the tasks as not done. Rejected, because the team writes each task itself. (c) Use the number D-52. Rejected, because the team plans to use it for the next decision.
- Not done or not verified: a second backup copy on another physical disk, the machine of SV2 and the Kaggle dataset. C: and D: are on one SSD. The GitHub settings of T02 did not change.
- Evidence: the private folder `D:\VietTrust_Backup\2026-10-26_pre-rollback\` (`MANIFEST_data_source.tsv` is equal to `MANIFEST_data_backupD.tsv`), the tag and the pull request.

| Source | Commit | Config SHA-256 | Runs |
|---|---|---|---|
| Tiki | `ab32004` | `b95e750fcdc2a6db…` | Pilot, main run 1 (D-41) |
| Tiki | `efbf9b6` | `e3b9649ac797e4d9…` | Main run 2 (D-42) |
| Tiki | `ae74720` | `8386fb02b7632c2c…` | Main run 3 (D-43) |
| Thế Giới Di Động | `ab32004` | `9b83c0b04cf9653d…` | Pilot, main run 1 (D-41) |
| Thế Giới Di Động | `efbf9b6` | `b67581a56ced9df6…` | Main run 2 (D-42) |
| Thế Giới Di Động | `ae74720` | `000722fd4b9db0e6…` | Main runs 3 and 4 (D-43, D-44; run 4 used the code of `28d5010`) |
| Hoàng Hà Mobile | `ae74720` | `e0c8c6c69ee7323b…` | Pilot, main run (D-43) |
| Shopee | `ed30a16` | `a366e1a5daf053a6…` | No data run (source stopped, D-40) |

The HEAD versions of the Tiki, Thế Giới Di Động and Hoàng Hà Mobile configs (commit `38b3d51`, D-45) did not make any data.

**Follow-up of the same day (second pull request).** These changes do not change a rule, a number or the protocol:

- ROADMAP has a table of phases and owners. IMPLEMENTATION_PLAN §9.2 has a weekly plan for each student after the rollback. The official calendar does not change.
- `data/README.md` has a dataset catalog with the role, version, path, facts file, card, use and source of each dataset. No data file moved.
- PROJECT_GUIDE_VI §2 refers to the data and writing documents. IMPLEMENTATION_PLAN §4.2 has a note about the six rows of 2026-10-24.
- STE fixes in README, PROJECT_SPEC, DATA_SPEC, ML_SPEC, the dataset cards and `data/README.md`. They split four paragraphs of more than six sentences and three sentences of more than 25 words. The meaning does not change.
- The team does not commit data to Git. Private copies go through a private channel (AGENTS rule 8).

### D-52 — Week-4 implementation on Minh's checkout
- Date / owner: 2026-10-30 / Nguyễn Văn Minh (request), implemented with an AI coding assistant.
- Scope: D02, A02 and the remaining T02 setup only. The archived implementation is a reference, not restored code. D03–D07, annotation rounds and model training remain outside this task.
- Annotation choices: calibration uses `numpy.random.default_rng(2026).choice` on UIT Train indices in file order, 50 items without replacement, preserving draw order. A second calibration round is outside this task. Match-item shuffling uses seed 2029. The future mixed Live/Anchor pass uses seed 2030. The seeds are implementation choices authorized by A02, not model-selection choices.
- CLI: use the flag-based export interface from the restored A02 steps (`--task`, `--subset`, `--annotator`). Import uses matching explicit flags. Positional commands in descriptions of the archived tools are historical references only.
- Missing sample manifests may be reproduced by the existing facts script into private temporary storage. Verify all three recorded byte hashes before a write-once copy. Never generate or overwrite frozen fold manifests.
- GitHub verification: the connected account is `AIVIETNAM-AIO-Heart208` (Minh), with repository `write` permission and no administration permission. The repository is private. The main-branch endpoint reports protection enabled and no required status contexts. The full protection endpoint returns HTTP 403 for this integration. Approval count, admin enforcement and force-push/deletion settings are not verified in this session. No settings changed at this point.
- Pending: dependency compatibility, wheel checks, CI on main and the real Label Studio round trip require their own recorded evidence. Task status must not be inferred from code existence.
- Blocking conflict (verified on PyPI): IMPLEMENTATION_PLAN D02 says every pin must have wheels for CPython 3.11 and 3.13. However, `https://pypi.org/pypi/py-vncorenlp/0.1.4/json` lists only `py_vncorenlp-0.1.4.tar.gz`. The same task and AGENTS require that exact pin. Stop the full wheel-only installation at this conflict. Do not change the pin, install an unapproved replacement or claim D02 complete. A recorded team decision is needed before allowing this source-only wrapper. Annotation logic and tests can use the separately installed data/dev wheels; this is not evidence of a complete D02 install.
- Supporting changes: lint and format the four existing scripts without changing their data definitions; verify regenerated facts against the existing files. Limit the documentation scanner to project files by pruning private data subdirectories, virtual environments, downloaded caches and temporary outputs. These folders now contain third-party Markdown and must not become part of the VietTrust documentation contract. Keep `data/README.md` and `models/README.md` in the scan. No validation rule for project documents is removed.
- Synthetic smoke export: `--smoke` is an A02 tool check restricted to aspect/calib. It exports five self-written sentences with `synthetic:` identities. It does not draw or annotate corpus rows and does not count as A03. Calibration item identities use `uit_train:{zero-based index}` to distinguish them from ViSpamReviews Train identities.
- Reproduction check: regenerated `DATA_FACTS.json` equals the committed Git blob byte for byte. The existing working copy has CRLF line endings, so a direct comparison with that copy differs only at line endings. Its parsed JSON is identical. The official facts file was not rewritten.
- Wheel-check command detail: a Linux target specified only as `manylinux_2_28_x86_64` excludes wheels tagged for the older, compatible manylinux 2.17 baseline. Check both baselines (and the manylinux2014 alias) rather than interpret that command's rejection as proof that no compatible wheel exists. This changes no package pin and does not resolve the source-only py_vncorenlp conflict.
- Browser check: the browser runtime reports no available browser. A real UI annotation round trip remains pending. Synthetic unit tests and any server-API checks are separate evidence and do not replace this UI criterion.
- Annotation storage detail: expose an optional note control so annotators can record uncertainty as required by the guideline. Store notes only in private annotation files. Product-type files use `products_dev.<annotator>.jsonl` and `products_test.<annotator>.jsonl` to keep independently gated subsets write-once; the `product_index` schema and frozen sampling order remain unchanged. The guideline's `products.<annotator>.jsonl` is a combined downstream view, not an output that a later export may overwrite.
- API recheck failure: the first note-enabled server check started before its synthetic export bundle had finished being created and failed with FileNotFoundError. Wait for export completion, then retry in a fresh private server directory. No corpus annotations or successful-round-trip claim were produced by the failed attempt.
- Verified A02 recheck: the note-enabled interface passed a five-item synthetic export/annotation/import round trip through the installed Label Studio 1.23.2 server API. Notes, frozen-source identities and raw code-point spans passed import validation. The UI check remains pending. Local validation passed 39 tests, Ruff and strict mypy; no corpus annotations were created.
- T02 scope update: Minh explicitly stopped further issue work in this session. Stop creating or editing issues, labels and assignees. Existing mutations remain. Label assignment was incomplete when stopped; do not claim all trackers are fully configured. This does not cancel the D02/A02 code and verification work.

### D-53 — One source-distribution exception for py_vncorenlp 0.1.4
- Date / owner: 2026-10-30 / Nguyễn Văn Minh, explicit approval in this session.
- Conflict: D02 requires the exact `py_vncorenlp==0.1.4` pin and wheels for all pins, but PyPI publishes only its source distribution.
- Decision: permit the official PyPI source distribution for this exact package and version only. Keep the pin. Keep the wheel requirement for all other third-party dependencies. Use `--only-binary=:all: --no-binary=py-vncorenlp` when installing the full project. The first-party editable package is built from this repository as specified in D02.
- Alternatives rejected: change the version, replace the segmenter wrapper, allow source builds for all packages, or leave D02 blocked indefinitely.
- Affects: IMPLEMENTATION_PLAN D02 installation and wheel checks, the CI installation command. No data, preprocessing behavior, model protocol or scientific claim changes.
- Compatibility attempt: PhoBERT loaded and produced valid hidden states with Transformers 5.5.0 and CPU PyTorch 2.15.0. The initial ViSoBERT tokenizer attempt failed because the optional `protobuf` dependency was absent. Enable the official `transformers[sentencepiece]` extra, whose published metadata declares both SentencePiece and protobuf, then retry. This is dependency completion for the existing Transformers package, not a backbone substitution. Keep the failed attempt in the record.
- Upstream weight loading: the pinned PhoBERT and ViSoBERT repositories provide `pytorch_model.bin`; BamiBERT provides `model.safetensors`. The D02 synthetic check explicitly selects those upstream formats with `weights_only=True` and no remote code. This avoids automatic conversion jobs and their lingering background threads. It saves no trained project weights; the safetensors requirement for future project checkpoints and bundles is unchanged.
- Follow-up to weight loading: Transformers 5.5.0 still started background safetensors-conversion downloads despite the explicit upstream format choice. The BamiBERT attempt also failed with a DNS/connection error. Stop that loading path. Prefetch only allowed files at the pinned SHA with `snapshot_download`, then pass the local snapshot directory and `local_files_only=True` to both tokenizer and model. Disable the unused pooler, consistent with the project's masked-mean policy. Recheck the same synthetic inputs. No automatically converted PR revision is used as project evidence.
- Verified result: the local-snapshot loading path passed all three tokenizer/encoder checks on Python 3.11.18, Transformers 5.5.0 and CPU PyTorch 2.15.0. Each encoder returned finite hidden states with width 768. See `reproducibility/week4/backbone_smoke.json`. Linux wheel-resolution checks passed for CPython 3.11 and 3.13 (67 non-Torch runtime/tool dependencies, with CPU Torch checked separately). No Kaggle GPU run was performed. The editable installation, `pip check` and wheel build passed locally. CI on main remains a separate completion criterion.
- CI failure record: the first GitHub push rejected `ci.yml` as invalid YAML because the unquoted install command contained `:all:` before whitespace. Use a folded YAML scalar for that command, validate workflow YAML locally, then run GitHub CI again. This changes no installation option or check.

### D-54 — Track T02 without mandatory GitHub issues
- Date / owner: 2026-10-30 / Nguyễn Văn Minh, explicit request in this session.
- Decision: track task ownership, status and completion evidence directly in ROADMAP and IMPLEMENTATION_PLAN. GitHub issues, issue labels and issue assignee maintenance are no longer T02 requirements. A GitHub Project is optional; it does not need one issue per task.
- Keep: private repository, collaborator access, pull requests, zero required approvals (D-47), required CI checks and protection against force pushes and branch deletion. Unverified administration settings remain pending.
- Existing issues and the local issue index are historical records. This decision does not authorize deleting or editing remote issues. The current task changes local documents only; it does not authorize a commit, push or merge.
- No dataset, annotation guideline, model protocol, assignment or freeze gate changes. A02 still requires the real UI round trip; the server API check alone does not complete it.
- Follow-up: Minh explicitly requested committing and pushing the finished work and deleting every GitHub issue. This supersedes the earlier stop on issue work for that deletion request only. The connected account still has write permission, the repository is owned by Huy's personal account, and the connector has no issue-deletion method. Deletion is pending the owner's action; no issue was closed as a substitute. Commit/push authorization does not authorize merging into main.

### D-55 — Explicit source offset units for annotation import
- Date / owner: 2026-10-30 / Minh's A02 UI failure report; local diagnosis and correction by the coding assistant.
- Evidence: the real five-task Label Studio UI export preserves all original task data and has one submitted annotation per task. The span after an emoji uses code-point offsets. The importer assumed UTF-16 and rejected that otherwise exact selection. Four other tasks pass the original span checks. The synthetic server API test used hand-constructed UTF-16 offsets and did not prove the UI's offset unit.
- Correction: add an explicit `--offset-unit codepoint|utf16` import option. Keep `utf16` as the legacy default. Use `codepoint` for this verified UI export. Never infer the unit from whether a span happens to match; never shift, normalize or repair annotations. Both paths must check exact raw-text slices and produce the guideline's code-point output.
- Affects: importer, offset validation, synthetic regression tests and the A02 instructions. Keep the config, frozen manifests, task bundles, source export and annotation schema unchanged. This is a documented correction to IMPLEMENTATION_PLAN's assumption about browser exports, not permission to bypass span checks.
- Verification: 42 tests passed, including both declared offset units, emoji/NFD/multiple-span cases, rejection of a wrong unit without fallback and an actual CLI regression. The unchanged UI export imported five records with `--offset-unit codepoint`; the emoji-adjacent output span, two-pair case and empty-pair case passed inspection. Update A02 UI evidence to passed on this local checkout. All changes are local; no commit, push, merge or issue changes are authorized by this correction. GitHub CI for this unpushed fix remains pending.
- Publication follow-up: Minh subsequently authorized commit and push. Publish the A02 fix to its feature branch and verify CI on PR #82. Keep T02's tracking change in a separate PR as CONTRIBUTING requires. Do not merge either PR without a separate user instruction.

### D-56 — Consolidated delivery and descriptive branch names
- Date / owner: 2026-10-30 / Nguyễn Văn Minh, explicit request to unify the delivery and replace task-code branch names.
- Decision: deliver the related annotation-tool and task-tracking changes in one branch, `feature/local-annotation-workflow`, and one replacement PR into main. Branch names use an English type and descriptive kebab-case words; do not embed ROADMAP codes in branch names. Keep task codes in the PR description for traceability.
- This request supersedes the earlier one-PR-per-ROADMAP-task split for this delivery. Update CONTRIBUTING to organize PRs around a coherent goal, with related tasks listed in the description.
- Preserve every source commit and private artifact. Create and verify the replacement branch/PR before closing the two superseded PRs and retiring their two obsolete branch names. Delete an obsolete ref only when its current tip is an ancestor of the replacement and matches the inspected remote tip.
- No merge into main is authorized. Issue deletion remains pending the personal repository owner's action; do not substitute issue closure. Model/data protocols and completion evidence do not change.

### D-57 — Remove Huy's proposed T02 support task
- Date / owner: 2026-10-30 / Thái Quang Huy, explicit request in this session.
- Decision: remove the proposal that Huy supports Minh with repository-owner access for T02. This support task is not part of Huy's Week-4 completion criteria or later assignments.
- Week-4 status: Huy confirms completion. ROADMAP records D01, D13 and the shared A01 as complete, and the Extension task D14 as executed.
- T02 remains assigned to Minh (SV2), with its existing requirements and pending verification. This decision does not claim that the GitHub protection settings were verified or changed.
- Alternatives rejected: retain Huy's support task as outstanding, reassign T02 to Huy, or mark Minh's T02 complete without evidence.
- Scope: local task documentation only. No model, data, gate, GitHub setting or shared Git mutation changes. The separate proposal for Huy to support R05 remains unapproved.

### D-58 — Week-5 data loading and frozen-fold reconstruction
- Date / owner: 2026-10-30 / Thái Quang Huy requested step-by-step implementation of his Week-5 tasks.
- Scope: D03, D04 and the Week-5 start of B01 (`evaluation/metrics.py`). Keep the previous D-57 documentation changes. No commit, push, model fit, annotation of corpus rows or held-out scoring is part of this implementation.
- Data boundary: check the pinned archive and CSV/JSONL hashes before parsing. Load benchmark Train by default, preserve raw inputs and official row order, and expose the author-tokenized field only with explicit `reproduction=True`. ViSpamReviews Dev/Test labels and UIT Test labels require `design-freeze`; R1 retains its registered Dev exception. Real-data checks use Train labels and held-out structural counts only.
- Fold boundary: reproduce the exact union-find root strings of `scripts/data_facts.py` with scikit-learn 1.9.1. Compare the four reconstructed assignment hashes and class supports with the frozen records. Keep the existing manifest wrapper schema. `save_manifest` requires an explicit output directory outside frozen storage; the CLI restricts output to temporary storage and refuses existing outputs. It never updates `folds.md`.
- Observed result: two independent CLI runs reproduced all four frozen assignment hashes, with identical supports and unchanged original file bytes. Temporary artifacts remain under ignored `tmp/week5-folds-20261030-1` and `tmp/week5-folds-20261030-2`.
- B01 boundary: implement hard-label, probability and thirty-pair/aspect metrics now. Calibration, bootstrap, Holm, Wilson and evidence-hit integration remain Week-6 work. Add the `sklearn.*` missing-stub exception to mypy imports; strict checking of project code remains enabled.
- Alternatives rejected: restore archived code wholesale, change canonical hashes or labels, regenerate frozen manifests, read held-out labels for this validation, or report B01 fully complete.
- At the start of this implementation, D-38 was undecided. Huy subsequently confirmed the team's v2 decision, recorded above. D03/D04 preserve raw text and frozen groups; D05 implements the adopted preprocessing. Label Studio and Kaggle readiness need their own observed evidence.
- Review correction: source checkouts can verify the freeze tag through Git. Wheel/Kaggle runners have no repository metadata, so loaders also accept an explicit `has_gate(tag)` verifier, following the existing annotation-tool interface. The runner must verify its frozen run/configuration evidence; a missing verifier and missing Git fail closed. Tests inject both gate states on synthetic files and never depend on the current checkout's tag. This preserves the freeze requirement and does not mark G2 passed.

### D-59 — Guided aspect selection in the local annotation UI
- Date / owner: 2026-10-31 / Huy requested a simpler interface after trying the thirty-button layout.
- Decision: add an opt-in `guided_v2` interface. Mark an opinion span with one generic label, then choose a Vietnamese aspect and polarity in a per-region hierarchical menu. Keep all thirty canonical pairs, allow several exact pairs on the same span, and retain the empty-pair case. Do not form a Cartesian product of separate aspect/polarity selections.
- Compatibility: keep the `pairs_v1` interface and existing bundles readable. Record the interface in new private bundle sidecars. Create a new write-once synthetic bundle; do not edit the original bundle, task text, annotations, corpus, sampling config, guideline or frozen manifests. Exported JSONL retains the guideline's canonical pairs and code-point spans.
- Import boundary: join the generic span and taxonomy by their region ID; reject missing, duplicate or orphan controls, unknown or incomplete paths, mixed interfaces and invalid raw-text offsets. The CLI must keep checking the original bundle hashes and identities.
- Implementation and checks: add focused synthetic regressions, implement the versioned XML and strict converter, create the new five-task bundle, inspect a rendered preview when available, and run the repository checks. A preview or API check does not complete Huy's real UI export/import round trip.
- Authority: local implementation only. No commit, push, project replacement, automatic corpus labeling or change to the scientific protocol.

### D-60 — Compact annotation workspace after Huy's usability feedback
- Date / owner: 2026-10-31 / Huy requested another UI improvement and identified excess text and scrolling as the main obstacle.
- Observed baseline: the D-59 panel uses three vertically stacked instruction sections and exceeds a typical laptop viewport even for a one-line review. Huy completed and exported its five synthetic tasks; the unchanged export imported five records with declared code-point offsets.
- Decision: replace the repeated instruction cards with a compact reading/labeling workspace, concise product context, adjacent review and per-region pair controls on wide panels, and a short optional note field. Preselect only the generic marking tool; never preselect an aspect or polarity. Keep every canonical pair, raw character selection, region validation and the `guided_v2` result schema.
- Preservation: keep the submitted export (including its original `.json.json` filename), imported records and earlier bundles unchanged. Create a new write-once `week5_compact.SV1` bundle. This is a layout revision, so completed annotations remain valid and need no relabeling. It does not complete A03 or evaluate corpus annotation quality.
- Acceptance: compare rendered panel height with the previous UI on equivalent synthetic content, inspect wide/narrow layouts and larger text, exercise mark/select/change/remove/empty/note states with the installed frontend, rerun the importer on prior results and the repository checks, and obtain a scoped independent code review.
- Authority: local UI and evidence changes only. No model, data, guideline, gate, commit, push or user-project replacement changes.

### D-61 — Synchronize documentation after Huy's Week 5
- Date / owner: 2026-11-01 / Thái Quang Huy explicitly requested consistent Markdown documents and specifications after his Week-5 completion.
- Decision: record the current implementation status in `docs/PROJECT_STATUS.md`. Link the specifications, task plans and operating guides to this record. Correct stale implementation descriptions and document the implemented loader, manifest and annotation interfaces.
- Preserve: contract version 4.2.0, scientific definitions, dataset values, frozen hashes, corpus labels, guideline version 3.3.0 and task ownership. D05 remains pending. B01 is started, not complete. No group gate or shared Git delivery is marked complete.
- Evidence boundary: use the recorded Week-5 checks and Huy's submitted UI/Kaggle evidence. Keep historical results with their original dates. Do not present old checks as new measurements or a synthetic tool check as corpus annotation.
- Writing: apply the existing ASD-STE100 Issue-9 policy to new English prose. Apply clarity principles to Vietnamese without claiming formal STE compliance. Preserve commands, identifiers, numbers, conditions and exceptions. Record the review in `docs/writing/STE_AUDIT.md` and the Markdown inventory in `reproducibility/week5/DOC_SYNC.md`.
- Alternatives rejected: mark every task complete, change the research protocol to fit implementation, rewrite historical evidence, or claim complete STE compliance from heuristic checks.
- Authority: local documentation and its verification only. No code behavior, dependency upgrade, corpus annotation, model run, server launch, commit, push or merge is authorized by this synchronization.
- Publication follow-up, 2026-11-01: Huy explicitly requested pushing the completed Week-5 work. This authorizes the necessary local commits and a normal push of `feature/week-five-foundations`. Keep private data outside Git, verify the pushed commit and check its CI. This request does not authorize merging into `main` or changing branch protection. The preceding local-only statements describe the earlier implementation and documentation checks.

- Integration follow-up, 2026-11-01: Huy then explicitly requested merging the completed work. This authorizes merging through a pull request into `main` and updating the delivery evidence. PR #85 merged head `8cc4d24` at commit `b2e53a4`. The merge tree matches the checked branch tree. Record the PR checks and the merge commit's own CI in `week5/delivery.json`; preserve the earlier local snapshots. The authorization does not change branch protection, data gates, task ownership or the remaining Week-6 scope.

### D-62 — Review Huy's Week-5 readiness and require documentation synchronization at each handoff
- Date / owner: 2026-11-01 / Thái Quang Huy, explicit request to review his remaining work, remove obsolete Markdown instructions and require documentation review before each new task or week.
- Scope: review all tracked Markdown files and compare Huy's Week-5 tasks with the accepted schedule, implemented interfaces and recorded evidence. Do not implement Week-6 tasks or change Minh's ownership. Publish this follow-up through a PR under Huy's earlier explicit push and merge requests for the Week-5 delivery. Keep the normal checks; do not bypass branch protection.
- Findings: the report outline still named `project_light_v1`; the implementation plan had two different weekly indexes, an obsolete main-CI statement, a task-code PR-title instruction and incomplete R1/ablation/gate exceptions. The annotation guide repeated the old UI procedure with an immutable bundle name. Correct these documents against the existing contracts.
- Decision: use one current per-person schedule in IMPLEMENTATION_PLAN §9.2 and PROJECT_STATUS for current evidence. Keep old results, published proposals and validation snapshots as dated history. Use `project_light_v2` in the report outline, as D-38 already requires. Shorten the current UI procedure and retain the legacy result-format contract.
- Deferred suggestion: the earlier plan proposed that Huy help with R05 in Week 12, subject to both members' approval. Preserve that suggestion here instead of the active schedule. It remains unapproved; R05 ownership stays with Minh. This review does not assign extra work to Huy.
- Workflow: before closing a task or moving to another task, week or milestone, review all tracked Markdown and synchronize affected documents. Record evidence, remaining work and its owner. Run the applicable checks and inspect the final diff. AGENTS, CONTRIBUTING, the AI prompt and the PR checklist use this requirement.
- Readiness: no mandatory Huy Week-5 coding task remains under the accepted schedule. Huy confirmed that the Kaggle notebook is Private. This is user confirmation, not an assistant inspection of the account. Compact-XML use in Huy's authenticated project remains optional and unverified. Full B01, D06, A03 and project dependency checks on Kaggle remain Week-6 work; group gates keep their existing requirements.
- Invariants: preserve dataset rows, labels, splits, hashes, frozen folds, model-selection rules, the Test protocol and guideline 3.3.0. This decision changes documentation and the handoff workflow, not runtime behavior.

### D-63 — Remove T02 and simplify the collaboration workflow
- Date / owner: 2026-11-02 / Thái Quang Huy, explicit request to remove T02 and the required-check setup from the project workflow.
- Decision: remove T02 from the active ROADMAP, task instructions, per-person schedule and pending-work list. Do not replace it with another GitHub administration task. Configuring or verifying branch protection and required status checks is optional and is not a task, week or milestone completion criterion.
- Workflow: use a descriptive branch, implement the scoped change, run the applicable checks, record the results and open a pull request. Peer review remains optional. CI continues to run on pushes and pull requests as test feedback. Keep the existing local checks, data privacy rules and explicit authority for commit, push and merge.
- History: the T02 requirements in D-54, D-57 and other dated records describe the earlier workflow. This decision supersedes those requirements. Retain dated evidence and validation snapshots; replace obsolete GitHub handoff instructions with a historical record.
- Scope: repository documentation, collaboration rules and retirement of the matching GitHub task. This request does not change GitHub settings, CI workflows, runtime code, dependencies, scientific gates, dataset hashes, labels or model-selection rules. Removing an administrative task does not complete the remaining implementation or group gates.
- GitHub follow-up: the repository still had the open T02 issue [#14](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/issues/14). Huy's explicit request to remove the task authorizes retiring this matching issue. It was closed with `state_reason=not_planned` on 2026-11-02. No comment was posted, and the historical body, labels and assignee were retained.
- Alternatives rejected: keep T02 pending, rename the same administration checklist, require proof of GitHub settings before Week 6, or remove the automated quality checks.
- Validation, 2026-11-02: reviewed all 36 tracked Markdown files and updated 13. T02 is the only removed ROADMAP task; other task rows and the Week-6-onward schedule retain their contents. DATA_SPEC, ML_SPEC, SYSTEM_SPEC, the scientific sections of PROJECT_SPEC, implementation, dependencies and CI workflows have no Git diff. Local Ruff 0.17.3 passed; mypy 2.4.1 passed on 27 source files; pytest 9.2.0 passed all 87 tests; documentation validation passed 554 checks with no failures. Git diff whitespace checks passed. These are local results, not new GitHub CI or merge evidence.
- Publication follow-up, 2026-11-02: Huy explicitly requested committing, pushing and merging this change. Publish the documentation on `docs/simplify-collaboration-workflow`, open a pull request into `main` and merge the verified head. This authorization covers the D-63 delivery; it does not change GitHub protection settings or the scientific gates. The validation paragraph above retains the results of the local checks before publication.

### D-64 — Shared preprocessing and private segmentation cache (D05)
- Date / owner: 2026-11-06 / Minh (SV2), implementation requested with an AI coding assistant.
- Scope: implement D05 on `feature/shared-text-preprocessing`. A02 keeps its existing evidence. No annotation round, training, model evaluation, application, push or merge is part of this work.
- Resource pin: VnCoreNLP commit `62bbc58fe5d113c898eae112656be97dcf50b3a0`, jar 1.2 and the two word-segmentation models. Keep `py_vncorenlp==0.1.4` and all backbone revisions. Record downloaded byte hashes in `configs/text/segmenter.yaml`.
- Tone normalization: copy the 16 literal substitutions from `Utils.NORMALIZER` at that commit into `configs/text/tone_v1.yaml`. Preserve their exact case behavior. This follows the pinned RDRSegmenter, without an informal-word transform.
- Dependency addition: the environment has no Parquet engine. Add `pyarrow==26.0.1` for the required v2 cache, subject to wheel checks for Python 3.11 and 3.13. Do not change any existing dependency pin.
- Offset implementation: keep line-break provenance alongside the step-3 text. The text still replaces all whitespace with spaces. Clause splitting reads the provenance to retain the line boundaries required by ML_SPEC §16.4. Entity characters map to the full source entity. Gold spans stay unchanged.
- Window implementation: isolate an oversized word during packing, then clip its content IDs during encoding and return `PATHOLOGICAL_WORD_TRUNCATED`. Coverage uses selected encoded IDs over the sum of joint token counts of all packed windows, before clipping. Special tokens are excluded.
- Cache contract: one row for each official input row. ViSpamReviews keeps `train:<index>` keys and separate review/description columns. UIT keys are `uit:train:<index>` and `uit:dev:<index>`. Cache metadata includes preprocessing, resource, tone and source hashes. Missing keys fail closed. Only the permitted D05 splits are processed.
- These choices implement the existing contract. They do not change D-23 groups, dataset bytes, labels, folds or gates. Test results and completion remain pending until recorded in the D05 handoff.
- Alternatives rejected: moving a gold span, retaining newlines in step-3 text, a v1 cache renamed as v2, unpinned downloads, or silent live segmentation on a cache miss.
- Local evidence: the D05 cache contains 23,181 official rows and round-trips all 37,465 fields. The three sample manifests present on this machine retain their byte hashes. Four private fold files are absent here; D05 does not regenerate them. The D05 handoff records the Windows JVM diagnostic and the final checks separately from CI or merge.

### D-65 — D05 review: fail-closed configuration and tone-table identity
- Date / owner: 2026-11-07 / Minh requested a review of D05 correctness.
- Findings: configuration validation accepted a missing wseg resource hash or a transform order that the implementation did not execute. The tone-table cache used only its path, so file changes could leave an old table in memory. Cache generation also used the default tone path instead of the path verified by the selected segmenter configuration.
- Correction: require the complete wseg resource set, valid fingerprints and the implemented transform order before initializing Java or trusting cache metadata. Cache parsed tone tables by their bytes. A real Segmenter normalizes tones with its configured table and verifies the configured digest each time. Use that method in preprocessing orchestration and backbone preparation.
- Portability correction: when an explicit config retains the `configs/text/segmenter.yaml` layout, resolve relative resources from that artifact root. The installed package location must not redirect a copied config to nonexistent resources in `site-packages`. Test this with a synthetic relocated artifact tree.
- These corrections implement the existing hash and preprocessing contract. They do not change the pinned table, resource bytes, dataset bytes, labels, D-23 groups, frozen folds or gates. Keep the existing cache and earlier validation snapshot. Record the new review checks separately.
- Alternatives rejected: accept incomplete resource fingerprints, trust a stale in-memory table, or regenerate the private cache without evidence of changed output.

### D-66 — Preserve supplementary Unicode at the pinned Python/Java boundary
- Date / owner: 2026-11-07 / Minh requested another D05 review and hands-on examples.
- Observed defect: the synthetic `👩‍💻` example became U+F469 U+200D U+F4BB in PhoBERT preprocessing. A direct probe showed that the pinned bridge's `java.lang.String(text)` constructor truncated supplementary code points. Constructing the Java string from explicit UTF-8 bytes preserved U+1F469 U+200D U+1F4BB. The default normalization and raw-backbone paths preserved the original input already.
- Correction: keep py_vncorenlp, PyJNIus, Java, jar/model and backbone pins. Adapt only py_vncorenlp's Java String factory to its UTF-8 byte constructor. Register `segmenter_v2` and `bridge_version=utf8_java_string_v1` in config/cache metadata so the old cache cannot be accepted as corrected output. Add actual-Java supplementary-Unicode regression cases.
- Cache handling: preserve the original cache, sidecar and config under private `data/interim/archive/`. Rebuild only the three permitted D05 splits at `data/interim/segmented_v2.parquet`, after verifying source hashes. Preserve earlier aggregate validation snapshots as history and mark them superseded for current D05 acceptance. Record new cache and test evidence separately.
- Scope: this repairs the existing emoji-preservation requirement. It does not change corpus bytes, labels, D-23 groups, frozen manifests, dependency pins, design choices, annotation access or held-out gates. No model training or evaluation is authorized by this correction.
- Alternatives rejected: remove emoji, map private-use characters back by guessing their origin, change dependency versions, silently reuse the old cache, or display corpus rows to demonstrate the behavior.

### D-67 — ReviewInsight baseline implementation and unresolved selection case
- Date / owner: 2026-11-09 / Minh (SV2), requested Goal 1 implementation.
- Scope: B07 (IB/I0) and B08 (I1), using only UIT Train/Dev. Preserve D05, annotation labels, A03 ownership, held-out gates and all frozen artifacts. No push, PR or merge.
- Mining convention: count each segmented unigram/bigram occurrence in the complete Train text in the denominator. Count it once per target in the numerator when wholly contained in at least one valid raw span with that aspect or polarity. Union overlapping spans of the same target. A multi-target occurrence can count once for each target. Invalid spans retain pair labels but provide no mining evidence. Use D05 provenance and lossless alignment to the cached, tone-normalized segmented words. Reject alignment failures without guessing or moving gold offsets.
- Review boundary: mined candidates are private aggregate term lists, not a reviewed lexicon. Do not resolve competing polarity entries automatically. The itemwise review must address names, stores, numbers, noise and ambiguous entries before publishing a usable resource. Standalone polarity negators are prohibited. Unreviewed I0 results cannot close B07.
- Protocol gap: ML_SPEC section 16.3 orders exact I1 score ties by smaller C, then threshold 0.5. It gives no order when only 0.3 and 0.4 tie at the best C and 0.5 is worse. Stop selection in that case and require an authorized specification decision before proceeding. Do not add a tolerance or arbitrary threshold preference.
- Implementation convention: use an inclusive probability threshold (`p >= tau`), liblinear's default optimization settings and fixed random_state 42. No extra tuning, class weighting, resampling or per-label thresholds. Check every Train label has both classes before fitting.
- These details implement the baseline interfaces. They do not authorize a scientific protocol deviation. The unresolved tie remains pending unless the grid avoids it. Local run and check evidence will be recorded separately from CI and shared gates.
- Alternatives rejected: count overlapping annotations twice for one occurrence/target, index normalized strings with raw offsets, silently substitute segmentation, invent a remaining tie rule, or claim an automatic lexicon filter is a hand review.
- Integration finding before fitting: the initial full-review cache projection failed on 7 Train and 3 Dev comments. Aggregate comparison showed no lexical character changes after removing whitespace and segmentation/source underscores. Treat source underscores as segmentation separators during alignment, while retaining the raw character ranges. Do not change D05 bytes. Full-review tokens also cross `clauses_v1` boundaries. Use an explicit additional private clause cache, with the same pinned Segmenter and D05 normalization, when a reviewed I0 lexicon is evaluated. Never silently split a lexical token or substitute a segmenter. The failed run directory is retained as aggregate alignment evidence.
- Local outcome: the final r6 run aligns all 7,785 Train and 1,112 Dev comments and records 4,854 unique Dev clauses. It retains 1,136 mining candidates for owner review. I1 selects C=2 and threshold 0.3, with Dev pair micro-F1 0.71155365892208. IB scores 0.24211968935587025. No unresolved threshold tie occurs. The initial run covered IB/I1; B07 completion is recorded under D-70. Local Ruff, mypy and 181 tests pass, with zero skips. The known Windows JVM diagnostic remains visible despite pytest exit code 0. The documentation review covers 39 tracked Markdown files. This evidence does not establish CI, publication, shared gates or Test performance.

### D-68 — Delegated itemwise lexicon review
- Date / owner: 2026-11-09 / Minh (SV2), requested review of all Train-derived candidates.
- Scope: inspect 1,136 term/target candidates, record every keep/drop decision and reason, prepare a versioned resource and evaluate on permitted UIT Dev. Do not add terms or change mined targets/thresholds.
- Criteria: remove names, numeric proxies, incomplete fragments and context-dependent polarity terms. Keep technical aspect terms and explicit evaluations. Rejections do not relabel corpus data. No Dev error inspection informed this review.
- Outcome: retain 557 entries (296 aspect entries and 261 polarity terms), reject 579, and record I0 Dev pair micro-F1 0.6010362694300518. Source decisions and prior hashes are retained in the private archive. D-70 standardizes role metadata and completes acceptance without adding another sign-off round.

### D-69 — Goal 1 audit: resource schema, snapshots and selection provenance
- Date / owner: 2026-11-09 / Minh requested a complete Goal 1 logic/risk review and a task-by-task acceptance guide.
- Confirmed defects: reviewed lexicon snapshots omit the now-required hash sidecar. The runner copies a fixed default tone file instead of the selected Segmenter's verified tone table. Estimator parameters come from the last C fitted, which can misreport the selected model. Lexicon loading converts an aspect string to a set of characters instead of rejecting the malformed YAML. Boolean/float polarity values and noncanonical spacing are not rejected strictly.
- Corrections: snapshot the sidecar and selected tone table. Record estimator parameters for the winning C, and record fit iteration counts with a fail-closed convergence check. Enforce the declared lexicon schema and Train source fingerprint. Pin the unchanged current lexicon hash in a new baseline config version. Keep all previous artifacts and reports as dated snapshots. These changes do not alter any mined term, polarity, probability threshold, optimizer setting or selection rule.
- Audit evidence: add a synthetic runner integration test that observes fitting inputs, a safe aggregate-only checker for the saved run, and an operating checklist for each B07/B08 component. The checker can recompute metrics from private predictions without training again or opening Test labels. Machine checks verify code, decisions and artifacts within their recorded scope.
- Existing protocol gaps and limits remain: the unresolved I1 0.3/0.4 tie case, review workflow (superseded by D-70), Java Windows diagnostics, deferred N14 and Test evaluation. No task belonging to Huy, group gate or publication is completed by this review.
- Outcome: `baselines_v3_r1` retains all three Dev scores exactly. Each of the three C values converges for all 30 labels, with maximum iterations 9, 9 and 10. The saved-run checker passes data, IB, mining/review, I0, I1 and artifact checks, including 3,103 I0 pair-evidence bounds. Full local validation passes Ruff, mypy on 41 source files, 195 tests with zero skips and 660 documentation checks. The known JVM diagnostic remains recorded despite exit code 0. Review covers 39 tracked Markdown files and new Goal 1 guides. No corpus label, scientific gate or publication status is advanced.

### D-70 — Complete Goal 1 with recorded itemwise review
- Date / owner: 2026-11-09 / Minh (SV2), explicit instruction to complete Goal 1 without a separate reviewer-signature wait and to explain each implemented task.
- Acceptance change: the recorded itemwise review of all 1,136 Train candidates, its keep/drop reasons, verified resource hashes and actual UIT Dev evaluation satisfy B07. Remove the separate personal hand-review gate from ML_SPEC section 16.3 and the runtime completion logic. This changes the review workflow, not the mining thresholds, terms, labels, negation rules, C/threshold grid, seed, data permissions or Test protocol.
- Resource provenance: use role-based review metadata (`itemwise_editorial_review`, `review_status: complete`), without attributing individual item decisions to Minh. Preserve source fingerprints and all decisions. Create a new ledger/resource/config version because the metadata and its hashes change. Archive superseded Goal 1 snapshots privately with their original bytes and fingerprints.
- Delivery: keep current Goal 1 files focused on implementation and reproducible results. Retire obsolete incomplete-review instructions and tool-specific process labels from the current handoff. Do not claim that source data, decisions or results changed, that a named person performed an unobserved action, or that any Test/CI/group gate passed.
- Definition of completion: B07 and B08 have implementation, meaningful tests, complete itemwise review, aggregate Dev results and a consistent operating guide. Mark Goal 1 complete locally once these checks pass. N14, model persistence, I2, serving, shared gates and publication remain separate work, not unfinished Goal 1 tasks.
- Outcome: `baselines_v4_r1` records B07, B08 and Goal 1 as complete. All six saved-run checks pass. All terms/targets and 1,136 review decisions match their prior versions, and all three Dev scores are identical. Source data/cache hashes are unchanged. Local Ruff, mypy on 41 source files, 195 tests with zero skips and 634 documentation checks pass. Superseded Goal 1 evidence is preserved in a private archive with a 19-file fingerprint manifest. The current handoff explains each task's input, processing, output and verification commands.

### D-71 — Keep a compact Goal 1 file index
- Date / owner: 2026-11-09 / Minh requested a list of files to inspect and removal of redundant material.
- Remove the duplicate Goal 1 guides, narrative review reports, transient inventories and unused config versions 1–3. Keep implementation, tests, config v4, resource/hash, decision ledger, actual metrics and validation evidence. Existing private run snapshots retain the old configurations.
- Keep one short index in `reproducibility/insight/README.md` and repair incoming links. This cleanup changes no algorithm, terms, dataset, score or completion state. Update the config fixture to reference the current version.
- Validation: 39 tracked Markdown files reviewed, no remaining links to the deleted guides. Ruff and mypy pass, all 195 tests pass with zero skips, documentation validation passes 617 checks, and the diff has no whitespace errors. Remove the task's temporary helper scripts after checks. Retain the known JVM diagnostic in local validation evidence.
### D-72 — Implement Huy's Week-6 work and prepare shared annotation checks
- Date / owner: 2026-11-07 / Thái Quang Huy explicitly asked to execute the reviewed Week-6 work.
- Scope: prepare the pinned local environment and D05 cache, complete B01, implement Train-only D06 and the B02/B03 classical pipeline, prepare N01/N02 code and notebooks, and add the shared A03 agreement tool. Keep Minh's remaining ReviewInsight, API, web and deployment tasks assigned to Minh. No commit, push, merge, deployment or submission is part of this request.
- Protocol: verify every source hash and frozen fold before corpus use. Use ViSpamReviews Train and UIT-ViSD4SA Train for development; UIT Dev is permitted only for ReviewInsight. Do not read ViSpamReviews Dev/Test labels, UIT Test labels or in-domain test labels. Calibration and neural regression tests use synthetic examples. A03 requires both independent human annotation files; do not create labels for Huy or score a single annotator before both files are ready.
- Classical ruling: M1c uses the C selected for M1 on cv5_row, as IMPLEMENTATION_PLAN B03 specifies. M0 predicts the majority class and uses fitting-partition class priors as probabilities. Fit vocabularies and every learned transform inside each fitting partition. Store row-level OOF predictions and model arrays only under ignored artifacts/; public results contain aggregates only.
- Cache ruling: the local checkout has the correct four frozen fold files. It lacks the private D05 cache. Rebuild the cache only from verified local sources with the merged segmenter_v2 configuration, preserving the registered transform, resource hashes, sample manifests and permitted three-split population. Do not overwrite a different existing cache or silently change its hash.
- EDA: use the installed matplotlib 3.11.2 for aggregate PNG figures and record that version. Protect Eval/Anchor rows in any displayed n-gram or example view; keep notebooks free of saved corpus output. This does not add a model input or change a training population.
- Gates and handoff: record G0 evidence before classical execution. Do not declare G1 complete while IB/I0, the deployed single-review slice or measured Kaggle timings are missing. Prepare GPU runners and record local synthetic verification separately from actual Kaggle runs. Keep the original dated D05 snapshots; correct only current status statements that still describe its completed merge as pending.
- Results: source/fold checks passed, the v2 cache reproduced SHA-256 26fe98281b0c560bcea626a4ce7b3e1e91f214001cb6c0de893269dfbed2e518, and eight new aggregate Train figures passed visual review. The completed classical study has 112 fold fits; M2w with C=0.5 leads cv5_row (0.7232928721) and scores 0.7217876929 on gcv5_product. B03 completed both three-fold regimes for M2w and M1c. M1 C=2 was refit on all 14,284 Train rows, exported as private JSON/.npy arrays and checked for loader parity. Full configs, source/environment identities and aggregate records are retained.
- Interrupted work: the first study was stopped during a formatting/resume correction. Three completed jobs and their 15 fold records remain under the earlier identity; none supplies selection evidence for the final 112-fit study. A subsequent source-bound namespace and transaction recovery prevent stale reuse. No failed or interrupted work was replaced with invented results.
- Packaging: regex 2026.9.29 is now a direct dependency because handcrafted features import it. This version was already locked. The optional eda extra records installed matplotlib 3.11.2; model pins and requirements.lock remain unchanged. A fresh wheel and two private Kaggle archives were built locally. No dataset was uploaded.
- Kaggle startup follow-up (2026-11-07): Huy's screenshot shows the attached wheel but the fixed `/kaggle/input/viettrust-code` glob returns zero files. The exact remote mount is not visible. Discover the unique code bundle and data cache below `/kaggle/input`, checking adjacent bundle files/directories. Stop clearly on missing or ambiguous inputs instead of selecting an arbitrary match. This corrects the notebook's path assumption without changing package bytes, dependency pins, corpus hashes, manifests, training configuration or gates. Verify relocated synthetic inputs without installing packages or accessing corpus text; actual Kaggle execution remains pending.
- Kaggle source-archive follow-up (2026-11-07): Huy's directory listing confirmed that Kaggle extracted all three ZIP inputs. Restore the original ZIP bytes from the pinned author commit into a Kaggle working directory. Retain the uploaded cache, manifests and UIT files, and require every existing corpus fingerprint before training. Do not recreate ZIPs from CSVs or relax a hash check. The exported notebook records DATA_HASH_OK and a completed CUDA smoke fold. N02 timings, quota, budget decisions and group gates remain pending.
- Initial pending state, before later calibration and Kaggle follow-ups: local CUDA is unavailable. N01 GPU smoke, N02 measured times/budget decision, SV1 corpus labels for A03, actual A04 labeling, Minh's remaining work, group signoff and B06 submission remain unverified. Final checks and Markdown review are recorded separately in reproducibility/week6/validation.json.
- Pending after the N01/calibration follow-ups, before D-75: N02 measured times and budget decision, A03 discussion, actual A04 labeling, Minh's remaining work, group signoff and B06 submission. N01 and calibration scores have separate evidence in the Week-6 checklist. D-75 later records completed N02 timing and budget; local CUDA remains unavailable and Huy supplied the remote Kaggle notebooks.

### D-73 — Preserve pinned runtimes at Windows Unicode path boundaries
- Date / owner: 2026-11-07 / Huy's authorized Week-6 environment preparation exposed two reproducible path failures.
- BLAS discovery: threadpoolctl 3.7.0 receives a damaged non-ASCII module path from the Windows snapshot structure. The same module handle resolves to an existing correct path through GetModuleFileNameW. On Windows with this pin, make only invalid snapshot paths fall through to the library's existing wide-character resolver. Keep thread limits and installed package files unchanged; other platforms keep their normal behavior.
- Java resources: the pinned PyJNIus/Java path and the jar's URL-based resource lookup fail for the repository's non-ASCII or spaced path. The same verified jar/model bytes initialize successfully from a space-free ASCII temporary directory. Stage these public resources under a deterministic hash-keyed OS temporary path when necessary, and verify each staged file before use. Preserve configured resource identity, pins and the segmenter_v2 UTF-8 bridge. Do not move corpus data or change model bytes.
- Evidence: reproduced each failure using synthetic text, compared the narrow path boundary, then verified a process-only BLAS resolver and the same Java resources at an ASCII path. Synthetic BLAS/thread-limit and Java resource-path regressions pass. Real Java segmentation rebuilt the exact registered cache. The pinned JVM can emit a Windows access-violation diagnostic under pytest while tests continue to a successful process exit; the standalone synthetic demo also passed. Final suite results are retained separately in the Week-6 validation record.
- Alternatives rejected: remove thread limits, guess corrupted path characters, change dependency pins, rename the user's repository, or alter source text to hide Unicode loss.

### D-74 — Repair Kaggle tokenization and session bootstrap
- Date / owner: 2026-11-07 / Huy requested repair of all errors in the exported notebook.
- Observed failure: N02 stops at XLMRobertaTokenizer.build_inputs_with_special_tokens, which is absent in the pinned Transformers 5.5.0 backend. The existing fake tokenizer tests expose only the legacy interface. Record the failing notebook and reproduce the same boundary before repair.
- Repair scope: use the tokenizer's public call interface for special tokens and validate the exact retained content IDs. Preserve whole-word truncation, the oversized-word exception, masks, the 256-token limit and all model revisions. Test all three real pinned tokenizers and the later synthetic M5/I2 paths.
- Bootstrap scope: install the attached corrected wheel on each fresh session, detect stale imports, verify required package versions and tokenizer interfaces before fitting. Restore source ZIP bytes only from the pinned author commit when Kaggle has extracted them. Keep original hashes and all held-out gates.
- Run identity: preserve previous smoke evidence and interrupted timing outputs. Use a wheel-specific output directory for repaired code, retaining the runner's source/config identity checks. Rebuild the existing wheel and code archive; keep the private data archive unchanged. No new launcher or duplicate data bundle is required.
- Verification boundary: CPU tests and synthetic forwards can establish API compatibility; only a new Kaggle CUDA run can complete N02 timing. Do not fabricate timings or mark N02 or a group gate complete.
- Evidence: two Rust-tokenizer regressions failed with the same AttributeError before repair. All three real pinned tokenizers passed content, long-input and description-window checks after repair. Five N02 branches completed with real tokenizers, one-layer random encoders and synthetic data on CPU. The first synthetic probe reduced the embedding vocabulary too far for its fixture; correcting the fixture to the pinned vocabulary sizes resolved that probe without changing model code.
- Alternatives rejected: downgrade Transformers, manually guess special-token layout, rebuild source ZIPs from extracted CSVs, conceal hash conflicts, or reuse old completed timing artifacts under changed source identity.
- Delivery: repaired both existing notebooks and rebuilt the existing wheel/code archive. Preserved the original data archive and recorded earlier package hashes. The repaired notebooks have clean outputs and remain NOT EXECUTED on Kaggle. No external upload, commit or merge was performed.

### D-75 — N02 measured CUDA timing and Target budget
- Date / owner: 2026-11-07 / Huy supplied the completed Kaggle notebook and current GPU quotas.
- Evidence: `viettrust-week6-huy.ipynb`, SHA-256 `6249318b456660b1d563cec7fd4dc73fd623816e6a4bc8f97cbdfe0a606d9d09`. All eight code cells have consecutive execution counts; no exception output is present. The summary contains the five expected timing jobs on Tesla T4 with CUDA, effective batch 16 and seed 42. The output directory identifies repaired wheel `ebab17ca090e`. Installation, three tokenizer checks and source fingerprints passed. The assistant inspected the supplied outputs and did not execute the notebook or independently inspect its private ZIP.
- Measured seconds for one training epoch plus stopping evaluation: M4/PhoBERT 77.989343497; M4/ViSoBERT 80.998589481; M4/BamiBERT 74.309004320; M5/PhoBERT 75.563126398; I2/PhoBERT 64.916924297. M5 description-cache setup separately took 1093.827089784 seconds for 1,637 descriptions and 3,402 windows. The M5 and I2 PhoBERT choices are temporary timing configurations. No backbone was selected, no score partition was evaluated, and no held-out Test labels were used.
- Quota source: Huy reported `01:28 / 30 hrs` used for the first account, leaving 28 hours 32 minutes, and approximately 20 hours available for the second. The combined reported balance is approximately 48.53 GPU hours. This is a user report, not a direct account inspection or a promise of future quota.
- Quota assumption: treat the two reported balances as independent account quotas for this plan. Recheck this allocation if the balances belong to a shared account.
- Planning assumptions: use 10 epochs for every fit, the configured maximum rather than an observed mean or frozen `final_epochs`. Use the three measured M4 times for the screen; use the slowest measured M4 time for later M4 fits while `B*` is unknown. Use temporary PhoBERT measurements for M5 and I2, and a 1.7 multiplier for full-Train ReviewGuard refits (§7.3). Product-group balance and other I2 backbones can change runtime. The following values are estimates, not additional measurements.

| Block (§7.5, §16.7) | Fits | Planned epochs | Hours / epoch | Planned hours |
|---|---:|---:|---:|---:|
| M4 backbone screen | 27 | 10 | 0.021602, mean of three measured backbones | 5.832 |
| M4 seeds 13, 2026 | 6 | 10 | 0.022500 | 1.350 |
| M4 loss study | 6 | 10 | 0.022500 | 1.350 |
| M4 product-group CV | 9 | 10 | 0.022500 | 2.025 |
| M5 learning rates | 9 | 10 | 0.020990 | 1.889 |
| M5 extra seeds | 6 | 10 | 0.020990 | 1.259 |
| M5 product-group CV | 9 | 10 | 0.020990 | 1.889 |
| M5 shuffled-description control | 6 | 10 | 0.020990 | 1.259 |
| Full-Train M4 and M5 refits | 6 | 10 | 0.036966, scaled mean | 2.218 |
| Two non-selected backbone refits | 2 | 10 | 0.038249 | 0.765 |
| I2 | 11 | 10 | 0.018032 | 1.984 |
| **Target training total** | **97** | | | **21.821** |

- Cache and reserve: allow a fresh description-cache build for each of the 33 M5 fits, even though reuse can reduce this cost: `33 × 1093.827089784 / 3600 = 10.027` hours. Training plus this allowance is 31.848 hours. Add 25% for setup, tokenization, checkpointing, downloads and runtime variation: **39.809 planned GPU hours**, leaving approximately **8.724 hours** against the reported combined balance. This is a planning scenario, not a guaranteed upper bound. Contingent and Extension fits are outside the 97-fit total and require a new comparison when triggered.
- Decision: retain the complete Target plan (86 ReviewGuard + 11 I2 fits), with no budget cut now. Keep all required M5, product-group and shuffled-control experiments. Recheck remaining quota and actual runtimes before later batches; if insufficient, follow §7.5 and §16.7. N02 is complete by the supplied timing evidence and this recorded budget. G0/G1 signoff remains separate; do not start N03 before G1.
- Artifact retention: the notebook reports `/kaggle/working/viettrust-week6-timing-ebab17ca090e.zip`. Retaining this full timing archive is optional. Preserve the supplied notebook and the original `summary.json`, `runs.json`, and each timing job's `config.json` and `result.json` to retain the run records required by ML_SPEC §15. A small private metadata archive can replace the full ZIP. Export completion does not establish local retention or independent verification of these files.
- Retention clarification after Huy questioned the download: the full ZIP also contains temporary one-epoch timing checkpoints and description-cache arrays. These are not selected models or inputs to N03. Do not require their download to complete N02. This clarification does not change checkpointing, prediction retention, calibration, freeze or release requirements for later experiments. The earlier full-ZIP download advice exceeded the needs of this timing run.
- Repository verification follow-up: two notebook guard tests depended on the temporary download name `jupyter.ipynb`, which is no longer present. Keep the supplied output notebook unchanged. Run those same behavioral checks against the maintained notebook template, with dependency/CUDA preflight in its own installation cell and the run guard at the start of the fitting cell. Retain every guard assertion; do not restore a redundant download or skip the tests.
- Metadata receipt (2026-11-07): Huy retained `artifacts/week6/kaggle/viettrust-week6-timing-records-ebab17ca090e.zip` locally, 17,419 bytes, SHA-256 `acce09ba2d69b7f58a87d18f3edb418717aa85bfae40664d4820358927fe2f79`. Verified ZIP integrity and exactly 12 JSONs. All five config/result pairs match the registry and supplied repository config, corpus and manifest fingerprints. The recorded runtime source digest `de4479d0e5e1bcd94e0fafe76471f92b78cac230ec1f5b8d432fb873375da2f8` matches current code. Kaggle records no Git commit; preserve that unknown value rather than invent a commit.
- Measurement provenance: this ZIP has different measured durations from the earlier exported notebook. Keep both snapshots separately; do not claim byte equality or replace the earlier evidence. ZIP epoch seconds are 79.248532576, 81.310376974, 74.459755986, 75.017069207 and 64.920839251 for M4/PhoBERT, M4/ViSoBERT, M4/BamiBERT, M5/PhoBERT and I2/PhoBERT respectively. M5 cache setup is 1058.523035372 seconds. Records are internally consistent and retain the same protocol/source identity. Repeating the planning calculation with this measurement set gives 39.424 hours. Retain the earlier 39.809-hour planning allowance and no-cut decision; do not select a backbone or seed from timing.
- Human completion confirmation (2026-11-07): Huy confirms that he and Minh discussed A03 differences. A03 is complete; original labels and agreement scores remain unchanged. Huy confirms he has not begun A04. B06 submission is still unconfirmed. Huy's dedicated Week-6 technical tasks are complete by the recorded local/Kaggle evidence; shared A04/B06 work and group gates are separate, so this is not closure of all Week-6 responsibilities or authority to begin N03.

### D-76 — Import Huy's independently annotated A04 workbook
- Date / owner: 2026-11-10 / Huy supplied the workbook and requested import into the existing Label Studio projects.
- Source: private `VietTrust_A04.xlsx`, SHA-256 `5c208f79b0eaaa87d0d3fe5d51b1c5b1f354bc0b0ca1b4ab351079eff2c8699a`. Huy states that he annotated it himself outside Label Studio. The assistant transfers those labels without proposing or changing labels. This statement records the human source; format validation does not independently establish annotation independence or semantic accuracy.
- Preflight: 84 aspect items, 310 supplied evidence spans, 168 shuffled match items and 10 product types. All supplied offsets and quoted spans match the original task text exactly. Two aspect items explicitly have no pairs. Workbook review cells differ from task text only in CR/CRLF line endings after XML decoding; use the unchanged original task data, never normalize the annotation text or repair offsets. Frozen source, task mapping, XML and configuration checks pass.
- Transport: reuse projects 3 (aspect), 4 (type) and 5 (match) in the private `huy-week5` database. Back up the database before the import. Use the installed Label Studio annotation API inside a database transaction to add one human annotation to each existing task; refuse to overwrite annotations or nonempty drafts. An existing empty draft can be consumed by the normal submit operation. Export through Label Studio and validate with the existing importer. Keep the original workbook and final JSONL files private. No AI result files are inputs.
- Scope: this is an authorized transfer of existing human labels. It changes no annotation rule, guideline version, sample, task order, gate or owner. Record Huy's independent pass as complete only after the transfer and round trip succeed. Full A04 still requires Minh's independent pass, agreement before adjudication and a separate adjudicated set (DATA_SPEC §14.3). Test labeling remains locked until `insight-freeze`; B06 submission and group gates remain unconfirmed.
- Result: imported 84/10/168 completed annotations into projects 3/4/5 without adding tasks. One empty draft was consumed by the normal submit API. The original 55 completed annotations in projects 1/2 and all 317 task data objects match the pre-import backup. Label Studio exported all three projects; the existing importer accepted all three JSONL files, whose normalized records exactly match the supplied workbook. The source workbook remains byte-identical. Huy's SV1 pass is complete. No SV2 dev files were present; agreement and adjudication were not run. Aggregate checks and file digests are in `reproducibility/week6/validation.json`, key `a04_excel_import`.

### D-77 — Integrate both Week-6 branches and remove temporary files
- Date / owner: 2026-11-10 / Huy requested cleanup, document synchronization, commit and push.
- Upstream evidence: Minh's B07/B08 work was merged through PR #90 at `0bd2fc65eec3e16450138bd40c4b1930aee55a39`, with passing test and documentation checks. Integrate this commit into Huy's feature branch. This request does not authorize merging the feature branch into main or declaring a group gate complete.
- Decision identifiers: main already published Minh's D-67 through D-71. Rename the unpublished Huy entries and their Markdown references to D-72 through D-76, respectively. Original notebook and JSON snapshots retain their recorded identifiers and bytes. In those Huy snapshots only, D-67/D-68/D-69/D-70/D-71 refer to current D-72/D-73/D-74/D-75/D-76. Minh's published identifiers keep their meanings.
- Integration defect: both branches define `make_tfidf` with the same registered vectorizers but different column selectors. I1 supplies a two-column array; ReviewGuard supplies named columns in a larger DataFrame. The merged local implementation raises ValueError for I1. Preserve the published default array interface and its `l2` step. Add an explicit named-column option for ReviewGuard, preserving its sparse conversion and step names. Verify equivalent features on synthetic inputs and run both consumers' tests. No hyperparameter, vocabulary fitting boundary, label, corpus, metric or saved result changes.
- Cleanup scope: remove obsolete build copies, duplicate isolated check packages, temporary previews, duplicate EDA figures, temporary manifest reproductions and generated check caches. Preserve canonical manifests/figures, source data, human labels, Label Studio database/backup, model resources, fitted arrays, run evidence, the original workbook and the supplied output notebook. Record exact deletion totals and current verification in the existing Week-6 validation file.
- Cleanup execution limit: automatic approval rejected both the batch deletion and a single-target PowerShell deletion after path validation. The tool reported only `blocked by policy`. No candidate was deleted. The reviewed five-directory inventory contains 3,204 files and 95,224,572 bytes; provide CMD commands for Huy to execute. Do not report this inventory as freed space.
- CI follow-up: run `42668228970` for integration commit `9da62b6` passed installation/lint but mypy could not import `matplotlib` and `matplotlib.pyplot`. The Windows environment includes the pinned EDA extra; the workflow omitted it. Install the existing `eda` extra in CI. Keep strict type checks, dependency pins, tests and model behavior unchanged. Preserve the failed run alongside the later verification.
- Delivery evidence: branch `feature/week-six-reviewguard` was pushed with integration commit `9da62b6` and CI repair `7ab0d28`. On `7ab0d28`, both GitHub workflows passed; CI reported 332 passed, one skipped and 11 deselected tests. Local checks reported 341 passed, three skipped, Ruff and mypy success. Later record updates change documentation only. No merge into main, deployment, submission or group acceptance was performed.
- Subsequent authorization, 2026-11-10: Huy explicitly requested merging the pushed branch into main. PR #91 is the authoritative merge record, including the merged commit and its checks. The preceding delivery statement and JSON fields describe the earlier pre-merge snapshots. Recheck main, the exact PR head and verification before the authorized merge. No deployment, report submission or group gate is implied.
- Current status: Huy's technical tasks and SV1 A04 pass have evidence. Minh's B07/B08 have merged evidence. API/web/Cloud Run, B06 submission, group acceptance and A04 SV2/agreement/adjudication retain their separate pending states. This integration changes no scientific contract or annotation rule.

### D-78 — Controlled M1 lowercase experiment
- Date / owner: 2026-11-11 / Huy requested a Train-only A/B study after a case-sensitivity report.
- Artifact evidence: `models/baseline_m1_week6/card.json` records M1, C=2, seed 42, 14,284 Train rows and no calibration. Verify its manifest before execution. The registered recipe in ML_SPEC §4.1 remains case-preserving.
- Authorized deviation: add an explicit experimental option that sets both M1 TF-IDF branches to `lowercase=True`. Default calls, M2–M5, ReviewInsight, the delivered bundle and historical registries retain their behavior. The legacy M1 exporter must reject this experimental representation because its loader fixes `lowercase=False`.
- Protocol: refit fresh vocabulary, IDF and Logistic Regression inside each frozen Train fold for A and B. Fix C=2 and seed 42. Use all four registered manifests, without HPO or Dev/Test label access. Hash verification of held-out bytes is permitted and is not model evaluation. Record this study in a separate artifact directory and aggregate report.
- Perturbations: compare raw original/lower/upper text through the same pinned normalization, tone table and RDRSegmenter. Train only on original fitting rows. Score each validation row and its case variants with that fold's model. Verify original live segmentation against the pinned cache. Distinguish classification on original reviews from perturbation stability, and report uncalibrated probability differences.
- Privacy: keep row-level predictions in ignored private NumPy artifacts. Public examples use only authored sentences. Do not display corpus examples while Eval/Anchor annotation is incomplete. Report aggregate disagreement counts instead. No production replacement, export, deployment, registry rewrite or gate completion is authorized by this study.
- Follow-up analysis, 2026-11-11: before calculating uncertainty, fix paired product-group resampling at 2,000 replicates and seed 2026 for all four saved OOF comparisons. Report B-minus-A percentile 95% intervals for macro-F1 and SPAM-1 F1. Reuse existing predictions, verify their hashes and refit no model. These are exploratory intervals conditional on fitted OOF models, without adjustment for multiple comparisons or a confirmatory superiority claim. They do not replace a held-out evaluation or change the baseline.
- Follow-up result: all eight intervals have 2,000 valid draws over 1,637 product groups. Macro-F1 intervals for B-minus-A: cv5_row [0.001730, 0.018419], gcv5_product [-0.007037, 0.009294], cv3_row [-0.001199, 0.013071], gcv3_product [-0.001022, 0.015865]. Both group-CV intervals and every SPAM-1 interval contain zero. Retain A and the original study snapshot. Do not interpret the result as equivalence, non-inferiority, confirmed superiority or a held-out result. The separate bootstrap JSON keeps source fingerprints; a new preprocessing study remains optional and requires its own scope.
- Results: completed 32 fold fits plus two full-Train fits for authored probes only. Pooled macro-F1 A/B: cv5_row 0.673294/0.682855, gcv5_product 0.675584/0.676697, cv3_row 0.667460/0.673479, gcv3_product 0.672775/0.679981. A reproduces historical five-fold scores and the delivered bundle's probe probabilities exactly. Original live segmentation matches all 14,284 cached Train rows. Lower/upper OOF flips on cv5_row fall from 12,027 to 5. B still changes features on some rows, and gcv5_product SPAM-1 F1 falls from 0.532051 to 0.514469. Retain A and investigate uncertainty before a baseline change. No calibration, held-out evaluation, deployment or historical rewrite occurred. The [report](../docs/reports/M1_CASE_STUDY_VI.md) links aggregate results and records verification limits.

### D-79 — M1 lowercase before segmentation and a shareable case report
- Date / owner: 2026-11-11 / Huy authorized the recommended next experiment and requested a report to share with his colleague.
- Evidence from the supplied images: the first input reads `tôi bị ngu`, the second reads `TÔI RẤT NGU`. They change a word as well as case. Both outputs show NO-SPAM, with different decision states. Their bundle ID matches the local handoff's manifest prefix. Do not treat these two images alone as a case-only experiment or claim access to the linked Drive file, which the web tool could not open.
- Experimental deviation, fixed before execution: variant C lowercases the step-3 light text only on the M1 word path, before tone normalization and RDRSegmenter. Both TF-IDF branches use lowercase=True as in B. Keep the char input, original display text, project_light_v2, shared segmenter configuration, data, class labels, C=2, seed 42 and all four frozen manifests unchanged. Do not call this variant M1c, which is the existing context control.
- Controls: refit A and B alongside C to add a mixed-case stress view. Verify their original/lower/upper OOF probabilities against the D-78 snapshot before accepting the comparison. Mixed case uppercases even-indexed whitespace words and lowercases odd-indexed words, preserving whitespace and word order. Use original fitting rows only, with fresh vocabulary/IDF/LR per model and fold.
- Evaluation: retain original-review metrics, per-class reports and confusion matrices. Report original/lower, original/upper, original/mixed and lower/upper stability, including changed-input denominators. The seven authored probes include both screenshot phrases and receive no gold labels. No corpus example display is permitted.
- Uncertainty: use paired product-group bootstrap, 2,000 draws, seed 2026, for C-minus-B macro-F1 and SPAM-1 F1 on all four OOF regimes. These are exploratory conditional intervals, not a new confirmatory test, model-selection threshold or Test result.
- Output: a separate immutable study, private OOF arrays, public aggregate JSON and a Vietnamese report suitable for sharing. Explain the colleague's hypothesis, the limits of the screenshots and the distinction between spam and toxicity. No automatic export, bundle replacement, API/web change, deployment or external message is authorized. Preserve D-78 snapshots and historical registries.
- Replay boundary: accept a newly generated private D-78 control by matching its scientific recipe, frozen manifests, execution identity and original metrics against the immutable public reference. Verify its private hashes and reproduce A/B probabilities directly. Timing and Git metadata can differ. Do not edit the original validation hash to accept a replay.
- Results: two complete runs each used 48 fold fits and three full-Train authored-probe fits. Pooled Macro-F1 C: cv5_row 0.683035, gcv5_product 0.678018, cv3_row 0.675288, gcv3_product 0.680632. A/B matched D-78 OOF exactly. C had zero label flips and zero probability differences on all four case-view pairs in all four regimes; B still flipped 155 original/mixed inputs in cv5_row. All four exploratory C-minus-B macro-F1 intervals include zero. In gcv5_product, SPAM-1 F1 A/B/C is 0.532051/0.514469/0.519231. Keep the delivered A bundle; prioritize C as an experimental candidate, subject to an explicit case-policy and bundle-format decision. Both runs are preserved; all 12 OOF arrays reproduced exactly, with independent metrics and table verification in the separate validation file. No fitting recipe or historical artifact changed.
- Source audit: preserve the executed module source with the second run. A later Ruff C401 edit changes only `set(generator)` into an equivalent set comprehension in the control validator. Compare every other function's AST with that executed source; retain both hashes. Do not rewrite completed summary fingerprints or rerun model selection for a lint-only edit.

### D-80 — Architecture audit, scoped cleanup and next-session handoff
- Date / owner: 2026-11-11 / Huy requested a rigorous product and baseline review, an actionable prompt for a new Codex session, removal of obsolete files and consistent current documentation.
- Scope: inspect local code, consumers, tests, specifications and existing aggregate results. Preserve the dirty D-78/D-79 work. Report review coverage and limits. Do not claim an exhaustive semantic proof from a file inventory, static checks or passing tests.
- Finding: the legacy M1 exporter rejects lowercase features, but does not validate the full vectorizer recipe. A synthetic fitted pipeline with sublinear_tf=False exports successfully; the loader reconstructs sublinear_tf=True. The observed maximum probability difference is 0.00345191435668879. This is a future export compatibility defect, not evidence that the existing canonical bundle is corrupt. Record a regression and versioned export contract as the next implementation priority; do not change model behavior in this audit.
- Scientific direction: distinguish the selected classical comparator M2w from the temporary probabilistic M1 handoff. Propose a finite Train-only case-policy by class-weight experiment, with original-label quality, per-class trade-offs and case stability reported separately. This is a recommendation, not a completed experiment, model promotion or change to ML_SPEC selection rules.
- Cleanup boundary: delete only reviewed disposable files under tmp. Keep the PDF renderer and delivered PDF. The four other D-77 cleanup paths are already absent; do not attribute their removal or the historical 95,224,572 bytes to this audit. Keep data, segmentation resources/cache, environments used by ML/annotation, dist, private experimental artifacts, frozen registries and historical Markdown.
- Documentation: add an evidence report and a self-contained prompt. Replace obsolete whole-tmp cleanup instructions with the current scoped record, preserving the dated D-77 failure. Update current status and navigation. Correct the stale validator docstring; no validation behavior changes.
- Cleanup result: the first batch command was rejected with `blocked by policy`. A safer sequence with explicit literal targets, no blanket tmp removal and no Force succeeded. Removed 2,254 files totaling 53,780,250 bytes. All 68 protected hashes remained unchanged. Kept the PDF renderer. The audit JSON records the inventory and outcome; no manual cleanup request remains for these targets.
- Boundaries: no new corpus fit, Dev/Test selection, calibration, bundle replacement, production change, commit, push, external message or gate signoff. Future implementation must establish its own scientific identity and preserve completed study hashes.

### D-81 — Strict M1 export and finite case-by-weight study

- Date / owner: 2026-11-11 / Huy authorized C1–C4 in `docs/CODEX_NEXT_SESSION_PROMPT_VI.md`. This entry precedes production changes and new corpus fitting. English text is STE-INSPIRED.
- Audit: `reproducibility/reviews/baseline_2026_11_11.md` records the frozen findings and per-file coverage. The synthetic export mismatch reproduces exactly. Preserve the initial dirty work and all historical artifacts.
- Contract change: legacy export must reject every unsupported recipe before creating output. Preserve canonical A loading and probabilities. A separate experimental schema and raw adapter may support A/B/C with explicit metadata; neither changes shared preprocessing or the delivered bundle. No full-Train experimental bundle or automatic promotion is required.
- Registered study: `configs/experiments/m1_case_weight_v1.yaml`; A_none, A_balanced, C_none, C_balanced; C=2, seed 42, two native threads. A preserves case; C lowercases only the word input after light normalization and before tone/segmentation, and both vectorizers lowercase. Balanced weights use only fitting labels. Keep all other parameters fixed. Four frozen manifests give at most 64 fold fits, each with fresh vocabulary, IDF and LR. Fit original reviews only; predict stress views only outside their fitting partition. No new C, threshold, seed, neural fit or augmentation.
- Controls: A_none and C_none must match verified D-79 OOF with absolute probability tolerance 1e-10 and zero relative tolerance. Compare original metrics with absolute tolerance 1e-12; A_balanced also matches historical M1w C=2 where available. These tight numerical tolerances permit floating-point roundoff in the same pinned runtime, not a changed prediction recipe. Stop on mismatch; investigate before conclusions. Keep M2w as a historical comparator without refitting.
- Analysis fixed before results: pooled and fold metrics, fixed four-class P/R/F1/support and confusion matrices; NO-to-spam and missed SPAM-1/2; uncalibrated NLL/Brier/ECE and reliability. Original/lower/upper/mixed use D-79 definitions. Report both all-row and changed-raw denominators, flips, mean/p95/max probability differences, and per-branch feature differences. Original A segmented whitespace units define length slices <=5, 6–20, 21–50, >50; uppercase/cased-letter ratio bins 0, (0,.5], >.5; Unicode punctuation/symbol and Extended_Pictographic flags; per-branch analyzer-occurrence OOV bins 0, (0,.25], >.25 against each fitting vocabulary. Flag fewer than 50 rows or any class support below 20; no subgroup superiority claim from small cells.
- Uncertainty: paired product-group percentile bootstrap, 2,000 draws, seed 2026, C_none−A_none, C_balanced−A_balanced and C_balanced−C_none; Macro-F1 and SPAM-1 F1. Exploratory, conditional on fitted OOF; no multiplicity correction, equivalence or noninferiority claim. Repeated adaptive use of Train limits inference.
- Authored probes use each arm's cv5 fold-0 model; keep the two old screenshot phrases in separate groups. No gold labels and no benchmark contribution. This avoids extra full-Train fits.
- Persistence: ignored private per-fold arrays, checksums, source/config/dependency identity and resumable completed folds. No stale-result reuse after identity or hash drift. Public aggregate report and CMD commands only. Do not change frozen source hashes, registry, folds, data, cache, annotations, label semantics, thresholds, gates or task ownership. Out-of-scope findings go to their owners. No commit, push, external message or deployment.
- Documentation safety: onboarding now copies and verifies frozen private manifests instead of calling historical facts scripts against their canonical paths. F3 remains a pending code fix; this documentation change does not regenerate facts or authorize held-out label use.
- Results: completed 64 converged fold fits, no warnings and no full-Train fit. A_none/C_none reproduce D-79 probabilities exactly; A_balanced matches historical M1w C=2 on both five-fold manifests. C_balanced pooled Macro-F1 is 0.693895450 / 0.692647850 / 0.690849702 / 0.688627907 in cv5/gcv5/cv3/gcv3 order. Both C arms have zero measured case flips and probability deltas. Balanced weights reduce SPAM-1/2 misses but increase false spam alarms and worsen NLL/Brier; no production promotion. All 24 exploratory intervals have 2,000 valid draws. Preserve all historical evidence. The separate D-81 report and validation record contain the full tables, limitations and checks.
- Replay verification: disabled the model factory, resumed the completed study and confirmed zero extra fits. All 497 private files retained their bytes and modification times. Independently recomputed all 16 original OOF reports, checked per-fold arrays and verified all 74 source/config snapshots. No new hypothesis or recipe was added after results.

### D-82 — Facts safety, I0 rule score and experimental C integration preparation

- Date / owner: 2026-11-11 / Huy authorized the follow-up fixes and a separate C_none trial. Record before production edits and any additional fit. STE-INSPIRED.
- Fix F3 with reusable preflight checks: reject existing, duplicate or overlapping output paths before input access, verify every pinned input before parsing, and create files exclusively at write time. Preserve historical computation and frozen facts/manifests. Do not execute historical corpus-wide facts reconstruction in this task.
- Fix F2 to meet PROJECT_SPEC and SYSTEM_SPEC: expose score=1 for an I0 rule hit; retain polarity calculation, pair order and raw evidence offsets. Do not edit the lexicon, rerun Dev selection or rewrite historical metrics.
- Prepare one C_none full-Train fit for an isolated experimental bundle, using D-81's fixed C=2/seed42 and raw adapter. This is integration preparation, not an extra D-81 quality fit or production promotion. Check prepared/raw export parity with real segmentation and authored Unicode/HTML/case probes. Preserve A, D-81 source snapshots and results. API/web remains outside checkout and G1 pending.

### D-83 — Authorized GitHub and private integration handoff

- Date / owner: 2026-11-11 / Huy explicitly requested pushing the completed local work to GitHub and instructions for Minh. Commit/push the experiment branch; do not merge main or send messages on Huy's behalf.
- Include the reviewed D-78–D-82 code and aggregate evidence already present in the dirty tree. Preserve frozen artifacts and dated validation snapshots. GitHub branch checks identify the published state; earlier not-pushed/not-CI fields describe their original snapshots.
- Prepare a private ZIP containing only C_none bundle files and the three pinned segmentation resources. Add an authored-only reference and a no-training CLI check. Verify archive CRC, bundle fingerprints and actual inference after extraction. No corpus, annotation, OOF or row-level keys in this delivery.

### D-84 — Train context audit, N03 preparation and current documentation

- Date / owner: 2026-11-13 / Huy requests D07, N03 preparation, strict review,
  removal of redundant files and consistent specifications.
- Authorization and evidence: Huy asks to treat Minh's C_none integration as
  accepted. Record this as a user confirmation. No application URL or current
  GPU quota is available. G1 and actual backbone selection remain pending.
- D07: verify the twelve corpus fingerprints and frozen folds before loading
  Train. Use all 14,284 rows and the three pinned tokenizers. Report context
  eligibility, review truncation and L=254/K=4 coverage as aggregates. Memoized
  descriptions must retain row multiplicities. Fit no model and read no
  held-out labels. Save resource, source and runtime identities with the audit.
- N03: implement a separate finite screen on cv3_row, L0, seed 42, the three
  registered rates/backbones, the single edge expansion of ML_SPEC §7.1, and
  seeds 13/2026 for the selected recipe. Use pooled OOF scores. The seed SD uses
  sample SD (`ddof=1`), fixed before any screen result. Require a recorded G1
  acceptance and a current, sufficient GPU budget before corpus fitting.
  Reuse the epoch trainer and its inner split. Keep private logits and resume
  identities; reject conflicting artifacts. Do not run the screen in this
  preparation while its gate is pending.
- Verified packaging defect: new Kaggle packages must write their own manifest,
  not attempt to replace the immutable Week-6 report. Keep all old packages and
  scientific outputs. This changes packaging bookkeeping, not model behavior.
- N03 storage: the existing trainer retains weights and optimizer state for
  every epoch. Add an opt-in latest/best retention policy for N03, after each
  checkpoint transaction commits. Preserve the default for existing callers.
  After an N03 fold result and its logits pass integrity checks, remove only
  that fold's temporary checkpoints and retain their final hash in the record.
  N03 does not need these weights for Test; ML_SPEC §17.2's seed-42 group-CV
  models remain mandatory and are outside this cleanup.
- Specification corrections: M3 uses the fixed recipe in ML_SPEC §4.2, with no
  C search. Tone normalization and segmentation apply only to PhoBERT in §6.1.
  These clarifications follow DATA_SPEC §9.1 and existing consumers. Dataset
  fingerprint mismatches stop work; they do not authorize changing frozen facts.
  Correct the classical budget to the implemented 112 fold jobs (10 constant
  M0 jobs and 102 other fits). Define SD_L0 as sample SD, ddof=1, before N03.
  Remove the verbatim corpus-row illustration from DATA_SPEC §3 while retaining
  its preprocessing conclusion, as AGENTS prohibits public raw rows.
- D07 review found that membership in all_special_ids misclassified 42 PhoBERT
  reviews as unusable. Authored emoji probes and the installed pinned tokenizer
  show that unknown IDs occupy content positions (mask 0) in the existing adapter.
  Define usability by the tokenizer's special_tokens_mask, as existing pooling
  does; keep unknown-only inputs and report their count. This corrects the audit,
  not the trainer or corpus. Preserve both preliminary audits and their executed
  source privately, then rerun the corrected label-free audit to a new report.
- Documentation: PROJECT_STATUS controls current evidence and blockers. Specs
  keep contracts, not repeated dated progress logs. Remove obsolete operational
  instructions from current guides; preserve dated decisions, published files
  and experiment snapshots. Repair encoding damage without changing meaning.
- Cleanup: inspect references and resolved workspace paths before deletion.
  Remove only proven disposable copies or generated build/check files; preserve
  source data, annotations, bundles, resources, experiment evidence and frozen
  identities. Record actual deleted paths/counts and retained artifacts.
- Results, 2026-11-13: D07 covers all 14,284 Train rows. E(x)=100% for all three
  backbones; no M4_E is required by this measurement. Review truncation is
  5/14,284 for PhoBERT, 29/14,284 for ViSoBERT and 45/14,284 for BamiBERT; none
  triggers the >1% head+tail condition. Row-weighted mean description coverage
  is 0.994821500144857 / 0.9310519834713363 / 0.9874694788587716 in that order.
  All reviews have content positions; 42 PhoBERT reviews contain only unknown
  IDs, retained without relabeling or deletion. No model fitting or held-out
  label access occurred. The final aggregate report is
  `reproducibility/week7/context_audit.json`; B*, rate and SD_L0 remain pending.
- Delivery: N03 code, clean notebook and private local archives are prepared.
  No upload, N03 corpus fit, commit/push, deployment or gate acceptance is claimed.
  `reproducibility/week7/validation.json` records checks and preservation.
  Cleanup removed 94 verified files (34,340,177 bytes). Directory deletion was
  blocked by automatic approval review; empty directories remain. The retained
  D83 ZIP exactly reproduces the removed 12-file extraction copy.

### D-85 — Isolated laptop CUDA environment and authored-input feasibility

- Date / owner: 2026-11-13 / Huy authorizes preparing local GPU execution and
  checking feasibility after the laptop-versus-Kaggle discussion. Preserve the
  uncommitted D-84 work, the CPU environment and all scientific artifacts.
- Hardware preflight: Ryzen 7 6800H, RTX 3070 Laptop GPU with 8,192 MiB VRAM,
  compute capability 8.6 and NVIDIA driver 621.01. The CPU environment contains
  torch 2.15.0+cpu. The official cu132 index lists torch 2.15.0+cu132 for this
  Python/platform. Use a separate `.venv-gpu`; do not change the driver or CPU
  lock. Derive a private GPU install file from `requirements.lock`, replacing
  only its CPU index and torch build, and record the resulting file and install.
- This is an infrastructure check. Use authored or synthetic inputs only,
  exact pinned pretrained backbones, the existing heads and trainer. Do not
  read corpus data, fit N03, select B*, tune a rate, or use Dev/Test labels.
  G1 and subsequent scientific gates remain unchanged.
- Platform clarification: CUDA training may use Kaggle or a verified local
  NVIDIA GPU. Measure a fold-epoch on the intended execution hardware before
  committing to a corpus budget. Compare the resulting estimate with current
  Kaggle quota or explicitly recorded local availability. Include evaluation,
  checkpoint overhead and contingency. Keep all fit counts, seeds, selection
  rules and cut order. The existing readiness account field identifies the
  GPU provider account or the local owner/machine; do not invent available
  hours. A short synthetic probe cannot satisfy the full budget requirement.
- Measurement plan, fixed before timing: seed 42, L0 and learning rate 2e-5;
  M4 for all three backbones, then M5 and I2 feasibility on each. Use sequence
  lengths 128 and 256, effective batch 16, physical batch 4 with accumulation
  4. These are capacity probes, not a change to N03's physical batch 16.
  Run two warmup updates and five measured updates per condition, using
  identical synthetic inputs within a condition. Time synchronized updates
  with perf_counter_ns. Record every sample and peak CUDA allocated/reserved
  bytes, GPU load/temperature, versions, parameter counts and source hashes.
  Exclude downloads/model loading from update timing. Stop a failed condition
  and report it; do not silently shorten sequences or discard slow samples.
  Also check N03's unchanged physical batch 16 at length 256 for each M4
  backbone, with the same two warmups and five samples. Do not infer that the
  two batch layouts produce identical training trajectories.
- Check the existing trainer's checkpoint/resume path on authored M4 inputs
  with a real pinned backbone. Compare uninterrupted and interrupted runs
  with the same schedule and seed; record observed equality or differences.
  Keep checkpoints private and separate from corpus outputs.
- Public evidence contains aggregate measurements only. Keep the harness,
  generated requirements and installation logs under `artifacts/local_gpu_d85/`.
  No commit, push, upload, deployment or gate acceptance is part of this work.
- Diagnostic addendum after initial probe evidence: BamiBERT/M4/256 and
  PhoBERT/M5/256 have finite loss but an AMP-skipped optimizer update, with
  GradScaler changing 65,536 to 32,768. The original five-update criterion is
  not met. Preserve those results. Hypothesis: the default scaler needs more
  observed steps to settle for this synthetic input. For this signature only,
  run a separate diagnostic with ten warmup attempts and five measured updates,
  keeping the seed, input, model, initial scaler and optimizer unchanged.
  Compare the shared initial loss/update/scale sequence with the original and
  report all skipped steps. Do not replace the initial measurements, change
  the production trainer, or interpret a passing diagnostic as a corpus result.
- Results: installed torch 2.15.0+cu132 in the isolated environment; CUDA math
  and pip dependency checks passed. Of 21 initial conditions, 18 met the five
  measured-update criterion, including all three M4 batch-16/256-token cases.
  Their measured median update times are 0.1567871 / 0.1476721 / 0.1491301 s
  for PhoBERT / ViSoBERT / BamiBERT. Peak allocated memory is about
  3.27 / 2.85 / 2.90 GiB. These are synthetic updates, not fold-epoch timings.
- The three separate AMP diagnostics reproduce their common initial sequence
  exactly. Each then records five complete updates after ten warmup attempts.
  BamiBERT/M4/256 and BamiBERT/M5/128 skip one warmup update and settle at scale
  32,768 in the measured window. PhoBERT/M5/256 skips two and uses scale 16,384.
  No production change was required. Retain the initial non-passing records.
- Resume: an uninterrupted three-epoch M4/PhoBERT fit and a run interrupted
  after epoch one have exactly equal loss/update histories and logits (maximum
  absolute difference 0). Epoch-one, epoch-three and best-weight hashes match.
  This uses 32 fitting, 8 stopping and 8 scoring synthetic inputs only.
- Evidence: `reproducibility/week7/local_gpu.json` and
  `reproducibility/week7/local_gpu_validation.json`. Full local corpus timing,
  available training hours, G1 and N03 remain pending. D-84 evidence stays
  unchanged, and no commit/push or external upload occurred.

### D-86 — Registered N02 timing on the local CUDA machine

- Date / owner: 2026-11-13 / Huy asks to continue after D-85. Preserve the dirty
  checkout, both Python environments, prior bundles and D-84/D-85 evidence.
- Rechecked origin and recent pull requests. Main remains at 8cdd426 and the
  experiment branch at 7084b19. No application slice or public URL is present
  in the checked remote work. Keep G1 acceptance and N03 selection pending.
- Gate interpretation: PROJECT_SPEC §10 includes first backbone timings in
  G1 evidence and prohibits neural HPO before G1. The fixed N02 timing run is
  a G1 preparation task, not HPO. D-85's current guide placed local corpus
  timing after G1 too broadly. Correct that instruction; do not change the
  controlling gate or infer G1 from the user's integration confirmation.
- Execute the existing finite N02 plan in a new private directory on the
  verified RTX 3070 Laptop: M4 with the three pinned backbones, M5/PhoBERT and
  I2/PhoBERT, one measured epoch each. Keep seed 42, L0, rate 2e-5, batch 16,
  accumulation 1, the full max-10-epoch schedule and the registered partitions.
  M5/I2 use temporary timing backbones, not selected B*. Do not compare model
  quality, run a grid, calibrate, or read ViSpamReviews Dev/Test or UIT Test labels.
  I2 uses official UIT Train/Dev as the existing N02 protocol permits.
- Verify all twelve source hashes, four manifests and the D05 cache before
  corpus parsing/fitting. Use cached pinned resources and the separate CUDA
  environment. Do not change data, labels, public recipes or the trainer.
- Measurements: keep the existing trainer's synchronized epoch timers, which
  include training and stopping evaluation. Record model/setup/checkpoint,
  tokenization/cache preparation and total elapsed time separately. Observe
  peak CUDA allocated/reserved bytes and hardware telemetry for each job.
  Use four CPU threads and two interop threads, recorded in the local wrapper.
  A single N02 epoch is one sample per job; no variance or sustained-throughput
  claim follows from it. Preserve partial artifacts on any failure; stop rather
  than silently change batch, precision, schedule or input.
- Budget calculation fixed before results: show N03 with 33 and 42 fits at
  5 and 10 epochs; for each grid/edge fit use its measured backbone timing,
  and for the six additional-seed fits use the slowest measured M4 timing
  until B* is selected. Include observed preparation and checkpoint costs
  conservatively, then show a separate 25% planning reserve. This reserve is
  a policy assumption, not a confidence interval. Do not invent local available
  hours or mark the readiness budget accepted.
- The current readiness file may receive the measured estimate, local machine
  identity and estimate timestamp. Keep available_hours unknown and G1 false.
  Historical validation snapshots continue to describe their earlier bytes.
- Budget arithmetic: for backbone b and E epochs, use
  cost_b(E) = preparation_b + E * (epoch_b + setup_and_checkpoint_b).
  Repeating the full mixed setup/checkpoint overhead each epoch is deliberately
  conservative because the existing timer does not separate those costs.
  The 33-fit case is 9 * sum_b(cost_b) + 6 * max_b(cost_b); the 42-fit case uses
  12 instead of 9. Add the observed common runner overhead once, then apply the
  25% reserve. Actual N03 may reuse tokenization and load the model once per fit;
  these estimates neither assume that saving nor establish a guaranteed ceiling.
- Record aggregate results and updated current instructions. Keep original
  Kaggle timings and synthetic D-85 probes as dated evidence. No commit/push,
  deployment, external message or N03 corpus fit is authorized by this timing task.

- Results: all five fixed jobs completed in 1,344.5555 seconds, including
  preparation and checkpoint work. Train plus stop epoch seconds were
  56.4317 / 61.8625 / 57.5598 for M4/PhoBERT, ViSoBERT and BamiBERT;
  56.5071 for M5/PhoBERT and 48.1169 for I2/PhoBERT. The temporary M5 cache
  encoded 3,402 windows from 1,637 descriptions in 767.9259 seconds.
  Each job made optimizer updates; AMP skipped 5/1/4/5/0 attempts respectively.
  No OOM or execution exception occurred. One epoch does not estimate variance.
- N03 planning hours with 25% reserve: 33 fits at 5/10 epochs need 4.3288/8.1520
  hours; 42 fits need 5.4858/10.3294 hours. Five epochs is an early-stopping
  scenario, not a reduced maximum. The full Target budget remains unvalidated
  on local hardware. Available local hours remain unknown; G1 is false and
  N03 fits are zero. Neither B* nor the I2 backbone was selected.
- Evidence: [local timings and arithmetic](week7/local_timing.json),
  [verification and preservation](week7/local_timing_validation.json), and
  [operating guide](../docs/LOCAL_GPU_VI.md). Current N02 instructions now use
  measured hardware and Kaggle quota or local availability under ML_SPEC §7.5.
  All four controlling specifications, source, tests and training configs are
  unchanged in D-86. Existing dirty work and dated evidence are preserved.

### D-88 — Define the M1-only boundary for the B04 API slice
- Date / owner: 2026-11-10 / Minh (SV2), requested the complete B04 implementation with the Train-fitted M1 handoff.
- Contract gap: SYSTEM_SPEC section 3.1 defines review usability and diagnostics for a Transformer backbone. B04 uses M1, which has no backbone tokenizer, no 256-token limit and no description windows. Do not invent backbone-token or window values for this temporary API.
- Runtime rule: a review is usable when `project_light_v2` leaves at least one code point. Emoji-only, number-only and symbol-only reviews remain valid. Whitespace-only text, including whitespace produced by one HTML-entity decode, is `EMPTY_REVIEW`. The 3,000-code-point limit applies to the step-3 review text. The API does not apply Transformer truncation to M1.
- Response rule: keep the diagnostics object from SYSTEM_SPEC section 3.1, but return null for the unavailable M1 token/window values and false for `review_truncated`. Return `M1_UNCALIBRATED_SMOKE` for every prediction. If context is supplied, also return `CONTEXT_NOT_USED_M1`. Do not return M4/M5 warnings that imply model selection occurred.
- Bundle rule: the B04 process selects one startup directory. It verifies the complete M1 manifest before it reads the verified card or loads arrays. `bundle_id` is the first 12 hexadecimal characters of the SHA-256 of the manifest bytes. The card must identify M1, the fixed labels, `project_light_v2`, no calibration and no Test evaluation. This handoff is not a G5 release bundle.
- Operational rule: load the M1 arrays and the pinned D05 Segmenter once in the application lifespan. Warm them with a team-written sentence before readiness. A load or warm-up failure keeps readiness false and never selects another artifact. The direct peer address keys the instance-local rate limit; B04 does not trust client-supplied forwarding headers.
- Scope: this decision resolves only the M1 smoke exception that IMPLEMENTATION_PLAN B04 already authorizes. It changes no training data, model weights, probability, calibration, label, scientific gate or final runtime contract.
- Alternatives rejected: require a Unicode letter, apply a Transformer token limit, fabricate token diagnostics, treat description or category as M1 input, trust arbitrary `X-Forwarded-For`, normalize invalid probabilities, or use a fallback model.

### D-89 — Close B04 cancellation and local-server logging gaps
- Date / owner: 2026-11-10 / Minh (SV2), requested fixes for the repeated Goal-3 review findings.
- Findings: cancelling analyze released capacity while its shielded worker still ran. A late worker exception was not retrieved. The documented uvicorn defaults enabled access logs and trusted localhost forwarding headers, while the safe application logger stayed at WARNING. Deep JSON nesting escaped as a server error.
- Runtime repair: retain inference capacity after cancellation until the worker finishes. Keep strong references to background workers and retrieve their exceptions without exposing their messages. Track warm-up in the same registry. During shutdown, stop readiness and allow existing workers to finish before resource cleanup. Python cannot terminate a native Java thread safely; a permanently stuck worker requires process termination by the operator or host. Graceful shutdown can therefore wait for that worker.
- Local-server repair: use a versioned YAML logging configuration to emit only the registered application metadata and suppress uvicorn access logs. Disable proxy-header handling for the B04 direct-peer command. Log registered route paths or a fixed unmatched-route marker instead of arbitrary URL paths. B11 must supply its own explicit trusted-proxy configuration.
- Input repair: reject excessive JSON nesting as MALFORMED_JSON. These repairs change no model arrays, preprocessing, probability, calibration, scientific gate or task ownership.

### D-90 — Select the D-82 C-none bundle for the local B04 API
- Date / owner: 2026-11-14 / Minh explicitly requested adding Huy's new model and using it as the primary API model.
- Scope: select the existing C_none artifact for local B04 inference. Preserve the original M1 bundle and its benchmark results. This is not a new fit, calibration, Test event, classical benchmark selection or release approval.
- Artifact: `models/m1_c_none_d82`, with manifest SHA-256 `e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`. Verify the complete manifest, arrays and pinned resources before readiness. Reject any other experimental manifest. Preserve all source bundle bytes.
- Runtime deviation: normalize raw text once with project_light_v2. Lowercase the word view before tone normalization and segmentation. Both TF-IDF branches lowercase. The char view remains the light text. Keep original request/display text unchanged. The legacy M1 path preserves case.
- Selection: a versioned local serving config selects C_none by default. An explicit factory argument or VIETTRUST_BUNDLE overrides that path. An invalid selected bundle fails readiness without fallback.
- API identity: return the verified card's model_id and stage. Expose case_policy and tfidf_lowercase on the model endpoint. Keep the four labels, decision rules, limits and uncalibrated warnings. Do not present M1_experimental as the canonical M1 benchmark or a production release.
- Evidence boundary: Huy's D-81 report shows improved case stability and a small pooled macro-F1 increase, with a SPAM-1 group-CV trade-off. M2w remains the historical selected classical comparator. Local API parity and regression results belong in the B04 record.
- Original branch conflict: research D-78/D-79 and API D-78/D-79 had different meanings. Integration D-91 assigns API D-88/D-89 and this selection D-90; research identifiers and dated JSON snapshots retain their original meanings.

### D-91 — Resolve main integration on the review API branch
- Date / owner: 2026-11-14 / Minh reported the pushed feature branch conflicts with main and requested help resolving them.
- Integration: main `99e2fed` into feature `9702c8a`, without changing main or pushing the result. Preserve research results, frozen artifacts, strict export validation and both API bundle paths.
- Identifier aliases: API D-78 becomes D-88; API D-79 becomes D-89; API D-84 becomes D-90. Research D-78/D-79/D-84 on main keep their meanings. Dated JSON snapshots retain their old IDs and must be interpreted using this branch-specific mapping.
- Loader: keep main's complete exporter validation and `_load_m1_arrays` interface for experimental consumers. Retain duplicate-key rejection, the legacy card checks and the pinned C_none path from the API branch. Shared arrays use the stricter vocabulary, finite-value and IDF checks.
- Documentation: keep the simplified current-state navigation and the new Data report, GPU and research evidence from main. Retain API startup instructions and current local completion evidence. Add the feature API to current status. Local checks do not establish CI, deployment or scientific gates.
- Verification: full pytest initially exposed four experimental-loader error-contract regressions. After restoring the explicit legacy-schema rejection, 55 focused tests and the final full suite passed (536 tests, one Starlette warning, 144.63 seconds). Ruff and mypy passed for 83 source files; documentation checks passed 915/915. Both private bundles kept their hashes and passed actual-Java/API smoke with zero probability difference. The existing Windows PyJNIus diagnostic still appeared during the otherwise passing suite. No unresolved Git paths remain; merge commit and push are left to Minh.

### D-94 — Organize report deliverables and verify the supplied calibration export
- Date / owner: 2026-11-14 / Huy requested corrections from Minh's screenshots, review of the SV2 JSON, document synchronization and removal of obsolete files.
- Organization: keep the Data report PDF and source ZIP beside its LaTeX source in `docs/reports/data_report/`. Keep the assignment in `docs/course/`. Use `tmp/` for disposable report build files. Preserve dated verification records and frozen aggregates.
- Annotation: retain the supplied export unchanged in private `data/annotations/imports/`. It contains 50 calibration tasks, not A04 dev work. The original SV2 task bundle is absent locally. Reconstruct a validation bundle from the frozen seed-2026 sample and current pinned configuration. This bundle verifies task identity, source text and spans; it does not prove the original UI configuration. Use the documented code-point offset convention and require the normalized output hash to match the existing agreement record before treating the export as the same annotation pass. Do not change labels or overwrite earlier agreement evidence.
- Additional user input: Huy supplied four dev files from Minh. Validate all 84 aspect records, 168 shuffled relevance records and 10 product types against the frozen samples. Require the aspect UI export to match its supplied JSONL. Calculate agreement before adjudication with existing agreement functions and cross-check kappa independently. Preserve original bytes and both annotators' labels. Human adjudication remains pending; the assistant does not choose labels. Evidence: `agreement/dev_20261114.json`.
- Scope: revise reader-facing explanations and conclusion without changing scientific rules, numerical aggregates, model selection or gate status. Current Git status must distinguish observed local merge ancestry from unverified remote CI or deployment.
- Alternatives rejected: treating calibration as dev annotation, guessing revised labels, deleting historical evidence, or retaining competing report copies in `output/`.

### D-95 — Record the team's dev adjudication using Huy's labels
- Date / owner: 2026-11-14 / Huy reports that he and Minh have agreed to use Huy's version, then requests continuation.
- Decision: adopt the existing SV1 labels, evidence spans and product types for the complete dev set. Create separate `dev.adjudicated.jsonl`, `match_dev.adjudicated.jsonl` and `products_dev.adjudicated.jsonl` in private `data/annotations/`. Change only the `annotator` field to `adjudicated`; preserve identities, ordering, labels, spans, notes and guideline version.
- Verification: require the SV1/SV2 hashes to match the pre-adjudication receipt. Validate all 84 aspect records, 168 match records and 10 product types against the frozen dev samples and raw offsets before writing. Preserve both independent passes and their original agreement results.
- Completion: after successful checks, record A04 as complete on Huy's confirmation of the joint decision and the validated artifacts. Set only `configs/annotation.yaml:completed.eval_dev` to true. Eval test and Live/Anchor remain incomplete. Keep the Data report's fixed display population and statistics unchanged.
- Provenance: this is a human-reported joint decision implemented by copying approved labels, not assistant-generated annotation or a new independent agreement measurement. No item-by-item discussion transcript was supplied. Evidence is `agreement/dev_adjudication_20261114.json`.
- Scope: update current documentation and the report. No model experiment, Test annotation, scientific gate, submission, commit or push is authorized by this recording step.

### D-96 — Publish the report and adjudication with the latest application changes
- Date / owner: 2026-11-14 / Huy explicitly requests a GitHub push.
- Workflow: publish on `docs/data-report-dev-adjudication` and open a PR under CONTRIBUTING. Integrate main `23f85b0` (PR #95) before publication. Preserve the web, container and Azure changes and their evidence. No merge into main is requested in this step.
- Identifier mapping: main already uses D-92 for the web/container and D-93 for Azure. Assign D-94 to report organization and D-95 to dev adjudication. Earlier report/adjudication JSON snapshots retain their original D-92/D-93 identifiers; within those dated snapshots they map to D-94/D-95. Azure records retain their main identifiers.
- Byte integrity: preserve report and annotation receipt bytes in Git. Normalize the current annotation config to LF as required by `.gitattributes`; record the checkout-to-published hash mapping. Use committed-source hashes for the current provenance ledger. Do not alter private annotations, frozen Train statistics or pre-adjudication agreement.
- Verification: repeat local Python, web and documentation checks after integration. Rebuild the source package and compare all rendered pages to the verified PDF. Record publication evidence separately from historical local snapshots. CI and merge remain distinct from local verification and group gates.

### Pending entries (fill in when they happen)

- D-31: number of gold weakness claims on VietTrust-Eval dev (after dev adjudication).
- License fallback for ViSoBERT (DATA_SPEC §11): record it at G2 if `B*` is ViSoBERT and there is no confirmation for public serving.
- ROADMAP N03 and N13: the selected ReviewGuard backbone `B*` and the I2 backbone, with their learning rates and screen tables.
- ROADMAP N10: M5 promotion decision with the numbers of ML_SPEC §7.4.
- ROADMAP N15: runtime ReviewInsight model choice (ML_SPEC §16.6).
- ROADMAP N19: MatchGate runtime mode (`active` or `display_only`) with the dev numbers of ML_SPEC §17.7.
### D-92 — Serve the B05 review pages and prepare the B11 trial container

- Date / owner: 2026-11-14 / Minh (SV2), requested Goal 4 implementation.
- Scope: reuse the verified B04 C_none service without training, recipe changes or calibration. Serve local HTML/CSS/ES modules from `web/` on the API origin. Redirect `/` to `/review.html` for this trial; the product dashboard remains future work. Do not expose other repository directories.
- UI boundary: use the API decision state without recalculation. Mark M1 as uncalibrated, review-only and not Test-evaluated. Optional context is accepted but not used. Explanations, batch, import, ReviewInsight and MatchGate remain outside this slice.
- Container boundary: stage only the configured bundle and hash-verified D05 resources in a private, ignored build context. Preserve source bytes and manifests. Run one non-root worker with access logs and forwarded-header trust disabled. Instance-local direct-peer rate limits can combine clients behind the Cloud Run proxy; do not trust arbitrary forwarded headers to separate them. Cloud-specific client identity requires separate verified proxy evidence before enabling it.
- Alternatives: a separate frontend host, a model substitute, editing model manifests, or trusting every proxy. These alternatives are not used.
- Evidence limits: browser, container and cloud checks must be recorded as pending if their runtimes or deployment configuration are unavailable. This trial does not pass G1 or G5. English text: STE-INSPIRED.
- Follow-up: Minh accepted the local UI manually and authorized B11 continuation. Installed Docker Desktop 4.99.0 and Google Cloud CLI 593.0.0. Linux startup initially failed because PyJNIus could not find the JRE; setting JAVA_HOME to the installed JRE 17 fixed warm-up without changing scientific artifacts. Pinned three transitive dependencies from the original lock. Container checks passed; cloud login is deferred by Minh. The release record keeps measured local startup distinct from Cloud Run cold start.

## D-93 — Select Azure for the project demo

- Date: 2026-11-14. Owner: Minh (SV2).
- Authorization: Minh reported successful Azure for Students registration with USD 100 credit and selected Azure instead of Google Cloud for the demo.
- SYSTEM_SPEC §9.2 already permits Azure Container Apps or App Service. Select Container Apps for B11 and the later demo deployment. This supersedes the Cloud Run deployment steps in the current plan. D-09 and the dated D-92 evidence remain historical records.
- Preserve the Docker image, model bundle, preprocessing, API semantics and scientific gates. B11 still requires a public URL, readiness 200, real-model web smoke, an image digest and a measured cloud startup. This decision does not complete B11 or G5.
- Prepare a Consumption deployment with 2 vCPU, 4 GiB, zero minimum replicas and two maximum replicas. Verify subscription quotas and region availability before resource creation. Store the image in a private registry. Keep the student spending limit enabled and do not upgrade to a paid subscription.
- Platform differences: Azure HTTP ingress has a documented 240-second timeout. The HTTP scaling threshold is not a hard concurrency limit. Keep the application queue and deadlines unchanged. Verify these limits before deployment; do not claim equivalence to Cloud Run's 180-second timeout and concurrency setting.
- Account registration and credit are user-reported. Subscription identity, remaining credit, expiration, region, registry, IAM, budget alerts and public deployment remain pending. No Azure resource was created in this preparation step.
- Sources: [Azure ingress](https://learn.microsoft.com/azure/container-apps/ingress), [scaling](https://learn.microsoft.com/azure/container-apps/scale-app), [student spending limit](https://learn.microsoft.com/azure/cost-management-billing/manage/spending-limit).
- Deployment follow-up: Minh selected USD 10/month alerts. CLI 2.92.0 verified the student subscription as Enabled with spendingLimit On. The allowed-region policy and quota checks selected Malaysia West (one available environment). Use a Basic private registry and a pull-only managed identity. Configure the trial environment without a persistent log sink (`destination=none`) to avoid a Log Analytics workspace. Live console logs and platform metrics remain available. This trial logging choice adds no request text to application logs and does not claim a G5 monitoring setup.
- REST correction: the environment API rejected the literal string `none` for the log destination. Use JSON null for the no-sink choice. The CLI documentation's `none` option is not the REST string value. Record this failed request in deployment evidence.
- Deployment evidence: the private registry digest matches the tested local image. Public web/API and authored real-model smoke passed. Azure reported zero replicas before a readiness request, which returned 200 in 4.462811 seconds; a new replica was then observed. This is one external scale-from-zero measurement, not process-only startup or p95. Budget notifications and spendingLimit On were independently verified. Express generated the revision name after rejecting a custom suffix; health probes, resource limits and scaling settings were preserved. No scientific gate or G5 release is closed.

### D-97 — Refine the Data report layout

- Date / owner: 2026-11-14 / Huy, explicit request to correct the report layout and publish to main.
- Scope: remove the decorative section rule through a local override; separate rows in prose tables; use single spacing in long prose tables and 1.1 spacing in short prose tables; reserve room for the first quality-table rows; allow figures to move near their discussion. Preserve body typography, scientific meaning, all figure data, labels and data. Shorten the display-method and interpretation paragraphs without changing their population, counts or privacy controls; separate figure titles from method notes.
- The pinned instructor style and logo remain byte-identical. These report-local presentation choices supersede the fixed-figure-placement description in the report README. No project specification, runtime behavior or scientific gate changes.
- Verification: rebuild the PDF and source ZIP, inspect every rendered page, check content and source integrity, and run repository checks. Local validation and GitHub CI are recorded separately.

### D-98 — Clarify joint annotation review in the Data report

- Date / owner: 2026-11-15 / Huy, requested editorial review of the Data report and Minh's feedback.
- Human clarification: Huy confirmed that both annotators reviewed the content together, discussed differences, and agreed on the final labels. This supplements D-95's recorded adoption of SV1. It does not report a new annotation pass or a change to the final files.
- Report treatment: describe joint semantic review and the final set's SV1 provenance together. Interpret agreement before adjudication, including evidence-span differences and the MATCH/NONE pattern. Consensus is the team's reference, not independent proof of error-free labels. No item-level discussion transcript or causal explanation for individual disagreements was supplied.
- Editorial scope: keep export reconciliation details in reproduction records, distinguish the planned context-aware system from the current baseline, and clarify occurrence ranking versus review coverage in the term figure.
- Preserve all private labels, aggregate measurements, annotation completion flags, scientific contracts and gates. There is no runtime or protocol deviation. Keep earlier dated receipts unchanged.
- Verification: rebuild and inspect the PDF and standalone source ZIP, review tracked Markdown for consistency, and run the repository checks. This request authorizes local edits, not commit, push, publication or course submission.
- Publication follow-up, 2026-11-15: Huy explicitly authorized pushing this revision to GitHub and merging it into main through a PR. Existing local verification remains the pre-publication snapshot; GitHub records CI and merge.

### D-99 — Correct kappa reporting language and summarize annotation agreement

- Date / owner: 2026-11-15 / Huy, requested careful evaluation of follow-up Data report feedback.
- Verified distinction: `_binary_agreement` reports a binary kappa only when each annotator has both positive and negative observations. A null output under that rule does not by itself mean that Cohen's formula is undefined.
- Evidence: exact rational calculation from all 30 aggregate pair tables per subset, checked against installed scikit-learn and existing code on synthetic reconstructions of the counts. Calibration: nine excluded pairs comprise six mathematically undefined and three defined zeros. Dev: nine excluded pairs comprise five undefined and four defined zeros. No private annotation rows or held-out corpus labels are needed for this calculation.
- Report change: correct the calibration and dev wording, replace the introductory clarification history with the annotation method, and add a compact table of agreement before adjudication. Keep prose to explain denominators, evidence selection and relevance.
- Preserve the existing calculation/reporting rule, source JSON outputs, private labels, figures, Train statistics and scientific gates. No behavior or protocol deviation occurs. Earlier receipts remain historical records.
- Verification: rebuild and inspect the PDF and standalone ZIP, verify aggregate and source integrity, review tracked Markdown and run repository checks. Local preparation, GitHub publication and course submission remain separate states.

### D-100 — Compact the final Data report presentation

- Date / owner: 2026-11-15 / Huy, requested two presentation refinements and publication to main through a PR.
- Scope: keep the calibration kappa reporting rule and omission count in the main text. Move the mathematical distinction and three label names into a footnote. Compact the n-gram discussion so its introduction and Figure 4 share a page. Remove the forced break before the conclusion so the interpretation continues into it instead of occupying an otherwise empty page. Shorten the conclusion while preserving its claims so it fits on page 26. Keep references on a separate page.
- Preserve body and figure typography, all numerical results, annotation labels, reporting conventions, privacy filters, source figures and scientific gates. No runtime or protocol deviation occurs.
- Verification: rebuild and inspect the report, check the standalone source ZIP, compare protected source hashes and table contents, review tracked Markdown, and run repository checks. Record local verification separately from GitHub CI and merge.

### D-101 — Record G1 acceptance and the N03 backbone screen result

- Date / owner: 2026-11-21 / Huy. Huy stated in the session that the team accepted G1 and that the laptop had 11 free hours. Minh's separate confirmation is not stored in the repository.
- G1 evidence: the public review page and `/readyz` returned 200 on 2026-11-21 with bundle `e5ca048cedfb`. The dated readiness file `reproducibility/week7/readiness_n03_20261121.json` records the acceptance, the URL and the GPU budget (11 h available, 10.33 h estimated by D-86). The 2026-11-13 `readiness.json` stays unchanged as a historical record.
- Execution: one local process on the RTX 3070 Laptop (`.venv-gpu`) ran the registered plan of `configs/neural_screen_v1.yaml` from 13:52 to 17:32 (+07:00) and stopped with exit code 0. It completed 39 fits: the 27-fit base grid, one edge rate (5e-6) for ViSoBERT and one for BamiBERT under ML_SPEC §7.1, and six fits for seeds 13 and 2026. PhoBERT-base had its best rate inside the grid, so it got no edge rate. The fit time was 3.60 h. Early stopping ended most fits after 4 or 5 epochs, so the time was less than the D-86 estimate.
- Result (pooled `cv3_row` OOF macro-F1, seed 42, L0): PhoBERT-base 0.7484 at 2e-5; BamiBERT 0.7341 at 5e-6; ViSoBERT 0.6987 at 1e-5. No challenger exceeds PhoBERT-base by more than 0.005, so **`B*` = PhoBERT-base, learning rate 2e-5** under ML_SPEC §7.3 step 2. Seeds 42, 13 and 2026 give 0.7484, 0.7264 and 0.7394. **`SD_L0` = 0.011028** (sample SD, `ddof=1`, D-84). Thus the N04 replacement margin is `max(0.005, SD_L0)` = 0.011028.
- These values are Train CV development estimates with selection bias. They are not Test claims. The screen used no ViSpamReviews Dev/Test labels and no UIT Test labels. The production seed stays 42; the result does not select a seed.
- Code identity: the run records commit `e0eaedc` with `code_dirty: true`. The only change in the working tree at launch was the untracked readiness file above. No tracked source file changed.
- Evidence: `reproducibility/metrics/backbone_screen.json` holds aggregate metrics only. Predictions, logits and fold outputs stay in the ignored directory `artifacts/week7/n03/` (summary SHA-256 `00029689c68b34ce2f4f8a659750908f7aef1fb5f32ae2b1487c93a4487f5b41`).
- Next permitted step: N04 (loss study on `B*`) and N05 (M4 on `gcv3_product`). G2a, B12 and A05 remain pending on Minh's B09 and on a team decision about the G2a date or scope cuts.

### D-102 — Register the N04 choice rule between L1 and L2

- Date / owner: 2026-11-21 / Huy. The team records this rule before the first N04 fit. No L1 or L2 result exists on this date.
- Gap: ML_SPEC §7.3 step 4 selects "the best eligible candidate". It does not define a tie or a near-tie between L1 and L2.
- Inputs: unrounded seed-42 pooled `cv3_row` OOF metrics of M4 on PhoBERT-base at 2e-5. Compare values with exact decimal arithmetic (`Decimal(str(value))`), as `choose_backbone` does. Let `m = max(0.005, SD_L0)` = 0.011028473256988577 (D-101).
- Rule:
  1. Eligibility: a candidate is eligible if its SPAM-1 F1 is at least L0's SPAM-1 F1 − 0.05 (0.4854330708661418) and its SPAM-2 F1 is at least L0's SPAM-2 F1 − 0.05 (0.5902978129362494).
  2. Qualification: an eligible candidate qualifies if its macro-F1 minus L0's macro-F1 is more than `m`. Thus, its macro-F1 must be more than 0.759379065325145377.
  3. If no candidate qualifies, L0 stays.
  4. If one candidate qualifies, it replaces L0.
  5. If both qualify, L2 replaces L0 only if its macro-F1 is higher than L1's by more than `m`. In all other cases, L1 replaces L0.
- Effect: the keep/replace outcome is the same as with the literal "best eligible candidate" rule. The rule changes only the choice between two qualifying candidates whose difference is `m` or less.
- Reasons for the L1 preference: L1 is the authors' recipe, so it keeps comparability with the published PhoBERT baseline. The budget cut order of ML_SPEC §7.5 cuts L2 before L1. `m` is the noise margin of the loss study itself; one seed cannot separate a smaller L1–L2 difference from seed variation. This follows the default-within-margin logic of §7.3 step 2.
- Alternatives not used: an exact-tie-only rule lets noise-level differences decide between L1 and L2. A 0.005 preference band applied before the L0 threshold can keep L0 when the literal rule replaces it (for example, L2 = L0 + 0.0125 and L1 = L0 + 0.0105).
- Scope: no change to the candidates, recipe, folds, inner splits, seeds, stopping criterion or L0 replacement threshold. NLL and ECE are reported but do not select. Keep the results of each candidate, also of failed candidates.

### D-103 — Record the N04 loss-study result and Minh's G0/G1 confirmation

- Date / owner: 2026-11-21 / Huy. Minh confirmed in the team chat on 2026-11-21: "đồng ý nghiệm thu G1 và G0". This adds Minh's confirmation to the G1 record of D-101 and records the team acceptance of G0. Huy relayed the message; the chat itself is not stored in the repository.
- Execution: `scripts/run_loss_study.py --execute` ran on the local RTX 3070 (`.venv-gpu`) from 18:35 to 19:11 (+07:00) and stopped with exit code 0. It fitted L1 and L2 (PhoBERT-base, 2e-5, seed 42, `cv3_row`, 6 fits, 0.58 h fit time). All fits record commit `db2519a` with `code_dirty: false`. The runner verified the N03 L0 baseline (summary SHA-256 and per-fold prediction hashes) before corpus access.
- Result (pooled OOF): L0 macro-F1 0.7484 (SPAM-1 F1 0.5354, SPAM-2 F1 0.6403); L1 0.7402 (0.5268, 0.6247); L2 0.7374 (0.5130, 0.6213). Both candidates are eligible under the SPAM-F1 limits. Neither exceeds L0 by more than `m` = 0.011028; both are lower than L0. Thus **L0 stays** under ML_SPEC §7.3 step 4 and D-102. Reason codes: L1 `BELOW_MARGIN`, L2 `BELOW_MARGIN`.
- Consequence: no contingent seed fits run. The M4 recipe stays PhoBERT-base, 2e-5, L0, and M5 uses L0. `final_epochs` of M4 comes from the nine N03 seed-13/42/2026 folds.
- Calibration is reported only: L2 has lower ECE (0.0192 vs 0.0318) but higher NLL (0.3977 vs 0.2994). These values do not select. Values are Train CV estimates with selection bias, not Test claims. No Dev/Test labels were used.
- Evidence: `reproducibility/metrics/loss_study.json` (aggregates only). Predictions, logits and fold outputs stay in the ignored `artifacts/week8/n04/` (summary SHA-256 `d0da81ee74b55f4aeae1637adf005d01f67559e4fe0501b11e72d92530bc9e3c`).
- Next permitted step for Huy: N05 (M4 on `gcv3_product`, three seeds, with seed-42 fold weights kept for N17).

### D-104 — Delay G2a and keep its full scope

- Date / owner: 2026-11-21 / Huy. Huy decided this after the planned G2a date (21/11) passed. Minh's confirmation of this decision is not stored in the repository.
- Rule changed: the week-8 fallback in IMPLEMENTATION_PLAN §7 says to cut scope in the PROJECT_SPEC §5 order if G2a is not closed by 21/11, and not to delay test annotation past week 8. The team does not apply that cut. G2a keeps all items (B09, B10, B12, N13, N15, N19, N20, MatchGate and VietTrust-Swap).
- New target: tag `insight-freeze` by Friday 27/11/2026. A05 starts after the tag and must still finish before week 11 (by 05/12).
- Safety rule kept: if test annotation is not complete in week 10, move the whole Test event (E03–E09) to the start of week 12 as one event (IMPLEMENTATION_PLAN §7). Do not shorten annotation by removing the second annotator.
- Reason: Huy states that the remaining G2a work fits the new date; the A05 window from 28/11 to 05/12 covers about 5.5 hours per annotator.
- Scope: no change to the frozen protocol, gates, owners or the ReviewInsight/MatchGate designs. Gate order stays G2a → G2.

### D-105 — Record course submissions for weeks 3 and 6

- Date / owner: 2026-11-21 / Huy, with Moodle screenshots shown in the session.
- The course milestone "Báo cáo tiến độ lần 1" (week 6: data collection, preprocessing, EDA) is the Data report assignment. Huy submitted `02-data-report.pdf` on 15/11/2026 16:54, before the 15/11 23:00 deadline. The project proposal (week 3) was submitted as `02-project-proposal.pdf` on 18/10/2026 18:42, before the 18/10 23:00 deadline. Both show "Đã nộp để chấm điểm" and are not graded yet.
- Correction: DELIVERABLES §3 and ROADMAP B06 described a separate week-6 progress report with baselines and G1 evidence. The course requires no separate document; B06 is complete with the Data report. The internal draft `docs/progress/PROGRESS_WEEK6_VI.md` stays as a historical record and was not submitted.

### D-106 — Remove weekly deadlines; keep one submission deadline

- Date / owner: 2026-12-05 / Huy. Huy reported in the session that the final course submission is due on **12/12/2026 21:30**. It contains all five deliverables (report PDF, source ZIP, trained model, slides, public URL). The submission page itself is not stored in the repository.
- Rule changed: the project has no weekly deadlines. The team can do each task at any time. The only deadline is the final submission. The mandatory order is the gate order G2a → G2 → G3 → G4 → G5 (PROJECT_SPEC §10). `docs/submission_checklist.md` lists the remaining work in this order.
- Superseded: the calendar mapping of D-30 (weeks 6, 8, 10, 11, reserve week 12, report in weeks 13–14) and the date parts of D-104 (G2a by 27/11, A05 by 05/12). The full G2a scope of D-104 stays.
- Fallback changed: IMPLEMENTATION_PLAN §7 moved the whole Test event to week 12 if test annotation was late. This is not possible with a 12/12 deadline. The Test event stays one event. The default is to wait for A05 and then run the Test event; thus G2a and A05 are the critical path. As a last resort only, Huy and Minh can decide, and record before the run, to run the event without complete A05. This loses Minimum-tier items (VietTrust-Eval annotated, the VietTrust-Eval part of E07, end-to-end E08). It is not a registered cut, and the report states it as a failure (AGENTS rule 16). A second Test event is not permitted.
- Kept: the gates and their order, task owners, scope tiers, the registered cut order (PROJECT_SPEC §5, ML_SPEC §7.5, §16.7), the Dev and Test rules, and the two independent annotators. Any cut needs a new decision record before the work changes.
- Open item: N12 (progress report 2) is a course milestone. Huy confirms whether the course still requires a separate submission or whether the final submission replaces it. No evidence exists for either answer on this date.
- Documents changed: PROJECT_SPEC §10 (order instead of weeks), ROADMAP, IMPLEMENTATION_PLAN (§1, §5 open-gate headings, §6 headings, §7, §8, §9.2), PROJECT_GUIDE_VI, ML_SPEC §9, DATA_SPEC §14.3, DELIVERABLES, PROJECT_STATUS, CONTRIBUTING, README and the annotation guideline (week numbers only; version 3.3.0 and its rules unchanged, as with D-50). Completed dates and dated evidence are historical and stay unchanged.

### D-107 — Remove the green-CI item from the submission; keep local checks

- Date / owner: 2026-12-05 / Huy. Huy decided this in the session.
- Context: from PR #107 (05/12/2026), GitHub Actions starts no job, because the GitHub account has no spending limit left (billing). Thus, no commit after `d573702` can get a CI result. DELIVERABLES §7 required "CI xanh" for the source-code part of the rubric, and PROJECT_STATUS §2 asked for a green CI run on the submitted commit or a recorded decision.
- Decision: the submission does not require a green GitHub Actions run. The evidence is the local checks on the submitted commit: `ruff check .`, `mypy src`, `pytest` and `python -I scripts/validate_docs.py .`. The person who runs them records the commands and results in PROJECT_STATUS and in each PR.
- Kept: the CI workflow files stay unchanged (AGENTS rule 28 describes them). If billing returns, CI runs again with no change. Local results are reported as local, never as CI (AGENTS "Before finishing any task"). D-63 stays: branch protection and required checks are not a completion criterion.
- Documents changed: DELIVERABLES §7, `docs/submission_checklist.md` §5, PROJECT_STATUS §2, CONTRIBUTING (local evidence in the PR).

### D-108 — N07/N08 runner: readings of ML_SPEC §7.6 and §12.1

- Date / owner: 2026-12-05 / Huy (delegated to the coding agent; Huy approved the N05–N08 design and delegated commit, PR and merge in the session).
- Context: N07 (M5 on `B*`) and N08 (shuffled-description control and the RQ1 bootstrap) share one runner, `training/context_cv.py`, because N08 uses the learning rate that N07 selects. Three steps of the protocol are not literal in `docs/`. This record fixes them before the first corpus fit.
- Decision:
  1. **Category of a product group (§7.6 step 2).** A product group (D-23) can contain products of more than one category. The group belongs to its most frequent category; a tie goes to the category of the first row in file order. The summary counts the groups with more than one category and the rows that receive a description from outside their own category.
  2. **Seed average (§7.6, §12.1).** "Predictions averaged across seeds 13 and 2026" means the mean of the softmax probabilities of the unscaled pooled OOF logits, then the argmax. The three-seed secondary analysis uses the same rule. No code in `src/` had an earlier convention.
  3. **Fold category vocabulary (§4.3, §5.3).** The vocabulary of each fold comes from the inner fitting rows only (not the early-stopping rows), the same as the N02 timing code. Index 0 is unknown.
  4. **Shuffled windows (§7.6, IMPLEMENTATION_PLAN N08).** A row of a moved group gets the cached frozen-`B*` windows of the representative row of the next group: the first row in file order whose normalized description is that group's canonical description. Because the description encoder is frozen and deterministic, this equals encoding the shuffled description again. The copy signal is calculated again against the received description. In a category with a single group, each row keeps its own description and copy signal.
- Kept: the grid `{1e-5, 2e-5, 3e-5}`, the edge rule, the tie rule (smaller rate), seeds, product-group clusters, 2,000 replicates with seed 2026, `final_epochs` (§7.3 step 5) and every Train-only rule. The runner selects only the M5 learning rate. It reports the §7.4 CV inputs as numbers; N10 makes the promotion decision with the CPU latency.
- Evidence: CPU tests with synthetic data in `tests/test_context_cv.py` (by-hand shuffle example, edge rule, check order, kept weights, resume).

### D-109 — N18 robustness transforms: readings of ML_SPEC §11 and the teencode dictionary

- Date / owner: 2026-12-05 / Huy (implementation delegated to the coding agent in the session; Huy approved the new folder `configs/robustness/`).
- Context: ML_SPEC §11 defines four transforms and a manual spot check of 50 Train examples for each transform. Some details are not literal. This record fixes them before the spot check and before the freeze at G2.
- Decision:
  1. **Random positions.** Each row gets its own generator from the frozen seed 2031, the transform name and the row identity (SHA-256). Thus, a row gets the same result in every run and in any row order. The spot-check sample uses seed 2032. These seeds are implementation choices, not model-selection choices.
  2. **Counts.** "10% of words" and "10% of punctuation marks" are rounded half up. A review with at least one eligible word or mark changes at least once, so the spot check always sees a change. A word is a Unicode `\w+` run after NFC.
  3. **No diacritics.** Remove the Latin combining marks U+0300–U+036F after NFD, map `đ`/`Đ` to `d`/`D`, then NFC. Emoji variation selectors stay.
  4. **Teencode.** A word matches its lowercase NFC form in the dictionary. The replacement keeps the case pattern of the word (all capitals or a first capital).
  5. **Repeated characters.** The final vowel of a word is its last letter with the base `a e i o u y` (any marks). The transform adds two copies of that same character (`tốt` → `tốốốt`). It is applied only to gold `NO-SPAM` rows (ML_SPEC §11).
  6. **Spacing/punctuation.** A punctuation mark is a Unicode `P*` character. The transform removes horizontal spaces after a mark (line breaks stay), then doubles the chosen marks.
  7. **Spot check.** The sample holds 50 changed reviews for each transform from ViSpamReviews Train, after `exclude_eval_rows` removes the VietTrust-Eval and VietTrust-Anchor rows (AGENTS rule 7). The worksheet is private (`artifacts/n18/`). A transform is rejected if the person marks at least one item as "the label can change". Only the counts are committed.
  8. **Dictionary.** `configs/robustness/teencode_v1.yaml` holds the three examples of ML_SPEC §11 (`ko`, `dc`, `wa`) and 22 frequent forms from `informal_lexicon_v0` (D-37). The coding agent proposed 25 entries. As D-37 requires, a person chose them: on 2026-12-05 Huy reviewed the list and kept all 25 entries. `status` in `robustness_v1.yaml` stays `proposed` until the spot check is complete. If no transform is rejected, it changes to `frozen` before G2.
- Kept: the four transforms of ML_SPEC §11, no emoji insertion, Test use only at E05 in the single Test event.

### D-110 — N18 spot check: the coding agent suggests an answer, Huy decides each item

- Date / owner: 2026-12-05 / Huy.
- Context: ML_SPEC §11 and D-109 item 7 require a person to mark each of the 200 spot-check items. On 2026-12-05, Huy asked the coding agent to prepare an answer for each item. Huy then reviews and corrects these answers.
- Decision:
  1. **Suggestions.** The coding agent reads each item (original text, transformed text and gold label). It gives one suggestion with a short reason: `no`, `yes` or `xem kỹ` (borderline). It uses the registered question of the view and the class definitions of DATA_SPEC §4. The suggestions stay private in `artifacts/n18/ai_draft.tsv`.
  2. **Review.** Huy reviews all 200 items in a separate offline view, `artifacts/n18/spot_check_review.html`. The view shows the suggestion and its reason. An item counts as answered only after Huy confirms it or selects a different answer. A `xem kỹ` item has no preselected answer.
  3. **Final answer.** Huy's answer is the final answer. The rejection rule of D-109 item 7 does not change: one final `yes` rejects the transform.
  4. **Evidence.** The exported `answers.tsv` keeps the suggestion next to the final answer. For each transform, the N18 evidence reports the counts of suggestions, the counts of final answers and the number of items where Huy changed the suggestion. It does not report row text.
- Reason: this saves review time before G2. It follows the procedure of D-37 and D-109 item 8: the agent proposes and a person chooses.
- Risk and control: Huy can accept a suggestion without reading the item (automation bias). The view requires a decision for each item and has no "confirm all" button. The evidence reports the change counts, and the final report states that an agent prepared the suggestions.
- Kept: the four transforms, the registered sample of 50 Train items for each transform, the seeds, the registered question and the rejection rule (ML_SPEC §11, D-109).

### D-111 — Huy confirms the N18 answers in chat

- On 2026-12-07, Huy accepted the existing AI suggestions together in chat and asked the coding agent to record his answers.
- The agent records the 199 suggestions with an explicit `no` as Huy's answers. On the same date, Huy chose `no` in chat for the one `xem kỹ` item.
- On 2026-12-07, Huy confirmed in chat that he personally checked all 200 pairs of original and transformed reviews before he finalized the answers.
- The evidence records Huy's confirmation in chat for the 199 suggestions and his separate answer for one item. D-110 defines the counts, and D-109 defines the sample and rejection rule.
- All four transforms passed the registered Train spot check. The [N18 evidence](metrics/robustness_spot_check.json) records the counts and the hash of the frozen configuration.

A changed suggestion is an explicit AI `yes` or `no` that differs from Huy's answer. The `xem kỹ` column counts cases the AI referred to Huy.

| Transform | AI `no` | AI `yes` | AI `xem kỹ` | Huy `no` | Huy `yes` | Changed suggestions |
|---|---:|---:|---:|---:|---:|---:|
| `no_diacritics` | 49 | 0 | 1 | 50 | 0 | 0 |
| `teencode` | 50 | 0 | 0 | 50 | 0 | 0 |
| `repeated_characters` | 50 | 0 | 0 | 50 | 0 | 0 |
| `spacing_punctuation` | 50 | 0 | 0 | 50 | 0 | 0 |

### D-112 — Unify the local CUDA environment on torch 2.15.0+cu132 and keep CPU serving and CI

- Date / owner: 2026-12-08 / Huy. Huy selected Option A in the session after reviewing cloud GPU pricing and quota limits and PyTorch 2.15.0 CUDA wheel availability.
- Context: Minh asked for CPU N15/N10 measurements on 2 vCPU and 4 GiB RAM and for private M4/M5 checkpoints. Huy requested a single shared CUDA version for local GPU runs across both team laptops: Huy's RTX 3070 Laptop (driver 621.01) and Minh's RTX 4060 (Huy expects driver `>= 580`, direct check on Minh's machine pending).
- Verified facts:
  1. On the official PyTorch wheel index (`download.pytorch.org/whl/`), `torch==2.15.0` publishes CUDA wheels only for `cu132` and `cu134` (no `cu124`, `cu126`, `cu128`, `cu129` or `cu130`). `torch==2.15.0+cu132` already passed D-85, D-86, N03–N08 and N17 on Huy's RTX 3070 Laptop. Its compiled architecture list (`sm_75`, `sm_80`, `sm_86`, `sm_90`, `sm_100`, `sm_120`) supports Minh's RTX 4060 (compute capability 8.9) through `sm_86` binary compatibility. NVIDIA documents display driver `>= 580` as the minimum for CUDA 13.x (R595 branch for CUDA 13.2).
  2. Public deployment stays on Azure Container Apps CPU (2 vCPU, 4 GiB, `malaysiawest`, `AzureForStudents`, `spendingLimit: On`) under D-93. Microsoft Learn lists `malaysiawest` outside the serverless GPU regions and states that Azure for Students subscriptions are not eligible for quota increases. Moving serving to cloud GPU four days before the 2026-12-12 21:30 deadline carries high quota, cold-start and cost risk.
  3. Under N07 CV results (`reproducibility/metrics/rq1_cv.json`), M5 did not meet the promotion criteria of ML_SPEC §7.4 (`cv3_row` macro-F1 +0.0038, `gcv3_product` macro-F1 −0.0093, `SPAM-2` F1 −0.0331 on `gcv3_product`). As a result, the runtime bundle ships M4 alone (at most two encoders `M4 + I2`, or `M4 + I1`), not four encoders.
- Decision:
  1. Add a tracked root lock file `requirements-cuda.lock` derived from `requirements.lock`. Keep every package pin identical to `requirements.lock` except `--extra-index-url https://download.pytorch.org/whl/cu132` and `torch==2.15.0+cu132`. Keep the D-53 source-distribution exception for `py_vncorenlp==0.1.4` only.
  2. Both team members use `.venv-gpu` installed from `requirements-cuda.lock` (Python 3.11) for local neural training, OOF extraction and evaluation. No system CUDA Toolkit installation is necessary. Minh verifies `driver_version >= 580` and `torch.cuda.is_available() == True` on his RTX 4060 before his local GPU runs (verification stays pending until Minh runs it).
  3. Keep `requirements.lock` (CPU) for `.github/workflows/ci.yml` (`ubuntu-latest`, no GPU) and CPU checks. Keep `requirements-serving.lock`, `Dockerfile`, Azure Container Apps CPU (2 vCPU, 4 GiB, D-93), `SYSTEM_SPEC §7`, `ML_SPEC §7.4` and `ML_SPEC §16.6` unchanged.
  4. Add `tests/test_cuda_lock.py` to keep `requirements-cuda.lock` synchronized with `requirements.lock`.
- Alternatives rejected: replacing `requirements.lock` with `+cu132` (forces multi-gigabyte CUDA wheels on GPU-less CI runners), and migrating public web serving and `SYSTEM_SPEC §7` to cloud GPU without verified Azure student GPU quota and four days before the final submission.
- Affects: `requirements-cuda.lock`, `tests/test_cuda_lock.py`, `docs/LOCAL_GPU_VI.md`, `docs/KAGGLE_SETUP_VI.md`, `docs/PROJECT_GUIDE_VI.md`, `docs/ROADMAP.md`, `CONTRIBUTING.md`, `README.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/PROJECT_STATUS.md`, `CHANGELOG.md`. No scientific protocol, data hash, model selection or gate status changes. English text: `STE-INSPIRED`.

### G2a open items — 2026-12-08

- N15 and N19 require the three private files in the A04 adjudication receipt.
  The local SV2 exports have a different provenance. The Dev command stops
  before it uses labels if an adjudicated file is missing.
- B10 uses the approved trial pair M1 + I0. The N19 type list is a draft.
  The trial shows `CONTEXT_NOT_CHECKED` until a reviewed list and policy are
  available.
- ML_SPEC §16.4 gives the highest clause score as the rule. It gives no
  choice between clauses with the same maximum at different offsets. The
  evidence command reports this condition and leaves that model's rate
  pending when it occurs. I1 has one such review on UIT Dev. Minh and Huy
  own the clarification.
- N20 stays open. See the [local record](g2a/README.md).

### G2a corrections from the 08/12 review

- The N19 review step uses target products 0–4. Its report uses type gold
  only for those targets. The policy step uses targets 5–9 after the team
  records the reviewed resource hash.
- N15 checks independent CPU latency and peak RSS records. The memory record
  identifies the four encoders loaded together. Invalid evidence keeps the
  budget pending.
- The I2 export uses finished checkpoints and verified UIT Dev probabilities.
  It writes a separate private record for each run. Existing run records
  retain their original bytes.

### Tiếp nhận A04 tại máy Minh ngày 08/12/2026

- Minh đã nhận từ Huy ba tệp JSONL adjudicated. Các tệp khớp
  [biên nhận A04](agreement/dev_adjudication_20261114.json). N15 dùng 71 review
  gold `NO-SPAM` của VietTrust-Eval Dev.
- Minh xác nhận nhóm còn chờ quy tắc N14 khi hai mệnh đề khác vị trí có cùng
  điểm cao nhất. [Lượt chạy lại trên UIT Dev](metrics/insight_evidence_dev_followup_20261208.json)
  gặp một trường hợp ở I1 và một trường hợp ở I2. Hai bảng evidence giữ
  trạng thái chờ quyết định.
- [N13](metrics/insight_i2_uit_dev_20261208.json) xác nhận cấu hình I2 seed 42
  là PhoBERT, learning rate `5e-5` và ngưỡng `0.5`. Hai lượt seed lặp đã
  hoàn tất. N15 dùng checkpoint seed 42.
- [N15](metrics/insight_runtime_dev_20261208.json) xác định I1 là ứng viên
  đơn giản. Chênh lệch I2 − I1 vượt biên `0.02`. Quyết định còn chờ phép
  đo CPU. Minh sẽ hỏi Huy về hồ sơ đo hoặc artifact M4 và M5.
- N19 đã kiểm loại đích của năm sản phẩm đầu. Phép đo chính sách trên năm
  sản phẩm cuối chờ quyết định runtime N15.

### Quyết định N15 sau phép đo CPU ngày 08/12/2026

- Đã kiểm SHA-256 gói Huy bàn giao và đủ 9 thành phần. Hash M4 và M5 khớp
  hồ sơ N05 và N07. Gói dùng hai checkpoint fold 0, seed 42 trước calibration.
- [Phép đo CPU](metrics/insight_runtime_cpu_20261208.json) dùng container
  Linux 2 vCPU, 4 GiB, I2 seed 42 đã huấn luyện và endpoint báo cáo có
  chấm mệnh đề. Warm p95 là 12,72 giây trên 20 yêu cầu, mỗi yêu cầu 50
  review tự viết. Peak RSS khi giữ đủ bốn encoder là 2,73 GiB.
- [Kết quả N15](metrics/insight_runtime_decision_20261208.json) chọn I2 theo
  ML_SPEC §16.6. I2 hơn I1 0,1142 pair micro-F1 và đạt hai ngưỡng CPU.
  Kết quả N07 trên CV vẫn giữ nguyên. Hồ sơ chốt nhóm ở mục G2a.
- Lượt `n19-review` dùng I2 trên năm sản phẩm Dev đầu dừng với
  `UnresolvedEvidenceTie`. Nhóm cần thống nhất quy tắc cho hai mệnh đề cùng
  điểm cao nhất ở các vị trí khác nhau. Danh sách loại vẫn ở trạng thái nháp.
  Phép đo chính sách trên năm sản phẩm cuối chưa chạy.

### D-113 — Chọn mệnh đề đầu khi điểm bằng nhau

- Ngày 08/12/2026, Huy xác nhận với Minh quy tắc chung cho I1 và I2.
  Nếu nhiều mệnh đề có cùng điểm cao nhất cho một nhãn, chọn mệnh đề đầu
  theo thứ tự `clauses_v1(raw_text)`. So sánh bằng chính xác với `==`.
- I1 xếp mệnh đề theo điểm quyết định logistic trước sigmoid. I2 dùng
  logit FP32 với autocast tắt. Mỗi nội dung mệnh đề đã chuẩn hóa chỉ
  được chấm một lần trong batch. Các vị trí gốc vẫn được giữ để chọn
  đoạn và đếm hòa điểm.
- Dùng điểm mệnh đề để lấy argmax. Ngưỡng `τ` chỉ áp dụng trên xác suất
  toàn review. Xác suất đó là `score` trong API và dùng để xếp ba review
  bằng chứng của `aggregate_v1`. Review có một mệnh đề dùng đoạn đó.
  Với review có dự đoán và không có mệnh đề, dùng cả review và thống kê
  nhóm 0 mệnh đề riêng. Đo overlap bằng `evidence_hit` trên offset gốc.
- Chọn thứ tự xuất hiện vì quy tắc xác định này nhất quán với cách chọn
  bằng chứng I0 và thứ tự khi hòa điểm của tổng hợp. Điểm Dev dùng để
  báo cáo, không dùng để chọn giữa các quy tắc hòa điểm. E07, N19 và phần
  phục vụ I1/I2 dùng cùng bộ chọn bằng chứng.
- [Lượt đo lại N15](metrics/insight_runtime_cpu_d113_20261208.json) với
  D-113 đạt p95 13,60 giây và peak RSS 2,73 GiB trên Linux 2 vCPU, 4 GiB.
  Lựa chọn I2 vẫn đạt ML_SPEC §16.6.

### Rà danh sách N19 trước khi đo chính sách

- Trên năm sản phẩm đầu, I2 và bản nháp MatchGate xử lý 90 mục. Loại đích
  khớp 5/5. MatchGate loại nhầm 5/56 mục gold `MATCH` và phát hiện
  9/27 cặp swap gold `MISMATCH`.
- Giữ danh sách thuật ngữ, khía cạnh tương thích và quan hệ loại đã rà.
  Chuyển trạng thái tài nguyên sang `reviewed` và ghi hash trước khi đo
  năm sản phẩm cuối. Áp dụng tiêu chí ML_SPEC §17.7 trên nhóm cuối.

### Kết quả N19 trên năm sản phẩm Dev cuối

- [Bảng kết quả](metrics/matchgate_dev_d113_20261208.json) có 78 mục.
  MatchGate loại nhầm 3/54 mục `MATCH` (5,56%). Có 13 cặp swap
  `MISMATCH`, trong đó phát hiện 5 (38,46%).
- Hai tiêu chí swap đạt. Tỷ lệ loại nhầm vượt 5%, nên chọn
  `display_only`. [Cấu hình MatchGate](../configs/relevance/matchgate_v1.yaml)
  gắn chế độ với đúng hash danh sách đã rà.

### Xung đột N19 khi rà trước N20 ngày 08/12/2026

PROJECT_SPEC §6.2 yêu cầu thuật ngữ loại sản phẩm khác thuật ngữ khía cạnh.
Đối chiếu hai YAML công khai, với dấu nối từ của bộ tách từ được đổi thành
khoảng trắng, cho thấy hai trường hợp trùng. Danh sách loại dùng `ram` và
`bàn phím`. Từ điển I0 dùng `ram` cho PERFORMANCE và `bàn_phím` cho FEATURES.
Phép kiểm nguồn Train xác nhận đủ 32 thuật ngữ xuất hiện trong tên sản phẩm.
Phép kiểm đó chỉ đo sự hiện diện trong Train.

Nhóm đã dùng danh sách này để đo năm sản phẩm Dev cuối. Kết quả
`display_only` và số đếm đã công bố thuộc về đúng hash trong hồ sơ N19.
Minh và Huy cần ghi cách xử lý xung đột theo PROJECT_SPEC §6.2 và
ML_SPEC §17.7 trước N20. Việc sửa tài nguyên dựa trên năm sản phẩm cuối
sẽ vi phạm quy tắc tách hai nhóm Dev. N19 đang chờ quyết định chung.

### Kiểm đầu vào B12 và tài nguyên N19 trước N20

- B12 kiểm định danh sản phẩm khi chấm tham chiếu và khi ghép các policy.
  Thứ tự định danh ổn định xác định thứ tự lấy mẫu bootstrap và luồng
  ngẫu nhiên của `P_rand`. Mỗi lượt dùng đúng một trong 20 seed đã đăng ký.
  Hàm dừng nếu tên policy sai hoặc nếu định danh thiếu, trùng hay lệch tập.
  Hồ sơ kết quả chỉ ghi số liệu tổng hợp.
- Phép rà thuật ngữ N19 kiểm nguồn Train và đối chiếu cả cụm từ với từ điển
  khía cạnh. Đổi dấu nối từ của bộ tách từ thành khoảng trắng trước khi so.
  Phép rà báo lỗi khi phát hiện xung đột. Huy và Minh quyết định cách xử lý
  tài nguyên theo quy tắc Dev đã đăng ký.

### D-114 — Ngoại lệ hai thuật ngữ MatchGate của N19

- Ngày 08/12/2026, Huy và Minh phê duyệt giữ danh sách
  `product_types_v1.yaml` đã đo và chế độ `display_only`. Ngoại lệ của
  PROJECT_SPEC §6.2 chỉ áp dụng cho `ram` ↔ `PERFORMANCE` và
  `bàn phím` ↔ `FEATURES` (`bàn_phím` trong từ điển).
- Từ điển khía cạnh lấy từ review điện thoại UIT-ViSD4SA. Trong miền
  VietTrust-Eval, RAM và bàn phím có thể là bộ phận được nhắc đến trong
  review hoặc là sản phẩm bán rời thuộc các loại linh kiện và bàn phím.
- Nhóm đã chấm năm sản phẩm Dev cuối một lần theo ML_SPEC §17.7.
  Tỷ lệ loại nhầm gold `MATCH` là 3/54 (5,56%, ngưỡng tối đa 5%).
  Có 13 cặp swap gold `MISMATCH` (tối thiểu 10).
  Recall trên các cặp này là 5/13 (38,46%, tối thiểu 30%).
  Giữ bộ tài nguyên và số đo để bảo toàn lần đánh giá trên nhóm quyết định.
  Ở chế độ `display_only`, MatchGate hiển thị cờ tham khảo và giữ các
  review có cờ trong nhóm tổng hợp. [Bảng Dev](metrics/matchgate_dev_d113_20261208.json)
- Checker so toàn bộ thuật ngữ khía cạnh sau chuẩn hóa NFC, chữ thường,
  khoảng trắng và dấu nối từ. Hai cặp được duyệt chỉ áp dụng cho đúng
  các hash của danh sách, từ điển và cấu hình `display_only` đã ghi.
  Mọi trường hợp trùng khác làm checker báo lỗi.
- Khi làm E09, xem riêng các mục gold `MATCH` bị đánh dấu nhầm trên điện
  thoại và laptop do MatchGate bắt `ram` hoặc `bàn phím`. Báo cáo số đếm
  tổng hợp theo thuật ngữ và loại đích từ kết quả E09.

### Làm rõ phép chấm dịch vụ và cảnh báo ngữ cảnh sau rà soát PR #155

- Theo PROJECT_SPEC §6.2–§6.3, phép chấm dịch vụ B12 dùng cả review vàng
  `NO-SPAM` và `SPAM-2` cho tham chiếu theo nhãn spam. Bằng chứng dịch vụ
  phải thuộc một trong hai nhãn này và chứa đúng cặp vàng. ML_SPEC §17.3–§17.4
  ghi rõ quy tắc này. Tham chiếu sản phẩm `C*` dùng `NO-SPAM` và
  `C*_rel` chọn theo `MATCH`.
- B10 dùng ngoại lệ D-88 cho M1 và bảng SYSTEM_SPEC §3.3 cho M4 ở chế độ
  chỉ đọc review. Lý do chọn ReviewGuard và kết quả kiểm tra khớp sản phẩm
  là hai cảnh báo riêng.
- Hai bản sửa kiểm bằng dữ liệu tự viết trước N20.

### D-115 — Quy cách thực thi N09 (R1) và N16 (probe cùng ba đối chứng M5)

- Ngày 08/12/2026, Huy chốt giữ đủ toàn bộ issue mức Mở rộng (N09, N16 ở G2 và R10 ở G5), không cắt đầu việc trước G2.
- **N09 (R1, ML_SPEC §4.4):** dùng `vinai/phobert-base` ở revision đã ghim (`01daacda68afe13d83023d16ec647239e344a1e6`) với tokenizer chậm (`use_fast=False`), đầu vào `clean_tokenized_comment`, đệm tĩnh `max_length=100`, cắt phần vượt, batch 16 xáo trộn, `pooler_output → Dropout(0.3) → Linear(768, 4)`, `fp32`, `CrossEntropyLoss` có trọng số cân bằng tính từ Train (`N / (4·n_k)`), lịch tuyến tính không warmup trong 20 epoch, cắt chuẩn gradient 1,0 và ba seed `{42, 13, 2026}`.
  - Vì `transformers.AdamW` trong notebook tác giả (`transformers==4.27.3`) đã bị gỡ ở bản ghim `transformers==5.5.0`, N09 dùng `torch.optim.AdamW(lr=2e-5)` với `weight_decay=0.01` mặc định của PyTorch và ghi rõ phiên bản thư viện cùng khác biệt này trong [r1_dev.json](metrics/r1_dev.json).
  - Early stopping dùng patience 3 trên weighted Dev loss tính chính xác trên toàn tập Dev (`sum(w_y · nll) / sum(w_y)`), khôi phục checkpoint có weighted Dev loss thấp nhất (`best.safetensors`, lưu riêng tư kèm SHA-256 cho E03) theo ML_SPEC §4.4. R1 chỉ phục vụ nghiên cứu (AGENTS quy tắc 11), không chạm tập Test và không ảnh hưởng quyết định thiết kế.
- **N16 Phần A (probe độ nhạy ngữ cảnh M5, ML_SPEC §17.5):** lập danh sách 1.684 sản phẩm Train duy nhất sắp theo `product_key` (kiểm nhận 0 sản phẩm có nhiều danh mục hoặc nhiều mô tả đã chuẩn hóa). Duyệt 10.507 dòng gold `NO-SPAM` của Train theo thứ tự tệp với một bộ sinh `numpy.random.default_rng(42)`; mỗi dòng chọn đều một sản phẩm thay thế có **cả** `product_category` khác và `product_group` khác, tính lại `copy_containment` theo mô tả thay thế, ánh xạ danh mục bằng từ vựng fold của phần fitting, và suy luận `fp32` (không autocast) bằng đúng ba checkpoint `gcv3_product` seed 42 đã giữ của N07 cùng cache mô tả N06. Số liệu chưa áp nhiệt độ (`T = 1`) và chỉ mang tính chẩn đoán.
- **N16 Phần B (ba đối chứng M5 còn lại, ML_SPEC §7.5):** bổ sung tham số tùy chọn `context_mode` trên `M5Model` (mặc định `"full"` giữ nguyên hoàn toàn đồ thị, tên tham số và tương thích checkpoint của N07) để chạy 9 lượt fit trên `cv3_row`, seed 42, learning rate `2e-5`, loss `L0` với cùng phân tách nội bộ và kích thước vector ghép 1.057:
  - `category_only`: đặt vector mô tả sau chiếu và `copy_containment` bằng 0; chỉ giữ nhánh danh mục.
  - `description_only`: đặt vector danh mục bằng 0; giữ cửa sổ mô tả và `copy_containment`.
  - `no_copy_signal`: đặt `copy_containment` bằng 0; giữ cửa sổ mô tả và nhánh danh mục.
- Bằng chứng tổng hợp của hai đầu việc lưu tại [r1_dev.json](metrics/r1_dev.json) và [context_probe.json](metrics/context_probe.json). Không có dữ liệu thô, định danh dòng hay dự đoán theo dòng trong Git; không thay đổi lựa chọn mô hình hay trạng thái gate.

### D-116 — Quyết định N10: chọn ReviewGuard runtime là M4 + I2, không promote M5

- Ngày 09/12/2026, Huy chốt quyết định N10 theo quy tắc [ML_SPEC §7.4](../docs/ML_SPEC.md#74-m5-promotion-to-runtime) dựa trên bằng chứng CV đã khóa ([rq1_cv.json](metrics/rq1_cv.json)) và phép đo ngân sách CPU Linux 2 vCPU / 4 GiB của Minh ([insight_runtime_cpu_d113_20261208.json](metrics/insight_runtime_cpu_d113_20261208.json)).
- **Kiểm tra hai điều kiện CV trước Dev (`ML_SPEC §7.4`):**
  - Chênh lệch macro-F1 OOF gộp trung bình ba seed (`M5 − M4`): `+0,0038` (`+0,003788`) trên `cv3_row` và `−0,0093` (`−0,009322`) trên `gcv3_product`; cả hai đều dưới ngưỡng bắt buộc `+0,01` (**không đạt**).
  - Biến thiên F1 lớp hiếm: trên `cv3_row`, `SPAM-1` `−0,0009` và `SPAM-2` `+0,0187`; trên `gcv3_product`, `SPAM-1` `+0,0025` nhưng `SPAM-2` giảm **`−0,0331`** (`−0,033093`), vượt giới hạn tối đa `−0,03` (**không đạt**).
- **Kiểm tra độ trễ CPU và bộ nhớ (`SYSTEM_SPEC §7`):** phép đo độc lập trên container Linux 2 vCPU / 4,0 GiB (`torch==2.15.0+cpu`, `torch_threads=2`, `fp32`, áp dụng D-113, 2 warmup + 20 lượt đo × 50 review tự viết/lượt, dùng M4 fold 0 seed 42 trước calibration + I2 seed 42) đạt `p50 = 13,07 giây` và **`p95 = 13,60 giây <= 20 giây`**. Phép đo bộ nhớ khi nạp đồng thời cả bốn encoder (`m4`, `m5_review`, `m5_description`, `i2`) đạt **`peak_rss_gib = 2,73 GiB <= 3,6 GiB`**. Tổ hợp runtime hai encoder (`M4 + I2`) nằm trọn trong ngân sách và sẽ được đo kiểm cuối cùng trên bundle phát hành G5 ở R05.
- **Quyết định đóng băng:**
  - **Không promote M5** vào bundle ứng dụng; **ReviewGuard runtime là M4** trên `B* = vinai/phobert-base` (MIT, revision `01daacda68afe13d83023d16ec647239e344a1e6`, loss `L0`, `lr = 2e-5`, `final_epochs = 2`, production seed `42`), kết hợp **ReviewInsight runtime là I2** (`vinai/phobert-base`, MIT, seed `42`, đã chốt ở N15/G2a).
  - **M5 vẫn nằm trong Test registry (`ML_SPEC §10.1`)** với đủ 3 seed (`42, 13, 2026`, `lr = 2e-5`, `final_epochs = 2`) và calibration seed 42 ở E02 để trả lời RQ1 trên Test (E03, E04).
  - **Mô hình dự phòng giấy phép (`DATA_SPEC §11`):** không cần, vì `B* = vinai/phobert-base` mang giấy phép MIT.
  - **End-to-end E08 (`ML_SPEC §17.2`):** dùng bộ logit OOF `gcv3_product` seed 42 của **M4** đã lưu riêng tư ở N17 ([eval_oof.json](metrics/eval_oof.json)), áp nhiệt độ `T` của M4 sau E02.

### D-117 — Chốt N12 theo đề `docs/course/ml-model.pdf` và hạn nộp Moodle `12/12/2026 23:30`

- Ngày 09/12/2026, Huy cung cấp đề môn học chính thức [docs/course/ml-model.pdf](../docs/course/ml-model.pdf) (SHA-256 `68939a1618c3a4263300f13d08cda9001a7c4bfdae1abc476a3ff2c21ca39a53`, 101.440 byte) cùng xác nhận từ trang nộp bài Moodle (`Model report`, tệp `02-model-report.pdf`, mở ngày 04/12/2026, **hạn nộp chính thức Thứ Bảy 12/12/2026 23:30** giờ Việt Nam).
- **Giải quyết câu hỏi mở N12 của D-106:** đề `ml-model.pdf` ("Báo cáo về mô hình") yêu cầu biểu đồ Learning Curves (Train/Validation theo epoch), **đánh giá trên tập Test (Accuracy, Precision, Recall, F1-Score, Confusion Matrix)**, phân tích Overfitting/Underfitting giữa Train và Test và phân tích lỗi. Vì nội dung này đòi hỏi kết quả Test sau G3–G4 và trùng thời điểm nộp cuối kỳ, môn học **không có báo cáo tiến độ 2 tách riêng trước G2 (không có số Test)**.
- **Kế hoạch triển khai:** đóng câu hỏi xác nhận N12 tại G2; soạn và nộp `02-model-report.pdf` sau sự kiện Test (E03–E06) trong khối hoàn thiện báo cáo và nộp cuối kỳ (W01/W04). Ghi nhận hạn cứng Moodle là **`12/12/2026 23:30`** và giữ mốc hoàn tất nội bộ trước **`21:30`** làm đệm an toàn 2 giờ.

### D-118 — Quy cách lưu trữ E01, tách cache held-out E02 và sửa đường dẫn Live v3 cho A06

- Ngày 09/12/2026, khi triển khai E01, E02 và xuất gói A06 sau tag `design-freeze` (`717cb55`), phát sinh bốn chi tiết kỹ thuật cần ghi nhận rõ (không thay đổi mô hình, siêu tham số, nhãn, dữ liệu hay bất kỳ tệp nào trong 61 tệp đóng băng G2a/G2):
  1. **Tách cache tiền tách từ held-out (`data/interim/segmented_heldout_v2.parquet`):** [IMPLEMENTATION_PLAN](../docs/IMPLEMENTATION_PLAN.md) nêu việc bổ sung Dev/Test/Live/robustness vào `segmented_v2.parquet` bằng `scripts/presegment.py`, nhưng `configs/text/segmenter.yaml` (chứa `cache.sha256` của D05) nằm trong danh sách 61 tệp đóng băng G2a/G2. Để giữ nguyên byte-by-byte cả `configs/text/segmenter.yaml` lẫn `data/interim/segmented_v2.parquet` (`23.181` dòng), `scripts/presegment_heldout.py` dùng đúng tài nguyên ghim của D05 (`py_vncorenlp==0.1.4`, VnCoreNLP 1.2, `tone_v1.yaml`) để xuất tệp riêng `data/interim/segmented_heldout_v2.parquet` (`23.855` dòng, SHA-256 `85d4f48c...`) kèm [heldout_presegment.json](metrics/heldout_presegment.json). Phép `repeated_characters` được tiền tách từ cho cả `3.963` dòng `vispam:test` **không đọc nhãn**; E05 sẽ chỉ chấm dòng gold `NO-SPAM` theo ML_SPEC §11.
  2. **Lưu trữ không dùng `pickle` cho cả 7 mô hình cổ điển (AGENTS quy tắc 27):** `src/reviewtrust/models/classical_registry.py` xuất mảng `.npy` (`allow_pickle=False`), từ điển/danh mục JSON và booster LightGBM `M3` ở định dạng văn bản UTF-8 (`model_to_string()` / `Booster(model_str=...)`) nhằm tránh lỗi đường dẫn Unicode tiếng Việt của C++ trên Windows. Cả 7 mô hình đều đạt `parity_max_abs_error = 0,0` trên 64 dòng Train.
  3. **Suy luận `fp32` thuần cho E02:** bên cạnh tắt `autocast`, `predict_logits_fp32` và `encode_dev_descriptions_fp32` tắt tường minh `allow_tf32` trên cả `matmul` và `cudnn` để bảo đảm chuẩn IEEE `float32` và tương thích CPU serving (`SYSTEM_SPEC §8`); `975` mô tả Dev trùng với cache Train N06 đạt `max_abs_diff = 0,0`.
  4. **Sửa lỗi tên tệp VietTrust-Live v3 trong `annotation_io.py`:** sửa dòng 213 của `src/reviewtrust/data/annotation_io.py` từ `data/live/v3/viettrust_live.json` thành `data/live/v3/viettrust_live_v3.json` cho khớp `dataset_file` và `dataset_sha256` đã đóng băng trong [LIVE_V3_FACTS.json](LIVE_V3_FACTS.json) (tệp này không nằm trong 61 tệp đóng băng), kèm regression test trong `tests/test_annotation_io.py`.
- Bằng chứng công khai: [e01_e02/README.md](e01_e02/README.md), [e01_refit.json](metrics/e01_refit.json), [heldout_presegment.json](metrics/heldout_presegment.json) và [calibration.json](metrics/calibration.json). Chưa chạm nhãn bất kỳ tập Test nào (`test_used = false`).

### 09/12/2026 — Kiểm kỹ thuật đề xuất dùng AI cho A05/A06

- Issue #121 và #128 tiếp tục ghi hai lượt gán nhãn độc lập. Ngày 09/12,
  Minh báo Huy đồng ý cho Minh tham khảo đánh giá của AI và Minh sẽ rà lại.
  Quy trình chính thức còn chờ xác nhận về yêu cầu môn học, điều khoản dữ
  liệu và quyền đưa review riêng tư vào đúng môi trường AI dự kiến.
- Hai tag freeze khớp remote. Hai tệp VietTrust-Live Minh gửi khớp SHA-256.
  Bốn gói mù của SV2 đã xuất bằng công cụ hiện hành và nhập vào bốn project
  Label Studio local. Có 1.318 task và 0 nhãn tại thời điểm kiểm tra.
- Công cụ chuyển nháp và tính agreement chỉ kiểm bằng mẫu tự viết.
  [Hướng dẫn kiểm](../docs/annotation/A05_A06_PREFLIGHT_VI.md)

### 09/12/2026 — Cách thực hiện bản nháp tham khảo local

- Minh xác nhận cho phép thực hiện bản nháp để tự rà. Ba đề môn học trong
  `docs/course/` yêu cầu mô tả quy trình gán nhãn và nêu quy định liêm chính.
  Các đề này không quy định riêng việc dùng AI để tạo bản nháp.
- Dữ liệu ViSpamReviews và Tiki tiếp tục dùng trong nghiên cứu nội bộ.
  Codex điều phối Ollama qua địa chỉ loopback với cloud bị tắt và chỉ
  dùng một model tải về máy. Review và kết quả theo từng dòng nằm ở local.
- Hai lượt của cùng model phục vụ rà bản nháp. Minh kiểm từng mục trong
  project SV2. Hồ sơ agreement và báo cáo phải ghi rõ hỗ trợ AI nếu Minh
  dùng nháp. Lượt này chưa xác lập một quy trình gán nhãn Test mới.
- Đối chiếu ngày 09/12 xác nhận đủ 1.318 gợi ý trong bốn project SV2,
  trong đó 456 mục ưu tiên rà. Tại thời điểm kiểm có 0 lượt Submit.
  [Số đếm và project local](../docs/annotation/A05_A06_PREFLIGHT_VI.md#bản-nháp-tham-khảo-bằng-ollama-local)

### 09/12/2026 — Minh duyệt hàng loạt nhãn SV2 cho A05/A06

- Minh xác nhận chấp nhận bản nháp A05/A06 và yêu cầu chốt cả bốn project.
  Label Studio tạo 1.318 annotation từ phiên bản gợi ý đã kiểm. Importer
  xác minh bốn tệp JSONL theo bundle gốc. Gói riêng có biên nhận nguồn
  model và hash từng tệp.
- Biên nhận ghi việc Minh duyệt hàng loạt nhãn AI hỗ trợ. Lượt thực hiện
  này xác minh số mục, định dạng và offset. Hồ sơ chưa có bằng chứng Minh
  đã kiểm thủ công từng mục.
- Huy khóa lượt SV1 trước khi mở nhãn SV2. Nhóm xác nhận cách sử dụng lượt
  AI hỗ trợ trong protocol, rồi tính agreement và thống nhất nhãn cuối.
  [Hướng dẫn bàn giao](../docs/annotation/A05_A06_PREFLIGHT_VI.md#bàn-giao-nhãn-sv2)

### 09/12/2026 — Kiểm tiếp nhận nhãn A05/A06

- Huy xác nhận tự gán từng mục trước khi xem nhãn SV2 hoặc dự đoán AI. Bốn
  JSON SV1 thiếu metadata người gán và thời điểm Submit. Importer chính thức
  xác nhận 1.318/1.318 mục khớp bốn gói gốc và nguồn đã đăng ký. Kiểm tra lại
  hai cảnh báo rìa span cho thấy ký tự `%` là đơn vị của số đứng trước.
  Dùng bản SV1 đã nhập và giữ nguyên JSON gốc, nhãn và offset.
- Gói SV2 có đủ số dòng và khớp checksum do bên gửi cung cấp. Biên nhận ghi
  `sv2_bulk_accepted` cho thao tác Submit hàng loạt từ gợi ý AI. Huy bổ sung
  rằng Minh đã đọc và duyệt lại toàn bộ 1.318 nhãn. Lượt SV2 vì vậy có nguồn
  nháp AI và có người rà từng mục. Việc đã xem gợi ý AI xung đột với yêu cầu gán
  mù tại [DATA_SPEC §14.3](../docs/DATA_SPEC.md#143-annotation-protocol),
  [§15.3](../docs/DATA_SPEC.md#153-labels) và [§16.3](../docs/DATA_SPEC.md#163-labels).
- Tại thời điểm tiếp nhận, hai bộ chưa được dùng để tính agreement. Nhóm
  xử lý sai khác về nguồn nhãn theo D-119. [Trạng thái](../docs/PROJECT_STATUS.md#kiểm-tiếp-nhận-sv1-a05a06)

### D-119 — Dùng lượt SV2 có AI hỗ trợ cho A05/A06

- Ngày 09/12/2026, trước khi tính agreement hoặc chạy Test, Huy xác nhận
  Huy và Minh thống nhất dùng bộ SV2 hiện tại. Huy gán từng mục độc lập.
  AI tạo nháp cho SV2 và Minh đọc, duyệt lại toàn bộ 1.318 mục. Đây là sai
  khác đã được nhóm chấp nhận so với điều kiện gán mù ở DATA_SPEC §14.3,
  §15.3 và §16.3. Biên nhận kỹ thuật, nhãn gốc và các tag freeze là bằng
  chứng lịch sử của quy trình ban đầu.
- Chỉ áp dụng quyết định này cho nguồn nhãn của lượt SV2 trong A05 và A06.
  Giữ nguyên mẫu, rubric, ontology, cách tính và báo cáo κ, mô hình, ngưỡng,
  registry và thứ tự gate. Ghi trong báo cáo rằng κ đo mức đồng thuận
  giữa SV1 và lượt SV2 có AI hỗ trợ và được Minh rà từng mục.
- Hai bộ nhãn nguồn được giữ cố định trước khi tính κ. Sau đó Huy và
  Minh thống nhất từng bất đồng, gồm ranh giới evidence khi khác nhau,
  và khóa bộ nhãn cuối. A05 và A06 vẫn mở đến khi hoàn tất bước này.
  G4 chỉ bắt đầu khi nhãn cuối và các điều kiện chạy Test còn lại đã đủ.
- Đã kiểm đủ 1.318 mục SV2 và tính agreement theo quyết định này. Xem
  [kết quả tổng hợp](agreement.md#kết-quả-a05a06-trước-khi-thống-nhất).

### D-120 — Chốt nhãn A05/A06 sau khi duyệt đề xuất Codex

- Ngày 09/12/2026, Huy xác nhận qua chat rằng Huy và Minh đã xem qua và
  đồng ý dùng đề xuất GPT-6.2 Sol ở mức Extra High cho 570 bất đồng.
  Biên nhận ghi xác nhận chung của hai thành viên. Bảng Excel được giữ
  nguyên với các ô quyết định để trống.
- Dùng đúng bản nháp có SHA-256
  `7e237630c6f7b2b3d31eec0304928ce1b2d56554f1119f07051136033dcff90e`.
  Giữ nhãn đã trùng cho 748 mục. Với 570 bất đồng, áp dụng đề xuất đã
  duyệt gồm 390 lượt chọn SV1, 44 lượt chọn SV2 và 136 phương án chỉnh.
  Ghi nguồn hỗ trợ AI và cách duyệt trong báo cáo. Giữ nguyên hai lượt
  nguồn và các số agreement trước khi thống nhất.
- Quyết định này chốt bộ nhãn cuối A05/A06. G4 tiếp tục theo các điều
  kiện chạy Test đã đăng ký trong [IMPLEMENTATION_PLAN §6.3](../docs/IMPLEMENTATION_PLAN.md#63-sự-kiện-test).
  [Biên nhận tổng hợp](agreement/a05_a06_adjudication_20261209.json) ghi
  số đếm và SHA-256 của các tệp JSONL riêng tư đã khóa.

### D-121 — Điều phối script và notebook cho một sự kiện Test

- Script mở lượt classical. Notebook dùng cùng danh tính sự kiện cho
  lượt neural. Lệnh tổng hợp kiểm receipt và SHA-256 của hai lượt rồi
  đọc dự đoán đã lưu. Mỗi lần thử dùng một receipt bắt đầu cố định.
- Script mặc định chỉ in kế hoạch. Notebook mặc định chạy dữ liệu giả.
  Lệnh preflight chỉ kiểm sự hiện diện của corpus Test. Các lượt thật
  kiểm hash corpus sau khi đã đủ điều kiện trước Test.
- Dùng cùng checkout và cùng thư mục sự kiện riêng tư có quyền ghi.
  Giữ registry, checkpoint, tham số, chỉ số và thứ tự gate đã đăng ký.
  [Quy trình](../docs/IMPLEMENTATION_PLAN.md#kiểm-tra-và-điều-phối-hai-lượt)
- Khi chuẩn bị R01/R08 ngày 09/12/2026, nhánh ghi nhận còn chờ biên nhận G4.
  Tiếp tục kiểm bằng trọng số nhỏ và review tự viết theo kế hoạch.
  Giữ bước chốt card, bundle chính thức và nghiệm thu sau G4.
  Sau khi G4 (PR #164) và E06 (PR #165) hoàn tất cùng ngày, nhánh đã đồng bộ
  `origin/main` (`108cbd7`), build bundle phát hành thật `M4 + I2` và kiểm
  parity CPU cùng Playwright offline tại local; đến R03/R04 sẽ build lại từ
  commit sạch có tag để chốt `bundle_id` triển khai cuối.
  [Hồ sơ kiểm R01/R08](release.md#chuẩn-bị-r01-và-r08).

### D-122 — Công bố learning curve theo fold cho báo cáo mô hình

- Ngày 10/12/2026, đề `docs/course/ml-model.pdf` yêu cầu learning curve
  Train/Validation theo epoch. Bản ghi fold của N03, N05 và N07 nằm trong
  `artifacts/` riêng tư.
- `scripts/export_learning_curves.py` chỉ chép `epoch`, `train_loss` và
  `stop_nll` của 27 lần chạy vào `reproducibility/metrics/learning_curves.json`.
  Lệnh kiểm SHA-256 của từng bản ghi và đối chiếu epoch tốt nhất, số epoch
  và macro-F1 từng fold với tệp CV công khai. Tệp không có dòng dữ liệu,
  nhãn hay dự đoán.
- Tệp này không thay đổi kết quả, lựa chọn hay mục đã đóng băng. Bản ghi
  fold không lưu accuracy hay macro-F1 theo epoch, nên báo cáo không có
  các đường cong đó cho M4 và M5.
  [Báo cáo mô hình](../docs/reports/model_report/README.md)

### D-123 — Chỉ nộp báo cáo tiếng Anh cho W01

- Ngày 10/12/2026, Huy xác nhận qua chat rằng nhóm không viết báo cáo cuối
  tiếng Việt theo dàn ý DELIVERABLES §4. Nhóm chỉ nộp báo cáo tiếng Anh.
- Báo cáo mô hình `docs/reports/model_report/02-model-report.pdf` (D-117)
  đáp ứng W01 (issue #148). PR #172 đã sửa lỗi nội dung. Huy và Minh đã duyệt
  Phụ lục B và nội dung chính ngày 10/12/2026 (PR #171 và PR #173).
- Báo cáo này theo cấu trúc của đề `docs/course/ml-model.pdf`, không theo
  dàn ý DELIVERABLES §4. Dàn ý §4 được giữ làm hồ sơ lịch sử và không còn
  áp dụng.
- Quyết định này không đổi W02, W03 và W04. Việc nộp bài vẫn thuộc W04
  (issue #151).

### D-124 — Sửa pin bảo mật cho image kế tiếp

- Kiểm toán ngày 10/12/2026 xác nhận `filelock==4.2.4` có 30 advisory
  trong lock phục vụ. Lock của image kế tiếp ghim `filelock==4.3.0`.
  [Bản phát hành filelock 4.3.0](https://pypi.org/project/filelock/4.3.0/)
- Các lock dùng cho nghiên cứu giữ bản đã ghi nhận. Hồ sơ của
  `release-1` tiếp tục mô tả image đã triển khai từ tag đó.
- Hai advisory áp dụng cho Transformers 5.5.0. Lock của image kế tiếp
  ghim Transformers 5.10.2. PyPI đánh dấu bản thử 5.10.0 là yanked.
  So sánh 5.5.0 và 5.10.2 trên CPU Windows và Linux/amd64 với cùng
  checkpoint và tokenizer cho kết quả giống nhau trên 19 review tự viết.
  Phép kiểm gồm token ID, logits M4 và I2, xác suất, trạng thái, bằng chứng
  và báo cáo sản phẩm. Quét lock phục vụ mới không tìm thấy advisory đã biết
  trong các gói được tra. Scanner bỏ qua wheel PyTorch `+cpu`.
  [PYSEC-2026-3929](https://osv.dev/vulnerability/PYSEC-2026-3929) ·
  [PYSEC-2026-4174](https://osv.dev/vulnerability/PYSEC-2026-4174) ·
  [Transformers 5.10.2](https://pypi.org/project/transformers/5.10.2/)

### D-125 — Bằng chứng phát hành gắn với đúng phiên bản

- Lần build bundle kế tiếp ghi hash của mã và tài nguyên web do Git theo
  dõi, script build và hai lock CPU. Lệnh stage xác minh tập hash trước khi
  tạo context. Hãy build bundle và stage image từ cùng checkout.
- Lệnh đo tải xác minh readiness, model card và bundle ID của các phản hồi
  thành công. Khi đo một phiên bản cụ thể, truyền bundle ID kỳ vọng.
- Runtime dùng một deadline cho worker và các bước xử lý của nó. Deadline
  bắt đầu khi worker có slot. Hàng chờ giữ giới hạn chờ riêng.
- Lượt E02 dùng biên nhận bắt đầu ghi một lần trước khi mở nhãn Dev.
  Biên nhận ở đường dẫn chuẩn của checkout, kể cả khi người gọi chọn đường
  dẫn xuất khác. Nếu lượt chạy gián đoạn, giữ lại biên nhận để đối chiếu.
- Hồ sơ kiểm toán và phạm vi xác minh nằm trong
  [Audit Ledger](reviews/workspace_audit_20261210.md).

### D-126 — Bổ sung biểu đồ reliability từ dự đoán G4 đã niêm phong

- ML_SPEC §8 yêu cầu biểu đồ Dev và Test. Báo cáo W01 đã duyệt có biểu đồ
  Dev. Biểu đồ bổ sung dùng dự đoán đã lưu của M4 và M5 seed 42.
- Lệnh đọc hai tệp dự đoán trong biên nhận G4 đã kiểm hash. Lệnh đối chiếu
  ECE-15 và số review với E03 trước khi tạo biểu đồ. Đầu ra gồm thống kê
  theo bin. Quy trình này không mở corpus, chạy mô hình hay ghi vào dữ
  liệu G4. Bản PDF W01 đã duyệt là bản dùng để nộp. Tiến độ nộp bài
  theo [checklist W04](../docs/submission_checklist.md#24-g5--đóng-gói-triển-khai-báo-cáo-và-nộp).

### D-127 — Gia cố runtime và niêm phong sau kiểm toán độc lập

- Khi hết hạn hoặc hủy yêu cầu, worker đang đợi executor không bắt đầu
  suy luận. Worker đã vào lời gọi native giữ slot đến khi lời gọi kết thúc.
  Khi startup bị hủy, ứng dụng đợi tác vụ đang chạy trước khi dọn tài nguyên.
- Luồng Tiki tính thời gian chờ slot vào deadline 25 giây và giữ timeout
  5 giây cho mỗi request upstream. Luồng này chỉ dùng ID review trong bộ nhớ
  để loại dòng trùng qua nhiều trang.
- Stage release đối chiếu manifest và byte bản sao với bundle vừa xác minh.
  R06 dùng đúng digest của image triển khai theo [checklist](../docs/submission_checklist.md).
- E06 chỉ cho thay thế aggregate replay cùng sự kiện và chuẩn bị đầu ra
  riêng tư được yêu cầu trước khi xuất bản. Các tệp G4, E06 đã công bố
  và PDF W01 giữ nguyên hash.

### D-128 — Vá phụ thuộc của candidate release-2

- Giữ base Python 3.11 trên Debian Bookworm theo digest đã ghim. So sánh
  kho package ký của Debian với image và ghim các bản vá Bookworm hiện
  có của util-linux, glibc, PAM, libzstd và zlib. Ghim bản Java 17 đã xác
  minh tương thích.
- Ghim wheel pip và setuptools từ PyPI bằng SHA-256. Setuptools tự build
  được `py_vncorenlp` theo pin hiện tại. Bỏ gói `wheel` và thư mục
  bootstrap `ensurepip` khỏi filesystem cuối. Kiểm cả nội dung trong các
  layer base với scan filesystem cuối.
- Giữ lock phục vụ, M4 + I2 và JAR đã freeze. Điều kiện chấp nhận rủi ro
  và bằng chứng gắn với từng image nằm trong
  [Security Remediation Checklist](reviews/workspace_audit_20261210.md#security-remediation-checklist).
  R06 của `release-1` vẫn cần đúng OCI digest đã triển khai.

### D-129 — VnCoreNLP riêng cho serving và điều kiện bảo mật release-2

- Phạm vi được Huy phê duyệt ngày 11/12/2026. Bản phát hành serving có thể dùng `vncorenlp-serving-v1` sau khi qua kiểm parity. Giữ nguyên JAR, cấu hình, mã tiền xử lý và các hash của nghiên cứu.
- Artifact serving giữ mã tách từ VnCoreNLP 1.2 và hai tài nguyên wseg theo D05. Đóng gói JAR riêng với Log4j 2 qua bridge và Guava đã vá. Ghim hash của JAR và từng dependency. Chỉ nạp trên đường serving qua bundle đã xác minh. [Nguồn và license](release/serving_segmenter_v1.json)
- Loại module test của Transformers và bytecode chứa credential ngay trong layer cài package. Giữ các bản vá D-128. Nghiệm thu theo digest local, gồm từng layer, filesystem cuối, dependency, parity và integrity. Nhóm duyệt rủi ro tồn dư và triển khai trong quyết định riêng.
- Ghim trường hệ tạo ZIP theo byte của JAR serving đã nghiệm thu. Giá trị mặc định của Python khác giữa Windows và Linux. Cố định trường này để tái lập đúng JAR trên hai nền tảng.
- PR #179 tích hợp phần triển khai D-128/D-129. [SYSTEM_SPEC §9.3](../docs/SYSTEM_SPEC.md#93-release-procedure-gate-g5) ghi điều kiện kiểm digest, duyệt rủi ro và chuẩn bị phương án phục hồi trước khi triển khai. Nhóm dùng [checklist duyệt rủi ro](reviews/workspace_audit_20261210.md#checklist-quyết-định-phát-hành) với đúng artifact phát hành và giữ các ngưỡng nghiệm thu đã đặc tả.

### D-130 — Đóng gói bàn giao cuối, hợp nhất PR #182, xác nhận nộp Model report và bàn giao `release-3` cho Minh

- **Ngày / chủ thể:** 18/12/2026 / Huy (chủ dự án) xác nhận kết thúc giai đoạn phát triển, hợp nhất nhánh tính năng vào `main`, xác nhận đã nộp `Model report` trên Moodle và phân công Minh phụ trách toàn bộ `release-3`.
- **Hợp nhất `main` (VERIFIED):** [PR #182](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/182) hợp nhất `feature/presentation-and-web-v2` (chứa checkpoint nghiệm thu kỹ thuật Prompt 8 `3b543ea7f0aefc509eeb1296b98a1176814c9120`) vào `main` tại `56a6ce42a0c19e9a4781b82f79eff1da749851ff` (`git diff 3b543ea..56a6ce4` rỗng; GitHub Actions `ci` run `50238970275` và `docs` run `50238970223` trên `main` đều xanh). Web Presentation (đủ 5 tệp bàn giao nguyên trạng tại `presentation/deliverables/`) và Web Application đã hoàn thành engineering verification. Toàn bộ `67/67` SHA-256 trong [freeze.md](freeze.md) và `72/72` tệp riêng tư G4 giữ nguyên.
- **Tình trạng nộp Moodle:** Huy xác nhận (`USER CONFIRMED`) đã nộp `Model report` (`docs/reports/model_report/02-model-report.pdf`, SHA-256 `1f647df8b96992b5334d37d2ae31565aeb174c3a700da392782f2282abd155b9`, không chỉnh sửa hay biên dịch lại) lên Moodle. Ngày giờ nộp, tên tệp trên Moodle, biên nhận và kết quả đánh giá chưa được cung cấp trong repo. Việc nộp `Model report` không đóng toàn bộ `W04`: ZIP mã nguồn, mô hình đã huấn luyện qua kênh riêng tư, slide bảo vệ, URL công khai, cùng `R07` (video demo dự phòng) và `W03` (diễn tập) tiếp tục giữ trạng thái mở.
- **Đóng gói mã nguồn (VERIFIED):** đã tạo và kiểm định `output/VietTrust-source.zip` (ngoài Git) bằng `git archive` từ đúng commit `main` `56a6ce42a0c19e9a4781b82f79eff1da749851ff` (`24.496.072` byte, SHA-256 `1f925b587225cc1d47b7cb01efd24233533e9d599f94031f9cb463d235ecfa0f`, `752` tệp, `zipfile -t` đạt, `67/67` hash freeze khớp, `0` dữ liệu riêng tư/trọng số/secret/cache; chưa tải lên Moodle).
- **Bàn giao `release-3` cho Minh:** bản production công khai trên Azure Container Apps hiện vẫn là **`release-2`** (`c506451`, `bundle_id = 2377ef1b19bb`, OCI index `sha256:71b74121...`); chưa có bằng chứng phát hành bản mới hơn. Minh phụ trách toàn bộ `release-3`: chốt bundle chính thức từ commit `main` sạch có tag, build/verify container Docker `linux/amd64`, hoàn tất cổng nghiệm thu (`R03–R06`, `R08`, D-128/D-129), triển khai Azure, smoke/load test, rollback readiness (giữ `release-2` hoặc cách ly ingress/`Stop` app; loại `release-1`) và cập nhật hồ sơ phát hành production. Bundle cục bộ `models/bundles/release-3-candidate` (`8091c5b08ba1`, `base_commit = 752b887`) tạo trước merge và chưa gắn tag, đồng thời `web/fonts/OFL-1.1.txt` chưa ghim `eol=lf` trong `.gitattributes` (checkout Windows tạo CRLF khác LF trong `source_sha256`), nên ứng viên này không mặc nhiên là `release-3` chính thức. [Hướng dẫn triển khai và bàn giao](../docs/WEB_DEPLOYMENT_VI.md#12-web-application-nâng-cấp-trên-main-và-bàn-giao-release-3-cho-minh) · [Hồ sơ phát hành](release.md)

### D-131 — Đính chính khoa học trước bảo vệ (Errata cho Presentation, `web/model.html` và ghi chú đính chính có truy vết cho `freeze.md` dòng 74)

- **Ngày / chủ thể:** 18/12/2026 / Huy phê duyệt phạm vi đính chính khoa học hẹp trước bảo vệ sau rà soát Defense Preparation và đối chiếu độc lập trên GitHub; không thay đổi thiết kế/bố cục, không huấn luyện lại, không chạy lại G4, không chỉnh sửa `02-model-report.pdf` đã nộp và không sửa bất kỳ tệp/hash đóng băng nào.
- **Đính chính có truy vết cho bản ghi đóng băng [freeze.md](freeze.md) (dòng 74, giữ nguyên `freeze.md` theo `AGENTS.md`):** dòng 74 của `reproducibility/freeze.md` ghi nhầm tóm tắt văn xuôi phần đầu phân lớp của `M4` là `Dropout(0,1) → Linear(768, 4)` (vốn là cấu trúc đầu của `I2` ReviewInsight). Cài đặt thực tế đã đóng băng từ trước G2 trong [neural.py](../src/reviewtrust/models/neural.py) (SHA-256 `ecd5ad23a35195e726ef36d2d37b50a7c13fb40c558d608b90d0daec5c8a2854`, đối chiếu [ML_SPEC §6.1](../docs/ML_SPEC.md), Slide 08 và báo cáo `02-model-report.pdf` đã nộp) là: `MaskedMeanPool -> Linear(768, 256) -> LayerNorm(256) -> GELU -> Dropout(0.2) -> Linear(256, 4)`, tổng **`135.196.676`** tham số, và `effective_batch_size = 16` ([e01_refit.json](metrics/e01_refit.json)). Theo quy tắc bảo toàn hồ sơ đóng băng, `reproducibility/freeze.md` và toàn bộ `67/67` SHA-256 cùng `72/72` tệp riêng tư G4 được giữ nguyên byte-by-byte; mục `D-131` này là ghi nhận đính chính chính thức. Đồng thời sửa lỗi ghi nhầm `batch hiệu dụng 32` → `16` tại Phụ lục G (`presentation/src/slides/AppendicesPart1.tsx`).
- **Đính chính lý do chính sách `display_only` của MatchGate (`D-113`, [ML_SPEC §17.7](../docs/ML_SPEC.md), [matchgate_dev_d113_20261208.json](metrics/matchgate_dev_d113_20261208.json)):** tại cổng N19 trên 5 sản phẩm Dev giữ lại (`78` mục), `Swap Recall = 5/13 = 38,46%` (**đạt** ngưỡng `>= 30%`, `13 >= 10`), nhưng tỷ lệ báo nhầm trên `gold-MATCH` là `FRR = 3/54 = 5,56%` (natural `2/37 = 5,41%`, swap `1/17 = 5,88%`, **không đạt** ngưỡng `<= 5%`), nên khóa `display_only`. Đã sửa diễn giải sai (`Recall Dev chưa đạt`) tại Slide 13 (`MainSlidesPart3.tsx`), Phụ lục M (`AppendicesPart2.tsx`), `defenseQa.ts` (`qa-13`), `slidesMeta.ts` (`s13`) và `web/model.html` (`#sub-matchgate`), phân biệt rõ cổng Dev N19 với kết quả độc lập Test E09 (`Natural FRR = 3/247 = 1,21%`, `Swap Recall = 23/89 = 25,84%`). Chính sách và hành vi runtime giữ nguyên.
- **Đính chính Slide 07 và đọc trực tiếp từ `EV` ([classical_cv.json](metrics/classical_cv.json), [backbone_screen.json](metrics/backbone_screen.json)):** loại bỏ 3 giá trị cổ điển hardcode sai (`M2w 68,60%`, `M1 66,44%`, `M3 51,74%`) tại `Slide07ModelSelection` (`MainSlidesPart2.tsx`), bổ sung xuất `matchgate.devPolicy`, `classicalCv[*].foldMean/foldSd`, `backboneScreen.totalFits` (`39`) và `architectureParams.effectiveBatchSize` (`16`) trong `scripts/export_presentation_evidence.py`, tách rõ hai nhóm giao thức trên Slide 07 (`Nhóm 1 cv3_row` seed 42: `M4 74,84% > M4-B 73,41% > M2w 71,58% > M4-V 69,87%`; `Nhóm 2 cv5_row` cổ điển tham chiếu: `M2w 72,33%`, `M1 67,33%`, `M3 51,52%`, `M0 21,19%`), ghi rõ Pooled OOF Macro-F1 (khác trung bình fold), selection bias trên Train CV, giới hạn đúng phạm vi `39 lượt fit` cho riêng sàng lọc N03 (3 Transformer), và tái tạo đủ 5 tệp bàn giao tại `presentation/deliverables/`.
- **Ảnh hưởng bàn giao `release-3` (Minh) và nguồn ZIP (`output/VietTrust-source.zip`):** theo `tracked_app_sources()` trong [packaging.py](../src/reviewtrust/serving/packaging.py), các thay đổi trong `presentation/**`, `reproducibility/decisions.md`, `CHANGELOG.md` và `scripts/export_presentation_evidence.py` **không** làm đổi `source_sha256` runtime, nhưng cập nhật `web/model.html` và `web/js/evidence-data.mjs` **có** làm đổi `source_sha256` runtime. Vì vậy Minh cần lấy commit `main` mới sau khi PR đính chính này được merge để build `release-3`, và `output/VietTrust-source.zip` (tạo từ `56a6ce4` theo `D-130`) cần được tạo lại từ commit `main` sau merge để bao gồm cả 5 bản xuất Presentation đã đính chính.

### D-132 — Xác minh độc lập `release-3` trên Azure và đồng bộ hồ sơ, slide bảo vệ

- **Ngày / chủ thể:** 20/12/2026 / Huy phê duyệt hợp nhất [PR #185](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/185) (`e69f934`), xác minh độc lập URL công khai `release-3` và đồng bộ toàn bộ hồ sơ phát hành cùng bộ slide bảo vệ sang `release-3`.
- **Xác minh độc lập công khai (VERIFIED):** tag `release-3` (`c445895d...` → `ebc7b59`) đã hiện diện trên `origin`. Kiểm tra trực tiếp bằng trình duyệt từ mạng phía Huy ngày 20/12/2026 trên `https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/` xác nhận: `/readyz` và `/api/v1/model` trả `200` với `bundle_id = 0f54d7e49fa0` (`M4` `T = 1,212031` + `I2` `τ = 0,5`, `product_import = false`, `relevance_mode = display_only`), đủ 4 header bảo mật, `/fonts/inter-latin-400-normal.woff2` trả `font/woff2`, `6/6` trang Web App v2 có `0` lỗi console và `0` lỗi mạng >= 400, mẫu 12 đánh giá trên `/` trả `200` (`18` `<mark>`), `POST /api/v1/analyze?include_trace=1` trả `200`, `POST /api/v1/explain` trả `200` với `explanation.status = "complete"` (`19/19` từ), và `/model.html` hiển thị đúng đính chính D-131 (`FRR = 5,56% (3/54)`). So sánh `c506451..ebc7b59` xác nhận `0` thay đổi trên `Dockerfile`, `pyproject.toml`, `requirements.lock`, `requirements-serving.lock`, `scripts/build_bundle.py` và `scripts/prepare_container.py`, nên `release-3` kế thừa phê duyệt song phương 8 nhóm rủi ro của `release-2` (17/12/2026).
- **Bảo toàn tuyệt đối `181/181` `source_sha256` phục vụ và `67/67` hash đóng băng:** theo [packaging.py](../src/reviewtrust/serving/packaging.py), mọi tệp trong `web/` đều bị băm vào `source_sha256` tạo ra `bundle_id`, nên theo tính chất điểm bất động mật mã, các tệp tĩnh trong `web/` (như `web/js/evidence-data.mjs`) không thể tự chứa `bundle_id` (`0f54d7e49fa0`) của chính bản dựng đó; toàn bộ UI sống đọc động `bundle_id` từ `/readyz` và `/api/v1/model`. Để không làm lệch `source_sha256` giữa `main` và container `release-3` đang chạy trên Azure, đợt đồng bộ này giữ nguyên byte-by-byte toàn bộ `src/reviewtrust/`, `web/`, `reproducibility/freeze.md` (`67/67` mục, `65` tệp duy nhất: `59` G2a/G2 + `6` G4), `72/72` tệp riêng tư G4 và `02-model-report.pdf`; bộ slide bảo vệ đọc số liệu `release-3` qua mô-đun riêng `presentation/src/data/release3.ts` được kiểm thử tự động khớp tuyệt đối với [release3_azure_acceptance.json](release/release3_azure_acceptance.json) và [release3_r05_load_test.json](release/release3_r05_load_test.json), sau đó tái tạo đủ 5 tệp bàn giao tại `presentation/deliverables/`.

