"""Time or execute the registered 11-fit I2 screen using only UIT Train and Dev."""

import argparse
import json
import sys
from dataclasses import asdict
from functools import lru_cache, partial
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import torch
import yaml
from safetensors.torch import load_file

from reviewtrust.constants import PAIRS
from reviewtrust.data.fingerprints import UIT_FILES
from reviewtrust.data.storage import json_bytes
from reviewtrust.data.visd4sa import load_visd4sa, verify_visd4sa
from reviewtrust.insight.evaluation import insight_report
from reviewtrust.insight.i1 import threshold_pairs
from reviewtrust.insight.i2 import (
    BACKBONE_ORDER,
    RATES,
    THRESHOLDS,
    I2Trial,
    i2_logits,
    i2_probabilities,
    select_i2,
)
from reviewtrust.insight.i2_artifact import i2_run_id, load_i2_checkpoint, validate_i2_report
from reviewtrust.insight.i2_logit_export import export_i2_job
from reviewtrust.models.backbones import TokenizerAdapter, load_backbone, load_backbone_specs, load_tokenizer
from reviewtrust.models.neural import InsightModel
from reviewtrust.paths import data_root
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import CachedSegmenter, sha256_file
from reviewtrust.training.neural import NeuralExample, NeuralTrainConfig, train_fold
from reviewtrust.training.neural_runner import _insight_examples, _runtime_identity
from reviewtrust.training.registry import (
    RunRecord,
    append_run,
    code_identity,
    save_predictions,
    verify_predictions,
    write_matching,
)
from reviewtrust.training.timing import measure_fold_epoch

CONFIG = Path("configs/insight/i2_screen_v1.yaml")


def export_completed(output: Path, device: torch.device) -> None:
    """Replay the registered Dev inference on jobs with a completed result."""
    identity = json.loads((output / "identity.json").read_text(encoding="utf-8"))
    config = yaml.safe_load((output / "screen.yaml").read_bytes())
    data = data_root()
    cache = data / "interim/segmented_v2.parquet"
    backbones = Path(config["backbones_config"])
    segmenter = Path(config["segmenter_config"])
    if any(
        sha256_file(path) != identity[key]
        for key, path in (("config", CONFIG), ("config", output / "screen.yaml"), ("backbones", backbones),
                          ("segmenter", segmenter), ("cache", cache))
    ) or _runtime_identity() != identity["runtime_source"]:
        raise ValueError("I2 export inputs differ from the original screen.")
    source = data / "raw/UIT-ViSD4SA"
    if verify_visd4sa(source) != identity["counts"]:
        raise ValueError("I2 export split counts differ from the original screen.")
    dev = load_visd4sa(source, "dev")
    specs = load_backbone_specs(backbones)
    row_ids = [f"uit:dev:{i}" for i in range(len(dev))]
    segmented = CachedSegmenter(cache, config_path=segmenter)
    if device.type == "cpu":
        torch.set_num_threads(2)

    @lru_cache(maxsize=3)
    def prepare(backbone: str) -> tuple[int, list[NeuralExample]]:
        spec = specs[backbone]
        adapter = TokenizerAdapter(load_tokenizer(spec, local_files_only=True), spec.name)
        items = []
        for row_id, row in zip(row_ids, dev, strict=True):
            prepared = segmented.segment(row_id) if spec.segmented else project_light_v2(row.text)
            encoded = adapter.encode_prepared(prepared)
            items.append(NeuralExample(row_id, encoded.input_ids, encoded.special_tokens_mask, None))
        return adapter.pad_token_id, items

    def infer(checkpoint: Path, backbone: str) -> np.ndarray:
        pad_id, examples = prepare(backbone)
        model = load_i2_checkpoint(specs[backbone], checkpoint, device)
        return i2_logits(model, examples, pad_id=pad_id, device=device)

    report_path = output / "report.json"
    if report_path.exists():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        validate_i2_report(report)
        completed = {item["record"]["run_id"]: item for item in report["runs"]}
        results = [output / "jobs" / job / "result.json" for job in sorted(completed)]
    else:
        completed = None
        results = sorted((output / "jobs").glob("*/result.json"))
    exported = {}
    for path in results:
        result = json.loads(path.read_text(encoding="utf-8"))
        record = result["record"]
        backbone = record["config"]["backbone"]
        spec = specs[backbone]
        if (
            record["run_id"] != path.parent.name or spec.revision != record["backbone_revision"]
            or any(record["config"].get(key) != value for key, value in identity.items())
            or (completed is not None and completed.get(path.parent.name) != result)
        ):
            raise ValueError("I2 job does not match the recorded campaign.")

        exported[path.parent.name] = export_i2_job(output, result, row_ids, partial(infer, backbone=backbone))
    if completed is not None and set(exported) != set(completed):
        raise ValueError("The completed I2 report has a missing job.")
    print(json.dumps({"exported_fits": len(exported), "max_probability_error_by_fit": exported}))


