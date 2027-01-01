# VietTrust

> **New to the project (Vietnamese):** Read the [project overview](docs/PROJECT_GUIDE_VI.md).
> **Current status and evidence:** Read [PROJECT_STATUS.md](docs/PROJECT_STATUS.md) and the [submission checklist](docs/submission_checklist.md).

**Team:** Thái Quang Huy (24127177), Nguyễn Văn Minh (24127205), class 24KHMT2, FIT-HCMUS.
**Instructor:** TS. Bùi Tiến Lên.
**Repository:** `reviewtrust-vn`, Python package `reviewtrust`, specification contract `4.2.0`.

**VietTrust** is an end-to-end Machine Learning system for Vietnamese e-commerce product reviews. It turns the reviews of one product into an **evidence-backed product report**:

- Aspect-level strengths and weaknesses, each linked to supporting evidence reviews (minimum two supporting reviews per claim, maximum three displayed excerpts)
- Seller and delivery comments separated into a dedicated service section
- Spam, off-topic, and uncertain reviews set aside, counted, and inspectable rather than silently deleted.

VietTrust summarizes the submitted reviews. It does not score product quality, generate free-text LLM summaries, or certify whether a reviewer is truthful.

## Pipeline overview

The input is a product name, a category, an optional product description, and 1 to 100 reviews.

```text
product + reviews -> ReviewGuard (M4 runtime, PhoBERT-base, T = 1.212031)
                  -> routing_v1 -> ReviewInsight (I2 runtime, PhoBERT-base, 30 pairs)
                                -> MatchGate (relevance_v1, display_only)
                                -> aggregate_v1 (m_min = 2) -> product report
                     |- service bucket (SPAM-2) -> service section (SER&ACC)
                     |- flagged (SPAM-1, SPAM-3) / uncertain (MIXED_EVIDENCE) -> counted, collapsed
                     `- MatchGate mismatch -> reference warning flag (display_only)
```

- **ReviewGuard (core ML study):** Classifies each review into the four ViSpamReviews classes (`NO-SPAM`, `SPAM-1`, `SPAM-2`, `SPAM-3`) with one calibrated four-class distribution (`spam_probability = 1 - p_NO`). The study screens PhoBERT-base, ViSoBERT, and BamiBERT on frozen Train folds, then tests whether product context (`M5 ContextTrust`) generalizes beyond product memorization (RQ1).
- **ReviewInsight:** Detects 30 `ASPECT#POLARITY` pairs (10 UIT-ViSD4SA aspects across 3 polarities) and selects an evidence clause for each predicted pair.
- **Deterministic routing, MatchGate, and aggregation:** Versioned rule modules (`routing_v1`, `relevance_v1`, `aggregate_v1`) route reviews, flag likely wrong-product reviews, and build template-based claims.

## Key verified results (sealed G4 Test event, 2026-12-09)

