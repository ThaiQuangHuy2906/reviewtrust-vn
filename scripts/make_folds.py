"""Reconstruct frozen Train folds into a temporary directory, then compare hashes.

Usage: python -I scripts/make_folds.py AUTHOR_CLONE TEMP_DIRECTORY [TEMP_REPORT]
"""

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.errors import DataError, FrozenArtifactError
from reviewtrust.data.groups import product_groups
from reviewtrust.data.manifests import (
    FOLD_HASHES,
    canonical_sha256,
    load_manifest,
    make_fold_manifests,
    save_manifest,
)
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.paths import data_root


def main() -> int:
    """Verify all assignments before writing temporary files; never edit folds.md."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("report", type=Path, nargs="?")
    args = parser.parse_args()
    repository = Path(__file__).resolve().parents[1]
    output = args.output.resolve()
    try:
        if not any(
            output.is_relative_to(root.resolve())
            for root in (repository / "tmp", Path(tempfile.gettempdir()))
        ):
            raise FrozenArtifactError("Fold reconstructions must use temporary storage.")
        protected = [repository / "reproducibility/folds.md"] + [
            data_root() / "manifests" / f"{name}.json" for name in FOLD_HASHES
        ]
        before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in protected]
        originals = {name: load_manifest(name) for name in FOLD_HASHES}
        if any((output / f"{name}.json").exists() for name in FOLD_HASHES):
            raise FrozenArtifactError("Temporary output files already exist.")
        report = args.report.resolve() if args.report is not None else output / "verification.json"
        if not report.is_relative_to(output) or report.exists():
            raise FrozenArtifactError("Select a new report path within the temporary output directory.")
        frame = load_benchmark(args.source)
        groups = product_groups(frame)
        manifests = make_fold_manifests(frame, groups)
        summaries = {}
        for name, mapping in manifests.items():
            digest = canonical_sha256(mapping)
            if digest != FOLD_HASHES[name] or mapping != originals[name]:
                raise DataError("Reconstructed assignments do not match the frozen manifest.")
            supports = [
                [
                    int(((frame["label"] == label) & frame["row_id"].map(mapping).eq(fold)).sum())
                    for label in range(4)
                ]
                for fold in range(5 if "5" in name else 3)
            ]
            if name.startswith("gcv"):
                assigned = frame.assign(group=groups, fold=frame["row_id"].map(mapping))
                if int(assigned.groupby("group")["fold"].nunique().max()) != 1:
                    raise DataError("A product group spans scoring folds.")
                facts = json.loads(
                    (repository / "reproducibility/DATA_FACTS.json").read_text(encoding="utf-8")
                )
                if supports != facts["group_fold_support"]["gcv5" if "5" in name else "gcv3"]:
                    raise DataError("Product-group class supports do not match frozen facts.")
            summaries[name] = {"sha256": digest, "supports": supports}
        for name, mapping in manifests.items():
            save_manifest(name, mapping, directory=output)
        after = [hashlib.sha256(path.read_bytes()).hexdigest() for path in protected]
        if before != after:
            raise DataError("A protected artifact changed during reconstruction.")
        summary = {"rows": len(frame), "manifests": summaries, "originals_unchanged": True}
        write_once(report, json_bytes(summary))
    except (DataError, OSError, ValueError, KeyError) as error:
        print(
            f"Fold verification failed ({type(error).__name__}); no private rows are logged.", file=sys.stderr
        )
        return 1
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
