"""Build an immutable M4 + I2 bundle after verifying the frozen sources."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewtrust.data.fingerprints import FILES, UIT_FILES
from reviewtrust.evaluation.test_event import EVENT_PATH, SUMMARY_FILE, VERSION, phase_registry
from reviewtrust.evaluation.test_event_guard import _refit_entries, _temperature
from reviewtrust.evaluation.test_event_insight import _i2_checkpoints
from reviewtrust.evaluation.test_event_preflight import _frozen_files
from reviewtrust.product.report import ASPECT_NAMES
from reviewtrust.serving.packaging import bundle_source_fingerprints, tracked_app_sources
from reviewtrust.serving.release_bundle import (
    BACKBONE,
    CALIBRATION,
    CANDIDATE_STAGE,
    FROZEN_RESOURCES,
    G4_COMMIT,
    G4_MANIFEST,
    G4_REPORTS,
    GUARD_HEAD,
    I2_WEIGHTS,
    INSIGHT_HEAD,
    LICENSE_FILES,
    M4_WEIGHTS,
    RELEASE_STAGE,
    REVISION,
    SEGMENTER_CONFIG,
    SEGMENTER_DIR,
    SEGMENTER_JAR,
    SERVING_JAVA,
    SERVING_SEGMENTER_CONFIG,
    SIDECAR_BYTES,
    TOKENIZER_FILES,
    WEIGHT_HASHES,
    _link,
    bundle_metadata,
    g4_summary,
    json_bytes,
    read_json,
    serving_segmenter_config,
    verify_neural_bundle,
)
from reviewtrust.text.segment import load_segmenter_config, sha256_file


def _git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def _check_freeze(root: Path) -> dict[str, str]:
    frozen, _ = _frozen_files(root)
    for name, digest in frozen.items():
        if sha256_file(root / name) != digest:
            raise ValueError(f"Frozen fingerprint mismatch: {name}.")
    return frozen


def _inputs(root: Path, snapshot: Path) -> tuple[dict[str, Path], dict[str, object]]:
    _check_freeze(root)
    public = root / "reproducibility/metrics"
    refit = _refit_entries(read_json(public / "e01_refit.json"))[("M4", 42)]
    registry = read_json(public / "insight_i2_uit_dev_20261208.json")
    i2 = next(row for row in registry["runs"] if row["run_id"] == INSIGHT_HEAD["run_id"])
    spec, checkpoints = _i2_checkpoints(root)
    evidence = read_json(public / "calibration.json")
    source_cal = evidence["models"]["M4"]
    calibration = CALIBRATION["M4"]
    if (
        (refit["run_id"], refit["architecture"], refit["seed"], refit["final_epochs"], refit["learning_rate"],
         refit["loss_id"], refit["backbone_revision"], refit["final_checkpoint_sha256"]) != (
            GUARD_HEAD["run_id"], "M4", 42, 2, 2e-5, "L0", REVISION, WEIGHT_HASHES[M4_WEIGHTS],
        )
        or (i2["seed"], i2["best_epoch"], i2["learning_rate"], checkpoints[42][1]) != (
            42, 8, 5e-5, WEIGHT_HASHES[I2_WEIGHTS],
        )
        or spec.revision != REVISION or evidence["tokenizer_files_sha256"] != TOKENIZER_FILES
        or source_cal["checkpoint_sha256"] != WEIGHT_HASHES[M4_WEIGHTS]
        or any(json_bytes(source_cal["calibration"][key]) != json_bytes(calibration[key])
               for key in ("T", "applied", "nll_before", "nll_after"))
    ):
        raise ValueError("E01/E02/N13 records disagree with the serving identity.")
    review_weights = root / "artifacts/e01" / refit["final_checkpoint_relative_path"]
    private_cal = root / "artifacts/e02/M4.calibration.json"
    missing = [p.relative_to(root).as_posix() for p in (review_weights, private_cal, checkpoints[42][0]) if not p.is_file()]
    if missing:
        raise ValueError("Missing private inputs: " + ", ".join(missing) + ".")
    _temperature(root, "M4", refit)
    if snapshot.name != REVISION:
        raise ValueError("Use the offline snapshot directory named for the pinned revision.")
    files = {M4_WEIGHTS: review_weights, I2_WEIGHTS: checkpoints[42][0]}
    for name in FROZEN_RESOURCES:
        if name.startswith("lexicon"):
            files[name] = root / "configs/insight" / name
        elif name.startswith(("product_types", "matchgate")):
            files[name] = root / "configs/relevance" / name
        else:
            files[name] = root / name
    segmenter = load_segmenter_config(root / SEGMENTER_CONFIG)
    for name, data in SIDECAR_BYTES.items():
        original = files[name.removesuffix(".sha256")].with_suffix(".yaml.sha256")
        if original.read_text(encoding="ascii").strip() != data.decode("ascii").strip():
            raise ValueError(f"Source hash sidecar disagrees with the frozen pin: {name}.")
    files.update({f"{SEGMENTER_DIR}/{name}": root / segmenter["resource_dir"] / name for name in segmenter["files"]})
    files.update({f"tokenizer/{name}": snapshot / name for name in TOKENIZER_FILES})
    files.update({f"licenses/{name}": root / "artifacts/r01-licenses" / name for name in LICENSE_FILES})
    source_pins = {**WEIGHT_HASHES, **FROZEN_RESOURCES,
                   **{f"tokenizer/{name}": digest for name, digest in TOKENIZER_FILES.items()},
                   **{f"licenses/{name}": digest for name, digest in LICENSE_FILES.items()},
                   **{f"{SEGMENTER_DIR}/{name}": digest for name, digest in segmenter["files"].items()}}
    for name, digest in source_pins.items():
        if not files[name].is_file() or sha256_file(files[name]) != digest:
            raise ValueError(f"Missing or mismatched source payload: {name}.")
    card = {
        "stage": CANDIDATE_STAGE, "test_status": "pending_g4", "test_metrics": None,
        "backbone": BACKBONE, "models": {"M4": GUARD_HEAD, "I2": INSIGHT_HEAD},
        "calibration": CALIBRATION, "runtime": {"device": "cpu", "precision": "fp32", "threads": 2},
        "limitations": [
            "MatchGate display_only. No review is excluded by MatchGate.",
            "ReviewInsight validation is limited to phone and computer reviews.",
            "Private candidate. The G4 Test card and release checks are pending.",
        ],
        "dataset_hashes": {
            "vispam_train": FILES["full_meta_data.zip:full_meta_data/preprocessed/train.csv"],
            "vispam_dev": evidence["dev_csv_sha256"],
            "uit_train": UIT_FILES["data/train.jsonl"], "uit_dev": UIT_FILES["data/dev.jsonl"],
        },
        "fold_manifest_hashes": _fold_hashes(root),
        "source_record_sha256": {
            name: sha256_file(public / name) for name in (
                "e01_refit.json", "calibration.json", "insight_i2_uit_dev_20261208.json",
            )
        },
        "code": {
            "base_commit": _git(root, "rev-parse", "HEAD").decode().strip(),
            "source_sha256": bundle_source_fingerprints(root, tracked_app_sources(root)),
        },
    }
    return files, card


def _fold_hashes(root: Path) -> dict[str, str]:
    rows = re.findall(
        r"\| `(cv5_row|cv3_row|gcv5_product|gcv3_product)`[^|`]*\|[^|]+\|[^|]+\|\s*`([a-f0-9]{64})`",
        _git(root, "show", "design-freeze:reproducibility/folds.md").decode("utf-8"),
    )
    if len(rows) != 4 or len(dict(rows)) != 4:
        raise ValueError("The frozen fold fingerprint inventory is incomplete.")
    return dict(rows)


def _record_release(root: Path, stage: Path, card: dict[str, object]) -> None:
    """Bind the handoff receipt to the approved public export without scoring Test."""
    try:
        _git(root, "merge-base", "--is-ancestor", G4_COMMIT, "HEAD")
    except subprocess.CalledProcessError:
        _git(root, "merge-base", "--is-ancestor", G4_COMMIT, "origin/main")
    evidence = stage / "g4"
    evidence.mkdir()
    for name in (*G4_REPORTS, G4_MANIFEST):
        (evidence / name).write_bytes(_git(root, "show", f"{G4_COMMIT}:reproducibility/metrics/{name}"))
    event, metrics = g4_summary(evidence)
    receipt_path = root / EVENT_PATH / SUMMARY_FILE
    if sha256_file(receipt_path) != event["event_receipt_sha256"]:
        raise ValueError("The private receipt does not match the approved G4 export.")
    receipt = read_json(receipt_path)
    identity = receipt["identity"]
    if (
        receipt["status"] != "recorded" or identity["version"] != VERSION
        or identity["mode"] != "test" or identity["code_commit"] != event["code_commit"]
        or identity["freeze_tags"] != event["freeze_tags"]
        or identity["input_receipts_sha256"] != event["input_receipts_sha256"]
        or receipt["phases"] != event["phase_files_sha256"]
        or {name: set(files) for name, files in receipt["phases"].items()} != phase_registry()
        or any(receipt[key] != event[key] for key in ("started_utc", "completed_utc"))
    ):
        raise ValueError("The private receipt disagrees with the approved Test registry or phases.")
    for name, digest in identity["input_receipts_sha256"].items():
        if sha256_file(root / name) != digest:
            raise ValueError(f"G4 input receipt fingerprint mismatch: {name}.")
    card.update(
        stage=RELEASE_STAGE, test_status="evaluated", test_metrics=metrics,
        g4_commit=G4_COMMIT, event_receipt_sha256=event["event_receipt_sha256"],
        limitations=[
            "MatchGate display_only. No review is excluded by MatchGate.",
            "ReviewInsight validation is limited to phone and computer reviews.",
            "The ReviewGuard Test result uses full-train M4 seed 42. End-to-end uses N17 out-of-fold predictions.",
            "The VietTrust-Eval and Live annotation handoff used AI assistance and reviewer agreement (D-119/D-120).",
            "Deployment and load acceptance are tracked separately under G5.",
        ],
    )


def publish_bundle(
    root: Path, snapshot: Path, destination: Path, *, candidate: bool, serving_segmenter: Path | None = None,
) -> str:
    """Stage, verify, and publish an allowlisted bundle without overwriting a build."""
    destination = destination.absolute()
    private_root = (root / "models/bundles").resolve()
    if destination.parent.resolve() != private_root or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", destination.name):
        raise ValueError("Write the bundle to models/bundles/<name>.")
    if any(_link(parent) for parent in destination.parents if parent.exists() or parent.is_symlink()):
        raise ValueError("Bundle output cannot have linked parents.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    lock = destination.with_name(f".{destination.name}.build-lock")
    lock.mkdir()
    try:
        if destination.exists() or destination.is_symlink():
            raise FileExistsError("Bundle output already exists.")
        sources, card = _inputs(root, snapshot)
        if serving_segmenter is not None:
            for name in (SEGMENTER_JAR, *SERVING_JAVA):
                path = serving_segmenter / name
                if _link(path) or not path.is_file():
                    raise ValueError(f"Serving segmenter payload must be a regular file: {name}.")
                sources[f"{SEGMENTER_DIR}/{name}"] = path
        with tempfile.TemporaryDirectory(prefix=".bundle-", dir=destination.parent) as temporary:
            stage = Path(temporary)
            if not candidate:
                _record_release(root, stage, card)
            for name, source in sources.items():
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, path)
            if serving_segmenter is not None:
                (stage / SERVING_SEGMENTER_CONFIG).write_bytes(
                    serving_segmenter_config((stage / SEGMENTER_CONFIG).read_bytes())
                )
            for name, contents in {**bundle_metadata(ASPECT_NAMES), "card.json": card}.items():
                (stage / name).write_bytes(json_bytes(contents))
            for name, contents in SIDECAR_BYTES.items():
                (stage / name).write_bytes(contents)
            manifest = {p.relative_to(stage).as_posix(): sha256_file(p) for p in stage.rglob("*") if p.is_file()}
            (stage / "manifest.json").write_bytes(json_bytes(manifest))
            bundle = verify_neural_bundle(stage, allow_candidate=candidate)
            if destination.exists() or destination.is_symlink():
                raise FileExistsError("Bundle output already exists.")
            for attempt in range(30):
                try:
                    stage.rename(destination)
                    break
                except PermissionError:
                    if attempt == 29 or destination.exists() or destination.is_symlink():
                        raise
                    time.sleep(0.5)
            return bundle.bundle_id
    finally:
        lock.rmdir()


def main() -> int:
    """Require the approved G4 export and receipt for a release build."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--candidate", action="store_true", help="Build a private candidate pending G4.")
    parser.add_argument("--serving-segmenter", type=Path, help="Pinned vncorenlp-serving-v1 artifact directory.")
    parser.add_argument("--tokenizer-snapshot", required=True, type=Path,
                        help="Local PhoBERT snapshot at the pinned revision.")
    args = parser.parse_args()
    try:
        bundle_id = publish_bundle(
            ROOT, args.tokenizer_snapshot, args.out, candidate=args.candidate, serving_segmenter=args.serving_segmenter,
        )
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Bundle build rejected: {error}", file=sys.stderr)
        return 1
    stage = CANDIDATE_STAGE if args.candidate else RELEASE_STAGE
    print(json.dumps({"stage": stage, "bundle_id": bundle_id}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
