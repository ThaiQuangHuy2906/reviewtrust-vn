# VietTrust — Data Specification

**Contract version:** 4.2.0 · **Date:** 2026-10-23 · **Evidence status:** each number marked ✔ comes from the real artifact. [`scripts/data_facts.py`](../scripts/data_facts.py) calculated the ViSpamReviews numbers (output [`reproducibility/DATA_FACTS.json`](../reproducibility/DATA_FACTS.json)). [`scripts/insight_data_facts.py`](../scripts/insight_data_facts.py) calculated the numbers of UIT-ViSD4SA, the VietTrust-Eval sample, the VietTrust-Swap pairing and the VietTrust-Anchor sample (output [`reproducibility/INSIGHT_DATA_FACTS.json`](../reproducibility/INSIGHT_DATA_FACTS.json)).

**Implementation status, 2026-11-09:** D03 loaders and D04 fold reconstruction passed local checks. Raw data, split assignments and frozen hashes did not change. D05 implements `project_light_v2` with a private cache for ViSpamReviews Train and UIT-ViSD4SA Train/Dev. The ReviewInsight baseline run reuses that cache and verifies UIT hashes before using Train/Dev. Refer to [PROJECT_STATUS](PROJECT_STATUS.md) for evidence and remaining work.

This file controls data facts. If a downloaded artifact does not agree with this file, do these steps before you train a model:

1. Stop.
2. Record the difference.
3. Regenerate the facts file.
4. Update this file.

VietTrust uses two public datasets and builds three of its own, each for one job:

| Dataset | Job | Sections |
|---|---|---|
| ViSpamReviews v2 | Train and evaluate ReviewGuard (four spam labels) | §1–§12 |
| UIT-ViSD4SA | Train and evaluate ReviewInsight (aspect × sentiment) | §13 |
| VietTrust-Eval (team-annotated, private) | In-domain evaluation of ReviewInsight, of MatchGate and of the end-to-end product report. Includes the VietTrust-Swap stress test | §14 |
| VietTrust-Live (team-collected and annotated, private) | Out-of-time check of ReviewGuard on recent marketplace reviews. Demo products | §15 |
| VietTrust-Anchor (team-annotated ViSpamReviews Train rows, private) | Keeps annotator shift apart from temporal shift in the VietTrust-Live comparison | §16 |

## 1. Sources

| Item | Source |
|---|---|
| v1 paper | Van Dinh, Luu, Nguyen (2022), *Detecting Spam Reviews on Vietnamese E-Commerce Websites*, ACIIDS 2022 (Springer) — arXiv 2207.14636 |
| v2 paper | Van Dinh, Luu (2024), *Metadata Integration for Spam Reviews Detection on Vietnamese E-Commerce Websites*, IJALP 34(1) — DOI 10.1142/S2717554524500024, arXiv 2405.13292 |
| Data + code | <https://github.com/sonlam1102/vispamdetection> (`dataset/`, `baseline/`, `meta-data/`) |
| Gated mirrors | Hugging Face `sonlam1102/vispamdetection` (v1) and `sonlam1102/vispamdetection2` (v2) |

Use v2, because it adds product metadata, which is necessary for RQ1. Use v1 only for literature context. The sources for the aspect layer are in §13.

## 2. Acquisition and fingerprints

Get the data from the author repository at commit `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4` (2026-01-28). This commit passed our checks. On Hugging Face, you must accept a gate. The two routes are permitted if the files have the same hashes.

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

Raw v2 file hashes are in `DATA_FACTS.json` (`files`). The zip contains macOS `__MACOSX/` and `.DS_Store` entries. When you extract the zip, do not extract these entries.

Read CSVs with `pandas.read_csv(path, keep_default_na=False)`. Thus, strings such as `NA` stay text. ✔ In the raw v2 files, no `comment`, `description`, `category` or `product_name` value is empty. Also, no value of the first three columns is a `nan`-like string (`scripts/data_facts.py` does a check of these columns).

## 3. Schema

✔ Raw v2 columns (11): `link, rating, comment, categories, category, product_name, description, num_sold, num_review, label, spam_label`.

✔ Preprocessed columns (17) add `clean_comment, clean_tokenized_comment, clean_product_name, clean_tokenized_product_name, clean_description, clean_tokenized_description`. An unpublished script made them (stopword removal, lowercasing, VnCoreNLP segmentation). ✔ The stopword list removes words that have meaning. For example, the first Train review "sản phẩm đúng quảng cáo. giao hàng hơi chậm nhg vẫn cho 5 sao" becomes "sản_phẩm quảng_cáo . giao hàng hơi chậm nhg 5" ("đúng", "vẫn cho" and "sao" are removed). This is one reason why project models keep stopwords (§9.1).

These are the canonical project fields (project-defined names). Keep the private raw→canonical map in `data/manifests/schema_map.json`.

| Canonical | Raw | Type | Rule |
|---|---|---|---|
| `row_id` | — | string | `"{split}:{zero-based row index in the benchmark file}"`. Not a text hash |
| `split` | file name | enum `train/dev/test` | Immutable |
| `review_text` | `comment` | string | Necessary model input |
| `label` | `spam_label` | int 0–3 | `0 NO-SPAM, 1 SPAM-1, 2 SPAM-2, 3 SPAM-3` ✔ |
| `label_binary` | `label` | int 0–1 | ✔ Equals `spam_label > 0` on each row. Not used as a separate target |
| `product_key` | `link` | string | `link` with query string removed and whitespace stripped. Contains the platform domain |
| `platform` | `link` | enum `shopee/tiki` | Derived from the domain. Audit field, **not** a model input |
| `product_description` | `description` | string | Core context input |
| `product_category` | `category` | string | Core context input (12 values ✔) |
| `product_category_path` | `categories` | list | Recorded as a Python-list string. Parse with `ast.literal_eval`. Ablation only |
| `product_name` | `product_name` | string | Ablation only (identity shortcut) |
| `rating` | `rating` | int 1–5 | Audit/ablation only |
| `num_sold`, `num_review` | same | int ≥ 0 | Not used in models (the scale is different between platforms, as the v2 paper says) |

Do not train a project model on the `clean_*` columns of the authors. The script that made them is not public. Thus, the deployed app cannot reproduce them. Only the reproduction run R1 uses them.

## 4. Labels

Definitions from the v1 paper (ViSpamReviews annotation guideline):

| Label | Meaning | Typical Train examples |
|---|---|---|
| `NO-SPAM` | Regular review true to the product | Opinion about quality, fit, taste |
| `SPAM-1` | Fake review written to mislead buyers (the guideline cites misleading negative comments and praise or promotion unrelated to the actual product) | Template praise. Text pasted from the product page |
| `SPAM-2` | Review only about brand, manufacturer, seller or delivery | "Giao hàng nhanh, đóng gói cẩn thận, ủng hộ shop" |
| `SPAM-3` | Not a review of the product | Random characters, emoji floods, promotions, one-word filler |

