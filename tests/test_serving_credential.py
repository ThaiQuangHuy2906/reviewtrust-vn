"""Exercise the release credential check with authored synthetic bytes."""

import hashlib
import io
import runpy
import tarfile
import zipfile
from pathlib import Path

CHECKER = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/check_serving_credential.py"))
BLOCK = CHECKER["BLOCK"]
contains_fingerprint = CHECKER["contains_fingerprint"]
scan_oci = CHECKER["scan_oci"]


def _tar(entries: dict[str, bytes], mode: str) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode=mode) as archive:
        for name, data in entries.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    return output.getvalue()


def test_check_detects_credential_across_read_boundary():
    token = b"hf_" + b"A" * 34
    fingerprint = hashlib.sha256(token).hexdigest()
    assert contains_fingerprint(io.BytesIO(b" " * (BLOCK - 10) + token + b"\0"), fingerprint)
    assert not contains_fingerprint(io.BytesIO(b"hf_" + b"B" * 34), fingerprint)


def test_check_detects_shadowed_bytecode_archives_and_metadata():
    marker = b"hf_" + b"Z" * 34
    sha = hashlib.sha256(marker).hexdigest()
    wheel = io.BytesIO()
    with zipfile.ZipFile(wheel, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("vendor/test.py", marker)
    original = _tar({"module.pyc": b"\0" + marker, "cache/test.whl": wheel.getvalue()}, "w:gz")
    whiteout = _tar({".wh.module.pyc": b"", "cache/.wh.test.whl": b""}, "w:gz")
    archive = _tar({"layer1": original, "layer2": whiteout, "config.json": marker}, "w:")
    assert scan_oci(io.BytesIO(archive), sha) == {"layers": 2, "layer_files": 4, "metadata_files": 1, "matches": 3}
    clean = _tar({"layer1": _tar({"module.pyc": b"clean"}, "w:gz"), "index.json": b"{}"}, "w:")
    assert scan_oci(io.BytesIO(clean), sha)["matches"] == 0
