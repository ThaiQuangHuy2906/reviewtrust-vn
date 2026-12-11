# VietTrust — System Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23.

This is the runtime design contract. [PROJECT_STATUS](PROJECT_STATUS.md) distinguishes
implemented components, local checks, user confirmations and deployment evidence.

This file controls runtime, API, UI, testing and deployment behavior.

## 1. Architecture

```text
Browser (static HTML/CSS/JS, Vietnamese UI)
   │  fetch() JSON / multipart
   ▼
FastAPI app (one container, one process, uvicorn)
   ├── /                 static files (no build step, no CDN)
   ├── /api/v1/*         REST API, OpenAPI docs at /docs
   ├── InferenceService  (ReviewGuard, loaded once at startup)
   │     preprocess (project_light_v2)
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

Only one ReviewGuard probability source answers a request. A failure in M5 returns an error. It does not silently fall back to M4. The app calculates a product report completely or not at all. There are no partial reports.

### 1.1 Repository layout

The tree describes the target layout, not a file inventory. Refer to PROJECT_STATUS for implemented components and verified behavior.

```text
reviewtrust-vn/
├── README.md  AGENTS.md  CONTRIBUTING.md  CHANGELOG.md
├── .github/                 # CI workflows, pull-request template
├── docs/                    # specification, PROJECT_GUIDE_VI, ROADMAP, IMPLEMENTATION_PLAN; data/ (dataset cards), reports/ (reports, PDF and source packages), figures/ (EDA), annotation/, proposal/, course/, history/, writing/ (English writing policy)
├── src/reviewtrust/
│   ├── data/                # loading and hash checks, schema map, product groups, manifests and folds, quality and duplicate audits, Live and Extra collectors (access guard, robots rules), annotation I/O
│   ├── text/                # normalization, informal lexicon, copy signal, segmentation, windows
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
├── configs/                 # YAML per experiment, frozen; insight/lexicon_v1.yaml; relevance/product_types_v1.yaml; annotation.yaml; present: live/ (Live rules), data/ (Extra pool rules), text/ (informal lexicon)
├── notebooks/               # Kaggle notebooks that only call src/
├── scripts/                 # data verification, EDA, annotation I/O, experiment runners, packaging and validation
├── tests/                   # unit, api, e2e
├── reproducibility/         # aggregate facts, decisions, fold hashes, dated validation, metrics, freeze and release records
├── docs/annotation/         # VietTrust-Eval annotation guideline (present)
├── Dockerfile  pyproject.toml  requirements.lock
└── data/ models/            # git-ignored
```

Notebooks contain no logic that the app depends on. All reusable logic is in `src/`, with type hints, docstrings and tests.

## 2. Model bundle

A bundle is an immutable directory. Its `manifest.json` lists the SHA-256 of each file. The bundle contains these items:

- `review_only/` (M4 weights as `safetensors`, head config). This item is mandatory.
- `context/` (M5 trainable weights, category vocabulary), only if M5 is promoted (ML_SPEC §7.4)
- `insight/`: the runtime ReviewInsight model (ML_SPEC §16.6) and `insight.json` (model ID, threshold `τ`, `clauses_v1`, aspect names in Vietnamese). The model is one of these:
  - I2 weights as `safetensors` with head config
  - I1 as `vocabulary.json` plus `.npy` arrays (IDF, coefficients, intercepts, loaded with `allow_pickle=False`)
  - The `lexicon_v1.yaml` of I0.
- `aggregation.json`: `routing_v1`, `relevance_v1` with its mode (`active` or `display_only`, ML_SPEC §17.7) and the hash of `product_types_v1.yaml` (bundled), `aggregate_v1`, `m_min = 2`, supported category list
- Tokenizer files and backbone revision ID
- Segmenter jar and model files, with their hashes and the VnCoreNLP version
  - D-129 permits a separate serving JAR and pinned Java dependencies after parity checks pass. The serving bundle verifies all Java payload hashes. Its segmenter config uses the frozen settings and the serving JAR hash. The research config, JAR and model files retain their frozen hashes.
- `calibration.json` for each model: `T`, `applied`, Dev NLL before/after
- `labels.json` (fixed order), `preprocess.json` (`project_light_v2`, window policy `L=254, K=4`)
- `card.json`: dataset hashes, fold manifest hashes, seed 42, `final_epochs`, loss, Test metrics and limitations. It also gives the backbone of each shipped model, with its Hugging Face ID, revision and license.

`bundle_id` = first 12 hex characters of the SHA-256 of `manifest.json`. The UI footer and each response show it. The app loads only the bundle that is baked into the image. A request cannot choose a path or upload a model. Weights load with `safetensors`. Do not unpickle untrusted files.

## 3. API

Base path: `/api/v1`. All JSON is UTF-8. The interactive documentation is at `/docs` (FastAPI OpenAPI). It is part of the "API integration" evidence for the rubric.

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
| `review_text` | Mandatory string. 1–3,000 Unicode code points after `project_light_v2` entity decoding and steps 1–3. Must contain a minimum of one non-special token of the backbone |
| `product_description` | Optional string or null, ≤ 20,000 code points |
| `product_category` | Optional string or null, ≤ 100 code points. Unknown values map to `UNK` |

The request body must be ≤ 256 KiB. This limit is above the field limits, also when the client sends each character as a `\u` escape. The app does a check of the body size before parsing. The app rejects unknown fields, wrong types, duplicate JSON keys and non-UTF-8 bodies. Limits count code points, not bytes or UTF-16 units.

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

The API returns probabilities at full float precision. The UI rounds them for display.

**B04 M1 smoke exception (D-88).** M1 has no backbone tokenizer, Transformer truncation or description windows. For this API slice, a review is usable when `project_light_v2` leaves at least one code point. The response returns null for unavailable token/window diagnostics and false for `review_truncated`. It returns `M1_UNCALIBRATED_SMOKE`, and it adds `CONTEXT_NOT_USED_M1` when the request supplies context. This exception does not change the final M4/M5 contract.

**B04 C_none selection (D-90, 2026-11-14).** The local API defaults to the pinned D-82 C_none bundle. Its word path lowercases light text before tone normalization and segmentation. Both TF-IDF branches lowercase. Responses identify `M1_experimental`. The model endpoint retains the card stage and adds `case_policy` and `tfidf_lowercase`. The original M1 remains available through startup configuration. Failed startup does not select a fallback. Calibration, Test, benchmark selection and release status remain unchanged. Refer to the [B04 record](../reproducibility/b04/README.md) for artifact identity and checks.

### 3.2 `POST /api/v1/explain`

This endpoint uses the same request schema. It returns each field of the `analyze` response, plus an `explanation` object:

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

`status` is `complete`, `partial` (more than 128 words, with counts) or `unavailable` (with `reason`, for example `TIMEOUT`). The prediction stays valid when the explanation is unavailable. `word_index` is the zero-based position in the whitespace-split `display_text`:

- For PhoBERT, underscores join the syllables of one segmented word, and the UI shows them as spaces.
- For raw-text backbones, a word is a whitespace token.

In this view, the user cannot see the difference between an underscore that the user typed and a segmentation join. This is a documented display limitation, not an error. For `MIXED_EVIDENCE`, the target is `ANY-SPAM`. The endpoint has a stricter rate limit.

### 3.3 Model choice and warnings

| Situation | Model | Warning |
|---|---|---|
| No description supplied | M4 | `CONTEXT_MISSING` |
| Description supplied but no content token after preprocessing | M4 | `CONTEXT_UNUSABLE_AFTER_PREPROCESSING` |
| Description usable, M5 not in bundle | M4 | `CONTEXT_MODEL_NOT_DEPLOYED` |
| Description usable, M5 in bundle | M5 | — (plus `DESCRIPTION_PARTIALLY_COVERED` if `J > K`) |
| Category missing or unseen (M5) | M5 | `CATEGORY_UNKNOWN` |
| Review truncated | M4 or M5 | `REVIEW_TRUNCATED` |

Product reports use the same table one time for each request (the description and category of the product apply to each review). They also add the report warnings of PROJECT_SPEC §6.3.

### 3.4 `POST /api/v1/batch`

This endpoint is synchronous by design (D-10). Stateless hosts can run more than one instance and lose in-memory jobs.

- `multipart/form-data`, field `file`, CSV UTF-8 (optional BOM), comma delimiter, RFC 4180 quoting. The file must be ≤ 1 MiB and have ≤ 200 data rows.
- Columns: `review_text` (mandatory), `product_description`, `product_category` and `row_id` (optional). Unknown or duplicate headers → 422. The app ignores blank lines and counts them.
- Each row gets a prediction or a structured error. The app processes valid rows, also if other rows fail. The app keeps the row order. `row_number` starts at 1.
- If more than one row has the same description, the app encodes it one time (window cache).
- Batch mode gives no explanations.
- `Accept: application/json` (default) returns rows plus a summary faceted by `inference_mode`. `Accept: text/csv` returns a CSV of `row_number, row_id, label, decision_state, p_no_spam, p_spam_1, p_spam_2, p_spam_3, spam_probability, inference_mode, warnings, error_code`. The response does not contain the review text. Some user-controlled strings in the CSV (`row_id`) start with `=`, `+`, `-`, `@`, tab, carriage return or their full-width forms. The app adds the prefix `'` to these strings. Numeric columns stay numeric.

