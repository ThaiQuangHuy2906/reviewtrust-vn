"""Local G0 evidence: fingerprints, frozen folds, Train EDA and recorded terms."""

import hashlib
import json
from pathlib import Path
from typing import Any

from reviewtrust.data.fingerprints import verify_corpora
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.visd4sa import verify_visd4sa
from reviewtrust.training.classical import prepared_train


def verify_g0(
    data_dir: Path, *, output: Path = Path("reproducibility/week6/g0_evidence.json")
) -> dict[str, Any]:
    """Verify local requirements before fitting; never read held-out labels."""
    verify_corpora(data_dir)
    root = Path(__file__).resolve().parents[3]
    facts = json.loads((root / "reproducibility/DATA_FACTS.json").read_text(encoding="utf-8"))
    insight_facts = json.loads((root / "reproducibility/INSIGHT_DATA_FACTS.json").read_text(encoding="utf-8"))
    if not facts or not insight_facts:
        raise ValueError("The registered data-facts records are missing.")
    frame = prepared_train(data_dir)
    counts = frame["label"].value_counts().sort_index().tolist()
    if counts != [10507, 211, 1103, 2463] or frame["product_group"].nunique() != 1637:
        raise ValueError("Train facts differ from the frozen data specification.")
    fold_checks = {}
    for name, digest in FOLD_HASHES.items():
        mapping = load_manifest(name, directory=data_dir / "manifests")
        if set(mapping) != set(frame["row_id"]):
            raise ValueError("A frozen fold population does not match Train.")
        if name.startswith("gcv"):
            assigned = frame.assign(fold=frame["row_id"].map(mapping))
            if assigned.groupby("product_group")["fold"].nunique().max() != 1:
                raise ValueError("A product group spans scoring folds.")
        fold_checks[name] = {"rows": len(mapping), "sha256": digest}
    eda = json.loads((root / "reproducibility/week6/eda_summary.json").read_text(encoding="utf-8"))
    if (
        eda.get("held_out_used") is not False
        or eda.get("raw_examples_exported") is not False
        or len(eda["figures"]) != 8
    ):
        raise ValueError("Train-only EDA evidence is incomplete.")
    figures = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in eda["figures"]}
    decisions = (root / "reproducibility/decisions.md").read_text(encoding="utf-8")
    if "ROADMAP D10" not in decisions or "2026-10-23" not in decisions:
        raise ValueError("The recorded terms check is missing.")
    document = {
        "version": "g0_local_v1",
        "date": "2026-11-07",
        "source_hashes_verified": True,
        "train_rows": len(frame),
        "train_class_counts": counts,
        "products": int(frame["product_key"].nunique()),
        "product_groups": 1637,
        "uit_structural_counts": verify_visd4sa(data_dir / "raw/UIT-ViSD4SA"),
        "facts_records_sha256": {
            name: hashlib.sha256((root / "reproducibility" / name).read_bytes()).hexdigest()
            for name in ("DATA_FACTS.json", "INSIGHT_DATA_FACTS.json")
        },
        "folds": fold_checks,
        "eda_figures": figures,
        "terms_check": "Recorded ROADMAP D10, 2026-10-23; no new collection",
        "label_access": "ViSpamReviews Train only; held-out bytes checked by hash, not labels",
        "local_requirements_passed": True,
        "group_signoff": "not_claimed",
        "G1": "pending",
    }
    write_once(output, json_bytes(document))
    return document
