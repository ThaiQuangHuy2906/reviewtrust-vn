"""Verify the immutable two-encoder bundle before creating runtime objects."""

import hashlib
import json
import math
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from reviewtrust.aggregation.aggregate import VALIDATED_CATEGORY
from reviewtrust.constants import ASPECTS, CATEGORIES, LABELS
from reviewtrust.serving.bundle import _no_duplicates
from reviewtrust.text.segment import load_segmenter_config, sha256_file

REVISION = "01daacda68afe13d83023d16ec647239e344a1e6"
HF_ID = "vinai/phobert-base"
M4_RUN = "E01.M4.phobert.lr2e-05.ep2.seed42"
I2_RUN = "i2-phobert-2-s42"
M4_HASH = "b0a325251fe38acc7f9db68eb0f6909ca8318983bc0eeada5941981b8dd4de8e"
I2_HASH = "90e26e5e1bd2a6f2f8194f49398e182f40defec5025be10f7a2742aa7e3d6ebc"
M4_WEIGHTS = "review_only/model.safetensors"
I2_WEIGHTS = "insight/model.safetensors"
CANDIDATE_STAGE: Final = "candidate_pending_g4"
RELEASE_STAGE: Final = "release_bundle_verified_g4"
G4_COMMIT: Final = "ef3649ea8be55157c2a91ae8e3e8964cc58f8233"
G4_MANIFEST: Final = "test_event_manifest.json"
G4_MANIFEST_HASH: Final = "cf5912b6f6450bea76aa16a1ecd2a597fb4faec886c4c928becd8de3ef21e293"
G4_REPORTS = (
    "e03_guard_test.json", "e04_guard_stats.json", "e07_insight_test.json",
    "e08_endtoend_test.json", "e09_matchgate_test.json",
)
SEGMENTER_CONFIG = "configs/text/segmenter.yaml"
SEGMENTER_DIR = "segmenter"
SERVING_SEGMENTER_CONFIG = "configs/text/segmenter_serving_v1.yaml"
SEGMENTER_JAR = "VnCoreNLP-1.2.jar"
RESEARCH_JAR_SHA256 = "9e2811cdbc2ddfc71d04be5dc36e185c88dcd1ad4d5d69e4ff2e1369dccf7793"
SERVING_JAR_SHA256 = "9bf26b8d6e1387c291012d8300ad1f10339ae5ffc7cd1f38abcf72d9b824f76b"
SERVING_JAVA = {
    "log4j-api-2.25.6.jar": "601f1c52f6a0faf547917a70f488f7207cd18f201f3592b267bea42da7424a54",
    "log4j-core-2.25.6.jar": "743a2167087f215799e6db0473c2360a1cd9660392215f440ea7d599676970c8",
    "log4j-1.2-api-2.25.6.jar": "95c05328baf62c783b34151df28a23416de871d5cc0170647a6513001f9c46b7",
    "guava-33.7.2-jre.jar": "b530942257fb935f8b2cfaa5f8eb5bd59c555fd8e8d01b8ce98912e077ea606c",
    "failureaccess-1.0.3.jar": "cbfc3906b19b8f55dd7cfd6dfe0aa4532e834250d7f080bd8d211a3e246b59cb",
}
DIGEST = re.compile(r"[a-f0-9]{64}")

