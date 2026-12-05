"""Kaggle orchestration with synthetic frames and local tiny model resources."""

import ast
import hashlib
import io
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest
import yaml


@pytest.fixture
def kaggle_transport(tmp_path, monkeypatch):
    from reviewtrust.data import fingerprints
    from reviewtrust.training import kaggle

    payloads = {}
    members = {}
    for name in kaggle.ARCHIVES:
        buffer = io.BytesIO()
        content = f"synthetic fixture {name}".encode()
        with ZipFile(buffer, "w") as zipped:
            zipped.writestr("fixture.txt", content)
        payloads[name] = buffer.getvalue()
        members[f"{name}:fixture.txt"] = hashlib.sha256(content).hexdigest()
    hashes = {name: hashlib.sha256(payload).hexdigest() for name, payload in payloads.items()}
    uit = {name: hashlib.sha256(b"{}\n").hexdigest() for name in kaggle.UIT_FILES}
    for module in (fingerprints, kaggle):
        monkeypatch.setattr(module, "ARCHIVES", hashes)
        monkeypatch.setattr(module, "UIT_FILES", uit)
    monkeypatch.setattr(fingerprints, "FILES", members)
    attached = tmp_path / "input"
    for name in uit:
        path = attached / "raw/UIT-ViSD4SA" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"{}\n")
    for name in [
        *(f"manifests/{name}.json" for name in kaggle.FOLD_HASHES),
        "interim/segmented_v2.parquet", "interim/segmented_v2.parquet.sha256",
    ]:
        path = attached / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic registered input")
    source = attached / "raw/vispamdetection/dataset"
    source.mkdir(parents=True)
    for name, payload in payloads.items():
        (source / name).write_bytes(payload)
    return kaggle, attached, payloads


def test_kaggle_complete_input_is_verified_without_download(kaggle_transport, tmp_path, monkeypatch):
    kaggle, attached, _ = kaggle_transport
    monkeypatch.setattr(kaggle, "urlopen", lambda *a, **k: pytest.fail("Unexpected download"))
    assert kaggle.prepare_kaggle_data(attached, directory=tmp_path / "runtime") == attached
    assert not (tmp_path / "runtime").exists()


def test_kaggle_restores_original_bytes_and_resumes_without_download(kaggle_transport, tmp_path, monkeypatch):
    kaggle, attached, payloads = kaggle_transport
    source = attached / "raw/vispamdetection/dataset"
    for name in payloads:
        (source / name).unlink()
        (source / name.removesuffix(".zip")).mkdir()
    (attached / "unregistered-private-file").write_bytes(b"do not copy")
    calls = []

    def fetch(url, timeout):
        calls.append(url)
        assert "01a965c7dc67a1059153d2cfc26b681fc8b9cfb4/dataset/" in url
        return io.BytesIO(payloads[url.rsplit("/", 1)[1]])

    monkeypatch.setattr(kaggle, "urlopen", fetch)
    runtime = kaggle.prepare_kaggle_data(attached, directory=tmp_path / "runtime")
    assert len(calls) == 3
    assert kaggle.prepare_kaggle_data(attached, directory=runtime) == runtime
    assert len(calls) == 3
    assert not (runtime / "unregistered-private-file").exists()
    for name, payload in payloads.items():
        assert (runtime / "raw/vispamdetection/dataset" / name).read_bytes() == payload
    from reviewtrust.data.fingerprints import verify_corpora

    verify_corpora(runtime)


@pytest.mark.parametrize("corruption", ["download", "attached", "runtime"])
def test_kaggle_rejects_archive_corruption(kaggle_transport, tmp_path, monkeypatch, corruption):
    from reviewtrust.data.errors import DataIntegrityError

    kaggle, attached, payloads = kaggle_transport
    names = list(payloads)
    source = attached / "raw/vispamdetection/dataset"
    for name in names:
        (source / name).unlink()
    monkeypatch.setattr(
        kaggle, "urlopen",
        lambda url, **kw: io.BytesIO(b"corrupt" if corruption == "download" else payloads[url.rsplit("/", 1)[1]]),
    )
    runtime = tmp_path / "runtime"
    if corruption == "attached":
        (source / names[0]).write_bytes(b"corrupt")
    elif corruption == "runtime":
        kaggle.prepare_kaggle_data(attached, directory=runtime)
        (runtime / "raw/vispamdetection/dataset" / names[0]).write_bytes(b"corrupt")
    with pytest.raises(DataIntegrityError, match="fingerprint"):
        kaggle.prepare_kaggle_data(attached, directory=runtime)
    if corruption == "download":
        assert not (runtime / "raw/vispamdetection/dataset" / names[0]).exists()


