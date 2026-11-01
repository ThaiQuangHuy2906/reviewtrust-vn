# VietTrust — References and Verification Ledger

**Contract version:** 4.2.0 · **Checked:** 2026-10-18

Each literature number has its dataset version, population, metric definition and protocol. Do not show an experiment that the project did not run as a result.

**Implementation record, 2026-11-01:** local Week-5 checks are recorded in [PROJECT_STATUS](PROJECT_STATUS.md). That update does not change the literature verification dates below. Published results remain external evidence, not new VietTrust measurements.

## 1. Dataset and baselines

1. Co Van Dinh, Son T. Luu, Anh Gia-Tuan Nguyen. *Detecting Spam Reviews on Vietnamese E-Commerce Websites.* In *Intelligent Information and Database Systems* (ACIIDS 2022), Springer, pp. 595–607. arXiv: <https://arxiv.org/abs/2207.14636>
2. Co Van Dinh, Son T. Luu. *Metadata Integration for Spam Reviews Detection on Vietnamese E-Commerce Websites.* International Journal of Asian Language Processing 34(1), 2024. DOI: <https://doi.org/10.1142/S2717554524500024> · arXiv: <https://arxiv.org/abs/2405.13292>
3. Author repository (data archives, notebooks): <https://github.com/sonlam1102/vispamdetection>
4. Gated Hugging Face copies: <https://huggingface.co/datasets/sonlam1102/vispamdetection>, <https://huggingface.co/datasets/sonlam1102/vispamdetection2>

## 2. Models and tools

5. Dat Quoc Nguyen, Anh Tuan Nguyen. *PhoBERT: Pre-trained language models for Vietnamese.* Findings of EMNLP 2020. <https://arxiv.org/abs/2003.00744> · <https://github.com/VinAIResearch/PhoBERT>
6. Thanh Vu et al. *VnCoreNLP: A Vietnamese Natural Language Processing Toolkit.* NAACL 2018 Demonstrations. <https://arxiv.org/abs/1801.01331> · <https://github.com/vncorenlp/VnCoreNLP> · Python wrapper `py_vncorenlp` 0.1.4 (PyPI)
7. Yinhan Liu et al. *RoBERTa: A Robustly Optimized BERT Pretraining Approach.* 2019. <https://arxiv.org/abs/1907.11692>
8. Guolin Ke et al. *LightGBM: A Highly Efficient Gradient Boosting Decision Tree.* NeurIPS 2017.
9. Fabian Pedregosa et al. *Scikit-learn: Machine Learning in Python.* JMLR 12, 2011.

## 3. Methods

10. Tsung-Yi Lin et al. *Focal Loss for Dense Object Detection.* ICCV 2017. <https://arxiv.org/abs/1708.02002>
11. Aditya Krishna Menon et al. *Long-tail learning via logit adjustment.* ICLR 2021. <https://arxiv.org/abs/2007.07314>
12. Yin Cui et al. *Class-Balanced Loss Based on Effective Number of Samples.* CVPR 2019. <https://arxiv.org/abs/1901.05555>
13. Chuan Guo, Geoff Pleiss, Yu Sun, Kilian Q. Weinberger. *On Calibration of Modern Neural Networks.* ICML 2017. <https://arxiv.org/abs/1706.04599>
14. Glenn W. Brier. *Verification of forecasts expressed in terms of probability.* Monthly Weather Review 78(1), 1950.
15. Bradley Efron, Robert Tibshirani. *An Introduction to the Bootstrap.* Chapman & Hall, 1993.
16. Matthew D. Zeiler, Rob Fergus. *Visualizing and Understanding Convolutional Networks.* ECCV 2014 (occlusion sensitivity). <https://arxiv.org/abs/1311.2901>
17. Nitin Jindal, Bing Liu. *Opinion Spam and Analysis.* WSDM 2008.
18. Nils Reimers, Iryna Gurevych. *Sentence-BERT.* EMNLP 2019. <https://arxiv.org/abs/1908.10084> (the description encoder of the v2 paper uses it)

## 4. Platform documentation, context sources and ABSA

19. Hugging Face Spaces overview (hardware, paid-plan requirement): <https://huggingface.co/docs/hub/spaces-overview>
20. Google Cloud Run pricing (free tier): <https://cloud.google.com/run/pricing>
21. OWASP, CSV Injection: <https://owasp.org/www-community/attacks/CSV_Injection>
22. Course brief (supplied by the instructor): `docs/course/course_requirements.pdf`
23. Luật Bảo vệ quyền lợi người tiêu dùng số 19/2023/QH15 (passed 20 June 2023), Article 10 — cited in the proposal for the legal context.
24. VnBusiness, "Doanh thu thương mại điện tử lần đầu vượt mốc 31 tỷ USD", 29 Jan 2026, reporting a Ministry of Industry and Trade press conference — cited in the proposal for market size: <https://vnbusiness.vn/doanh-thu-thuong-mai-dien-tu-lan-dau-vuot-moc-31-ty-usd.html>. A secondary source: if the report of the ministry is available, use that report in the final report.

