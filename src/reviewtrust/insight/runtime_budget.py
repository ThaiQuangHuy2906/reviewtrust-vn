"""Check the recorded CPU evidence for the ReviewInsight runtime budget."""

import json
import re
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from typing import Literal

from reviewtrust.data.fingerprints import verify_digest

State = Literal["passed", "exceeded", "pending"]
_HASH = re.compile(r"[a-f0-9]{64}")
_REVISION = re.compile(r"[a-f0-9]{40}")


@dataclass(frozen=True)
class RuntimeBudget:
    """Status of each measurement and the outcome used in I2 selection."""

    i2_latency: State = "pending"
    i2_memory: State = "pending"
    i1_latency: State = "pending"

    @property
    def i2_passed(self) -> bool | None:
        """Use the budget only when both required measurements are valid."""
        evidence = (self.i2_latency, self.i2_memory)
        return None if "pending" in evidence else all(value == "passed" for value in evidence)


def _identity(value: object, model: str, *, classical: bool = False) -> bool:
    """Check each declared model ID, weight hash and neural revision."""
    return (
        isinstance(value, dict) and value.get("model_id") == model
        and _HASH.fullmatch(str(value.get("weights_sha256", ""))) is not None
        and (classical or _REVISION.fullmatch(str(value.get("revision", ""))) is not None)
    )


def _positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def read_runtime_budget(
    path: Path | None, *, i2_weights: str, i2_revision: str, i1_baseline: str,
) -> RuntimeBudget:
    """Verify linked measurement bytes and compare them to SYSTEM_SPEC §7."""
    if path is None:
        return RuntimeBudget()
    try:
        index = json.loads(path.read_text(encoding="utf-8"))
        m4 = index["m4"]
        if index["version"] != "n15_cpu_budget_v1" or not _identity(m4, "M4"):
            return RuntimeBudget()
    except (OSError, ValueError, KeyError, TypeError):
        return RuntimeBudget()

    i2 = {"model_id": "I2", "weights_sha256": i2_weights, "revision": i2_revision}

    def read(key: str, field: str, limit: float) -> State:
        try:
            link = index[key]
            content = (path.parent / link["path"]).read_bytes()
            verify_digest(content, link["sha256"])
            sample = json.loads(content)
            if any(
                sample.get(name) != value for name, value in
                {"device": "cpu", "vcpus": 2, "memory_limit_gib": 4, "torch_threads": 2, "m4": m4}.items()
            ) or any(
                not isinstance(sample.get(name), str) or not sample[name].strip()
                for name in ("hardware", "workload", "method")
            ) or not all(_positive_int(sample.get(name)) for name in ("warmup_requests", "measured_requests")):
                return "pending"
            if key == "i2_memory":
                encoders = sample["loaded_encoders"]
                if (
                    set(encoders) != {"m4", "m5_review", "m5_description", "i2"}
                    or encoders["m4"] != m4 or encoders["i2"] != i2
                    or not _identity(encoders["m5_review"], "M5")
                    or not _identity(encoders["m5_description"], "M5")
                    or sample.get("simultaneously_loaded") is not True
                ):
                    return "pending"
            elif (
                sample.get("endpoint") != "/api/v1/product/analyze" or sample.get("review_count") != 50
                or (key == "i2_latency" and sample.get("insight") != i2)
                or (key == "i1_latency" and (
                    not _identity(sample.get("insight"), "I1", classical=True)
                    or sample["insight"].get("baseline_sha256") != i1_baseline
                ))
            ):
                return "pending"
            value = sample[field]
            if type(value) not in (int, float) or not isfinite(value) or value <= 0:
                return "pending"
        except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
            return "pending"
        return "passed" if value <= limit else "exceeded"

    return RuntimeBudget(
        i2_latency=read("i2_latency", "p95_seconds", 20),
        i2_memory=read("i2_memory", "peak_rss_gib", 3.6),
        i1_latency=read("i1_latency", "p95_seconds", 8),
    )
