"""Check an OCI archive for a known credential fingerprint without reporting its value."""

import argparse
import hashlib
import io
import json
import re
import sys
import tarfile
import zipfile
from typing import BinaryIO

TOKEN = re.compile(rb"hf_[A-Za-z0-9]{30,120}")
BLOCK = 1024 * 1024
ARCHIVES = (".jar", ".zip", ".whl", ".npz")


def contains_fingerprint(stream: BinaryIO, fingerprint: str) -> bool:
    """Check source and binary bytes, including matches spanning read boundaries."""
    tail = b""
    found = False
    while chunk := stream.read(BLOCK):
        window = tail + chunk
        found |= any(
            hashlib.sha256(match.group()).hexdigest() == fingerprint for match in TOKEN.finditer(window)
        )
        tail = window[-256:]
    return found


def scan_file(stream: BinaryIO, name: str, fingerprint: str) -> bool:
    """Open known package archives as well as checking their outer bytes."""
    if not name.lower().endswith(ARCHIVES):
        return contains_fingerprint(stream, fingerprint)
    payload = stream.read()
    found = contains_fingerprint(io.BytesIO(payload), fingerprint)
    if not zipfile.is_zipfile(io.BytesIO(payload)):
        return found
    with zipfile.ZipFile(io.BytesIO(payload)) as package:
        for entry in package.infolist():
            if not entry.is_dir():
                with package.open(entry) as item:
                    found |= scan_file(item, entry.filename, fingerprint)
    return found


def scan_layer(stream: BinaryIO, fingerprint: str) -> tuple[int, int]:
    """Inspect every file within a layer, including files shadowed by later layers."""
    checked = hits = 0
    with tarfile.open(fileobj=stream, mode="r|*") as layer:
        for member in layer:
            content = layer.extractfile(member) if member.isfile() else None
            if content is not None:
                with content:
                    hits += scan_file(content, member.name, fingerprint)
                checked += 1
    return checked, hits


def scan_oci(stream: BinaryIO, fingerprint: str) -> dict[str, int]:
    """Check local OCI layer tarballs and image metadata from docker image save."""
    totals = {"layers": 0, "layer_files": 0, "metadata_files": 0, "matches": 0}
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for entry in archive:
            content = archive.extractfile(entry) if entry.isfile() else None
            if content is None:
                continue
            with content:
                prefix = content.peek(512)
                if prefix.startswith(b"\x1f\x8b") or prefix[257:262] == b"ustar":
                    checked, hits = scan_layer(content, fingerprint)
                    totals["layers"] += 1
                    totals["layer_files"] += checked
                    totals["matches"] += hits
                else:
                    totals["metadata_files"] += 1
                    totals["matches"] += contains_fingerprint(content, fingerprint)
    if not totals["layers"] or not totals["metadata_files"]:
        raise ValueError("Expected an OCI archive with layers and metadata.")
    return totals


def main() -> int:
    """Accept a fingerprint and an OCI archive from standard input."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha256", required=True, help="SHA-256 of the credential, never its value.")
    arg = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{64}", arg.sha256):
        parser.error("Use a lowercase SHA-256.")
    try:
        result = scan_oci(sys.stdin.buffer, arg.sha256)
    except (OSError, RuntimeError, ValueError, tarfile.TarError, zipfile.BadZipFile) as error:
        print(f"OCI credential check incomplete: {type(error).__name__}", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return int(result["matches"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