### Aspect-based sentiment analysis (added in v3.0.0)

25. Kim Nguyen Thi Thanh, Sieu Huynh Khai, Phuc Pham Huynh, Luong Phan Luc, Duc-Vu Nguyen, Kiet Van Nguyen. *Span Detection for Aspect-Based Sentiment Analysis in Vietnamese.* PACLIC 35, 2021, pp. 318–328. <https://aclanthology.org/2021.paclic-1.34> · arXiv: <https://arxiv.org/abs/2110.07833> · data: <https://github.com/kimkim00/UIT-ViSD4SA>
26. Luong Luc Phan, Phuc Huynh Pham, Kim Thi-Thanh Nguyen, Sieu Khai Huynh, Tham Thi Nguyen, Luan Thanh Nguyen, Tin Van Huynh, Kiet Van Nguyen. *SA2SL: From Aspect-Based Sentiment Analysis to Social Listening System for Business Intelligence.* KSEM 2021, Springer, pp. 647–658 (UIT-ViSFD). arXiv: <https://arxiv.org/abs/2105.15079> · data: <https://github.com/LuongPhan/UIT-ViSFD>
27. Maria Pontiki, Dimitris Galanis, John Pavlopoulos, Harris Papageorgiou, Ion Androutsopoulos, Suresh Manandhar. *SemEval-2014 Task 4: Aspect Based Sentiment Analysis.* SemEval 2014, pp. 27–35.

### Backbone candidates (added in v4.0.0)

28. Quoc-Nam Nguyen, Thang Chau Phan, Duc-Vu Nguyen, Kiet Van Nguyen. *ViSoBERT: A Pre-Trained Language Model for Vietnamese Social Media Text Processing.* EMNLP 2023. <https://arxiv.org/abs/2310.11166> · <https://huggingface.co/uitnlp/visobert>
29. Dat Quoc Nguyen, Thinh Pham, Chi Tran, Linh The Nguyen. *BamiBERT: A New BERT-based Language Model for Vietnamese.* arXiv:2607.02259, 2026. <https://arxiv.org/abs/2607.02259> · <https://huggingface.co/Qualcomm-AI-Research/BamiBERT>
30. Alexis Conneau et al. *Unsupervised Cross-lingual Representation Learning at Scale* (XLM-R). ACL 2020. <https://arxiv.org/abs/1911.02116> (the architecture of ViSoBERT. The project discusses XLM-R-large, but does not use it)

## 5. Verification ledger

