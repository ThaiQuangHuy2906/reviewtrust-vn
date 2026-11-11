# data/

This folder is a git-ignored work area for the project data. It contains the two corpora (ViSpamReviews, UIT-ViSD4SA), the annotations, VietTrust-Live, the Extra pools and the external audit corpora. The dataset catalog below gives the role, version, path and source of each dataset. From this folder, we commit only this README.

**Status, 2026-11-01:** D03 loaders and D04 reconstruction passed local checks. The private corpora and frozen manifests did not change. Huy's five self-written tool tasks are not corpus annotations. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md) for evidence and remaining work.

**D05 update, 2026-11-06:** `interim/segmented_v2.parquet` contains 23,181 rows from ViSpamReviews Train and UIT-ViSD4SA Train/Dev. The [preprocessing guide](../docs/PREPROCESSING_VI.md) defines its keys, metadata and integrity checks. The four private fold files were absent on Minh's machine during D05. Huy's checkout has all four files with the frozen hashes. The Week-6 cache rebuild reproduced the registered hash and all 23,181 rows; see `reproducibility/week6/cache_validation.json`. No frozen fold was regenerated for this work.

**ReviewInsight update, 2026-11-09:** the [baseline runner](../reproducibility/insight/README.md) reuses this cache for UIT Train/Dev. It keeps candidate terms, clause caches and row predictions in git-ignored `artifacts/insight/`. The D05 cache and corpus files retain their hashes.

```text
data/
├── raw/vispamdetection/   # author repository clone at the pinned commit (DATA_SPEC §2)
├── raw/UIT-ViSD4SA/       # aspect-sentiment corpus, files pinned by SHA-256 (DATA_SPEC §13)
├── raw/UIT-ViSFD.zip      # only for the overlap check, never for training (DATA_SPEC §13.3)
├── annotations/           # labels of both annotators and the adjudicated sets (private)
│   └── labelstudio/       # private application database, immutable task bundles, configs and item keys
├── external/ViLexNorm/    # ViLexNorm clone (lexicon source only, CC BY-NC-SA 4.0; DATA_SPEC §17)
├── external/ViOCD/        # ViOCD files (audited, not used; DATA_SPEC §17)
├── external/shopee/v1/    # Shopee-Extra v1 (D-40): probe evidence; pool checkpoints if a source is ever verified
├── external/tiki/v1/      # Tiki-Extra v1 (D-41–D-43): raw/ (reduced responses), pilot/, main/ (checkpoints, runs/, snapshots/, annotation/)
├── external/tgdd/v1/      # TGDD-Extra v1 (D-41–D-44): same layout; probe/ holds page snapshots (public reviewer names: delete after the course)
├── external/hoangha/v1/   # HoangHa-Extra v1 (D-43): same layout
├── external/<site>/v1/probe/  # FPT Shop, CellphoneS, Lazada observation evidence (not collected)
├── extracted/             # unzipped archives (exclude __MACOSX/ and .DS_Store)
├── interim/               # normalized and segmented text, description window caches
├── live/                  # VietTrust-Live v1 (DATA_SPEC §15.6); live/v2, live/v3 (§15.7); cannot be re-collected identically: back them up
└── manifests/             # fold manifests (frozen), viettrust_eval.json, viettrust_swap.json, viettrust_anchor.json (private)
```

If you use Windows, obey these two instructions in the steps that follow:

- Clone the repositories with `git clone -c core.autocrlf=false …`. This command keeps the LF line endings of the text files. Thus, the hashes of these files do not change.
- Run the scripts with `python -X utf8 -I …`.

Steps:

1. Clone the author repository and check out commit `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4`.
2. Make sure that the archive and file SHA-256 values are the same as the values in [DATA_SPEC §2](../docs/DATA_SPEC.md#2-acquisition-and-fingerprints).
3. Keep `reproducibility/DATA_FACTS.json` as the frozen facts record. Current loaders verify pinned source hashes before parsing. The historical `scripts/data_facts.py` is not an onboarding command: D-82 now checks pinned hashes and requires a new output path. Any separate facts reconstruction must verify source hashes first and write only to a new temporary path.
4. We froze the fold manifests (ML_SPEC §5.1) on 2026-10-24. On a new machine, copy the four private files into `data/manifests/`. Compare their `assignments_sha256` values with the Assignments SHA-256 column of `reproducibility/folds.md`. The rebuilt D04 script passed local checks on 2026-10-30. For a reconstruction check, run `python -X utf8 -I scripts/make_folds.py data/raw/vispamdetection tmp/fold-check-new` from the repository root. Use a new temporary output directory. Do not replace the frozen manifests or `reproducibility/folds.md`.
5. Clone UIT-ViSD4SA at its pinned commit and compare source hashes with DATA_SPEC §13.1. Copy the private Eval, Swap and Anchor manifests from the team; verify their byte hashes against [DATA_SPEC §14.2, §14.6](../docs/DATA_SPEC.md#142-sample-frozen) and [§16.2](../docs/DATA_SPEC.md#162-sample-frozen). Do not run `scripts/insight_data_facts.py` against existing manifests: D-82 rejects existing paths and verifies all requested sources before parsing. [D-81 audit F3](../reproducibility/reviews/baseline_2026_11_11.md) records the original defect, now fixed under D-82. UIT-ViSFD is not required for model training or evaluation.
6. We collected VietTrust-Live ([DATA_SPEC §15.6](../docs/DATA_SPEC.md#156-collected-set-frozen)). `scripts/collect_live.py` documents the rule, but a new run gives a different set. Thus, do not run it again. Do a check of the private copy against the recorded hash (`sha256sum data/live/viettrust_live.json`). Versions v2 and v3 ([DATA_SPEC §15.7](../docs/DATA_SPEC.md#157-supplementary-versions-v2-and-v3-decisions-d-33-d-34)) came from `scripts/collect_live_v2.py` with a rule file in `configs/live/`. This collector is in the Git tag `archive/pre-rollback-e13f25d`. `reproducibility/LIVE_V2_FACTS.json` and `reproducibility/LIVE_V3_FACTS.json` contain the recorded hashes.
7. Get the external audit corpora (DATA_SPEC §17):
   1. Run `git clone -c core.autocrlf=false https://github.com/ngxtnhi/ViLexNorm.git data/external/ViLexNorm`.
   2. Run `git -C data/external/ViLexNorm checkout 1070c6b9b00830fad278f48d9797df9ae1c942ac`.
   3. Put the three CSV files of `tarudesu/ViOCD` (`train.csv`, `val.csv`, `test.csv`) at revision `25e1851683ebc407d28e5a2d514b7ae0eadd4e4b` into `data/external/ViOCD/`.

   The archived scripts that read these files (Git tag `archive/pre-rollback-e13f25d`) do a check of their hashes.
8. The earlier audit and diagnostic scripts remain in `archive/pre-rollback-e13f25d`: `scripts/data_audit.py`, `scripts/candidate_pools.py` and `scripts/diagnostic_cv.py`. Their recorded facts remain historical evidence. The current `scripts/eda_train.py` was rebuilt for Week 6; use its Train-only workflow and preserve existing outputs. [DATA_UPGRADE_VI](../docs/data/DATA_UPGRADE_VI.md) retains the earlier data-audit record.

## Dataset catalog

Each row is one dataset or one data resource. Paths are relative to `data/`, except the row that starts with `configs/`. "Facts" is the public file in `reproducibility/` with the counts and hashes. "Card" is the section in [`docs/data/DATASET_CARDS.md`](../docs/data/DATASET_CARDS.md).

| Dataset | Role | Version | Path | Facts | Card | Use | Source on a new machine |
|---|---|---|---|---|---|---|---|
| ViSpamReviews v2 | Benchmark (ReviewGuard) | Commit `01a965c7` | `raw/vispamdetection/` | `DATA_FACTS.json` | A1 | Train for CV. Dev and Test only after their gates | Public clone (steps 1–3) |
| UIT-ViSD4SA | Benchmark (ReviewInsight) | Commit `0a503883` | `raw/UIT-ViSD4SA/` | `INSIGHT_DATA_FACTS.json` | A2 | Official splits only | Public clone (step 5) |
| UIT-ViSFD | Overlap check | Archive file | `raw/UIT-ViSFD.zip` | `INSIGHT_DATA_FACTS.json` | Audited, not used | Overlap check only. Not for training or evaluation | Optional historical overlap source, DATA_SPEC §13.3 |
| Fold manifests (4) | CV protocol | Frozen 2026-10-24 | `manifests/cv5_row.json`, `cv3_row.json`, `gcv5_product.json`, `gcv3_product.json` | `folds.md` | — | Keep frozen files. Reconstruct only in temporary storage | Private copy from the team (step 4) |
| VietTrust-Eval, VietTrust-Swap | Evaluation samples | Frozen 2026-10-23 | `manifests/viettrust_eval.json`, `viettrust_swap.json` | `INSIGHT_DATA_FACTS.json` | C1, C2 | Annotation and evaluation | Private frozen copies from the team (step 5) |
| VietTrust-Anchor | Annotator-shift anchor | Frozen 2026-10-23 | `manifests/viettrust_anchor.json` | `INSIGHT_DATA_FACTS.json` | C4 | Pass A06 only | Private frozen copy from the team (step 5) |
| VietTrust-Live v1 | Test set (out of time) | 2026-10-23 | `live/viettrust_live.json`, `live/raw/`, `live/terms/` | `LIVE_FACTS.json` | C3 | Test event only | Private copy from the team (no new collection) |
| VietTrust-Live v2 | Test set (empty by rule) | 2026-10-24 | `live/v2/` | `LIVE_V2_FACTS.json` | C3 | Record only | Private copy from the team |
| VietTrust-Live v3 | Test set (secondary) | 2026-10-24 | `live/v3/` | `LIVE_V3_FACTS.json` | C3 | Test event only | Private copy from the team |
| Live v1 backup | Backup copy | 2026-10-23 | `viettrust_live_backup_2026-10-23.zip` | — | — | Restore only | Private copy from the team |
| VietTrust-Tiki-Extra v1 | Unlabeled development pool | Snapshot `d43` | `external/tiki/v1/main/snapshots/d43/` (the D-42 pool is `external/tiki/v1/main/pool.jsonl`) | `TIKI_EXTRA_V1_FACTS.json` | B4 | Annotation candidates. Training waits for D-39. Never Dev or Test | Private copy from the team |
| VietTrust-TGDD-Extra v1 | Unlabeled development pool | Snapshot `d43` | `external/tgdd/v1/main/snapshots/d43/` | `TGDD_EXTRA_V1_FACTS.json` | B5 | As Tiki-Extra | Private copy from the team |
| VietTrust-HoangHa-Extra v1 | Unlabeled development pool | Snapshot `d43` | `external/hoangha/v1/main/snapshots/d43/` | `HOANGHA_EXTRA_V1_FACTS.json` | B6 | As Tiki-Extra | Private copy from the team |
| VietTrust-Shopee-Extra v1 | Stopped source | — | `external/shopee/v1/` | `SHOPEE_EXTRA_V1_FACTS.json` | B3 | Evidence only | Private copy from the team |
| FPT Shop, CellphoneS, Lazada | Observation evidence | 2026-10-24 | `external/fptshop/`, `external/cellphones/`, `external/lazada/` | — | — | Evidence only. No reviews | Private copy from the team |
| Terms snapshots | Provenance | 2026-10-24 | `external/terms_2026-10-24/` | — | — | Evidence only | Private copy from the team |
| ViLexNorm | External corpus | Commit `1070c6b9` | `external/ViLexNorm/` | — | B1 | Source of the informal lexicon only | Public clone (step 7) |
| Informal lexicon v0 | Derived resource | v0 | `configs/text/informal_lexicon_v0.yaml` (in Git) | — | B1 | Coverage counts and robustness candidates. Never a model input | In the repository |
| ViOCD | External corpus (rejected) | Revision `25e18516` | `external/ViOCD/` | — | Audited, not used | Record only | Public download (step 7) |
| Label Studio files of 2026-10-24 | Annotation tool output, no labels | Archived A02 tools | `annotations/labelstudio/` | — | — | Private. Not labels | Private copy from the team |
| Label Studio current local files | Application state, calibration and Huy's A04 pass | A02, A03, A04; checked 2026-11-10 | Database `annotations/labelstudio/huy-week5/`; separate Week-6 bundles and exports in `annotations/` | `week6/validation.json`, section `a04_excel_import` | — | Five self-written tasks, 50 calibration tasks and completed SV1 A04: 84 aspect, 10 type, 168 match. Keep all annotations private | Private database backup; [CMD guide](../docs/annotation/CHAY_LABEL_STUDIO_VI.md) |
| Fact checks | Historical check output | 2026-10-23 | `DATA_FACTS.check.json`, `INSIGHT_DATA_FACTS.check.json` | — | — | Compare with frozen records in `reproducibility/` | Preserve existing copies; current onboarding does not regenerate them |

The private copies go from one team member to the other through a private channel, for example the private Kaggle dataset of IMPLEMENTATION_PLAN §3.2. Do not commit data to Git, and do not publish it (AGENTS rule 8, DATA_SPEC §11). After you copy a private dataset, compare its SHA-256 with the facts file.

The authors of the two corpora supply them for research use, and the annotations are derived from ViSpamReviews rows. Do not redistribute rows or annotations. Redact phone numbers, URLs, shop names and order codes in all screenshots, figures and slides (DATA_SPEC §11).