### 3.5 Other endpoints

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/product/import` | Product-page import (§3.6, flag) |
| `GET /api/v1/model` | Bundle ID, model IDs (ReviewGuard and ReviewInsight), modes, label and aspect definitions (vi/en), preprocessing and window policy, calibration status for each model, routing, MatchGate (version and mode) and aggregation versions and `m_min`, Test metrics with supports (ReviewGuard, ReviewInsight, end-to-end), limits, rate limits |
| `GET /healthz` | Liveness: 200 while the process runs |
| `GET /readyz` | Readiness: 200 only after the app makes sure that the bundle hashes are correct and warms up the segmenter and models with a fixed synthetic input. If not, 503 |

### 3.6 External integration: product-page import (Target tier; feature flag, on only after the terms check)

`POST /api/v1/product/import` with `{"product_url": "..."}` uses the public product and review interface of the marketplace. It reads these items:

- The name, category and description of the product
- A maximum of 50 of its most recent text reviews.

It returns them in the request shape of §3.8. Thus, the page can run the report without manual pasting. This is the integration of the app with an external API (course brief, step 6).

Enable it only after the team records the terms-of-use and robots check of DATA_SPEC §15.2 in `reproducibility/decisions.md`. If not, the flag stays off, and the endpoint returns 404. The import obeys these rules:

- Allow-listed hosts only
- Parsed product ID only (no arbitrary URL fetch)
- HTTPS
- 5-second timeout for each call
- 25-second total deadline that includes the wait for an import slot
- Response size cap
- No cookies or credentials
- A maximum of 1 import per IP per 10 seconds and 1 upstream request per second
- Reviewer names, IDs, avatars and images dropped on arrival
- Count each upstream review ID once across the response pages. Discard these IDs after the request.
- Phone numbers, emails and URLs in review text masked
- No data kept after the response
- Clear UI notice that the reviews come from the marketplace and that VietTrust did not do a check of them.

Errors: 400 `UNSUPPORTED_URL`, 502 `LOOKUP_FAILED`, 504 `TIMEOUT`. If the flag is off or the import fails, the user pastes reviews or uploads a CSV.

### 3.7 Errors

Each error body: `{"request_id", "code", "message" (Vietnamese, safe), "retryable"}`. Error bodies contain no stack traces and no submitted text.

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
| 502 | `LOOKUP_FAILED` (product-page import only. The analysis endpoints do not depend on it) |

Product report codes:

- 413 `TOO_MANY_REVIEWS`
- 422 `DUPLICATE_REVIEW_ID`, `BAD_REVIEW_ID`, `NO_VALID_REVIEW`
- `EMPTY_REVIEW` and `TEXT_TOO_LONG` for one review: the report lists them in its `errors`, and the request does not fail.

### 3.8 `POST /api/v1/product/analyze`

This is the primary endpoint. The input is one product and its reviews. The output is one product report. Request (`extra="forbid"`, strict types):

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
| `product` | Mandatory object. `name` ≤ 300, `category` ≤ 100 (unknown → `UNK`), `description` ≤ 20,000 code points. Each field is optional or null |
| `reviews` | 1–100 items. More items → 413 `TOO_MANY_REVIEWS` |
| `reviews[].text` | Same rules as `review_text` in §3.1. The report lists an invalid item in `errors` and does not use it. No valid item → 422 `NO_VALID_REVIEW` |
| `reviews[].review_id` | Optional. 1–64 characters of `[A-Za-z0-9._-]` (if not, 422 `BAD_REVIEW_ID`). Unique (if not, 422 `DUPLICATE_REVIEW_ID`). All items have one, or no item has one (a mix → 422 `BAD_REVIEW_ID`). If no item has one, the app makes the IDs `r1, r2, …` by position |

The body must be ≤ 1 MiB. The app does a check of this before parsing (if not, 413 `PAYLOAD_TOO_LARGE`). The total review text must be ≤ 100,000 code points (if not, 413 `PAYLOAD_TOO_LARGE`). The web page can also read a CSV (`review_text` and optional `review_id` columns) in the browser and send the same JSON. There is no second upload endpoint.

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

`match` is the MatchGate result for reviews that reached the product step (`null` for service, flagged and uncertain reviews). It has these fields:

- `status` (`MATCH`, `MISMATCH`, `UNCERTAIN`, `NOT_CHECKED`)
- `reason` (`TYPE_MENTIONED`, `COMPATIBLE_ASPECT`, `OTHER_PRODUCT_TYPE`, `INCOMPATIBLE_ASPECT`, `NO_SIGNAL`, `PRODUCT_TYPE_UNKNOWN`)
- `evidence` (the matched term or clause, or null).

In `display_only` mode, the UI shows the statuses, but no review moves to `context_mismatch`. In the example, the aspects of the earphones type do not include `SCREEN`. Thus, MatchGate sets r4 aside, although its spam label is `NO-SPAM`. Its pairs do not go into the aspect table.

`service` contains the service-bucket size, the `SER&ACC` positive/negative counts on `product ∪ service`, and the service claims. A claim object in `strengths`, `weaknesses` or `service.strengths`/`service.weaknesses` has the form `{"aspect", "aspect_vi", "polarity", "count", "support", "mixed", "warnings", "evidence": [{"review_id", "clause", "score"}]}` with a maximum of three evidence items (PROJECT_SPEC §6.3). Evidence clauses are substrings of the submitted reviews. The app returns them only to the caller and does not write them to logs.

Each review occurs one time in `reviews`, with its bucket. Thus, the UI can show why the report used or did not use it. In the example, each count stays below `m_min = 2`. Thus, the report has the warning `NO_CLAIMS`.

`score` is the ReviewInsight probability (I1, I2) or 1 (I0). The probabilities for each review are the same calibrated values as those of `/analyze`. This endpoint does not calculate word explanations (use `/explain` on one review).

There are two kinds of explanation. The UI must not show one kind as the other:

- **Word attributions** (`/explain`) show which words moved the prediction of ReviewGuard.
- **Evidence clauses** (product report) show which review text supports a strength or weakness.

## 4. Probability invariants and acceptance fixtures

Before the app sends a response, it does a check of these invariants:

- Four finite probabilities in [0, 1]
- `|Σp − 1| ≤ 1e-6`
- `spam_probability = 1 − p_NO`
- `label = argmax(p)`, with ties to the first label in `[NO-SPAM, SPAM-1, SPAM-2, SPAM-3]`
- `decision_state` as in PROJECT_SPEC §6.

A violation returns 500 `INFERENCE_FAILED`. The app does not repair the distribution.

Synthetic fixtures (order NO, S1, S2, S3):

| p | label | q | state |
|---|---|---|---|
| [0.60, 0.10, 0.15, 0.15] | NO-SPAM | 0.40 | `NO_SPAM_TOP` |
| [0.50, 0.20, 0.20, 0.10] | NO-SPAM | 0.50 | `NO_SPAM_TOP` |
| [0.40, 0.25, 0.20, 0.15] | NO-SPAM | 0.60 | `MIXED_EVIDENCE` |
| [0.25, 0.25, 0.25, 0.25] | NO-SPAM (tie) | 0.75 | `MIXED_EVIDENCE` |
| [0.18, 0.08, 0.61, 0.13] | SPAM-2 | 0.82 | `SPAM_TOP` |
| [0.30, 0.30, 0.20, 0.20] | NO-SPAM (tie) | 0.70 | `MIXED_EVIDENCE` |

Before the app sends a report, it does a check of these report invariants:

- The sum of the bucket counts is `valid`.
- `valid + len(errors) = submitted`.
- Each claim has `count ≥ m_min`. Its number of evidence items is equal to `min(count, 3)`, and all items come from the correct bucket (product claims: `product`, service claims: `product` or `service`).
- No `flagged`, `uncertain` or `context_mismatch` review is evidence.
- A `context_mismatch` review has `match.status = MISMATCH` and `decision_state = NO_SPAM_TOP`.
- `support ≥ count`.

A violation returns 500 `INFERENCE_FAILED`.

Aggregation fixtures (`aggregate_v1`, `m_min = 2`, pairs abbreviated `ASPECT#POLARITY`). `scripts/validate_docs.py` calculates these items again: the claims in their display order, the mixed badges, `LOW_SUPPORT` and the report warnings. The unit tests (§8) cover evidence selection and the percentage rule. The fixtures are:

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

