# models/

**D-82, 11/11:** ?? s?a ki?m hash/ghi output c?a facts CLI v? score rule hit I0. [H??ng d?n ki?m t?ch h?p C_none](../docs/M1_CANDIDATE_INTEGRATION_VI.md) ghi bundle experimental ri?ng, b?ng ch?ng v? checklist API/web c?n ch?. D-81 gi? nguy?n snapshot; G1 v? model production ch?a ??i.

The [D-78/D-79 case studies](../docs/M1_LOWERCASE_EXPERIMENT_VI.md) keep the delivered M1 bundle unchanged. Experimental B/C stay in memory during fitting. C lowers the word input before tone normalization and segmentation. The legacy exporter rejects lowercase-enabled features because its loader fixes `lowercase=False`. A future bundle needs versioned preprocessing and vectorizer metadata, with round-trip checks. These studies create no model or release bundle.

This git-ignored folder is reserved for checkpoints and release bundles.

The [D-80 review](../docs/REVIEW_AND_UPGRADE_PLAN_VI.md) reproduced a legacy export mismatch with non-default `sublinear_tf`. D-81 adds full recipe validation before output creation and a separate `m1_experimental_arrays_v1` schema, including raw adapter parity tests. The [D-81 guide](../docs/M1_CASE_WEIGHT_EXPERIMENT_VI.md) defines the boundary. No full-Train experimental bundle has been created or promoted; keep the delivered bundle.

**Status, 2026-11-10:** `baseline_m1_week6/` contains a private M1 refit on the full verified ViSpamReviews Train population, using C=2 selected by Train CV. JSON and pickle-free NumPy arrays have verified hashes and loader parity. This uncalibrated handoff is for G1 integration. Neural checkpoints and evaluated release bundles remain pending. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md).

I1 has real UIT Train/Dev results. Its fitted estimators were not persisted. Private Dev probabilities and run records are under `artifacts/insight/`. No evaluated release bundle exists. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md) and the [baseline guide](../reproducibility/insight/README.md).

**D05 update, 2026-11-06:** `vncorenlp/` contains the pinned jar 1.2 and two `wseg` resources. Their source commit and SHA-256 values are in `configs/text/segmenter.yaml`. These are upstream segmentation resources, not trained VietTrust weights. Refer to the [preprocessing guide](../docs/PREPROCESSING_VI.md).

```text
models/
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