All Test evaluations executed once on frozen artifacts (`reproducibility/freeze.md`, 67/67 tracked SHA-256 hashes verified) without tuning on Test. Runtime selection (`M4 + I2`, seed 42) was frozen before Test under [D-116](reproducibility/decisions.md#d-116--quyết-định-n10-chọn-reviewguard-runtime-là-m4--i2-không-promote-m5).

| Component / Comparison | Primary metric | Verified Test result | Source |
|---|---|---:|---|
| ReviewGuard `M0` (majority floor) | 4-class Macro-F1 / Accuracy | 21.17% / 73.45% | [`e03_guard_test.json`](reproducibility/metrics/e03_guard_test.json) |
| ReviewGuard `M2w` (best classical, Linear SVM) | 4-class Macro-F1 / Accuracy | 72.03% / 86.85% | [`e03_guard_test.json`](reproducibility/metrics/e03_guard_test.json) |
| ReviewGuard `M4` (selected runtime, PhoBERT-base, seed 42) | 4-class Macro-F1 / Accuracy | **77.18%** / **90.99%** | [`e03_guard_test.json`](reproducibility/metrics/e03_guard_test.json) |
| ReviewGuard `M5` (`ContextTrust`, RQ1 control, seed 42) | 4-class Macro-F1 / Accuracy | 75.58% / 90.74% | [`e03_guard_test.json`](reproducibility/metrics/e03_guard_test.json) |
| `C1` (`M4 - M2w`, paired product-cluster bootstrap) | Delta Macro-F1 (95% CI, Holm) | +5.15 pp `[+2.22; +8.03]`, `p_holm = 0.0020` | [`e04_guard_stats.json`](reproducibility/metrics/e04_guard_stats.json) |
| `C2` (`M5 - M4`, paired product-cluster bootstrap) | Delta Macro-F1 (95% CI, Holm) | -1.60 pp `[-3.51; -0.00]`, `p_holm = 0.0500` (not promoted) | [`e04_guard_stats.json`](reproducibility/metrics/e04_guard_stats.json) |
| Calibration (`M4`, `T = 1.212031` fitted once on Dev) | Test `ECE15_top` / NLL | 0.0356 -> 0.0112 / 0.2845 -> 0.2739 | [`e03_guard_test.json`](reproducibility/metrics/e03_guard_test.json) |
| ReviewInsight `I2` (selected runtime, PhoBERT-base, seed 42) | Pair micro-F1 (UIT Test / Eval test) | **84.11%** / **65.78%** | [`e07_insight_test.json`](reproducibility/metrics/e07_insight_test.json) |
| End-to-end `P1` vs `P0` (`C4`, intervals only, 30 test products) | Contamination / Pooled Precision | 13.74% -> **4.59%** (`[-15.02; -4.84]` pp) / 80.00% -> 84.21% | [`e08_endtoend_test.json`](reproducibility/metrics/e08_endtoend_test.json) |

For the complete 30-page English scientific model report, refer to [`docs/reports/model_report/02-model-report.pdf`](docs/reports/model_report/02-model-report.pdf) ([model report README](docs/reports/model_report/README.md)). For the post-Test error analysis, refer to [`docs/reports/E06_ERROR_ANALYSIS_VI.md`](docs/reports/E06_ERROR_ANALYSIS_VI.md).

## Running the products

### Public cloud deployment (`release-3`)

The official `release-3` container (Web App v2 + D-131 errata, built from `main` commit `ebc7b59` / annotated tag `release-3`, `bundle_id = 0f54d7e49fa0`, `M4 + I2`, HTTPS-only, `VIETTRUST_ENABLE_PRODUCT_IMPORT = 0`, with `release-2` `2377ef1b19bb` retained in ACR as approved rollback) is deployed on Azure Container Apps:

- Public URL: [https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/](https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io/)
- Verification and operational runbook: [WEB_DEPLOYMENT_VI.md](docs/WEB_DEPLOYMENT_VI.md) and [release.md](reproducibility/release.md#phát-hành-g5--release-3-18122026).

### Local Web Application (Windows, `M4 + I2`, upgraded UI merged on `main`)

The upgraded Web Application (`web/`, including the Editorial Paper & Forest Ink design system, the 5-tab AI Explorer Studio at `/explore.html`, and the 8-chapter Research Reader at `/model.html`) completed engineering verification (PR #182, PR #184) and is deployed as `release-3` (`bundle_id = 0f54d7e49fa0`, commit `ebc7b59`) on Azure Container Apps. Running locally requires Python 3.11 (`.venv`), Java 17, and a verified local `M4 + I2` release bundle (default `models/bundles/release-2-final-20261211/` or `models/bundles/release-3/`). Run from the repository root in Command Prompt:

```bat
OPEN-WEB-APP.cmd
```

Wait 15 to 20 seconds for `/readyz` warm-up, then open `http://127.0.0.1:8000/`. Available pages: `/` (Product Report), `/review.html` (Single Review + Word Occlusion), `/batch.html` (CSV Batch), `/explore.html` (Execution Trace & Interactive Math Lab), `/model.html` (Model Card & G4 Research Results), `/about.html` (About & Limitations), and `/docs` (OpenAPI).

### Local Web Presentation (Final Defense Edition)

From `presentation\` in Command Prompt:

```bat
OPEN-PRESENTATION.cmd
```

Or open the standalone offline HTML file directly without Node or Internet: `presentation/deliverables/VietTrust-Presentation-Offline.html` (embeds `Inter`, `JetBrains Mono`, and self-hosted `KaTeX` math fonts with structured MathML accessibility and verbatim SIL OFL 1.1 and MIT notices, plus seamless 3-level keyboard navigation across 2D Masked Mean Pooling, synthetic 3D Softmax Attention, Group CV morph, and Temperature Scaling). Static submission exports (34-page PDF, 34-slide rasterized PPTX with 3-layer SSOT-timed speaker notes totaling `820s` for `15p` and `1,285s` for `Full`, 17-page technical appendix PDF `A-Q`, and 51-page combined PDF) plus route-aware 3-level adaptive delivery (`5p: 12/290s`, `10p: 20/560s`, `15p: 38/820s`, `20p: 43/1,120s`, `Full: 46/1,285s`) live in `presentation/deliverables/` and `outputs/defense-prep/`. For shortcuts and reproducible `npm ci` rebuild commands, refer to [presentation/README.md](presentation/README.md).

## Development setup and verification

1. Install Python 3.11 dependencies from the pinned lockfile:

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock -e ".[ml,serve,dev,eda]" --only-binary=:all: --no-binary=py-vncorenlp
```

For local NVIDIA CUDA training (`.venv-gpu`, `torch==2.15.0+cu132`), follow [LOCAL_GPU_VI.md](docs/LOCAL_GPU_VI.md). For private datasets, source hashes, and frozen fold manifests, follow [data/README.md](data/README.md) and [PREPROCESSING_VI.md](docs/PREPROCESSING_VI.md).

2. Run standard verification checks from the repository root:

```bat
.venv\Scripts\ruff.exe check .
.venv\Scripts\mypy.exe src
.venv\Scripts\pytest.exe -q -m "not data and not java and not slow and not network"
.venv\Scripts\python.exe -I scripts\validate_docs.py .
node --test tests\web\*.test.mjs
```

## Documentation map

| Document | Role and audience |
|---|---|
| [`docs/PROJECT_GUIDE_VI.md`](docs/PROJECT_GUIDE_VI.md) | End-to-end conceptual guide in Vietnamese (problem, pipeline, terms, golden rules) |
| [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) | Canonical tracked implementation state, verification evidence, and open work |
| [`docs/submission_checklist.md`](docs/submission_checklist.md) | Final submission deliverables, gate checklist, and pre-submission checks |
| [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) | Contract `4.2.0`: scope, research questions, user-facing routing and claim semantics |
| [`docs/DATA_SPEC.md`](docs/DATA_SPEC.md) | Authoritative data facts, SHA-256 fingerprints, splits, leakage, and preprocessing |
| [`docs/ML_SPEC.md`](docs/ML_SPEC.md) | Authoritative ML protocol: model ladders, CV, calibration, Test, and statistics |
| [`docs/SYSTEM_SPEC.md`](docs/SYSTEM_SPEC.md) | Authoritative runtime contract: API, fixtures, UX, security, and budgets |
| [`docs/DELIVERABLES.md`](docs/DELIVERABLES.md) | Course rubric, required submission items, slide outline, demo script, defense Q&A |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) & [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Task ownership, done criteria, module interfaces, and freeze/Test runbooks |
| [`docs/WEB_DEPLOYMENT_VI.md`](docs/WEB_DEPLOYMENT_VI.md) | Canonical guide for local Web App, `M4 + I2` bundle build, Docker, and Azure deployment |
| [`docs/LOCAL_GPU_VI.md`](docs/LOCAL_GPU_VI.md) & [`docs/PREPROCESSING_VI.md`](docs/PREPROCESSING_VI.md) | CUDA/Kaggle training environments and D05 preprocessing + VnCoreNLP cache |
| [`docs/annotation/HUONG_DAN_GAN_NHAN.md`](docs/annotation/HUONG_DAN_GAN_NHAN.md) | VietTrust-Eval / Swap / Live annotation guideline (with tooling in [CONG_CU_GAN_NHAN.md](docs/annotation/CONG_CU_GAN_NHAN.md)) |
| [`docs/data/DATASET_CARDS.md`](docs/data/DATASET_CARDS.md) & [`docs/REFERENCES.md`](docs/REFERENCES.md) | Dataset cards and verified citation ledger |
| [`docs/reports/model_report/README.md`](docs/reports/model_report/README.md) & [`docs/reports/data_report/README.md`](docs/reports/data_report/README.md) | English Model report (`02-model-report.pdf`) and Data report (`VietTrust_Data_Report.pdf`) |
| [`docs/reports/E06_ERROR_ANALYSIS_VI.md`](docs/reports/E06_ERROR_ANALYSIS_VI.md) & [`docs/reports/M1_CASE_STUDY_VI.md`](docs/reports/M1_CASE_STUDY_VI.md) | Post-Test error analysis (E06) and consolidated M1 case/weight study (D-78 to D-83) |
| [`presentation/README.md`](presentation/README.md) | Final Defense Web Presentation launcher, shortcuts, build, and 5 deliverables |
| [`reproducibility/README.md`](reproducibility/README.md) | Public aggregate metrics, [`freeze.md`](reproducibility/freeze.md), [`decisions.md`](reproducibility/decisions.md), [`release.md`](reproducibility/release.md) |
| [`AGENTS.md`](AGENTS.md) & [`CONTRIBUTING.md`](CONTRIBUTING.md) | Coding-agent contract and Git collaboration workflow |

## Repository layout

```text
reviewtrust-vn/
|- README.md  AGENTS.md  CONTRIBUTING.md  CHANGELOG.md  OPEN-WEB-APP.cmd
|- .github/                 # CI workflows (ruff, mypy, pytest, web tests, presentation build/test, validate_docs)
|- src/reviewtrust/         # Core package: data, text, features, models, training, evaluation, explain, insight, aggregation, product, serving
|- web/                     # Static Vietnamese Web App (6 HTML pages, strict CSP, self-hosted OFL fonts + license, ES modules)
|- presentation/            # React/Vite Web Presentation, offline/PDF/PPTX exporters, and 5 deliverables
|- configs/                 # Versioned YAML configs (frozen backbones, lexicon, MatchGate, serving, robustness)
|- scripts/                 # Data verification, training/eval runners, bundle builder, presentation evidence exporter, validate_docs
|- tests/                   # Python unit/API/parity/trace tests and Node web tests
|- notebooks/               # Clean-output Train EDA and Kaggle training/Test notebooks
|- docs/                    # Specifications, guides, annotation guidelines, proposal, course briefs, reports, writing policy, history
|- reproducibility/         # Frozen facts JSON, fold hashes, freeze manifest, decisions, aggregate metrics, release records
|- data/  models/           # Git-ignored private datasets, annotations, and model bundles (README only in Git)
`- Dockerfile  pyproject.toml  requirements.lock  requirements-cuda.lock  requirements-serving.lock
```

## Scientific warnings and limitations

- ReviewGuard predicts labels defined by the ViSpamReviews annotation guideline (inter-annotator Cohen's κ = 0.68). Predictions are review-triage aids, not proof of intent, truthfulness, or fraud. `SPAM-2` comments can be genuine buyer feedback about seller or delivery quality.
- `SPAM-1` has small support (211 Train, 17 Dev, 54 Test rows). One Test example shifts `SPAM-1` recall by 1.85 percentage points.
- Product overlap between ViSpamReviews splits is 99.3% on Test. Context gains must be evaluated under product-group CV and shuffled-description controls, not row CV alone.
- ReviewInsight (`I2`) learns from smartphone feedback (UIT-ViSD4SA). Its performance drops under marketplace domain shift (84.11% -> 65.78% pair micro-F1) and is unvalidated outside "Điện Thoai - Máy Tính".
- MatchGate (`relevance_v1`) runs in `display_only` mode as a deterministic reading aid. It does not change spam labels, and VietTrust-Swap is a controlled stress test rather than a measure of real-world wrong-product frequency.
- End-to-end `C4` evaluations on 30 VietTrust-Eval test products report point estimates and 95% product-cluster bootstrap intervals only (no hypothesis testing). A confidence interval containing zero is not proof of equivalence.
- Research datasets, human annotations, per-row predictions, and fine-tuned weights are kept outside Git and never redistributed publicly.

For full change history, refer to [CHANGELOG.md](CHANGELOG.md).
