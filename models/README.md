# models/

This git-ignored folder is reserved for checkpoints and release bundles.

**Local API update, 2026-11-14 (D-84):** `m1_c_none_d82/` contains Huy's unchanged C_none artifact and is now the B04 default. Its manifest SHA-256 is `e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`. The API reports `model_id=M1_experimental` and `bundle_id=e5ca048cedfb`. It remains uncalibrated and has no Test result. The original M1 stays available for comparison.

To install the private `VietTrust_C_none_D82_Minh.zip`, copy the contents of `bundle/` into `models/m1_c_none_d82/`. Keep the original bundle unchanged. The pinned resources in `resources/` match the existing D05 resources under `models/vncorenlp/`. For resource setup, refer to [PREPROCESSING_VI](../docs/PREPROCESSING_VI.md). For startup and validation, refer to the [B04 record](../reproducibility/b04/README.md).

**Status, 2026-11-10:** `baseline_m1_week6/` contains a private M1 refit on the full verified ViSpamReviews Train population, using C=2 selected by Train CV. JSON and pickle-free NumPy arrays have verified hashes and loader parity. This uncalibrated handoff is for G1 integration. Neural checkpoints and evaluated release bundles remain pending. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md).

I1 has real UIT Train/Dev results. Its fitted estimators were not persisted. Private Dev probabilities and run records are under `artifacts/insight/`. No evaluated release bundle exists. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md) and the [baseline guide](../reproducibility/insight/README.md).

**D05 update, 2026-11-06:** `vncorenlp/` contains the pinned jar 1.2 and two `wseg` resources. Their source commit and SHA-256 values are in `configs/text/segmenter.yaml`. These are upstream segmentation resources, not trained VietTrust weights. Refer to the [preprocessing guide](../docs/PREPROCESSING_VI.md).

```text
models/
├── m1_c_none_d82/     # current local B04 candidate, not a release bundle
├── baseline_m1_week6/  # uncalibrated private M1 handoff, not a release bundle
├── checkpoints/   # per-run training checkpoints (resumable on Kaggle)
├── final/         # Train refits used in the Test event
└── bundles/       # immutable release bundles (SYSTEM_SPEC §2)
```

A bundle contains:

- The ReviewGuard `safetensors` weights
- The runtime ReviewInsight model (`insight/`)
- The tokenizer and segmenter files
- `calibration.json`, `labels.json`, `preprocess.json`, `aggregation.json` and `card.json`
- A `manifest.json` with the SHA-256 of each file.

The deployed image must contain the same bundle that the team evaluated in the Test event.

The backbones have these licenses (ML_SPEC §6.0, DATA_SPEC §11):

- `vinai/phobert-base`: MIT
- `Qualcomm-AI-Research/BamiBERT`: BSD-3-Clause-Clear + Qualcomm responsible-AI license
- `uitnlp/visobert`: research use, and public serving only with a recorded confirmation (if not, the license fallback of DATA_SPEC §11).

The fine-tuned weights are derived from research-only data. Thus, share them privately with the instructor. Do not publish them. Refer to [ML_SPEC](../docs/ML_SPEC.md) and [SYSTEM_SPEC](../docs/SYSTEM_SPEC.md).