Annotation: three annotators, majority vote. Cohen's κ after guideline training: 0.72 (binary) and 0.68 (four-class).

κ ≈ 0.68 measures the agreement between individual annotators. It is not a numerical upper bound on the macro-F1 of a model against the majority-vote labels. κ is chance-corrected, F1 is not, and the gold label is a majority of three. Read κ as evidence of label noise and as a reason for humility in error analysis. Do not relabel examples by intuition.

## 5. Populations and counts

### 5.1 Benchmark population `P_bench` (primary)

`P_bench` is the rows of `full_meta_data/preprocessed/{train,dev,test}.csv`, in file order. It is the population of the tables in the paper. The model inputs come from its raw columns (`comment`, `description`, `category`), not from `clean_*`.

✔ Class counts:

| Class | Train | Dev | Test | Total |
|---|---:|---:|---:|---:|
| NO-SPAM | 10,507 | 1,182 | 2,911 | 14,600 |
| SPAM-1 | 211 | 17 | 54 | 282 |
| SPAM-2 | 1,103 | 120 | 309 | 1,532 |
| SPAM-3 | 2,463 | 270 | 689 | 3,422 |
| **Total** | **14,284** | **1,589** | **3,963** | **19,836** |

Consequences of these counts:

- SPAM-1 is 1.48% of Train (imbalance ratio NO-SPAM:SPAM-1 ≈ 49.8:1).
- Dev has 17 SPAM-1 rows. Thus, Dev cannot be a tuning target.
- One Test SPAM-1 example changes the SPAM-1 recall by 1.85 points.
- The model "always NO-SPAM" gets 73.45% Test accuracy, but only 21.17% macro-F1.

**Difference from the paper.** Table 2 of the v2 paper gives Train NO-SPAM 10,490 and SPAM-3 2,480. The artifact has 10,507 and 2,463. The totals are the same, and the Dev and Test counts are the same. Use the artifact, and cite the difference in the report.

### 5.2 Raw population `P_raw` (supplementary)

✔ Raw v2 files: 14,306 / 1,590 / 3,974 = 19,870 rows. `P_bench` ⊂ `P_raw`, with identical labels and order. ✔ 34 raw rows are missing from `P_bench` (Train 22: 5 NO-SPAM, 17 SPAM-3 · Dev 1: NO-SPAM · Test 11: 3 NO-SPAM, 1 SPAM-2, 7 SPAM-3). The stopword removal of the authors changed these comments to empty text. Most of them are very short ("tốt", "được", "rất thích"). The longest has 299 characters and repeats "Tốt".

Rules for these 34 rows:

- Do not train on them silently.
- After the main Test event, report the 11 Test rows one time, as a supplementary slice.
- Use them as API edge-case fixtures, because users will type such reviews.

### 5.3 v1 relation

✔ v1 files have the same split sizes as v2 raw (14,306/1,590/3,974) but a different row-to-split assignment. Only 8.1% of v2 Dev texts and 38.6% of v2 Test texts occur in the v1 split of the same name. Where the same text occurs, the labels agree (≥ 99.98%). Thus, v1 metrics (72.17 four-class macro-F1) and v2 metrics are **not** a controlled comparison.

## 6. Products, platforms and categories

✔ `P_raw` contains 1,716 products (`product_key`): Shopee 766 products / 10,843 rows, Tiki 950 / 9,027. The v2 paper says that the metadata came from Shopee, but the artifact shows the two platforms. Record this difference.

✔ Reviews for each product: median 14, mean 11.6, max 25. ✔ There are 1,669 unique descriptions for 1,716 products, but up to 19 products share one description (a Tiki boilerplate text). ✔ In `P_bench` Train, if you join the products that share a normalized description, you get 1,637 groups from 1,684 products. 25 groups have more than one product (72 products, 530 rows). The largest group has 19 products and 133 rows. Product-group CV uses these groups (ML_SPEC §5.1, D-23).

✔ Product overlap in `P_bench` (no labels used):

| Split | Rows with a product that also occurs in Train | Products that also occur in Train |
|---|---:|---:|
| Dev | 1,578 / 1,589 (99.3%) | 996 / 1,006 |
| Test | 3,935 / 3,963 (99.3%) | 1,460 / 1,484 |

Thus, the official split measures **within-product generalization**. It cannot support a claim about unseen products. Also, a model with access to the description can learn label priors for each product. For this reason, ML_SPEC §5 makes product-group cross-validation necessary.

✔ Train-only label shares by platform (`P_bench` Train):

| Platform | Rows | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 |
|---|---:|---:|---:|---:|---:|
| Shopee | 7,765 | 62.8% | 2.50% | 7.4% | 27.3% |
| Tiki | 6,519 | 86.4% | 0.26% | 8.2% | 5.3% |

Platform is a strong shortcut. It is not a model input. Divide each error analysis by platform.

✔ Categories (12): Thời Trang, Điện Tử, Khác, Điện Thoai - Máy Tính, Sắc Đẹp, Nhà Cửa - Đời Sống, Đồ Chơi, Thể Thao, Máy Ảnh, Phương Tiện, Giày Dép, Sách (spelling as in the data). ✔ The Train SPAM-3 share is between 7.6% and 28.8% across categories. Thus, category is also a prior-shift variable.

## 7. Data quality and leakage audit

✔ Results on `P_raw` (the team made no model decision from labels outside Train):

| Check | Result | Action |
|---|---|---|
| Empty `comment`/`description`/`category`/`product_name`, or `nan`-like `comment`/`description`/`category` | 0 | Keep the check in the loader, for each column |
| `label` vs `spam_label` consistency | Consistent on each row | Use `spam_label` only |
| Exact duplicate review texts (NFC + whitespace-normalized) | 71 rows in 33 groups, most of them very short ("Hài lòng", "tốt") | Keep. Flag in EDA |
| Duplicate groups with conflicting labels | 2 ("Hài lòng": SPAM-2 vs SPAM-3 · "rất hài lòng": SPAM-3 ×3 vs NO-SPAM) | Cite as annotation-noise evidence. Do not relabel |
| Dev/Test texts also present in Train | Dev 5, Test 7 | Report. Do not remove official rows |
| Dev/Test descriptions also present in Train | Dev 1,579, Test 3,948 (same products) | Explains §6 overlap |
| Reviews containing URLs | 138 | Keep as a feature. Redact in screenshots |
| Reviews containing phone-number-like strings | 55 | Redact in report figures and slides |

✔ **Extended audit (2026-10-24, `scripts/data_audit.py` (archived in the Git tag `archive/pre-rollback-e13f25d`), output [`reproducibility/DATA_AUDIT.json`](../reproducibility/DATA_AUDIT.json), counts only, Dev and Test label-free).** A near-duplicate is a pair of texts with character 5-gram sets (NFC, lowercase, whitespace collapsed) that have Jaccard ≥ 0.8. The audit calculates this only for texts with a minimum of 10 distinct 5-grams. Results:

