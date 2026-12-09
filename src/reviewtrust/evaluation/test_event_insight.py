"""Score and replay the frozen E07 ReviewInsight registry."""

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from functools import cache, partial
from pathlib import Path
from typing import Any, cast

import numpy as np
import torch
from numpy.typing import NDArray

from reviewtrust.constants import PAIRS
from reviewtrust.data.annotations import validate_annotation
from reviewtrust.data.eval_sets import load_eval_manifest
from reviewtrust.data.visd4sa import AspectComment, Span, load_visd4sa
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.evaluation.metrics import evidence_hit
from reviewtrust.insight.evaluation import insight_report
from reviewtrust.insight.evidence import scored_evidence
from reviewtrust.insight.i1 import fit_i1, make_i1, pair_matrix, threshold_pairs
from reviewtrust.insight.i2 import i2_logits, i2_probabilities
from reviewtrust.insight.i2_artifact import i2_run_id, load_i2_checkpoint
from reviewtrust.insight.lexicon import InsightPair, Lexicon, apply_i0, apply_ib
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.models.backbones import BackboneSpec, TokenizerAdapter, load_backbone_specs, load_tokenizer
from reviewtrust.models.neural import InsightModel
from reviewtrust.text.clauses import clauses_v1
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, Segmenter, load_segmenter_config, sha256_file
from reviewtrust.training.neural import NeuralExample

DATASETS = ("uit", "viettrust_eval")
SEEDS = (42, 13, 2026)
INSIGHT_CLASSICAL_FILES = frozenset(f"insight_{model}_{dataset}.jsonl" for model in ("IB", "I0", "I1")
                                    for dataset in DATASETS)
INSIGHT_NEURAL_FILES = frozenset(f"insight_I2_{seed}_{dataset}.jsonl" for seed in SEEDS for dataset in DATASETS)

_BASELINE_RECORD = "reproducibility/metrics/insight_dev.json"
_I2_RECORD = "reproducibility/metrics/insight_i2_uit_dev_20261208.json"
_HELDOUT_RECORD = "reproducibility/metrics/heldout_presegment.json"
_SEGMENTER_CONFIG = "configs/text/segmenter.yaml"
_LEXICON = "configs/insight/lexicon_v1.yaml"
_I2_DIRECTORIES = ("artifacts/i2_screen_v1", "artifacts/i2-worktree/artifacts/i2_screen_v1")


@dataclass(frozen=True)
class InsightReview:
    """One review, its private gold evidence and the registered bootstrap unit."""

    row_id: str
    comment: AspectComment = field(repr=False)
    cluster: int
    gold_no_spam: bool | None


def _json(path: Path) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(path.read_bytes()))


def _require_gates(has_gate: Callable[[str], bool]) -> None:
    if any(has_gate(tag) is not True for tag in ("insight-freeze", "design-freeze")):
        raise ValueError("ReviewInsight Test requires both verified freeze gates.")


def _i2_checkpoints(root: Path) -> tuple[BackboneSpec, dict[int, tuple[Path, str]]]:
    summary = _json(root / _I2_RECORD)
    selected = summary["selected"]
    backbone, rate, threshold = selected["backbone"], selected["rate"], selected["threshold"]
    if (backbone, rate, threshold) != ("phobert", 5e-5, 0.5):
        raise ValueError("The recorded N13 selection differs from the frozen registry.")
    spec = load_backbone_specs(root / "configs/backbones.yaml")[backbone]
    checkpoints = {}
    for seed in SEEDS:
        run = i2_run_id(backbone, rate, seed)
        records = [record for record in summary["runs"] if record["run_id"] == run]
        if len(records) != 1 or records[0]["backbone_revision"] != spec.revision:
            raise ValueError("The I2 seed or revision differs from the frozen registry.")
        choices = [root / directory / "jobs" / run / "checkpoints/best.safetensors"
                   for directory in _I2_DIRECTORIES]
        path = next((option for option in choices if option.is_file()), choices[0])
        checkpoints[seed] = (path, records[0]["weights_sha256"])
    return spec, checkpoints


