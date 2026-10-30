"""Canonical fingerprints; fold generation is deliberately not implemented here."""

import hashlib
import json


def canonical_sha256(obj: object) -> str:
    """Hash canonical UTF-8 JSON, as specified in IMPLEMENTATION_PLAN §4.1."""
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
