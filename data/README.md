# data/

This folder is a git-ignored work area for the project data: the two corpora (ViSpamReviews, UIT-ViSD4SA), the annotations, VietTrust-Live, the Extra pools and the external audit corpora. From this folder, we commit only this README.

```text
data/
├── raw/vispamdetection/   # author repository clone at the pinned commit (DATA_SPEC §2)
├── raw/UIT-ViSD4SA/       # aspect-sentiment corpus, files pinned by SHA-256 (DATA_SPEC §13)
├── raw/UIT-ViSFD.zip      # only for the overlap check, never for training (DATA_SPEC §13.3)
├── annotations/           # labels of both annotators and the adjudicated sets (private)
│   └── labelstudio/       # Label Studio task files, configs and private item keys (2026-10-24 files from the archived A02 tools)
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
3. Run `python -I scripts/data_facts.py data/raw/vispamdetection data/DATA_FACTS.check.json`. Make sure that `data/DATA_FACTS.check.json` is the same as `reproducibility/DATA_FACTS.json` (with the pinned versions in README Quick start, the two files are identical).
4. We froze the fold manifests (ML_SPEC §5.1) on 2026-10-24. The code that made them is in the Git tag `archive/pre-rollback-e13f25d`. On a new machine, copy the four private files into `data/manifests/`. Then compare the `assignments_sha256` value of each file with the Assignments SHA-256 column of `reproducibility/folds.md`. When the team writes `scripts/make_folds.py` again (ROADMAP D04), run it only on a temporary output folder. Do not write to `data/manifests/` or `reproducibility/folds.md`.
5. Do a check of `reproducibility/INSIGHT_DATA_FACTS.json`:
   1. Clone UIT-ViSD4SA.
   2. Download `UIT-ViSFD.zip` (overlap check only).
   3. Run `python -I scripts/insight_data_facts.py data/raw/UIT-ViSD4SA data/INSIGHT_DATA_FACTS.check.json --visfd data/raw/UIT-ViSFD.zip --vispam data/raw/vispamdetection --eval-manifest data/manifests/viettrust_eval.json --swap-manifest data/manifests/viettrust_swap.json --anchor-manifest data/manifests/viettrust_anchor.json`. The file hashes, counts and the three manifest hashes must match `reproducibility/INSIGHT_DATA_FACTS.json` and [DATA_SPEC §14.2, §14.6](../docs/DATA_SPEC.md#142-sample-frozen) and [§16.2](../docs/DATA_SPEC.md#162-sample-frozen).
6. We collected VietTrust-Live ([DATA_SPEC §15.6](../docs/DATA_SPEC.md#156-collected-set-frozen)). `scripts/collect_live.py` documents the rule, but a new run gives a different set. Thus, do not run it again. Do a check of the private copy against the recorded hash (`sha256sum data/live/viettrust_live.json`). Versions v2 and v3 ([DATA_SPEC §15.7](../docs/DATA_SPEC.md#157-supplementary-versions-v2-and-v3-decisions-d-33-d-34)) came from `scripts/collect_live_v2.py` with a rule file in `configs/live/`. This collector is in the Git tag `archive/pre-rollback-e13f25d`. `reproducibility/LIVE_V2_FACTS.json` and `reproducibility/LIVE_V3_FACTS.json` contain the recorded hashes.
7. Get the external audit corpora (DATA_SPEC §17):
   1. Run `git clone -c core.autocrlf=false https://github.com/ngxtnhi/ViLexNorm.git data/external/ViLexNorm`.
   2. Run `git -C data/external/ViLexNorm checkout 1070c6b9b00830fad278f48d9797df9ae1c942ac`.
   3. Put the three CSV files of `tarudesu/ViOCD` (`train.csv`, `val.csv`, `test.csv`) at revision `25e1851683ebc407d28e5a2d514b7ae0eadd4e4b` into `data/external/ViOCD/`.

   The archived scripts that read these files (Git tag `archive/pre-rollback-e13f25d`) do a check of their hashes.
8. The audit, EDA and diagnostic scripts are in the Git tag `archive/pre-rollback-e13f25d`: `scripts/data_audit.py`, `scripts/candidate_pools.py`, `scripts/eda_train.py` and `scripts/diagnostic_cv.py`. The EDA figures and the DX1 result are also in the tag. `reproducibility/DATA_AUDIT.json` and `reproducibility/CANDIDATE_POOLS.json` stay in the repository (commands in [docs/data/DATA_UPGRADE_VI.md](../docs/data/DATA_UPGRADE_VI.md) §15).

The authors of the two corpora supply them for research use, and the annotations are derived from ViSpamReviews rows. Do not redistribute rows or annotations. Redact phone numbers, URLs, shop names and order codes in all screenshots, figures and slides (DATA_SPEC §11).
