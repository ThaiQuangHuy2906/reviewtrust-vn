"""Plan or export E04 statistics and public aggregate reports from a verified Test event."""

import argparse
import io
import json
import os
import sys
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["HF_HUB_OFFLINE"] = "1"
sys.path.insert(0, str(ROOT / "src"))

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.evaluation.test_event import EVENT_PATH, EventError, fingerprint
from reviewtrust.evaluation.test_event_guard_metrics import guard_saved_reliability
from reviewtrust.evaluation.test_event_stats import (
    DEFAULT_ALPHA,
    DEFAULT_BEST_CLASSICAL,
    DEFAULT_REPLICATES,
    DEFAULT_SEED,
    EXCLUDED_PRIVATE_OUTPUTS,
    PUBLIC_EXPORT_FILES,
    PUBLIC_OUTPUT_DIR,
    assert_public_aggregate_safe,
    export_public_test_metrics,
    verify_event_receipt,
)


def _overlaps(left: Path, right: Path) -> bool:
    a, b = left.resolve(), right.resolve()
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def _test_reliability_figure(root: Path, destination: Path) -> str:
    event_dir = root / EVENT_PATH
    public = root / PUBLIC_OUTPUT_DIR
    if destination.suffix != ".pdf" or any(_overlaps(destination, p) for p in (event_dir, public)):
        raise EventError("Write the reliability figure to a separate PDF outside the event and metric directories.")
    if destination.exists():
        raise EventError("The reliability figure destination already exists.")

    receipt, receipt_hash = verify_event_receipt(event_dir)
    manifest = json.loads((public / "test_event_manifest.json").read_bytes())
    e03_path = public / "e03_guard_test.json"
    if (
        manifest["event_receipt_sha256"] != receipt_hash
        or fingerprint(e03_path) != manifest["exported_files_sha256"][e03_path.name]
    ):
        raise EventError("The saved event or E03 aggregate differs from the approved public manifest.")

    e03 = json.loads(e03_path.read_bytes())["metrics"]["registry"]
    diagrams = {}
    for model in ("M4", "M5"):
        name = f"guard-benchmark.{model}.seed42.jsonl"
        diagrams[model] = guard_saved_reliability(event_dir / name, e03[name])
    assert_public_aggregate_safe(diagrams)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    title = "ReviewGuard reliability on ViSpamReviews Test"
    figure, axes = plt.subplots(2, 2, figsize=(8.5, 7), sharex=True, sharey=True, layout="constrained")
    figure.suptitle(f"{title}\nG4 saved predictions, seed 42, 15 equal-width bins")
    for row_axes, (model, data) in zip(axes, diagrams.items(), strict=True):
        for ax, (field, metric, observed) in zip(row_axes, (
            ("top_class", "ece15_top", "Observed class accuracy"),
            ("any_spam_q", "ece15_q", "Observed spam frequency"),
        ), strict=True):
            ax.plot([0, 1], [0, 1], color="0.6", linestyle="--", linewidth=0.8)
            for mode, label, color, marker in (
                ("raw", "Raw", "#B45739", "s"), ("calibrated", "Calibrated", "#246C78", "o"),
            ):
                group = data[mode]
                bins = [item for item in group[field] if item["count"] > 0]
                ax.plot([item["mean_confidence"] for item in bins], [item["mean_observed"] for item in bins],
                        color=color, marker=marker, markersize=3, label=f"{label} ECE {group[metric]:.4f}")
            kind = "top class" if field == "top_class" else "any spam"
            ax.set(title=f"{model} · {kind} (n = {data['raw']['scored_rows']:,})",
                   xlabel="Mean predicted probability", ylabel=observed, xlim=(0, 1), ylim=(0, 1))
            ax.grid(alpha=0.18)
            ax.legend(loc="upper left", fontsize=8)
    buffer = io.BytesIO()
    figure.savefig(buffer, format="pdf", metadata={
        "Title": title, "Subject": f"G4 event receipt SHA-256 {receipt_hash}",
        "CreationDate": datetime.fromisoformat(receipt["completed_utc"]),
    })
    plt.close(figure)
    with destination.open("xb") as stream:
        stream.write(buffer.getvalue())
    return receipt_hash


