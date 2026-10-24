# data/

Git-ignored working area for ViSpamReviews, UIT-ViSD4SA and the VietTrust-Eval annotations. Nothing in this folder except this README is committed.

```text
data/
├── raw/vispamdetection/   # author repository clone at the pinned commit (DATA_SPEC §2)
├── raw/UIT-ViSD4SA/       # aspect-sentiment corpus, files pinned by SHA-256 (DATA_SPEC §13)
├── raw/UIT-ViSFD.zip      # only for the overlap check, never for training (DATA_SPEC §13.3)
├── annotations/           # labels of both annotators and the adjudicated sets (private)
│   └── labelstudio/       # Label Studio task files, configs and private item keys (scripts/annotation_export.py)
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

Steps (on Windows: clone with `git clone -c core.autocrlf=false …` so text files keep LF and their hashes, and run the scripts with `python -X utf8 -I …`):

1. Clone the author repository and check out commit `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4`.
2. Verify archive and file SHA-256 values against [DATA_SPEC §2](../docs/DATA_SPEC.md#2-acquisition-and-fingerprints).
3. Run `python -I scripts/data_facts.py data/raw/vispamdetection data/DATA_FACTS.check.json` and confirm it matches `reproducibility/DATA_FACTS.json` (with the pinned versions in README Quick start the files are identical).
4. The fold manifests (ML_SPEC §5.1) were frozen on 2026-10-24; `python -X utf8 -I scripts/make_folds.py data/raw/vispamdetection data/manifests reproducibility/folds.md` recreates identical files on a new machine and refuses to overwrite different ones. Compare with the hashes in `reproducibility/folds.md`.
5. Clone UIT-ViSD4SA and download `UIT-ViSFD.zip` (overlap check only), then run `python -I scripts/insight_data_facts.py data/raw/UIT-ViSD4SA data/INSIGHT_DATA_FACTS.check.json --visfd data/raw/UIT-ViSFD.zip --vispam data/raw/vispamdetection --eval-manifest data/manifests/viettrust_eval.json --swap-manifest data/manifests/viettrust_swap.json --anchor-manifest data/manifests/viettrust_anchor.json`; the file hashes, counts and the three manifest hashes must match `reproducibility/INSIGHT_DATA_FACTS.json` and [DATA_SPEC §14.2, §14.6](../docs/DATA_SPEC.md#142-sample-frozen) and [§16.2](../docs/DATA_SPEC.md#162-sample-frozen).
6. VietTrust-Live is already collected ([DATA_SPEC §15.6](../docs/DATA_SPEC.md#156-collected-set-frozen)). `scripts/collect_live.py` documents the rule, but a new run would give a different set; check the private copy against the recorded hash instead (`sha256sum data/live/viettrust_live.json`). Versions v2 and v3 ([DATA_SPEC §15.7](../docs/DATA_SPEC.md#157-supplementary-versions-v2-and-v3-decisions-d-33-d-34)) come from `scripts/collect_live_v2.py` with a rule file in `configs/live/`; a rerun only validates an existing version. `src/reviewtrust/data/fingerprints.py` holds every recorded hash.
7. External audit corpora (DATA_SPEC §17): `git clone -c core.autocrlf=false https://github.com/ngxtnhi/ViLexNorm.git data/external/ViLexNorm` (commit `1070c6b9`) and the three CSV files of `tarudesu/ViOCD` at revision `25e18516` into `data/external/ViOCD/`; hashes are checked by the scripts that read them.
8. Audits and EDA (counts only): `scripts/data_audit.py`, `scripts/candidate_pools.py`, `scripts/eda_train.py`, `scripts/diagnostic_cv.py` (commands in [docs/data/DATA_UPGRADE_VI.md](../docs/data/DATA_UPGRADE_VI.md) §15).

Both corpora are provided by their authors for research use, and the annotations are derived from ViSpamReviews rows. Do not redistribute rows or annotations, and redact phone numbers, URLs and shop names in any figure or slide.
