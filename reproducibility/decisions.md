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

### Pending entries (fill in when they happen)

- ROADMAP D08: commit hash of the UIT-ViSD4SA clone.
- ROADMAP D07: context-eligibility count `E(x)` after preprocessing.
- ROADMAP N02: measured epoch times and any budget cut.
- ROADMAP D12: ViSoBERT public-serving confirmation (or the fallback taken).
- ROADMAP N03 and N13: the selected ReviewGuard backbone `B*` and the I2 backbone, with their learning rates and screen tables.
- ROADMAP N10: M5 promotion decision with the numbers of ML_SPEC §7.4.
- ROADMAP N15: runtime ReviewInsight model choice (ML_SPEC §16.6).
- ROADMAP N19: MatchGate runtime mode (`active` or `display_only`) with the dev numbers of ML_SPEC §17.7.
- ROADMAP T01: instructor feedback on the proposal, and a written copy of the page-limit permission (D-19).
- ROADMAP D10: marketplace terms-of-use and robots check for VietTrust-Live and the product import (result, date, links).
