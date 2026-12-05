"""N06 builds the frozen B* description cache after verifying the N03 selection."""

import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
import yaml

from reviewtrust.data.storage import json_bytes
from reviewtrust.training import description_cache

CONFIG = Path("configs/description_cache_v1.yaml")
ROWS = 18


def write_n03(root: Path, *, b_star: str = "phobert") -> tuple[Path, str]:
    directory = root / "n03"
    directory.mkdir(parents=True, exist_ok=True)
    payload = json_bytes({"version": "backbone_screen_v1", "status": "complete", "B_star": b_star})
    (directory / "summary.json").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    (directory / "summary.sha256").write_text(digest + "\n")
    return directory, digest


def write_config(tmp_path: Path, n03: tuple[Path, str], **changes) -> Path:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    document.update(
        row_reference_dir=str(n03[0]), row_reference_summary_sha256=n03[1],
        backbones_config=str(Path("configs/backbones.yaml").resolve()),
        segmenter_config=str(Path("configs/text/segmenter.yaml").resolve()),
    )
    document.update(changes)
    path = tmp_path / "configs" / "cache.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def install(tmp_path, monkeypatch, *, b_star: str = "phobert"):
    import torch
    from test_neural import FakeTokenizer
    from test_neural_runner import synthetic_frame

    frame = synthetic_frame()
    calls = []
    monkeypatch.setattr(description_cache, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(description_cache, "prepared_train", lambda *a, **k: frame.copy())
    monkeypatch.setattr(description_cache, "pinned_tokenizer", lambda *a, **k: (FakeTokenizer(), {"synthetic": "x"}))

    def cache(rows, data, directory, adapter, spec, cfg, segmenter, device):
        calls.append(directory)
        manifest = directory / description_cache.CACHE_MANIFEST
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({"embeddings.npy": "0" * 64}))
        vectors = {row: np.zeros((1, 768), dtype=np.float32) for row in rows["row_id"]}
        return vectors, {"unique_descriptions": 1, "encoded_windows": 1, "setup_seconds": 2.0,
                         "temporary_for_timing": True}

    monkeypatch.setattr(description_cache, "_description_cache", cache)
    data = tmp_path / "data"
    (data / "interim").mkdir(parents=True)
    (data / "interim/segmented_v2.parquet").write_bytes(b"synthetic verified cache")
    config = write_config(tmp_path, write_n03(tmp_path, b_star=b_star))
    return config, data, calls


def test_plan_never_loads_data_or_model(monkeypatch):
    monkeypatch.setattr(description_cache, "prepared_train", lambda *a, **k: pytest.fail("No data in plan"))
    plan = description_cache.cache_plan(CONFIG)
    assert plan["backbone"] == "phobert" and plan["window_policy"] == {"L": 254, "K": 4, "index_rounding": "half_up"}
    assert plan["fits_started"] == 0 and plan["held_out_used"] is False


@pytest.mark.parametrize("change", [
    {"backbone": "visobert"}, {"version": "description_cache_v2"}, {"row_reference_summary_sha256": "abc"},
    {"local_files_only": "no"}, {"device": "cpu"}, {"row_reference_dir": " "},
])
def test_config_rejects_a_changed_recipe(tmp_path, change):
    with pytest.raises(ValueError):
        description_cache.load_cache_config(write_config(tmp_path, (tmp_path, "0" * 64), **change))


def test_n03_hash_mismatch_stops_before_corpus_access(tmp_path, monkeypatch):
    config, data, calls = install(tmp_path, monkeypatch)
    monkeypatch.setattr(description_cache, "prepared_train", lambda *a, **k: pytest.fail("No corpus first"))
    document = yaml.safe_load(config.read_text(encoding="utf-8"))
    document["row_reference_summary_sha256"] = "f" * 64
    config.write_text(yaml.safe_dump(document), encoding="utf-8")
    with pytest.raises(ValueError, match="N03"):
        description_cache.build_description_cache(config, data, tmp_path / "run")
    assert calls == []


def test_a_different_b_star_stops_before_corpus_access(tmp_path, monkeypatch):
    config, data, calls = install(tmp_path, monkeypatch, b_star="visobert")
    monkeypatch.setattr(description_cache, "prepared_train", lambda *a, **k: pytest.fail("No corpus first"))
    with pytest.raises(ValueError, match="B\\*"):
        description_cache.build_description_cache(config, data, tmp_path / "run")
    assert calls == []


def test_summary_records_eligibility_and_resumes_without_encoding(tmp_path, monkeypatch):
    config, data, calls = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    summary = description_cache.build_description_cache(config, data, output)
    assert summary["status"] == "complete" and summary["task"] == "N06"
    assert summary["train_rows"] == ROWS and summary["context_eligible_rows"] == ROWS
    assert summary["m4_e_required"] is False and summary["held_out_used"] is False
    assert set(summary["code_identity"]) == {"code_commit", "code_dirty"}
    assert "temporary_for_timing" not in summary and "setup_seconds" not in summary
    manifest = output / description_cache.CACHE_MANIFEST
    assert summary["cache_manifest_sha256"] == sha256(manifest.read_bytes()).hexdigest()
    assert "train:0" not in json.dumps(summary)
    assert description_cache.build_description_cache(config, data, output) == summary
    assert len(calls) == 1


def test_unrelated_output_directory_is_refused(tmp_path, monkeypatch):
    config, data, calls = install(tmp_path, monkeypatch)
    output = tmp_path / "busy"
    output.mkdir()
    (output / "keep.txt").write_text("unrelated")
    with pytest.raises(ValueError, match="output"):
        description_cache.build_description_cache(config, data, output)
    assert calls == [] and (output / "keep.txt").read_text() == "unrelated"


def test_changed_cache_manifest_is_rejected_on_resume(tmp_path, monkeypatch):
    config, data, _ = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    description_cache.build_description_cache(config, data, output)
    (output / description_cache.CACHE_MANIFEST).write_text("{}")
    with pytest.raises(ValueError, match="differs"):
        description_cache.build_description_cache(config, data, output)
