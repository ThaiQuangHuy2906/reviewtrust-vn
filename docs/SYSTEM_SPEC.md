# VietTrust — System Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Evidence status:** design; only the data layer of `src/reviewtrust/` (loaders, fold manifests, audits, collectors, annotation I/O) exists; no serving or web code yet (status updated 2026-10-25).

This file controls runtime, API, UI, testing and deployment behaviour.

## 1. Architecture

```text
Browser (static HTML/CSS/JS, Vietnamese UI)
   │  fetch() JSON / multipart
   ▼
FastAPI app (one container, one process, uvicorn)
   ├── /                 static files (no build step, no CDN)
   ├── /api/v1/*         REST API, OpenAPI docs at /docs
   ├── InferenceService  (ReviewGuard, loaded once at startup)
   │     preprocess (project_light_v1)
   │     → Segmenter (VnCoreNLP RDRSegmenter, in-process JVM, guarded by a lock; used when the shipped backbone is PhoBERT and by the I1 word branch)
   │     → Model choice: context mode iff M5 is in the bundle and E(x) holds; else review-only
   │     → M4 or M5 (PyTorch, CPU, eval mode, no grad)
   │     → temperature scaling → decision state
   │     → DescriptionWindowCache (LRU, 1,024 entries ≈ 12 KB each, in memory only, keyed by SHA-256 of description + versions)
   ├── InsightService    (ReviewInsight runtime model I0, I1 or I2; clauses_v1; threshold τ)
   └── ProductReportService
         validate product + reviews → ReviewGuard on every review (one model for the whole request)
         → routing_v1 (PROJECT_SPEC §6.2) → ReviewInsight on product and service buckets
         → MatchGate relevance_v1 on the product bucket (PROJECT_SPEC §6.2; active or display_only)
         → aggregate_v1 (PROJECT_SPEC §6.3) → report
```

One request is answered by exactly one ReviewGuard probability source. A failure in M5 returns an error; it never silently falls back to M4. A product report is computed completely or not at all; there are no partial reports.

### 1.1 Repository layout

```text
reviewtrust-vn/
├── README.md  AGENTS.md  CONTRIBUTING.md  CHANGELOG.md
├── .github/                 # CI workflows, pull-request template
├── docs/                    # specification, PROJECT_GUIDE_VI, ROADMAP, IMPLEMENTATION_PLAN; data/ (dataset cards, data report), figures/ (EDA), annotation/, proposal/, course/, history/
├── src/reviewtrust/
│   ├── data/                # loading and hash checks, schema map, product groups, manifests and folds, quality and duplicate audits, Live and Extra collectors (access guard, robots rules), annotation I/O (present)
│   ├── text/                # normalization, informal lexicon, copy signal (present); segmentation, windows
│   ├── features/            # TF-IDF, handcrafted features
│   ├── models/              # classical, M4, M5, losses
│   ├── training/            # CV runner, final refit, run registry
│   ├── evaluation/          # metrics, calibration, bootstrap, reports
│   ├── explain/             # occlusion, coefficients
│   ├── insight/             # I0 lexicon rules, I1, I2, clause segmentation, evidence selection
│   ├── aggregation/         # routing_v1, relevance_v1 (MatchGate), aggregate_v1, report warnings
│   ├── product/             # product report schema and orchestration
│   └── serving/             # FastAPI app, schemas, bundle loader, rate limit
├── web/                     # index.html (product report), review.html, batch.html, model.html, about.html, css/, js/, vendor/, templates/
├── configs/                 # YAML per experiment, frozen; insight/lexicon_v1.yaml; relevance/product_types_v1.yaml; present: annotation.yaml, live/ (Live rules), data/ (Extra pool rules), text/ (informal lexicon)
├── notebooks/               # Kaggle notebooks that only call src/
├── scripts/                 # present: data_facts, insight_data_facts, make_folds, data_audit, candidate_pools, eda_train, diagnostic_cv, build_informal_lexicon, collect_live(_v2), extra_pool, shopee_extra, annotation_export/import, agreement, validate_docs; planned: presegment, build_bundle, smoke_test
├── tests/                   # unit (present), api, e2e
├── reproducibility/         # present: DATA_FACTS.json, INSIGHT_DATA_FACTS.json, LIVE*_FACTS.json, *_EXTRA_V1_FACTS.json, DATA_AUDIT.json, CANDIDATE_POOLS.json, diagnostics/, folds.md, decisions.md; later agreement, runs, metrics, freeze, release
├── docs/annotation/         # VietTrust-Eval annotation guideline (present)
├── Dockerfile  pyproject.toml  requirements.lock
└── data/ models/            # git-ignored
```

Notebooks contain no logic that the app depends on; everything reusable lives in `src/` with type hints, docstrings and tests.

## 2. Model bundle

A bundle is an immutable directory with `manifest.json` listing SHA-256 for every file:

- `review_only/` (M4 weights as `safetensors`, head config) — mandatory;
- `context/` (M5 trainable weights, category vocabulary) — only if promoted (ML_SPEC §7.4);
- `insight/` — the runtime ReviewInsight model (ML_SPEC §16.6): I2 weights as `safetensors` with head config, or I1 as `vocabulary.json` plus `.npy` arrays (IDF, coefficients, intercepts; loaded with `allow_pickle=False`), or I0's `lexicon_v1.yaml`; plus `insight.json` (model ID, threshold `τ`, `clauses_v1`, aspect names in Vietnamese);
- `aggregation.json`: `routing_v1`, `relevance_v1` with its mode (`active` or `display_only`, ML_SPEC §17.7) and the hash of `product_types_v1.yaml` (bundled), `aggregate_v1`, `m_min = 2`, supported category list;
- tokenizer files and backbone revision ID;
- segmenter jar and model files with their hashes and VnCoreNLP version;
- `calibration.json` per model: `T`, `applied`, Dev NLL before/after;
- `labels.json` (fixed order), `preprocess.json` (`project_light_v1`, window policy `L=254, K=4`);
- `card.json`: dataset hashes, fold manifest hashes, backbone of each shipped model with its Hugging Face ID, revision and licence, seed 42, `final_epochs`, loss, Test metrics, limitations.

