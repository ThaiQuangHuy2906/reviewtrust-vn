"""Verify generated presentation/web evidence layer matches frozen reproducibility artifacts."""

import json
import re
from pathlib import Path

from reviewtrust.evaluation.test_event_stats import PUBLIC_OUTPUT_DIR, assert_public_aggregate_safe

_ROOT = Path(__file__).resolve().parents[1]


def _load_exported_json(path: Path, pattern: str) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    match = re.search(pattern, text, flags=re.DOTALL)
    assert match is not None, f"Could not extract JSON payload from {path}"
    return json.loads(match.group(1))


def test_presentation_and_web_evidence_files_are_identical_and_public_safe() -> None:
    ts_path = _ROOT / "presentation/src/data/evidence.generated.ts"
    mjs_path = _ROOT / "web/js/evidence-data.mjs"
    ev_ts = _load_exported_json(ts_path, r"export const VIETTRUST_EVIDENCE = (\{.*\}) as const;")
    ev_mjs = _load_exported_json(mjs_path, r"export const VIETTRUST_EVIDENCE = Object\.freeze\((\{.*\})\);")
    assert ev_ts == ev_mjs
    assert_public_aggregate_safe(ev_ts)


def test_evidence_layer_matches_frozen_g4_artifacts() -> None:
    mjs_path = _ROOT / "web/js/evidence-data.mjs"
    ev = _load_exported_json(mjs_path, r"export const VIETTRUST_EVIDENCE = Object\.freeze\((\{.*\})\);")
    e03 = json.loads((PUBLIC_OUTPUT_DIR / "e03_guard_test.json").read_text(encoding="utf-8"))
    e07 = json.loads((PUBLIC_OUTPUT_DIR / "e07_insight_test.json").read_text(encoding="utf-8"))
    e08 = json.loads((PUBLIC_OUTPUT_DIR / "e08_endtoend_test.json").read_text(encoding="utf-8"))

    rg = ev["reviewguard"]
    assert isinstance(rg, dict)
    reg = e03["metrics"]["registry"]
    assert abs(rg["m4Test"]["macroF1"] - reg["guard-benchmark.M4.seed42.jsonl"]["calibrated"]["macro_f1"]) < 1e-6
    assert abs(rg["m5Test"]["macroF1"] - reg["guard-benchmark.M5.seed42.jsonl"]["calibrated"]["macro_f1"]) < 1e-6
    assert abs(rg["m2wTest"]["macroF1"] - reg["guard-benchmark.M2w.seed42.jsonl"]["raw"]["macro_f1"]) < 1e-6

    ri = ev["reviewinsight"]
    assert isinstance(ri, dict)
    i2_uit = next(r for r in ri["uitTest"] if r["model"] == "I2")
    i2_eval = next(r for r in ri["evalPrimaryGoldNoSpam"] if r["model"] == "I2")
    assert abs(i2_uit["pairMicroF1"] - e07["metrics"]["insight_I2_42_uit.jsonl"]["all"]["pair_micro_f1"]) < 1e-6
    assert abs(i2_eval["pairMicroF1"] - e07["metrics"]["insight_I2_42_viettrust_eval.jsonl"]["gold_no_spam"]["pair_micro_f1"]) < 1e-6

    e2e = ev["endToEnd"]
    assert isinstance(e2e, dict)
    p0 = next(r for r in e2e["spamReference"] if r["policy"] == "P0")
    p1 = next(r for r in e2e["spamReference"] if r["policy"] == "P1")
    e08_spam = e08["metrics"]["references"]["spam"]["product"]
    assert abs(p0["contamination"] - e08_spam["P0"]["contamination"]) < 1e-6
    assert abs(p1["contamination"] - e08_spam["P1"]["contamination"]) < 1e-6
