"""Replay the registered E08 and E09 policies from stored E07 and N17 predictions."""

import io
import json
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from statistics import mean
from typing import Any

import numpy as np
from numpy.typing import NDArray

from reviewtrust.aggregation.relevance import Match, aspect_signals, relevance_v1, target_type
from reviewtrust.aggregation.resources import load_matchgate_policy
from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import LABELS, PAIRS
from reviewtrust.data.annotation_io import load_annotation_config
from reviewtrust.data.annotations import MATCH_LABELS, validate_annotation
from reviewtrust.data.eval_sets import load_eval_manifest, load_swap_manifest, sample_product_order
from reviewtrust.data.fingerprints import SAMPLE_HASHES, verify_digest
from reviewtrust.data.manifests import load_manifest
from reviewtrust.data.storage import json_bytes
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.evaluation.endtoend import (
    C4_METRICS,
    RANDOM_SEEDS,
    EvaluationReview,
    MatchItem,
    Policy,
    ProductScore,
    apply_policy,
    claim_metrics,
    clustered_claim_interval,
    insertion_scores,
    matchgate_metrics,
    random_control,
    reference_claims,
    score_product,
    target_type_metrics,
)
from reviewtrust.insight.lexicon import InsightPair
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.text.segment import Segmenter, load_segmenter_config, sha256_file

_N17_RUN = "N17.M4.gcv3_product.seed42.eval"
_OOF = Path("artifacts/n17/predictions") / _N17_RUN
_N17_RECEIPT = Path("reproducibility/metrics/eval_oof.json")
_CALIBRATION_REPORT = Path("reproducibility/metrics/calibration.json")
_A04_RECEIPT = Path("reproducibility/agreement/dev_adjudication_20261114.json")
_A05_RECEIPT = Path("reproducibility/agreement/a05_a06_adjudication_20261209.json")
_SEGMENTER = Path("configs/text/segmenter.yaml")
_I2_FILE = "insight_I2_42_viettrust_eval.jsonl"
_POLICIES: tuple[Policy, ...] = ("P0", "P1", "P*", "P1+R", "P1+R*", "P0-gold", "P1-gold")
_INSERT_POLICIES = ("P0", "P1", "P1+R", "P1+R*")
_TYPE_DIAGNOSTIC = ("điện thoại", "laptop, máy tính để bàn")
_INTERVAL_METRICS = (
    "precision", "recall", "f1", "abstention", "evidence_support", "contamination", "coverage",
)
POLICY_FILES = ("e08_policy_metrics.json", "e09_matchgate_metrics.json", "e09_matchgate_predictions.jsonl")


@dataclass(frozen=True)
class MatchTask:
    """One natural or swapped pairing, in item_id order."""

    row_id: str
    target: int
    swap: bool
    gold: str


def _json(payload: bytes) -> dict[str, Any]:
    obj = json.loads(payload)
    if not isinstance(obj, dict):
        raise TypeError("Expected one JSON object in the policy inputs.")
    return dict(obj)


def _rows(payload: bytes) -> list[dict[str, Any]]:
    return [_json(line) for line in payload.splitlines() if line.strip()]


def _unique_rows(rows: Sequence[dict[str, Any]], field: str, expected: set[Any]) -> dict[Any, dict[str, Any]]:
    indexed = {row[field]: row for row in rows}
    if set(indexed) != expected or len(indexed) != len(rows):
        raise ValueError("Recorded policy inputs do not cover the expected identities exactly once.")
    return indexed


def load_i2_replay(path: Path, texts: Mapping[str, str]) -> dict[str, tuple[InsightPair, ...]]:
    """Validate saved I2 evidence against the registered original review."""
    rows = _unique_rows(_rows(path.read_bytes()), "row_id", set(texts))
    predictions = {}
    for row_id, text in texts.items():
        pairs = tuple(InsightPair(**values) for values in rows[row_id]["predictions"])
        if len({pair.pair for pair in pairs}) != len(pairs) or any(
            pair.pair not in PAIRS or type(pair.raw_start) is not int or type(pair.raw_end) is not int
            or not 0 <= pair.raw_start < pair.raw_end <= len(text)
            or type(pair.score) not in (int, float) or not isfinite(pair.score) or not 0 <= pair.score <= 1
            for pair in pairs
        ):
            raise ValueError("Saved I2 evidence is invalid for the registered review.")
        predictions[row_id] = pairs
    return predictions