MatchGate fixtures (`relevance_v1`, PROJECT_SPEC §6.2) use a toy type list, not the real `product_types_v1.yaml`. `aspects` are the aspects that ReviewInsight predicts. Each aspect has a flag that tells if the evidence clause contains a `lexicon_v1` term of that aspect. `scripts/validate_docs.py` calculates each status and reason again. The fixtures are:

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

Notes on the MatchGate fixtures:

- G3: "Ốp lưng" starts the name. Thus, the target is the case, and the review can name the iPhone.
- G4: a laptop is not the case and not a type that the case can name. MatchGate examines this reason before the screen aspect.
- G7: there is no type in the name or description. Thus, MatchGate does not do a check of the review.
- G8: the predicted camera aspect has no explicit camera term. Thus, it does not conflict and does not match.
- G9: there is no name. The description gives the type, and the review without diacritics matches "điện thoại".
- G10: the bundle marker "tặng" hides the case. Thus, the target is the phone.
- G11, G14: a device review can name its accessory.
- G12: `DESIGN` fits each type. Thus, it is not evidence of a match.
- G13: MatchGate does not match the diacritic-free form of a one-syllable term ("ốp").

Notes on the aggregation fixtures:

- A3: the two `PRICE#POSITIVE` pairs outside the product bucket do not count. Thus, only one product review mentions price, and there is no product claim (`NO_CLAIMS` ignores the service claim). Four of seven reviews are flagged or uncertain (> 50%). The service review does not count as filtered.
- A5: the three reviews that MatchGate sets aside add no claim (no `SCREEN` strength, no `BATTERY` weakness). They count toward `HIGH_FILTER_SHARE`.