| Check (`P_bench` unless stated) | Result | Action |
|---|---|---|
| Near-duplicate pairs inside Train | 447 pairs with 216 rows. 18 pairs have different labels | Keep. Template and annotation-noise evidence (Train only) |
| Dev / Test rows with a near-duplicate in Train | Dev 15 of 1,525 eligible. Test 53 of 3,824 | Report. Do not remove official rows |
| Dev / Test rows equal to a Train text: case-sensitive key / case-insensitive key | Dev 5 / 13, Test 6 / 36 (the table above counts `P_raw`, thus Test 7) | Report the two definitions |
| Reviews not in NFC | Train 215, Dev 28, Test 73 | Fixed by NFC normalization (step 1 of §9.1) |
| Reviews with no letter after step 3 (emoji, digits or symbols only) | Train 56, Dev 4, Test 13 | Valid inputs. Part of the SPAM-3 signal |
| Unique descriptions: not NFC / HTML entities / control characters / zero-width characters / replacement character | 988 / 145 / 5 / 7 / 1 of 1,669 | D-38 adopts entity decoding in `project_light_v2`; the raw audit counts stay unchanged |
| UIT-ViSD4SA invalid spans | all 122 have `end > len(text)`, none has `start ≥ end`. No comment has more than one | Keep tags, skip in evidence scoring (§13.4) |
| UIT-ViSD4SA ↔ ViSpamReviews | 0 exact. 1 UIT text near 2 ViSpamReviews rows | None |
| VietTrust-Eval product groups (D-23) | 40 products in 39 groups. 7 other Train products (36 rows) share a group with them | Do not include them in an in-domain pool built around VietTrust-Eval (D-39) |

Other rules:

- You can add near-duplicate detection (for example, MinHash on character 5-grams) as a Train-only EDA item with a recorded threshold. Do not delete Dev/Test rows.
- The dataset authors collected the product descriptions after the reviews were written. Thus, it is possible that a description does not agree with the product at the time of the review. Read context results as retrospective.
- The product-key fold manifest is the leakage control for CV (ML_SPEC §5).

## 8. Train-only exploratory facts

Calculate the statistics that can influence modeling choices only on `P_bench` Train. ✔ Values:

| Quantity | p50 | p90 | p95 | p99 | max |
|---|---:|---:|---:|---:|---:|
| Review length (characters) | 93 | 262 | 300 | 500 | 1,089 |
| Review length (whitespace syllables) | 20 | 57 | 68 | 111 | 182 |
| Description length (characters) | 1,684 | 3,256 | 4,319 | 6,385 | 17,084 |
| Description length (whitespace syllables) | 315 | 627 | 753 | 1,133 | 2,925 |

- 1.25% of Train reviews have more than 100 syllables. No review has more than 182. We expect review truncation at 256 tokens to be rare for each backbone. Confirm this with each pinned tokenizer.
- 73.7% of descriptions have more than 200 syllables. Thus, more than one 256-token window is necessary for most descriptions (ML_SPEC §6.2).
- ✔ **Copy-paste signal.** This signal is the share of the character 5-grams of a review that also occur in its product description. Mean by class: NO-SPAM 0.092, SPAM-1 0.248, SPAM-2 0.102, SPAM-3 0.058. Containment above 0.8 occurs in 10.4% of SPAM-1 reviews and 0.02% of NO-SPAM reviews. This gives a reason for context features other than product identity (ML_SPEC §4.3, §6). `scripts/data_facts.py` calculates these facts on lowercased, whitespace-collapsed raw text. The model feature (ML_SPEC §4.3) uses the step-3 text of §9.1. Thus, its values can be slightly different.
- ✔ Rating: 93.3% of Train reviews have 5 stars. Rating is not a core input.

The report must have these EDA figures (Train only):

- Class distribution
- Length histograms by class (log scale)
- Platform × class and category × class bars
- Copy-containment by class
- Reviews for each product
- Top n-grams for each class, after PII removal
- Examples for each class (redacted).

## 9. Preprocessing profiles

### 9.1 `project_light_v2` (all project models M1–M5)

This profile is deterministic and versioned. It is identical in training and serving:

Before step 1, apply Python's `html.unescape` exactly once to each review and description (D-38, adopted 2026-10-30). Then apply the steps below in their original order. For example, `Pin &amp; sạc` becomes `Pin & sạc`; `&amp;amp;` becomes `&amp;`. The historical `project_light_v1` has the same steps without entity decoding. The raw corpus files and the NFC/whitespace product-group rule of §6 do not change. Do not reuse a v1 preprocessing cache as v2.

1. Unicode NFC.
2. Change each Unicode whitespace character to a space. Change each run of spaces to one space. Remove the spaces at the two ends.
3. Remove C0/C1 control characters (but not the characters that step 2 changed to spaces).
4. Keep case, emoji, punctuation, repeated characters, teencode, URLs and numbers. Do not remove stopwords. Do not change the text to lowercase.
5. Do tone normalization as recommended for PhoBERT. Then, do VnCoreNLP RDRSegmenter word segmentation (`py_vncorenlp`, pinned version and model files). The segmented text goes to PhoBERT and to the word n-gram branch of M1/M2. ViSoBERT and BamiBERT read the step-3 text, without tone normalization or segmentation, as in their papers (ML_SPEC §6.0). The step-3 text also goes to the character n-grams, the M3 features and the copy containment.

Clause maps back to raw text include entity decoding. A decoded character maps to the complete original entity range. D05 tests must cover entity decoding together with NFC, whitespace and raw evidence offsets. Decoding does not change the annotation text or its gold offsets.

Rejected input: after step 3, the review is empty, or the tokenization of the backbone gives no token other than special tokens. At serving time, such inputs return HTTP 422. We expect no such input in `P_bench` (no review is empty). The loader asserts this.

### 9.2 `paper_reproduction` (R1 only)

Use the `clean_tokenized_comment` column of the authors as the input text, unchanged. This reproduces the input of the paper accurately, and it is not necessary to guess their script.

### 9.3 Version control

Keep `preprocess_version`, the segmenter version and model-file hashes, the tone-normalization table hash and the transform order in each run record and in the serving bundle.

## 10. Context eligibility

`E(x)` means: the description is present and, after `project_light_v2` (+ segmentation for PhoBERT), it contains a minimum of one non-special token of the backbone in use. `E(x)` does not depend on labels.

✔ Each `P_bench` row has a non-empty description. Thus, we expect `E` to hold for 100% of rows. After preprocessing, make sure that this is correct, and record the count. If the count is 100%, M4 trained on all rows is the matched review-only control for M5, and an extra `M4_E` model is not necessary. If the count is less than 100%, train `M4_E` on all the eligible rows and on no other rows (ML_SPEC §6.4).

