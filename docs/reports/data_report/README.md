# VietTrust Data Report (English)

The canonical source is `main.tex`. From the repository root, the deliverables are
[VietTrust_Data_Report.pdf](VietTrust_Data_Report.pdf) and
[VietTrust_Data_Report_LaTeX.zip](VietTrust_Data_Report_LaTeX.zip), beside the source in `docs/reports/data_report/`.
The report includes the team's annotation-method clarification of 15 November 2026. It addresses `docs/course/ml-data.pdf`,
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

Both text and all three rendered pages of `docs/course/ml-data.pdf` were reviewed. It sets no page
limit. API, scraping, survey, image and audio examples apply only when relevant.
The assignment controls content; the pinned instructor template supplies the base presentation, with local adaptations authorized in D-97;
project specifications and verified evidence control scientific statements.

| Assignment requirement | Report section | Evidence and treatment |
|---|---|---|
| Brief problem introduction | 1 | PROJECT_SPEC sections 1-3 and 6; spam, sentiment and product relevance have separate meanings |
| Existing datasets and extensions | 2.1-2.3 | DATA_SPEC sections 2 and 13-17; existing corpora, team collection, annotation and reference-only resources distinguished |
| API and web scraping | 2.3 | LIVE_FACTS, LIVE_V2_FACTS, LIVE_V3_FACTS; D10/D11, D-33/D-34 and Extra records |
| Surveys and Google Forms | 2.3 | Not applicable: none were conducted; no invented acquisition method |
| Steps, tools and formats | 2.1, 2.3, 3 | Loaders, fingerprint and collector code; Git/ZIP/CSV/JSONL/JSON/Parquet |
| Noise, duplicates and missing data | 4, 5 | DATA_AUDIT and supplementary Train measurements; benchmark rows retained |
| Normalization, conversion and consistency | 3.1, 4 | PREPROCESSING_VI and loader/normalization/segmentation code; standard normalization distinguished from display-only lowercasing |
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
- Section headings have no decorative rule. Their font, color and numbering remain unchanged.
- Prose tables use the template small font, 4 pt between rows, single spacing in long tables and 1.1 spacing in short tables. Numeric tables retain their previous typography. `longtable` repeats column headings. Needspace protects headings and the beginning of the quality table; the directory tree stays on one page.
- Figures can move near their discussion. The token table can float. The n-gram figure retains 74% of the text width and precedes its interpretation. D-100 compacts its method, caption and interpretation without changing numerical results or privacy controls. The introduction and Figure 4 share printed page 25. The interpretation continues into the conclusion on page 26. Removing the forced break before the conclusion and shortening its prose avoids an isolated interpretation page. References start on a new page and fit on one page. Short figure titles and separate method notes preserve all denominators and caveats.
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

The current revision reuses the exact aggregate JSON computed on 13 November. It does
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
| Table 8, dev agreement; annotation calibration and remaining work | `agreement/calib.json`: `sample_size`, `annotators`, `inter_annotator.polarity_set_exact_match`; `agreement.md`; `agreement/calib_sv2_receipt_20261114.json`; `agreement/dev_20261114.json`; `docs/PROJECT_STATUS.md`; joint-review clarification in `agreement.md` and D-98; no row-level annotations displayed |
| Kappa reporting distinction in Section 5.2 | `data_report/kappa_verification_20261115.json`: all 30 aggregate pair tables per subset, exact formula results, reporting eligibility and implementation/library checks |
| Table 9, class counts and shares | `data_report/train_statistics.json`: `vispam.class_counts`, `rows`; checked against `DATA_FACTS.json.counts_paper_population.train` |
| Tables 10-11, raw lengths; segmented and normalized lengths | `data_report/train_statistics.json`: `vispam.lengths`, `uit.lengths`; definitions in `method`; character, whitespace and RDR units remain distinct |
| Figure 1, raw length histograms | Same aggregate: `vispam.length_histograms`; 30 fixed-width bins per text field, class-specific denominators |
| Table 12, tokens, truncation, coverage, eligibility | `week7/context_audit.json`: `backbones.*.review_content_tokens`, `truncated_reviews`, `description_rows`, `eligible_rows`; recorded D07 audit, not rerun experiments |
| Figure 2, categories; platform prose | `data_report/train_statistics.json`: `vispam.platform_category_class_counts`; percentages within category/platform |
| Product counts and review counts per product | Same aggregate: `vispam.products`, `groups`, `reviews_per_product`; frozen group properties in `DATA_FACTS.json.product_groups` and `folds.md` |
| Table 13, metadata | Same aggregate: `vispam.metadata`, `rating_counts`; descriptive audit only, with equal review-row weights |
| Figure 3, aspect/polarity; span and pair counts | Same aggregate: `uit.pairs`, `pair_assignments`, `spans`, `invalid_spans`, `lengths`; checked against `INSIGHT_DATA_FACTS.json.visd4sa_train_comment_pairs`; conflicting polarity from `visd4sa_train_comments_with_conflicting_polarity` |
| Table 14, associations and VIF | Same aggregate: `vispam.spearman`, `cramers_v`, `vif_log1p_four_raw_lengths`; definitions in `method` and `report_stats.py` |
| Table 15, copy containment | Same aggregate: `vispam.copy_views.legacy_raw`, `nfc_raw`, `copy_v2_by_class`; earlier raw result in `week6/eda_summary.json`; raw, NFC-only and v2 definitions are not interchangeable |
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

## 4. Current revision and verification