The fixtures do not include the category warning (`ASPECT_MODEL_UNVALIDATED_CATEGORY`), because it depends only on the request.

Behavioral fixtures:

- Whitespace-only review → 422 `EMPTY_REVIEW`
- Stopword-only review "tốt" → valid prediction (DATA_SPEC §5.2)
- Description absent → M4 + `CONTEXT_MISSING`
- `J = 6, K = 3` → windows `[0, 3, 5]`
- M5 raises an exception → 500, no rerouting
- CSV with good and bad rows → one result for each row, in order
- Formula-like `row_id` → prefixed in CSV
- Product report with 100 reviews → 200, with 101 → 413
- Duplicate `review_id` → 422
- One empty review in a request with valid reviews → listed in `errors`, report built from the rest.

## 5. User interface (Vietnamese)

### 5.1 Pages

| Page | Content |
|---|---|
| **Phân tích sản phẩm** (`/`) | Product form (name, category dropdown, optional description), review input (paste one review on each line, a CSV read in the browser, or "Nhập từ link sản phẩm" — the product-page import of §3.6 when enabled), team-written example products, the product report (§5.4) |
| **Kiểm tra một review** (`/review.html`) | Review box (with character counter), optional "Thêm thông tin sản phẩm" panel (description, category dropdown with the 12 dataset categories, which include "Khác", plus "Không rõ" → sent as null), example buttons, result card, "Giải thích dự đoán" button |
| **Hàng loạt** (`/batch.html`, Extension tier) | CSV template download, upload, progress state, sortable table (by `P(spam)`), filters by state and mode, summary chart faceted by inference mode, CSV/JSON download |
| **Mô hình & Nghiên cứu** (`/model.html`) | Model card from `/api/v1/model`: datasets, metric definitions, ReviewGuard Test results with supports, confusion matrix, calibration status, comparison with the paper. ReviewInsight results on UIT-ViSD4SA and VietTrust-Eval. End-to-end results with and without the guard. Limitations |
| **Giới thiệu** (`/about.html`) | What the four labels and ten aspects mean, how VietTrust routes and summarizes, how to read results, privacy note, team, citations |

