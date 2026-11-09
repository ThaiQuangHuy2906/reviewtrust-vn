"""Cache integrity and JVM boundary tests with self-written text."""

import hashlib
import json
import os
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from reviewtrust.data.errors import DataIntegrityError, FrozenArtifactError
from reviewtrust.text import presegment as builder
from reviewtrust.text import segment as module
from reviewtrust.text.normalize import project_light_v2, tone_normalize
from reviewtrust.text.segment import (
    DEFAULT_CONFIG,
    CachedSegmenter,
    SegmentedRow,
    Segmenter,
    load_segmenter_config,
    resource_metadata,
    write_segmented_cache,
)
from reviewtrust.text.units import prepare_text


def test_cache_roundtrip_missing_keys_and_no_java(tmp_path):
    path = tmp_path / "synthetic.parquet"
    rows = [SegmentedRow("synthetic:0", "Pin_sạc tốt .", "Pin_sạc bền ."), SegmentedRow("synthetic:1", "")]
    digest = write_segmented_cache(path, rows, {"synthetic": "0" * 64})
    cache = CachedSegmenter(path, expected_sha256=digest)
    assert len(cache) == 2
    assert cache.segment("synthetic:0") == "Pin_sạc tốt ."
    assert cache.segment("synthetic:0", "description") == "Pin_sạc bền ."
    assert cache.segment("synthetic:1") == ""
    assert cache.metadata["resources"]["preprocess_version"] == "project_light_v2"
    for key, field in (("missing-private-key", "review"), ("synthetic:1", "description")):
        with pytest.raises(KeyError) as error:
            cache.segment(key, field)
        assert key not in str(error.value)
    with pytest.raises(FileExistsError):
        write_segmented_cache(path, rows, {})
    path.write_bytes(path.read_bytes() + b"corrupt")
    with pytest.raises(DataIntegrityError):
        CachedSegmenter(path, expected_sha256=digest)


def test_cache_rejects_old_identity_duplicate_keys_and_missing_metadata(tmp_path):
    path = tmp_path / "invalid.parquet"
    for kind in ("v1", "missing", "duplicate", "wrong-resources", "old-bridge"):
        rows = [{"row_id": "s:0", "review_segmented": "Máy tốt", "description_segmented": None}]
        meta = {
            "cache_version": "segmented_v2",
            "resources": resource_metadata(load_segmenter_config()),
            "source_hashes": {},
            "rows": 1,
        }
        if kind == "v1":
            meta["cache_version"] = "segmented_v1"
        if kind == "wrong-resources":
            meta["resources"]["commit"] = "changed"
        if kind == "old-bridge":
            meta["resources"]["version"] = "segmenter_v1"
            meta["resources"].pop("bridge_version")
        if kind == "duplicate":
            rows *= 2
            meta["rows"] = 2
        table = pa.Table.from_pylist(rows)
        if kind != "missing":
            table = table.replace_schema_metadata({b"viettrust.segmented_v2": json.dumps(meta).encode()})
        pq.write_table(table, path)
        with pytest.raises(ValueError):
            CachedSegmenter(path, expected_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(ValueError):
        write_segmented_cache(tmp_path / "duplicate.parquet", [SegmentedRow("x", "a")] * 2, {})


@pytest.fixture
def fake_resources(tmp_path, monkeypatch):
    config = load_segmenter_config()
    root = tmp_path / "resource path"
    for name in config["files"]:
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"synthetic model")
        config["files"][name] = hashlib.sha256(file.read_bytes()).hexdigest()
    config_path = tmp_path / "segmenter.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    monkeypatch.setattr(module, "_MODEL", None)
    monkeypatch.setattr(module, "_MODEL_ID", None)
    monkeypatch.setattr(module.importlib.metadata, "version", lambda name: "0.1.4")
    return root, config_path


