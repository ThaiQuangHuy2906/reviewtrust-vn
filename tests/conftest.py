"""Shared fixtures. Unit tests use team-written strings only; ``data`` tests read the private corpora."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def data_facts() -> dict:
    return json.loads((ROOT / "reproducibility" / "DATA_FACTS.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def insight_facts() -> dict:
    return json.loads((ROOT / "reproducibility" / "INSIGHT_DATA_FACTS.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def vispam_repo() -> Path:
    repo = DATA / "raw" / "vispamdetection"
    if not (repo / "dataset" / "full_meta_data.zip").is_file():
        pytest.skip("ViSpamReviews clone not available")
    return repo


@pytest.fixture(scope="session")
def visd4sa_repo() -> Path:
    repo = DATA / "raw" / "UIT-ViSD4SA"
    if not (repo / "data" / "train.jsonl").is_file():
        pytest.skip("UIT-ViSD4SA clone not available")
    return repo
