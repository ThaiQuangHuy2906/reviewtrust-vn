# models/

Git-ignored. Holds checkpoints and release bundles.

```text
models/
├── checkpoints/   # per-run training checkpoints (resumable on Kaggle)
├── final/         # Train refits used in the Test event
└── bundles/       # immutable release bundles (SYSTEM_SPEC §2)
```

A bundle contains ReviewGuard `safetensors` weights, the runtime ReviewInsight model (`insight/`), tokenizer and segmenter files, `calibration.json`, `labels.json`, `preprocess.json`, `aggregation.json`, `card.json` and a `manifest.json` with SHA-256 for every file. The deployed image must contain exactly the bundle evaluated in the Test event.

Backbone licences (ML_SPEC §6.0, DATA_SPEC §11): `vinai/phobert-base` MIT; `Qualcomm-AI-Research/BamiBERT` BSD-3-Clause-Clear + Qualcomm responsible-AI licence; `uitnlp/visobert` research use, public serving only after the confirmation recorded in ROADMAP D11. The fine-tuned weights are derived from research-only data, so share them privately with the instructor rather than publishing them. See [ML_SPEC](../docs/ML_SPEC.md) and [SYSTEM_SPEC](../docs/SYSTEM_SPEC.md).
