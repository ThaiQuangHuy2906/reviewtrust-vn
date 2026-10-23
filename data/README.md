# data/

Git-ignored working area for ViSpamReviews, UIT-ViSD4SA and the VietTrust-Eval annotations. Nothing in this folder except this README is committed.

```text
data/
├── raw/vispamdetection/   # author repository clone at the pinned commit (DATA_SPEC §2)
├── raw/UIT-ViSD4SA/       # aspect-sentiment corpus, files pinned by SHA-256 (DATA_SPEC §13)
├── raw/UIT-ViSFD.zip      # only for the overlap check, never for training (DATA_SPEC §13.3)
├── annotations/           # VietTrust-Eval labels from both annotators and the adjudicated set (private)
├── extracted/             # unzipped archives (exclude __MACOSX/ and .DS_Store)
├── interim/               # normalized and segmented text, description window caches
├── live/                  # VietTrust-Live from Tiki (DATA_SPEC §15.6); cannot be re-collected identically: back it up
└── manifests/             # schema map, fold manifests, viettrust_eval.json, viettrust_swap.json, viettrust_anchor.json, eligibility lists (private)
```

Steps (on Windows: clone with `git clone -c core.autocrlf=false …` so text files keep LF and their hashes, and run the scripts with `python -X utf8 -I …`):

1. Clone the author repository and check out commit `01a965c7dc67a1059153d2cfc26b681fc8b9cfb4`.
2. Verify archive and file SHA-256 values against [DATA_SPEC §2](../docs/DATA_SPEC.md#2-acquisition-and-fingerprints).
3. Run `python -I scripts/data_facts.py data/raw/vispamdetection data/DATA_FACTS.check.json` and confirm it matches `reproducibility/DATA_FACTS.json` (with the pinned versions in README Quick start the files are identical).
4. Build the fold manifests (ML_SPEC §5.1) and commit only their SHA-256 values to `reproducibility/`.
5. Clone UIT-ViSD4SA and download `UIT-ViSFD.zip` (overlap check only), then run `python -I scripts/insight_data_facts.py data/raw/UIT-ViSD4SA data/INSIGHT_DATA_FACTS.check.json --visfd data/raw/UIT-ViSFD.zip --vispam data/raw/vispamdetection --eval-manifest data/manifests/viettrust_eval.json --swap-manifest data/manifests/viettrust_swap.json --anchor-manifest data/manifests/viettrust_anchor.json`; the file hashes, counts and the three manifest hashes must match `reproducibility/INSIGHT_DATA_FACTS.json` and [DATA_SPEC §14.2, §14.6](../docs/DATA_SPEC.md#142-sample-frozen) and [§16.2](../docs/DATA_SPEC.md#162-sample-frozen).
6. VietTrust-Live is already collected ([DATA_SPEC §15.6](../docs/DATA_SPEC.md#156-collected-set-frozen)). `scripts/collect_live.py` documents the rule, but a new run would give a different set; check the private copy against the recorded hash instead (`sha256sum data/live/viettrust_live.json`).

Both corpora are provided by their authors for research use, and the annotations are derived from ViSpamReviews rows. Do not redistribute rows or annotations, and redact phone numbers, URLs and shop names in any figure or slide.
