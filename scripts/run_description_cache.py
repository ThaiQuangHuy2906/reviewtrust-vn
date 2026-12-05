"""Plan N06 without encoding, or build the frozen B* description-window cache of Train."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.training.description_cache import build_description_cache, cache_plan
from reviewtrust.training.neural_runner import NeuralRunPending


def main() -> int:
    """Default to a data-free plan; execution is an explicit operation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/description_cache_v1.yaml"))
    parser.add_argument("--data", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/n06"))
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    try:
        if args.execute:
            result = build_description_cache(args.config, args.data, args.output)
            print(json.dumps({key: result[key] for key in (
                "status", "train_rows", "context_eligible_rows", "m4_e_required", "unique_descriptions",
                "encoded_windows",
            )}))
        else:
            print(json.dumps(cache_plan(args.config), ensure_ascii=False, indent=2))
    except NeuralRunPending as exc:
        print(json.dumps({"status": "pending", "reason": str(exc)}))
        return 2
    except Exception as exc:  # noqa: BLE001 -- third-party errors can contain private text.
        print(f"N06 stopped ({type(exc).__name__}); private inputs were not logged.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
