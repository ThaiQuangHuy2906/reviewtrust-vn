# Fold manifests (ROADMAP D04)

Frozen once on `P_bench` Train (14,284 rows, file order) by `scripts/make_folds.py`; never regenerated. The manifests themselves (row ID → fold) are private in `data/manifests/`; this file holds only their hashes and class supports. SHA-256 = canonical JSON of the row → fold mapping (`reviewtrust.data.manifests.canonical_sha256`).

- scikit-learn 1.9.1, `shuffle=True`, `random_state=42` (ML_SPEC §5.1).
- Product groups (D-23): 1,637 groups for 1,684 products; 25 groups hold several products (max 19 products, 133 rows).
- Group manifests: no product group spans two folds; supports equal `group_fold_support` in `reproducibility/DATA_FACTS.json` (checked by the script and by `tests/test_data_real.py`).

| Manifest | Splitter | Folds | Assignments SHA-256 | Scoring-fold supports (NO / S1 / S2 / S3) |
|---|---|---:|---|---|
| `cv5_row` | StratifiedKFold | 5 | `4b03b9d003fcaaba8b8ec0f67f9dd6ef1293a3226e01b8839a24a6f293f03213` | 2102/42/221/492; 2102/42/221/492; 2101/42/221/493; 2101/43/220/493; 2101/42/220/493 |
| `cv3_row` | StratifiedKFold | 3 | `75ab7e969cb397602b09856f456e8ca2da57da5375954c046080cc310597d430` | 3503/71/367/821; 3502/70/368/821; 3502/70/368/821 |
| `gcv5_product` | StratifiedGroupKFold (product groups) | 5 | `107ca5ddfc84e7d24e99249572aeff860c50b3f440e411c36c3ca1e20267e75e` | 2101/43/222/494; 2101/42/220/492; 2103/42/220/493; 2101/42/220/492; 2101/42/221/492 |
| `gcv3_product` | StratifiedGroupKFold (product groups) | 3 | `5e29e0e5424097aa6fca4700f98d55310d26bd0e858f9778fb572c89a5a269d5` | 3503/70/368/821; 3502/70/366/821; 3502/71/369/821 |

Inner early-stopping splits (ML_SPEC §5.4) are regenerated at run time by `reviewtrust.data.manifests.inner_split` with the same pinned scikit-learn version.