At serving time, if a description is missing or unusable, the request goes to M4 with a warning (SYSTEM_SPEC §3.3).

## 11. Rights and privacy

- The README of the repository tells the reader that the data is for research purposes. The repository has no LICENSE file. The Hugging Face copies are gated. Use the data only for this course study. Cite the two papers. Do not redistribute rows.
- The same rules apply to UIT-ViSD4SA (§13.4), and to VietTrust-Eval and VietTrust-Anchor (§14.5, §16.5). The annotations of VietTrust-Eval and VietTrust-Anchor are derived from ViSpamReviews rows.
- Do not commit raw or processed rows, row-level predictions, duplicate hashes or row-level product keys. Do not bake data into the Docker image or the frontend.
- `vinai/phobert-base` is MIT-licensed. `vinai/phobert-base-v2` is AGPL-3.0. Do not replace `vinai/phobert-base` with it without a licensing decision. `Qualcomm-AI-Research/BamiBERT` has the BSD-3-Clause-Clear license plus the Qualcomm responsible-AI license (research and educational use). `uitnlp/visobert` names no license on its model card. Its paper says that it is available for research purposes. Training and evaluation of it in this non-commercial study are research use. To serve it in the public demo, a recorded confirmation is necessary (from the authors, or from the terms of the model card). If the team does not get this confirmation, the deployed app ships M4 on the clearly licensed backbone with the higher `cv3_row` screen score (PhoBERT-base or BamiBERT, with its seed-42 refit in the Test registry, ML_SPEC §10.1). The team fixes and records this fallback at the design freeze G2. The team does not select it from Test results. Then, the team calibrates it on Dev like M4 (ML_SPEC §8), and ViSoBERT stays a reported research result. The model page of the app shows the license of the shipped backbone.
- Trained weights are derived from research-only data. Thus, share them privately with the instructor (private Kaggle dataset or private Drive link). Do not publish them as a public model card.
- Redact phone numbers, URLs, shop names and order codes in all screenshots, figures and slides.

## 12. Public vs private artifacts

| Public in the repository | Private (`data/`, `artifacts/` or private storage) |
|---|---|
| Schema description, aggregate counts, `DATA_FACTS.json`, `INSIGHT_DATA_FACTS.json`, fold- and sample-manifest **hashes**, annotation guideline, agreement statistics, configs, aggregate metrics, figures without raw text | Raw/processed rows, fold manifests with row IDs, the VietTrust-Eval, VietTrust-Swap and VietTrust-Anchor manifests and annotations, VietTrust-Live rows and labels, row-level product keys, predictions, logits, duplicate lists, access tokens |

`.gitignore` is not a security control. Before each release, run a secret and data scan (SYSTEM_SPEC §6, §9.3).

## 13. Aspect-sentiment data: UIT-ViSD4SA

### 13.1 Source and acquisition

| Item | Source |
|---|---|
| Paper | Kim Nguyen Thi Thanh, Sieu Huynh Khai, Phuc Pham Huynh, Luong Phan Luc, Duc-Vu Nguyen, Kiet Van Nguyen (2021), *Span Detection for Aspect-Based Sentiment Analysis in Vietnamese*, PACLIC 35, pp. 318–328 — <https://aclanthology.org/2021.paclic-1.34> |
| Data | <https://github.com/kimkim00/UIT-ViSD4SA>, files `data/train.jsonl`, `data/dev.jsonl`, `data/test.jsonl` (JSON Lines: `text`, `labels` = list of `[start, end, "ASPECT#POLARITY"]` character spans) |

```bash
git clone https://github.com/kimkim00/UIT-ViSD4SA.git data/raw/UIT-ViSD4SA
```

The team did not record a commit hash when it calculated these facts. Thus, the SHA-256 of their content pins the files. ✔ SHA-256:

| File | SHA-256 |
|---|---|
| `data/train.jsonl` | `5c958ea9fea7ce200851d8e358596f98f423c6f80850e348772e820cda76c7a3` |
| `data/dev.jsonl` | `b6c423509120eaa3e00e650c095fb8f05a55910e72cf6fdf3f7e502f1c5c12d0` |
| `data/test.jsonl` | `81a4620c9551e6994cda0d55887ee8871e5733c9a62d31f240674050ba7d9e92` |

When you download the data for the first time, record the commit hash of the clone in `reproducibility/decisions.md` (ROADMAP D08). If a hash is different, stop.

### 13.2 Content

The corpus is customer feedback about smartphones from a large Vietnamese e-commerce website (many comments mention the in-store staff of the retailer). It has span annotations for ten aspects — `SCREEN, CAMERA, FEATURES, BATTERY, PERFORMANCE, STORAGE, DESIGN, PRICE, GENERAL, SER&ACC` (service and accessories) — and three polarities `POSITIVE, NEUTRAL, NEGATIVE`.

✔ Counts:

| | Train | Dev | Test | Total |
|---|---:|---:|---:|---:|
| Comments (files) | 7,785 | 1,112 | 2,225 | 11,122 |
| Comments (README and paper) | 7,784 | 1,113 | 2,225 | 11,122 |
| Spans | 24,771 | 3,582 | 7,043 | 35,396 |
| Comments with no span | 160 | 26 | 39 | 225 |
| Spans with invalid offsets (`end > len(text)` or `start ≥ end`) | 81 | 14 | 27 | 122 |

Use the files. Cite the one-comment Train/Dev difference from the README. ✔ No unknown tag occurs. ✔ Duplicate normalized texts across splits: Train–Dev 1, Train–Test 2, Dev–Test 0 (keep them and report them).

✔ Train comment-level pair counts (a comment counts one time for each pair):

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

✔ More Train facts:

- 515 comments have the same aspect with two different polarities (mixed opinions). Thus, the labels are multi-label for each polarity, not one polarity for each aspect.
- Median: 3 aspects for each comment.
- Comment length: p50 129 / p90 279 / p99 466 characters (29 / 64 / 106 whitespace syllables). Thus, 256 PhoBERT tokens are sufficient.
- Span length: p50 22 / p90 65 characters.

### 13.3 Why UIT-ViSD4SA and not UIT-ViSFD

UIT-ViSFD (Phan et al., KSEM 2021 · 11,122 comments, comment-level labels · `https://github.com/LuongPhan/UIT-ViSFD`, file `UIT-ViSFD.zip`, ✔ SHA-256 `d3c068814d23b11473c6bf774a81ffe1916b304501ac10e0c99fcd15f11a16a8`) comes from the same comment pool. Reproduce the check with `--visfd` (data/README.md). ✔ 10,093 UIT-ViSD4SA texts also occur in UIT-ViSFD. But only 5,398 of them have a UIT-ViSFD copy in the split with the same name. Only 4,736 have a copy with the same comment-level label set. For example, 1,423 UIT-ViSD4SA Train texts are UIT-ViSFD Test texts, and 8 UIT-ViSFD texts occur in more than one split.

