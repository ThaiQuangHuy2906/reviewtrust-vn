"""Check D02 tokenizer and encoder loading with synthetic input only."""

import argparse
import gc
import json
from pathlib import Path

import torch
import transformers
import yaml
from huggingface_hub import snapshot_download
from transformers import AutoModel, AutoTokenizer


def main() -> None:
    """Load each pinned backbone on CPU and record metadata, not predictions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/backbones.yaml"))
    parser.add_argument("--output", type=Path, default=Path("reproducibility/week4/backbone_smoke.json"))
    args = parser.parse_args()
    config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    result = {
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "synthetic_input": True,
        "backbones": {},
    }
    torch.set_num_threads(2)
    for name, spec in config["backbones"].items():
        weight = "model.safetensors" if spec["use_safetensors"] else "pytorch_model.bin"
        snapshot = snapshot_download(
            spec["hf_id"],
            revision=spec["revision"],
            max_workers=2,
            allow_patterns=[
                "*.json",
                "vocab.txt",
                "vocab.json",
                "merges.txt",
                "bpe.codes",
                "sentencepiece.bpe.model",
                weight,
            ],
        )
        options = {"local_files_only": True, "trust_remote_code": False}
        tokenizer = AutoTokenizer.from_pretrained(snapshot, use_fast=spec.get("use_fast", True), **options)
        if name == "phobert" and type(tokenizer).__name__ != "PhobertTokenizer":
            raise RuntimeError("PhoBERT must use its slow Python tokenizer.")
        sentence = "Đây là câu tự_viết để kiểm_tra mô_hình ." if spec["segmented"] else "Đây là câu tự viết."
        inputs = tokenizer(sentence, return_tensors="pt", truncation=False)
        if inputs["input_ids"].shape[1] > 256:
            raise RuntimeError("Synthetic compatibility input exceeds the token budget.")
        model = AutoModel.from_pretrained(
            snapshot,
            use_safetensors=spec["use_safetensors"],
            weights_only=True,
            add_pooling_layer=False,
            **options,
        ).eval()
        with torch.inference_mode():
            hidden = model(**inputs).last_hidden_state
        if hidden.shape[-1] != 768 or not torch.isfinite(hidden).all():
            raise RuntimeError("Backbone returned invalid hidden states.")
        result["backbones"][name] = {
            "revision": spec["revision"],
            "tokenizer": type(tokenizer).__name__,
            "hidden_size": hidden.shape[-1],
            "passed": True,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"Compatibility check passed: {name}", flush=True)
        del model, tokenizer, hidden, inputs
        gc.collect()


if __name__ == "__main__":
    main()
