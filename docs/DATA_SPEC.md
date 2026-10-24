# VietTrust — Data Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Evidence status:** every number marked ✔ was computed from the real artifact — ViSpamReviews by [`scripts/data_facts.py`](../scripts/data_facts.py) (output [`reproducibility/DATA_FACTS.json`](../reproducibility/DATA_FACTS.json)), UIT-ViSD4SA, the VietTrust-Eval sample, the VietTrust-Swap pairing and the VietTrust-Anchor sample by [`scripts/insight_data_facts.py`](../scripts/insight_data_facts.py) (output [`reproducibility/INSIGHT_DATA_FACTS.json`](../reproducibility/INSIGHT_DATA_FACTS.json)).

This file controls data facts. If a downloaded artifact disagrees with it, stop, record the discrepancy, regenerate the facts file and update this file before training.

VietTrust uses two public datasets and builds three of its own, each for one job:

| Dataset | Job | Sections |
|---|---|---|
| ViSpamReviews v2 | Train and evaluate ReviewGuard (four spam labels) | §1–§12 |
| UIT-ViSD4SA | Train and evaluate ReviewInsight (aspect × sentiment) | §13 |
| VietTrust-Eval (team-annotated, private) | In-domain evaluation of ReviewInsight, of MatchGate and of the end-to-end product report; includes the VietTrust-Swap stress test | §14 |
| VietTrust-Live (team-collected and annotated, private) | Out-of-time check of ReviewGuard on recent marketplace reviews; demo products | §15 |
| VietTrust-Anchor (team-annotated ViSpamReviews Train rows, private) | Separates annotator shift from temporal shift in the VietTrust-Live comparison | §16 |

## 1. Sources

| Item | Source |
|---|---|
| v1 paper | Van Dinh, Luu, Nguyen (2022), *Detecting Spam Reviews on Vietnamese E-Commerce Websites*, ACIIDS 2022 (Springer) — arXiv 2207.14636 |
| v2 paper | Van Dinh, Luu (2024), *Metadata Integration for Spam Reviews Detection on Vietnamese E-Commerce Websites*, IJALP 34(1) — DOI 10.1142/S2717554524500024, arXiv 2405.13292 |
| Data + code | <https://github.com/sonlam1102/vispamdetection> (`dataset/`, `baseline/`, `meta-data/`) |
| Gated mirrors | Hugging Face `sonlam1102/vispamdetection` (v1) and `sonlam1102/vispamdetection2` (v2) |

Use v2: it adds product metadata, which RQ1 needs. v1 is used only for literature context. Sources for the aspect layer are in §13.

## 2. Acquisition and fingerprints

Acquire from the author repository (verified commit `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4`, 2026-01-28). Hugging Face requires accepting a gate; either route is acceptable if the files hash identically.

```bash
git clone https://github.com/sonlam1102/vispamdetection.git data/raw/vispamdetection
git -C data/raw/vispamdetection checkout 01a965c7dc67a1059153d2cfc26b681fc8b9cfb4
```

✔ Archive SHA-256:

| Archive | SHA-256 | Content |
|---|---|---|
| `dataset/vispamdetectionv2.zip` | `e1d2f7a89000de7d7df005562d8bdc090d581c4c4d51ed58ab59899d3da6eb67` | v2 raw `train/dev/test.csv` |
| `dataset/full_meta_data.zip` | `c2f6e3285cc9efe38ef8cbb9e3860eb7bdb027e4b64fec18f8974ebaa4554f01` | v2 raw + `preprocessed/` + Arrow copies + old data |
| `dataset/vispamdetection_dataset.zip` | `8a996af1150dacef142587c118abc03d7fa54111bdc8cf60bfef6e38351a1e55` | v1 `train/dev/test.csv` |

✔ Benchmark file SHA-256 (inside `full_meta_data.zip`, folder `full_meta_data/preprocessed/`):

| File | SHA-256 |
|---|---|
| `train.csv` | `4513d5228fb24f49cf7153864846f9243224e3cc6f8f0625da617a698f0d32cc` |
| `dev.csv` | `c2b7fe1f65dcd4c1777f7bda545938734e4fe2324e948f308a92e4d8eb5cea29` |
| `test.csv` | `38a1bddb246d511098d98db798f79252e0d29e098be6be7b780e0e9ea66c38d1` |

Raw v2 file hashes are in `DATA_FACTS.json` (`files`). The zip contains macOS `__MACOSX/` and `.DS_Store` entries; exclude them when extracting.

Read CSVs with `pandas.read_csv(path, keep_default_na=False)` so strings such as `NA` stay text. ✔ No `comment`, `description`, `category` or `product_name` value in the raw v2 files is empty, and none of the first three is a `nan`-like string (the columns checked by `scripts/data_facts.py`).

## 3. Schema

✔ Raw v2 columns (11): `link, rating, comment, categories, category, product_name, description, num_sold, num_review, label, spam_label`.

✔ Preprocessed columns (17) add `clean_comment, clean_tokenized_comment, clean_product_name, clean_tokenized_product_name, clean_description, clean_tokenized_description`. They were produced by an unpublished script (stopword removal, lowercasing, VnCoreNLP segmentation). ✔ The stopword list removes meaning-bearing words: the first Train review "sản phẩm đúng quảng cáo. giao hàng hơi chậm nhg vẫn cho 5 sao" becomes "sản_phẩm quảng_cáo . giao hàng hơi chậm nhg 5" ("đúng", "vẫn cho" and "sao" are gone). This is one reason project models keep stopwords (§9.1).

Canonical project fields (project-defined names; keep the private raw→canonical map in `data/manifests/schema_map.json`):

| Canonical | Raw | Type | Rule |
|---|---|---|---|
| `row_id` | — | string | `"{split}:{zero-based row index in the benchmark file}"`; never a text hash |
| `split` | file name | enum `train/dev/test` | Immutable |
| `review_text` | `comment` | string | Required model input |
| `label` | `spam_label` | int 0–3 | `0 NO-SPAM, 1 SPAM-1, 2 SPAM-2, 3 SPAM-3` ✔ |
| `label_binary` | `label` | int 0–1 | ✔ Equals `spam_label > 0` on every row; never used as a separate target |
| `product_key` | `link` | string | `link` with query string removed and whitespace stripped; contains the platform domain |
| `platform` | `link` | enum `shopee/tiki` | Derived from the domain; audit field, **not** a model input |
| `product_description` | `description` | string | Core context input |
| `product_category` | `category` | string | Core context input (12 values ✔) |
| `product_category_path` | `categories` | list | Stored as a Python-list string; parse with `ast.literal_eval`; ablation only |
| `product_name` | `product_name` | string | Ablation only (identity shortcut) |
| `rating` | `rating` | int 1–5 | Audit/ablation only |
| `num_sold`, `num_review` | same | int ≥ 0 | Excluded from models (scale differs between platforms, per the v2 paper) |

