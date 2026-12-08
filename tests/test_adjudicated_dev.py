"""Keep Dev adjudication checks independent of local private files."""

import json
from hashlib import sha256

import pytest

from reviewtrust.data.adjudicated_dev import NAMES, verify_adjudicated_dev
from reviewtrust.data.errors import DataIntegrityError


def test_receipt_requires_all_three_exact_artifacts(tmp_path):
    folder = tmp_path / "annotations"
    folder.mkdir()
    receipt = tmp_path / "receipt.json"
    payload = b'{"fixture":true}\n'
    receipt.write_text(json.dumps({
        "subset": "dev",
        "outputs": {
            task: {"output": name, "output_sha256": sha256(payload).hexdigest(), "records": 1}
            for task, name in NAMES.items()
        },
    }), encoding="utf-8")
    (folder / "dev.SV2.jsonl").write_bytes(payload)
    with pytest.raises(FileNotFoundError, match="dev.adjudicated.jsonl"):
        verify_adjudicated_dev(tmp_path, receipt)
    for name in NAMES.values():
        (folder / name).write_bytes(payload)
    assert verify_adjudicated_dev(tmp_path, receipt) == dict.fromkeys(NAMES, payload)
    (folder / NAMES["match"]).write_bytes(b"[]")
    with pytest.raises(DataIntegrityError):
        verify_adjudicated_dev(tmp_path, receipt)