FROZEN_RESOURCES = {
    SEGMENTER_CONFIG: "72e1746258fb6569d87fd0dbfdb397ea43090ff7d6d56f3b11b3bdddb4d5f2ba",
    "configs/text/tone_v1.yaml": "a66149f6979b511aa53b5122f8124c5aa2978eb3b2e400c8e0fd50980f4cf03e",
    "lexicon_v1.yaml": "c11b8dcbc77cd4641b8afc890bb93cbdf0c7bae546b92df5d4c1a017345781ee",
    "matchgate_v1.yaml": "27e59a578f2a523b6fdbea72253d8785cefdbc9c273b92ac86ad8150b919671e",
    "product_types_v1.yaml": "c8923c8bc9556045382296429677873731807f828495b3c35ad3e8a4d40e95b0",
}
SIDECAR_BYTES = {
    f"{name}.sha256": (FROZEN_RESOURCES[name] + "\n").encode("ascii")
    for name in ("lexicon_v1.yaml", "product_types_v1.yaml")
}
TOKENIZER_FILES = {
    "config.json": "71df79a67a65b1ee472938d0dff77297c0d77e20fef1af41e0013b1d384efb0d",
    "bpe.codes": "9dfe53fb8abbddd3387da99641c36e00bee757a3679aad9cf0a7cdc4b30f6ef8",
    "vocab.txt": "dffd7543c401fb6567253ae7c3313004532c33d062525250049c616544bad777",
    "tokenizer.json": "70ca5afd1c45f0481a73372cc1c2b6dae7acf2f15931ba3c81e2ac044ffe63ef",
}
LICENSE_FILES = {
    "phobert-LICENSE": "7d8600c83754d8766cfb8a3e4c0133bae45069beb598b4895f761fc9dfd139b3",
    "vncorenlp-LICENSE": "7abc1ba67c44c6fd1928cd15fdfb42ebffc0714c3bc8e3f0ca6fb5bf287768e0",
}
WEIGHT_HASHES = {M4_WEIGHTS: M4_HASH, I2_WEIGHTS: I2_HASH}
CALIBRATION = {
    "M4": {
        "source_run_id": M4_RUN, "checkpoint_sha256": M4_HASH, "applied": True,
        "T": 1.2120311692266492, "nll_before": 0.2809856374924765, "nll_after": 0.27081759863527405,
    },
}
GUARD_HEAD = {
    "architecture": "M4", "run_id": M4_RUN, "seed": 42, "final_epochs": 2,
    "learning_rate": 2e-5, "loss": "L0", "checkpoint_sha256": M4_HASH,
}
INSIGHT_HEAD = {
    "architecture": "I2", "run_id": I2_RUN, "seed": 42, "best_epoch": 8,
    "learning_rate": 5e-5, "checkpoint_sha256": I2_HASH,
}
BACKBONE = {"hf_id": HF_ID, "revision": REVISION, "license": "MIT"}


def bundle_metadata(aspect_names: dict[str, str]) -> dict[str, object]:
    """Return the exact runtime policy metadata included in the manifest."""
    return {
        "review_only/head.json": GUARD_HEAD,
        "insight/head.json": INSIGHT_HEAD,
        "insight/insight.json": {
            "model_id": "I2", "threshold": 0.5, "clauses": "clauses_v1",
            "decision": "D-113", "aspects": {key: aspect_names[key] for key in ASPECTS},
        },
        "calibration.json": CALIBRATION,
        "labels.json": {"labels": list(LABELS)},
        "preprocess.json": {
            "version": "project_light_v2", "max_tokens": 256, "backbone": BACKBONE,
            "windows": {"L": 254, "K": 4, "index_rounding": "half_up"},
        },
        "aggregation.json": {
            "routing": "routing_v1", "relevance": "relevance_v1", "mode": "display_only",
            "product_types_sha256": FROZEN_RESOURCES["product_types_v1.yaml"],
            "aggregation": "aggregate_v1", "m_min": 2,
            "supported_categories": [VALIDATED_CATEGORY],
            "known_categories": list(CATEGORIES),
        },
    }


