"""Pinned fingerprints for annotation inputs (DATA_SPEC sections 2 and 13)."""

import hashlib
from pathlib import Path
from zipfile import ZipFile

from reviewtrust.data.errors import DataIntegrityError

ARCHIVES: dict[str, str] = {
    "full_meta_data.zip": "c2f6e3285cc9efe38ef8cbb9e3860eb7bdb027e4b64fec18f8974ebaa4554f01",
    "vispamdetection_dataset.zip": "8a996af1150dacef142587c118abc03d7fa54111bdc8cf60bfef6e38351a1e55",
    "vispamdetectionv2.zip": "e1d2f7a89000de7d7df005562d8bdc090d581c4c4d51ed58ab59899d3da6eb67",
}

FILES: dict[str, str] = {
    "full_meta_data.zip:full_meta_data/preprocessed/dev.csv": "c2b7fe1f65dcd4c1777f7bda545938734e4fe2324e948f308a92e4d8eb5cea29",
    "full_meta_data.zip:full_meta_data/preprocessed/test.csv": "38a1bddb246d511098d98db798f79252e0d29e098be6be7b780e0e9ea66c38d1",
    "full_meta_data.zip:full_meta_data/preprocessed/train.csv": "4513d5228fb24f49cf7153864846f9243224e3cc6f8f0625da617a698f0d32cc",
    "vispamdetectionv2.zip:dev.csv": "41590b19b7fce166e67847007cd33c049b786d303221373b6c32896b7df9cf8b",
    "vispamdetectionv2.zip:test.csv": "9ad8343ba356d5140f0445f6502ac476b97fff25bfd36eae0515fe6728612f97",
    "vispamdetectionv2.zip:train.csv": "a1e4e6345a51056a53db09c4fa904a8485379f4fea68e7eda99a2da66ad98855",
}

UIT_FILES: dict[str, str] = {
    "data/dev.jsonl": "b6c423509120eaa3e00e650c095fb8f05a55910e72cf6fdf3f7e502f1c5c12d0",
    "data/test.jsonl": "81a4620c9551e6994cda0d55887ee8871e5733c9a62d31f240674050ba7d9e92",
    "data/train.jsonl": "5c958ea9fea7ce200851d8e358596f98f423c6f80850e348772e820cda76c7a3",
}

SAMPLE_HASHES: dict[str, str] = {
    "anchor": "4a509cbc2147c6d81075ca5e8c1f6f0f9aa5ddfa944c91b24776796dfb9e78b3",
    "eval": "bfb250743c884a8e18efb4f195510c6b473b0f9d5e0c079555037874d6002c8d",
    "swap": "48b279c0ec7e19e5819a410a7624424343b207490c5ad47e3a4f23236714db4f",
}


def verify_digest(content: bytes, expected: str) -> None:
    """Reject a mismatched byte fingerprint without disclosing private values."""
    if hashlib.sha256(content).hexdigest() != expected:
        raise DataIntegrityError("Input fingerprint does not match the specification.")


def verify_corpora(data_dir: Path) -> None:
    """Check archives and file bytes before any annotation input is parsed."""
    source = data_dir / "raw" / "vispamdetection" / "dataset"
    for name, expected in ARCHIVES.items():
        with (source / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise DataIntegrityError("Archive fingerprint does not match.")
    for name, expected in FILES.items():
        archive, member = name.split(":", 1)
        with ZipFile(source / archive) as zipped:
            verify_digest(zipped.read(member), expected)
    for name, expected in UIT_FILES.items():
        with (data_dir / "raw" / "UIT-ViSD4SA" / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise DataIntegrityError("UIT file fingerprint does not match.")