The 14 November revision addresses Minh's two screenshots. The report explains model
roles in plain language, removes the unrelated case/weight experiment, and replaces
internal workflow terms with explicit research methods. Its conclusion states data
limitations and future experiments. Schemas, storage, hashes, preprocessing versions,
privacy controls and numerical tables remain part of the report.

The supplied SV2 export contains the 50-comment calibration pass. Import with code-point
offsets reproduces the exact annotation hash in `reproducibility/agreement/calib.json`.
All checked agreement fields also match. The reconstructed validation bundle verifies
the frozen sample and spans, but does not establish the original UI configuration.
The receipt is `reproducibility/agreement/calib_sv2_receipt_20261114.json`.
Raw exports and normalized labels remain private under `data/annotations/`.
The four subsequently supplied dev files were also validated: 84 aspect records,
168 relevance pairs and 10 product types. The aspect UI export and supplied JSONL
match exactly. `reproducibility/agreement/dev_20261114.json` records agreement before
adjudication, complete supports and input hashes. It also distinguishes label-set
differences from evidence-span differences. Both independent passes remain unchanged.
Huy then confirmed that he and Minh agreed to use SV1 for the final dev labels.
`reproducibility/agreement/dev_adjudication_20261114.json` records this decision
and validation of the three private final files. Only their annotator field changes.
The report distinguishes agreement before adjudication from the final team decision.

On 15 November, Huy clarified that both annotators jointly reviewed the content,
discussed differences, and agreed on the final labels. D-98 records this clarification.
The report explains that human review alongside the final set's SV1 provenance.
It distinguishes consensus from independent semantic validation and interprets
agreement before discussion, including evidence-span differences and MATCH/NONE.
Export reconciliation details remain in this README and the original receipts.
No labels, aggregate measurements or completion flags changed.

The same revision identifies missing-description handling as planned system behavior.
The term figure explains occurrence-based selection separately from review coverage.
The original figure data and ordering remain unchanged.
The D-98 wording revision was merged through PR #98. D-99 addresses follow-up
feedback: it distinguishes mathematical non-definition from omissions under
the reporting rule, replaces introductory exchange history with the method,
and summarizes dev agreement in Table 8. The summary has explicit comparison
units and retains conditional polarity interpretation in the prose.
The existing calculation rule and stored agreement JSON are unchanged.
D-99 was merged through PR #99. D-100 keeps the calibration reporting rule and nine omissions in the main text. A footnote retains the six undefined values, three defined zeros and their label names. It also compacts the n-gram presentation and conclusion without changing scientific claims. The conclusion follows the EDA without a forced page break. References retain their separate page. Body text and figure dimensions remain unchanged.
The current PDF has 29 pages including cover and contents, 15 tables, and four figures.

All 60 aggregate pair tables were checked with exact rational arithmetic,
installed scikit-learn and the unchanged code. Of nine calibration omissions,
six are undefined and three are defined zeros. Dev has five undefined and
four defined zeros among its nine omissions. The complete aggregate-only
check is `reproducibility/data_report/kappa_verification_20261115.json`.

Current build, visual review, source-package verification and repository checks
are recorded in `reproducibility/data_report/presentation_20261115.json`.
The preceding D-99 verification remains in `reproducibility/data_report/kappa_revision_20261115.json`.
The earlier D-98 local checks remain in `reproducibility/data_report/editorial_20261115.json`.
The preceding layout checks are in `reproducibility/data_report/layout_20261114.json`.
The preceding numerical and adjudication verification is recorded in
`reproducibility/data_report/publication_20261114.json`; that delivery was merged in PR #96.
The D-97 layout snapshot has 29 pages, including the cover and contents. It preserves the scientific results and private annotations.
The preceding publication integrated main PR #95. Current identifiers are D-94 for report
organization and D-95 for dev adjudication. Earlier report/adjudication snapshots
retain D-92/D-93; D-96 records this mapping. The current provenance ledger states its byte basis for each source. Modified
text sources use UTF-8 with LF line endings for cross-platform verification.
Build and page-render intermediates belong in `tmp/`. Final PDF and source ZIP belong
here. The assignment is in `docs/course/ml-data.pdf`.

Earlier records retain their original scope, paths and hashes:

- `validation.json` and `docs_validation.json`: original Vietnamese report.
- `validation_en.json` and `docs_validation_en.json`: initial English report.
- `review_20261114.json`: earlier publication review, before this revision.
- `evidence_20261113.json`: consulted-source ledger from that delivery.
- `revision_20261114.json`: revision before the team confirmed dev adjudication.
- `adjudication_20261114.json`: local verification before GitHub publication.
- `evidence_20261114_pre_adjudication.json`: source ledger for that revision.
- `evidence_20261114_pre_layout.json`: source ledger from PR #96, before the layout changes.
- `evidence_20261114_pre_editorial.json`: source ledger from D-97, before the annotation-method clarification.
- `evidence_20261115_pre_kappa.json`: source ledger from D-98 before the reporting-rule correction.
- `evidence_20261115_pre_compact.json`: source ledger from D-99 before the final presentation changes.

The current `evidence_provenance.json` identifies the sources consulted for this revision.
Historical output paths in the earlier records describe their original delivery.
They are not instructions to recreate competing copies in `output/`.

All new report checks are local. They do not establish Overleaf compatibility or course
submission. A04 is complete from the reported joint decision and validated final files.
Eval/Swap test annotation awaits G2a; Live/Anchor annotation awaits G2. Current project
status and owners are maintained in `docs/PROJECT_STATUS.md`.