def main(argv: Sequence[str] | None = None) -> int:
    """Default to a read-free plan; computing or exporting Test summaries is explicit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=None, help="Destination directory for aggregate JSON files.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--execute", action="store_true", help="Export verified production Test aggregates once.")
    mode.add_argument(
        "--reliability-figure", type=Path, metavar="PDF", help="Plot reliability from the sealed G4 predictions."
    )
    mode.add_argument(
        "--synthetic-event",
        type=Path,
        metavar="DIR",
        help="Export aggregates from an isolated synthetic event directory.",
    )
    parser.add_argument("--replicates", type=int, default=None, help="Bootstrap replicates (synthetic mode only).")
    parser.add_argument("--seed", type=int, default=None, help="Bootstrap RNG seed (synthetic mode only).")
    parser.add_argument(
        "--best-classical",
        type=str,
        default=None,
        help="Registered classical baseline for C1 (synthetic mode only).",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    prod_event = root / EVENT_PATH
    prod_output = root / PUBLIC_OUTPUT_DIR
    try:
        if args.reliability_figure is not None:
            if root != ROOT.resolve() or any(value is not None for value in (
                args.out, args.replicates, args.seed, args.best_classical,
            )):
                raise EventError("The reliability figure uses the current checkout and the sealed Test settings.")
            digest = _test_reliability_figure(root, args.reliability_figure)
            print(json.dumps({"status": "plotted", "event_receipt_sha256": digest}))
            return 0
        if args.execute:
            if root != ROOT.resolve():
                raise EventError("Production export must run against the repository checkout supplying this script.")
            if any(value is not None for value in (args.replicates, args.seed, args.best_classical)):
                raise EventError("Production E04 export uses the frozen ML_SPEC §12.1 bootstrap settings.")
            destination = prod_output if args.out is None else args.out
            if prod_event.resolve() != prod_event:
                raise EventError("The private Test event directory must not redirect to another location.")
            if destination.resolve() != destination.absolute():
                raise EventError("The public export destination must not redirect via a symlink.")
            manifest = export_public_test_metrics(
                prod_event,
                destination,
                root=root,
                best_classical=DEFAULT_BEST_CLASSICAL,
                replicates=DEFAULT_REPLICATES,
                seed=DEFAULT_SEED,
                alpha=DEFAULT_ALPHA,
                allow_synthetic=False,
            )
        elif args.synthetic_event is not None:
            if args.out is None:
                raise EventError("Synthetic export requires an explicit --out directory.")
            if (
                _overlaps(args.synthetic_event, prod_event)
                or _overlaps(args.synthetic_event, prod_output)
                or _overlaps(args.out, prod_event)
                or _overlaps(args.out, prod_output)
            ):
                raise EventError("Synthetic export paths must stay separate from production Test directories.")
            manifest = export_public_test_metrics(
                args.synthetic_event,
                args.out,
                root=None,
                best_classical=DEFAULT_BEST_CLASSICAL if args.best_classical is None else args.best_classical,
                replicates=DEFAULT_REPLICATES if args.replicates is None else args.replicates,
                seed=DEFAULT_SEED if args.seed is None else args.seed,
                alpha=DEFAULT_ALPHA,
                allow_synthetic=True,
            )
            destination = args.out
        else:
            result = {
                "status": "plan",
                "event_dir": EVENT_PATH.as_posix(),
                "output_dir": PUBLIC_OUTPUT_DIR.as_posix(),
                "outputs": sorted(PUBLIC_EXPORT_FILES),
                "excluded_private_outputs": list(EXCLUDED_PRIVATE_OUTPUTS),
                "settings": {
                    "best_classical": DEFAULT_BEST_CLASSICAL,
                    "replicates": DEFAULT_REPLICATES,
                    "seed": DEFAULT_SEED,
                    "alpha": DEFAULT_ALPHA,
                },
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
    except (EventError, FrozenArtifactError, TypeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 -- Third-party exceptions can expose private strings.
        print(f"Test metric export stopped ({type(exc).__name__}).", file=sys.stderr)
        return 1

    summary = {
        "status": "exported",
        "event_mode": manifest["event_mode"],
        "output_dir": destination.resolve().as_posix(),
        "event_receipt_sha256": manifest["event_receipt_sha256"],
        "exported_files_sha256": manifest["exported_files_sha256"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
