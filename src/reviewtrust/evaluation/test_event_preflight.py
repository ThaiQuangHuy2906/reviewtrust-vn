"""Check the frozen registry's prerequisites without opening the Test corpora."""

import json
import re
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from reviewtrust.data.fingerprints import ARCHIVES, SAMPLE_HASHES, UIT_FILES
from reviewtrust.evaluation.test_event import EVENT_PATH, VERSION, EventError, fingerprint

FREEZE_TAGS = {
    "insight-freeze": "8391b836d2e4e4ad3656cb54d1591bcffe6e35a2",
    "design-freeze": "6f7907fc161256d26dab1e8dfabadf6d0692f66e",
}
FREEZE_ROW = re.compile(r"^\| `([^\x60\r\n]+)` \| `([a-f0-9]{64})` \|$", re.MULTILINE)
ANNOTATION_RECEIPT = Path("reproducibility/agreement/a05_a06_adjudication_20261209.json")
ANNOTATIONS = {
    "aspect": "test.adjudicated.jsonl",
    "type": "products_test.adjudicated.jsonl",
    "match": "match_test.adjudicated.jsonl",
    "spam": "live.adjudicated.jsonl",
}
CODE_PATHS = (
    "requirements.lock",
    "requirements-cuda.lock",
    "scripts/run_test_event.py",
    "notebooks/kaggle_test_event.ipynb",
)


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout.strip()


def _frozen_files(root: Path) -> tuple[dict[str, str], int]:
    for tag, expected in FREEZE_TAGS.items():
        if _git(root, "rev-parse", f"refs/tags/{tag}") != expected:
            raise EventError(f"The registered {tag} tag is unavailable.")
        _git(root, "merge-base", "--is-ancestor", f"refs/tags/{tag}^{{commit}}", "HEAD")
    entries = FREEZE_ROW.findall(_git(root, "show", "design-freeze:reproducibility/freeze.md"))
    if len(entries) != 61:
        raise EventError("The frozen registry does not contain 61 file hashes.")
    frozen: dict[str, str] = {}
    for name, digest in entries:
        if frozen.setdefault(name, digest) != digest:
            raise EventError("The frozen tables disagree on a shared file hash.")
    return frozen, len(entries)


def _expected_path_hashes(root: Path) -> dict[str, str]:
    annotation = json.loads((root / ANNOTATION_RECEIPT).read_bytes())
    if annotation["decision"] != "D-120" or annotation["status"] != "jointly_approved_and_validated":
        raise EventError("The A05/A06 completion receipt is missing the registered approval.")
    expected = {}
    for task, name in ANNOTATIONS.items():
        path = f"data/annotations/{name}"
        output = annotation["outputs"][task]
        if output["output"] != path:
            raise EventError("The A05/A06 completion receipt lists a different output.")
        expected[path] = output["output_sha256"]

    refit = json.loads((root / "reproducibility/metrics/e01_refit.json").read_bytes())
    heldout = json.loads((root / "reproducibility/metrics/heldout_presegment.json").read_bytes())
    calibration = json.loads((root / "reproducibility/metrics/calibration.json").read_bytes())
    if (
        refit["held_out_used"] is not False
        or heldout["labels_read"] is not False
        or heldout["test_evaluated"] is not False
        or calibration["test_used"] is not False
        or calibration["dev_single_pass"] is not True
        or calibration["provenance"]["heldout_cache_sha256"] != heldout["cache_sha256"]
    ):
        raise EventError("The E02 evidence does not prove one Dev pass with the registered cache.")
    expected.update(
        {
            "configs/annotation.yaml": annotation["annotation_config_sha256"],
            "data/interim/segmented_v2.parquet": heldout["d05_cache_sha256"],
            "data/interim/segmented_heldout_v2.parquet": heldout["cache_sha256"],
            "artifacts/e01/summary.json": refit["private_outputs"]["summary_sha256"],
            "artifacts/e02/summary.json": calibration["private_outputs"]["summary_sha256"],
        }
    )
    expected.update({f"data/manifests/viettrust_{key}.json": value for key, value in SAMPLE_HASHES.items()})
    return expected


