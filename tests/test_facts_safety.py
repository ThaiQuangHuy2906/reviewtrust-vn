"""Historical facts CLIs must reject unsafe paths and inputs before parsing."""

import runpy
import sys

import pytest

from reviewtrust.data.errors import DataIntegrityError, FrozenArtifactError
from reviewtrust.insight.lexicon import Lexicon, apply_i0


@pytest.mark.parametrize("script", ["data_facts", "insight_data_facts"])
def test_bad_source_fingerprint_stops_before_parse(tmp_path, monkeypatch, script):
    source = tmp_path / "source"
    (source / "dataset").mkdir(parents=True)
    for name in ("full_meta_data.zip", "vispamdetectionv2.zip", "vispamdetection_dataset.zip"):
        (source / "dataset" / name).write_bytes(b"not an archive")
    (source / "data").mkdir()
    (source / "data/train.jsonl").write_bytes(b"private-invalid-json")
    (source / "data/dev.jsonl").write_bytes(b"private-invalid-json")
    (source / "data/test.jsonl").write_bytes(b"private-invalid-json")
    output = tmp_path / "new/facts.json"
    monkeypatch.setattr(sys, "argv", [script, str(source), str(output)])
    with pytest.raises(DataIntegrityError):
        runpy.run_path(f"scripts/{script}.py", run_name="__main__")
    assert not output.parent.exists()


@pytest.mark.parametrize("flag", [None, "--eval-manifest", "--swap-manifest", "--anchor-manifest"])
def test_existing_output_prevents_any_source_read(tmp_path, monkeypatch, flag):
    preserved = tmp_path / "existing.json"
    preserved.write_bytes(b"frozen")
    output = preserved if flag is None else tmp_path / "new/facts.json"
    args = ["facts", str(tmp_path / "missing-source"), str(output)]
    if flag:
        args += ["--vispam", str(tmp_path / "missing-vispam"), flag, str(preserved)]
    monkeypatch.setattr(sys, "argv", args)
    with pytest.raises(FrozenArtifactError):
        runpy.run_path("scripts/insight_data_facts.py", run_name="__main__")
    assert preserved.read_bytes() == b"frozen"
    assert not (tmp_path / "new").exists()


@pytest.mark.parametrize("text,polarity", [("pin tot tot", "POSITIVE"), ("pin te", "NEGATIVE"), ("pin", "NEUTRAL")])
def test_i0_rule_score_is_one_without_changing_polarity_or_evidence(text, polarity):
    lexicon = Lexicon(aspects={"BATTERY": {"pin"}}, polarities={"tot": 1, "te": -1})
    pairs = apply_i0(lexicon, text, segment_clause=lambda value: value)
    assert [(p.pair, p.raw_start, p.raw_end) for p in pairs] == [(f"BATTERY#{polarity}", 0, len(text))]
    assert pairs[0].score == 1.0


def test_destinations_and_exclusive_write(tmp_path):
    from reviewtrust.data.facts_safety import preflight_facts
    from reviewtrust.data.storage import write_once

    path = tmp_path / "fresh"
    for paths in ([path, path / ".." / "fresh"], [path, path / "nested"]):
        with pytest.raises(FrozenArtifactError):
            preflight_facts(paths)
    preflight_facts([path])
    path.write_bytes(b"created after preflight")
    with pytest.raises(FrozenArtifactError):
        write_once(path, b"replacement")
    assert path.read_bytes() == b"created after preflight"


def test_all_optional_inputs_verified_before_records(tmp_path, monkeypatch):
    import reviewtrust.data.facts_safety as safety

    calls = []
    monkeypatch.setattr(safety, "verify_fingerprints", lambda p: calls.append("vispam"))
    monkeypatch.setattr(safety, "verify_visd4sa", lambda p: calls.append("uit"))
    bad_zip = tmp_path / "bad.zip"
    bad_zip.write_bytes(b"invalid")
    with pytest.raises(DataIntegrityError):
        safety.preflight_facts([tmp_path / "new"], vispam=tmp_path, uit=tmp_path, visfd=bad_zip)
    assert calls == ["vispam", "uit"]
    assert not (tmp_path / "new").exists()