### 5.2 Result card

The result card always shows these items:

- Headline by state (PROJECT_SPEC §6)
- The four probabilities as a horizontal bar chart with exact percentages
- `P(spam)` as a separate figure
- The label definition in plain Vietnamese
- Inference mode ("Chỉ dùng nội dung review" / "Có dùng thông tin sản phẩm")
- Warnings in plain language
- The disclaimer:

> Kết quả là dự đoán của mô hình học máy theo bộ nhãn ViSpamReviews, chỉ dùng để hỗ trợ xem xét. Không phải kết luận về việc người viết nói dối hay gian lận.

`MIXED_EVIDENCE` uses a neutral amber style, not the green "bình thường" style. No state uses words such as "chắc chắn", "đã chứng minh", "người viết nói dối".

Explanation view: the `display_text` with words shaded by signed `delta` (two colors plus +/− symbols, so that it does not rely only on color), a legend and the sentence "Mức ảnh hưởng của từng từ tới xác suất mô hình, không phải nguyên nhân".

### 5.3 Front-end rules

- Plain HTML/CSS/ES modules, no build step, vendored chart code (or inline SVG), no third-party CDN at runtime.
- Show user text with `textContent`. Do not use `innerHTML`.
- Keyboard-reachable controls, visible focus, `aria-live` for results, WCAG AA contrast, works at 360 px width.
- The team writes the example reviews. Do not copy them from the dataset.
- Loading, empty, error, rate-limited and not-ready states each have Vietnamese text.

