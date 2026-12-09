"""Measure the real M4 + I2 report with authored inputs and a four-encoder peak."""

import argparse
import json
import os
import platform
import sys
from hashlib import sha256
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import torch
from fastapi.testclient import TestClient
from safetensors.torch import load_file
from transformers import AutoConfig, AutoModel
from transformers.utils import cached_file

from reviewtrust.aggregation.resources import load_product_types
from reviewtrust.aggregation.routing import route_v1
from reviewtrust.constants import LABELS
from reviewtrust.data.storage import json_bytes
from reviewtrust.insight.evidence import scored_evidence
from reviewtrust.insight.i2_artifact import I2Artifact
from reviewtrust.insight.run import load_reviewed_lexicon
from reviewtrust.models.backbones import TokenizerAdapter, load_backbone, load_backbone_specs, load_tokenizer
from reviewtrust.models.neural import M4Model, M5Model, encode_description_windows
from reviewtrust.product.report import ProductReportService
from reviewtrust.serving.app import create_app
from reviewtrust.serving.ratelimit import RateLimiter
from reviewtrust.text.normalize import project_light_v2
from reviewtrust.text.segment import Segmenter, sha256_file
from reviewtrust.training.neural import NeuralCollator, NeuralExample
from reviewtrust.training.registry import code_identity, write_matching

GIB = 2**30
ENDPOINT = "/api/v1/product/analyze"
ROOT = Path(__file__).resolve().parents[1]


def platform_budget() -> dict:
    """Read Linux cgroup limits or identify an unconstrained preflight."""
    root = Path("/sys/fs/cgroup")
    if sys.platform == "linux" and (root / "cpu.max").is_file():
        quota, period = (root / "cpu.max").read_text(encoding="ascii").split()
        memory = (root / "memory.max").read_text(encoding="ascii").strip()
        return {
            "vcpus": None if quota == "max" else int(quota) / int(period),
            "memory_limit_gib": None if memory == "max" else int(memory) / GIB,
        }
    return {"vcpus": None, "memory_limit_gib": None}


def peak_rss_gib() -> float:
    """Read peak process RSS, including the in-process Java segmenter."""
    if os.name == "nt":
        import ctypes as c
        from ctypes import wintypes as w

        class Counters(c.Structure):
            _fields_ = [("size", w.DWORD), ("faults", w.DWORD)] + [
                (name, c.c_size_t) for name in (
                    "peak_ws", "ws", "peak_paged", "paged", "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile",
                )
            ]

        counters = Counters()
        counters.size = c.sizeof(counters)
        process = c.windll.kernel32.GetCurrentProcess
        process.restype = w.HANDLE
        get_memory = c.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = [w.HANDLE, c.POINTER(Counters), w.DWORD]
        if not get_memory(process(), c.byref(counters), counters.size):
            raise OSError("Could not read peak Windows working set.")
        return counters.peak_ws / GIB

    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 / GIB


