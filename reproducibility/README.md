# reproducibility/

Public, aggregate-only evidence that lets anyone with data access reproduce the study. Never put raw rows, review text, annotations, row IDs, per-row product keys, row-level predictions, logits, secrets or tokens here (DATA_SPEC §12).

| File | Content | Created by |
|---|---|---|
| `DATA_FACTS.json` | ViSpamReviews fingerprints and aggregate facts | `scripts/data_facts.py` (present) |
| `INSIGHT_DATA_FACTS.json` | UIT-ViSD4SA fingerprints and facts, UIT-ViSFD overlap, VietTrust-Eval sample design and manifest hash, VietTrust-Swap pairing design, counts and manifest hash | `scripts/insight_data_facts.py` (present) |
| `decisions.md` | Decision log: every deviation from or addition to the specification | Team (present) |
| `folds.md` | SHA-256 of each fold manifest, scikit-learn version | ROADMAP D04 |
| `agreement.md` | Calibration-round F1 and VietTrust-Eval annotator agreement: Cohen's κ per aspect and per pair, polarity-set exact match, κ of the product-match label (natural and swap), with supports (DATA_SPEC §14.3) | ROADMAP A03–A05 |
| `runs.json` | Run index: run ID, model, manifest, fold, seed, config hash, commit, metrics | Training scripts |
| `metrics/` | Aggregate metrics per model and evaluation (JSON) | Evaluation scripts |
| `freeze.md` | Design-freeze record (ML_SPEC §9) and its commit/tag | ROADMAP N11 |
| `release.md` | Deployed image digest, bundle ID, load-test results | ROADMAP R05 |

The repository `.gitignore` ignores `*.csv`; store tables here as Markdown or JSON.