If you mix the two corpora, or pretrain on one corpus and do the test on the other, test texts leak into training. Decision D-14: train and evaluate only on UIT-ViSD4SA. Cite UIT-ViSFD, but do not use it. The project prefers UIT-ViSD4SA, because its spans let the team do the evidence-clause evaluation (ML_SPEC §16.4).

✔ No UIT-ViSD4SA text occurs in ViSpamReviews (exact normalized match). Thus, the two layers share no rows.

### 13.4 Rules

- Read the files with a JSON Lines parser. Keep the split assignment of the files. Do not move comments between splits.
- The comment-level gold is the set of span tags of the comment (ML_SPEC §16.1). Spans with invalid offsets keep their tag for comment-level labels. Do not use them in span-level evidence scoring (counts above).
- We expect domain shift. The corpus covers smartphones bought at one retailer, but VietTrust analyzes marketplace reviews of many products. The in-domain check is VietTrust-Eval (§14).
- Rights: the paper says that the data is freely available for research. The repository has no license file. Use the same rules as §11: research use only, cite the paper, do not redistribute rows.

## 14. In-domain evaluation set: VietTrust-Eval

### 14.1 Purpose

ViSpamReviews has no aspect labels, and UIT-ViSD4SA has no spam labels or product grouping. VietTrust-Eval adds aspect × sentiment labels to each Train review of a sample of ViSpamReviews products. Thus, one set measures two things:

- ReviewInsight on marketplace text (RQ4)
- The effect of ReviewGuard on product summaries (RQ5a), with the original spam labels of the corpus as the routing oracle.

A three-way product-match label on the same reviews and the VietTrust-Swap pairs (§14.6) measure MatchGate (RQ5b).

### 14.2 Sample (frozen)

✔ `scripts/insight_data_facts.py` drew the sample (seed 2026) only from `P_bench` **Train**. Thus, the sample touches no Dev or Test row:

| Step | Rule | Result |
|---|---|---:|
| Category | `category = "Điện Thoai - Máy Tính"` (phones, computers, accessories — the category closest to UIT-ViSD4SA) | 1,642 rows, 219 products |
| Eligibility | products with ≥ 5 Train rows | 160 products, 1,500 rows |
| Sample | `numpy.random.default_rng(2026).choice(sorted keys, 40, replace=False)` | 40 products |
| Subsets | first 10 sampled products → `dev`, other 30 → `test` (the sample order of `chosen` is the product order `product_index` 0–39 that the annotation files and ML_SPEC §17.7 use. The manifest keeps only row IDs and subsets. Thus, the order is calculated again from the same sampler and compared with the manifest) | below |

✔ Composition (ViSpamReviews gold labels):

| Subset | Products | Reviews | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 | Products with ≥ 1 spam review |
|---|---:|---:|---:|---:|---:|---:|---:|
| dev | 10 | 84 | 71 | 1 | 8 | 4 | 8 |
| test | 30 | 302 | 214 | 3 | 28 | 57 | 24 |

✔ Manifest SHA-256 (row IDs and subset, private file `data/manifests/viettrust_eval.json`): `bfb250743c884a8e18efb4f195510c6b473b0f9d5e0c079555037874d6002c8d`.

SPAM-1 occurs only 4 times. Thus, VietTrust-Eval cannot evaluate how the system handles SPAM-1, and the report must tell the reader this.

### 14.3 Annotation protocol

1. Guideline: the UIT-ViSFD/UIT-ViSD4SA aspect definitions and span rule, with project rules for polarity and for marketplace cases. The guideline is in Vietnamese, with the team's own examples: [`docs/annotation/HUONG_DAN_GAN_NHAN.md`](annotation/HUONG_DAN_GAN_NHAN.md). If an aspect is not applicable to a product (for example, `CAMERA` for a keyboard), it is not in the labels. When test annotation starts, the guideline is frozen.
2. The unit is one review. The label is a set of `ASPECT#POLARITY` pairs. For each pair, the label also has one or more shortest character spans that express the pair.
3. Calibration round: the two annotators label the same 50 UIT-ViSD4SA **Train** comments and compare their labels with the gold labels. They discuss the differences. If the pair agreement with gold is less than 0.7 F1, they do the round again, one time.
4. Aspect pass: the two annotators label the reviews independently, **blind to the ViSpamReviews label, to each model prediction and to each other**. They do dev first (weeks 4–7). They do test only **after the rule and insight freeze G2a** (week 8, PROJECT_SPEC §10). Thus, no ReviewInsight, MatchGate or aggregation choice can use test labels (ReviewGuard does not use VietTrust-Eval labels). The annotation tool shows only the review text, the product name and the category. Until dev annotation ends, no display of labeled Train examples (EDA example tables, top n-grams with examples, error-analysis samples) shows VietTrust-Eval dev rows. Until test annotation ends, no such display shows test rows. The manifest is the filter for these displays.
5. Agreement: Cohen's κ for each aspect on aspect presence, and for each pair on the 30 binary `ASPECT#POLARITY` labels (where the two annotators have sufficient positives). Also the exact-match rate of polarity sets where the two annotators identified the aspect. Report them with supports. Then, adjudicate each disagreement together, and keep the adjudicated set. The adjudicated labels are the gold labels.
6. Product-match label `match_gold`: the annotators give it in its own **match pass** (item 8). They compare each review with its own product. The values are:
   - `MATCH`: the review gives an opinion about this product or about a feature that it can have. Short generic praise such as "sản phẩm tốt" is also `MATCH`.
   - `MISMATCH`: the review is clearly about a different kind of product, or about a feature that this product cannot have.
   - `NONE`: the review has no product opinion (only shop or delivery, random characters, advertising), or the annotator cannot decide.

   This label does not depend on the spam label: the team does not relabel a `MISMATCH` review as `SPAM-3`. Agreement: Cohen's κ on the three values. Adjudicate disagreements like the aspect labels. The label defines the reference `C*_rel` (ML_SPEC §17.3) and the natural MatchGate evaluation (ML_SPEC §17.7).
7. Product type: each of the 40 products gets one type from the fixed list of the guideline (the two annotators, adjudicated). This type is the gold for the target-type step of MatchGate. It also divides VietTrust-Swap into same-type and different-type pairs.
8. Match pass: for each subset, mix the natural items (each review with its own product) and the VietTrust-Swap items (§14.6), and shuffle them with a fixed seed. Thus, an annotator cannot see which items are paired again. Each item shows only the review text and the name and category of a product. Report the share of `NONE` labels and the output of MatchGate on gold-`NONE` items. These numbers are necessary, because `NONE` removes hard cases from recall and from false rejections. If a third person is available, this person labels 50 random test items blind. Also report this κ.