def _file_issue(path: Path, digest: str, label: str) -> str | None:
    if not path.is_file():
        return f"Thiếu tệp {label}."
    if sha256_file(path) != digest:
        return f"SHA-256 của {label} không khớp."
    return None


def insight_artifact_issues(root: Path) -> list[str]:
    """Check B08, N13 and segmentation inputs by fingerprint without reading rows."""
    try:
        baseline = _json(root / _BASELINE_RECORD)
        heldout = _json(root / _HELDOUT_RECORD)
        segmenter = load_segmenter_config(root / _SEGMENTER_CONFIG)
        _, checkpoints = _i2_checkpoints(root)
        if (baseline["selection"]["C"], baseline["selection"]["threshold"]) != (2, 0.3):
            raise ValueError("Unexpected I1 selection.")
        expected = [
            (root / _LEXICON, baseline["lexicon_sha256"], "I0 lexicon"),
            (root / "data/interim/segmented_v2.parquet", baseline["cache_sha256"], "D05 cache"),
            (root / "data/interim/segmented_heldout_v2.parquet", heldout["cache_sha256"], "E02 cache"),
            *((path, digest, f"I2 seed {seed} best.safetensors") for seed, (path, digest) in checkpoints.items()),
            *((root / segmenter["resource_dir"] / name, digest, f"RDRSegmenter {name}")
              for name, digest in segmenter["files"].items()),
        ]
        return [issue for path, digest, label in expected if (issue := _file_issue(path, digest, label))]
    except (OSError, ValueError, KeyError, TypeError):
        return ["E07 cần hồ sơ B08, N13 và cấu hình tách từ hợp lệ."]


def _eval_reviews(root: Path) -> tuple[InsightReview, ...]:
    data = root / "data"
    ids = [entry["row_id"] for entry in load_eval_manifest(data) if entry["subset"] == "test"]
    annotation = data / "annotations/test.adjudicated.jsonl"
    labels: dict[str, Any] = {}
    for line in annotation.read_bytes().splitlines():
        record = json.loads(line)
        row_id = record["row_id"]
        if record.get("annotator") != "adjudicated" or row_id in labels:
            raise ValueError("E07 requires one final aspect record per VietTrust-Eval row.")
        labels[row_id] = record
    if len(ids) != 302 or set(labels) != set(ids):
        raise ValueError("VietTrust-Eval aspect labels do not match the frozen test manifest.")
    train = load_benchmark(data / "raw/vispamdetection", ("train",)).set_index("row_id")
    reviews = []
    products: dict[str, int] = {}
    for row_id in ids:
        source, label = train.loc[row_id], labels[row_id]
        raw = source["review_text"]
        validate_annotation(label, raw, "aspect")
        spans = [Span(start, end, row["pair"], True) for row in label["pairs"] for start, end in row["spans"]]
        products.setdefault(source["product_key"], len(products))
        reviews.append(InsightReview(
            row_id,
            AspectComment(raw, frozenset(span.tag for span in spans), spans, 0),
            products[source["product_key"]],
            bool(source["label"] == 0),
        ))
    if len(products) != 30 or sum(row.gold_no_spam is True for row in reviews) != 214:
        raise ValueError("Unexpected VietTrust-Eval product count or primary NO-SPAM subset.")
    return tuple(reviews)


def _reviews(root: Path, has_gate: Callable[[str], bool]) -> dict[str, tuple[InsightReview, ...]]:
    uit = load_visd4sa(root / "data/raw/UIT-ViSD4SA", "test", has_gate=has_gate)
    if len(uit) != 2225:
        raise ValueError("Unexpected registered UIT Test review count.")
    return {
        "uit": tuple(InsightReview(f"uit:test:{i}", comment, i, None) for i, comment in enumerate(uit)),
        "viettrust_eval": _eval_reviews(root),
    }