def test_segmenter_restores_cwd_on_success_and_failure(fake_resources, monkeypatch):
    root, config_path = fake_resources
    before = Path.cwd()
    calls = []

    class FakeJava:
        javaclass_String = staticmethod(lambda *args: None)

        def __init__(self, *, annotators, save_dir, max_heap_size):
            assert annotators == ["wseg"] and Path(save_dir).is_absolute()
            calls.append(save_dir)
            os.chdir(save_dir)

        def word_segment(self, text):
            return ["Máy tốt .", "Pin bền ."]

    monkeypatch.setitem(sys.modules, "py_vncorenlp", SimpleNamespace(VnCoreNLP=FakeJava))
    first = Segmenter(config_path, resource_dir=root)
    second = Segmenter(config_path, resource_dir=root)
    assert Path.cwd() == before and len(calls) == 1
    assert first.segment("Câu tự viết") == second.segment("Câu tự viết") == "Máy tốt . Pin bền ."
    monkeypatch.setattr(module, "_MODEL", None)

    def failing(**kwargs):
        os.chdir(kwargs["save_dir"])
        raise RuntimeError("private-text-must-not-escape")

    monkeypatch.setitem(sys.modules, "py_vncorenlp", SimpleNamespace(VnCoreNLP=failing))
    with pytest.raises(RuntimeError, match="initialization failed") as error:
        Segmenter(config_path, resource_dir=root)
    assert "private-text" not in str(error.value)
    assert Path.cwd() == before


def test_segmenter_serializes_calls_and_redacts_failures(fake_resources, monkeypatch):
    root, config_path = fake_resources
    activity_lock = threading.Lock()
    active = 0
    maximum = 0

    class FakeJava:
        javaclass_String = staticmethod(lambda *args: None)

        def __init__(self, **kwargs):
            pass

        def word_segment(self, text):
            nonlocal active, maximum
            if text == "synthetic failure":
                raise ValueError(text)
            with activity_lock:
                active += 1
                maximum = max(maximum, active)
            time.sleep(0.005)
            with activity_lock:
                active -= 1
            return [text]

    monkeypatch.setitem(sys.modules, "py_vncorenlp", SimpleNamespace(VnCoreNLP=FakeJava))
    segmenter = Segmenter(config_path, resource_dir=root)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(segmenter.segment, ["Câu tự viết"] * 8)) == ["Câu tự viết"] * 8
    assert maximum == 1
    with pytest.raises(RuntimeError) as error:
        segmenter.segment("synthetic failure")
    assert "synthetic failure" not in str(error.value)


def test_segmenter_checks_hash_before_java(fake_resources, monkeypatch):
    root, config_path = fake_resources
    (root / "VnCoreNLP-1.2.jar").write_bytes(b"wrong")
    with pytest.raises(DataIntegrityError):
        Segmenter(config_path, resource_dir=root)


@pytest.mark.parametrize(
    "mutation", ["missing-model", "bad-digest", "wrong-order", "missing-tone", "bad-cache"]
)
def test_configuration_rejects_incomplete_or_misleading_identity(tmp_path, mutation):
    config = load_segmenter_config()
    if mutation == "missing-model":
        config["files"].pop("models/wordsegmenter/vi-vocab")
    elif mutation == "bad-digest":
        config["files"]["VnCoreNLP-1.2.jar"] = "not-a-sha256"
    elif mutation == "wrong-order":
        config["transform_order"].reverse()
    elif mutation == "missing-tone":
        config["tone"] = None
    else:
        config["cache"] = None
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported segmenter configuration"):
        load_segmenter_config(path)


def test_tone_table_changes_cannot_reuse_stale_bytes(tmp_path):
    path = tmp_path / "tone.yaml"
    first = b"version: tone_v1\nreplacements: {before: first}\n"
    second = b"version: tone_v1\nreplacements: {before: second}\n"
    path.write_bytes(first)
    digest = hashlib.sha256(first).hexdigest()
    assert tone_normalize("before", table_path=path, expected_sha256=digest) == "first"
    path.write_bytes(second)
    with pytest.raises(DataIntegrityError):
        tone_normalize("before", table_path=path, expected_sha256=digest)
    assert tone_normalize("before", table_path=path) == "second"


