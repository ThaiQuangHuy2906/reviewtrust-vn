# VietTrust

> **Mới vào dự án? Đọc [`docs/PROJECT_GUIDE_VI.md`](docs/PROJECT_GUIDE_VI.md) trước** — hướng dẫn tiếng Việt giải thích toàn bộ dự án từ đầu đến cuối. Việc cần làm theo từng tuần nằm ở [`docs/ROADMAP.md`](docs/ROADMAP.md); quy trình làm việc nhóm ở [`CONTRIBUTING.md`](CONTRIBUTING.md).

**Team:** Thái Quang Huy (24127177), Nguyễn Văn Minh (24127205) — 24KHMT2, FIT-HCMUS · **Instructor:** TS. Bùi Tiến Lên · **Repository:** `reviewtrust-vn` (package `reviewtrust`)

**Version:** `4.2.0` · **Contract date:** 2026-10-23 · **Status updated:** 2026-11-10. Huy completed his Week-5 scope. Week-6 local work now includes evaluation utilities, aggregate Train EDA, classical CV and neural runners. The evaluation samples, Live sets, unlabeled Extra pools and frozen fold hashes retain their recorded versions.

We archived the early pipeline in `archive/pre-rollback-e13f25d` on 2026-10-26. The team rebuilt D02, the annotation tools, D03 loaders and D04 fold reconstruction. D05 was merged through PR #89 at `51359d9`, with passing merge CI. Huy rebuilt its private cache to the registered hash. Refer to the [Week-6 checklist](reproducibility/week6/README.md) for current local evidence and the [D05 handoff](reproducibility/d05/README.md) for its earlier snapshots.