Time estimate for each annotator (realistic, not optimistic): approximately 45 seconds for each review in the aspect pass. The match pass takes approximately 10 seconds for each item. VietTrust-Eval: 386 × 45 s + 772 × 10 s ≈ 7.0 hours (≈ 7.6 hours with the 50-comment calibration round). The test part, in weeks 8–10, is 302 × 45 s + 604 × 10 s ≈ 5.5 hours. Adjudication and VietTrust-Live (§15) are in addition to this time.

### 14.4 Use

| Subset | Permitted use |
|---|---|
| dev (10 products, 84 reviews, 84 swap pairs) | Product-type list checks (first 5 dev products only), the MatchGate runtime rule (last 5 dev products, ML_SPEC §17.7), choosing the runtime ReviewInsight model (ML_SPEC §16.6), debugging the report. The team can examine them freely. Do not edit the I0 lexicon from these reviews |
| test (30 products, 302 reviews, 302 swap pairs) | Evaluated **one time** in the Test event (ML_SPEC §10.2, §17). Not examined for design |

These rows belong to ViSpamReviews Train. Thus, the guard predictions for them are product-group out-of-fold predictions (ML_SPEC §17.2), not predictions of a model that trained on the same product.

### 14.5 Privacy

The manifest, the annotations and all per-review outputs are private (§12). Report only aggregate numbers and redacted, paraphrased examples.

### 14.6 VietTrust-Swap: controlled product-mismatch pairs

We expect natural wrong-product reviews to be rare in 386 reviews: too rare to measure a mismatch detector. VietTrust-Swap pairs each VietTrust-Eval review again with **one other product of the same subset**. Thus, dev and test do not mix, and each pair stays inside one category of related products (phones, accessories, storage, software…). This gives easy (different-type) pairs and hard (same-type) pairs.

✔ `scripts/insight_data_facts.py` drew the pairs. For each manifest row in sequence, `numpy.random.default_rng(2027).integers` selects a target from the other products of the subset of the row.

| Subset | Pairs | Pairs received for each product (min / median / max) |
|---|---:|---|
| dev | 84 | 6 / 7.5 / 14 |
| test | 302 | 4 / 10.0 / 16 |

✔ Manifest SHA-256 (row ID, subset, target product key · private file `data/manifests/viettrust_swap.json`): `48b279c0ec7e19e5819a410a7624424343b207490c5ad47e3a4f23236714db4f`.

Annotation: each pair gets `match_gold` (§14.3 item 6), **judged against the target product**, inside the shuffled match pass (§14.3 item 8). The tool shows the review text with only the name and category of the target product. A new pairing does not make a pair a mismatch: a review of one phone is frequently applicable to a different phone. Thus, only human `MISMATCH` labels count as mismatches. Rules:

- Annotate test pairs only after G2a.
- Do not build a MatchGate resource from test products or test pairs.
- Results on VietTrust-Swap are a **controlled stress test**, not an estimate of how frequently wrong-product reviews occur on marketplaces.

## 15. Recent review set: VietTrust-Live

### 15.1 Purpose

The authors collected ViSpamReviews in approximately 2021. VietTrust-Live is a small set of **recent** public reviews (2025–2026) that the team collects and labels itself. It has only two uses:

1. An out-of-time check of ReviewGuard (RQ3c: does macro-F1 stay at the same level on current reviews?)
2. Realistic demo products and the product-page import of the app (SYSTEM_SPEC §3.6).

Do not use VietTrust-Live for training, tuning or design choices.

### 15.2 Collection (gate: terms check first)

1. **Terms check before the first request.** Read the terms of use and the `robots.txt` of the marketplace. Do a check: is it permitted to read its public product and review endpoints for non-commercial research? Record the result, the date and the links in `reproducibility/decisions.md`. If reading is not permitted, stop. In this case, the team drops VietTrust-Live and the import feature and reports RQ3c as untested (PROJECT_SPEC §5).
2. **Scope.** 20 products from the category closest to "Điện Thoai - Máy Tính" (phones, computers, accessories). A fixed rule, written before collection, selects them. For example, the rule takes the first 20 products of a public category listing on a recorded date. It does not take duplicates or products with fewer than 5 reviews with text (the VietTrust-Eval threshold of §14.2). For each product, collect its name, category, description and a maximum of the 15 most recent reviews with text. The total is a maximum of 300 reviews. The rule records the platform, the listing URL, its sort order and the date. Each Live product gets the category input "Điện Thoai - Máy Tính". If a description is missing or unusable, the request goes to M4, as in §10.
3. **Politeness.**
   - Use only public pages or endpoints for which a login is not necessary.
   - Send a maximum of one request each second.
   - Use a descriptive User-Agent.
   - Obey all limits.
   - Keep the raw responses privately, for reproducibility.
4. **Personal data.** Keep only the review text, the star rating, the date and the product fields. On ingestion, drop reviewer names, user IDs, avatars, images and order data. In the review text, replace phone numbers, emails and URLs with placeholders. The same rule applies to the import feature of the app, which keeps nothing after the response.
5. **Fingerprint.** Keep the SHA-256 of the cleaned set and the collection date in `reproducibility/LIVE_FACTS.json` (counts only, no text).

### 15.3 Labels

The two annotators label each review with one of the four ViSpamReviews classes, **blind to model predictions**. They use the definitions in §4 and the class examples of the v1 paper. Then, calculate Cohen's κ and adjudicate. Approximately 15 seconds for each review: ≤ 300 reviews ≈ 1.25 hours per person.

Labeling occurs after G2 and before the Test event, as for all test sets. The team mixes the 167 VietTrust-Anchor rows (§16) into the same pass and shuffles them with a fixed seed. Thus, the annotators cannot see which items are corpus rows: ≤ 467 items ≈ 1.95 hours per person.

### 15.4 Use and limits

The team evaluates VietTrust-Live one time in the Test event, with the frozen runtime ReviewGuard. The metrics are macro-F1 and per-class F1 with product-bootstrap intervals, compared with the Test-set result (RQ3c).

The team labels use the same guideline as the corpus. But different persons make them at a different time. Also, Live products are new to the model, but 99.3% of Test rows come from Train products (§6). Thus, a decrease between Test and Live mixes three shifts. VietTrust-Anchor (§16) lets the team measure each shift independently. Each row of the table below uses the frozen runtime recipe:

| Step | Rows | Labels | Predictions | Difference from the previous step |
|---|---|---|---|---|
| (a) | ViSpamReviews Test | Corpus | Runtime model | — |
| (b) | VietTrust-Anchor | Corpus | `gcv3_product` out-of-fold, as for VietTrust-Eval (ML_SPEC §17.2) | Unseen products, one category, fold models |
| (c) | VietTrust-Anchor | Team (adjudicated) | Same as (b) | Annotators |
| (d) | VietTrust-Live | Team (adjudicated) | Runtime model | Time (2021 → 2026), plus fold model vs runtime model |