def _row(review: InsightReview, pairs: Sequence[InsightPair], probabilities: Sequence[float] | None) -> dict[str, Any]:
    return {
        "row_id": review.row_id,
        "product_cluster": review.cluster,
        "gold_no_spam": review.gold_no_spam,
        "gold_pairs": sorted(review.comment.pairs),
        "gold_spans": [[span.start, span.end, span.tag] for span in review.comment.spans if span.valid],
        "invalid_gold_spans": review.comment.invalid_spans,
        "text_length": len(review.comment.text),
        "clause_count": len(clauses_v1(review.comment.text)),
        "predictions": [asdict(pair) for pair in pairs],
        "probabilities": probabilities,
    }


def rule_insight_records(
    reviews: Sequence[InsightReview], lexicon: Lexicon, *, segment_clause: Callable[[str], str],
) -> dict[str, list[dict[str, Any]]]:
    """Record the frozen majority-pair and lexicon predictions."""
    return {
        "IB": [_row(review, apply_ib(review.comment.text), None) for review in reviews],
        "I0": [_row(review, apply_i0(lexicon, review.comment.text, segment_clause=segment_clause), None)
               for review in reviews],
    }


def learned_insight_records(
    reviews: Sequence[InsightReview], probabilities: NDArray[np.float64], threshold: float,
    score_clauses: Callable[[list[str]], NDArray[np.floating[Any]]],
) -> list[dict[str, Any]]:
    """Batch unique clauses and apply the frozen evidence selector to original offsets."""
    values = np.asarray(probabilities, dtype=np.float64)
    if len(values) != len(reviews):
        raise ValueError("ReviewInsight probabilities have an invalid row count.")
    choices = threshold_pairs(values, threshold)
    contents: dict[str, int] = {}
    for review, selected in zip(reviews, choices, strict=True):
        if selected and len(parts := clauses_v1(review.comment.text)) > 1:
            for part in parts:
                contents.setdefault(part.text, len(contents))
    scores = score_clauses(list(contents)) if contents else np.empty((0, len(PAIRS)))
    if scores.shape != (len(contents), len(PAIRS)) or not np.isfinite(scores).all():
        raise ValueError("Invalid raw clause scores.")
    return [
        _row(review, scored_evidence(
            review.comment.text, value, threshold, lambda parts: scores[[contents[text] for text in parts]],
        ), value.tolist())
        for review, value in zip(reviews, values, strict=True)
    ]


def encode_insight_records(rows: Sequence[dict[str, Any]]) -> bytes:
    """Encode only private identities, scores, labels and offsets."""
    return "".join(json.dumps(row, sort_keys=True, allow_nan=False) + "\n" for row in rows).encode("utf-8")


def _features(prepared: Sequence[str], normalized: Sequence[str]) -> NDArray[np.object_]:
    return np.asarray(list(zip(prepared, normalized, strict=True)), dtype=object)


def run_insight_classical(root: Path, *, has_gate: Callable[[str], bool]) -> dict[str, bytes]:
    """Reconstruct frozen I1 from UIT Train, then evaluate IB, I0 and I1 once."""
    _require_gates(has_gate)
    config = root / _SEGMENTER_CONFIG
    baseline = _json(root / _BASELINE_RECORD)
    selected = baseline["selection"]
    if (selected["C"], selected["threshold"]) != (2, 0.3):
        raise ValueError("The I1 selection differs from the frozen B08 record.")
    d05 = CachedSegmenter(root / "data/interim/segmented_v2.parquet", expected_sha256=baseline["cache_sha256"],
                          config_path=config)
    lexicon_path = root / _LEXICON
    lexicon = load_reviewed_lexicon(lexicon_path)
    if lexicon is None or sha256_file(lexicon_path) != baseline["lexicon_sha256"]:
        raise ValueError("The I0 lexicon differs from the frozen B07 record.")
    train = load_visd4sa(root / "data/raw/UIT-ViSD4SA", "train")
    if len(train) != 7785:
        raise ValueError("Unexpected UIT Train review count for the frozen I1 reconstruction.")
    i1 = make_i1(selected["C"])
    fitted_features = _features(
        [d05.segment(f"uit:train:{i}") for i in range(len(train))],
        [project_light_v2(row.text) for row in train],
    )
    fit_i1(i1, fitted_features, pair_matrix([row.pairs for row in train]))
    heldout = CachedSegmenter(root / "data/interim/segmented_heldout_v2.parquet",
                              expected_sha256=_json(root / _HELDOUT_RECORD)["cache_sha256"], config_path=config)
    segmenter = Segmenter(config)

    @cache
    def segment_clause(clause: str) -> str:
        return segmenter.segment(segmenter.normalize_tone(clause))

    result = {}
    for dataset, reviews in _reviews(root, has_gate).items():
        source = heldout if dataset == "uit" else d05
        features = _features([source.segment(row.row_id) for row in reviews],
                             [project_light_v2(row.comment.text) for row in reviews])
        records = rule_insight_records(reviews, lexicon, segment_clause=segment_clause)
        records["I1"] = learned_insight_records(
            reviews, i1.predict_proba(features), selected["threshold"],
            lambda clauses: i1.decision_function(_features([segment_clause(text) for text in clauses], clauses)),
        )
        result.update({f"insight_{model}_{dataset}.jsonl": encode_insight_records(rows)
                       for model, rows in records.items()})
    return result