### 5.4 Product report (dashboard)

Order on screen:

1. **Header**: product name and category, `submitted / valid` counts, versions and `bundle_id` in small type, the report disclaimer (PROJECT_SPEC §6.3).
2. **Review quality**: one stacked bar of the five buckets with counts and Vietnamese labels (PROJECT_SPEC §6.2), predicted-class counts, the report warnings in plain Vietnamese. Reviews that MatchGate sets aside get their own collapsed list "Có thể nói về sản phẩm khác" with the reason and the highlighted term or clause, and the note "Đây là kiểm tra tự động theo loại sản phẩm, không phải kết luận review gian lận".
3. **Điểm mạnh** and **Điểm yếu**: one card for each claim, with aspect name, template sentence, "n/m review", badges ("ý kiến trái chiều", "ít dữ liệu"), and a "Xem bằng chứng" toggle. The toggle shows a maximum of three evidence reviews, with the evidence clause highlighted (highlight = background plus underline, so that it does not rely on color).
4. **Theo khía cạnh**: table of positive/neutral/negative counts for each aspect (counts, not percentages, unless `support ≥ 10`).
5. **Dịch vụ và người bán**: the service bucket count, service claims and their evidence, visibly separate from product quality.
6. **Tất cả review**: a filterable list (by bucket) that shows each review with its bucket, predicted label, decision state, MatchGate status and detected pairs. If the user clicks a review, `/review.html` opens it with probabilities and word explanations.

Empty states:

- `NO_CLAIMS`: "Không có điểm mạnh/yếu nào được ít nhất 2 review cùng nêu"
- `ASPECT_MODEL_UNVALIDATED_CATEGORY`: "Mô hình khía cạnh chưa được kiểm định cho danh mục này"
- `CONTEXT_NOT_CHECKED`: "Chưa kiểm tra review có khớp sản phẩm không (không nhận ra loại sản phẩm từ tên hoặc mô tả)".

The product has no gauge, score, stars or traffic-light verdict.

## 6. Security and privacy