def _file_issues(root: Path, expected: Mapping[str, str]) -> list[str]:
    issues = []
    for name, digest in expected.items():
        path = root / name
        if not path.is_file():
            issues.append(f"Missing file: {name}")
        elif fingerprint(path) != digest:
            issues.append(f"SHA-256 mismatch: {name}")
    return issues


def _corpus_missing(root: Path) -> list[str]:
    # Inspect names only. The gated model adapters validate the corpus hash before decoding Test.
    sources = [
        *(f"data/raw/vispamdetection/dataset/{name}" for name in ARCHIVES),
        *(f"data/raw/UIT-ViSD4SA/{name}" for name in UIT_FILES),
        "data/live/viettrust_live.json",
        "data/live/v3/viettrust_live_v3.json",
    ]
    return [f"Missing corpus file: {name}" for name in sources if not (root / name).is_file()]


def inspect_prerequisites(root: Path) -> dict[str, Any]:
    """Return allowlisted status and path-level issues. Do not consume a phase."""
    from reviewtrust.evaluation.test_event_guard import guard_artifact_issues
    from reviewtrust.evaluation.test_event_insight import insight_artifact_issues
    from reviewtrust.evaluation.test_event_policies import policy_artifact_issues

    issues = _corpus_missing(root)
    frozen_entries = 0
    frozen_files = 0
    expected: dict[str, str] = {}
    try:
        frozen, frozen_entries = _frozen_files(root)
        frozen_files = len(frozen)
        issues.extend(_file_issues(root, frozen))
    except (OSError, ValueError, subprocess.SubprocessError, EventError) as exc:
        issues.append(f"Freeze verification did not complete ({type(exc).__name__}).")
    try:
        expected = _expected_path_hashes(root)
        issues.extend(_file_issues(root, expected))
    except (OSError, ValueError, KeyError, TypeError, EventError) as exc:
        issues.append(f"A05/A06 or E02 evidence could not be verified ({type(exc).__name__}).")
    for name, check in (
        ("E03", guard_artifact_issues),
        ("E07", insight_artifact_issues),
        ("E08/E09", policy_artifact_issues),
    ):
        try:
            issues.extend(check(root))
        except Exception as exc:  # noqa: BLE001 -- Third-party errors can contain private values.
            issues.append(f"{name} artifact verification did not complete ({type(exc).__name__}).")
    return {
        "status": "blocked" if issues else "local_prerequisites_verified",
        "issues": sorted(set(issues)),
        "frozen_entries_expected": frozen_entries,
        "unique_frozen_files_expected": frozen_files,
        "input_receipt_hashes_expected": len(expected),
        "real_event_exists": (root / EVENT_PATH).exists(),
        "test_corpus_opened": False,
        "remote_staging_checked": False,
    }


def production_identity(root: Path, *, check_prerequisites: bool) -> dict[str, object]:
    """Bind both execution points to one audited checkout and its registered inputs."""
    if check_prerequisites and inspect_prerequisites(root)["issues"]:
        raise EventError("Local prerequisites are incomplete. Run the preflight for details.")
    code = [
        *CODE_PATHS,
        *(
            path.relative_to(root).as_posix()
            for path in sorted((root / "src/reviewtrust").rglob("*.py"))
        ),
    ]
    receipts = (
        ANNOTATION_RECEIPT.as_posix(),
        "reproducibility/metrics/e01_refit.json",
        "reproducibility/metrics/calibration.json",
        "reproducibility/metrics/heldout_presegment.json",
    )
    return {
        "mode": "test",
        "version": VERSION,
        "code_commit": _git(root, "rev-parse", "HEAD"),
        "code_sha256": {name: fingerprint(root / name) for name in code},
        "freeze_tags": FREEZE_TAGS,
        "input_receipts_sha256": {name: fingerprint(root / name) for name in receipts},
    }