`bundle_id` = first 12 hex characters of the SHA-256 of `manifest.json`. The UI footer and every response show it. The app loads only the bundle baked into the image; no request can choose a path or upload a model. Weights load with `safetensors`; never unpickle untrusted files.

## 3. API

Base path `/api/v1`. All JSON is UTF-8. Interactive documentation at `/docs` (FastAPI OpenAPI) — part of the "API integration" evidence for the rubric.

### 3.1 `POST /api/v1/analyze`

Request (Pydantic model with `extra="forbid"`, strict types):

```json
{
  "review_text": "Shop giao hàng nhanh, đóng gói cẩn thận",
  "product_description": null,
  "product_category": null
}
```

| Field | Rule |
|---|---|
| `review_text` | Required string; 1–3,000 Unicode code points after `project_light_v1` steps 1–3; must contain at least one non-special token of the backbone |
| `product_description` | Optional string or null; ≤ 20,000 code points |
| `product_category` | Optional string or null; ≤ 100 code points; unknown values map to `UNK` |

Request body ≤ 256 KiB (above the field limits even when every character is sent as a `\u` escape), checked before parsing. Unknown fields, wrong types, duplicate JSON keys and non-UTF-8 bodies are rejected. Limits count code points, not bytes or UTF-16 units.

Response (illustrative values, not model results):

```json
{
  "request_id": "6f1c2a9e-3b7d-4c55-9a51-0d2f7e8b1c44",
  "bundle_id": "a1b2c3d4e5f6",
  "model_id": "M4",
  "inference_mode": "review_only",
  "calibration": {"applied": true, "temperature": 1.37},
  "prediction": {
    "label": "SPAM-2",
    "label_vi": "Chỉ nói về thương hiệu/người bán/giao hàng",
    "decision_state": "SPAM_TOP",
    "probabilities": {"NO-SPAM": 0.21, "SPAM-1": 0.03, "SPAM-2": 0.71, "SPAM-3": 0.05},
    "spam_probability": 0.79
  },
  "diagnostics": {
    "review_tokens": 12,
    "review_truncated": false,
    "description_windows_total": null,
    "description_windows_used": null,
    "description_token_coverage": null
  },
  "warnings": ["CONTEXT_MISSING"],
  "timing_ms": 84
}
```

Probabilities are returned at full float precision; the UI rounds for display.

### 3.2 `POST /api/v1/explain`

Same request schema. Returns every field of the `analyze` response plus an `explanation` object:

```json
{
  "explanation": {
    "status": "complete",
    "method": "word_mask_occlusion_v1",
    "target": "SPAM-2",
    "baseline_probability": 0.71,
    "display_text": "Shop giao_hàng nhanh , đóng_gói cẩn_thận",
    "evaluated_words": 6,
    "eligible_words": 6,
    "top_positive": [{"word_index": 1, "word": "giao_hàng", "delta": 0.18}],
    "top_negative": []
  }
}
```

`status` is `complete`, `partial` (more than 128 words; counts shown) or `unavailable` (with `reason`, for example `TIMEOUT`). The prediction stays valid when the explanation is unavailable. `word_index` is the zero-based position in the whitespace-split `display_text`; for PhoBERT, underscores join the syllables of one segmented word and the UI renders them as spaces; for raw-text backbones a word is a whitespace token. An underscore typed by the user cannot be told apart from a segmentation join in this view; this is a documented display limitation, not an error. For `MIXED_EVIDENCE` the target is `ANY-SPAM`. The endpoint has a stricter rate limit.

### 3.3 Model choice and warnings

| Situation | Model | Warning |
|---|---|---|
| No description supplied | M4 | `CONTEXT_MISSING` |
| Description supplied but no content token after preprocessing | M4 | `CONTEXT_UNUSABLE_AFTER_PREPROCESSING` |
| Description usable, M5 not in bundle | M4 | `CONTEXT_MODEL_NOT_DEPLOYED` |
| Description usable, M5 in bundle | M5 | — (plus `DESCRIPTION_PARTIALLY_COVERED` if `J > K`) |
| Category missing or unseen (M5) | M5 | `CATEGORY_UNKNOWN` |
| Review truncated | any | `REVIEW_TRUNCATED` |