def test_kaggle_rejects_conflicting_runtime_input(kaggle_transport, tmp_path, monkeypatch):
    from reviewtrust.data.errors import DataIntegrityError

    kaggle, attached, payloads = kaggle_transport
    for name in payloads:
        (attached / "raw/vispamdetection/dataset" / name).unlink()
    runtime = tmp_path / "runtime"
    path = runtime / "interim/segmented_v2.parquet"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"conflicting bytes")
    monkeypatch.setattr(kaggle, "urlopen", lambda *a, **kw: pytest.fail("Unexpected download"))
    with pytest.raises(DataIntegrityError, match="runtime input"):
        kaggle.prepare_kaggle_data(attached, directory=runtime)


def test_kaggle_rejects_missing_registered_file(kaggle_transport, tmp_path, monkeypatch):
    kaggle, attached, _ = kaggle_transport
    (attached / "interim/segmented_v2.parquet.sha256").unlink()
    monkeypatch.setattr(kaggle, "urlopen", lambda *a, **kw: pytest.fail("Unexpected download"))
    with pytest.raises(FileNotFoundError, match="registered"):
        kaggle.prepare_kaggle_data(attached, directory=tmp_path / "runtime")


def _notebook_startup(tmp_path, monkeypatch, installs):
    import sys

    torch = pytest.importorskip("torch")
    from reviewtrust.training import kaggle

    notebook = json.loads(Path("notebooks/kaggle_reviewguard_cv.ipynb").read_text(encoding="utf-8"))

    def mounted_path(value):
        value = str(value)
        if value.startswith("/kaggle/input"):
            return tmp_path / value.removeprefix("/kaggle/input").lstrip("/")
        return Path(value)

    monkeypatch.setattr(subprocess, "run", lambda args, **kwargs: installs.append(args))
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(kaggle, "prepare_kaggle_data", lambda data: data)
    namespace = {
        "Path": mounted_path,
        "sys": SimpleNamespace(executable=sys.executable, modules={"reviewtrust.old": object()}),
    }
    for index in (2, 5):
        tree = ast.parse("".join(notebook["cells"][index]["source"]))
        tree.body = [
            node for node in tree.body
            if not (isinstance(node, ast.ImportFrom) and node.module == "pathlib")
            and not (isinstance(node, ast.Import) and any(alias.name == "sys" for alias in node.names))
        ]
        # Repository-owned startup cells only; package installation is mocked.
        exec(compile(tree, "kaggle-startup-cell", "exec"), namespace)  # noqa: S102
    return namespace


def _mounted_bundles(tmp_path, code, data):
    for name in code:
        root = tmp_path / name
        (root / "configs").mkdir(parents=True)
        (root / "configs/neural_smoke_v1.yaml").touch()
        (root / "requirements-kaggle.txt").touch()
        (root / "reviewtrust-4.2.0-py3-none-any.whl").touch()
    for name in data:
        root = tmp_path / name
        for folder in ("raw", "manifests", "interim"):
            (root / folder).mkdir(parents=True)
        (root / "interim/segmented_v2.parquet").touch()