The Week-5 work was merged into `main` through [PR #85](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/85), at commit `b2e53a4`. Its [delivery record](reproducibility/week5/delivery.json) retains the checked commits and CI runs. The Week-6 classical study uses Train only. Huy's exported notebooks record a completed M4/PhoBERT smoke fold and all five N02 timing jobs on Kaggle CUDA. D-75 retains the Target budget against his reported quotas. The B04 M1 API passes local synthetic and real-bundle checks. Group acceptance, the web application and deployment remain pending. Refer to [the current status and evidence](docs/PROJECT_STATUS.md) before choosing the next task.

Both annotators completed the 50-comment calibration sample and met the registered F1 threshold. The [agreement report](reproducibility/agreement.md) records aggregate results. Huy confirmed that both annotators discussed their differences, completing A03. His A04 workbook has been imported and validated: 84 aspect records, 168 match records and 10 product-type records. Minh's independent pass, dev agreement and adjudication remain pending.

**ReviewInsight update:** Minh's B07/B08 work was merged through [PR #90](https://github.com/ThaiQuangHuy2906/reviewtrust-vn/pull/90) on 2026-11-09, with passing test and documentation checks. IB/I0/I1 pair micro-F1 on UIT Dev is 0.242120 / 0.601036 / 0.711554. The [file index](reproducibility/insight/README.md) lists code, configuration and results. Huy's branch integrates this work under D-77. Group gates, Test and deployment remain pending.

The [collaboration workflow](CONTRIBUTING.md#2-nhánh-và-commit) is branch → scoped change → checks → pull request → authorized merge. CI continues to report test results. GitHub administration and required-check configuration are optional under D-63.

**VietTrust** is an end-to-end Machine Learning project. It turns the reviews of one product on a Vietnamese e-commerce site into an **evidence-backed product report**:

- Strengths and weaknesses for each aspect, each with links to the reviews that state it
- Service comments in a different section
- Spam and off-topic reviews set aside: counted, not silently deleted.

VietTrust summarizes the submitted reviews. It does not certify the product or detect liars.

## The pipeline in one paragraph

The input is a product name, a category, an optional description and a maximum of 100 reviews. The pipeline has these parts:

- **ReviewGuard** (the core ML study) puts each review into one of the four ViSpamReviews types: `NO-SPAM`, `SPAM-1` (fake/misleading), `SPAM-2` (only about brand, seller or delivery) or `SPAM-3` (not a review). It gives one calibrated distribution for each review. Its primary idea is to read each review **together with its product context**. The proposed model **ContextTrust** (M5) also reads the product description and category. The project tests if this context really helps or only lets the model memorize products (RQ1). A screen of PhoBERT-base, ViSoBERT and BamiBERT with the same folds selects the backbone.
- A deterministic **router** sends each review to the product, service, flagged or uncertain bucket.
- **ReviewInsight** finds which of ten aspects (battery, screen, price, design, …) each kept review is about, and with which polarity. It also selects the clause that states this aspect and polarity.
- **MatchGate**, a rule-based product-match check, sets aside product-bucket reviews that clearly concern a different product (for example, a "4K screen" review on an earphone page). A fluent wrong-product review does not always have a spam label.
- The **aggregator** keeps a strength or a weakness only when a minimum of two reviews state it. It attaches a maximum of three evidence reviews to each strength or weakness.

The same models also serve a single-review check (probabilities, word attributions) and a CSV batch for moderators.

```text
product + reviews → ReviewGuard (M4 / M5 ContextTrust) → routing_v1 → ReviewInsight (I0–I2) → MatchGate (relevance_v1) → aggregate_v1 → product report
                                                        ├─ service bucket → service section
                                                        ├─ flagged / uncertain → counted, shown collapsed
                                                        └─ (after MatchGate) context_mismatch → counted, shown collapsed
```

## How the design targets every rubric item

The grade depends on how the team executes this plan. The table shows what each rubric item will be judged on.

| Rubric item (weight) | What VietTrust must deliver |
|---|---|
| Scientific report (30%) | Seven course steps, five research questions in three scope tiers, evidence-based audits of two corpora, pre-registered comparisons with a fixed testing plan, error analysis, a three-tier evaluation (guard, aspects, end-to-end summary with an oracle and a random-filter control) and an out-of-time check on recent reviews |
| Code & model (30%) | Reproducible `src/` package, frozen fold manifests, ReviewGuard ladder M0–M5 (with the M1c control and a three-backbone screen), final model compared with each baseline and the published numbers, ReviewInsight ladder I0–I2 with a majority baseline, 386 double-annotated in-domain reviews plus 386 swap pairs and a small recent review set the team collects itself, imbalance study, calibration, tests and a saved model bundle |
| Web application (30%) | Product report dashboard with evidence, import of a product page through the marketplace's public API, single-review check with explanations, FastAPI REST API with OpenAPI docs, Vietnamese UI, one Docker image deployed publicly |
| Creativity (10%) | Evidence-backed summary with product/service separation and no trust score, guard-versus-oracle summary study, product-match gate with a swap stress test, context model tested against **product memorization**, copy-paste signal, `MIXED_EVIDENCE` UX, no-diacritics robustness |

## Findings that shape the design (verified 2026-10-17 and 2026-10-18)

1. **The spam data is downloadable.** The GitHub repository of the ViSpamReviews authors contains the v1, v2-raw and v2-preprocessed files (commit `01a965c`).
2. **The paper's benchmark is the preprocessed subset**: 14,284 / 1,589 / 3,963 = 19,836 rows. The raw v2 files have 19,870 rows. Preprocessing removed 34 stopword-only reviews. The Train counts of the paper for NO-SPAM/SPAM-3 (10,490/2,480) are different from the counts of the artifact (10,507/2,463).
3. **The published scores are standard macro-F1.** The code of the authors calls `sklearn.metrics.f1_score(average="macro")`. Thus, 71.56 (review-only) and 73.49 (+description) are directly comparable with the metric of this project. But these scores come from a single seed with Dev-based early stopping.
4. **Products repeat across splits.** 99.3% of Test rows belong to a product that also occurs in Train. Product descriptions are almost one-to-one with products. A context model can get a good score if it remembers products. Thus, product-group cross-validation is necessary.
5. **ViSpamReviews has no aspect labels, and the two Vietnamese aspect corpora overlap.** UIT-ViSD4SA (11,122 smartphone comments, 35,396 labeled spans) trains ReviewInsight. UIT-ViSFD contains 10,093 of those texts. But only 5,398 of them have a copy in the split with the same name. Thus, a mix of the two corpora leaks test texts. The project does not use UIT-ViSFD.
6. **An in-domain check is necessary.** UIT-ViSD4SA is smartphone feedback from one retailer. VietTrust analyzes marketplace reviews. VietTrust-Eval adds aspect labels to all 386 Train reviews of 40 sampled "Điện Thoai - Máy Tính" products. These reviews also have ViSpamReviews spam labels, so they are an oracle for the end-to-end study. A three-way product-match label and VietTrust-Swap test the product-match gate. VietTrust-Swap pairs each review again with a different product of its subset (seed 2027).
7. **Some products share one description.** A Tiki boilerplate text describes 19 products. Thus, product-group cross-validation puts products that share a description into one group (1,637 groups for 1,684 Train products). Without these groups, the same description occurs in the training rows and in the scoring rows of a description-reading model.
8. **A stronger backbone than PhoBERT is likely available.** With its own protocol, the ViSoBERT paper (EMNLP 2023) reports a four-class macro-F1 on ViSpamReviews of 79.06 for ViSoBERT and 76.18 for PhoBERT-base. ViSoBERT is pre-trained on Vietnamese social-media text. BamiBERT (2026) reports 78.20. Thus, VietTrust screens the three backbones on its own folds before it builds M5.
9. **Free Hugging Face Docker Spaces are not available for new accounts.** Since 2026, a paid plan is necessary to create Docker or Gradio Spaces (official docs). Thus, the default deployment target is a portable container on Google Cloud Run.

For details and evidence, refer to [DATA_SPEC](docs/DATA_SPEC.md), [REFERENCES](docs/REFERENCES.md), [reproducibility/DATA_FACTS.json](reproducibility/DATA_FACTS.json), [reproducibility/INSIGHT_DATA_FACTS.json](reproducibility/INSIGHT_DATA_FACTS.json) and the Vietnamese audit of the previous design ([docs/history/REVIEW_v2.0.0_VI.md](docs/history/REVIEW_v2.0.0_VI.md)).

## Documentation map

For the local annotation tools and the UI verification procedure, use [the A02 guide](docs/annotation/CONG_CU_GAN_NHAN.md).
For Huy's Windows setup, use [the Vietnamese Label Studio quick-start guide (VS Code + CMD)](docs/annotation/CHAY_LABEL_STUDIO_VI.md).

| File | Purpose / authority |
|---|---|
| [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) | Current implementation status, local evidence, remaining work and gate limits after Huy's Week 5 |
| [`docs/PROJECT_GUIDE_VI.md`](docs/PROJECT_GUIDE_VI.md) | **Start here.** End-to-end guide in Vietnamese: what the project does, each phase, key concepts, golden rules |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Task checklist by milestone with owners and done criteria (Vietnamese) |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Step-by-step implementation plan for weeks 4–14 (Vietnamese): module interfaces, files, tests, commands, prompts for AI coding tools, freeze/Test/release runbooks, decision points. It does not override the specs |
| [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) | Names, problem, users, research questions, scope, routing and claim semantics, milestones, decisions, definition of done |
| [`docs/DATA_SPEC.md`](docs/DATA_SPEC.md) | Facts, with their checks, for ViSpamReviews, UIT-ViSD4SA and VietTrust-Eval. Schema, splits, leakage, preprocessing, annotation, rights — **controls data facts** |
| [`docs/data/`](docs/data/DATASET_CARDS.md) | Dataset cards of each dataset and pool (`DATASET_CARDS.md`) and the data-upgrade report in Vietnamese (`DATA_UPGRADE_VI.md`: audit, source ledger, collection, EDA, reproduction, defense Q&A) |
| [`docs/ML_SPEC.md`](docs/ML_SPEC.md) | Metrics, the two model ladders, cross-validation, imbalance, calibration, Test protocol, end-to-end evaluation, statistics, explanation — **controls ML protocol** |
| [`docs/SYSTEM_SPEC.md`](docs/SYSTEM_SPEC.md) | API (with the product report), UX, architecture, security, testing, deployment — **controls runtime behavior** |
| [`docs/DELIVERABLES.md`](docs/DELIVERABLES.md) | The five submission items, report and slide outlines, demo script, rubric checklist (Vietnamese) |
| [`docs/REFERENCES.md`](docs/REFERENCES.md) | Sources and the verification ledger |
| [`docs/proposal/`](docs/proposal/README.md) | Week-3 project proposal in Vietnamese and English: LaTeX source (FIT-HCMUS template) and PDFs |
| [`docs/course/course_requirements.pdf`](docs/course/course_requirements.pdf) | Course brief from the instructor |
| [`docs/annotation/`](docs/annotation/HUONG_DAN_GAN_NHAN.md) | VietTrust-Eval annotation guideline (Vietnamese): aspects, polarities, spans, product match, swap pass, blind procedure, file format |
| [`docs/history/`](docs/history/MERGE_v3.0.0_VI.md) | How the team merged the VietTrust idea in v3.0.0, how the team integrated the product-match addendum in v3.1.0 ([ADDENDUM_v3.1.0_VI.md](docs/history/ADDENDUM_v3.1.0_VI.md)), the audit of v1.3.0 and the v2.0.0 changes (Vietnamese) |
| [`docs/writing/`](docs/writing/STE_POLICY_VI.md) | Writing policy for English text, from ASD-STE100 Issue 9 (Vietnamese): scope, rules with page numbers, project terminology (`IT_TERMINOLOGY.md`) and the audit record (`STE_AUDIT.md`) |
| [`AGENTS.md`](AGENTS.md) | Implementation contract for coding agents (Claude Code, Codex and others read it automatically) |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Team workflow: branches, commits, pull requests, data rules |
| [`reproducibility/`](reproducibility/README.md) | Dataset facts with SHA-256 (`DATA_FACTS.json`, `INSIGHT_DATA_FACTS.json`, `LIVE*_FACTS.json`, `*_EXTRA_V1_FACTS.json`), data audit, frozen fold hashes (`folds.md`), `decisions.md` (decision log). Subsequently, the run index and aggregate metrics |
| [`scripts/`](scripts/data_facts.py) | Current tools include facts checks, backbone checks, temporary fold reconstruction and annotation export/import. `collect_live.py` records the Live-v1 rule. Earlier collectors, audits and EDA scripts remain archived. `validate_docs.py` checks the documents |

Reading order for humans: PROJECT_GUIDE_VI → PROJECT → DATA → ML → SYSTEM → DELIVERABLES → ROADMAP → IMPLEMENTATION_PLAN. Reading order for agents: AGENTS → PROJECT → DATA → ML → SYSTEM.

## Model ladders

**ReviewGuard** (four-class spam classification, ViSpamReviews):

| ID | Model | Role |
|---|---|---|
| M0 | Always `NO-SPAM` | Sanity floor |
| M1 | TF-IDF (word + char) + Logistic Regression | Interpretable classical baseline |
| M2 | TF-IDF (word + char) + Linear SVM | Strong classical baseline |
| M3 | Handcrafted review features + LightGBM | Non-linear feature baseline |
| M1c | M1 + copy-paste signal + category | Cheap context control |
| M4 | Review-only encoder on the backbone chosen by a screen of PhoBERT-base, ViSoBERT and BamiBERT | Neural baseline, runtime fallback without a description |
| M5 | ContextTrust: the same backbone as review encoder + frozen, cached description windows + category + copy-paste signal | Proposed context-aware model — the primary ML contribution |
| R1 | Published PhoBERT recipe of the authors on their preprocessed text | Reproduction check (Extension tier) |

**ReviewInsight** (aspect × sentiment on UIT-ViSD4SA, in-domain test on VietTrust-Eval):

| ID | Model | Role |
|---|---|---|
| I0 | Aspect and polarity lexicon mined from Train spans + negation rules, for each clause | Transparent floor |
| I1 | TF-IDF (word + char) + 30 one-vs-rest Logistic Regressions | Classical baseline |
| I2 | Encoder multi-label head (30 sigmoids), with a backbone selected from the same three on UIT-ViSD4SA Dev | Neural model |

## Technology decisions

Python 3.11 · PyTorch · Hugging Face Transformers · scikit-learn · LightGBM · `vinai/phobert-base` (MIT), `uitnlp/visobert`, `Qualcomm-AI-Research/BamiBERT` (research and educational use) · VnCoreNLP RDRSegmenter through `py_vncorenlp` (Java, used by PhoBERT and the TF-IDF word branch) · FastAPI + static HTML/CSS/JS (no build step) · one Docker image · training on Kaggle GPU notebooks · deployment on Google Cloud Run (alternatives in SYSTEM_SPEC §9).

## Repository layout

```text
reviewtrust-vn/
├── README.md  AGENTS.md  CONTRIBUTING.md  CHANGELOG.md
├── .github/                 # CI (Ruff, mypy, unit tests, documentation) and pull-request template
├── docs/                    # specification, guide, roadmap, plan; data/ (dataset cards, data report), annotation/, proposal/, course/, history/, writing/
├── configs/                 # live/ (Live rules), data/ (Extra pool rules), text/ (informal lexicon)
├── scripts/                 # facts, backbone checks, make_folds, annotation export/import, docs checks, Live-v1 rule
├── reproducibility/         # facts, audit, fold hashes, decisions.md (public, aggregate only)
├── data/  models/           # git-ignored working areas (README only in Git)
├── src/reviewtrust/         # data, text, evaluation, classical/neural models and training utilities
├── tests/                  # synthetic tests and private-data checks for implemented modules
├── pyproject.toml  requirements.lock  requirements-kaggle.txt
└── (to be created)          # web/, production bundles — see SYSTEM_SPEC §1.1
```

## Quick start

```bash
git clone <this-repo> && cd reviewtrust-vn
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install pandas==3.0.5 numpy==2.4.6 scikit-learn==1.9.1 scipy==1.17.1   # Python 3.11; versions that produced the facts files
git clone -c core.autocrlf=false https://github.com/sonlam1102/vispamdetection.git data/raw/vispamdetection
git -C data/raw/vispamdetection checkout 01a965c7dc67a1059153d2cfc26b681fc8b9cfb4
git clone -c core.autocrlf=false https://github.com/kimkim00/UIT-ViSD4SA.git data/raw/UIT-ViSD4SA
git -C data/raw/UIT-ViSD4SA checkout 0a503883101dd6ead3c55a4c4a3e382d35981c6a
python -X utf8 -I scripts/data_facts.py data/raw/vispamdetection data/DATA_FACTS.check.json # must equal reproducibility/DATA_FACTS.json
curl -L -o data/raw/UIT-ViSFD.zip https://raw.githubusercontent.com/LuongPhan/UIT-ViSFD/main/UIT-ViSFD.zip   # only for the overlap check (DATA_SPEC §13.3)
python -X utf8 -I scripts/insight_data_facts.py data/raw/UIT-ViSD4SA data/INSIGHT_DATA_FACTS.check.json \
    --visfd data/raw/UIT-ViSFD.zip --vispam data/raw/vispamdetection \
    --eval-manifest data/manifests/viettrust_eval.json \
    --swap-manifest data/manifests/viettrust_swap.json \
    --anchor-manifest data/manifests/viettrust_anchor.json                          # must match reproducibility/INSIGHT_DATA_FACTS.json
python -I scripts/validate_docs.py .                                                  # documentation checks
```

Then, refer to [the current status](docs/PROJECT_STATUS.md) and [ROADMAP](docs/ROADMAP.md). The fold manifests are frozen. On a new machine, do step 4 of [data/README.md](data/README.md). The remaining tasks include:

- Complete Minh's independent A04 pass, then calculate dev agreement and adjudicate disagreements. Huy's SV1 pass is complete; retain the independent originals.
- Complete the shared B06 report and confirm its submission.
- Complete Minh's first UI and Cloud Run deployment, then verify G0/G1 before the later stages. The B04 M1 API passes local checks; B07/B08 baselines are merged through PR #90.
- Complete D07 in Week 6 or Week 7, as the schedule permits.
- Run later experiments and annotation passes only after their specified gates.

For the course milestones, refer to PROJECT_SPEC §10.

Before you close a task or start another task or week, follow the [documentation review and synchronization rules](AGENTS.md#before-finishing-any-task).

## Run the local B04 M1 API on PowerShell

Install the `serve` dependencies and keep the private M1 handoff outside Git. From the repository root, start one uvicorn process:

```powershell
$env:VIETTRUST_BUNDLE = (Resolve-Path "models/m1_c_none_d82").Path
.venv\Scripts\python.exe -m uvicorn --factory reviewtrust.serving.app:create_app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers --log-config configs/serving/logging_v1.yaml
```

Use another PowerShell terminal to check the four routes. The example review is team-written:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
Invoke-RestMethod http://127.0.0.1:8000/readyz
Invoke-RestMethod http://127.0.0.1:8000/api/v1/model
Invoke-WebRequest http://127.0.0.1:8000/docs | Select-Object StatusCode
$body = @{review_text = "Pin dùng ổn, giao hàng nhanh."} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/analyze -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
```

Press `Ctrl+C` in the server terminal to stop uvicorn. Restart the server after changing its bundle. The current local model is C_none (`model_id=M1_experimental`, `bundle_id=e5ca048cedfb`). It remains uncalibrated and has no Test result.

Without `VIETTRUST_BUNDLE`, [model_v1.yaml](configs/serving/model_v1.yaml) selects C_none. An existing environment value overrides that default. To compare the original M1, set the variable to `models/baseline_m1_week6` and restart. A failed selection does not load another model. The [model directory guide](models/README.md) describes the private artifacts.

This is not the final M4/M5 runtime or a G5 release bundle. The [B04 handoff](reproducibility/b04/README.md) gives the verified smoke command and current limits.

The command disables access logs and proxy headers. The YAML configuration enables safe request metadata logs. Graceful shutdown waits for active native workers. A permanently stuck Java worker requires process termination by the operator or host. Refer to [D-79](reproducibility/decisions.md#d-79--close-b04-cancellation-and-local-server-logging-gaps).

## Warnings that must survive into the report

- ReviewGuard predictions use the label definitions of the ViSpamReviews annotation guideline (inter-annotator Cohen's κ = 0.68 for the four-class task). They are not proof of intent, truthfulness or fraud. `SPAM-2` reviews can be honest.
- SPAM-1 has only 211 Train, 17 Dev and 54 Test examples (and 4 in VietTrust-Eval). One Test example changes SPAM-1 recall by 1.85 points.
- A context gain measured only on the official split can be product memorization. Claim it only if product-group evaluation also shows the gain.
- ReviewInsight learns from smartphone feedback. In categories other than "Điện Thoai - Máy Tính", its output is not validated. The report shows this limit.
- A MatchGate "other product" flag is a rule-based reading aid, not a spam label or proof of fraud. VietTrust-Swap results are a controlled stress test, not a measure of how frequently wrong-product reviews occur.
- A product report summarizes the submitted reviews. It is not a quality test of the product, and it shows no trust or product score.
- The datasets are for research use. We do not commit raw rows or annotations. We do not redistribute them or put them in the public image.

For the changes, refer to [CHANGELOG.md](CHANGELOG.md).
