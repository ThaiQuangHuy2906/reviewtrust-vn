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
Kappa is not reported for 9 of the 30 pairs under this reporting policy.
Six are mathematically undefined because both annotators have zero positive
observations. The other three have formula-defined κ = 0: `PERFORMANCE#NEUTRAL`,
`STORAGE#NEGATIVE` and `STORAGE#POSITIVE`. Their null outputs reflect the
reporting policy, rather than an undefined formula.
Polarity-set exact match: 0.908451 (129/142 shared aspects).

Both annotators meet the registered pair micro-F1 threshold of 0.7.

These values are human reference points for RQ4. They are not an upper bound on model F1.
The original corpus labels remain unchanged. This report does not adjudicate disagreements.

## Dev agreement before adjudication — 14 November 2026

Both annotators supplied 84 aspect records, 168 relevance records and 10 product types.
The SV2 aspect UI export agrees exactly with its supplied JSONL. Source files remain
unchanged in private `data/annotations/imports/`; working JSONL files are in
`data/annotations/`. Reconstructed validation bundles verify the frozen samples and
raw-text spans. They do not prove the original UI configuration or blind annotation.

| Comparison | Result | Denominator |
|---|---:|---|
| Exact pair sets | 59/84 (70.24%) | Reviews |
| Exact pair sets and evidence spans | 30/84 (35.71%) | Reviews |
| Exact polarity sets | 179/190 (94.21%) | Aspect instances identified by both annotators |
| Relevance label agreement | 122/168 (72.62%), κ = 0.555351 | Natural and swapped pairs together |
| Natural-pair relevance | 62/84, κ = 0.213282 | Natural pairs |
| Swapped-pair relevance | 60/84, κ = 0.556045 | Swapped pairs |
| Product types | 10/10 | Products |

[The dev record](agreement/dev_20261114.json) contains kappa for each aspect and pair,
supports, confusion matrices and source hashes. Nine pair-level kappas are not
reported under the existing rule that each annotator must have positive and
negative observations. Five are mathematically undefined. Four are defined
zeros excluded by this rule: `CAMERA#NEUTRAL`, `STORAGE#NEUTRAL`,
`DESIGN#NEUTRAL` and `SER&ACC#NEUTRAL`. The binary kappas were checked against
scikit-learn; relevance kappa was also derived from the confusion-matrix marginals.
Different label mixes limit comparisons between the natural and swapped subsets.

Before adjudication, there were 25 pair-set disagreements (54 review disagreements
when spans are included) and 46 relevance disagreements. These counts refer to
different units and must not be added. The JSON above retains that earlier snapshot.

## Joint dev adjudication — 14 November 2026

Huy subsequently confirmed that he and Minh agreed to use Huy's version. The final
84 aspect records, 168 relevance records and 10 product types copy SV1, with only
`annotator` changed to `adjudicated`. Labels, spans, identities, notes, guideline
version and record order were checked and preserved. Both independent files remain
unchanged. The pre-adjudication agreement above remains the reported agreement.

[The adjudication receipt](agreement/dev_adjudication_20261114.json) records the
human confirmation, source/output hashes, corpus and sample checks, and coverage.
It is the current completion evidence for A04. The three final files are private in
`data/annotations/`; `configs/annotation.yaml` now records `completed.eval_dev=true`.
The team decision was reported by Huy; no item-level discussion transcript was supplied.
Test and Live/Anchor annotations remain pending under their existing gates.

## Clarification of joint dev review — 15 November 2026