Never train a project model on the authors' `clean_*` columns: the script that produced them is not public, so the deployed app could not reproduce them. They are used only by the reproduction run R1.

## 4. Labels

Definitions from the v1 paper (ViSpamReviews annotation guideline):

| Label | Meaning | Typical Train examples |
|---|---|---|
| `NO-SPAM` | Regular review true to the product | Opinion about quality, fit, taste |
| `SPAM-1` | Fake review written to mislead buyers (the guideline cites misleading negative comments and praise or promotion unrelated to the actual product) | Template praise; text pasted from the product page |
| `SPAM-2` | Review only about brand, manufacturer, seller or delivery | "Giao hàng nhanh, đóng gói cẩn thận, ủng hộ shop" |
| `SPAM-3` | Not a review of the product | Random characters, emoji floods, promotions, one-word filler |

Annotation: three annotators, majority vote; Cohen's κ after guideline training 0.72 (binary) and 0.68 (four-class). κ ≈ 0.68 measures agreement between individual annotators; it is not a numerical upper bound on a model's macro-F1 against the majority-vote labels (κ is chance-corrected, F1 is not, and the gold label is a majority of three). Read it as evidence of label noise and a reason for humility in error analysis. Never relabel examples by intuition.

## 5. Populations and counts

### 5.1 Benchmark population `P_bench` (primary)

`P_bench` = the rows of `full_meta_data/preprocessed/{train,dev,test}.csv`, in file order. It is the population behind the paper's tables. Model inputs come from its raw columns (`comment`, `description`, `category`), not from `clean_*`.

✔ Class counts:

| Class | Train | Dev | Test | Total |
|---|---:|---:|---:|---:|
| NO-SPAM | 10,507 | 1,182 | 2,911 | 14,600 |
| SPAM-1 | 211 | 17 | 54 | 282 |
| SPAM-2 | 1,103 | 120 | 309 | 1,532 |
| SPAM-3 | 2,463 | 270 | 689 | 3,422 |
| **Total** | **14,284** | **1,589** | **3,963** | **19,836** |

Consequences: SPAM-1 is 1.48% of Train (imbalance ratio NO-SPAM:SPAM-1 ≈ 49.8:1); Dev has 17 SPAM-1 rows and cannot be a tuning target; one Test SPAM-1 example moves its recall by 1.85 points; "always NO-SPAM" reaches 73.45% Test accuracy but only 21.17% macro-F1.

**Discrepancy with the paper.** v2 paper Table 2 lists Train NO-SPAM 10,490 and SPAM-3 2,480. The artifact has 10,507 and 2,463 (same totals; Dev and Test match exactly). Use the artifact and cite the discrepancy in the report.

### 5.2 Raw population `P_raw` (supplementary)

✔ Raw v2 files: 14,306 / 1,590 / 3,974 = 19,870 rows. `P_bench` ⊂ `P_raw` with identical labels and order. ✔ The 34 raw rows missing from `P_bench` (Train 22: 5 NO-SPAM, 17 SPAM-3; Dev 1: NO-SPAM; Test 11: 3 NO-SPAM, 1 SPAM-2, 7 SPAM-3) are comments that the authors' stopword removal reduced to empty text, mostly very short ("tốt", "được", "rất thích"; the longest, 299 characters, repeats "Tốt").

Rules: never train on these 34 rows silently; report the 11 Test rows once as a supplementary slice after the main Test event; use them as API edge-case fixtures, because users will type such reviews.

### 5.3 v1 relation

✔ v1 files have the same split sizes as v2 raw (14,306/1,590/3,974) but a different row-to-split assignment: only 8.1% of v2 Dev texts and 38.6% of v2 Test texts appear in the v1 split of the same name. Where the same text occurs, labels agree (≥ 99.98%). v1 metrics (72.17 four-class macro-F1) and v2 metrics are therefore **not** a controlled comparison.

## 6. Products, platforms and categories

✔ `P_raw` contains 1,716 products (`product_key`): Shopee 766 products / 10,843 rows, Tiki 950 / 9,027. The v2 paper says metadata came from Shopee; the artifact shows both platforms. Record this discrepancy.

✔ Reviews per product: median 14, mean 11.6, max 25. ✔ 1,669 unique descriptions for 1,716 products, but one description is shared by up to 19 products (a Tiki boilerplate text). ✔ In `P_bench` Train, joining products that share a normalized description gives 1,637 groups from 1,684 products; 25 groups hold several products (72 products, 530 rows; the largest has 19 products and 133 rows). Product-group CV uses these groups (ML_SPEC §5.1, D-23).

✔ Product overlap in `P_bench` (no labels used):

| Split | Rows whose product also appears in Train | Products seen in Train |
|---|---:|---:|
| Dev | 1,578 / 1,589 (99.3%) | 996 / 1,006 |
| Test | 3,935 / 3,963 (99.3%) | 1,460 / 1,484 |

The official split therefore measures **within-product generalization**. It cannot support a claim about unseen products, and a model with access to the description can learn per-product label priors. ML_SPEC §5 makes product-group cross-validation mandatory for this reason.

✔ Train-only label shares by platform (`P_bench` Train):

| Platform | Rows | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 |
|---|---:|---:|---:|---:|---:|
| Shopee | 7,765 | 62.8% | 2.50% | 7.4% | 27.3% |
| Tiki | 6,519 | 86.4% | 0.26% | 8.2% | 5.3% |

Platform is a strong shortcut. It is excluded from model inputs, and every error analysis is broken down by platform.

✔ Categories (12): Thời Trang, Điện Tử, Khác, Điện Thoai - Máy Tính, Sắc Đẹp, Nhà Cửa - Đời Sống, Đồ Chơi, Thể Thao, Máy Ảnh, Phương Tiện, Giày Dép, Sách (spelling as in the data). ✔ Train SPAM-3 share ranges from 7.6% to 28.8% across categories, so category is also a prior-shift variable.

## 7. Data quality and leakage audit

✔ Results on `P_raw` (no model decisions were made from labels outside Train):

