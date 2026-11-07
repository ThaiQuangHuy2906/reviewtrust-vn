"""Create the private D05 cache; no held-out preprocessing or model evaluation."""

import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.paths import data_root
from reviewtrust.text.presegment import build_d05_cache
from reviewtrust.text.segment import DEFAULT_CONFIG, download_resources


def main() -> None:
    """Orchestrate source verification, segmentation and aggregate evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=data_root())
    parser.add_argument("--output", type=Path)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--download-resources", action="store_true")
    parser.add_argument("--evidence", type=Path, default=Path("reproducibility/d05/cache_validation.json"))
    args = parser.parse_args()
    output = (args.output or args.data_dir / "interim/segmented_v2.parquet").resolve()
    if args.evidence.exists():
        parser.exit(1, "Evidence already exists; keep the recorded run.\n")
    try:
        if args.download_resources:
            download_resources(args.config)
        evidence = build_d05_cache(args.data_dir.resolve(), output, config_path=args.config)
        config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
        config["cache"]["sha256"] = evidence["cache_sha256"]
        args.config.write_text(
            yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n"
        )
        write_once(args.evidence, json_bytes(evidence))
    except Exception as exc:  # noqa: BLE001 -- CLI privacy boundary, including third-party failures.
        # Third-party exceptions can contain input text. Print only their type.
        parser.exit(1, f"D05 stopped ({type(exc).__name__}); no corpus text was logged.\n")
    print(json.dumps({k: evidence[k] for k in ("cache_rows", "rows_by_split", "cache_sha256")}))


if __name__ == "__main__":
    main()