@pytest.mark.parametrize("code,data", [
    ("viettrust-code", "viettrust-data"),
    ("datasets/owner/viettrust-code", "datasets/owner/viettrust-data"),
    ("datasets/owner/code-version", "datasets/other-owner/data-version"),
])
def test_notebook_startup_resolves_attached_inputs(tmp_path, monkeypatch, code, data):
    _mounted_bundles(tmp_path, [code], [data])
    installs = []
    namespace = _notebook_startup(tmp_path, monkeypatch, installs)
    assert namespace["CODE"] == tmp_path / code
    assert namespace["DATA"] == tmp_path / data
    assert namespace["CONFIG"] == tmp_path / code / "configs/neural_smoke_v1.yaml"
    assert namespace["MODE"] == "smoke"
    assert namespace["SETUP_OK"] is True
    assert not namespace["sys"].modules
    assert namespace["OUTPUT"].parts[-2:] == (hashlib.sha256(b"").hexdigest()[:12], "smoke")
    assert len(installs) == 2
    assert "--force-reinstall" in installs[0] and "--no-deps" in installs[0]
    assert str(tmp_path / code / "reviewtrust-4.2.0-py3-none-any.whl") in installs[0]


@pytest.mark.parametrize("code,data,kind", [
    ([], ["data"], "code"),
    (["code-a", "code-b"], ["data"], "code"),
    (["code"], [], "data"),
    (["code"], ["data-a", "data-b"], "data"),
])
def test_notebook_startup_rejects_missing_or_ambiguous_inputs(tmp_path, monkeypatch, code, data, kind):
    _mounted_bundles(tmp_path, code, data)
    installs = []
    with pytest.raises(RuntimeError, match=f"one VietTrust {kind} bundle"):
        _notebook_startup(tmp_path, monkeypatch, installs)
    if kind == "code":
        assert installs == []


def test_notebook_run_requires_current_session_setup():
    notebook = json.loads(Path("notebooks/kaggle_reviewguard_cv.ipynb").read_text(encoding="utf-8"))
    with pytest.raises(RuntimeError, match="Run all notebook cells"):
        # Repository-owned run cell; its guard must stop before imports or data access.
        exec(compile("".join(notebook["cells"][7]["source"]), "run-cell", "exec"), {})  # noqa: S102


def test_notebook_failed_run_cannot_export_an_earlier_result(tmp_path, monkeypatch):
    from reviewtrust.training import neural_runner

    def fail(*args, **kwargs):
        raise RuntimeError("Synthetic fitting failure")

    monkeypatch.setattr(neural_runner, "run_neural_smoke", fail)
    notebook = json.loads(Path("notebooks/kaggle_reviewguard_cv.ipynb").read_text(encoding="utf-8"))
    namespace = {
        "SETUP_OK": True, "MODE": "timing", "CONFIG": tmp_path / "config",
        "DATA": tmp_path / "data", "OUTPUT": tmp_path / "output",
        "result": {"mode": "smoke", "jobs": ["earlier completed fold"]},
    }
    with pytest.raises(RuntimeError, match="Synthetic fitting failure"):
        # Repository-owned cells with the training call replaced by a deterministic failure.
        exec(compile("".join(notebook["cells"][7]["source"]), "run-cell", "exec"), namespace)  # noqa: S102
    assert namespace["result"] is None
    with pytest.raises(RuntimeError, match="No completed run"):
        exec(compile("".join(notebook["cells"][9]["source"]), "save-cell", "exec"), namespace)  # noqa: S102
    assert not list(tmp_path.rglob("*.zip"))


def fixture_config(tmp_path):
    path = tmp_path / "neural.yaml"
    config = yaml.safe_load(Path("configs/neural_smoke_v1.yaml").read_text(encoding="utf-8"))
    config.update({"max_epochs": 1, "backbones_config": str(Path("configs/backbones.yaml").resolve())})
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


def synthetic_frame():
    return pd.DataFrame(
        [
            {
                "row_id": f"train:{index}",
                "split": "train",
                "label": index % 4,
                "light_text": "Pin sạc tốt",
                "segmented_text": "Pin sạc tốt",
                "description_light": "Điện thoại pin tốt",
                "product_description": "Điện thoại pin tốt",
                "product_category": "scoring-only" if index < 6 else "known",
                "product_group": f"group-{index}",
                "copy_containment": 0.1,
            }
            for index in range(18)
        ]
    )