- HTTPS (from the host), same-origin UI and API (CORS is not necessary. If the UI and API are split later, use an explicit allow-list).
- Headers: `Content-Security-Policy: default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on API responses.
- Rate limits per client IP per instance: 20 analyze/min, 4 explain/min, 3 product reports/min, 2 batch/5 min, 1 product import/10 s. Use `X-Forwarded-For` only as the front end of the platform sets it. When more than one instance runs, instance-local limits are approximate. Thus, keep the `max-instances` value small.
- Logs contain request ID, route, status, durations, bundle ID, token/window counts and error codes. Logs do not contain review text, descriptions or CSV contents. Logs do not contain IPs, other than the IPs that the platform writes to its own logs.
- No database, no user accounts, no persistent storage of user input.
- Secrets (not necessary for the core app) only through environment variables or the secret manager of the platform.
- Dependency audit (`pip-audit`) and secret/data scan (`gitleaks` or equivalent, plus a check that no CSV/Parquet/weights are tracked) before each release.

## 7. Performance budget

Target hardware: 2 vCPU, 4 GiB RAM, no GPU. All values are budgets to measure before release, not achieved results.

| Operation | Budget (warm) |
|---|---|
| `analyze`, M4 | p95 ≤ 1.5 s |
| `analyze`, M5 with ≤ 4 new windows | p95 ≤ 3 s |
| `explain` (≤ 128 words, batched) | p95 ≤ 10 s, deadline 30 s → `unavailable` |
| `batch` 200 rows, M4 | ≤ 60 s, deadline 120 s |
| `product/analyze`, 50 reviews, M4 + I2 | p95 ≤ 20 s, deadline 90 s → 504 `TIMEOUT` |
| `product/analyze`, 50 reviews, M4 + I1 | p95 ≤ 8 s |
| Cold start to `/readyz` = 200 | ≤ 120 s |
| Peak memory (four base-size encoders loaded: M4, M5 review encoder, M5 frozen description encoder, I2, approximately 0.4–0.54 GB each in fp32, as a function of the backbone) | ≤ 3.6 GiB. If the value is more, ship I1 (ML_SPEC §16.6) |

Settings:

- `torch.set_num_threads(2)`
- One inference at a time for each worker, behind an `asyncio` semaphore with a bounded wait queue (excess → 429)
- The inference deadline starts when the request gets its slot. An expired or cancelled request cannot start queued inference. A native call already running keeps its slot until it ends.
- CPU work runs in a thread pool, so that the event loop stays responsive.
- The segmenter JVM is shared behind a lock (the thread safety of VnCoreNLP is not known).

If the app does not meet the budgets, do these steps in this sequence:

1. Cache description windows.
2. Decrease the batch row limit.
3. Then, you can use ONNX/quantization, but only as a **new** artifact that the team must evaluate again (ML_SPEC §10.3).

Do not silently truncate more text.

Use a scripted load test on the deployed service (for example `locust`, 5 minutes, 2 concurrent users). Measure and report these values: p50/p95 for each endpoint and mode, cold start, peak RSS and throughput.

## 8. Testing

| Level | Must cover |
|---|---|
| Unit — text | Single-pass HTML entity decoding and raw-offset mapping, NFC/NFD inputs, whitespace and control handling, emoji/ZWJ kept, segmentation wrapper, window packing on word boundaries, `K=1`, `J=6,K=3`, coverage in [0,1], copy containment edge cases (< 5 chars) |
| Unit — ML | Macro-F1 equals `mean(per-class F1)` and is different from harmonic macro-P/R on a known case. Fold-local fitting (the vectorizer fit uses no scoring rows). Fold manifests reproducible from seed and pinned version. Losses (balanced weights, logit adjustment uses unadjusted logits at inference). Temperature fit validity rules. ECE bin edges. Bootstrap reproducible with seed |
| Unit — decision | Each fixture in §4. Ties. Invariant violations raise an exception |
| Unit — insight | Clause segmentation (`clauses_v1`) on punctuation and conjunctions. Lexicon negation window (the examples of ML_SPEC §16.3). Threshold application. Two polarities for one aspect are permitted. The evidence clause is a substring of the input |
| Unit — routing/aggregation | Bucket table of PROJECT_SPEC §6.2 for each decision state and MatchGate mode. MatchGate fixtures G1–G14 and `display_only` mode. Aggregation fixtures A1–A5. Report invariants. `m_min` boundary (1 vs 2). Percentages only at `support ≥ 10` |
| API | Schema strictness, limits, duplicate keys, 422/413/415/429/503 paths, model-choice table §3.3, batch order and errors for each row, CSV prefixing, product report codes (§3.8) and errors for each review, no text in logs (capture logs in tests) |
| Model smoke | Bundle hash check. Synthetic input gives a valid distribution. On a small private sample, the bundle on CPU gives the recorded fp32 Test-event probabilities again, with an absolute difference of 1e-4 or less and the same argmax |
| End-to-end | Playwright: example product → report with strengths, weaknesses, service section, evidence toggle and the "sản phẩm khác" list. `NO_CLAIMS` empty state. Analyze → result card. Mixed-evidence display (mocked model). Explanation. Batch upload and download. Not-ready state |
| Load | §7 scenario on the deployed URL |

CI (GitHub Actions) runs these checks on each push and each pull request:

- Lint (`ruff`)
- Type check (`mypy` on `src/`)
- Unit and API tests with a tiny random-weight model
- `scripts/validate_docs.py`.

## 9. Deployment

### 9.1 Container

- Base: `python:3.11-slim-bookworm` pinned by digest, or a different pinned base with Eclipse Temurin 17. Debian 12 packages `openjdk-17-jre-headless`. The plain `slim` tag moves to newer Debian releases that have different Java packages. Install a headless JRE 17 for VnCoreNLP.
- `py_vncorenlp` 0.1.4 downloads the jar and models from the VnCoreNLP GitHub `master` branch with `wget`, and loads them through `pyjnius`. Its constructor calls `os.chdir(save_dir)`. Thus, do these steps:
  - Download the files during the image build from a pinned commit (or use vendored files).
  - Make sure that the SHA-256 values are correct.
  - Use absolute paths in all locations.
  - Load only the word segmenter (`annotators=["wseg"]`).
- Copy the model bundle from private storage at build time. Do not copy it from Git or at request time.
- Tokenizer and backbone files of each shipped model come from the bundle. Thus, Hugging Face access is not necessary at runtime. The segmenter stays in the image, because the I1/M1 word branch (and PhoBERT, if selected) uses it.
- Run as non-root, with a single uvicorn worker and the port from `$PORT`.
- Apply compatible security updates to the base packages and Python package
  installer. Record the base digest, installed versions and source checksums.
  Check the final filesystem for inherited bootstrap and build tools.

### 9.2 Hosting options

Current selection: Azure Container Apps under D-93. Refer to §11 for the platform differences.

| Option | Cost | Notes |
|---|---|---|
| **Google Cloud Run (original default, alternative after D-93)** | Free monthly allowance (180,000 vCPU-s, 360,000 GiB-s, 2 M requests per billing account), then pay-as-you-go | A billing account is necessary. Settings: 2 vCPU, 4 GiB, concurrency 2, request timeout 180 s (above the 120 s batch deadline), min-instances 0 (1 during the defense window), max-instances 2. Image in a private Artifact Registry |
| Hugging Face Spaces (Docker) | Since 2026, a paid plan is necessary to create Docker/Gradio Spaces (official docs) | 2 vCPU / 16 GB CPU Basic after creation. Sleeps when idle |
| Azure for Students / other credits | Credit-based | Container Apps or App Service with the same image |
| Local `docker run` + recorded video | Free | Mandatory backup for the defense |

Render-style free tiers with 512 MB RAM cannot hold PyTorch plus a base-size encoder. Thus, do not use them.

In the Cloud Run allowance, 2 vCPU × 4 GiB instances can be active for approximately 25 hours per month (180,000 vCPU-s ÷ 2 vCPU = 90,000 s · 360,000 GiB-s ÷ 4 GiB = 90,000 s). Keep min-instances at 0, but not on demo day. Set a budget alert.

### 9.3 Release procedure (gate G5)

1. Build the image from a tagged commit. Record the source commit, the runtime
   and bundle manifests, and the OCI index and platform manifest digests.
2. Scan the repository, OCI layers and final filesystem for secrets and private
   data. Audit the installed packages for the same image. Record the scanner
   databases and package coverage. Resolve reachable Critical and High
   findings before deployment. Document mitigations and obtain approval for
   residual risk before public release.
3. Start a local container from the verified image. Check `/readyz`, smoke and
   E2E results and model parity on authored inputs.
4. Approve a recovery image digest or an ingress restriction before deployment.
   Use a recovery image that passed the security gate. Deploy the verified
   registry digest. Check the revision and traffic, then run the load test.
   Record the results in `reproducibility/release.md`.
5. Make sure that the `bundle_id` in the UI footer is the same as the ID of the
   evaluated bundle in the report.
6. If a release check fails, apply the approved recovery. Verify the serving
   revision, traffic, readiness and bundle ID after recovery.

## 10. Release checklist

- [ ] Bundle hashes are the same as those in `card.json`. Test metrics in the card are the same as those in the report.
- [ ] Calibration status and limitations visible on the model page.
- [ ] All tests pass. Load test recorded. Cold start measured.
- [ ] No raw data, weights or secrets in Git. The image contains only the approved bundle.
- [ ] Wording review: no certainty or accusation language, no product score. Each claim shows its evidence.
- [ ] Product-page import disabled, or its terms check recorded. No imported review kept or written to logs.
- [ ] Backup video and local run rehearsed.

## 11. Selected demo host (D-93)

Minh selected Azure Container Apps on 2026-11-14 under the Azure option in §9.2.
The Cloud Run defaults above remain an alternative. They do not describe the selected Azure deployment.
Refer to [D-93](../reproducibility/decisions.md#d-93--select-azure-for-the-project-demo) and the [deployment guide](WEB_DEPLOYMENT_VI.md).
The selected target keeps 2 vCPU, 4 GiB, a private image and zero to two replicas.
Azure's HTTP scaling threshold is not a hard concurrency limit. Its documented ingress timeout is 240 seconds.
Application deadlines and queue limits remain unchanged. The public Azure deployment passed real-model HTTP checks. Cloud measurements and limits are recorded in the release evidence.
