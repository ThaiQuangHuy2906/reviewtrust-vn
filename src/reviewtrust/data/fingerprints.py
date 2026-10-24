"""Recorded SHA-256 fingerprints of every input artifact and helpers that verify them.

The values are copied from DATA_SPEC §2, §13, §14.2, §14.6, §15.6, §16.2 and the facts files in
``reproducibility/``; ``tests/test_fingerprints.py`` checks that the copies agree. A mismatch means the
artifact differs from the one the study is pinned to: stop and investigate (AGENTS rule 1). Never edit an
expected value to make a check pass.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path

from reviewtrust.data.errors import DataIntegrityError

VISPAM_REPO = "https://github.com/sonlam1102/vispamdetection"
VISPAM_COMMIT = "01a965c7dc67a1059153d2cfc26b681fc8b9cfb4"

VISPAM_ARCHIVES: Mapping[str, str] = {
    "vispamdetectionv2.zip": "e1d2f7a89000de7d7df005562d8bdc090d581c4c4d51ed58ab59899d3da6eb67",
    "full_meta_data.zip": "c2f6e3285cc9efe38ef8cbb9e3860eb7bdb027e4b64fec18f8974ebaa4554f01",
    "vispamdetection_dataset.zip": "8a996af1150dacef142587c118abc03d7fa54111bdc8cf60bfef6e38351a1e55",
}
"""Archives under ``dataset/`` of the author repository at ``VISPAM_COMMIT`` (DATA_SPEC §2)."""

BENCHMARK_MEMBER = "full_meta_data/preprocessed/{split}.csv"
BENCHMARK_FILES: Mapping[str, str] = {
    "train": "4513d5228fb24f49cf7153864846f9243224e3cc6f8f0625da617a698f0d32cc",
    "dev": "c2b7fe1f65dcd4c1777f7bda545938734e4fe2324e948f308a92e4d8eb5cea29",
    "test": "38a1bddb246d511098d98db798f79252e0d29e098be6be7b780e0e9ea66c38d1",
}
"""``P_bench`` CSV files inside ``full_meta_data.zip`` (DATA_SPEC §2, §5.1)."""

RAW_V2_FILES: Mapping[str, str] = {
    "train": "a1e4e6345a51056a53db09c4fa904a8485379f4fea68e7eda99a2da66ad98855",
    "dev": "41590b19b7fce166e67847007cd33c049b786d303221373b6c32896b7df9cf8b",
    "test": "9ad8343ba356d5140f0445f6502ac476b97fff25bfd36eae0515fe6728612f97",
}
"""``P_raw`` CSV files inside ``vispamdetectionv2.zip`` (DATA_SPEC §5.2; DATA_FACTS.json ``files``)."""

VISD4SA_REPO = "https://github.com/kimkim00/UIT-ViSD4SA"
VISD4SA_COMMIT = "0a503883101dd6ead3c55a4c4a3e382d35981c6a"
VISD4SA_FILES: Mapping[str, str] = {
    "train": "5c958ea9fea7ce200851d8e358596f98f423c6f80850e348772e820cda76c7a3",
    "dev": "b6c423509120eaa3e00e650c095fb8f05a55910e72cf6fdf3f7e502f1c5c12d0",
    "test": "81a4620c9551e6994cda0d55887ee8871e5733c9a62d31f240674050ba7d9e92",
}
"""``data/{split}.jsonl`` of UIT-ViSD4SA (DATA_SPEC §13.1; commit recorded in decisions.md D08)."""

VISFD_ARCHIVE = "d3c068814d23b11473c6bf774a81ffe1916b304501ac10e0c99fcd15f11a16a8"
"""``UIT-ViSFD.zip``: overlap check only, never training or evaluation (DATA_SPEC §13.3, AGENTS rule 6)."""

SAMPLE_MANIFESTS: Mapping[str, str] = {
    "viettrust_eval": "bfb250743c884a8e18efb4f195510c6b473b0f9d5e0c079555037874d6002c8d",
    "viettrust_swap": "48b279c0ec7e19e5819a410a7624424343b207490c5ad47e3a4f23236714db4f",
    "viettrust_anchor": "4a509cbc2147c6d81075ca5e8c1f6f0f9aa5ddfa944c91b24776796dfb9e78b3",
}
"""Byte-level SHA-256 of the private sample manifests (DATA_SPEC §14.2, §14.6, §16.2)."""

LIVE_DATASETS: Mapping[str, str] = {
    "v1": "3768cb000acb25c71bc18ff77d4be3545a64b248e45ebd56e2bc20cdb585684a",
    "v2": "ff2d770d6973ec8bdb343f8bb5d4fb140b8c71ff766bff9e79d5c9b0b2ad5506",  # empty by rule (D-33)
    "v3": "9aa6e75a248f4e93bb8f52fe44c942a29815090cfbdf081388cb122a7501893a",  # 4 products, 37 reviews (D-34)
}
"""Byte-level SHA-256 of each frozen VietTrust-Live version (DATA_SPEC §15.6). New versions are appended."""


VILEXNORM_REPO = "https://github.com/ngxtnhi/ViLexNorm"
VILEXNORM_COMMIT = "1070c6b9b00830fad278f48d9797df9ae1c942ac"
VILEXNORM_FILES: Mapping[str, str] = {
    "train": "616757088b9103d6f39ea2f790e9469bde5c39f13cfcf0f676aaf840916fc8b1",
    "dev": "c19c8334b903852ae0c549116a518ca8430a39b3042b6292a32b664dedd020d2",
    "test": "a631e9a346e9de6144d87e6388b3a037830b63adf176d2ade187381f07df85bb",
}
"""``data/{split}.csv`` of ViLexNorm (CC BY-NC-SA 4.0), downloaded 2026-10-24; source of the informal lexicon
only."""

VIOCD_REPO = "https://huggingface.co/datasets/tarudesu/ViOCD"
VIOCD_REVISION = "25e1851683ebc407d28e5a2d514b7ae0eadd4e4b"
VIOCD_FILES: Mapping[str, str] = {
    "train": "1aef356a7ca837cd8ff216ce25abf323dbf5606e1ffd111c0800e4ec5a0c372e",
    "val": "4dffb1a6efbe1a8ce1232cad750d3df4408c0077de5a2c9aa406e4186c05c652",
    "test": "785ff570dffa4369873617846029b32d16ee5cf68926073509cf09c1387cbca7",
}
"""``{split}.csv`` of ViOCD (research use only), downloaded 2026-10-24; audited, not used for training."""


def sha256_bytes(data: bytes) -> str:
    """SHA-256 hex digest of a byte string."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk_size: int = 1 << 20) -> str:
    """Streaming SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_digest(name: str, actual: str, expected: str) -> None:
    """Raise :class:`DataIntegrityError` naming the artifact when ``actual`` differs from ``expected``."""
    if actual != expected:
        raise DataIntegrityError(
            f"{name}: SHA-256 {actual} does not match the recorded {expected}. "
            "Stop, investigate the source and record the discrepancy in reproducibility/decisions.md; "
            "do not change the recorded value to make this pass."
        )


def verify_file(path: Path, expected: str, name: str | None = None) -> str:
    """Hash ``path``, compare with ``expected`` and return the digest; raise if the file is missing or
    differs."""
    path = Path(path)
    if not path.is_file():
        raise DataIntegrityError(f"{name or path.name}: file not found at {path}")
    actual = sha256_file(path)
    check_digest(name or path.name, actual, expected)
    return actual