def main() -> None:
    """Execute one command with clean, matching provenance on every resume."""
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--plan", action="store_true")
    modes.add_argument("--timing", action="store_true")
    modes.add_argument("--execute", action="store_true")
    modes.add_argument("--export-logits", action="store_true")
    parser.add_argument("--device", help="Training defaults to CUDA. Logit export defaults to CPU.")
    parser.add_argument("--local-files-only", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("artifacts/i2_screen_v1"))
    args = parser.parse_args()
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if (
        tuple(config["backbones"]) != BACKBONE_ORDER or tuple(config["learning_rates"]) != RATES
        or tuple(config["thresholds"]) != THRESHOLDS or config["screen_seed"] != 42
        or config["replication_seeds"] != [13, 2026] or config["batch_size"] != 16
        or config["max_epochs"] != 10 or (config["fit_split"], config["selection_split"]) != ("train", "dev")
    ):
        raise ValueError("The I2 configuration differs from the registered protocol.")
    plan = [(backbone, rate, 42) for backbone in BACKBONE_ORDER for rate in RATES]
    if args.plan:
        print(json.dumps({"grid": plan, "replications": [13, 2026], "fits": 11, "thresholds": THRESHOLDS}))
        return
    private = Path("artifacts").resolve()
    output = args.output.resolve()
    if not output.is_relative_to(private) or output == private:
        raise SystemExit("Keep I2 jobs under a campaign directory within the ignored artifacts directory.")
    if args.export_logits:
        export_completed(output, torch.device(args.device or "cpu"))
        return
    device = torch.device(args.device or "cuda")
    if device.type != "cuda" or not torch.cuda.is_available():
        raise SystemExit("N13 requires an available CUDA device for the registered local campaign.")
    code = code_identity()
    if code["code_dirty"] is not False:
        raise SystemExit("Commit the I2 code/config on a clean feature branch before running.")
    data = data_root()
    source_counts = verify_visd4sa(data / "raw/UIT-ViSD4SA")
    cache = data / "interim/segmented_v2.parquet"
    backbone_path = Path(config["backbones_config"])
    segmenter_path = Path(config["segmenter_config"])
    resources = {
        "config": sha256_file(CONFIG), "backbones": sha256_file(backbone_path),
        "segmenter": sha256_file(segmenter_path), "cache": sha256_file(cache),
        "runtime_source": _runtime_identity(),
        "libraries": {name: version(name) for name in ("torch", "transformers", "safetensors", "numpy")},
        "device": str(device), "gpu": torch.cuda.get_device_name(device),
        "vram_bytes": torch.cuda.get_device_properties(device).total_memory,
        "counts": source_counts, **code,
    }
    write_matching(output / "identity.json", json_bytes(resources))
    write_matching(output / "screen.yaml", CONFIG.read_bytes())
    specs = load_backbone_specs(backbone_path)

    def prepare(backbone: str):
        spec = specs[backbone]
        adapter = TokenizerAdapter(load_tokenizer(spec, local_files_only=args.local_files_only), backbone)
        fit, dev = _insight_examples(data, adapter, spec, segmenter_path)
        return spec, adapter, fit, dev

    def run_fit(backbone, rate, seed, prepared, *, timing=False, threshold=None):
        spec, adapter, fit, dev = prepared
        tag = i2_run_id(backbone, rate, seed)
        folder = output / ("timing" if timing else "jobs") / tag
        completed = folder / "result.json"
        if completed.exists():
            saved = json.loads(completed.read_text(encoding="utf-8"))
            if not timing and sha256_file(folder / "checkpoints/best.safetensors") != saved["weights_sha256"]:
                raise ValueError("Completed I2 weights differ from their recorded hash.")
            if not timing:
                if verify_predictions(tag, directory=output / "predictions") != saved["prediction_sha256"]:
                    raise ValueError("Completed I2 Dev predictions differ from their recorded hashes.")
                append_run(RunRecord(**saved["record"]), output / "runs.json")
            return saved

        def model():
            return InsightModel(load_backbone(spec, local_files_only=args.local_files_only))

        cfg = NeuralTrainConfig(
            model, folder / "checkpoints", rate, adapter.pad_token_id,
            f"I2:{spec.revision}:{sha256(json_bytes(resources)).hexdigest()}", seed=seed,
            device=str(device), task="insight", checkpoint_retention="latest_best",
        )
        if timing:
            measured = asdict(measure_fold_epoch(cfg, fit, dev))
            write_matching(completed, json_bytes(measured))
            return measured
        result = train_fold(cfg, fit, dev, ())
        weights = cfg.checkpoint_dir / "best.safetensors"
        network = model().to(device)
        network.load_state_dict(load_file(str(weights), device=str(device)))
        started = perf_counter()
        probabilities = i2_probabilities(network, dev, pad_id=adapter.pad_token_id, device=device)
        gold = [frozenset(pair for pair, label in zip(PAIRS, item.label, strict=True) if label) for item in dev]
        metrics = {
            str(t): insight_report(gold, threshold_pairs(probabilities, t))
            for t in (THRESHOLDS if threshold is None else (threshold,))
        }
        hashes = save_predictions(
            tag, directory=output / "predictions", probabilities=probabilities,
            row_ids=np.asarray([row.row_id for row in dev]),
        )
        record = RunRecord(
            tag, "I2", "UIT-ViSD4SA official Train/Dev", sha256(json_bytes(UIT_FILES)).hexdigest(),
            None, seed, UIT_FILES, {**config, "backbone": backbone, "learning_rate": rate, **resources},
            metrics, result.runtime_seconds, backbone_revision=spec.revision, device=str(device),
            library_versions=resources["libraries"], **code,
        )
        summary = {
            "record": asdict(record), "best_epoch": result.best_epoch, "best_dev_bce": result.best_stop_nll,
            "history": [asdict(epoch) for epoch in result.history], "weights_sha256": sha256_file(weights),
            "prediction_sha256": hashes, "dev_inference_seconds": perf_counter() - started,
        }
        write_matching(completed, json_bytes(summary))
        append_run(record, output / "runs.json")
        return summary

    if args.timing:
        measured = run_fit("phobert", RATES[0], 42, prepare("phobert"), timing=True)
        print(json.dumps(measured))
        return
    if not (output / "timing/i2-phobert-0-s42/result.json").is_file():
        raise SystemExit("Run --timing on the same device and output directory first.")
    trials = []
    summaries = []
    for backbone in BACKBONE_ORDER:
        prepared = prepare(backbone)
        for rate in RATES:
            summary = run_fit(backbone, rate, 42, prepared)
            summaries.append(summary)
            for threshold, report in summary["record"]["metrics"].items():
                trials.append(I2Trial(backbone, rate, float(threshold), report["pair_micro_f1"]))
    selected = select_i2(trials)
    prepared = prepare(selected.backbone)
    for seed in (13, 2026):
        summaries.append(run_fit(selected.backbone, selected.rate, seed, prepared, threshold=selected.threshold))
    aggregate_path = output / "report.json"
    report = {"selected": asdict(selected), "runs": summaries}
    validate_i2_report(report)
    write_matching(aggregate_path, json_bytes(report))
    print(json.dumps({"selected": asdict(selected), "completed_fits": len(summaries), "report": str(aggregate_path)}))


if __name__ == "__main__":
    main()
