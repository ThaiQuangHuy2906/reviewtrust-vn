# models/

This ignored directory holds private model artifacts and pinned segmentation resources.
[PROJECT_STATUS](../docs/PROJECT_STATUS.md) records current evidence and gates.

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

N03 checkpoints belong to their private run directory. The runner keeps the latest
resume state and best weights during a fold. It retires temporary weights only
after verifying the completed fold and its saved logits. Group-CV seed-42 models
required by ML_SPEC §17.2 remain outside this policy.

Future final refits and release bundles follow [ML_SPEC §10](../docs/ML_SPEC.md#10-final-evaluation-gates-g3g4)
and [SYSTEM_SPEC §2](../docs/SYSTEM_SPEC.md#2-model-bundle).
The deployed image must contain the bundle evaluated in the Test event.
License and private-sharing requirements follow [DATA_SPEC §11](../docs/DATA_SPEC.md#11-rights-and-privacy).
Do not publish fine-tuned weights derived from research-only data.