def workload() -> dict:
    """Use 50 authored, multi-clause reviews with a mix of phone aspects."""
    reviews = [
        "Pin dùng hết một ngày, nhưng tốc độ sạc hơi chậm.",
        "Màn hình đủ sáng ngoài trời, màu sắc dễ nhìn khi đọc báo.",
        "Ảnh chụp ban ngày rõ, nhưng ảnh trong nhà hơi tối.",
        "Máy mở ứng dụng nhanh, chơi game lâu thì mặt lưng ấm.",
        "Bộ nhớ lưu được nhiều ảnh, dung lượng còn lại đủ cho công việc.",
        "Máy cầm chắc tay, nhưng cạnh hơi cấn khi dùng lâu.",
        "Giá hợp lý với cấu hình, phụ kiện trong hộp khá ít.",
        "Loa nghe rõ khi gọi, nhưng âm lượng ngoài trời chưa đủ.",
        "Nhận diện vân tay nhanh, tính năng mở khóa hoạt động ổn định.",
        "Máy hoạt động ổn định khi chuyển ứng dụng, thao tác phản hồi đều.",
    ]
    contexts = [
        "Tôi dùng khi đi làm.", "Tôi đã dùng được hai tuần.", "Tôi thường dùng ở nhà.",
        "Tôi dùng hằng ngày.", "Tôi đã dùng trong một chuyến đi.",
    ]
    return {
        "product": {"name": "Điện thoại Mẫu N15", "category": "Điện Thoai - Máy Tính"},
        "reviews": [{"text": f"{review} {context}"} for context in contexts for review in reviews],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff", type=Path, required=True, help="Verified checkpoint directory from Huy.")
    parser.add_argument("--i2-run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--preflight", action="store_true", help="Record diagnostics on the current host.")
    args = parser.parse_args()
    limits = platform_budget()
    if not args.preflight and limits != {"vcpus": 2, "memory_limit_gib": 4}:
        parser.error("Run in a Linux cgroup with 2 vCPU and 4 GiB, or use --preflight for diagnostics.")
    if args.requests < 1 or args.warmup < 1:
        parser.error("Request and warmup counts must be positive.")
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / "artifacts").resolve()):
        parser.error("Keep benchmark records under artifacts.")
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    source = json.loads((args.handoff / "MANIFEST.json").read_bytes())
    spec = load_backbone_specs()["phobert"]
    if source["backbone"] != {"id": spec.hf_id, "revision": spec.revision}:
        raise ValueError("ReviewGuard backbone differs from the pinned handoff.")
    m4_file = args.handoff / "M4/best.safetensors"
    m5_file = args.handoff / "M5/best.safetensors"
    m4_hash, m5_hash = sha256_file(m4_file), sha256_file(m5_file)
    if m4_hash != source["models"]["M4"]["sha256"] or m5_hash != source["models"]["M5"]["sha256"]:
        raise ValueError("ReviewGuard weights differ from the handoff.")

    def encoder():
        config = AutoConfig.from_pretrained(spec.hf_id, revision=spec.revision, local_files_only=True)
        return AutoModel.from_config(config)

    guard = M4Model(encoder()).eval()
    guard.load_state_dict(load_file(str(m4_file)))
    i2 = I2Artifact(args.i2_run)
    adapter = TokenizerAdapter(load_tokenizer(spec, local_files_only=True), spec.name)
    collate = NeuralCollator(adapter.pad_token_id)
    segmenter = Segmenter()
    lexicon = load_reviewed_lexicon(ROOT / "configs/insight/lexicon_v1.yaml")
    assert lexicon is not None
    types = load_product_types(ROOT / "configs/relevance/product_types_v1.yaml", allow_draft=True)
    clause_calls = 0

    def segment(text):
        return segmenter.segment(segmenter.normalize_tone(text))

    def input_batch(text):
        encoded = adapter.encode_raw(text, segmenter)
        return collate([NeuralExample("benchmark", encoded.input_ids, encoded.special_tokens_mask, None)])

    @torch.inference_mode()
    def predict(text):
        values = guard(**input_batch(text)).softmax(-1)[0].tolist()
        route = route_v1(values)
        return {"probabilities": dict(zip(LABELS, values, strict=True)), "label": route.label,
                "spam_probability": route.spam_probability, "decision_state": route.decision_state}

    def insights(text):
        def score(clauses):
            nonlocal clause_calls
            clause_calls += 1
            return i2.logits([segment(clause) for clause in clauses])

        level = i2.probabilities([segment(project_light_v2(text))])[0]
        return scored_evidence(text, level, i2.selection.threshold, score)

    app = create_app(bundle_mode="legacy")
    app.state.ready = True
    app.state.bundle = None
    app.state.product_rate_limiter = RateLimiter(limit=args.warmup + args.requests + 1)
    app.state.product_reports = ProductReportService(
        predict, segment, lexicon, bundle_id="n15_cpu_benchmark", model_id="M4",
        types=types, mode="display_only", insight=insights, insight_model_id="I2",
    )
    payload = workload()
    client = TestClient(app)

    def measure():
        start = perf_counter()
        response = client.post(ENDPOINT, json=payload)
        elapsed = perf_counter() - start
        if response.status_code != 200 or response.json()["counts"]["valid"] != 50:
            raise RuntimeError(f"N15 endpoint failed with HTTP {response.status_code}.")
        return elapsed

    for _ in range(args.warmup):
        measure()
    before_clauses = clause_calls
    samples = [measure() for _ in range(args.requests)]
    if clause_calls == before_clauses:
        raise RuntimeError("The benchmark did not exercise learned clause evidence.")
    latency = {
        "endpoint": ENDPOINT, "review_count": 50, "p95_seconds": float(np.quantile(samples, 0.95)),
        "p50_seconds": float(np.quantile(samples, 0.50)), "durations_seconds": samples,
        "measured_requests": args.requests, "clause_scoring_calls": clause_calls - before_clauses,
    }
    print(json.dumps({"latency_measured": latency["p95_seconds"], "clauses": latency["clause_scoring_calls"]}), flush=True)

    context = M5Model(encoder(), source["models"]["M5"]["category_count"]).eval()
    context.load_state_dict(load_file(str(m5_file)))
    frozen = load_backbone(spec, local_files_only=True).eval()
    pretrained = cached_file(spec.hf_id, "pytorch_model.bin", revision=spec.revision, local_files_only=True)
    if pretrained is None:
        raise FileNotFoundError("The pinned description encoder weights are absent.")
    with torch.inference_mode():
        descriptor = input_batch("Điện thoại màn hình sáng, pin dùng lâu và có bộ nhớ rộng.")
        embedding = encode_description_windows(frozen, descriptor)
        context(**descriptor, description_embeddings=embedding.unsqueeze(0),
                description_mask=torch.ones(1, 1, dtype=torch.bool), category_ids=torch.zeros(1, dtype=torch.long),
                copy_containment=torch.zeros(1))
    measure()
    memory = {
        "peak_rss_gib": peak_rss_gib(), "simultaneously_loaded": True, "measured_requests": 1,
    }
    m4 = {"model_id": "M4", "revision": spec.revision, "weights_sha256": m4_hash}
    insight = {"model_id": "I2", "revision": i2.backbone_revision, "weights_sha256": i2.weights_sha256}
    memory["loaded_encoders"] = {
        "m4": m4, "i2": insight, "m5_review": {"model_id": "M5", "revision": spec.revision, "weights_sha256": m5_hash},
        "m5_description": {"model_id": "M5", "revision": spec.revision, "weights_sha256": sha256_file(Path(pretrained))},
    }
    common = {
        **limits, **code_identity(), "device": "cpu", "torch_threads": 2, "torch_version": str(torch.__version__),
        "m4": m4, "hardware": f"{platform.platform()} {platform.processor()}",
        "workload": "n15 authored multi-clause phone reviews v1",
        "workload_sha256": sha256(json_bytes(payload)).hexdigest(),
        "benchmark_source_sha256": sha256_file(Path(__file__)),
        "product_report_source_sha256": sha256_file(ROOT / "src/reviewtrust/product/report.py"),
        "method": "FastAPI TestClient ASGI request, sequential fp32, real routing and clauses_v1 evidence",
        "warmup_requests": args.warmup, "preflight": args.preflight,
    }
    paths = {}
    for name, result in (("i2_latency", {**latency, "insight": insight}), ("i2_memory", memory)):
        path = output / f"{name}.json"
        write_matching(path, json_bytes({**common, **result}))
        paths[name] = {"path": path.name, "sha256": sha256_file(path)}
    if not args.preflight:
        write_matching(output / "index.json", json_bytes({"version": "n15_cpu_budget_v1", "m4": m4, **paths}))
    print(json.dumps({"preflight": args.preflight, "p95_seconds": latency["p95_seconds"],
                      "peak_rss_gib": memory["peak_rss_gib"], **limits}))


if __name__ == "__main__":
    main()
