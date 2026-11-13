# VietTrust Data Report (English)

The canonical source is `main.tex`. From the repository root, the deliverables are
`output/pdf/VietTrust_Data_Report.pdf` and `output/VietTrust_Data_Report_LaTeX.zip`.
The report reflects evidence available on 13 November 2026. It addresses `ml-data.pdf`,
not the proposal or the final project report. Writing classification: **STE-INSPIRED**.

The PDF is written for a reader without repository access. It cites public papers and
corpus repositories. Team measurements are described through their populations, units,
methods and dates. Internal file paths, JSON keys and verification records are indexed
here, rather than used as bibliography entries in the PDF. The source schema and a
short directory tree remain in the report because the assignment requires data management.

The published `docs/proposal/VietTrust_Proposal_EN.pdf` was read and all nine pages were
viewed as an English presentation reference. Its page limit, omitted contents page,
smaller bibliography and historical scientific statements were not imported.

## 1. Assignment coverage

Both text and all three rendered pages of `ml-data.pdf` were reviewed. It sets no page
limit. API, scraping, survey, image and audio examples apply only when relevant.
The assignment controls content; the pinned instructor template controls presentation;
project specifications and verified evidence control scientific statements.

| Assignment requirement | Report section | Evidence and treatment |
|---|---|---|
| Brief problem introduction | 1 | PROJECT_SPEC sections 1-3 and 6; spam, sentiment and product relevance have separate meanings |
| Existing datasets and extensions | 2.1-2.3 | DATA_SPEC sections 2 and 13-17; existing corpora, team collection, annotation and reference-only resources distinguished |
| API and web scraping | 2.3 | LIVE_FACTS, LIVE_V2_FACTS, LIVE_V3_FACTS; D10/D11, D-33/D-34 and Extra records |
| Surveys and Google Forms | 2.3 | Not applicable: none were conducted; no invented acquisition method |
| Steps, tools and formats | 2.1, 2.3, 3 | Loaders, fingerprint and collector code; Git/ZIP/CSV/JSONL/JSON/Parquet |
| Noise, duplicates and missing data | 4, 5 | DATA_AUDIT and supplementary Train measurements; benchmark rows retained |
| Normalization, conversion and consistency | 3.1, 4 | PREPROCESSING_VI and loader/normalization/segmentation code; experimental M1 profiles separated |
| Quality criteria, automatic and manual checks | 5 | Hash/schema/offset checks; agreement/calib.json; annotation status in PROJECT_STATUS |
| Directory structure, storage and management | 3.2 | Actual local structure and data/README; immutable/derived and public/private boundaries |
| Sample count, attribute count, missing rates | 2, 3, 6.1 | DATA_FACTS, INSIGHT_DATA_FACTS and train_statistics.json |
| Mean, median, variance, min/max, quartiles and IQR | 6.2-6.4 | Train-only aggregates; population variance (ddof=0), linear quantiles; lengths, metadata, product counts and pair/span counts |
| Attribute and label distributions, percentages | 6.1, 6.3-6.4 | Four spam classes, platforms/categories and 30 multilabel pairs; explicit denominators |
| Correlation and multicollinearity | 6.5 | Spearman and Cramer's V; VIF limited to four log(1+x) length variables |
| Outliers and unusual samples | 5, 6.2, 6.6 | Recorded audits and Tukey fences; flags describe observations without deleting rows |
| Text length, frequent terms, special characters/noise | 6.2, 6.6-6.7 | Train-only; D05 cache; Eval/Anchor exclusions; explicit Unicode P/S definition |
| Image quality/brightness and audio spectrum | 6.1 | Not applicable: analysis inputs are text/metadata, not images or audio |
| Tables, figures and useful interpretation | 6, 7 | Population, units, definitions and implications; no causal or model-superiority claims from EDA |

## 2. Official template and compilation