Anchor values get weights back to the label distribution of the anchor pool (weight of a row = pool count of its corpus label ÷ sample count of that label, §16.2). Thus, (b) and (c) estimate the natural mix of the category. Each value and the differences (c) − (b) and (d) − (c) get product-cluster bootstrap intervals (2,000 replicates, seed 2026).

The decomposition is descriptive: there is no significance test, and H3c stays the comparison of (d) with (a). If Live comes from one platform, the report also gives (a), (b) and (c) on the rows of that platform. The report gives κ for the two sets. With a maximum of 300 reviews and very few `SPAM-1`, per-class results for rare classes are only descriptive.

### 15.5 Privacy and rights

The collected reviews are private research data. Do not commit them, show them on the public demo page or redistribute them. The public demo uses team-written example products. The import feature processes a user-supplied product link on request and keeps nothing.

### 15.6 Collected set (frozen)

✔ [`scripts/collect_live.py`](../scripts/collect_live.py) collected the set from Tiki on 2026-10-23, with the rule committed before the first request (`reproducibility/decisions.md`, ROADMAP D10 and D11). The counts are in [`reproducibility/LIVE_FACTS.json`](../reproducibility/LIVE_FACTS.json). 87 requests, and the site refused none.

| Tiki category | ID | Quota | Listed items examined | Selected | Shortfall |
|---|---:|---:|---:|---:|---:|
| Điện Thoại - Máy Tính Bảng | 1789 | 8 | 106 | 4 | 4 |
| Laptop - Máy Vi Tính - Linh kiện | 1846 | 2 | 26 | 2 | 0 |
| Thiết Bị Số - Phụ Kiện Số | 1815 | 10 | 25 | 10 | 0 |

✔ 16 products and 178 reviews (5 to 15 for each product, median 12.5), written between 2025-02 and 2026-10. Ratings: 1★ 10, 2★ 1, 3★ 3, 4★ 13, 5★ 151. Review length: p50 38 and p90 108 characters (Train: 93 and 262, §8). Each product has a description. The kept review texts contain no phone number, email or URL. Dataset SHA-256 (private file `data/live/viettrust_live.json`): `3768cb000acb25c71bc18ff77d4be3545a64b248e45ebd56e2bc20cdb585684a`.

The phone and tablet listing had only 4 eligible products (92 of its 106 items had fewer than 5 reviews). Thus, the set has 4 phones or tablets, 2 computers and 10 accessories, not the planned 8/2/10. The team did not relax the rule. Thus, with v1 alone, the VietTrust-Live pass of §15.3 has 178 + 167 = 345 items ≈ 1.44 hours per person. §15.7 gives the count with v3.

It is not possible to collect the identical set again (listings and reviews change). Thus, the private file with this hash is the dataset. Keep a private backup.

### 15.7 Supplementary versions v2 and v3 (decisions D-33, D-34)

✔ `scripts/collect_live_v2.py` with `src/reviewtrust/data/tiki.py` (archived in the Git tag `archive/pre-rollback-e13f25d`) collected these versions from Tiki on 2026-10-24, after a terms re-check (D-33). A rule file, committed before the first request, controlled each version ([`configs/live/live_v2.yaml`](../configs/live/live_v2.yaml), [`configs/live/live_v3.yaml`](../configs/live/live_v3.yaml)). The D10 conditions are a limit on all versions together: a maximum of 20 products and 300 reviews. The counts are in [`reproducibility/LIVE_V2_FACTS.json`](../reproducibility/LIVE_V2_FACTS.json) and [`reproducibility/LIVE_V3_FACTS.json`](../reproducibility/LIVE_V3_FACTS.json).

| Version | Rule | Requests | Products | Reviews | Ratings 1★/2★/3★/4★/5★ | SHA-256 (private file) |
|---|---|---:|---:|---:|---|---|
| v2 | Phones and tablets only (category 1789), quota 4, text reviews since 2024-01-01 | 13 | 0 | 0 | — | `ff2d770d6973ec8bdb343f8bb5d4fb140b8c71ff766bff9e79d5c9b0b2ad5506` |
| v3 | v1 eligibility, quota 1 from 1846 and 3 from 1815 | 34 | 4 | 37 | 2 / 0 / 1 / 1 / 33 | `9aa6e75a248f4e93bb8f52fe44c942a29815090cfbdf081388cb122a7501893a` |

v2 is empty by rule. The phone and tablet listing had 110 items:

- 95 with fewer than 5 listed reviews
- 4 that are also in v1
- 3 repeats
- 8 with a maximum of 4 text reviews since 2024.

Thus, the v1 type shortfall is structural. v3 reviews are from 2025-02 to 2026-10. Each review page gave the newest reviews first (0 inversions in 37 + 87 adjacent pairs). The site refused no request.

Use: v1 stays the primary RQ3c set (§15.4). v1 ∪ v3 (20 products, 215 reviews) is the secondary set. The report gives it next to v1, with product-cluster bootstrap intervals. Leakage audit (`DATA_AUDIT.json`):

- No Live product ID occurs in ViSpamReviews.
- 2 Live products (1 in v1, 1 in v3) have the same normalized name as a corpus product with a different Tiki ID. Thus, the report also gives each RQ3c Live number without them (pre-registered in D-34).
- The 31 Live reviews that are equal to a corpus text are short (27 have one or two words, and the longest has 26 characters).

The single labeling pass of §15.3 now has 178 + 37 + 167 = 382 items (≈ 1.6 hours per person).

## 16. Annotator-shift anchor: VietTrust-Anchor

### 16.1 Purpose

The team labels VietTrust-Live, but the authors labeled the corpus. VietTrust-Anchor is a sample of ViSpamReviews Train rows that the team labels in the same blind pass as VietTrust-Live. Thus, the team can measure the gap between its labels and the corpus labels on 2021 text, independently of the temporal shift (§15.4, RQ3c). The anchor also gives its own estimate of the difference between the reading of the guideline by the team and by the authors (κ ≈ 0.68 in the corpus, §4). Do not use the anchor to correct a corpus label (§4), to train, to tune or to make a choice.

### 16.2 Sample (frozen)

✔ `scripts/insight_data_facts.py` drew the sample (seed 2028, decision D-31) from the `P_bench` **Train** rows of `category = "Điện Thoai - Máy Tính"`, the category of VietTrust-Eval and VietTrust-Live. Before the draw, the script removed each row of the 40 VietTrust-Eval products. The sample is stratified by corpus label, with quotas NO-SPAM 80 and 40 for each spam class (all rows if there are fewer). For each label in the sequence NO-SPAM, SPAM-1, SPAM-2, SPAM-3, `numpy.random.default_rng(2028).choice` selects from the row IDs of that label in file order, without replacement. Then, the same generator permutes the list. Thus, the manifest order shows no label.