def test_pipeline_uses_segmenters_verified_tone_path(fake_resources, monkeypatch, tmp_path):
    root, config_path = fake_resources
    # An alternate table path is synthetic. It tests wiring, not a new project profile.
    table = tmp_path / "alternate-tone.yaml"
    table.write_text("version: tone_v1\nreplacements: {original: normalized}\n", encoding="utf-8")
    config = load_segmenter_config(config_path)
    config["tone"]["path"] = str(table)
    config["tone"]["sha256"] = hashlib.sha256(table.read_bytes()).hexdigest()
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    class FakeJava:
        javaclass_String = staticmethod(lambda *args: None)

        def __init__(self, **kwargs):
            pass

        def word_segment(self, text):
            return [text]

    monkeypatch.setitem(sys.modules, "py_vncorenlp", SimpleNamespace(VnCoreNLP=FakeJava))
    segmenter = Segmenter(config_path, resource_dir=root)
    assert prepare_text("original", "phobert", segmenter) == "normalized"
    assert prepare_text("original", "visobert", segmenter) == "original"
    table.write_text("version: tone_v1\nreplacements: {original: tampered}\n", encoding="utf-8")
    with pytest.raises(DataIntegrityError):
        prepare_text("original", "phobert", segmenter)


def test_cache_builder_obeys_split_scope_and_verified_tone_method(tmp_path, monkeypatch):
    import pandas as pd

    corpus = tmp_path / "corpus"
    uit = corpus / "raw/UIT-ViSD4SA/data"
    uit.mkdir(parents=True)
    for split, count in (("train", 7785), ("dev", 1112)):
        (uit / f"{split}.jsonl").write_text('{"text":"original"}\n' * count, encoding="utf-8")
    events = []

    def verify(path):
        assert path == corpus
        events.append("verified")

    def load(root, splits, *, with_labels):
        assert events[0] == "verified"
        assert splits == ("train",) and with_labels is False
        return pd.DataFrame(
            {
                "row_id": [f"train:{i}" for i in range(14284)],
                "review_text": ["original"] * 14284,
                "product_description": ["description"] * 14284,
            }
        )

    class FakeSegmenter:
        def __init__(self, config_path):
            assert events == ["verified"]

        def normalize_tone(self, text):
            return text.replace("original", "normalized")

        def segment(self, text):
            events.append(text)
            return text

    monkeypatch.setattr(builder.fingerprints, "verify_corpora", verify)
    monkeypatch.setattr(builder, "load_benchmark", load)
    monkeypatch.setattr(builder, "Segmenter", FakeSegmenter)
    path = tmp_path / "synthetic.parquet"
    result = builder.build_d05_cache(corpus, path)
    cache = CachedSegmenter(path, expected_sha256=result["cache_sha256"])
    assert result["rows_by_split"] == {"vispam:train": 14284, "uit:train": 7785, "uit:dev": 1112}
    assert len(cache) == 23181
    assert cache.segment("train:14283") == cache.segment("uit:dev:1111") == "normalized"
    assert cache.segment("train:0", "description") == "description"
    assert events == ["verified", "normalized", "description"]
    for key in ("dev:0", "test:0", "uit:test:0"):
        with pytest.raises(KeyError):
            cache.segment(key)