Source: [lenbui/report-template](https://github.com/lenbui/report-template/tree/d1705c3da2405fa530c34c5e6355623c9bddf763),
commit `d1705c3da2405fa530c34c5e6355623c9bddf763`.
README, `latex/main.tex`, `latex/fit_hcmus.sty` and all six pages of `latex/main.pdf`
were checked at that revision. No template revisions were mixed.
`template_provenance.json` records each source resource hash.

- Original style SHA-256: `8e1e76c736b351b7ff735c1c2d51fe2245da26abf976545b638f6d1dede00b98`.
- Original logo SHA-256: `90f1c2eaf5e8734b74a9e798ebb484bf2a157f83440e4eef8acb1abe0d8dbc8d`.

Both files remain byte-identical. The report keeps A4, margins of 30/20/20/20 mm,
Times New Roman 13 pt, line spacing 1.35, first-line indent 1.27 cm, paragraph space
6 pt, Consolas and project-report mode with cover and contents. Table captions appear
above tables; figure captions appear below figures.

Install XeLaTeX, BibTeX and the packages imported by `main.tex` and `fit_hcmus.sty`.
Legally installed Times New Roman (regular/bold/italic/bold italic) and Consolas are
required. Fonts are not included in the source ZIP. From the directory containing `main.tex`:

```text
xelatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
```

All presentation adaptations are local to `main.tex` or the report sections:

- English cover, contents, captions, references, header and footer labels preserve the original layout and colors.
- The unrecorded course code is omitted with a local patch; no example code is substituted. Member emails occupy separate lines.
- `fix-cm` resolves the reproducible 13 pt math-font size warning. Mathematics retains the template's Computer Modern family; body text and figures use Times New Roman.
- `longtable` repeats headings for the schema and quality tables. Needspace and widow/orphan penalties protect headings and paragraph ends. EDA tables/figures use fixed placement to avoid a nearly empty float-continuation page.
- Contents show top-level sections. Identifiers and URLs can break at separators; emergency line stretch is 2 em. No body-font, margin or line-spacing reduction, or negative spacing, was added to compress pages.

## 3. Evidence and reproduction

Paths below are relative to the repository root. The ZIP compiles without the repository,
but statistical reproduction requires the private, hash-matching corpora and the repository's
Python 3.11 environment. No corpus or cache is included in the ZIP.

```text
.venv/Scripts/python.exe -X utf8 scripts/data_report_stats.py --output tmp/data-report-recheck.json
.venv/Scripts/python.exe -X utf8 scripts/data_report_figures.py --output tmp/data-report-figures-recheck
```

Both commands refuse to overwrite outputs. Use fresh paths for independent checks.
The default statistics output is `reproducibility/data_report/train_statistics.json`.
Configuration is `configs/data_report_v1.yaml`; reusable logic is in
`src/reviewtrust/data/report_stats.py`. The existing `prepared_train` loader verifies
all source hashes and the D05 cache. It opens only Train labels. Byte checks of Dev/Test
are not label analysis. The D05 cache includes UIT Dev, but the report looks up Train keys only.

The English revision reuses the exact aggregate JSON from the earlier report; it does
not rerun corpus analysis. Its SHA-256 remains
`cd578b6899c290aadba84407829d62b3a14d48479504631b6c4c31fb74b7cb5d`.
The figure generator `src/reviewtrust/data/report_figures.py` reads aggregates only.
English display labels preserve the 12 source categories, all numbers and Vietnamese
terms. `figures/figure_provenance.json` records the source, renderer, font and figure hashes,
as well as the category-label mapping. `evidence_provenance.json` identifies the consulted
assignment, proposal, specifications, facts and code by SHA-256.

### Result-to-evidence index

Unless a path starts with `docs/` or `src/`, it is under `reproducibility/`.
Tables are numbered as in the PDF. Prose around each table uses the same evidence unless
an additional row below identifies it.

| Report result | Source file and key or method |
|---|---|
| Table 1, corpus labels | Original ViSpamReviews paper annotation guidelines, cited as reference 1; DATA_SPEC section 3 |
| Table 2, populations and paper differences | `DATA_FACTS.json`: `counts_raw`, `counts_paper_population`, `rows_absent_from_paper_population`; `INSIGHT_DATA_FACTS.json`: `visd4sa_comments`, `visd4sa_comments_readme`; v2 paper Table 2 |
| Table 3, Eval/Swap/Anchor sizes and design | `INSIGHT_DATA_FACTS.json`: `viettrust_eval_design`, `viettrust_eval_pool`, `viettrust_eval_sample`, `viettrust_swap_design`, `viettrust_swap_pairs`, `viettrust_anchor_design`, `viettrust_anchor_sample`; current status in `docs/PROJECT_STATUS.md` and decision D-76 |
| Table 4, Live runs and combined totals | `LIVE_FACTS.json`, `LIVE_V2_FACTS.json`, `LIVE_V3_FACTS.json`: `collected_on`, `requests_sent`, `products`, `reviews`, `ratings`, `review_months`; overlap and union in Live audit records and DATA_SPEC section 15 |
| Extra source counts and candidate pools | `TIKI_EXTRA_V1_FACTS.json`, `TGDD_EXTRA_V1_FACTS.json`, `HOANGHA_EXTRA_V1_FACTS.json`, `SHOPEE_EXTRA_V1_FACTS.json`; `docs/data/DATASET_CARDS.md` section for VietTrust-Extra |
| Table 5, schemas; Table 6 and Section 4, preprocessing illustrations/transformations | `src/reviewtrust/data/vispam.py`, `visd4sa.py`; `src/reviewtrust/text/normalize.py`, `segment.py`; DATA_SPEC and PREPROCESSING_VI; `data_report/train_statistics.json`: `vispam.source_columns`, `raw_columns`, `uit.source_fields`, `required_empty`, `metadata` |
| Table 7, quality and overlap | `DATA_AUDIT.json`: `integrity`, `duplicates`, `visd4sa_spans`, `products`; `DATA_FACTS.json`: `product_groups`, `paper_population_product_overlap_with_train`; `INSIGHT_DATA_FACTS.json`: `visd4sa_invalid_span_offsets`, `visd4sa_visfd_overlap`, `visd4sa_vispam_exact_text_overlap`; `data_report/train_statistics.json`: `vispam.quality`, `uit.quality` |
| Annotation calibration and remaining work | `agreement/calib.json`: `sample_size`, `annotators`, `inter_annotator.polarity_set_exact_match`; `agreement.md`; `docs/PROJECT_STATUS.md`; no row-level annotations displayed |
| Table 8, class counts and shares | `data_report/train_statistics.json`: `vispam.class_counts`, `rows`; checked against `DATA_FACTS.json.counts_paper_population.train` |
| Tables 9-10, raw lengths; segmented and normalized lengths | `data_report/train_statistics.json`: `vispam.lengths`, `uit.lengths`; definitions in `method`; character, whitespace and RDR units remain distinct |
| Figure 1, raw length histograms | Same aggregate: `vispam.length_histograms`; 30 fixed-width bins per text field, class-specific denominators |
| Table 11, tokens, truncation, coverage, eligibility | `week7/context_audit.json`: `backbones.*.review_content_tokens`, `truncated_reviews`, `description_rows`, `eligible_rows`; recorded D07 audit, not rerun experiments |
| Figure 2, categories; platform prose | `data_report/train_statistics.json`: `vispam.platform_category_class_counts`; percentages within category/platform |
| Product counts and review counts per product | Same aggregate: `vispam.products`, `groups`, `reviews_per_product`; frozen group properties in `DATA_FACTS.json.product_groups` and `folds.md` |
| Table 12, metadata | Same aggregate: `vispam.metadata`, `rating_counts`; descriptive audit only, with equal review-row weights |
| Figure 3, aspect/polarity; span and pair counts | Same aggregate: `uit.pairs`, `pair_assignments`, `spans`, `invalid_spans`, `lengths`; checked against `INSIGHT_DATA_FACTS.json.visd4sa_train_comment_pairs`; conflicting polarity from `visd4sa_train_comments_with_conflicting_polarity` |
| Table 13, associations and VIF | Same aggregate: `vispam.spearman`, `cramers_v`, `vif_log1p_four_raw_lengths`; definitions in `method` and `report_stats.py` |
| Table 14, copy containment | Same aggregate: `vispam.copy_views.legacy_raw`, `nfc_raw`, `copy_v2_by_class`; earlier raw result in `week6/eda_summary.json`; raw, NFC-only and v2 definitions are not interchangeable |
| Character signals and normalization effects | Same aggregate: `vispam.quality`, `style_present`, `uit.quality`; Unicode P/S counts and explicit denominators |
| Figure 4, protected n-grams | Same aggregate: `vispam.ngrams`; excluded Eval/Anchor manifests checked by the existing protected-row loader; each class has its own denominator |

Corpus/tool revisions, file hashes, cache hashes and installed versions are also recorded
in DATA_SPEC, PREPROCESSING_VI and the aggregate's `corpus_hashes`, `cache_sha256`,
`source_sha256` and `versions`. Public corpus revisions appear in `references.bib`.
Segmentation resources are pinned by `configs/text/segmenter.yaml` to VnCoreNLP
commit `62bbc58fe5d113c898eae112656be97dcf50b3a0`, with resource hashes.
The report does not invent platform permission or redistribution rights.

The n-gram display population is 13,731 Train rows after excluding 386 Eval and 167 Anchor
rows. Product names and contact patterns are masked before counting. Only aggregate terms
that passed a manual privacy review are displayed. No review rows, row IDs, product keys,
annotations or predictions are exported. Preprocessing examples are authored illustrations.

## 4. Verification and limitations

The course name, instructor, class, members and emails were checked against the proposal
source and English PDF. The course is MACHINE LEARNING; no course code is recorded.
No submission deadline or acceptance date is invented.

Verification completed on 14 November 2026; evidence cutoff remains 13 November.
Local environment: Windows, Python 3.11.9, MiKTeX 26.5 (XeTeX 4.18; BibTeX 4.2),
Poppler 25.07.0. Useful PDF inspection commands:

```text
pdfinfo main.pdf
pdffonts main.pdf
pdftoppm -png -scale-to 1500 main.pdf page
```

| Check | Result |
|---|---|
| Corpus integrity before the original supplementary computation | All 3 archives, 6 CSV members and 3 JSONL files matched registered hashes; existing loader checked cache/folds |
| Independent aggregate reproduction | Earlier fresh-output reproduction exactly matched; English revision preserves that aggregate byte-for-byte |
| Numerical, source and resource audit | See `reproducibility/data_report/validation_en.json`; aggregate-only checks, no new corpus reads |
| XeLaTeX / BibTeX / XeLaTeX / XeLaTeX | Successful; six public references, all cited; no final warning, missing glyph, unresolved reference, overfull or underfull box |
| PDF geometry and fonts | 30 A4 pages, 595.28 x 841.89 pt; Times New Roman and Consolas embedded; no silent body-font substitution |
| Visual inspection | Each of the 30 final rendered pages inspected individually, including 14 tables, four figures, cover, contents and references |
| `ruff check .` | Passed |
| `mypy src` | Passed, 74 source files |
| `pytest` | 457 passed, 3 skipped in 130.65 seconds; exit code 0 |
| `python -I scripts/validate_docs.py .` | 970 passed, 0 failed; record in `reproducibility/data_report/docs_validation_en.json` |
| Extracted source ZIP | 19 source/resource files; fresh-directory rebuild and page-image/text comparison recorded in `validation_en.json` |

Three tokenizer tests skip because `.cache/d05-tokenizers/` is unavailable. PyJNIus prints
a Windows access-violation diagnostic during JVM initialization, after which tests continue
and pass. This pre-existing behavior is recorded in `reproducibility/d05/README.md` and
Week 7 records; this report revision does not fix or conceal it. All checks are local,
not CI or Overleaf. Overleaf has not been tested.

`review_20261114.json` records the reviewed publication candidate and its scoped checks.
`validation_en.json` and `docs_validation_en.json` describe the initial English delivery.
The earlier `validation.json` and `docs_validation.json` remain historical Vietnamese
snapshots, with their original artifact hashes. The ZIP contains no fonts, corpus,
row-level labels, checkpoints, virtual environment, secrets, logs or build outputs.

The Markdown consistency review preserves earlier work and dated records. The report
changes no scientific contract or runtime behavior. No deviation decision is needed.
The existing dirty workspace, original assignment, published proposals and historical
evidence remain intact. The initial English handoff used branch `experiment/m1-lowercase`
at HEAD `7084b1960b2d8de7564181b868fb7afb0374bd46`, before any report commit or push.
On 14 November, the user authorized review and GitHub publication. The publication branch
is `docs/english-data-report`, prepared in an isolated worktree from that HEAD. Its scope
is this report, its aggregate/statistics code, the cited frozen D07 aggregate, the unchanged
assignment, and report links in current documents. Unrelated pending workspace edits are
excluded. Publication is not course submission, a merge into `main`, or a project gate.

The publication review corrected two issues: author names for UIT-ViSD4SA now follow
the paper PDF, whose author line differs from ACL's exported metadata; the Unicode-quality
row now explicitly identifies all-split VSP `P_raw`. Counts and statistical values did not
change. Only PDF pages 15 and 30 changed; the other 28 page images match the initial
English delivery. The corrected pages were rendered and inspected again.

The provenance ledger identifies the consulted working-tree snapshot. Some consulted
project documents include unrelated pending edits and therefore differ from the publication
branch. The publication record lists those differences explicitly; it does not claim that
all consulted-document hashes identify the base branch. Report code, statistics, template,
figures and deliverable hashes are checked separately. All earlier validation snapshots
retain their original dates, scope and hashes.

Some consulted-file hash differences come only from checkout line endings. The publication
record distinguishes those from content differences; it does not rewrite historical facts.
Fresh publication checks passed: 85 report checks; exact regeneration of all four figures;
30/30 page images and text identical after extracting and rebuilding the ZIP. Workspace
checks passed with 457 tests and 3 skips. The isolated branch passed 412 tests with 12
skips because it excludes unrelated new tests and has no private data, Java resources or
tokenizer cache. Ruff and mypy passed in both trees (74/72 source files); documentation
validation passed 970/878 checks respectively. These are local results; GitHub Actions
must be read separately for the pushed commit.

A04 still needs Minh's pass, agreement measurement and adjudication. Eval/Swap test
annotation awaits G2a; Live/Anchor annotation awaits G2. G0/G1 and later gates retain
their recorded status. The group should confirm cover details and classroom submission
conditions before sending the report. These pending project activities do not prevent
completion of the Data report itself.
