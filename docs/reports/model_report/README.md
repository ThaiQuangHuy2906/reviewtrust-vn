# VietTrust Model Report (`02-model-report.pdf`, English)

The canonical source is `main.tex`. The deliverable is [02-model-report.pdf](02-model-report.pdf), beside the source in `docs/reports/model_report/`. The report addresses [ml-model.pdf](../../course/ml-model.pdf) (D-117). It is written in English, as the [data report](../data_report/README.md) is. Writing classification: **STE-INSPIRED**.

The report reuses the template of the [data report](../data_report/README.md#2-official-template-and-compilation). `fit_hcmus.sty` and `figures/hcmus_logo.png` are byte-identical to the pinned files in `../data_report/template_provenance.json`. The English cover labels use the same local `\patchcmd` overrides as the data report. Table captions appear above tables; figure captions appear below figures.

## 1. Assignment coverage

| Requirement in `ml-model.pdf` | Report section | Source of the numbers |
|---|---|---|
| Problem introduction | 1 | PROJECT_SPEC, DATA_SPEC §4 |
| Train/Validation/Test ratio and reason | 2.1, Table 1 | `classical_cv.json`, `calibration.json`, `e03_guard_test.json` |
| Preprocessing | 2.2 | DATA_SPEC §9.1 |
| At least 3 models and the reasons | 3.1 | ML_SPEC §6, `backbone_screen.json` |
| Architecture diagram, parameter count, activations | 3.2, Figure 1, Table 2 | `e01_refit.json` (parameter counts) |
| Loss, optimizer, learning rate, scheduler | 4.1–4.2, Table 3 | `loss_study.json`, ML_SPEC §7 |
| Hyperparameters and tuning method | 4.3, Tables 4–5 | `classical_cv.json`, `backbone_screen.json` |
| Loss and metric curves on Train/Validation per epoch, with comments | 5.1, Figures 2–4 | `learning_curves.json`, `r1_dev.json`, `insight_i2_uit_dev_20261208.json` |
| Test Accuracy, Precision, Recall, F1 and confusion matrix | 5.2, Tables 6–7, Figures 5–6 | `e03_guard_test.json` |
| Overfitting or underfitting and the remedies | 6.1, Table 12 | `learning_curves.json`, `e01_refit.json`, `e03_guard_test.json` |
| Concrete error cases with hypotheses | 6.2, Tables 13–14 | `e06_error_analysis.json`, [E06 report](../E06_ERROR_ANALYSIS_VI.md) |
| Model comparison table | 6.3, Tables 6, 15, 16, 18 | `e03_guard_test.json`, `classical_cv.json`, `m4_group_cv.json`, `rq1_cv.json` |
| Architecture citations | References | `references.bib` |

The M4 and M5 learning curves have only the loss for each epoch. The fold records do not store accuracy or macro-F1 for each epoch (D-122). The report states this limitation. Figure 3 (R1) adds macro-F1 and accuracy curves for each epoch.

## 2. Generated numbers

No result number is typed by hand in the LaTeX source. Two commands generate the W01 tables, figures and number macros:

```bash
python scripts/export_learning_curves.py      # needs the private artifacts/; run again only when the fold records change
python scripts/model_report_assets.py         # reads only reproducibility/metrics/*.json
```

- `scripts/export_learning_curves.py` reads the private fold records of N03, N05 and N07. It checks the SHA-256 of each record and compares the best epoch, the number of epochs and the fold macro-F1 with the public result files. It writes only the values for each epoch to `reproducibility/metrics/learning_curves.json`.
- `scripts/model_report_assets.py` writes `tables/*.tex`, `generated/numbers.tex`, `figures/*.pdf` and `generated/provenance.json` (SHA-256 of each input file). It refuses to write output that contains row-level fields.
- `tests/test_model_report.py` checks number formatting, the registered claims (C1, C2), privacy and that the committed `.tex` files equal the regenerated files.

The only result constants in the code are the two published macro-F1 values of the original paper (`LITERATURE_MACRO_F1`). The LaTeX text types only registered configuration and protocol constants (for example dropout, weight decay, gradient clipping, batch size, warmup, patience, maximum epochs, the 0.005 screen margin and α) and the κ value of the original paper, with a citation.

## 3. Compilation

Run in `docs/reports/model_report/`:

```bash
xelatex main.tex
bibtex main
xelatex main.tex
xelatex main.tex
```

Inspect the new build in `main.pdf`. Keep the approved `02-model-report.pdf` for W04. The build of 10 December 2026 with MiKTeX had no errors, no undefined references and no overfull boxes.

## 4. Privacy and scientific integrity

- Tables and figures contain no verbatim review text, row-level labels, `row_id` values or product keys. The error examples in Section 6.2 are de-identified and paraphrased from the E06 report.
- C1 is significant (`p_holm = 0.0020`). C2 is not significant (`p_holm = 0.0500`). RQ3c is descriptive only. MatchGate on VietTrust-Swap (E09) is a controlled stress test, not a real-world performance estimate.
- Appendix B states the use of AI tools (Claude Code, Codex, Antigravity; D-110, D-119, D-120). Huy and Minh reviewed it on 10 December 2026.

## 5. Release evidence and supplement

The approved PDF covers the model-report assignment. For W04, include the
current public release record with the report. It identifies the deployed
`release-2` M4 and I2 bundle `2377ef1b19bb` (superseding the retired `release-1`
bundle `8d0004773519` that failed R06 credential checks), the Azure revision,
and the immutable OCI digest. The API contract and the release record cover the
API integration and deployment rubric items.
[API contract](../../SYSTEM_SPEC.md#3-api) and
[Release record (`release-2`)](../../../reproducibility/release.md#phát-hành-g5--release-2-17122026).

The [Test reliability diagram](figures/reliability_test_g4.pdf) supplements
Figure 7 of the reviewed PDF. It uses the recorded G4 predictions of M4 and M5
at seed 42. It shows top-class accuracy and the probability of any spam before
and after temperature scaling. Each chart has 15 equal-width bins. The command
uses the published E03 support and ECE as checks.
[D-126](../../../reproducibility/decisions.md#d-126--bổ-sung-biểu-đồ-reliability-từ-dự-đoán-g4-đã-niêm-phong)

The audit gives the row-normalized confusion matrices for all 18 ReviewGuard
benchmark runs. It calculates them from the public counts in E03.
[Normalized matrices](../../../reproducibility/reviews/workspace_audit_20261210.md#ma-trận-nhầm-lẫn-chuẩn-hóa-theo-hàng)

To regenerate the supplement in a new file, run these commands from the repository root in Command Prompt.

```bat
if not exist tmp mkdir tmp
python scripts/export_test_metrics.py --reliability-figure tmp\reliability_test_g4.pdf
```

Temperature scaling preserves the highest-probability class. It can change the
decision state. The Dev record shows two state changes per model. This
qualifies the wording in Section 5.3 of the reviewed PDF.
[Dev calibration record](../../../reproducibility/metrics/calibration.json)