| Check | Result | Action |
|---|---|---|
| Empty `comment`/`description`/`category`/`product_name`; `nan`-like `comment`/`description`/`category` | 0 | Keep the check in the loader, for every column |
| `label` vs `spam_label` consistency | Consistent on every row | Use `spam_label` only |
| Exact duplicate review texts (NFC + whitespace-normalized) | 71 rows in 33 groups, mostly very short ("Hài lòng", "tốt") | Keep; flag in EDA |
| Duplicate groups with conflicting labels | 2 ("Hài lòng": SPAM-2 vs SPAM-3; "rất hài lòng": SPAM-3 ×3 vs NO-SPAM) | Cite as annotation-noise evidence; never relabel |
| Dev/Test texts also present in Train | Dev 5, Test 7 | Report; do not remove official rows |
| Dev/Test descriptions also present in Train | Dev 1,579, Test 3,948 (same products) | Explains §6 overlap |
| Reviews containing URLs | 138 | Keep as a feature; redact in screenshots |
| Reviews containing phone-number-like strings | 55 | Redact in report figures and slides |

✔ **Extended audit (2026-10-24, [`scripts/data_audit.py`](../scripts/data_audit.py), output [`reproducibility/DATA_AUDIT.json`](../reproducibility/DATA_AUDIT.json); counts only, Dev and Test label-free).** A near-duplicate is a pair whose character 5-gram sets (NFC, lowercase, whitespace collapsed) have Jaccard ≥ 0.8, computed for texts with at least 10 distinct 5-grams:

| Check (`P_bench` unless stated) | Result | Action |
|---|---|---|
| Near-duplicate pairs inside Train | 447 pairs involving 216 rows; 18 pairs carry different labels | Keep; template and annotation-noise evidence (Train only) |
| Dev / Test rows with a near-duplicate in Train | Dev 15 of 1,525 eligible; Test 53 of 3,824 | Report; never remove official rows |
| Dev / Test rows equal to a Train text: case-sensitive key / case-insensitive key | Dev 5 / 13, Test 6 / 36 (the table above counts `P_raw`, hence Test 7) | Report both definitions |
| Reviews not in NFC | Train 215, Dev 28, Test 73 | Fixed by step 1 of `project_light_v1` |
| Reviews without any letter after step 3 (emoji, digits or symbols only) | Train 56, Dev 4, Test 13 | Valid inputs; part of the SPAM-3 signal |
| Unique descriptions: not NFC / HTML entities / control characters / zero-width characters / replacement character | 988 / 145 / 5 / 7 / 1 of 1,669 | Entities are kept by `project_light_v1`; decision D-38 proposes decoding them |
| UIT-ViSD4SA invalid spans | all 122 have `end > len(text)`, none has `start ≥ end`; one per comment | Keep tags, skip in evidence scoring (§13.4) |
| UIT-ViSD4SA ↔ ViSpamReviews | 0 exact; 1 UIT text near 2 ViSpamReviews rows | None |
| VietTrust-Eval product groups (D-23) | 40 products in 39 groups; 7 other Train products (36 rows) share a group with them | Exclude them from any in-domain pool built around VietTrust-Eval (D-39) |

Additional rules:

- Near-duplicate detection (for example MinHash on character 5-grams) may be added as a Train-only EDA item with a recorded threshold. Never delete Dev/Test rows.
- Product descriptions were collected after the reviews were written, so they may not describe the product at review time. Treat context results as retrospective.
- The product-key fold manifest is the leakage control for CV (ML_SPEC §5).

## 8. Train-only exploratory facts

Statistics that could influence modelling choices are computed on `P_bench` Train only. ✔ Values:

| Quantity | p50 | p90 | p95 | p99 | max |
|---|---:|---:|---:|---:|---:|
| Review length (characters) | 93 | 262 | 300 | 500 | 1,089 |
| Review length (whitespace syllables) | 20 | 57 | 68 | 111 | 182 |
| Description length (characters) | 1,684 | 3,256 | 4,319 | 6,385 | 17,084 |
| Description length (whitespace syllables) | 315 | 627 | 753 | 1,133 | 2,925 |

- 1.25% of Train reviews exceed 100 syllables; none exceeds 182. Review truncation at 256 tokens should be rare for every backbone — confirm with each pinned tokenizer.
- 73.7% of descriptions exceed 200 syllables, so most need more than one 256-token window (ML_SPEC §6.2).
- ✔ **Copy-paste signal.** Share of the review's character 5-grams that also occur in its product description, mean by class: NO-SPAM 0.092, SPAM-1 0.248, SPAM-2 0.102, SPAM-3 0.058. Containment above 0.8 occurs in 10.4% of SPAM-1 reviews and 0.02% of NO-SPAM reviews. This motivates context features beyond product identity (ML_SPEC §4.3, §6). These facts are computed by `scripts/data_facts.py` on lowercased, whitespace-collapsed raw text; the model feature (ML_SPEC §4.3) uses the step-3 text of §9.1, so its values may differ slightly.
- ✔ Rating: 93.3% of Train reviews have 5 stars. Rating is not a core input.

Required EDA figures for the report (Train only): class distribution; length histograms by class (log scale); platform × class and category × class bars; copy-containment by class; reviews per product; top n-grams per class after removing PII; examples per class (redacted).

## 9. Preprocessing profiles

### 9.1 `project_light_v1` (all project models M1–M5)

Deterministic, versioned, identical in training and serving:

1. Unicode NFC.
2. Map every Unicode whitespace character to a space; collapse runs; strip ends.
3. Remove C0/C1 control characters (except those already mapped to spaces).
4. Keep case, emoji, punctuation, repeated characters, teencode, URLs and numbers. No stopword removal, no lowercasing.
5. Tone normalization as recommended for PhoBERT, then VnCoreNLP RDRSegmenter word segmentation (`py_vncorenlp`, pinned version and model files). The segmented text feeds PhoBERT and the word n-gram branch of M1/M2; ViSoBERT and BamiBERT read the step-3 text, without tone normalization or segmentation, as in their papers (ML_SPEC §6.0); the step-3 text feeds character n-grams, M3 features and copy containment.

Rejected input: after step 3 the review is empty, or the backbone's tokenization yields no token other than special tokens. Such inputs return HTTP 422 at serving time. None is expected in `P_bench` (no review is empty); the loader asserts it.

### 9.2 `paper_reproduction` (R1 only)

Use the authors' `clean_tokenized_comment` column as the input text, unchanged. This reproduces the paper's input exactly without guessing their script.

### 9.3 Version control

Store `preprocess_version`, segmenter version and model-file hashes, tone-normalization table hash, and the transform order in every run record and in the serving bundle.

## 10. Context eligibility

`E(x)` = description present and, after `project_light_v1` (+ segmentation for PhoBERT), it contains at least one non-special token of the backbone in use. It never depends on labels.

