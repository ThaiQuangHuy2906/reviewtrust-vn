"""Verify an official M4 + I2 release bundle on CPU against sealed G4 Test predictions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import ipaddress
import itertools
import json
import os
import socket
import sys
from pathlib import Path
from typing import Any
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fastapi.testclient import TestClient

from reviewtrust.constants import LABELS
from reviewtrust.data.fingerprints import FILES, UIT_FILES
from reviewtrust.serving.app import create_app
from reviewtrust.serving.release_bundle import G4_MANIFEST, RELEASE_STAGE

AUTHORED_PRODUCT = {
    "product": {
        "name": "Điện thoại Mẫu Smoke",
        "category": "Điện Thoai - Máy Tính",
        "description": "Điện thoại có pin dung lượng cao và màn hình sắc nét.",
    },
    "reviews": [
        {"text": "Pin dùng rất tốt, dùng từ sáng tới tối vẫn còn pin."},
        {"text": "Pin tốt và dùng thoải mái cả ngày."},
        {"text": "Pin yếu, mau hết pin sau khi sạc."},
        {"text": "Pin không tốt, chỉ dùng được vài tiếng."},
        {"text": "Màn hình đẹp, màu sắc rõ ràng."},
        {"text": "Màn hình đẹp và sắc nét khi xem phim."},
        {"text": "Shop giao hàng nhanh, đóng gói cẩn thận."},
        {"text": "Shop đóng gói kỹ, giao hàng đúng hẹn."},
    ],
}


def _digest_stream(stream: io.BufferedIOBase) -> str:
    return hashlib.file_digest(stream, "sha256").hexdigest()


def _load_vispam_rows(root: Path, split: str, wanted: set[str]) -> dict[str, str]:
    member = f"full_meta_data/preprocessed/{split}.csv"
    archive = root / "data/raw/vispamdetection/dataset/full_meta_data.zip"
    with ZipFile(archive) as zf:
        with zf.open(member) as raw:
            if _digest_stream(raw) != FILES[f"full_meta_data.zip:{member}"]:
                raise ValueError(f"Corpus hash mismatch for {member}.")
        with zf.open(member) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as text:
            wanted_indices = {int(key.split(":")[-1]): key for key in wanted}
            return {
                wanted_indices[idx]: row["comment"]
                for idx, row in enumerate(csv.DictReader(text))
                if idx in wanted_indices
            }


def _load_uit_rows(root: Path, wanted: set[str]) -> dict[str, str]:
    path = root / "data/raw/UIT-ViSD4SA/data/test.jsonl"
    with path.open("rb") as raw:
        if _digest_stream(raw) != UIT_FILES["data/test.jsonl"]:
            raise ValueError("Corpus hash mismatch for UIT-ViSD4SA test.jsonl.")
    wanted_indices = {int(key.split(":")[-1]): key for key in wanted}
    lines = (line for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return {
        wanted_indices[idx]: str(json.loads(line)["text"])
        for idx, line in enumerate(lines)
        if idx in wanted_indices
    }


def _read_prediction_samples(
    handoff: Path, expected_hashes: dict[str, str], names: dict[str, str], limit: int,
) -> dict[str, list[dict[str, Any]]]:
    samples: dict[str, list[dict[str, Any]]] = {}
    if handoff.is_file() and handoff.suffix.lower() == ".zip":
        with ZipFile(handoff) as zf:
            for key, filename in names.items():
                member = f"artifacts/predictions/test_event/{filename}"
                with zf.open(member) as raw:
                    if _digest_stream(raw) != expected_hashes[filename]:
                        raise ValueError(f"G4 prediction hash mismatch: {filename}.")
                with zf.open(member) as raw:
                    samples[key] = [json.loads(line) for line in itertools.islice(raw, limit)]
        return samples
    for key, filename in names.items():
        path = handoff / filename
        with path.open("rb") as raw:
            if _digest_stream(raw) != expected_hashes[filename]:
                raise ValueError(f"G4 prediction hash mismatch: {filename}.")
        with path.open("rb") as raw:
            samples[key] = [json.loads(line) for line in itertools.islice(raw, limit)]
    return samples


def _enable_offline_guard() -> None:
    original_connect = socket.socket.connect

    def loopback_only(sock: socket.socket, address: Any) -> Any:
        if isinstance(address, tuple) and address and ipaddress.ip_address(address[0]).is_loopback:
            return original_connect(sock, address)
        raise OSError("Offline smoke test permits loopback sockets only.")

    socket.socket.connect = loopback_only  # type: ignore[method-assign]


def main() -> int:
    """Run readiness, authored product smoke, and optional CPU parity vs sealed G4 predictions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True, help="Verified release bundle directory.")
    parser.add_argument(
        "--handoff", type=Path, default=None,
        help="Optional private G4 handoff ZIP or test_event directory for CPU parity checks.",
    )
    parser.add_argument("--samples", type=int, default=5, help="Rows per G4 prediction file to cross-check.")
    parser.add_argument("--tolerance", type=float, default=1e-4, help="Maximum allowed absolute probability diff.")
    parser.add_argument("--offline", action="store_true", help="Reject all non-loopback network connections.")
    args = parser.parse_args()

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["VIETTRUST_BUNDLE_MODE"] = "release"
    if args.offline:
        _enable_offline_guard()

    bundle_dir = args.bundle.resolve()
    manifest = json.loads((bundle_dir / "g4" / G4_MANIFEST).read_bytes())

    app = create_app(bundle_dir, bundle_mode="release")
    summary: dict[str, Any] = {}
    with TestClient(app) as client:
        health = client.get("/healthz")
        ready = client.get("/readyz")
        model = client.get("/api/v1/model")
        if health.status_code != 200 or ready.status_code != 200 or model.status_code != 200:
            raise RuntimeError("Release bundle failed health, readiness or model metadata checks.")
        ready_body = ready.json()
        model_body = model.json()
        if (
            model_body["stage"] != RELEASE_STAGE
            or not model_body["test_evaluated"]
            or model_body["test_status"] != "evaluated"
            or model_body["bundle_id"] != ready_body["bundle_id"]
        ):
            raise RuntimeError("Release metadata does not match an evaluated G4 release bundle.")

        report_resp = client.post("/api/v1/product/analyze", json=AUTHORED_PRODUCT)
        if report_resp.status_code != 200:
            raise RuntimeError(f"Authored product smoke failed with HTTP {report_resp.status_code}.")
        report = report_resp.json()
        if (
            report["bundle_id"] != ready_body["bundle_id"]
            or report["versions"]["guard_model_id"] != "M4"
            or report["versions"]["insight_model_id"] != "I2"
            or report["versions"]["relevance_mode"] != "display_only"
            or report["counts"]["valid"] != len(AUTHORED_PRODUCT["reviews"])
        ):
            raise RuntimeError("Authored product report identity or counts disagree with release runtime.")

        summary = {
            "bundle_id": ready_body["bundle_id"],
            "stage": model_body["stage"],
            "test_evaluated": model_body["test_evaluated"],
            "offline_guard": args.offline,
            "authored_product": {
                "valid": report["counts"]["valid"],
                "strengths": len(report["strengths"]),
                "weaknesses": len(report["weaknesses"]),
                "service_reviews": report["service"]["reviews"],
            },
        }

        if args.handoff is not None:
            names = {
                "m4": "guard-benchmark.M4.seed42.jsonl",
                "i2_uit": "insight_I2_42_uit.jsonl",
                "i2_eval": "insight_I2_42_viettrust_eval.jsonl",
            }
            samples = _read_prediction_samples(
                args.handoff, manifest["phase_files_sha256"]["neural"], names, args.samples,
            )
            m4_rows = samples["m4"]
            m4_texts = _load_vispam_rows(ROOT, "test", {row["row_id"] for row in m4_rows})
            max_error = 0.0
            argmax_matches = 0
            for row in m4_rows:
                resp = client.post("/api/v1/analyze", json={"review_text": m4_texts[row["row_id"]]})
                if resp.status_code != 200:
                    raise RuntimeError(f"Parity analyze failed with HTTP {resp.status_code}.")
                pred = resp.json()["prediction"]
                expected_probs = row["calibrated_probabilities"]
                diff = max(abs(pred["probabilities"][label] - val) for label, val in zip(LABELS, expected_probs, strict=True))
                max_error = max(max_error, diff)
                expected_label = LABELS[max(range(len(LABELS)), key=expected_probs.__getitem__)]
                argmax_matches += int(pred["label"] == expected_label)
            if max_error > args.tolerance or argmax_matches != len(m4_rows):
                raise RuntimeError(
                    f"M4 CPU parity failed: max_abs_diff={max_error:.8f}, argmax={argmax_matches}/{len(m4_rows)}."
                )

            insight_parity: dict[str, dict[str, int]] = {}
            for kind in ("i2_uit", "i2_eval"):
                rows = samples[kind]
                ids = {row["row_id"] for row in rows}
                texts = _load_uit_rows(ROOT, ids) if kind == "i2_uit" else _load_vispam_rows(ROOT, "train", ids)
                pair_matches = 0
                span_matches = 0
                ref_pairs = 0
                for row in rows:
                    text = texts[row["row_id"]]
                    if len(text) != row["text_length"]:
                        raise ValueError("Source text length disagrees with G4 prediction record.")
                    actual = app.state.inference.evidence(text)
                    expected = row["predictions"]
                    ref_pairs += len(expected)
                    pair_matches += int({p.pair for p in actual} == {p["pair"] for p in expected})
                    span_matches += int(
                        {(p.pair, p.raw_start, p.raw_end) for p in actual}
                        == {(p["pair"], p["raw_start"], p["raw_end"]) for p in expected}
                    )
                if pair_matches != len(rows) or span_matches != len(rows):
                    raise RuntimeError(f"I2 CPU parity failed on {kind}: {pair_matches}/{span_matches}/{len(rows)}.")
                insight_parity[kind] = {
                    "samples": len(rows),
                    "pair_set_matches": pair_matches,
                    "span_matches": span_matches,
                    "reference_pairs": ref_pairs,
                }
            summary["parity"] = {
                "m4_samples": len(m4_rows),
                "max_abs_probability_difference": max_error,
                "argmax_matches": argmax_matches,
                "tolerance": args.tolerance,
                "insight": insight_parity,
            }

    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