Product reports use the same table once per request (the product's description and category apply to every review) and add the report warnings of PROJECT_SPEC §6.3.

### 3.4 `POST /api/v1/batch`

Synchronous by design (D-10): stateless hosts may run several instances and lose in-memory jobs.

- `multipart/form-data`, field `file`, CSV UTF-8 (optional BOM), comma delimiter, RFC 4180 quoting; ≤ 1 MiB and ≤ 200 data rows.
- Columns: `review_text` required; `product_description`, `product_category`, `row_id` optional. Unknown or duplicate headers → 422. Blank lines are skipped and counted.
- Each row gets either a prediction or a structured error; valid rows are processed even if others fail. Row order is preserved; `row_number` starts at 1.
- Descriptions repeated across rows are encoded once (window cache).
- No explanations in batch mode.
- `Accept: application/json` (default) returns rows plus a summary faceted by `inference_mode`; `Accept: text/csv` returns a CSV of `row_number, row_id, label, decision_state, p_no_spam, p_spam_1, p_spam_2, p_spam_3, spam_probability, inference_mode, warnings, error_code`. Review text is not echoed. Any user-controlled string written to CSV (`row_id`) is prefixed with `'` if it starts with `=`, `+`, `-`, `@`, tab, carriage return or their full-width forms; numeric columns stay numeric.

### 3.5 Other endpoints

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/product/import` | Product-page import (§3.6, flag) |
| `GET /api/v1/model` | Bundle ID, model IDs (ReviewGuard and ReviewInsight), modes, label and aspect definitions (vi/en), preprocessing and window policy, calibration status per model, routing, MatchGate (version and mode) and aggregation versions and `m_min`, Test metrics with supports (ReviewGuard, ReviewInsight, end-to-end), limits, rate limits |
| `GET /healthz` | Liveness: 200 while the process runs |
| `GET /readyz` | Readiness: 200 only after bundle hashes verified, segmenter and models warmed up with a fixed synthetic input; otherwise 503 |

### 3.6 External integration: product-page import (Target tier; feature flag, on only after the terms check)

`POST /api/v1/product/import` with `{"product_url": "..."}` reads, through the marketplace's public product and review interface, the product's name, category and description and at most 50 of its most recent text reviews, and returns them in the request shape of §3.8 so the page can run the report without manual pasting. This is the app's integration with an external API (course brief, step 6).

Enable it only after the terms-of-use and robots check of DATA_SPEC §15.2 is recorded in `reproducibility/decisions.md`. Otherwise, the flag stays off and the endpoint returns 404. The import obeys these rules:

- Allow-listed hosts only
- Parsed product ID only (no arbitrary URL fetch)
- HTTPS
- 5-second timeout per call
- Response size cap
- No cookies or credentials
- At most 1 import per IP per 10 seconds and 1 upstream request per second
- Reviewer names, IDs, avatars and images dropped on arrival
- Phone numbers, emails and URLs in review text masked
- Nothing stored beyond the response
- Clear UI notice that the reviews come from the marketplace and are not verified.

Errors: 400 `UNSUPPORTED_URL`, 502 `LOOKUP_FAILED`, 504 `TIMEOUT`. If the flag is off or the import fails, the user pastes reviews or uploads a CSV.

### 3.7 Errors

Every error body: `{"request_id", "code", "message" (Vietnamese, safe), "retryable"}`. No stack traces, no echo of submitted text.

| HTTP | Codes (examples) |
|---|---|
| 400 | `MALFORMED_JSON`, `MALFORMED_CSV` |
| 413 | `PAYLOAD_TOO_LARGE`, `TOO_MANY_ROWS` |
| 415 | `UNSUPPORTED_MEDIA_TYPE` |
| 422 | `UNKNOWN_FIELD`, `INVALID_TYPE`, `EMPTY_REVIEW`, `TEXT_TOO_LONG`, `BAD_HEADER` |
| 429 | `RATE_LIMITED` (with `Retry-After`) |
| 503 | `NOT_READY` |
| 504 | `TIMEOUT` |
| 500 | `INFERENCE_FAILED` (non-finite logits or probabilities, model error) |
| 502 | `LOOKUP_FAILED` (product-page import only; the analysis endpoints never depend on it) |

Product report codes: 413 `TOO_MANY_REVIEWS`; 422 `DUPLICATE_REVIEW_ID`, `BAD_REVIEW_ID`, `NO_VALID_REVIEW`; per-review `EMPTY_REVIEW` and `TEXT_TOO_LONG` are listed in the report's `errors` instead of failing the request.

### 3.8 `POST /api/v1/product/analyze`

The primary endpoint: one product and its reviews in, one product report out. Request (`extra="forbid"`, strict types):

```json
{
  "product": {
    "name": "Tai nghe Bluetooth XYZ",
    "category": "Điện Tử",
    "description": "Chống ồn chủ động, pin tối đa 30 giờ, sạc USB-C"
  },
  "reviews": [
    {"review_id": "r1", "text": "Đeo êm, chống ồn tốt nhưng micro hơi nhỏ."},
    {"review_id": "r2", "text": "Pin trâu, dùng vài ngày mới sạc."},
    {"review_id": "r3", "text": "Shop giao nhanh, đóng gói cẩn thận."},
    {"review_id": "r4", "text": "Màn hình 4K rất nét, màu chuẩn."}
  ]
}
```

| Field | Rule |
|---|---|
| `product` | Required object; `name` ≤ 300, `category` ≤ 100 (unknown → `UNK`), `description` ≤ 20,000 code points; each optional or null |
| `reviews` | 1–100 items; more → 413 `TOO_MANY_REVIEWS` |
| `reviews[].text` | Same rules as `review_text` in §3.1; an invalid item is reported in `errors` and excluded; no valid item → 422 `NO_VALID_REVIEW` |
| `reviews[].review_id` | Optional; 1–64 characters of `[A-Za-z0-9._-]` (else 422 `BAD_REVIEW_ID`); unique (else 422 `DUPLICATE_REVIEW_ID`); either every item has one or none has (mixing → 422 `BAD_REVIEW_ID`); when none has, they are generated as `r1, r2, …` by position |

Body ≤ 1 MiB, checked before parsing (else 413 `PAYLOAD_TOO_LARGE`); total review text ≤ 100,000 code points (else 413 `PAYLOAD_TOO_LARGE`). The web page can also read a CSV (`review_text` and optional `review_id` columns) in the browser and send the same JSON; there is no second upload endpoint.

Response (illustrative values, not model results):

```json
{
  "request_id": "0b7c9a52-8f61-4d0e-9f3a-2d6c1e4b7a90",
  "bundle_id": "a1b2c3d4e5f6",
  "versions": {"guard_model_id": "M4", "inference_mode": "review_only", "insight_model_id": "I1",
               "routing": "routing_v1", "relevance": "relevance_v1", "relevance_mode": "active",
               "aggregation": "aggregate_v1", "m_min": 2},
  "product": {"name": "Tai nghe Bluetooth XYZ", "category": "Điện Tử"},
  "counts": {"submitted": 4, "valid": 4, "product": 2, "service": 1, "flagged": 0, "uncertain": 0,
             "context_mismatch": 1, "no_aspect_evidence": 0},
  "guard_classes": {"NO-SPAM": 3, "SPAM-1": 0, "SPAM-2": 1, "SPAM-3": 0},
  "strengths": [],
  "weaknesses": [],
  "aspects": [
    {"aspect": "BATTERY", "aspect_vi": "Pin", "positive": 1, "neutral": 0, "negative": 0, "support": 1},
    {"aspect": "FEATURES", "aspect_vi": "Tính năng", "positive": 1, "neutral": 0, "negative": 1, "support": 1}
  ],
  "service": {"reviews": 1, "ser_acc_positive": 1, "ser_acc_negative": 0, "strengths": [], "weaknesses": []},
  "reviews": [
    {"review_id": "r1", "bucket": "product", "label": "NO-SPAM", "decision_state": "NO_SPAM_TOP",
     "spam_probability": 0.09,
     "match": {"status": "MATCH", "reason": "COMPATIBLE_ASPECT", "evidence": "chống ồn tốt"},
     "pairs": [{"pair": "FEATURES#POSITIVE", "score": 0.71, "clause": "chống ồn tốt"},
               {"pair": "FEATURES#NEGATIVE", "score": 0.64, "clause": "nhưng micro hơi nhỏ."}]},
    {"review_id": "r2", "bucket": "product", "label": "NO-SPAM", "decision_state": "NO_SPAM_TOP",
     "spam_probability": 0.05,
     "match": {"status": "MATCH", "reason": "COMPATIBLE_ASPECT", "evidence": "Pin trâu"},
     "pairs": [{"pair": "BATTERY#POSITIVE", "score": 0.93, "clause": "Pin trâu"}]},
    {"review_id": "r3", "bucket": "service", "label": "SPAM-2", "decision_state": "SPAM_TOP",
     "spam_probability": 0.88, "match": null,
     "pairs": [{"pair": "SER&ACC#POSITIVE", "score": 0.90, "clause": "Shop giao nhanh"}]},
    {"review_id": "r4", "bucket": "context_mismatch", "label": "NO-SPAM", "decision_state": "NO_SPAM_TOP",
     "spam_probability": 0.12,
     "match": {"status": "MISMATCH", "reason": "INCOMPATIBLE_ASPECT", "evidence": "Màn hình 4K rất nét"},
     "pairs": [{"pair": "SCREEN#POSITIVE", "score": 0.95, "clause": "Màn hình 4K rất nét"}]}
  ],
  "errors": [],
  "warnings": ["CONTEXT_MODEL_NOT_DEPLOYED", "FEW_USABLE_REVIEWS", "NO_CLAIMS",
               "ASPECT_MODEL_UNVALIDATED_CATEGORY"],
  "timing_ms": 2140
}
```

`match` is MatchGate's result for reviews that reached the product step (`null` for service, flagged and uncertain reviews): `status` (`MATCH`, `MISMATCH`, `UNCERTAIN`, `NOT_CHECKED`), `reason` (`TYPE_MENTIONED`, `COMPATIBLE_ASPECT`, `OTHER_PRODUCT_TYPE`, `INCOMPATIBLE_ASPECT`, `NO_SIGNAL`, `PRODUCT_TYPE_UNKNOWN`) and `evidence` (the matched term or clause, or null). In `display_only` mode statuses are shown but no review moves to `context_mismatch`. In the example the earphones type has no `SCREEN` among its aspects, so r4 is set aside although its spam label is `NO-SPAM`; its pairs never reach the aspect table.

`service` holds the service-bucket size, the `SER&ACC` positive/negative counts over `product ∪ service`, and the service claims. A claim object in `strengths`, `weaknesses` or `service.strengths`/`service.weaknesses` has the form `{"aspect", "aspect_vi", "polarity", "count", "support", "mixed", "warnings", "evidence": [{"review_id", "clause", "score"}]}` with at most three evidence items (PROJECT_SPEC §6.3). Evidence clauses are substrings of the submitted reviews, returned only to the caller, never logged. Every review appears once in `reviews` with its bucket, so the UI can show why it was or was not used. In the example every count stays below `m_min = 2`, hence `NO_CLAIMS`. `score` is the ReviewInsight probability (I1, I2) or 1 (I0). The per-review probabilities are the same calibrated values as `/analyze`; word explanations are not computed here (use `/explain` on one review).

Two kinds of explanation exist and must never be confused in the UI: **word attributions** (`/explain`) say which words moved ReviewGuard's prediction; **evidence clauses** (product report) say which review text supports a strength or weakness.

## 4. Probability invariants and acceptance fixtures

Invariants checked on every response before it is sent: four finite probabilities in [0, 1]; `|Σp − 1| ≤ 1e-6`; `spam_probability = 1 − p_NO`; `label = argmax(p)` with ties to the first label in `[NO-SPAM, SPAM-1, SPAM-2, SPAM-3]`; `decision_state` per PROJECT_SPEC §6. A violation returns 500 `INFERENCE_FAILED`, never a repaired distribution.

Synthetic fixtures (order NO, S1, S2, S3):

| p | label | q | state |
|---|---|---|---|
| [0.60, 0.10, 0.15, 0.15] | NO-SPAM | 0.40 | `NO_SPAM_TOP` |
| [0.50, 0.20, 0.20, 0.10] | NO-SPAM | 0.50 | `NO_SPAM_TOP` |
| [0.40, 0.25, 0.20, 0.15] | NO-SPAM | 0.60 | `MIXED_EVIDENCE` |
| [0.25, 0.25, 0.25, 0.25] | NO-SPAM (tie) | 0.75 | `MIXED_EVIDENCE` |
| [0.18, 0.08, 0.61, 0.13] | SPAM-2 | 0.82 | `SPAM_TOP` |
| [0.30, 0.30, 0.20, 0.20] | NO-SPAM (tie) | 0.70 | `MIXED_EVIDENCE` |

Report invariants checked before sending: bucket counts sum to `valid`; `valid + len(errors) = submitted`; every claim has `count ≥ m_min` and exactly `min(count, 3)` evidence items, all from the right bucket (product claims: `product`; service claims: `product` or `service`); no `flagged`, `uncertain` or `context_mismatch` review is evidence; a `context_mismatch` review has `match.status = MISMATCH` and `decision_state = NO_SPAM_TOP`; `support ≥ count`; a violation returns 500 `INFERENCE_FAILED`.

Aggregation fixtures (`aggregate_v1`, `m_min = 2`; pairs abbreviated `ASPECT#POLARITY`). `scripts/validate_docs.py` recomputes the claims in their display order, the mixed badges, `LOW_SUPPORT` and the report warnings; evidence selection and the percentage rule are covered by the unit tests (§8):

```json
{
  "aggregation_fixtures": [
    {"id": "A1",
     "reviews": [{"bucket": "product", "pairs": ["BATTERY#POSITIVE"]},
                 {"bucket": "product", "pairs": ["BATTERY#POSITIVE", "CAMERA#NEGATIVE"]},
                 {"bucket": "product", "pairs": ["BATTERY#NEGATIVE"]}],
     "expected": {"strengths": ["BATTERY"], "weaknesses": [], "mixed": [], "service": [],
                  "low_support": ["BATTERY#POSITIVE"], "warnings": ["FEW_USABLE_REVIEWS"]}},
    {"id": "A2",
     "reviews": [{"bucket": "product", "pairs": ["BATTERY#POSITIVE"]},
                 {"bucket": "product", "pairs": ["BATTERY#POSITIVE"]},
                 {"bucket": "product", "pairs": ["BATTERY#NEGATIVE"]},
                 {"bucket": "product", "pairs": ["BATTERY#NEGATIVE", "GENERAL#POSITIVE"]},
                 {"bucket": "product", "pairs": []}],
     "expected": {"strengths": ["BATTERY"], "weaknesses": ["BATTERY"], "mixed": ["BATTERY"], "service": [],
                  "low_support": ["BATTERY#POSITIVE", "BATTERY#NEGATIVE"], "warnings": []}},
    {"id": "A3",
     "reviews": [{"bucket": "product", "pairs": ["SER&ACC#POSITIVE"]},
                 {"bucket": "product", "pairs": ["SER&ACC#POSITIVE", "PRICE#POSITIVE"]},
                 {"bucket": "service", "pairs": ["SER&ACC#POSITIVE"]},
                 {"bucket": "flagged", "pairs": ["PRICE#POSITIVE"]},
                 {"bucket": "flagged", "pairs": []},
                 {"bucket": "flagged", "pairs": []},
                 {"bucket": "uncertain", "pairs": ["PRICE#POSITIVE"]}],
     "expected": {"strengths": [], "weaknesses": [], "mixed": [], "service": ["SER&ACC#POSITIVE"],
                  "low_support": ["SER&ACC#POSITIVE"], "warnings": ["FEW_USABLE_REVIEWS", "HIGH_FILTER_SHARE", "NO_CLAIMS"]}},
    {"id": "A4",
     "reviews": [{"bucket": "product", "pairs": ["PRICE#NEUTRAL"]},
                 {"bucket": "product", "pairs": ["PRICE#NEUTRAL"]},
                 {"bucket": "product", "pairs": ["PRICE#NEUTRAL", "DESIGN#POSITIVE"]},
                 {"bucket": "product", "pairs": ["DESIGN#POSITIVE"]},
                 {"bucket": "product", "pairs": ["DESIGN#POSITIVE"]},
                 {"bucket": "product", "pairs": ["DESIGN#POSITIVE"]},
                 {"bucket": "product", "pairs": ["DESIGN#POSITIVE"]}],
     "expected": {"strengths": ["DESIGN"], "weaknesses": [], "mixed": [], "service": [],
                  "low_support": [], "warnings": []}},
    {"id": "A5",
     "reviews": [{"bucket": "product", "pairs": ["BATTERY#POSITIVE"]},
                 {"bucket": "product", "pairs": ["BATTERY#POSITIVE"]},
                 {"bucket": "context_mismatch", "pairs": ["SCREEN#POSITIVE"]},
                 {"bucket": "context_mismatch", "pairs": ["SCREEN#POSITIVE"]},
                 {"bucket": "context_mismatch", "pairs": ["SCREEN#POSITIVE", "BATTERY#NEGATIVE"]}],
     "expected": {"strengths": ["BATTERY"], "weaknesses": [], "mixed": [], "service": [],
                  "low_support": ["BATTERY#POSITIVE"], "warnings": ["FEW_USABLE_REVIEWS", "HIGH_FILTER_SHARE"]}}
  ]
}
```

MatchGate fixtures (`relevance_v1`, PROJECT_SPEC §6.2) use a toy type list, not the real `product_types_v1.yaml`; `aspects` are ReviewInsight's predicted aspects with a flag saying whether the evidence clause contains a `lexicon_v1` term of that aspect. `scripts/validate_docs.py` recomputes every status and reason:

```json
{
  "relevance_fixtures": {
    "types": {
      "earphones": {"terms": ["tai nghe", "earbuds"], "may_name": ["phone", "charger"],
                    "aspects": ["FEATURES", "BATTERY", "PERFORMANCE", "DESIGN", "PRICE", "GENERAL", "SER&ACC"]},
      "phone": {"terms": ["điện thoại", "iphone"], "may_name": ["phone_case", "earphones", "charger"],
                "aspects": ["SCREEN", "CAMERA", "FEATURES", "BATTERY", "PERFORMANCE", "STORAGE", "DESIGN", "PRICE", "GENERAL", "SER&ACC"]},
      "phone_case": {"terms": ["ốp lưng", "ốp"], "may_name": ["phone"],
                     "aspects": ["DESIGN", "PRICE", "GENERAL", "SER&ACC"]},
      "charger": {"terms": ["củ sạc"], "may_name": ["phone", "earphones", "laptop"],
                  "aspects": ["FEATURES", "PERFORMANCE", "DESIGN", "PRICE", "GENERAL", "SER&ACC"]},
      "laptop": {"terms": ["laptop"], "may_name": ["charger"],
                 "aspects": ["SCREEN", "CAMERA", "FEATURES", "BATTERY", "PERFORMANCE", "STORAGE", "DESIGN", "PRICE", "GENERAL", "SER&ACC"]}
    },
    "cases": [
      {"id": "G1", "product_name": "Tai nghe Bluetooth XYZ", "review": "Tai nghe đeo êm",
       "aspects": [{"aspect": "DESIGN", "lexicon_term": true}], "expected": ["MATCH", "TYPE_MENTIONED"]},
      {"id": "G2", "product_name": "Tai nghe Bluetooth XYZ", "review": "Màn hình 4K rất nét",
       "aspects": [{"aspect": "SCREEN", "lexicon_term": true}], "expected": ["MISMATCH", "INCOMPATIBLE_ASPECT"]},
      {"id": "G3", "product_name": "Ốp lưng iPhone 12", "review": "Vừa khít iphone, ốp đẹp",
       "aspects": [{"aspect": "DESIGN", "lexicon_term": true}], "expected": ["MATCH", "TYPE_MENTIONED"]},
      {"id": "G4", "product_name": "Ốp lưng iPhone 12", "review": "Laptop chạy nhanh, màn hình đẹp",
       "aspects": [{"aspect": "PERFORMANCE", "lexicon_term": true}, {"aspect": "SCREEN", "lexicon_term": true}],
       "expected": ["MISMATCH", "OTHER_PRODUCT_TYPE"]},
      {"id": "G5", "product_name": "Tai nghe Bluetooth XYZ", "review": "Sản phẩm tốt",
       "aspects": [{"aspect": "GENERAL", "lexicon_term": true}], "expected": ["UNCERTAIN", "NO_SIGNAL"]},
      {"id": "G6", "product_name": "Tai nghe Bluetooth XYZ", "review": "Pin trâu",
       "aspects": [{"aspect": "BATTERY", "lexicon_term": true}], "expected": ["MATCH", "COMPATIBLE_ASPECT"]},
      {"id": "G7", "product_name": "Phụ kiện XYZ", "review": "Màn hình đẹp",
       "aspects": [{"aspect": "SCREEN", "lexicon_term": true}], "expected": ["NOT_CHECKED", "PRODUCT_TYPE_UNKNOWN"]},
      {"id": "G8", "product_name": "Tai nghe Bluetooth XYZ", "review": "Hơi mờ",
       "aspects": [{"aspect": "CAMERA", "lexicon_term": false}], "expected": ["UNCERTAIN", "NO_SIGNAL"]},
      {"id": "G9", "product_name": null, "description": "Điện thoại Nokia 6300 4G, 2 sim", "review": "dien thoai dung on",
       "aspects": [], "expected": ["MATCH", "TYPE_MENTIONED"]},
      {"id": "G10", "product_name": "Điện thoại iPhone 12 tặng ốp lưng", "review": "Pin trâu, máy mượt",
       "aspects": [{"aspect": "BATTERY", "lexicon_term": true}, {"aspect": "PERFORMANCE", "lexicon_term": true}],
       "expected": ["MATCH", "COMPATIBLE_ASPECT"]},
      {"id": "G11", "product_name": "Điện thoại Nokia 6300", "review": "Máy mượt, tặng kèm ốp lưng",
       "aspects": [{"aspect": "PERFORMANCE", "lexicon_term": true}], "expected": ["MATCH", "COMPATIBLE_ASPECT"]},
      {"id": "G12", "product_name": "Tai nghe Bluetooth XYZ", "review": "Thiết kế đẹp",
       "aspects": [{"aspect": "DESIGN", "lexicon_term": true}], "expected": ["UNCERTAIN", "NO_SIGNAL"]},
      {"id": "G13", "product_name": "Tai nghe Bluetooth XYZ", "review": "deo em, op dep",
       "aspects": [{"aspect": "DESIGN", "lexicon_term": false}], "expected": ["UNCERTAIN", "NO_SIGNAL"]},
      {"id": "G14", "product_name": "Laptop ABC 14 inch", "review": "Dùng củ sạc nhanh, máy mát",
       "aspects": [{"aspect": "PERFORMANCE", "lexicon_term": true}], "expected": ["MATCH", "COMPATIBLE_ASPECT"]}
    ]
  }
}
```

G3: "Ốp lưng" starts the name, so the target is the case and naming the iPhone is allowed; G4: a laptop is neither the case nor a type it may name, and that reason is checked before the screen aspect; G7: no type in the name or description, so nothing is checked; G8: the predicted camera aspect has no explicit camera term, so it neither conflicts nor matches; G9: no name, the description gives the type, and the review without diacritics matches "điện thoại"; G10: the bundle marker "tặng" hides the case, so the target is the phone; G11, G14: a device review may name its accessory; G12: `DESIGN` fits every type, so it is no evidence of a match; G13: a one-syllable term ("ốp") is never matched without diacritics.

In A3 the two `PRICE#POSITIVE` pairs outside the product bucket do not count, so only one product review mentions price and no product claim exists (`NO_CLAIMS` ignores the service claim); four of seven reviews are flagged or uncertain (> 50%), while the service review is not counted as filtered. In A5 the three reviews set aside by MatchGate add no claim (no `SCREEN` strength, no `BATTERY` weakness) and count towards `HIGH_FILTER_SHARE`. Fixtures leave out the category warning (`ASPECT_MODEL_UNVALIDATED_CATEGORY`), which depends only on the request.

Behavioural fixtures: whitespace-only review → 422 `EMPTY_REVIEW`; stopword-only review "tốt" → valid prediction (DATA_SPEC §5.2); description absent → M4 + `CONTEXT_MISSING`; `J = 6, K = 3` → windows `[0, 3, 5]`; M5 raises → 500, no rerouting; CSV with good and bad rows → one result per row in order; formula-like `row_id` → prefixed in CSV; product report with 100 reviews → 200, with 101 → 413; duplicate `review_id` → 422; one empty review among valid ones → listed in `errors`, report built from the rest.

## 5. User interface (Vietnamese)

### 5.1 Pages

| Page | Content |
|---|---|
| **Phân tích sản phẩm** (`/`) | Product form (name, category dropdown, optional description), review input (paste one review per line, a CSV read in the browser, or "Nhập từ link sản phẩm" — the product-page import of §3.6 when enabled), team-written example products, the product report (§5.4) |
| **Kiểm tra một review** (`/review.html`) | Review box (with character counter), optional "Thêm thông tin sản phẩm" panel (description, category dropdown with the 12 dataset categories, which already include "Khác", plus "Không rõ" → sent as null), example buttons, result card, "Giải thích dự đoán" button |
| **Hàng loạt** (`/batch.html`, Extension tier) | CSV template download, upload, progress state, sortable table (by `P(spam)`), filters by state and mode, summary chart faceted by inference mode, CSV/JSON download |
| **Mô hình & Nghiên cứu** (`/model.html`) | Model card from `/api/v1/model`: datasets, metric definitions, ReviewGuard Test results with supports, confusion matrix, calibration status, comparison with the paper; ReviewInsight results on UIT-ViSD4SA and VietTrust-Eval; end-to-end results with and without the guard; limitations |
| **Giới thiệu** (`/about.html`) | What the four labels and ten aspects mean, how VietTrust routes and summarises, how to read results, privacy note, team, citations |

### 5.2 Result card

Always shows: headline by state (PROJECT_SPEC §6), the four probabilities as a horizontal bar chart with exact percentages, `P(spam)` as a separate figure, the label definition in plain Vietnamese, inference mode ("Chỉ dùng nội dung review" / "Có dùng thông tin sản phẩm"), warnings in plain language, and the disclaimer:

> Kết quả là dự đoán của mô hình học máy theo bộ nhãn ViSpamReviews, chỉ dùng để hỗ trợ xem xét. Không phải kết luận về việc người viết nói dối hay gian lận.

`MIXED_EVIDENCE` uses a neutral amber style, never the green "bình thường" style. No state uses wording such as "chắc chắn", "đã chứng minh", "người viết nói dối".

Explanation view: the `display_text` with words shaded by signed `delta` (two colors plus +/− symbols so it does not rely on color alone), a legend and the sentence "Mức ảnh hưởng của từng từ tới xác suất mô hình, không phải nguyên nhân".

### 5.3 Front-end rules

- Plain HTML/CSS/ES modules; no build step; vendored chart code (or inline SVG), no third-party CDN at runtime.
- Render user text with `textContent`, never `innerHTML`.
- Keyboard-reachable controls, visible focus, `aria-live` for results, WCAG AA contrast, works at 360 px width.
- Example reviews are written by the team, not copied from the dataset.
- Loading, empty, error, rate-limited and not-ready states each have Vietnamese copy.

### 5.4 Product report (dashboard)

Order on screen:

1. **Header**: product name and category, `submitted / valid` counts, versions and `bundle_id` in small type, the report disclaimer (PROJECT_SPEC §6.3).
2. **Review quality**: one stacked bar of the five buckets with counts and Vietnamese labels (PROJECT_SPEC §6.2), predicted-class counts, the report warnings in plain Vietnamese. Reviews set aside by MatchGate get their own collapsed list "Có thể nói về sản phẩm khác" with the reason and the highlighted term or clause, and the note "Đây là kiểm tra tự động theo loại sản phẩm, không phải kết luận review gian lận".
3. **Điểm mạnh** and **Điểm yếu**: one card per claim — aspect name, template sentence, "n/m review", badges ("ý kiến trái chiều", "ít dữ liệu"), and a "Xem bằng chứng" toggle that shows up to three evidence reviews with the evidence clause highlighted (highlight = background plus underline, so it does not rely on color).
4. **Theo khía cạnh**: table of positive/neutral/negative counts per aspect (counts, not percentages, unless `support ≥ 10`).
5. **Dịch vụ và người bán**: the service bucket count, service claims and their evidence — visibly separate from product quality.
6. **Tất cả review**: a filterable list (by bucket) showing each review with its bucket, predicted label, decision state, MatchGate status and detected pairs; clicking one opens it in `/review.html` for probabilities and word explanations.

Empty states: "Không có điểm mạnh/yếu nào được ít nhất 2 review cùng nêu" for `NO_CLAIMS`; "Mô hình khía cạnh chưa được kiểm định cho danh mục này" for `ASPECT_MODEL_UNVALIDATED_CATEGORY`; "Chưa kiểm tra review có khớp sản phẩm không (không nhận ra loại sản phẩm từ tên hoặc mô tả)" for `CONTEXT_NOT_CHECKED`. No gauge, score, stars or traffic-light verdict for the product.

## 6. Security and privacy

- HTTPS (provided by the host), same-origin UI and API (no CORS needed; if split later, an explicit allow-list).
- Headers: `Content-Security-Policy: default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on API responses.
- Rate limits per client IP per instance: 20 analyze/min, 4 explain/min, 3 product reports/min, 2 batch/5 min, 1 product import/10 s. Trust `X-Forwarded-For` only as set by the platform's front end. Instance-local limits are approximate when several instances run; cap `max-instances` accordingly.
- Logs contain request ID, route, status, durations, bundle ID, token/window counts and error codes — never review text, descriptions, CSV contents or IPs beyond what the platform logs itself.
- No database, no user accounts, no persistent storage of user input.
- Secrets (none needed for the core app) only via environment variables or the platform's secret manager.
- Dependency audit (`pip-audit`) and secret/data scan (`gitleaks` or equivalent, plus a check that no CSV/Parquet/weights are tracked) before every release.

## 7. Performance budget

Target hardware: 2 vCPU, 4 GiB RAM, no GPU. All values are budgets to measure before release, not achieved results.

| Operation | Budget (warm) |
|---|---|
| `analyze`, M4 | p95 ≤ 1.5 s |
| `analyze`, M5 with ≤ 4 new windows | p95 ≤ 3 s |
| `explain` (≤ 128 words, batched) | p95 ≤ 10 s; deadline 30 s → `unavailable` |
| `batch` 200 rows, M4 | ≤ 60 s; deadline 120 s |
| `product/analyze`, 50 reviews, M4 + I2 | p95 ≤ 20 s; deadline 90 s → 504 `TIMEOUT` |
| `product/analyze`, 50 reviews, M4 + I1 | p95 ≤ 8 s |
| Cold start to `/readyz` = 200 | ≤ 120 s |
| Peak memory (four base-size encoders loaded: M4, M5 review encoder, M5 frozen description encoder, I2 — about 0.4–0.54 GB each in fp32 depending on the backbone) | ≤ 3.6 GiB; if exceeded, ship I1 (ML_SPEC §16.6) |

Settings: `torch.set_num_threads(2)`; one inference at a time per worker behind an `asyncio` semaphore with a bounded wait queue (excess → 429); CPU work runs in a thread pool so the event loop stays responsive; the segmenter JVM is shared behind a lock (thread safety of VnCoreNLP is not established). If budgets fail: cache description windows, reduce batch row limit, then consider ONNX/quantization as a **new** artifact that must be re-evaluated (ML_SPEC §10.3) — never silently truncate more text.

Measure and report p50/p95 per endpoint and mode, cold start, peak RSS and throughput with a scripted load test (for example `locust`, 5 minutes, 2 concurrent users) on the deployed service.

## 8. Testing

| Level | Must cover |
|---|---|
| Unit — text | NFC/NFD inputs, whitespace and control handling, emoji/ZWJ preserved, segmentation wrapper, window packing on word boundaries, `K=1`, `J=6,K=3`, coverage in [0,1], copy containment edge cases (< 5 chars) |
| Unit — ML | macro-F1 equals `mean(per-class F1)` and differs from harmonic macro-P/R on a known case; fold-local fitting (vectorizer never sees scoring rows); fold manifests reproducible from seed and pinned version; losses (balanced weights, logit adjustment uses unadjusted logits at inference); temperature fit validity rules; ECE bin edges; bootstrap reproducible with seed |
| Unit — decision | Every fixture in §4; ties; invariant violations raise |
| Unit — insight | Clause segmentation (`clauses_v1`) on punctuation and conjunctions; lexicon negation window; threshold application; two polarities for one aspect allowed; evidence clause is a substring of the input |
| Unit — routing/aggregation | Bucket table of PROJECT_SPEC §6.2 for every decision state and MatchGate mode; MatchGate fixtures G1–G14 and `display_only` mode; aggregation fixtures A1–A5; report invariants; `m_min` boundary (1 vs 2); percentages only at `support ≥ 10` |
| API | Schema strictness, limits, duplicate keys, 422/413/415/429/503 paths, model-choice table §3.3, batch order and per-row errors, CSV prefixing, product report codes (§3.8) and per-review errors, no text in logs (capture logs in tests) |
| Model smoke | Bundle hash verification; synthetic input gives a valid distribution; the bundle on CPU reproduces the stored fp32 Test-event probabilities on a small private sample within 1e-4 absolute, with identical argmax |
| End-to-end | Playwright: example product → report with strengths, weaknesses, service section, evidence toggle and the "sản phẩm khác" list; `NO_CLAIMS` empty state; analyze → result card; mixed-evidence rendering (mocked model); explanation; batch upload and download; not-ready state |
| Load | §7 scenario on the deployed URL |

CI (GitHub Actions) runs lint (`ruff`), type check (`mypy` on `src/`), unit and API tests with a tiny random-weight model, and `scripts/validate_docs.py`, on every push and pull request.

## 9. Deployment

### 9.1 Container

- Base: `python:3.11-slim-bookworm` pinned by digest (Debian 12 packages `openjdk-17-jre-headless`; the plain `slim` tag moves to newer Debian releases whose Java packages differ), or another pinned base with Eclipse Temurin 17; install a headless JRE 17 for VnCoreNLP.
- `py_vncorenlp` 0.1.4 downloads the jar and models from the VnCoreNLP GitHub `master` branch with `wget` and loads them through `pyjnius`; its constructor calls `os.chdir(save_dir)`. Therefore: download during the image build from a pinned commit (or vendored files), verify SHA-256, use absolute paths everywhere, and only load the word segmenter (`annotators=["wseg"]`).
- Copy the model bundle from private storage at build time; never from Git, never at request time.
- Tokenizer and backbone files of every shipped model come from the bundle, so no Hugging Face access is needed at runtime. The segmenter stays in the image because the I1/M1 word branch (and PhoBERT, if selected) uses it.
- Run as non-root; single uvicorn worker; port from `$PORT`.

### 9.2 Hosting options

| Option | Cost | Notes |
|---|---|---|
| **Google Cloud Run (default)** | Free monthly allowance (180,000 vCPU-s, 360,000 GiB-s, 2 M requests per billing account), then pay-as-you-go | Needs a billing account. Settings: 2 vCPU, 4 GiB, concurrency 2, request timeout 180 s (above the 120 s batch deadline), min-instances 0 (1 during the defense window), max-instances 2. Image in a private Artifact Registry |
| Hugging Face Spaces (Docker) | Paid plan required to create Docker/Gradio Spaces since 2026 (official docs) | 2 vCPU / 16 GB CPU Basic once created; sleeps when idle |
| Azure for Students / other credits | Credit-based | Container Apps or App Service with the same image |
| Local `docker run` + recorded video | Free | Mandatory backup for the defense |

Render-style free tiers with 512 MB RAM cannot hold PyTorch plus a base-size encoder and are not suitable.

Within the Cloud Run allowance, 2 vCPU × 4 GiB instances can be active for about 25 hours per month (180,000 vCPU-s ÷ 2 vCPU = 90,000 s; 360,000 GiB-s ÷ 4 GiB = 90,000 s). Keep min-instances at 0 except on demo day and set a budget alert.

### 9.3 Release procedure (gate G5)

1. Build the image from a tagged commit. Record the image digest.
2. Start a local container from the image. Make sure that `/readyz` passes. Then, run the smoke and E2E tests.
3. Deploy the image. Run the load test. Record the results in `reproducibility/release.md`.
4. Make sure that the `bundle_id` in the UI footer is the same as the ID of the evaluated bundle in the report.
5. Run the secret/data scan on the repository and on the image file list.
6. To roll back, deploy the previous image digest again. The bundle and the code are in the same image, so the two always change together.

## 10. Release checklist

- [ ] Bundle hashes match `card.json`; Test metrics in the card match the report.
- [ ] Calibration status and limitations visible on the model page.
- [ ] All tests green; load test recorded; cold start measured.
- [ ] No raw data, weights or secrets in Git; image contains only the approved bundle.
- [ ] Wording review: no certainty or accusation language; no product score; every claim shows its evidence.
- [ ] Product-page import either disabled or its terms check recorded; no imported review stored or logged.
- [ ] Backup video and local run rehearsed.