✔ Every `P_bench` row has a non-empty description, so `E` is expected to hold for 100% of rows; verify after preprocessing and record the count. If it is 100%, M4 trained on all rows is the matched review-only control for M5 and no extra `M4_E` model is required. If it is below 100%, train `M4_E` on exactly the eligible rows (ML_SPEC §6.4).

At serving time, missing or unusable descriptions route to M4 with a warning (SYSTEM_SPEC §3.3).

## 11. Rights and privacy

- The repository README states the data is for research purposes; the repository has no LICENSE file; the Hugging Face copies are gated. Use the data only for this course study, cite both papers, and do not redistribute rows.
- The same rules apply to UIT-ViSD4SA (§13.4) and to VietTrust-Eval and VietTrust-Anchor, whose annotations are derived from ViSpamReviews rows (§14.5, §16.5).
- Never commit raw or processed rows, row-level predictions, duplicate hashes or row-level product keys. Never bake data into the Docker image or frontend.
- `vinai/phobert-base` is MIT-licensed. `vinai/phobert-base-v2` is AGPL-3.0 and must not be swapped in without a licensing decision. `Qualcomm-AI-Research/BamiBERT` is released under BSD-3-Clause-Clear plus the Qualcomm responsible-AI licence (research and educational use). `uitnlp/visobert` names no licence on its model card; its paper says it is available for research purposes. Training and evaluating it in this non-commercial study is research use; serving it in the public demo needs a recorded confirmation (ROADMAP D12: ask the authors, or record the card's terms). If that is not obtained, the deployed app ships M4 on the clearly licensed backbone with the higher `cv3_row` screen score (PhoBERT-base or BamiBERT; its seed-42 refit is in the Test registry, ML_SPEC §10.1). This fallback is fixed and recorded at the design freeze G2, never chosen from Test results; it is then calibrated on Dev like M4 (ML_SPEC §8), and ViSoBERT stays a reported research result. The app's model page states the licence of the shipped backbone.
- Trained weights are derived from research-only data: share them privately with the instructor (private Kaggle dataset or private Drive link), not as a public model card.
- Redact phone numbers, URLs, shop names and order codes in every screenshot, figure and slide.

## 12. Public vs private artifacts

| Public in the repository | Private (`data/`, `artifacts/` or private storage) |
|---|---|
| Schema description, aggregate counts, `DATA_FACTS.json`, `INSIGHT_DATA_FACTS.json`, fold- and sample-manifest **hashes**, annotation guideline, agreement statistics, configs, aggregate metrics, figures without raw text | Raw/processed rows, fold manifests with row IDs, the VietTrust-Eval, VietTrust-Swap and VietTrust-Anchor manifests and annotations, VietTrust-Live rows and labels, product keys per row, predictions, logits, duplicate lists, access tokens |

`.gitignore` is not a security control; run a secret and data scan before every release (SYSTEM_SPEC §6, §9.3).

## 13. Aspect-sentiment data: UIT-ViSD4SA

### 13.1 Source and acquisition

| Item | Source |
|---|---|
| Paper | Kim Nguyen Thi Thanh, Sieu Huynh Khai, Phuc Pham Huynh, Luong Phan Luc, Duc-Vu Nguyen, Kiet Van Nguyen (2021), *Span Detection for Aspect-Based Sentiment Analysis in Vietnamese*, PACLIC 35, pp. 318–328 — <https://aclanthology.org/2021.paclic-1.34> |
| Data | <https://github.com/kimkim00/UIT-ViSD4SA>, files `data/train.jsonl`, `data/dev.jsonl`, `data/test.jsonl` (JSON Lines: `text`, `labels` = list of `[start, end, "ASPECT#POLARITY"]` character spans) |

```bash
git clone https://github.com/kimkim00/UIT-ViSD4SA.git data/raw/UIT-ViSD4SA
```

No commit hash was recorded when these facts were computed, so the files are pinned by content. ✔ SHA-256:

| File | SHA-256 |
|---|---|
| `data/train.jsonl` | `5c958ea9fea7ce200851d8e358596f98f423c6f80850e348772e820cda76c7a3` |
| `data/dev.jsonl` | `b6c423509120eaa3e00e650c095fb8f05a55910e72cf6fdf3f7e502f1c5c12d0` |
| `data/test.jsonl` | `81a4620c9551e6994cda0d55887ee8871e5733c9a62d31f240674050ba7d9e92` |

Record the commit hash of the clone in `reproducibility/decisions.md` when the data is first downloaded (ROADMAP D08). Mismatching hashes → stop.

### 13.2 Content

Customer feedback about smartphones from a large Vietnamese e-commerce website (many comments mention the retailer's in-store staff), annotated with spans for ten aspects — `SCREEN, CAMERA, FEATURES, BATTERY, PERFORMANCE, STORAGE, DESIGN, PRICE, GENERAL, SER&ACC` (service and accessories) — and three polarities `POSITIVE, NEUTRAL, NEGATIVE`.

✔ Counts:

| | Train | Dev | Test | Total |
|---|---:|---:|---:|---:|
| Comments (files) | 7,785 | 1,112 | 2,225 | 11,122 |
| Comments (README and paper) | 7,784 | 1,113 | 2,225 | 11,122 |
| Spans | 24,771 | 3,582 | 7,043 | 35,396 |
| Comments without any span | 160 | 26 | 39 | 225 |
| Spans with invalid offsets (`end > len(text)` or `start ≥ end`) | 81 | 14 | 27 | 122 |

Use the files; cite the one-comment Train/Dev discrepancy with the README. ✔ No unknown tag occurs. ✔ Duplicate normalized texts across splits: Train–Dev 1, Train–Test 2, Dev–Test 0 (keep; report).

✔ Train comment-level pair counts (a comment counts once per pair):

| Aspect | Positive | Neutral | Negative |
|---|---:|---:|---:|
| SCREEN | 501 | 41 | 393 |
| CAMERA | 1,240 | 271 | 637 |
| FEATURES | 829 | 98 | 1,633 |
| BATTERY | 2,168 | 281 | 1,269 |
| PERFORMANCE | 2,390 | 268 | 1,620 |
| STORAGE | 57 | 18 | 18 |
| DESIGN | 1,022 | 47 | 359 |
| PRICE | 520 | 230 | 211 |
| GENERAL | 3,617 | 254 | 850 |
| SER&ACC | 1,355 | 35 | 395 |

✔ Further Train facts: 515 comments carry the same aspect with two different polarities (mixed opinions), so labels are multi-label per polarity, not one polarity per aspect; median 3 aspects per comment; comment length p50 129 / p90 279 / p99 466 characters (29 / 64 / 106 whitespace syllables), so 256 PhoBERT tokens suffice; span length p50 22 / p90 65 characters.

### 13.3 Why UIT-ViSD4SA and not UIT-ViSFD

UIT-ViSFD (Phan et al., KSEM 2021; 11,122 comments, comment-level labels; `https://github.com/LuongPhan/UIT-ViSFD`, file `UIT-ViSFD.zip`, ✔ SHA-256 `d3c068814d23b11473c6bf774a81ffe1916b304501ac10e0c99fcd15f11a16a8`) comes from the same comment pool. Reproduce the check with `--visfd` (data/README.md). ✔ 10,093 UIT-ViSD4SA texts also occur in UIT-ViSFD, but only 5,398 of them have a UIT-ViSFD copy in the split with the same name and only 4,736 a copy with the same comment-level label set (for example 1,423 UIT-ViSD4SA Train texts are UIT-ViSFD Test texts; 8 UIT-ViSFD texts occur in more than one split). Mixing the two corpora, or pretraining on one and testing on the other, leaks test texts into training. Decision D-14: train and evaluate on UIT-ViSD4SA only; UIT-ViSFD is cited, not used. UIT-ViSD4SA is preferred because its spans allow the evidence-clause evaluation (ML_SPEC §16.4).

✔ No UIT-ViSD4SA text occurs in ViSpamReviews (exact normalized match), so the two layers share no rows.

### 13.4 Rules

- Read with a JSON Lines parser; keep the files' split assignment; never move comments between splits.
- Comment-level gold = the set of span tags of the comment (ML_SPEC §16.1). Spans with invalid offsets keep their tag for comment-level labels and are excluded from span-level evidence scoring (counts above).
- Domain shift is expected: the corpus covers smartphones bought at one retailer, while VietTrust analyses marketplace reviews of many products. The in-domain check is VietTrust-Eval (§14).
- Rights: the paper describes the data as freely available for research; the repository README carries no license file. Same handling as §11: research use only, cite the paper, do not redistribute rows.

## 14. In-domain evaluation set: VietTrust-Eval

### 14.1 Purpose

ViSpamReviews has no aspect labels and UIT-ViSD4SA has no spam labels or product grouping. VietTrust-Eval adds aspect × sentiment labels to every Train review of a sample of ViSpamReviews products, so one set measures ReviewInsight on marketplace text (RQ4) and the effect of ReviewGuard on product summaries (RQ5a) with the corpus's own spam labels as the routing oracle. A three-way product-match label on the same reviews and the VietTrust-Swap pairs (§14.6) measure MatchGate (RQ5b).

### 14.2 Sample (frozen)

✔ Drawn by `scripts/insight_data_facts.py` (seed 2026) from `P_bench` **Train** only, so no Dev or Test row is touched:

| Step | Rule | Result |
|---|---|---:|
| Category | `category = "Điện Thoai - Máy Tính"` (phones, computers, accessories — the category closest to UIT-ViSD4SA) | 1,642 rows, 219 products |
| Eligibility | products with ≥ 5 Train rows | 160 products, 1,500 rows |
| Sample | `numpy.random.default_rng(2026).choice(sorted keys, 40, replace=False)` | 40 products |
| Subsets | first 10 sampled products → `dev`, other 30 → `test` (the sample order of `chosen` is the product order `product_index` 0–39 used by the annotation files and by ML_SPEC §17.7; the manifest stores only row IDs and subsets, so the order is recomputed from the same sampler and checked against the manifest) | below |

✔ Composition (ViSpamReviews gold labels):

| Subset | Products | Reviews | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 | Products with ≥ 1 spam review |
|---|---:|---:|---:|---:|---:|---:|---:|
| dev | 10 | 84 | 71 | 1 | 8 | 4 | 8 |
| test | 30 | 302 | 214 | 3 | 28 | 57 | 24 |

✔ Manifest SHA-256 (row IDs and subset, private file `data/manifests/viettrust_eval.json`): `bfb250743c884a8e18efb4f195510c6b473b0f9d5e0c079555037874d6002c8d`.

SPAM-1 appears only 4 times; VietTrust-Eval cannot evaluate SPAM-1 handling and the report must say so.

### 14.3 Annotation protocol

1. Guideline = the UIT-ViSFD/UIT-ViSD4SA aspect definitions and span rule, with project rules for polarity and for marketplace cases, written in Vietnamese with the team's own examples: [`docs/annotation/HUONG_DAN_GAN_NHAN.md`](annotation/HUONG_DAN_GAN_NHAN.md). Aspects that do not fit a product (for example `CAMERA` for a keyboard) are simply absent. The guideline is frozen once test annotation starts.
2. Unit = one review. Label = set of `ASPECT#POLARITY` pairs plus, for each pair, one or more shortest character spans that express it.
3. Calibration round: both annotators label the same 50 UIT-ViSD4SA **Train** comments and compare with the gold labels; discuss differences; repeat once if pair agreement with gold is below 0.7 F1.
4. Aspect pass: both annotators independently label the reviews **blind to the ViSpamReviews label, to every model prediction and to each other**; dev first (weeks 4–7), test only **after the rule and insight freeze G2a** (week 8, PROJECT_SPEC §10), so no ReviewInsight, MatchGate or aggregation choice can see test labels (ReviewGuard never uses VietTrust-Eval labels). The annotation tool shows only the review text and the product name and category. Every display of labelled Train examples (EDA example tables, top n-grams with examples, error-analysis samples) excludes VietTrust-Eval dev rows until dev annotation ends and test rows until test annotation ends, filtered by the manifest.
5. Agreement: Cohen's κ per aspect on aspect presence and per pair on the 30 binary `ASPECT#POLARITY` labels (where both annotators have enough positives), plus the exact-match rate of polarity sets where both marked the aspect; report them with supports. Then adjudicate every disagreement together and store the adjudicated set; the adjudicated labels are the gold labels.
6. Product-match label `match_gold`, given in a separate **match pass** (item 8), for every review judged against its own product: `MATCH` (gives an opinion about this product or about a feature it can have, including short generic praise such as "sản phẩm tốt"), `MISMATCH` (clearly about another kind of product or a feature this product cannot have) or `NONE` (no product opinion at all — only shop or delivery, random characters, advertising — or undecidable). It is independent of the spam label: a `MISMATCH` review is not relabelled `SPAM-3`. Agreement: Cohen's κ on the three values; disagreements adjudicated like the aspect labels. It defines the reference `C*_rel` (ML_SPEC §17.3) and the natural MatchGate evaluation (ML_SPEC §17.7).
7. Product type: each of the 40 products gets one type from the guideline's fixed list (both annotators, adjudicated). It is the gold for MatchGate's target-type step and splits VietTrust-Swap into same-type and different-type pairs.
8. Match pass: for each subset, the natural items (each review with its own product) and the VietTrust-Swap items (§14.6) are mixed and shuffled with a fixed seed, so an annotator cannot tell which items are re-paired; each item shows only the review text and a product's name and category. Report the share of `NONE` labels and MatchGate's output on gold-`NONE` items, because `NONE` removes hard cases from both recall and false rejections. If a third person is available, they label a random 50 test items blind; report that κ as well.

Time estimate per annotator (realistic, not optimistic): about 45 seconds per review in the aspect pass and 10 seconds per item in the match pass. VietTrust-Eval: 386 × 45 s + 772 × 10 s ≈ 7.0 hours (≈ 7.6 hours with the 50-comment calibration round); the test part, done in weeks 8–10, is 302 × 45 s + 604 × 10 s ≈ 5.5 hours. Plus adjudication and VietTrust-Live (§15).

### 14.4 Use

| Subset | Allowed use |
|---|---|
| dev (10 products, 84 reviews, 84 swap pairs) | Product-type list checks (first 5 dev products only), the MatchGate runtime rule (last 5 dev products, ML_SPEC §17.7), choosing the runtime ReviewInsight model (ML_SPEC §16.6), debugging the report; may be inspected freely. The I0 lexicon is never edited from these reviews |
| test (30 products, 302 reviews, 302 swap pairs) | Evaluated **once** in the Test event (ML_SPEC §10.2, §17); never inspected for design |

Because these rows belong to ViSpamReviews Train, the guard predictions used for them are product-group out-of-fold predictions (ML_SPEC §17.2), never predictions of a model that trained on the same product.

### 14.5 Privacy

The manifest, annotations and any per-review output are private (§12). Report only aggregate numbers and redacted, paraphrased examples.

### 14.6 VietTrust-Swap: controlled product-mismatch pairs

Natural wrong-product reviews are expected to be rare in 386 reviews, too rare to measure a mismatch detector. VietTrust-Swap re-pairs every VietTrust-Eval review with **one other product of the same subset**, so dev and test never mix and every pair stays inside one category of related products (phones, accessories, storage, software…), which yields both easy (different-type) and hard (same-type) pairs.

✔ Drawn by `scripts/insight_data_facts.py`: for each manifest row in order, `numpy.random.default_rng(2027).integers` picks a target among the other products of the row's subset.

| Subset | Pairs | Pairs received per product (min / median / max) |
|---|---:|---|
| dev | 84 | 6 / 7.5 / 14 |
| test | 302 | 4 / 10.0 / 16 |

✔ Manifest SHA-256 (row ID, subset, target product key; private file `data/manifests/viettrust_swap.json`): `48b279c0ec7e19e5819a410a7624424343b207490c5ad47e3a4f23236714db4f`.

Annotation: each pair gets `match_gold` (§14.3 item 6) **judged against the target product**, inside the shuffled match pass (§14.3 item 8); the tool shows the review text with the target product's name and category only. Re-pairing does not make a pair a mismatch — a review of one phone often fits another phone — so only human `MISMATCH` labels count as mismatches. Rules: test pairs are annotated only after G2a; no MatchGate resource is built from test products or test pairs; results on VietTrust-Swap are a **controlled stress test**, never an estimate of how often wrong-product reviews occur on marketplaces.

## 15. Recent review set: VietTrust-Live

### 15.1 Purpose

ViSpamReviews was collected around 2021. VietTrust-Live is a small set of **recent** public reviews (2025–2026) that the team collects and labels itself, for two uses only: (1) an out-of-time check of ReviewGuard (RQ3c: does macro-F1 hold on today's reviews?); (2) realistic demo products and the product-page import of the app (SYSTEM_SPEC §3.6). It is never used for training, tuning or any design choice.

### 15.2 Collection (gate: terms check first)

1. **Terms check before any request.** Read the marketplace's terms of use and `robots.txt`, check whether its public product and review endpoints may be read for non-commercial research, and record the result, date and links in `reproducibility/decisions.md`. If reading is not allowed, stop: VietTrust-Live and the import feature are dropped and RQ3c is reported as untested (PROJECT_SPEC §5).
2. **Scope.** 20 products from the category closest to "Điện Thoai - Máy Tính" (phones, computers, accessories), chosen by a fixed rule written before collection (for example the first 20 products of a public category listing on a recorded date, skipping duplicates and products with fewer than 5 reviews with text, the VietTrust-Eval threshold of §14.2); for each product, its name, category, description and at most 15 most recent reviews with text: at most 300 reviews. The rule records the platform, the listing URL, its sort order and the date. Every Live product takes the category input "Điện Thoai - Máy Tính"; a missing or unusable description routes to M4 as in §10.
3. **Politeness.** Only public pages or endpoints that need no login; at most one request per second; a descriptive User-Agent; no circumvention of any limit; the raw responses are kept privately for reproducibility.
4. **Personal data.** Keep only review text, star rating, date and product fields. Drop reviewer names, user IDs, avatars, images and order data on ingestion; replace phone numbers, emails and URLs in review text with placeholders. The same rule applies to the app's import feature, which keeps nothing after the response.
5. **Fingerprint.** Store the SHA-256 of the cleaned set and the collection date in `reproducibility/LIVE_FACTS.json` (counts only, no text).

### 15.3 Labels

Both annotators label every review with one of the four ViSpamReviews classes, following the definitions in §4 and the class examples of the v1 paper, **blind to model predictions**; then Cohen's κ and adjudication. About 15 seconds per review: ≤ 300 reviews ≈ 1.25 hours per person. Labelling happens after G2 and before the Test event, like any test set. The 167 VietTrust-Anchor rows (§16) are mixed into the same pass and shuffled with a fixed seed, so the annotators cannot tell which items are corpus rows: ≤ 467 items ≈ 1.95 hours per person.

### 15.4 Use and limits

Evaluated once in the Test event with the frozen runtime ReviewGuard: macro-F1 and per-class F1 with product-bootstrap intervals, compared with the Test-set result (RQ3c). The team's labels follow the same guideline as the corpus but are made by different people at a different time, and Live products are new to the model while 99.3% of Test rows come from Train products (§6). A drop between Test and Live therefore mixes three shifts. VietTrust-Anchor (§16) separates them; every row below uses the frozen runtime recipe:

| Step | Rows | Labels | Predictions | Differs from the previous step by |
|---|---|---|---|---|
| (a) | ViSpamReviews Test | Corpus | Runtime model | — |
| (b) | VietTrust-Anchor | Corpus | `gcv3_product` out-of-fold, as for VietTrust-Eval (ML_SPEC §17.2) | Unseen products, one category, fold models |
| (c) | VietTrust-Anchor | Team (adjudicated) | Same as (b) | Annotators |
| (d) | VietTrust-Live | Team (adjudicated) | Runtime model | Time (2021 → 2026), plus fold model vs runtime model |

Anchor values are weighted back to the label distribution of the anchor pool (weight of a row = pool count of its corpus label ÷ sample count of that label, §16.2), so (b) and (c) estimate the category's natural mix. Each value and the differences (c) − (b) and (d) − (c) get product-cluster bootstrap intervals (2,000 replicates, seed 2026). The decomposition is descriptive: no significance test, and H3c stays the comparison of (d) with (a). If Live comes from one platform, (a), (b) and (c) are also reported on that platform's rows. The report gives κ for both sets. With at most 300 reviews and very few `SPAM-1`, per-class results for rare classes are descriptive only.

### 15.5 Privacy and rights

The collected reviews are private research data: never committed, never shown on the public demo page and never redistributed. The public demo uses team-written example products; the import feature processes a user-supplied product link on request and stores nothing.

### 15.6 Collected set (frozen)

✔ Collected from Tiki on 2026-10-23 by [`scripts/collect_live.py`](../scripts/collect_live.py) under the rule committed before the first request (`reproducibility/decisions.md`, ROADMAP D10 and D11); counts in [`reproducibility/LIVE_FACTS.json`](../reproducibility/LIVE_FACTS.json). 87 requests, none refused.

| Tiki category | ID | Quota | Listed items examined | Selected | Shortfall |
|---|---:|---:|---:|---:|---:|
| Điện Thoại - Máy Tính Bảng | 1789 | 8 | 106 | 4 | 4 |
| Laptop - Máy Vi Tính - Linh kiện | 1846 | 2 | 26 | 2 | 0 |
| Thiết Bị Số - Phụ Kiện Số | 1815 | 10 | 25 | 10 | 0 |

✔ 16 products and 178 reviews (5 to 15 per product, median 12.5), written between 2025-02 and 2026-10; ratings 1★ 10, 2★ 1, 3★ 3, 4★ 13, 5★ 151; review length p50 38 and p90 108 characters (Train: 93 and 262, §8); every product has a description; no phone number, email or URL was found in the kept review texts. Dataset SHA-256 (private file `data/live/viettrust_live.json`): `3768cb000acb25c71bc18ff77d4be3545a64b248e45ebd56e2bc20cdb585684a`.

The phone and tablet listing had only 4 eligible products (92 of its 106 items had fewer than 5 reviews), so the set holds 4 phones or tablets, 2 computers and 10 accessories instead of 8/2/10; the rule was not relaxed. The VietTrust-Live pass of §15.3 therefore has 178 + 167 = 345 items ≈ 1.44 hours per person. The set cannot be re-collected identically (listings and reviews change), so the private file with this hash is the dataset; keep a private backup.

### 15.7 Supplementary versions v2 and v3 (decisions D-33, D-34)

✔ Collected from Tiki on 2026-10-24 by [`scripts/collect_live_v2.py`](../scripts/collect_live_v2.py) with [`src/reviewtrust/data/tiki.py`](../src/reviewtrust/data/tiki.py) after a terms re-check (D-33), each under a rule file committed before its first request ([`configs/live/live_v2.yaml`](../configs/live/live_v2.yaml), [`configs/live/live_v3.yaml`](../configs/live/live_v3.yaml)). The D10 conditions are a cap on all versions together: at most 20 products and 300 reviews. Counts in [`reproducibility/LIVE_V2_FACTS.json`](../reproducibility/LIVE_V2_FACTS.json) and [`reproducibility/LIVE_V3_FACTS.json`](../reproducibility/LIVE_V3_FACTS.json).

| Version | Rule | Requests | Products | Reviews | Ratings 1★/2★/3★/4★/5★ | SHA-256 (private file) |
|---|---|---:|---:|---:|---|---|
| v2 | Phones and tablets only (category 1789), quota 4, text reviews since 2024-01-01 | 13 | 0 | 0 | — | `ff2d770d6973ec8bdb343f8bb5d4fb140b8c71ff766bff9e79d5c9b0b2ad5506` |
| v3 | v1 eligibility, quota 1 from 1846 and 3 from 1815 | 34 | 4 | 37 | 2 / 0 / 1 / 1 / 33 | `9aa6e75a248f4e93bb8f52fe44c942a29815090cfbdf081388cb122a7501893a` |

v2 is empty by rule: the phone and tablet listing held 110 items, 95 with fewer than 5 listed reviews, 4 already in v1, 3 repeats and 8 with at most 4 text reviews since 2024, so the v1 type shortfall is structural. v3 reviews date from 2025-02 to 2026-10. Every review page returned newest first (0 inversions in 37 + 87 adjacent pairs). No request was refused.

Use: v1 remains the primary RQ3c set (§15.4). v1 ∪ v3 (20 products, 215 reviews) is the secondary set, reported next to v1 with product-cluster bootstrap intervals. Leakage audit (`DATA_AUDIT.json`): no Live product ID occurs in ViSpamReviews; 2 Live products (1 in v1, 1 in v3) have exactly the normalized name of a corpus product under another Tiki ID, so every RQ3c Live number is also reported without them (pre-registered in D-34); the 31 Live reviews that equal a corpus text are short (27 have one or two words; the longest has 26 characters). The single labelling pass of §15.3 now holds 178 + 37 + 167 = 382 items (≈ 1.6 hours per person).

## 16. Annotator-shift anchor: VietTrust-Anchor

### 16.1 Purpose

VietTrust-Live is labelled by the team, the corpus by its authors. VietTrust-Anchor is a sample of ViSpamReviews Train rows that the team labels in the same blind pass as VietTrust-Live, so the gap between the team's labels and the corpus labels can be measured on 2021 text and separated from the temporal shift (§15.4, RQ3c). It also gives an independent estimate of how far the team's reading of the guideline differs from the authors' (κ ≈ 0.68 in the corpus, §4). It is never used to correct a corpus label (§4), to train, to tune or to choose anything.

### 16.2 Sample (frozen)

✔ Drawn by `scripts/insight_data_facts.py` (seed 2028, decision D-31) from `P_bench` **Train** rows of `category = "Điện Thoai - Máy Tính"`, the category of VietTrust-Eval and VietTrust-Live, after removing every row of the 40 VietTrust-Eval products. Stratified by corpus label with quotas NO-SPAM 80 and 40 per spam class (all rows when fewer exist): for each label in the order NO-SPAM, SPAM-1, SPAM-2, SPAM-3, `numpy.random.default_rng(2028).choice` over that label's row IDs in file order, without replacement; the same generator then permutes the list, so the manifest order reveals no label.

✔ Composition (ViSpamReviews gold labels):

| Set | Products | Rows | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 |
|---|---:|---:|---:|---:|---:|---:|
| Pool | 179 | 1,256 | 956 | 7 | 89 | 204 |
| Sample | 97 | 167 | 80 | 7 | 40 | 40 |
| Sample, Shopee | — | 73 | 27 | 4 | 12 | 30 |
| Sample, Tiki | — | 94 | 53 | 3 | 28 | 10 |

The pool holds only 7 SPAM-1 rows, so all of them are in the sample and SPAM-1 agreement is descriptive only. Weights back to the pool distribution (§15.4): NO-SPAM 956/80, SPAM-1 7/7, SPAM-2 89/40, SPAM-3 204/40.

✔ Manifest SHA-256 (row IDs only, in sample order; private file `data/manifests/viettrust_anchor.json`): `4a509cbc2147c6d81075ca5e8c1f6f0f9aa5ddfa944c91b24776796dfb9e78b3`.

### 16.3 Labels

1. Same unit, classes and guideline section as VietTrust-Live (§15.3; annotation guideline §11): one of the four ViSpamReviews classes per row.
2. Both annotators label **blind** to the corpus label, to every model prediction and to each other, **after G2** and in the single shuffled VietTrust-Live pass (§15.3). The tool shows only the review text, the product name and the category, and never marks which items are corpus rows. About 15 seconds per row: 167 rows ≈ 42 minutes per person.
3. Until anchor labelling ends, no labelled-example display (EDA example tables, top n-grams with examples, error-analysis samples) shows anchor rows; the filter that excludes VietTrust-Eval rows (§14.3 item 4) also reads this manifest.
4. Cohen's κ between the two annotators, then adjudication as for VietTrust-Live. The adjudicated label is the team label.
5. The anchor is labelled only if VietTrust-Live is labelled; when VietTrust-Live is dropped or cut (PROJECT_SPEC §5), the manifest stays recorded and unused.

### 16.4 Use

| Output | Definition |
|---|---|
| Team-vs-corpus agreement | Confusion matrix of team labels against corpus labels; per corpus class, the share of rows whose team label equals the corpus label, with Wilson 95% intervals and supports (stratification does not bias these shares) |
| Team-label macro-F1 | Macro-F1 of team labels scored against corpus labels, with the §16.2 weights |
| RQ3c decomposition | Steps (b) and (c) of §15.4 |

Every anchor number is reported next to its support and is descriptive. The report states the limits: the rows are older than the Live reviews, so an annotator may recognise their style; the anchor covers one category; the out-of-fold models of step (b) trained on two thirds of Train, and these rows took part in the cross-validation that chose the ReviewGuard recipe (the same mild selection effect as ML_SPEC §17.2).

### 16.5 Privacy

The manifest, the team labels and any per-row output are private (§12). Report only aggregate numbers and redacted, paraphrased examples.

## 17. Auxiliary resources and screened corpora

Decision D-37 records the screening of 2026-10-24; the dataset cards are in [`docs/data/DATASET_CARDS.md`](data/DATASET_CARDS.md).

| Resource | Role | Facts |
|---|---|---|
| ViLexNorm (EACL 2024), <https://github.com/ngxtnhi/ViLexNorm>, commit `1070c6b9b00830fad278f48d9797df9ae1c942ac`, CC BY-NC-SA 4.0 | Train split only → [`configs/text/informal_lexicon_v0.yaml`](../configs/text/informal_lexicon_v0.yaml): 265 informal tokens for coverage counts and robustness candidates; never a model input | ✔ 10,467 comment pairs (8,372 / 1,050 / 1,045); train SHA-256 `616757088b9103d6f39ea2f790e9469bde5c39f13cfcf0f676aaf840916fc8b1`; no text shared with ViSpamReviews |
| VietTrust-Shopee-Extra v1 (D-40), [`configs/data/shopee_extra_v1.yaml`](../configs/data/shopee_extra_v1.yaml) | Unlabelled development pool (never Test or holdout); scope change requested by the user, not a permission from Shopee | ✔ Source stopped on 2026-10-24: login wall on search, CAPTCHA (`scene=crawler_item`) on the home page; 0 products, 0 reviews; counts in [`reproducibility/SHOPEE_EXTRA_V1_FACTS.json`](../reproducibility/SHOPEE_EXTRA_V1_FACTS.json) |
| VietTrust-Tiki-Extra v1 (D-41–D-43), [`configs/data/tiki_extra_v1.yaml`](../configs/data/tiki_extra_v1.yaml) | Unlabelled development pool (never Test or holdout); excludes every Live product and the 950 Tiki products of the benchmark; Tiki has not granted permission (D-33 condition set aside by the user, D-41) | ✔ 151 products, 3,792 reviews (3,063 after the overlap audit), 1,030 requests; snapshot `d43` frozen; [`reproducibility/TIKI_EXTRA_V1_FACTS.json`](../reproducibility/TIKI_EXTRA_V1_FACTS.json) |
| VietTrust-TGDD-Extra v1 (D-41–D-44), [`configs/data/tgdd_extra_v1.yaml`](../configs/data/tgdd_extra_v1.yaml) | Unlabelled development pool (never Test or holdout); default review view is not chronological | ✔ 394 products, 5,768 reviews (5,121 after the audit), 3,849 requests; stopped at the 240-minute run limit (resumable); snapshot `d43` frozen; [`reproducibility/TGDD_EXTRA_V1_FACTS.json`](../reproducibility/TGDD_EXTRA_V1_FACTS.json) |
| VietTrust-HoangHa-Extra v1 (D-43), [`configs/data/hoangha_extra_v1.yaml`](../configs/data/hoangha_extra_v1.yaml) | Unlabelled development pool (never Test or holdout); no ratings or dates on the page | ✔ 428 products (phones/tablets only), 11,166 reviews (11,086 after the audit), 4,439 requests; stopped at the run limit (resumable); snapshot `d43` frozen; [`reproducibility/HOANGHA_EXTRA_V1_FACTS.json`](../reproducibility/HOANGHA_EXTRA_V1_FACTS.json) |
| ViOCD, <https://huggingface.co/datasets/tarudesu/ViOCD>, revision `25e1851683ebc407d28e5a2d514b7ae0eadd4e4b`, research use only | Audited, not used | ✔ 5,484 reviews (app 2,010, fashion 1,683, cosmetic 1,328, mobile 463), binary complaint label; 80 rows equal 40 ViSpamReviews texts (40 rows equal Test texts); 432 internal duplicate rows |