def run_insight_neural(root: Path, *, device: str, has_gate: Callable[[str], bool]) -> dict[str, bytes]:
    """Run each of the three validated N13 I2 seeds on UIT and VietTrust-Eval once."""
    _require_gates(has_gate)
    spec, checkpoints = _i2_checkpoints(root)
    for seed, (path, digest) in checkpoints.items():
        if (issue := _file_issue(path, digest, f"I2 seed {seed} best.safetensors")):
            raise ValueError(issue)
    target = torch.device(device)
    if target.type not in ("cpu", "cuda") or (target.type == "cuda" and not torch.cuda.is_available()):
        raise ValueError("I2 requires a usable CPU or CUDA device.")
    tokenizer = TokenizerAdapter(load_tokenizer(spec, local_files_only=True), spec.name)
    config = root / _SEGMENTER_CONFIG
    heldout = CachedSegmenter(root / "data/interim/segmented_heldout_v2.parquet",
                              expected_sha256=_json(root / _HELDOUT_RECORD)["cache_sha256"], config_path=config)
    d05 = CachedSegmenter(root / "data/interim/segmented_v2.parquet", config_path=config)
    segmenter = Segmenter(config)

    @cache
    def example(prepared: str) -> NeuralExample:
        item = tokenizer.encode_prepared(prepared)
        return NeuralExample("e07", item.input_ids, item.special_tokens_mask, None)

    @cache
    def clause_example(text: str) -> NeuralExample:
        return example(segmenter.segment(segmenter.normalize_tone(text)))

    datasets = _reviews(root, has_gate)
    sources = {"uit": heldout, "viettrust_eval": d05}
    model_inputs = {
        dataset: [example(sources[dataset].segment(row.row_id)) for row in reviews]
        for dataset, reviews in datasets.items()
    }

    def logits(model: InsightModel, clauses: list[str]) -> NDArray[np.float32]:
        return i2_logits(model, [clause_example(clause) for clause in clauses],
                         pad_id=tokenizer.pad_token_id, device=target)

    matmul_tf32 = torch.backends.cuda.matmul.allow_tf32
    cudnn_tf32 = torch.backends.cudnn.allow_tf32
    if target.type == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
    result = {}
    try:
        for seed, (path, _) in checkpoints.items():
            model = load_i2_checkpoint(spec, path, target)
            for dataset, reviews in datasets.items():
                values = i2_probabilities(model, model_inputs[dataset], pad_id=tokenizer.pad_token_id, device=target)
                rows = learned_insight_records(reviews, values, 0.5, partial(logits, model))
                result[f"insight_I2_{seed}_{dataset}.jsonl"] = encode_insight_records(rows)
            del model
    finally:
        if target.type == "cuda":
            torch.backends.cuda.matmul.allow_tf32 = matmul_tf32
            torch.backends.cudnn.allow_tf32 = cudnn_tf32
    return result