def test_relocated_config_resolves_resources_outside_installed_package(fake_resources, monkeypatch, tmp_path):
    root, config_path = fake_resources
    artifact = tmp_path / "portable"
    target_config = artifact / "configs/text/segmenter.yaml"
    target_config.parent.mkdir(parents=True)
    target_config.write_bytes(config_path.read_bytes())
    shutil.copytree(root, artifact / "models/vncorenlp")
    original_tone = DEFAULT_CONFIG.parent / "tone_v1.yaml"
    (target_config.parent / "tone_v1.yaml").write_bytes(original_tone.read_bytes())
    monkeypatch.setattr(module, "_ROOT", tmp_path / "site-packages")
    expected_source = artifact / "models/vncorenlp"

    class FakeJava:
        javaclass_String = staticmethod(lambda *args: None)

        def __init__(self, *, save_dir, **kwargs):
            java_resources = Path(save_dir)
            if java_resources != expected_source:
                assert save_dir.isascii() and " " not in save_dir
            for name in (
                "VnCoreNLP-1.2.jar",
                "models/wordsegmenter/vi-vocab",
                "models/wordsegmenter/wordsegmenter.rdr",
            ):
                assert (java_resources / name).read_bytes() == (expected_source / name).read_bytes()

        def word_segment(self, text):
            return [text]

    monkeypatch.setitem(sys.modules, "py_vncorenlp", SimpleNamespace(VnCoreNLP=FakeJava))
    # All files exist with matching hashes; no network request is needed.
    module.download_resources(target_config)
    segmenter = Segmenter(target_config)
    assert segmenter.resource_dir == expected_source
    assert segmenter.tone_table_path == target_config.parent / "tone_v1.yaml"
    assert prepare_text("hòa", "phobert", segmenter) == "hoà"


@pytest.mark.java
def test_real_segmenter_cache_parity_and_cwd(tmp_path):
    config = load_segmenter_config()
    root = DEFAULT_CONFIG.parents[2] / config["resource_dir"]
    if not shutil.which("java") or not all((root / name).is_file() for name in config["files"]):
        pytest.skip("Java or pinned wseg resources are unavailable.")
    before = Path.cwd()
    segmenter = Segmenter()
    assert Path.cwd() == before
    samples = [
        "Điện thoại có màn hình đẹp.",
        "Pin &amp; sa\u0323c tốt nhưng máy hơi nặng.",
        "👩‍💻 Máy mới!",
        "",
    ]
    expected = [segmenter.segment(tone_normalize(project_light_v2(text))) for text in samples]
    assert "điện_thoại" in expected[0].lower() and "màn_hình" in expected[0]
    assert "👩" in expected[2] and "💻" in expected[2] and "\u200d" in expected[2]
    rows = [SegmentedRow(f"synthetic:{i}", value) for i, value in enumerate(expected)]
    path = tmp_path / "real-java.parquet"
    digest = write_segmented_cache(path, rows, {"synthetic": "0" * 64})
    cache = CachedSegmenter(path, expected_sha256=digest)
    assert [cache.segment(f"synthetic:{i}") for i in range(len(samples))] == expected
    assert Path.cwd() == before
    with pytest.raises(KeyError):
        cache.segment("missing")
    with pytest.raises(FrozenArtifactError):
        # No sidecar exists at this deliberately occupied path.
        occupied = tmp_path / "occupied.parquet"
        occupied.write_bytes(b"existing")
        write_segmented_cache(occupied, rows, {})


@pytest.mark.java
def test_real_segmenter_preserves_supplementary_unicode():
    config = load_segmenter_config()
    root = DEFAULT_CONFIG.parents[2] / config["resource_dir"]
    if not shutil.which("java") or not all((root / name).is_file() for name in config["files"]):
        pytest.skip("Java or pinned wseg resources are unavailable.")
    segmenter = Segmenter()
    for raw in ("👩‍💻", "👩‍👩‍👧‍👦", "😀 😃", "𝄞 𠀀", "Pin tốt 👩‍💻!"):
        prepared = prepare_text(raw, "phobert", segmenter)
        assert [c for c in prepared if ord(c) > 0xFFFF] == [c for c in raw if ord(c) > 0xFFFF]
        assert prepared.count("\u200d") == raw.count("\u200d")
