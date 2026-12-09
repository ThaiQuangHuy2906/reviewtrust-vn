"""Shared pytest fixtures for neural release/candidate bundle tests."""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pandas as pd
import pytest
import torch
import yaml
from safetensors.torch import save_file
from transformers import AutoModel, BertConfig, BertTokenizer

from reviewtrust.models.classical import make_classical
from reviewtrust.models.classical_bundle import export_m1
from reviewtrust.models.neural import InsightModel, M4Model
from reviewtrust.serving import release_bundle as bundle
from reviewtrust.text.segment import sha256_file

ROOT = Path(__file__).resolve().parents[1]
_D05_FILES = (
    "configs/text/segmenter.yaml",
    "configs/text/tone_v1.yaml",
    "src/reviewtrust/text/normalize.py",
    "src/reviewtrust/text/segment.py",
)


@pytest.fixture
def legacy_bundle(tmp_path: Path) -> Path:
    """Build a self-contained synthetic M1 legacy bundle inside tmp_path (no local models/ needed)."""
    frame = pd.DataFrame(
        {
            "light_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
            "segmented_text": [f"lop{k} pin tốt" for k in range(4)] * 3,
        }
    )
    model = make_classical("M1", C=2.0).fit(frame, list(range(4)) * 3)
    metadata = {
        "C": 2.0,
        "seed": 42,
        "train_rows": 14_284,
        "training_partition": "synthetic",
        "execution_identity": {
            "source_files": {
                relative: hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
                for relative in _D05_FILES
            }
        },
    }
    path = tmp_path / "legacy-m1-bundle"
    export_m1(model, path, metadata)
    return path


@pytest.fixture
def candidate_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    spec = importlib.util.spec_from_file_location("build_bundle", ROOT / "scripts/build_bundle.py")
    assert spec is not None and spec.loader is not None
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    resources = tmp_path / "sources"
    resources.mkdir()
    files: dict[str, Path] = {}
    for name in bundle.FROZEN_RESOURCES:
        if name.startswith("lexicon"):
            files[name] = ROOT / "configs/insight" / name
        elif name.startswith(("product_types", "matchgate")):
            files[name] = ROOT / "configs/relevance" / name
        else:
            files[name] = ROOT / name
    config = yaml.safe_load(files[bundle.SEGMENTER_CONFIG].read_bytes())
    for i, name in enumerate(config["files"]):
        file = resources / f"wseg-{i}"
        file.write_bytes(f"Synthetic segmenter file {i}".encode())
        files[f"segmenter/{name}"] = file
        config["files"][name] = sha256_file(file)
    segmenter_config = resources / "segmenter.yaml"
    segmenter_config.write_text(yaml.safe_dump(config), encoding="utf-8")
    files[bundle.SEGMENTER_CONFIG] = segmenter_config
    monkeypatch.setitem(bundle.FROZEN_RESOURCES, bundle.SEGMENTER_CONFIG, sha256_file(segmenter_config))

    tokens = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "pin", "tốt", "màn", "hình", ",", "."]
    vocab = resources / "vocab.txt"
    vocab.write_text("\n".join(tokens) + "\n", encoding="utf-8")
    tokenizer = BertTokenizer(vocab=str(vocab), do_lower_case=False)
    tokenizer.save_pretrained(resources)
    backbone = BertConfig(
        vocab_size=len(tokens), hidden_size=768, num_hidden_layers=0,
        num_attention_heads=12, intermediate_size=32, max_position_embeddings=256,
    )
    backbone.save_pretrained(resources)
    token_files = ("config.json", "tokenizer.json", "tokenizer_config.json")
    for name in token_files:
        files[f"tokenizer/{name}"] = resources / name
    monkeypatch.setattr(bundle, "TOKENIZER_FILES", {name: sha256_file(resources / name) for name in token_files})
    for name in bundle.LICENSE_FILES:
        path = resources / name
        path.write_text("Synthetic license fixture.")
        files[f"licenses/{name}"] = path
        monkeypatch.setitem(bundle.LICENSE_FILES, name, sha256_file(path))
    guard = M4Model(AutoModel.from_config(backbone)).eval()
    insight = InsightModel(AutoModel.from_config(backbone)).eval()
    with torch.no_grad():
        guard.classifier.bias.copy_(torch.tensor([5.0, 0.0, -1.0, -2.0]))
        insight.classifier.weight.zero_()
        insight.classifier.bias.fill_(-1)
        insight.classifier.bias[:2].fill_(0.5)
    for name, model in ((bundle.M4_WEIGHTS, guard), (bundle.I2_WEIGHTS, insight)):
        path = resources / Path(name).parent.name
        save_file(model.state_dict(), str(path))
        files[name] = path
        monkeypatch.setitem(bundle.WEIGHT_HASHES, name, sha256_file(path))
    card = {
        "stage": bundle.CANDIDATE_STAGE, "test_status": "pending_g4", "test_metrics": None,
        "backbone": bundle.BACKBONE, "models": {"M4": bundle.GUARD_HEAD, "I2": bundle.INSIGHT_HEAD},
        "calibration": bundle.CALIBRATION,
    }
    monkeypatch.setattr(builder, "_inputs", lambda *_: (files, card))
    return builder, tmp_path, files, guard


@pytest.fixture
def candidate(candidate_inputs):
    builder, root, _, _ = candidate_inputs
    target = root / "models/bundles/test"
    builder.publish_bundle(root, root, target, candidate=True)
    return target