def _average_random_scores(draws: Sequence[Sequence[ProductScore]], *, service: bool) -> dict[str, Any]:
    scores = [claim_metrics(draw, service=service) for draw in draws]
    return {
        key: mean(available) if (available := [value for score in scores if (value := score[key]) is not None])
        else None
        for key in scores[0]
    }


def _policy_intervals(
    draws: Sequence[Sequence[ProductScore]], *, service: bool, replicates: int,
) -> dict[str, dict[str, float | int | None]]:
    ordered = [sorted(draw, key=lambda product: product.product_id) for draw in draws]
    count = len(ordered[0])
    metrics = [metric for metric in _INTERVAL_METRICS if not service or metric != "contamination"]
    samples: dict[str, list[float]] = {metric: [] for metric in metrics}
    rng = np.random.default_rng(2026)
    for pick in rng.integers(count, size=(replicates, count)).tolist():
        # A bootstrap draw can repeat a cluster. Give each occurrence a unique
        # identifier for the existing scorer, which rejects duplicate products.
        repeated = [
            [replace(draw[index], product_id=str(position)) for position, index in enumerate(pick)]
            for draw in ordered
        ]
        scores = _average_random_scores(repeated, service=service)
        for metric in metrics:
            if scores[metric] is not None:
                samples[metric].append(scores[metric])
    return {
        metric: {"lower": float(np.quantile(values, 0.025)) if values else None,
                 "upper": float(np.quantile(values, 0.975)) if values else None, "valid_replicates": len(values)}
        for metric, values in samples.items()
    }


