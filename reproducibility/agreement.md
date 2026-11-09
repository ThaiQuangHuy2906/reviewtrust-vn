# Calibration agreement

The two annotators independently labeled 50 UIT-ViSD4SA Train comments.
The registered sample uses seed 2026 and guideline 3.3.0.
Run ID: `calib-ab26b99a7db7c490`. Git commit: `51359d94284045f01eb7ec1073c15a3a9486ee66`. Dirty tree: True.

| Annotator | Pair micro-F1 against original UIT labels | Pair assignments |
|---|---:|---:|
| SV1 | 0.883721 | 158 |
| SV2 | 0.827815 | 159 |

Cohen's kappa covers each aspect and all 30 pairs in the JSON report, with supports.
Each annotator needs positive and negative observations for the binary label.
Kappa is unavailable for 9 of the 30 pairs under this policy.
Polarity-set exact match: 0.908451 (129/142 shared aspects).

Both annotators meet the registered pair micro-F1 threshold of 0.7.

These values are human reference points for RQ4. They are not an upper bound on model F1.
The original corpus labels remain unchanged. This report does not adjudicate disagreements.