Huy confirmed that both annotators reviewed the content together, discussed
differences, and agreed on the final labels. This clarification supplements
the 14 November record and explains the human review behind the final decision.
The final files retain SV1's labels and spans. No new annotation pass or label
change is recorded. Refer to [D-98](decisions.md#d-98--clarify-joint-annotation-review-in-the-data-report).

The 59/84 pair-set matches and 30/84 matches including spans measure agreement
before discussion. The 179/190 polarity matches are conditional on both
annotators identifying an aspect. Of 46 relevance disagreements, 37 have
SV1=MATCH and SV2=NONE. The guideline includes short generic product praise
under MATCH. NONE covers no product opinion or inability to decide.
This pattern does not establish the cause of each disagreement.

Joint review establishes the team's consensus reference. It does not supply
an independent estimate of semantic accuracy or a new agreement score.
The original agreement and adjudication receipts remain historical evidence.

## Formula and reporting-rule verification — 15 November 2026

[D-99](decisions.md#d-99--correct-kappa-reporting-language-and-summarize-annotation-agreement)
corrects the report's earlier description of all nine calibration values as
mathematically undefined. The existing JSON records and calculation rule stay unchanged.

For each binary pair, the observed agreement is `(both_positive + both_negative) / n`.
With positive counts `a` and `b`, expected agreement is
`(a*b + (n-a)*(n-b)) / n²`. Cohen's formula is `(p_o - p_e) / (1 - p_e)`.
The formula is undefined when `p_e = 1`. The project's reporting rule also
omits some values whose denominator is nonzero.

All 60 pair tables were checked with exact rational arithmetic, installed
scikit-learn, and the unchanged `_binary_agreement` implementation on synthetic
cell reconstructions. No private rows were read. The calculation and aggregate
counts are in [the verification record](data_report/kappa_verification_20261115.json).
The formula is also documented in [scikit-learn's official reference](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html).

## Kết quả A05/A06 trước khi thống nhất

Ngày 09/12/2026, nhóm đối chiếu lượt SV1 của Huy với lượt SV2 có nháp AI và
được Minh rà từng mục. [D-119](decisions.md#d-119--dùng-lượt-sv2-có-ai-hỗ-trợ-cho-a05a06)
ghi quyết định về nguồn nhãn trước khi tính. Các số bên dưới đo mức đồng
thuận giữa hai lượt đó. Chúng dùng cho bước thống nhất nhãn trước Test.

| Lượt | Số mục | Agreement | Mục cần thống nhất |
|---|---:|---|---:|
| A05 · Khía cạnh | 302 | Trùng tập cặp 88/302. Trùng cả tập cặp và span 41/302 | 261 |
| A05 · Loại sản phẩm | 30 | κ = 0,7423 | 7 |
| A05 · Khớp sản phẩm | 604 | κ chung = 0,2993. Tự nhiên = 0,4191. Ghép chéo = 0,2151 | 208 |
| A06 · Spam | 382 | κ Live (215 mục) = 0,2197. κ Anchor (167 mục) = 0,3563 | 94 |

Trong 261 mục khía cạnh, 214 mục khác tập cặp và 47 mục có cùng tập cặp
nhưng khác span. Danh sách riêng tư chứa 570 mục khác nhau, mỗi mục có
`task` và `item_id` để đối chiếu với hai bộ nhãn nguồn.

[Bảng κ theo khía cạnh và cặp, số đếm và thông tin tái lập](agreement/a05_a06_pre_adjudication_20261209.json).

## Khóa nhãn A05/A06

Ngày 09/12/2026, Huy xác nhận rằng Huy và Minh đã xem qua và đồng ý dùng
trọn bộ đề xuất GPT-6.2 Sol cho 570 mục khác nhau. Bảng duyệt giữ nguyên
các ô quyết định để trống. Nhóm lưu xác nhận chung theo
[D-120](decisions.md#d-120--chốt-nhãn-a05a06-sau-khi-duyệt-đề-xuất-codex).

Bộ nhãn cuối có 1.318 mục, gồm 748 mục đã trùng và 570 mục theo đề xuất
đã duyệt. Trong 570 mục, đề xuất chọn nhãn SV1 ở 390 mục, nhãn SV2 ở
44 mục và phương án chỉnh ở 136 mục. Cả 47 mục chỉ khác span đều giữ
tập cặp khía cạnh và sắc thái đã trùng. Các số agreement ở phần trước
vẫn đo hai lượt nguồn. Bốn tệp JSONL cuối lưu riêng tư.
[Biên nhận tổng hợp](agreement/a05_a06_adjudication_20261209.json).