def json_bytes(value: object) -> bytes:
    """Serialize metadata canonically for stable bundle identity."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2) + "\n").encode()


def _finite_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Bundle JSON contains a non-finite number.")
    return parsed


def _decode_json(contents: str) -> dict[str, Any]:
    value = json.loads(
        contents, object_pairs_hook=_no_duplicates,
        parse_float=_finite_float, parse_constant=_finite_float,
    )
    if not isinstance(value, dict):
        raise TypeError("Bundle metadata must be a JSON object.")
    return value


def read_json(path: Path) -> dict[str, Any]:
    """Reject duplicate keys and non-finite numbers throughout a JSON object."""
    return _decode_json(path.read_text(encoding="utf-8"))


def g4_summary(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """Verify the merged G4 export and select the registered runtime aggregates."""
    if sha256_file(root / G4_MANIFEST) != G4_MANIFEST_HASH:
        raise ValueError("The G4 manifest differs from the approved public export.")
    manifest = read_json(root / G4_MANIFEST)
    if manifest["event_mode"] != "test" or set(manifest["exported_files_sha256"]) != set(G4_REPORTS):
        raise ValueError("The approved export must cover the real Test event.")
    reports = {}
    for name in G4_REPORTS:
        path = root / name
        if sha256_file(path) != manifest["exported_files_sha256"][name]:
            raise ValueError(f"G4 report fingerprint mismatch: {name}.")
        report = read_json(path)
        if (
            report["event_mode"] != "test" or report["code_commit"] != manifest["code_commit"]
            or report["event_receipt_sha256"] != manifest["event_receipt_sha256"]
        ):
            raise ValueError("G4 report provenance differs from the approved event.")
        reports[name] = report
    guard = reports["e03_guard_test.json"]["metrics"]["registry"]["guard-benchmark.M4.seed42.jsonl"]
    insight = reports["e07_insight_test.json"]["metrics"]
    end_to_end = reports["e08_endtoend_test.json"]["metrics"]
    matchgate = reports["e09_matchgate_test.json"]["metrics"]
    if matchgate["frozen_runtime_mode"] != "display_only":
        raise ValueError("The MatchGate report must describe the frozen runtime.")
    return manifest, {
        "reviewguard": {"population": "ViSpamReviews Test", "model": "M4", "seed": 42,
                        "calibrated": guard["calibrated"]},
        "reviewinsight": {"model": "I2", "seed": 42,
                          "uit": insight["insight_I2_42_uit.jsonl"]["all"],
                          "viettrust_eval": insight["insight_I2_42_viettrust_eval.jsonl"]},
        "end_to_end": {key: end_to_end[key] for key in (
            "guard_source", "reviewinsight_source", "natural_products", "policy_intervals", "references",
        )},
        "matchgate": {"mode": matchgate["frozen_runtime_mode"], "detection": matchgate["detection"]},
    }


def _link(path: Path) -> bool:
    details = path.lstat()
    return stat.S_ISLNK(details.st_mode) or bool(
        getattr(details, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _regular_tree(root: Path) -> set[str]:
    if any(_link(path) for path in (*reversed(root.parents), root)) or not root.is_dir():
        raise ValueError("Bundle root must be a regular directory without linked parents.")
    payload: set[str] = set()
    for node in root.iterdir():
        _scan(node, root, payload)
    return payload


def _scan(node: Path, root: Path, payload: set[str]) -> None:
    if _link(node):
        raise ValueError("Bundle cannot contain a link.")
    if node.is_dir():
        for child in node.iterdir():
            _scan(child, root, payload)
    elif stat.S_ISREG(node.lstat().st_mode):
        payload.add(node.relative_to(root).as_posix())
    else:
        raise ValueError("Bundle payload must contain regular files.")


@dataclass(frozen=True)
class NeuralBundle:
    """Verified paths and metadata for one immutable M4 + I2 candidate."""

    root: Path
    bundle_id: str
    card: dict[str, Any]
    manifest_sha256: str
    serving_segmenter: bool = False


def serving_segmenter_config(frozen: bytes) -> bytes:
    """Derive the serving settings by replacing only the research JAR reference."""
    original = RESEARCH_JAR_SHA256.encode("ascii")
    if frozen.count(original) != 1:
        raise ValueError("Cannot derive the serving segmenter config from the frozen input.")
    return frozen.replace(original, SERVING_JAR_SHA256.encode("ascii"))


def verify_neural_bundle(path: Path, *, allow_candidate: bool = False) -> NeuralBundle:
    """Validate the allowlist, manifest, pins and card before any tensor is read."""
    from reviewtrust.product.report import ASPECT_NAMES

    root = Path(os.path.abspath(path))
    actual = _regular_tree(root)
    manifest_bytes = (root / "manifest.json").read_bytes()
    manifest = _decode_json(manifest_bytes.decode("utf-8"))
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    metadata = bundle_metadata(ASPECT_NAMES)
    pins = {
        **FROZEN_RESOURCES, **WEIGHT_HASHES, **{f"tokenizer/{k}": v for k, v in TOKENIZER_FILES.items()},
        **{f"licenses/{k}": v for k, v in LICENSE_FILES.items()},
        **{name: hashlib.sha256(data).hexdigest() for name, data in SIDECAR_BYTES.items()},
    }
    if manifest.get(SEGMENTER_CONFIG) != pins[SEGMENTER_CONFIG] or (
        sha256_file(root / SEGMENTER_CONFIG) != pins[SEGMENTER_CONFIG]
    ):
        raise ValueError("The bundled segmenter configuration differs from D05.")
    segmenter = load_segmenter_config(root / SEGMENTER_CONFIG)
    pins.update({f"{SEGMENTER_DIR}/{k}": v for k, v in segmenter["files"].items()})
    serving_segmenter = SERVING_SEGMENTER_CONFIG in manifest
    if serving_segmenter:
        derived = serving_segmenter_config((root / SEGMENTER_CONFIG).read_bytes())
        pins[SERVING_SEGMENTER_CONFIG] = hashlib.sha256(derived).hexdigest()
        pins[f"{SEGMENTER_DIR}/{SEGMENTER_JAR}"] = SERVING_JAR_SHA256
        pins.update({f"{SEGMENTER_DIR}/{name}": digest for name, digest in SERVING_JAVA.items()})
    card = read_json(root / "card.json")
    stage = card.get("stage")
    if stage == RELEASE_STAGE:
        expected_g4 = {f"g4/{name}" for name in (*G4_REPORTS, G4_MANIFEST)}
    elif stage == CANDIDATE_STAGE and allow_candidate:
        expected_g4 = set()
    else:
        raise ValueError("This startup path requires an accepted release; candidate mode requires opt-in.")
    expected = set(pins) | set(metadata) | {"card.json"} | expected_g4
    if set(manifest) != expected or actual != expected | {"manifest.json"}:
        raise ValueError("Unexpected or missing bundle payload.")
    for name, digest in manifest.items():
        if not isinstance(digest, str) or DIGEST.fullmatch(digest) is None:
            raise ValueError("Invalid payload digest.")
        if (name in pins and digest != pins[name]) or sha256_file(root / name) != digest:
            raise ValueError(f"Payload fingerprint mismatch: {name}.")
    for name, contents in metadata.items():
        if json_bytes(read_json(root / name)) != json_bytes(contents):
            raise ValueError(f"Invalid runtime metadata: {name}.")
    if (
        card.get("backbone") != BACKBONE
        or json_bytes(card.get("models")) != json_bytes({"M4": GUARD_HEAD, "I2": INSIGHT_HEAD})
        or json_bytes(card.get("calibration")) != json_bytes(CALIBRATION)
    ):
        raise ValueError("Bundle card does not match the registered runtime.")
    if stage == RELEASE_STAGE:
        event, metrics = g4_summary(root / "g4")
        if (
            card.get("test_status") != "evaluated" or card.get("g4_commit") != G4_COMMIT
            or card.get("event_receipt_sha256") != event["event_receipt_sha256"]
            or json_bytes(card.get("test_metrics")) != json_bytes(metrics)
        ):
            raise ValueError("Release card differs from the verified G4 result.")
    elif card.get("test_status") != "pending_g4" or card.get("test_metrics") is not None:
        raise ValueError("Candidate card must keep Test pending.")
    return NeuralBundle(root, manifest_sha256[:12], card, manifest_sha256, serving_segmenter)