def _claim_report(
    products: dict[str, list[EvaluationReview]], *, by_match: bool, service: bool, replicates: int,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    references = {
        product: reference_claims(reviews, product_id=product, by_match=by_match)
        for product, reviews in products.items()
    }
    gold = {product: {row.review_id: row for row in rows} for product, rows in products.items()}
    scores = {
        policy: [score_product(
            apply_policy(reviews, policy), gold[product], references[product], product_id=product, service=service,
        ) for product, reviews in products.items()]
        for policy in _POLICIES
    }
    if not by_match:
        for product, reviews in products.items():
            oracle = score_product(
                apply_policy(reviews, "P*-gold"), gold[product], references[product], product_id=product, service=service,
            )
            if oracle.displayed != oracle.reference:
                raise ValueError("P*-gold does not reproduce the spam-based reference.")
    random = random_control(list(products.items()), list(references.values()), service=service)
    metrics: dict[str, Any] = {name: claim_metrics(rows, service=service) for name, rows in scores.items()}
    metrics["P_rand"] = _average_random_scores(random, service=service)
    intervals: dict[str, Any] = {
        name: _policy_intervals([rows], service=service, replicates=replicates) for name, rows in scores.items()
    }
    intervals["P_rand"] = _policy_intervals(random, service=service, replicates=replicates)
    comparisons: dict[str, Any] = {}
    for metric in (metric for metric in C4_METRICS if not service or metric != "contamination"):
        comparisons.setdefault("P1-P0", {})[metric] = clustered_claim_interval(
            scores["P1"], metric, compare=scores["P0"], service=service, replicates=replicates,
        )
        comparisons.setdefault("P1-P_rand", {})[metric] = clustered_claim_interval(
            scores["P1"], metric, compare_random=random, service=service, replicates=replicates,
        )
        comparisons.setdefault("P*-P1", {})[metric] = clustered_claim_interval(
            scores["P*"], metric, compare=scores["P1"], service=service, replicates=replicates,
        )
    return metrics, intervals, comparisons


def _support_sensitivity(products: Mapping[str, Sequence[EvaluationReview]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for support in (1, 3):
        reports: dict[Policy, Any] = {}
        for policy in ("P0", "P1", "P*"):
            reports[policy] = claim_metrics([
                score_product(
                    apply_policy(reviews, policy, m_min=support),
                    {row.review_id: row for row in reviews},
                    reference_claims(reviews, product_id=product, m_min=support),
                    product_id=product,
                )
                for product, reviews in products.items()
            ])
        result[str(support)] = reports
    return result


def replay_policies(
    reviews: Mapping[str, tuple[int, EvaluationReview]],
    tasks: Sequence[MatchTask],
    gold_types: Mapping[int, str],
    detected_types: Mapping[int, str | None],
    predict_match: Callable[[EvaluationReview, int], Match],
    *,
    replicates: int = 2000,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """Score natural and injected policies with one unchanged source prediction per review."""
    if not reviews or set(gold_types) != set(detected_types) or replicates < 1:
        raise ValueError("Policy replay needs aligned product types, reviews, and bootstrap settings.")
    natural: dict[str, EvaluationReview] = {}
    inserted: dict[str, list[EvaluationReview]] = defaultdict(list)
    detections = []
    recorded = []
    swaps = set()
    exceptions: dict[str, dict[str, dict[str, int]]] = {
        pairing: {kind: {"ram": 0, "bàn phím": 0} for kind in _TYPE_DIAGNOSTIC}
        for pairing in ("natural", "swap")
    }
    for item_id, task in enumerate(tasks, start=1):
        if task.row_id not in reviews or task.gold not in MATCH_LABELS or task.target not in gold_types:
            raise ValueError("Invalid item in the frozen match task set.")
        source, row = reviews[task.row_id]
        if row.review_id != task.row_id or source not in gold_types or task.swap == (source == task.target):
            raise ValueError("The natural or swap pairing does not match its products.")
        match = predict_match(row, task.target)
        is_same = gold_types[source] == gold_types[task.target] if task.swap else None
        route = route_v1(row.probabilities).bucket
        detections.append(MatchItem(task.gold, match, task.swap, is_same, route == "product"))
        recorded.append({
            "item_id": item_id, "match": match.status, "reason": match.reason,
            "target_type": detected_types[task.target], "guard_route": route,
        })
        target_gold = gold_types[task.target]
        evidence = "bàn phím" if match.evidence == "ban phim" else match.evidence
        if (
            task.gold == "MATCH" and match.status == "MISMATCH" and match.reason == "OTHER_PRODUCT_TYPE"
            and target_gold in _TYPE_DIAGNOSTIC and evidence in ("ram", "bàn phím")
        ):
            exceptions["swap" if task.swap else "natural"][target_gold][evidence] += 1
        paired = replace(row, match_gold=task.gold, match=match)
        if task.swap:
            if row.review_id in swaps:
                raise ValueError("The frozen task set contains a duplicate swap.")
            swaps.add(row.review_id)
            if task.gold == "MISMATCH":
                inserted[str(task.target)].append(replace(paired, review_id=f"swap:{item_id}", injected=True))
        else:
            if row.review_id in natural:
                raise ValueError("The frozen task set contains a duplicate natural item.")
            natural[row.review_id] = paired
    if natural.keys() != reviews.keys() or swaps != reviews.keys():
        raise ValueError("The frozen match set does not cover all natural and swap items.")

    products: dict[str, list[EvaluationReview]] = defaultdict(list)
    for row_id, (product, _) in reviews.items():
        products[str(product)].append(natural[row_id])
    references: dict[str, dict[str, Any]] = {}
    intervals: dict[str, dict[str, Any]] = {}
    comparisons: dict[str, dict[str, Any]] = {}
    for basis, by_match in (("spam", False), ("match", True)):
        references[basis], intervals[basis], comparisons[basis] = {}, {}, {}
        for section, service in (("product", False), ("service", True)):
            metrics, absolute, differences = _claim_report(
                products, by_match=by_match, service=service, replicates=replicates,
            )
            references[basis][section] = metrics
            intervals[basis][section] = absolute
            comparisons[basis][section] = differences
    stress: dict[str, list[ProductScore]] = {policy: [] for policy in _INSERT_POLICIES}
    for product_id, rows in products.items():
        scores = insertion_scores(rows, inserted[product_id], product_id=product_id)
        for policy, values in stress.items():
            values.append(scores[policy])
    type_indices = sorted(gold_types)
    return (
        {"references": references, "policy_intervals": intervals, "paired_intervals": comparisons,
         "support_sensitivity_spam_reference": _support_sensitivity(products),
         "preregistered_C4": {"comparisons": ["P1-P0", "P1-P_rand"], "primary": ["contamination", "precision"],
                              "secondary": ["recall", "f1"]},
         "random_seeds": RANDOM_SEEDS,
         "bootstrap": {"replicates": replicates, "seed": 2026}, "natural_products": len(products),
         "guard_source": _N17_RUN, "reviewinsight_source": _I2_FILE},
        {"detection": matchgate_metrics(detections), "target_types": target_type_metrics(
            [gold_types[i] for i in type_indices], [detected_types[i] for i in type_indices],
        ), "target_types_test": target_type_metrics(
            [gold_types[i] for i in type_indices if i >= 10], [detected_types[i] for i in type_indices if i >= 10],
        ), "insertion": {name: claim_metrics(rows) for name, rows in stress.items()},
         "insertion_intervals_P1+R-P1": {metric: clustered_claim_interval(
             stress["P1+R"], metric, compare=stress["P1"], replicates=replicates,
         ) for metric in ("wrong_product_evidence_share", "precision")},
         "injected_items": sum(map(len, inserted.values())), "d114_gold_match_rejections": exceptions,
         "swap_interpretation": "Controlled stress test", "guard_source": _N17_RUN},
        recorded,
    )


def _calibration(root: Path) -> tuple[float, str]:
    report = _json((root / _CALIBRATION_REPORT).read_bytes())
    model = report["models"]["M4"]
    calibration = model["calibration"]
    if (
        report["split"] != "vispam:dev" or not report["dev_single_pass"] or report["test_used"]
        or model["model_id"] != "M4" or model["seed"] != 42 or model["precision"] != "fp32"
        or type(calibration["T"]) not in (float, int) or not 0.05 <= calibration["T"] <= 20
        or (not calibration["applied"] and calibration["T"] != 1)
    ):
        raise ValueError("E02 does not identify the frozen seed-42 M4 temperature.")
    return float(calibration["T"]), str(report["private_outputs"]["summary_sha256"])


def _n17_hashes(root: Path) -> dict[str, str]:
    evidence = _json((root / _N17_RECEIPT).read_bytes())
    hashes = evidence["prediction_hashes"][_N17_RUN]
    if (
        evidence["manifest"] != "gcv3_product" or evidence["seed"] != 42 or evidence["temperature_applied"]
        or not evidence["product_groups_single_fold"] or set(hashes) != {"folds.npy", "row_ids.npy", "logits.npy"}
    ):
        raise ValueError("Expected the registered unscaled N17 M4 OOF predictions.")
    return dict(hashes)


def _adjudicated_path(root: Path, receipt: Path, task: str, filename: str) -> tuple[Path, str]:
    entry = _json((root / receipt).read_bytes())["outputs"][task]
    path = Path("data/annotations") / filename
    if Path(entry["output"]) != path:
        raise ValueError("Unexpected adjudicated input filename.")
    return path, str(entry["output_sha256"])


def policy_artifact_issues(root: Path) -> list[str]:
    """Check replay prerequisites using only public metadata and private byte hashes."""
    try:
        _, cal_sha = _calibration(root)
        hashes = {Path("artifacts/e02/summary.json"): cal_sha}
        hashes.update({_OOF / name: sha for name, sha in _n17_hashes(root).items()})
        hashes.update({
            Path("data/manifests") / f"viettrust_{name}.json": SAMPLE_HASHES[name] for name in ("eval", "swap")
        })
        path, digest = _adjudicated_path(root, _A04_RECEIPT, "type", "products_dev.adjudicated.jsonl")
        hashes[path] = digest
        cfg = load_segmenter_config(root / _SEGMENTER)
        hashes.update({Path(cfg["resource_dir"]) / name: sha for name, sha in cfg["files"].items()})
        hashes[Path(cfg["tone"]["path"])] = cfg["tone"]["sha256"]
    except (OSError, KeyError, ValueError, TypeError):
        return ["E08/E09 metadata is missing or invalid."]
    issues = []
    for path, digest in sorted(hashes.items()):
        try:
            if sha256_file(root / path) != digest:
                issues.append(f"E08/E09 checksum mismatch: {path.as_posix()}")
        except OSError:
            issues.append(f"E08/E09 missing input: {path.as_posix()}")
    if not (root / "data/manifests/gcv3_product.json").is_file():
        issues.append("E08/E09 missing input: data/manifests/gcv3_product.json")
    return issues


def _adjudicated_rows(root: Path, receipt: Path, task: str, filename: str) -> list[dict[str, Any]]:
    path, digest = _adjudicated_path(root, receipt, task, filename)
    content = (root / path).read_bytes()
    verify_digest(content, digest)
    rows = _rows(content)
    if any(row["annotator"] != "adjudicated" for row in rows):
        raise ValueError("Policy replay requires adjudicated labels.")
    return rows


def _calibrated_oof(
    root: Path, eval_ids: list[str], temperature: float,
) -> dict[str, tuple[float, ...]]:
    arrays: dict[str, NDArray[Any]] = {}
    for name, digest in _n17_hashes(root).items():
        payload = (root / _OOF / name).read_bytes()
        verify_digest(payload, digest)
        arrays[name] = np.load(io.BytesIO(payload), allow_pickle=False)
    ids, logits, folds = (arrays[name] for name in ("row_ids.npy", "logits.npy", "folds.npy"))
    manifest = load_manifest("gcv3_product", directory=root / "data/manifests")
    if (
        ids.ndim != 1 or ids.dtype.kind != "U" or ids.tolist() != eval_ids
        or folds.shape != ids.shape or folds.dtype.kind not in "iu"
        or not all(manifest.get(row) == fold for row, fold in zip(eval_ids, folds, strict=True))
        or logits.shape != (len(eval_ids), 4) or logits.dtype != np.float32 or not np.isfinite(logits).all()
    ):
        raise ValueError("The N17 OOF arrays do not match the registered Eval membership or folds.")
    scaled = logits.astype(np.float64) / temperature
    exp = np.exp(scaled - scaled.max(axis=1, keepdims=True))
    return dict(zip(eval_ids, map(tuple, (exp / exp.sum(axis=1, keepdims=True)).tolist()), strict=True))


def _gold_pairs(row: dict[str, Any], text: str) -> tuple[InsightPair, ...]:
    validate_annotation(row, text, "aspect")
    return tuple(InsightPair(item["pair"], 1.0, *min(item["spans"])) for item in row["pairs"])


def run_policies(root: Path, predictions: Path) -> dict[str, bytes]:
    """Score after the coordinated gate and both verified prediction phases complete."""
    issues = policy_artifact_issues(root)
    if issues:
        raise ValueError("E08/E09 replay prerequisites are incomplete.")
    data = root / "data"
    evaluation = load_eval_manifest(data)
    test_ids = [entry["row_id"] for entry in evaluation if entry["subset"] == "test"]
    products = {key: index for index, key in enumerate(sample_product_order(data))}
    train = load_benchmark(data / "raw/vispamdetection", splits=("train",), with_labels=True)
    train_by_id = train.set_index("row_id", drop=False)
    source = train_by_id.loc[test_ids]
    texts = dict(zip(test_ids, source["review_text"].to_list(), strict=True))
    i2 = load_i2_replay(predictions / _I2_FILE, texts)
    temperature, _ = _calibration(root)
    guard = _calibrated_oof(root, [entry["row_id"] for entry in evaluation], temperature)
    aspects = _unique_rows(_adjudicated_rows(root, _A05_RECEIPT, "aspect", "test.adjudicated.jsonl"),
                           "row_id", set(test_ids))
    current_types = _unique_rows(_adjudicated_rows(root, _A05_RECEIPT, "type", "products_test.adjudicated.jsonl"),
                                 "product_index", set(range(10, 40)))
    earlier_types = _unique_rows(_adjudicated_rows(root, _A04_RECEIPT, "type", "products_dev.adjudicated.jsonl"),
                                 "product_index", set(range(10)))
    all_types = current_types | earlier_types
    for item in all_types.values():
        validate_annotation(item, "", "type")
    gold_types = {index: row["type"] for index, row in all_types.items()}
    reviews: dict[str, tuple[int, EvaluationReview]] = {
        row.row_id: (
            products[row.product_key], EvaluationReview(
                row.row_id, row.review_text, guard[row.row_id], i2[row.row_id], LABELS[row.label],
                _gold_pairs(aspects[row.row_id], row.review_text), "",
            ),
        )
        for row in source.itertuples()
    }
    candidates = [(row, reviews[row][0], False) for row in test_ids]
    candidates.extend(
        (entry["row_id"], products[entry["target_product_key"]], True)
        for entry in load_swap_manifest(data) if entry["subset"] == "test"
    )
    config = load_annotation_config(root / "configs/annotation.yaml")
    permutation = np.random.default_rng(config["match"]["shuffle_seed"]).permutation(len(candidates))
    gold_match = _unique_rows(_adjudicated_rows(root, _A05_RECEIPT, "match", "match_test.adjudicated.jsonl"),
                              "item_id", set(range(1, len(candidates) + 1)))
    tasks = []
    for item_id, index in enumerate(permutation, start=1):
        row_id, target, swap = candidates[int(index)]
        annotation = gold_match[item_id]
        validate_annotation(annotation, texts[row_id], "match")
        if annotation["row_id"] != row_id or annotation["pairing"] != ("swap" if swap else "own"):
            raise ValueError("Adjudicated labels do not match frozen matching task order.")
        tasks.append(MatchTask(row_id, target, swap, annotation["match"]))

    kinds, mode = load_matchgate_policy(root / "configs/relevance")
    selected = train.loc[train["product_key"].isin(products)].drop_duplicates("product_key")
    detected_types = {
        products[row.product_key]: target_type(row.product_name, row.product_description, kinds)
        for row in selected.itertuples()
    }
    lexicon = load_reviewed_lexicon(root / "configs/insight/lexicon_v1.yaml")
    if lexicon is None:
        raise ValueError("A reviewed I0 lexicon is required by the frozen MatchGate.")
    segmenter = Segmenter(root / _SEGMENTER)

    def segment(text: str) -> str:
        return segmenter.segment(segmenter.normalize_tone(text))

    signals = {
        row_id: aspect_signals(review.text, review.predictions, lexicon, segment)
        for row_id, (_, review) in reviews.items()
    }

    def predict_match(review: EvaluationReview, target: int) -> Match:
        return relevance_v1(detected_types[target], review.text, signals[review.review_id], kinds)

    natural, gate, recorded = replay_policies(reviews, tasks, gold_types, detected_types, predict_match)
    gate["frozen_runtime_mode"] = mode
    gate["active_filter_counterfactual"] = mode == "display_only"
    return {
        "e08_policy_metrics.json": json_bytes(natural),
        "e09_matchgate_metrics.json": json_bytes(gate),
        "e09_matchgate_predictions.jsonl": b"".join(
            (json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8") for row in recorded
        ),
    }