def install_synthetic(monkeypatch):
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from test_neural import FakeTokenizer, tiny_encoder

    from reviewtrust.training import neural_runner as runner

    torch.set_num_threads(1)
    frame = synthetic_frame()
    manifest = {f"train:{index}": index // 6 for index in range(18)}
    monkeypatch.setattr(runner, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(runner, "prepared_train", lambda *args, **kwargs: frame.copy())
    monkeypatch.setattr(runner, "load_manifest", lambda *args, **kwargs: manifest)
    monkeypatch.setattr(runner, "inner_split", lambda ids, *args, **kwargs: (ids[:8], ids[8:]))
    monkeypatch.setattr(runner, "load_tokenizer", lambda *args, **kwargs: FakeTokenizer())
    monkeypatch.setattr(runner, "load_backbone", lambda *args, **kwargs: tiny_encoder())
    return runner


def test_missing_cuda_stops_before_any_dataset_access(tmp_path, monkeypatch):
    torch = pytest.importorskip("torch")
    from reviewtrust.training import neural_runner as runner
    from reviewtrust.training.neural_runner import NeuralRunPending, run_neural_smoke

    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(
        runner, "prepared_train", lambda *a, **kw: pytest.fail("No corpus access without CUDA")
    )
    with pytest.raises(NeuralRunPending, match="CUDA"):
        run_neural_smoke(fixture_config(tmp_path), tmp_path / "data", tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_one_fold_smoke_persists_aggregate_record_and_private_logits(tmp_path, monkeypatch):
    runner = install_synthetic(monkeypatch)
    cfg = fixture_config(tmp_path)
    summary = runner.run_neural_smoke(cfg, tmp_path / "data", tmp_path / "output")
    assert summary["mode"] == "smoke" and summary["held_out_evaluated"] is False
    assert len(summary["jobs"]) == 1
    job = summary["jobs"][0]
    assert job["model_id"] == "M4" and job["backbone"] == "phobert"
    assert job["fit_rows"] == 8 and job["stop_rows"] == 4 and job["score_rows"] == 6
    registry = json.loads((tmp_path / "output/runs.json").read_text(encoding="utf-8"))
    assert registry["runs"][0]["backbone_revision"] == "01daacda68afe13d83023d16ec647239e344a1e6"
    assert registry["runs"][0]["device"] == "cpu"
    assert len(list((tmp_path / "output/predictions").rglob("logits.npy"))) == 1
    public = json.dumps(summary, ensure_ascii=False)
    assert "Pin sạc tốt" not in public and "train:0" not in public and "group-0" not in public
    # A completed, identical job is reused without another fit.
    monkeypatch.setattr(runner, "train_fold", lambda *a, **kw: pytest.fail("Completed smoke must resume"))
    assert runner.run_neural_smoke(cfg, tmp_path / "data", tmp_path / "output") == summary


def test_timing_covers_three_backbones_m5_and_i2_without_test_access(tmp_path, monkeypatch):
    runner = install_synthetic(monkeypatch)
    from reviewtrust.data.visd4sa import AspectComment

    splits = []

    def insight_loader(root, split):
        splits.append(split)
        assert split in ("train", "dev")
        return [AspectComment("Pin tốt", frozenset(), [], 0) for _ in range(16 if split == "train" else 4)]

    class Cache:
        def __init__(self, *a, **kw):
            pass

        def segment(self, row_id, field="review"):
            return "Điện_thoại pin tốt" if field == "description" else "Pin tốt"

    monkeypatch.setattr(runner, "load_visd4sa", insight_loader)
    monkeypatch.setattr(runner, "CachedSegmenter", Cache)
    summary = runner.run_neural_smoke(
        fixture_config(tmp_path), tmp_path / "data", tmp_path / "output", mode="timing"
    )
    assert splits == ["train", "dev"]
    assert [(job["model_id"], job["backbone"]) for job in summary["jobs"]] == [
        ("M4", "phobert"),
        ("M4", "visobert"),
        ("M4", "bamibert"),
        ("M5", "phobert"),
        ("I2", "phobert"),
    ]
    assert all(job["timing"]["epoch_seconds"] > 0 for job in summary["jobs"])
    assert all(job["timing"]["gpu_name"] is None for job in summary["jobs"])
    m5 = summary["jobs"][3]
    assert m5["description_cache"]["encoder_revision"] == "01daacda68afe13d83023d16ec647239e344a1e6"
    assert m5["description_cache"]["window_policy"] == {"L": 254, "K": 4}
    assert m5["description_cache"]["windows_total_max"] == 1
    assert m5["description_cache"]["descriptions_over_four_windows"] == 0
    assert m5["description_cache"]["coverage_below_one"] == 0
    assert m5["category_vocabulary_size"] == 1  # Fitting rows have only "known".
    assert not list((tmp_path / "output/predictions").rglob("logits.npy"))
    caches = list((tmp_path / "output").rglob("embeddings.npy"))
    assert caches and np.load(caches[0], allow_pickle=False).shape[1] == 768


def test_runner_rejects_config_drift_before_loading_data(tmp_path, monkeypatch):
    runner = install_synthetic(monkeypatch)
    path = fixture_config(tmp_path)
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    config["seed"] = 13
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    with pytest.raises(ValueError, match="seed"):
        runner.run_neural_smoke(path, tmp_path / "data", tmp_path / "out")


def test_completed_runner_refuses_changed_source_identity(tmp_path, monkeypatch):
    runner = install_synthetic(monkeypatch)
    cfg = fixture_config(tmp_path)
    monkeypatch.setattr(runner, "_runtime_identity", lambda: {"source_sha256": "first"})
    runner.run_neural_smoke(cfg, tmp_path / "data", tmp_path / "output")
    monkeypatch.setattr(runner, "_runtime_identity", lambda: {"source_sha256": "changed"})
    with pytest.raises(ValueError, match="configuration"):
        runner.run_neural_smoke(cfg, tmp_path / "data", tmp_path / "output")


def test_completed_runner_refuses_corrupted_predictions(tmp_path, monkeypatch):
    runner = install_synthetic(monkeypatch)
    cfg = fixture_config(tmp_path)
    runner.run_neural_smoke(cfg, tmp_path / "data", tmp_path / "output")
    prediction = next((tmp_path / "output/predictions").rglob("logits.npy"))
    prediction.write_bytes(b"synthetic corrupted artifact")
    with pytest.raises(ValueError, match="fingerprint"):
        runner.run_neural_smoke(cfg, tmp_path / "data", tmp_path / "output")


def test_new_kaggle_package_preserves_week6_evidence(tmp_path, monkeypatch):
    from reviewtrust.training import kaggle

    monkeypatch.setattr(kaggle, "verify_corpora", lambda *a: None)
    monkeypatch.setattr(kaggle, "load_manifest", lambda *a, **k: {})
    monkeypatch.setattr(kaggle, "CachedSegmenter", lambda *a, **k: [None] * 23181)
    files = [
        "src/reviewtrust/__init__.py", "requirements-kaggle.txt", "configs/backbones.yaml",
        "data/interim/segmented_v2.parquet", "data/interim/segmented_v2.parquet.sha256",
        *(f"data/manifests/{name}.json" for name in kaggle.FOLD_HASHES),
        *(f"data/raw/vispamdetection/dataset/{name}" for name in kaggle.ARCHIVES),
        *(f"data/raw/UIT-ViSD4SA/{name}" for name in kaggle.UIT_FILES),
    ]
    for name in files:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic")
    wheel = tmp_path / "dist/reviewtrust-4.2.0-py3-none-any.whl"
    wheel.parent.mkdir()
    with ZipFile(wheel, "w") as archive:
        archive.writestr("reviewtrust/__init__.py", b"synthetic")
    history = tmp_path / "reproducibility/week6/kaggle_package.json"
    history.parent.mkdir(parents=True)
    history.write_bytes(b"immutable Week 6 evidence")
    output = tmp_path / "artifacts/week7/kaggle"
    result = kaggle.prepare_kaggle(tmp_path, directory=output)
    assert history.read_bytes() == b"immutable Week 6 evidence"
    assert json.loads((output / "manifest.json").read_text())["archives"] == result["archives"]