✔ Composition (ViSpamReviews gold labels):

| Set | Products | Rows | NO-SPAM | SPAM-1 | SPAM-2 | SPAM-3 |
|---|---:|---:|---:|---:|---:|---:|
| Pool | 179 | 1,256 | 956 | 7 | 89 | 204 |
| Sample | 97 | 167 | 80 | 7 | 40 | 40 |
| Sample, Shopee | — | 73 | 27 | 4 | 12 | 30 |
| Sample, Tiki | — | 94 | 53 | 3 | 28 | 10 |

The pool has only 7 SPAM-1 rows. Thus, all of them are in the sample, and SPAM-1 agreement is only descriptive. Weights back to the pool distribution (§15.4): NO-SPAM 956/80, SPAM-1 7/7, SPAM-2 89/40, SPAM-3 204/40.

✔ Manifest SHA-256 (row IDs only, in sample order · private file `data/manifests/viettrust_anchor.json`): `4a509cbc2147c6d81075ca5e8c1f6f0f9aa5ddfa944c91b24776796dfb9e78b3`.

### 16.3 Labels

1. The unit, the classes and the guideline section are the same as for VietTrust-Live (§15.3, annotation guideline §11): one of the four ViSpamReviews classes for each row.
2. The two annotators label **blind** to the corpus label, to each model prediction and to each other. They label **after G2**, in the single shuffled VietTrust-Live pass (§15.3). The tool shows only the review text, the product name and the category. It does not show which items are corpus rows. Approximately 15 seconds for each row: 167 rows ≈ 42 minutes per person.
3. Until anchor labeling ends, no labeled-example display (EDA example tables, top n-grams with examples, error-analysis samples) shows anchor rows. The filter that removes VietTrust-Eval rows (§14.3 item 4) also reads this manifest.
4. Calculate Cohen's κ between the two annotators. Then, adjudicate as for VietTrust-Live. The adjudicated label is the team label.
5. Label the anchor only if VietTrust-Live is labeled. If the team drops or cuts VietTrust-Live (PROJECT_SPEC §5), the manifest stays recorded, but not used.

### 16.4 Use

| Output | Definition |
|---|---|
| Team-vs-corpus agreement | Confusion matrix of team labels against corpus labels. For each corpus class, the share of rows with a team label that is equal to the corpus label, with Wilson 95% intervals and supports (stratification does not bias these shares) |
| Team-label macro-F1 | Macro-F1 of team labels scored against corpus labels, with the §16.2 weights |
| RQ3c decomposition | Steps (b) and (c) of §15.4 |

The report gives each anchor number next to its support, and each anchor number is descriptive. The report gives these limits:

- The rows are older than the Live reviews. Thus, an annotator can recognize their style.
- The anchor covers one category.
- The out-of-fold models of step (b) trained on two thirds of Train. Also, these rows were part of the cross-validation that selected the ReviewGuard recipe (the same small selection effect as ML_SPEC §17.2).

### 16.5 Privacy

The manifest, the team labels and all per-row outputs are private (§12). Report only aggregate numbers and redacted, paraphrased examples.

## 17. Auxiliary resources and screened corpora

Decision D-37 records the screening of 2026-10-24. The dataset cards are in [`docs/data/DATASET_CARDS.md`](data/DATASET_CARDS.md).

| Resource | Role | Facts |
|---|---|---|
| ViLexNorm (EACL 2024), <https://github.com/ngxtnhi/ViLexNorm>, commit `1070c6b9b00830fad278f48d9797df9ae1c942ac`, CC BY-NC-SA 4.0 | Train split only → [`configs/text/informal_lexicon_v0.yaml`](../configs/text/informal_lexicon_v0.yaml): 265 informal tokens for coverage counts and robustness candidates. Not a model input | ✔ 10,467 comment pairs (8,372 / 1,050 / 1,045). Train SHA-256 `616757088b9103d6f39ea2f790e9469bde5c39f13cfcf0f676aaf840916fc8b1`. No text shared with ViSpamReviews |
| VietTrust-Shopee-Extra v1 (D-40), [`configs/data/shopee_extra_v1.yaml`](../configs/data/shopee_extra_v1.yaml) | Unlabeled development pool (not Test or holdout). Scope change requested by the user, not a permission from Shopee | ✔ Source stopped on 2026-10-24: login wall on search, CAPTCHA (`scene=crawler_item`) on the home page. 0 products, 0 reviews. Counts in [`reproducibility/SHOPEE_EXTRA_V1_FACTS.json`](../reproducibility/SHOPEE_EXTRA_V1_FACTS.json) |
| VietTrust-Tiki-Extra v1 (D-41–D-43), [`configs/data/tiki_extra_v1.yaml`](../configs/data/tiki_extra_v1.yaml) | Unlabeled development pool (not Test or holdout). Does not include Live products or the 950 Tiki products of the benchmark. Tiki has not given permission (D-33 condition set aside by the user, D-41) | ✔ 151 products, 3,792 reviews (3,063 after the overlap audit), 1,030 requests. Snapshot `d43` frozen. [`reproducibility/TIKI_EXTRA_V1_FACTS.json`](../reproducibility/TIKI_EXTRA_V1_FACTS.json) |
| VietTrust-TGDD-Extra v1 (D-41–D-44), [`configs/data/tgdd_extra_v1.yaml`](../configs/data/tgdd_extra_v1.yaml) | Unlabeled development pool (not Test or holdout). The default review view is not chronological | ✔ 394 products, 5,768 reviews (5,121 after the audit), 3,849 requests. Stopped at the 240-minute run limit (resumable). Snapshot `d43` frozen. [`reproducibility/TGDD_EXTRA_V1_FACTS.json`](../reproducibility/TGDD_EXTRA_V1_FACTS.json) |
| VietTrust-HoangHa-Extra v1 (D-43), [`configs/data/hoangha_extra_v1.yaml`](../configs/data/hoangha_extra_v1.yaml) | Unlabeled development pool (not Test or holdout). No ratings or dates on the page | ✔ 428 products (phones/tablets only), 11,166 reviews (11,086 after the audit), 4,439 requests. Stopped at the run limit (resumable). Snapshot `d43` frozen. [`reproducibility/HOANGHA_EXTRA_V1_FACTS.json`](../reproducibility/HOANGHA_EXTRA_V1_FACTS.json) |
| ViOCD, <https://huggingface.co/datasets/tarudesu/ViOCD>, revision `25e1851683ebc407d28e5a2d514b7ae0eadd4e4b`, research use only | Audited, not used | ✔ 5,484 reviews (app 2,010, fashion 1,683, cosmetic 1,328, mobile 463), binary complaint label. 80 rows equal 40 ViSpamReviews texts (40 rows equal Test texts). 432 internal duplicate rows |