| ID | Source examined | Finding | Limit |
|---|---|---|---|
| V1 | Author repository, commit `01a965c7dc67…` (2026-01-28), cloned | `dataset/` contains v1, v2 raw and `full_meta_data` archives. No LICENSE file. README says research purposes. Notebook paths are different from those that the README lists | Repository can change. Pin the commit |
| V2 | v2 archives, extracted and hashed | Counts, schema, 34-row difference, Train count difference vs paper Table 2, platforms, products, overlap (DATA_FACTS.json) | Facts about this commit only |
| V3 | Notebook `meta-data/BERT/pt-vispam-transformers.ipynb` | Review-only PhoBERT: pooler output, dropout 0.3, max length 100, lr 2e-5, balanced-weight CE, 20 epochs with patience-3 Dev early stopping, seed 42. Test macro-F1 0.7156 from `f1_score(average="macro")` | Outputs read from the saved notebook. Not executed again |
| V4 | Notebook `meta-data/BERT/pt-vispam-transformers-description.ipynb` | Description model: frozen SBERT embedding of `clean_description` concatenated with pooler output. Test macro-F1 0.7349. The mean of the per-class F1 values is the printed value | Not executed again |
| V5 | Notebook `meta-data/sentence-embedding/pt-vispam-phobert-sentence-embedding-description.ipynb` | SBERT trained on (comment, description) pairs with `SoftmaxLoss` on the label, 10 epochs (paper says 20) | Not executed again |
| V6 | v2 paper HTML (arXiv v2) | Table 2 counts (Train 10,490/211/1,103/2,480), Table 6 results (71.56, 73.49), max length 100, "10 epochs", metadata "collected from Shopee" | — |
| V7 | v1 paper HTML (arXiv v2) | Label definitions. Three annotators with majority vote. κ 0.72 / 0.68 after training. v1 split counts. PhoBERT 72.17 four-class macro-F1 | — |
| V8 | PhoBERT README (GitHub `master`) | Max length 256. Input must be word-segmented with RDRSegmenter. `phobert-base` MIT, `phobert-base-v2` AGPL-3.0. Fast tokenizer not merged into `transformers` | README can change |
| V9 | `py_vncorenlp` 0.1.4 source (PyPI sdist) | Uses `pyjnius`. Downloads jar/models from VnCoreNLP GitHub `master` with `wget`. Constructor calls `os.chdir` | Thread safety not known |
| V10 | Hugging Face Spaces docs | A paid plan is necessary to create Gradio/Docker Spaces. CPU Basic = 2 vCPU, 16 GB. Free accounts can host a maximum of 2 ZeroGPU Gradio Spaces | Policy can change |
| V11 | Cloud Run pricing page | 180,000 vCPU-s, 360,000 GiB-s, 2 M requests free per month per billing account (us-central1 pricing basis) | Prices change. Set a budget alert |
| V12 | Third-party summary of Kaggle limits (gpuperhour.com, 2026-09-21) | 12-hour GPU sessions, as the Kaggle docs state. Weekly GPU quota not published, usually reported as approximately 30 h | Do a check of the quota shown in the Kaggle account |
| V13 | Course brief PDF (4 pages) | Seven steps, five deliverables, weeks 3/6/10, rubric 30/30/30/10. Week 3 asks for a 1–2-page proposal, which the instructor later extended to 2 pages to less than 10 pages (D-19) | No final date given |
| V14 | Law 19/2023/QH15 text (provincial portal copy) and MOIT news page | Number, passing date 20 June 2023, Article 10 clauses on misleading information and platform display of reviews | No second check of the effective date here |
| V15 | VnBusiness article, 29 Jan 2026 | 2025 e-commerce revenue ≈ US$31 billion, +25.5%, attributed to an MOIT press conference | Secondary source. No methodology |
| V16 | UIT-ViSD4SA README and `data/*.jsonl`, downloaded and hashed 2026-10-17 | PACLIC 35 citation. 11,122 comments, 35,396 spans, 10 aspects × 3 polarities. Files contain 7,785/1,112/2,225 comments vs README 7,784/1,113/2,225. 122 spans with invalid offsets. No LICENSE file (INSIGHT_DATA_FACTS.json) | Commit not recorded. Pin by SHA-256 |
| V17 | UIT-ViSFD README, paper (arXiv 2105.15079) and `UIT-ViSFD.zip`, hashed | KSEM 2021 citation. 7,786/1,112/2,224 comments. 10,093 texts shared with UIT-ViSD4SA, only 5,398 with a copy in the same-named split. 8 UIT-ViSFD texts are in two splits (D-14) | Used only for the overlap check |
| V19 | ViSoBERT paper HTML (arXiv 2310.11166v1), Table 4, and model card | ViSpamReviews four-class (no preprocessing): ViSoBERT Acc 90.99 / macro-F1 79.06 · PhoBERT-base 89.83 / 76.18 · PhoBERT-large 90.12 / 76.88 · XLM-R-base 90.16 / 76.55 · XLM-R-large 90.36 / 76.75. ≈ 97M parameters, 15K SentencePiece vocabulary, raw text. The paper says that the model is for research purposes. No license named on the card | Split and protocol of the paper itself. The paper does not state that the split is the v2 benchmark split |
| V20 | BamiBERT paper HTML (arXiv 2607.02259) and model card | ViSpamReviews F1 78.20 (Acc 90.76), numbers of other models copied from earlier papers. UIT-ViSFD detection/classification F1 89.14/84.24 vs ViSoBERT 88.63/83.55 and PhoBERT 86.03/78.76. Raw text, 20,481-token vocabulary. BSD-3-Clause-Clear + Qualcomm responsible-AI license. ≈ 0.1B parameters. The loading example of the card has the label "Using transformers<=5.5.0" | F1 averaging not stated. UIT-ViSD4SA not evaluated |
| V18 | ViSpamReviews Train, category "Điện Thoai - Máy Tính" | 1,642 rows, 219 products, 160 with ≥ 5 Train rows. VietTrust-Eval sample of 40 products, 386 reviews (DATA_SPEC §14.2) | Sample drawn with seed 2026. Annotations pending |

## 6. Citation policy for the report

For each external number, record these items:

- Source
- Dataset version and population
- Metric formula
- Quoted or reproduced
- Protocol differences
- Code or artifact revision.

When you compare with the paper, use reference 2 together with the notebook evidence (V3–V5).
