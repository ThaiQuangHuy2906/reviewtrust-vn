# models/

This ignored directory holds private model artifacts, release bundles, and pinned segmentation resources.
[PROJECT_STATUS](../docs/PROJECT_STATUS.md) records current evidence and gates.

**Active local release bundle (`M4 + I2`):** `models/bundles/release-3/` holds the local verified `release-3` `M4` (`T = 1.212031`) + `I2` release bundle used by `OPEN-WEB-APP.cmd`. Refer to [WEB_DEPLOYMENT_VI](../docs/WEB_DEPLOYMENT_VI.md) for local startup, bundle build, and verification.

| Artifact | Location | Role |
|---|---|---|
| Local `release-3` bundle (`M4 + I2`) | `models/bundles/release-3/` | Active local serving bundle (`OPEN-WEB-APP.cmd`, CPU fp32) |
| Local `release-2` bundle (`M4 + I2`, preserved) | `models/bundles/release-2-final-20261211/` | Preserved prior `release-2` local bundle (unchanged) |
| M1 A, C=2, seed 42 (historical) | `models/baseline_m1_week6/` | Original full-Train, uncalibrated array handoff; retained unchanged |
| M1 C_none, C=2, seed 42 (historical) | `models/m1_c_none_d82/` (`e5ca048cedfb`) | Separate experimental B04/G1 bundle; [consolidated M1 study](../docs/reports/M1_CASE_STUDY_VI.md) |
| VnCoreNLP resources | `models/vncorenlp/` | Upstream jar and two `wseg` resources, pinned in `configs/text/segmenter.yaml` |

Historical B04/G1 M1 artifacts (`baseline_m1_week6/`, `m1_c_none_d82/`) remain uncalibrated and are not production release bundles; refer to [the B04 record](../reproducibility/b04/README.md) and [PREPROCESSING_VI](../docs/PREPROCESSING_VI.md).

```text
models/
├── bundles/release-3/                 # active local release-3 M4 + I2 bundle (SYSTEM_SPEC §2)
├── bundles/release-2-final-20261211/  # preserved prior local release-2 bundle (unchanged)
├── vncorenlp/                         # pinned VnCoreNLP 1.2 jar and wseg resources
├── baseline_m1_week6/                 # historical uncalibrated M1 handoff
└── m1_c_none_d82/                     # historical uncalibrated M1 C_none candidate
```

Final release bundles follow [ML_SPEC §10](../docs/ML_SPEC.md#10-final-evaluation-gates-g3g4)
and [SYSTEM_SPEC §2](../docs/SYSTEM_SPEC.md#2-model-bundle).
The deployed image must contain the bundle evaluated in the Test event.
License and private-sharing requirements follow [DATA_SPEC §11](../docs/DATA_SPEC.md#11-rights-and-privacy).
Do not publish fine-tuned weights derived from research-only data.
