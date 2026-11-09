"""Aggregate agreement for private annotation rounds."""

import hashlib
import json
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any, NoReturn

import numpy as np

from reviewtrust.constants import ASPECTS, PAIRS
from reviewtrust.data.annotation_io import AnnotationItem, build_items, load_annotation_config
from reviewtrust.data.annotations import GUIDELINE_VERSION, validate_annotation
from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.data.fingerprints import UIT_FILES
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.evaluation.metrics import pair_micro_f1


def _code_state() -> dict[str, Any]:
    repository = Path(__file__).resolve().parents[3]
    try:
        commit = subprocess.run(
            ["git", "-C", str(repository), "rev-parse", "HEAD"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        status = subprocess.run(
            ["git", "-C", str(repository), "status", "--porcelain", "--untracked-files=normal"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError:
        return {"git_commit": None, "git_dirty": None}
    revision = commit.stdout.strip()
    valid = (
        commit.returncode == 0
        and len(revision) in (40, 64)
        and all(char in "0123456789abcdef" for char in revision)
    )
    return {
        "git_commit": revision if valid else None,
        "git_dirty": bool(status.stdout) if valid and status.returncode == 0 else None,
    }


def _binary_agreement(left: Sequence[bool], right: Sequence[bool]) -> dict[str, Any]:
    size = len(left)
    first, second = sum(left), sum(right)
    both = sum(a and b for a, b in zip(left, right, strict=True))
    neither = sum(not a and not b for a, b in zip(left, right, strict=True))
    expected = first * second + (size - first) * (size - second)
    # Each annotator must supply both classes. Sparse supports remain explicit.
    available = 0 < first < size and 0 < second < size
    return {
        "kappa": (size * (both + neither) - expected) / (size * size - expected) if available else None,
        "reason": None if available else "insufficient_class_variation",
        "support": size,
        "sv1_positive": first,
        "sv2_positive": second,
        "both_positive": both,
        "both_negative": neither,
    }


def _polarity_match(left: Sequence[frozenset[str]], right: Sequence[frozenset[str]]) -> dict[str, Any]:
    per_aspect: dict[str, dict[str, Any]] = {}
    for aspect in ASPECTS:
        prefix = aspect + "#"
        selected = [
            (
                frozenset(tag for tag in a if tag.startswith(prefix)),
                frozenset(tag for tag in b if tag.startswith(prefix)),
            )
            for a, b in zip(left, right, strict=True)
        ]
        both = [(a, b) for a, b in selected if a and b]
        matches = sum(a == b for a, b in both)
        per_aspect[aspect] = {
            "matches": matches,
            "support": len(both),
            "rate": matches / len(both) if both else None,
        }
    support = sum(item["support"] for item in per_aspect.values())
    matches = sum(item["matches"] for item in per_aspect.values())
    return {
        "matches": matches,
        "support": support,
        "rate": matches / support if support else None,
        "per_aspect": per_aspect,
    }


def agreement_statistics(
    sv1: Sequence[set[str] | frozenset[str]], sv2: Sequence[set[str] | frozenset[str]]
) -> dict[str, Any]:
    """Compare pair sets on aligned comments without retaining row identities."""
    if not sv1 or len(sv1) != len(sv2):
        raise SchemaError("Agreement needs two nonempty aligned comment sequences.")
    if any(not isinstance(row, (set, frozenset)) or not row <= set(PAIRS) for row in (*sv1, *sv2)):
        raise SchemaError("Agreement contains an invalid pair set.")
    left, right = [frozenset(row) for row in sv1], [frozenset(row) for row in sv2]
    return {
        "aspect_presence": {
            aspect: _binary_agreement(
                [any(tag.startswith(aspect + "#") for tag in row) for row in left],
                [any(tag.startswith(aspect + "#") for tag in row) for row in right],
            )
            for aspect in ASPECTS
        },
        "pair_presence": {
            tag: _binary_agreement([tag in row for row in left], [tag in row for row in right])
            for tag in PAIRS
        },
        "polarity_set_exact_match": _polarity_match(left, right),
    }


def calibration_agreement(
    data_dir: Path,
    *,
    config_path: Path | None = None,
    sv1_path: Path | None = None,
    sv2_path: Path | None = None,
) -> dict[str, Any]:
    """Validate and score the registered Train sample, or return a pending status.

    A missing file stops before either annotator's labels or corpus labels open.
    Raw spans use stored Unicode code-point offsets. Official labels stay intact.
    """
    paths = {
        "SV1": sv1_path or data_dir / "annotations/calib.SV1.jsonl",
        "SV2": sv2_path or data_dir / "annotations/calib.SV2.jsonl",
    }
    missing = [name for name, path in paths.items() if not path.exists()]
    if missing:
        return {"status": "pending", "subset": "calib", "missing_annotators": missing}
    if paths["SV1"].resolve() == paths["SV2"].resolve():
        raise SchemaError("Independent annotators need distinct annotation files.")
    config_path = config_path or Path(__file__).resolve().parents[3] / "configs/annotation.yaml"
    config = load_annotation_config(config_path)
    # build_items verifies all DATA_SPEC fingerprints before opening the source.
    items = build_items("aspect", "calib", data_dir, config)
    comments = load_visd4sa(data_dir / "raw/UIT-ViSD4SA", "train")
    indices = np.random.default_rng(config["calibration"]["seed"]).choice(
        np.arange(len(comments)), size=50, replace=False
    )
    expected_ids = [f"uit_train:{index}" for index in indices]
    if [item.identity.get("row_id") for item in items] != expected_ids or any(
        item.text != comments[int(index)].text for item, index in zip(items, indices, strict=True)
    ):
        raise SchemaError("Calibration items do not match the registered Train sample.")
    records, digests = {}, {}
    for who, path in paths.items():
        records[who], digests[who] = _read_annotations(path, who, items)
    gold = [comments[int(index)].pairs for index in indices]
    scores = {who: _gold_comparison(gold, pairs) for who, pairs in records.items()}
    provenance = {
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "uit_train_sha256": UIT_FILES["data/train.jsonl"],
        "annotation_sha256": digests,
        "implementation_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        **_code_state(),
    }
    return {
        "version": "calibration_agreement_v1",
        "status": "scored",
        "subset": "calib",
        "guideline_version": GUIDELINE_VERSION,
        "seed": config["calibration"]["seed"],
        "sample_size": len(items),
        "run_id": "calib-" + hashlib.sha256(json_bytes(provenance)).hexdigest()[:16],
        **provenance,
        "annotators": scores,
        "gold_support": {
            "pair_assignments": sum(len(row) for row in gold),
            "pairs": {tag: sum(tag in row for row in gold) for tag in PAIRS},
            "aspects": {
                aspect: sum(any(tag.startswith(aspect + "#") for tag in row) for row in gold)
                for aspect in ASPECTS
            },
            "invalid_spans": sum(comments[int(index)].invalid_spans for index in indices),
        },
        "inter_annotator": agreement_statistics(records["SV1"], records["SV2"]),
        "kappa_policy": "Each annotator needs positive and negative observations for the binary label.",
        "polarity_policy": "Compare polarity sets only where both annotators identify the aspect.",
        "additional_round_threshold": 0.7,
        "additional_round_required": any(item["pair_micro_f1"] < 0.7 for item in scores.values()),
    }


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SchemaError("Annotation JSON has duplicate object keys.")
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    raise SchemaError("Annotation JSON has a nonstandard numeric constant.")


def _read_annotations(
    path: Path, annotator: str, items: Sequence[AnnotationItem]
) -> tuple[list[frozenset[str]], str]:
    payload = path.read_bytes()
    expected = {item.identity["row_id"]: item.text for item in items}
    by_id: dict[str, frozenset[str]] = {}
    try:
        lines = payload.decode("utf-8").splitlines()
        for line in lines:
            if not line.strip():
                continue
            record = json.loads(line, object_pairs_hook=_unique_keys, parse_constant=_reject_constant)
            if not isinstance(record, dict) or not isinstance(record.get("row_id"), str):
                raise SchemaError("Invalid calibration annotation record.")
            row_id = record["row_id"]
            if row_id not in expected or row_id in by_id:
                raise SchemaError("Calibration contains an unexpected or duplicate row.")
            validate_annotation(record, expected[row_id], "aspect")
            if record["annotator"] != annotator:
                raise SchemaError("Calibration annotation has the wrong annotator.")
            by_id[row_id] = frozenset(pair["pair"] for pair in record["pairs"])
    except (json.JSONDecodeError, UnicodeError):
        raise SchemaError("Calibration annotation is not valid UTF-8 JSON Lines.") from None
    if set(by_id) != set(expected):
        raise SchemaError("Calibration annotation does not contain every registered row.")
    return [by_id[item.identity["row_id"]] for item in items], hashlib.sha256(payload).hexdigest()


def _gold_comparison(gold: Sequence[frozenset[str]], pairs: Sequence[frozenset[str]]) -> dict[str, Any]:
    true_positive = sum(len(a & b) for a, b in zip(gold, pairs, strict=True))
    false_positive = sum(len(b - a) for a, b in zip(gold, pairs, strict=True))
    false_negative = sum(len(a - b) for a, b in zip(gold, pairs, strict=True))
    return {
        "pair_micro_f1": pair_micro_f1(gold, pairs),
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "pair_assignments": sum(len(row) for row in pairs),
    }


def write_calibration_agreement(report: dict[str, Any], *, output: Path, summary: Path) -> None:
    """Write a scored aggregate report and summary without replacing artifacts."""
    if report.get("status") != "scored" or report.get("version") != "calibration_agreement_v1":
        raise SchemaError("Only a scored calibration round can create result artifacts.")
    if output.resolve() == summary.resolve():
        raise SchemaError("The JSON report and Markdown summary need distinct paths.")
    if output.exists() or summary.exists():
        raise FrozenArtifactError("Agreement artifact already exists. Select new output paths.")
    scores = report["annotators"]
    statistics = report["inter_annotator"]
    unavailable = sum(item["kappa"] is None for item in statistics["pair_presence"].values())
    polarity = statistics["polarity_set_exact_match"]
    rate = "unavailable" if polarity["rate"] is None else f"{polarity['rate']:.6f}"
    lines = [
        "# Calibration agreement",
        "",
        f"The two annotators independently labeled {report['sample_size']} UIT-ViSD4SA Train comments.",
        f"The registered sample uses seed {report['seed']} and guideline {report['guideline_version']}.",
        f"Run ID: `{report['run_id']}`. Git commit: `{report['git_commit']}`. Dirty tree: {report['git_dirty']}.",
        "",
        "| Annotator | Pair micro-F1 against original UIT labels | Pair assignments |",
        "|---|---:|---:|",
        *(
            f"| {who} | {scores[who]['pair_micro_f1']:.6f} | {scores[who]['pair_assignments']} |"
            for who in ("SV1", "SV2")
        ),
        "",
        "Cohen's kappa covers each aspect and all 30 pairs in the JSON report, with supports.",
        "Each annotator needs positive and negative observations for the binary label.",
        f"Kappa is unavailable for {unavailable} of the 30 pairs under this policy.",
        f"Polarity-set exact match: {rate} ({polarity['matches']}/{polarity['support']} shared aspects).",
        "",
        "At least one pair micro-F1 is below 0.7. The team must discuss differences and do another round."
        if report["additional_round_required"]
        else "Both annotators meet the registered pair micro-F1 threshold of 0.7.",
        "",
        "These values are human reference points for RQ4. They are not an upper bound on model F1.",
        "The original corpus labels remain unchanged. This report does not adjudicate disagreements.",
        "",
    ]
    encoded_report = json_bytes(report)
    encoded_summary = "\n".join(lines).encode("utf-8")
    write_once(output, encoded_report)
    write_once(summary, encoded_summary)
