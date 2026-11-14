# models/

This ignored directory holds private model artifacts and pinned segmentation resources.
[PROJECT_STATUS](../docs/PROJECT_STATUS.md) records current evidence and gates.

**Local API update, 2026-11-14 (D-90):** `m1_c_none_d82/` contains Huy's unchanged C_none artifact and is now the B04 default. Its manifest SHA-256 is `e5ca048cedfb0fe1e380127c1b699c4b14f0a4499dd911c33ae7c97c89a96175`. The API reports `model_id=M1_experimental` and `bundle_id=e5ca048cedfb`. It remains uncalibrated and has no Test result. The original M1 stays available for comparison.

To install the private `VietTrust_C_none_D82_Minh.zip`, copy the contents of `bundle/` into `models/m1_c_none_d82/`. Keep the original bundle unchanged. The pinned resources in `resources/` match the existing D05 resources under `models/vncorenlp/`. For resource setup, refer to [PREPROCESSING_VI](../docs/PREPROCESSING_VI.md). For startup and validation, refer to the [B04 record](../reproducibility/b04/README.md).

**Status, 2026-11-10:** `baseline_m1_week6/` contains a private M1 refit on the full verified ViSpamReviews Train population, using C=2 selected by Train CV. JSON and pickle-free NumPy arrays have verified hashes and loader parity. This uncalibrated handoff is for G1 integration. Neural checkpoints and evaluated release bundles remain pending. Refer to [PROJECT_STATUS](../docs/PROJECT_STATUS.md).

| Artifact | Location | Role |
|---|---|---|
| M1 A, C=2, seed 42 | `models/baseline_m1_week6/` | Original full-Train, uncalibrated array handoff; retained unchanged |
| M1 C_none, C=2, seed 42 | `artifacts/experiments/m1_c_none_d82/bundle/` | Separate experimental full-Train bundle; [manifest and checks](../docs/M1_CANDIDATE_INTEGRATION_VI.md) |
| C_none transfer ZIP | `artifacts/handoff/VietTrust_C_none_D82_Minh.zip` | Private bundle and pinned resources; [local checker](../docs/MINH_C_NONE_HANDOFF_VI.md) |
| VnCoreNLP resources | `models/vncorenlp/` | Upstream jar and two `wseg` resources, pinned in `configs/text/segmenter.yaml` |

The C_none bundle retains model family M1. Its versioned adapter lowercases the
word input before tone normalization and segmentation. It does not replace the
registered recipe or the original A bundle. Both handoffs are uncalibrated.

I1 has UIT Train/Dev results, but its fitted estimators were not persisted.
Its private predictions and run records are under `artifacts/insight/`.
No evaluated release bundle exists.

```text
models/
├── m1_c_none_d82/     # current local B04 candidate, not a release bundle
├── baseline_m1_week6/  # uncalibrated private M1 handoff, not a release bundle
├── checkpoints/   # per-run training checkpoints (resumable on Kaggle)
├── final/         # Train refits used in the Test event
└── bundles/       # immutable release bundles (SYSTEM_SPEC §2)
```

N03 checkpoints belong to their private run directory. The runner keeps the latest
resume state and best weights during a fold. It retires temporary weights only
after verifying the completed fold and its saved logits. Group-CV seed-42 models
required by ML_SPEC §17.2 remain outside this policy.

Future final refits and release bundles follow [ML_SPEC §10](../docs/ML_SPEC.md#10-final-evaluation-gates-g3g4)
and [SYSTEM_SPEC §2](../docs/SYSTEM_SPEC.md#2-model-bundle).
The deployed image must contain the bundle evaluated in the Test event.
License and private-sharing requirements follow [DATA_SPEC §11](../docs/DATA_SPEC.md#11-rights-and-privacy).
Do not publish fine-tuned weights derived from research-only data.