def _evidence(rows: Sequence[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {key: {"hits": 0, "support": 0, "excluded": 0}
                                        for key in ("0", "1", "2-3", "4+")}
    for row in rows:
        count = row["clause_count"]
        group = str(count) if count <= 1 else "2-3" if count <= 3 else "4+"
        summary = result[group]
        for pair in row["predictions"]:
            if pair["pair"] not in row["gold_pairs"]:
                continue
            hit = evidence_hit(
                (pair["raw_start"], pair["raw_end"]), row["gold_spans"], pair["pair"], row["text_length"],
            ) if row["text_length"] else None
            summary["support"] += hit is not None
            summary["hits"] += hit is True
            summary["excluded"] += hit is None
    for summary in result.values():
        summary["hit_rate"] = summary["hits"] / summary["support"] if summary["support"] else None
    return result


def _divide(numerator: NDArray[Any], denominator: NDArray[Any]) -> NDArray[np.float64]:
    output = np.zeros_like(denominator, dtype=np.float64)
    np.divide(numerator, denominator, out=output, where=denominator != 0)
    return output


def _intervals(rows: Sequence[dict[str, Any]], gold: list[frozenset[str]], predicted: list[frozenset[str]],
               *, unit: str) -> dict[str, Any]:
    y, p = pair_matrix(gold), pair_matrix(predicted)
    ya, pa = y.reshape(-1, 10, 3).any(2), p.reshape(-1, 10, 3).any(2)
    groups = np.unique([row["product_cluster"] if unit == "product" else i for i, row in enumerate(rows)],
                       return_inverse=True)[1]
    group_count = int(groups.max()) + 1
    terms = np.concatenate([2 * (y & p), y + p, 2 * (ya & pa), ya.astype(int) + pa], axis=1)
    sums = np.zeros((group_count, terms.shape[1]), dtype=np.int64)
    np.add.at(sums, groups, terms)
    rng = np.random.default_rng(2026)
    draws = rng.integers(group_count, size=(2000, group_count))
    totals = np.vstack([sums[draw].sum(axis=0) for draw in draws])
    tp, denom, aspect_tp, aspect_denom = np.split(totals, [30, 60, 70], axis=1)
    keep = [not pair.startswith("GENERAL#") for pair in PAIRS]
    metrics = {
        "pair_micro_f1": _divide(tp.sum(axis=1), denom.sum(axis=1)),
        "pair_macro_f1": _divide(tp, denom).mean(axis=1),
        "pair_micro_f1_without_general": _divide(tp[:, keep].sum(axis=1), denom[:, keep].sum(axis=1)),
        "aspect_micro_f1": _divide(aspect_tp.sum(axis=1), aspect_denom.sum(axis=1)),
        "aspect_macro_f1": _divide(aspect_tp, aspect_denom).mean(axis=1),
    }
    return {"n": 2000, "seed": 2026, "resampling_unit": unit,
            **{key: np.quantile(value, [0.025, 0.975]).tolist() for key, value in metrics.items()}}


def insight_saved_metrics(records: Sequence[dict[str, Any]], *, dataset: str) -> dict[str, Any]:
    """Calculate E07 metrics from recorded rows, without reading reviews or rerunning models."""
    if dataset not in DATASETS or not records or len({row["row_id"] for row in records}) != len(records):
        raise ValueError("Expected unique nonempty ReviewInsight rows and a registered dataset.")

    def report(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
        gold = [frozenset(row["gold_pairs"]) for row in rows]
        predicted = [frozenset(pair["pair"] for pair in row["predictions"]) for row in rows]
        return {
            **insight_report(gold, predicted),
            "invalid_gold_spans": sum(row["invalid_gold_spans"] for row in rows),
            "evidence_hit": _evidence(rows),
            "bootstrap_intervals": _intervals(
                rows, gold, predicted, unit="product" if dataset == "viettrust_eval" else "review",
            ),
        }

    reports = {"all": report(records)}
    if dataset == "viettrust_eval":
        reports["gold_no_spam"] = report([row for row in records if row["gold_no_spam"] is True])
    return reports
