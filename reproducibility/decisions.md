# Decision log

Every decision that adds to, changes or interprets the specification is recorded here **before** it affects results. Never record a decision that was chosen by looking at Dev or Test results; if that happened, say so explicitly and treat the affected split as consumed (ML_SPEC §9).

Template for a new entry:

```markdown
### D-22 — <short title>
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
- Decision: add MatchGate `relevance_v1` (rule-based, no learned parameters, product-type list frozen at G2) on the product bucket; `MISMATCH` → new bucket `context_mismatch`, counted and shown, never evidence; `MATCH`/`UNCERTAIN` stay in the product bucket; runtime mode `active` only if the dev rule of ML_SPEC §17.7 passes, else `display_only`. Ground truth: a three-way `match_gold` label on the 386 VietTrust-Eval reviews and the VietTrust-Swap stress test (386 re-paired reviews, seed 2027). New RQ9, policies P1+R and P1+R*, exploratory end-to-end comparison; C4 stays the only pre-registered end-to-end comparison.
- Not adopted from the addendum: a separate train/dev/test relevance corpus and a trained pairwise model (C2) — no labelled pairs at scale and beyond the two-person budget (kept under "Later"); sending `UNCERTAIN` reviews out of the product bucket — generic reviews would be lost and the report starved.
- Alternatives considered: listed in PROJECT_SPEC §12 (D-22).
- Affects: PROJECT_SPEC §0, §3.4, §4, §5, §6.2–§6.3, §7, §12–§13; DATA_SPEC §14; ML_SPEC §9, §17; SYSTEM_SPEC §1–§5, §8; annotation guideline 3.1.0; proposal.
- Evidence: `reproducibility/INSIGHT_DATA_FACTS.json` (`viettrust_swap_*`), `docs/history/ADDENDUM_v3.1.0_VI.md`.

### Pending entries (fill in when they happen)

- ROADMAP D08: commit hash of the UIT-ViSD4SA clone.
- ROADMAP D07: context-eligibility count `E(x)` after preprocessing.
- ROADMAP N02: measured epoch times and any budget cut.
- ROADMAP N10: M5 promotion decision with the numbers of ML_SPEC §7.4.
- ROADMAP N15: runtime ReviewInsight model choice (ML_SPEC §16.6).
- ROADMAP N19: MatchGate runtime mode (`active` or `display_only`) with the dev numbers of ML_SPEC §17.7.
- ROADMAP T01: instructor feedback on the proposal.
