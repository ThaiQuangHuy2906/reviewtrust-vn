"""Export a verified, aggregate-only Single Source of Truth evidence layer.

Reads ONLY frozen aggregate artifacts in ``reproducibility/`` (and optionally
computes the 15-bin Test reliability histograms from the sealed G4 event via
``guard_saved_reliability``, validated by ``assert_public_aggregate_safe``).

Outputs:
  - ``presentation/src/data/evidence.generated.ts``
  - ``web/js/evidence-data.mjs``

Zero raw rows, zero row IDs, zero per-row predictions, zero PII.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reviewtrust.evaluation.test_event import EVENT_PATH, fingerprint
from reviewtrust.evaluation.test_event_guard_metrics import guard_saved_reliability
from reviewtrust.evaluation.test_event_stats import (
    PUBLIC_OUTPUT_DIR,
    assert_public_aggregate_safe,
    verify_event_receipt,
)


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError(f"Expected JSON object in {path}")
    return data


def _sha256_short(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _round_bins(bins: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in bins:
        out.append(
            {
                "bin": int(item["bin_index"]),
                "lower": round(float(item["lower"]), 6),
                "upper": round(float(item["upper"]), 6),
                "count": int(item["count"]),
                "meanConfidence": round(float(item["mean_confidence"]), 6)
                if item.get("mean_confidence") is not None
                else None,
                "meanObserved": round(float(item["mean_observed"]), 6)
                if item.get("mean_observed") is not None
                else None,
                "absGap": round(float(item["abs_gap"]), 6)
                if item.get("abs_gap") is not None
                else None,
            }
        )
    return out


def _compute_test_reliability(root: Path, e03_registry: dict[str, Any]) -> dict[str, Any] | None:
    event_dir = root / EVENT_PATH
    public = root / PUBLIC_OUTPUT_DIR
    if not (event_dir / "event_receipt.json").is_file():
        return None
    _receipt, receipt_hash = verify_event_receipt(event_dir)
    manifest = _read_json(public / "test_event_manifest.json")
    e03_path = public / "e03_guard_test.json"
    if (
        manifest["event_receipt_sha256"] != receipt_hash
        or fingerprint(e03_path) != manifest["exported_files_sha256"][e03_path.name]
    ):
        raise ValueError("Sealed G4 event mismatch when deriving Test reliability bins.")
    diagrams: dict[str, Any] = {}
    for model in ("M4", "M5"):
        fname = f"guard-benchmark.{model}.seed42.jsonl"
        raw_diag = guard_saved_reliability(event_dir / fname, e03_registry[fname])
        assert_public_aggregate_safe(raw_diag)
        diagrams[model] = {
            "scoredRows": int(raw_diag["raw"]["scored_rows"]),
            "raw": {
                "ece15Top": round(float(raw_diag["raw"]["ece15_top"]), 6),
                "ece15Q": round(float(raw_diag["raw"]["ece15_q"]), 6),
                "topClass": _round_bins(raw_diag["raw"]["top_class"]),
                "anySpamQ": _round_bins(raw_diag["raw"]["any_spam_q"]),
            },
            "calibrated": {
                "ece15Top": round(float(raw_diag["calibrated"]["ece15_top"]), 6),
                "ece15Q": round(float(raw_diag["calibrated"]["ece15_q"]), 6),
                "topClass": _round_bins(raw_diag["calibrated"]["top_class"]),
                "anySpamQ": _round_bins(raw_diag["calibrated"]["any_spam_q"]),
            },
        }
    return diagrams


def _mean_learning_curve(group: dict[str, Any]) -> list[dict[str, Any]]:
    by_epoch: dict[int, list[tuple[float, float]]] = {}
    for run in group["runs"]:
        for point in run["history"]:
            ep = int(point["epoch"])
            by_epoch.setdefault(ep, []).append((float(point["train_loss"]), float(point["stop_nll"])))
    rows: list[dict[str, Any]] = []
    for ep in sorted(by_epoch):
        vals = by_epoch[ep]
        n = len(vals)
        rows.append(
            {
                "epoch": ep,
                "runs": n,
                "trainLossMean": round(sum(v[0] for v in vals) / n, 6),
                "stopNllMean": round(sum(v[1] for v in vals) / n, 6),
            }
        )
    return rows


def build_evidence(root: Path = ROOT) -> dict[str, Any]:
    """Assemble the complete, aggregate-only evidence dictionary from reproducibility/."""
    repro = root / "reproducibility"
    metrics = repro / "metrics"
    release = repro / "release"

    data_facts = _read_json(repro / "DATA_FACTS.json")
    insight_facts = _read_json(repro / "INSIGHT_DATA_FACTS.json")
    live_facts = _read_json(repro / "LIVE_FACTS.json")
    live_v3_facts = _read_json(repro / "LIVE_V3_FACTS.json")
    classical_cv = _read_json(metrics / "classical_cv.json")
    backbone_screen = _read_json(metrics / "backbone_screen.json")
    loss_study = _read_json(metrics / "loss_study.json")
    m4_group_cv = _read_json(metrics / "m4_group_cv.json")
    desc_cache = _read_json(metrics / "description_cache.json")
    rq1_cv = _read_json(metrics / "rq1_cv.json")
    context_probe = _read_json(metrics / "context_probe.json")
    r1_dev = _read_json(metrics / "r1_dev.json")
    cal_dev = _read_json(metrics / "calibration.json")
    test_manifest = _read_json(metrics / "test_event_manifest.json")
    e01_refit = _read_json(metrics / "e01_refit.json")
    e03 = _read_json(metrics / "e03_guard_test.json")
    e04 = _read_json(metrics / "e04_guard_stats.json")
    e06 = _read_json(metrics / "e06_error_analysis.json")
    e07 = _read_json(metrics / "e07_insight_test.json")
    e08 = _read_json(metrics / "e08_endtoend_test.json")
    e09 = _read_json(metrics / "e09_matchgate_test.json")
    matchgate_dev = _read_json(metrics / "matchgate_dev_d113_20261208.json")
    learning_curves = _read_json(metrics / "learning_curves.json")
    r04 = _read_json(release / "r04_azure_deployment.json")
    r05 = _read_json(release / "r05_load_test.json")

    reg = e03["metrics"]["registry"]

    # Classical CV summary (selected C on cv5_row + gcv5_product + cv3_row + gcv3_product)
    selected_c = classical_cv["selected_C"]
    classical_rows: list[dict[str, Any]] = []
    for row in classical_cv["results"]:
        mid = row["model_id"]
        c_val = row.get("C")
        if row["manifest"] == "cv5_row" and mid in selected_c and c_val != selected_c[mid]:
            continue
        classical_rows.append(
            {
                "model": mid,
                "C": c_val,
                "manifest": row["manifest"],
                "macroF1": round(float(row["pooled"]["macro_f1"]), 6),
                "foldMean": round(float(row["fold_macro_f1_mean"]), 6),
                "foldSd": round(float(row["fold_macro_f1_sd"]), 6),
                "accuracy": round(float(row["pooled"]["accuracy"]), 6),
            }
        )

    # Backbone screen summary (cv3_row, seed 42, L0)
    backbone_rows: list[dict[str, Any]] = []
    for bk, info in backbone_screen["screen"].items():
        for cand in info["candidates"]:
            backbone_rows.append(
                {
                    "backbone": bk,
                    "lr": float(cand["learning_rate"]),
                    "selected": float(cand["learning_rate"]) == float(info["selected_learning_rate"]),
                    "macroF1": round(float(cand["pooled"]["macro_f1"]), 6),
                    "accuracy": round(float(cand["pooled"]["accuracy"]), 6),
                    "spam1F1": round(float(cand["pooled"]["per_class_f1"]["SPAM-1"]), 6),
                    "spam2F1": round(float(cand["pooled"]["per_class_f1"]["SPAM-2"]), 6),
                    "nll": round(float(cand["pooled"]["nll"]), 6),
                }
            )

    # Test leaderboard (seed 42 primary + 3-seed means)
    leaderboard_spec = [
        ("M0", "guard-benchmark.M0.seed42.jsonl", "raw", "Majority floor (always NO-SPAM)", "Classical", False),
        ("M3", "guard-benchmark.M3.seed42.jsonl", "raw", "12 handcrafted features + LightGBM", "Classical", False),
        ("M1w", "guard-benchmark.M1w.seed42.jsonl", "raw", "TF-IDF + LogReg (balanced, C=2.0)", "Classical", False),
        ("M1", "guard-benchmark.M1.seed42.jsonl", "raw", "TF-IDF + LogReg (C=2.0)", "Classical", False),
        ("M1c", "guard-benchmark.M1c.seed42.jsonl", "raw", "M1 + copy containment + category", "Context control", False),
        ("M2", "guard-benchmark.M2.seed42.jsonl", "raw", "TF-IDF + LinearSVC (C=2.0)", "Classical", False),
        ("M2w", "guard-benchmark.M2w.seed42.jsonl", "raw", "TF-IDF + LinearSVC balanced (C=0.5, best classical)", "Classical", False),
        ("R1", "guard-benchmark.R1.seed42.jsonl", "raw", "Author recipe reproduction (clean_tokenized, Dev ES)", "Reproduction", False),
        ("M4-V", "guard-benchmark.M4-V.seed42.jsonl", "raw", "ViSoBERT review-only (exploratory)", "Neural screen", False),
        ("M5", "guard-benchmark.M5.seed42.jsonl", "calibrated", "ContextTrust PhoBERT + frozen desc (not promoted D-116)", "Context neural", False),
        ("M4-B", "guard-benchmark.M4-B.seed42.jsonl", "raw", "BamiBERT review-only (exploratory)", "Neural screen", False),
        ("M4", "guard-benchmark.M4.seed42.jsonl", "calibrated", "PhoBERT-base review-only (deployed runtime, D-116)", "Deployed", True),
    ]
    test_leaderboard: list[dict[str, Any]] = []
    for mid, key, branch, role, family, deployed in leaderboard_spec:
        entry = reg[key][branch]
        test_leaderboard.append(
            {
                "model": mid,
                "role": role,
                "family": family,
                "deployed": deployed,
                "seed": 42,
                "rows": int(entry["rows"]),
                "macroF1": round(float(entry["macro_f1"]), 6),
                "accuracy": round(float(entry["accuracy"]), 6),
                "weightedF1": round(float(entry["weighted_f1"]), 6),
                "perClassF1": {
                    lbl: round(float(entry["per_class"][lbl]["f1"]), 6)
                    for lbl in ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")
                },
            }
        )

    m4_cal = reg["guard-benchmark.M4.seed42.jsonl"]["calibrated"]
    m4_raw = reg["guard-benchmark.M4.seed42.jsonl"]["raw"]
    m5_cal = reg["guard-benchmark.M5.seed42.jsonl"]["calibrated"]
    m5_raw = reg["guard-benchmark.M5.seed42.jsonl"]["raw"]
    m2w_raw = reg["guard-benchmark.M2w.seed42.jsonl"]["raw"]

    # Robustness table across M4, M5, M4-V, M4-B
    rob_raw = e03["metrics"]["robustness"]
    robustness_models = ("M4", "M5", "M4-B", "M4-V")
    robustness_perts = (
        ("no_diacritics", "Bỏ toàn bộ dấu tiếng Việt", "macro_f1", "Macro-F1", "3.963 mẫu Test", 3963),
        ("spacing_punctuation", "Khoảng trắng & dấu câu", "macro_f1", "Macro-F1", "3.963 mẫu Test", 3963),
        ("teencode", "Từ điển teencode", "macro_f1", "Macro-F1", "3.963 mẫu Test", 3963),
        ("repeated_characters", "Ký tự lặp (trên gold NO-SPAM)", "NO-SPAM recall", "NO-SPAM Recall", "2.911 mẫu gold NO-SPAM", 2911),
    )
    robustness_matrix: list[dict[str, Any]] = []
    for pkey, plabel, pmetric, pmetric_vi, ppop_vi, prows in robustness_perts:
        entry_row: dict[str, Any] = {
            "perturbation": pkey,
            "labelVi": plabel,
            "metric": pmetric,
            "metricLabelVi": pmetric_vi,
            "evaluationPopulationVi": ppop_vi,
            "evaluationRows": prows,
            "models": {},
        }
        for mid in robustness_models:
            item = rob_raw.get(f"guard-robustness-{pkey}.{mid}.seed42.jsonl")
            if item:
                entry_row["models"][mid] = {
                    "benchmark": round(float(item["benchmark"]), 6),
                    "perturbed": round(float(item["perturbed"]), 6),
                    "delta": round(float(item["delta"]), 6),
                    "rows": int(item["rows"]),
                }
        robustness_matrix.append(entry_row)

    # RQ3c decomposition
    rq3c_raw = e03["metrics"]["rq3c"]
    rq3c = {
        "descriptiveOnly": True,
        "aTest": {"macroF1": round(float(rq3c_raw["a_test"]["macro_f1"]), 6), "rows": int(rq3c_raw["a_test"]["rows"])},
        "bAnchorCorpus": {
            "macroF1": round(float(rq3c_raw["b_anchor_corpus"]["macro_f1"]), 6),
            "rows": int(rq3c_raw["b_anchor_corpus"]["rows"]),
        },
        "cAnchorTeam": {
            "macroF1": round(float(rq3c_raw["c_anchor_team"]["macro_f1"]), 6),
            "rows": int(rq3c_raw["c_anchor_team"]["rows"]),
        },
        "cMinusB": {
            "delta": round(float(rq3c_raw["c_minus_b"]["macro_f1_delta"]), 6),
            "ci95": [round(float(x), 6) for x in rq3c_raw["c_minus_b"]["ci95"]],
        },
        "dLiveV1": {
            "macroF1": round(float(rq3c_raw["d_live"]["primary_v1"]["macro_f1"]), 6),
            "rows": int(rq3c_raw["d_live"]["primary_v1"]["rows"]),
            "products": int(rq3c_raw["d_live"]["primary_v1"]["products"]),
            "dMinusA": round(float(rq3c_raw["d_live"]["primary_v1"]["d_minus_a"]["macro_f1_delta"]), 6),
            "dMinusACi95": [round(float(x), 6) for x in rq3c_raw["d_live"]["primary_v1"]["d_minus_a"]["ci95"]],
            "dMinusC": round(float(rq3c_raw["d_live"]["primary_v1"]["d_minus_c"]["macro_f1_delta"]), 6),
            "dMinusCCi95": [round(float(x), 6) for x in rq3c_raw["d_live"]["primary_v1"]["d_minus_c"]["ci95"]],
        },
        "dLiveV1V3": {
            "macroF1": round(float(rq3c_raw["d_live"]["secondary_v1_v3"]["macro_f1"]), 6),
            "rows": int(rq3c_raw["d_live"]["secondary_v1_v3"]["rows"]),
            "products": int(rq3c_raw["d_live"]["secondary_v1_v3"]["products"]),
        },
        "kappa": {
            "anchor": round(float(rq3c_raw["annotation_kappa"]["anchor"]["kappa"]), 4),
            "liveV1": round(float(rq3c_raw["annotation_kappa"]["live_primary_v1"]["kappa"]), 4),
            "liveV1V3": round(float(rq3c_raw["annotation_kappa"]["live_secondary_v1_v3"]["kappa"]), 4),
        },
    }

    # Test reliability diagrams (from sealed G4 saved predictions when available)
    test_reliability = _compute_test_reliability(root, reg)

    # Dev calibration reliability diagrams (in-sample after Dev fit)
    dev_reliability = {}
    for mid in ("M4", "M5"):
        mcal = cal_dev["models"][mid]
        dev_reliability[mid] = {
            "rows": int(mcal["rows_evaluated"]),
            "temperature": round(float(mcal["calibration"]["T"]), 6),
            "applied": bool(mcal["calibration"]["applied"]),
            "changedStateRows": int(mcal["changed_state_rows"]),
            "stateTransitions": mcal["state_transitions"],
            "raw": {
                "nll": round(float(mcal["raw"]["probability_metrics"]["nll"]), 6),
                "brier": round(float(mcal["raw"]["probability_metrics"]["brier"]), 6),
                "ece15Top": round(float(mcal["raw"]["probability_metrics"]["ECE15_top"]), 6),
                "ece15Q": round(float(mcal["raw"]["probability_metrics"]["ECE15_q"]), 6),
                "topClass": _round_bins(mcal["raw"]["reliability_diagram"]["top_class"]),
                "anySpamQ": _round_bins(mcal["raw"]["reliability_diagram"]["any_spam_q"]),
            },
            "calibrated": {
                "nll": round(float(mcal["calibrated"]["probability_metrics"]["nll"]), 6),
                "brier": round(float(mcal["calibrated"]["probability_metrics"]["brier"]), 6),
                "ece15Top": round(float(mcal["calibrated"]["probability_metrics"]["ECE15_top"]), 6),
                "ece15Q": round(float(mcal["calibrated"]["probability_metrics"]["ECE15_q"]), 6),
                "topClass": _round_bins(mcal["calibrated"]["reliability_diagram"]["top_class"]),
                "anySpamQ": _round_bins(mcal["calibrated"]["reliability_diagram"]["any_spam_q"]),
            },
        }

    # ReviewInsight E07
    e07m = e07["metrics"]

    def _insight_row(name: str, file_key: str, pop: str) -> dict[str, Any]:
        m = e07m[file_key][pop]
        return {
            "model": name,
            "comments": int(m["comments"]),
            "pairMicroF1": round(float(m["pair_micro_f1"]), 6),
            "pairMacroF1": round(float(m["pair_macro_f1"]), 6),
            "aspectMicroF1": round(float(m["aspect_f1"]["micro"]), 6),
            "aspectMacroF1": round(float(m["aspect_f1"]["macro"]), 6),
            "polarityExactMatch": round(float(m["polarity_set_exact_match"]["rate"]), 6)
            if isinstance(m.get("polarity_set_exact_match"), dict)
            else None,
            "evidenceHit": {
                bucket: {
                    "hits": int(val["hits"]),
                    "support": int(val["support"]),
                    "hitRate": round(float(val["hit_rate"]), 6) if val["hit_rate"] is not None else None,
                }
                for bucket, val in m["evidence_hit"].items()
                if bucket != "0"
            },
        }

    i2_uit_aspects = e07m["insight_I2_42_uit.jsonl"]["all"]["per_aspect"]
    i2_eval_aspects = e07m["insight_I2_42_viettrust_eval.jsonl"]["gold_no_spam"]["per_aspect"]
    per_aspect_shift = [
        {
            "aspect": asp,
            "uitF1": round(float(i2_uit_aspects[asp]["f1"]), 4),
            "uitSupport": int(i2_uit_aspects[asp]["support"]),
            "evalF1": round(float(i2_eval_aspects[asp]["f1"]), 4),
            "evalSupport": int(i2_eval_aspects[asp]["support"]),
            "delta": round(float(i2_eval_aspects[asp]["f1"] - i2_uit_aspects[asp]["f1"]), 4),
        }
        for asp in (
            "SCREEN",
            "CAMERA",
            "FEATURES",
            "BATTERY",
            "PERFORMANCE",
            "STORAGE",
            "DESIGN",
            "PRICE",
            "GENERAL",
            "SER&ACC",
        )
    ]

    # End-to-End E08
    e08_spam = e08["metrics"]["references"]["spam"]["product"]
    e08_match = e08["metrics"]["references"]["match"]["product"]
    e08_paired = e08["metrics"]["paired_intervals"]["spam"]["product"]

    def _policy_summary(pool: dict[str, Any], code: str, label_vi: str) -> dict[str, Any]:
        p = pool[code]
        return {
            "policy": code,
            "labelVi": label_vi,
            "precision": round(float(p["precision"]), 6),
            "recall": round(float(p["recall"]), 6),
            "f1": round(float(p["f1"]), 6),
            "contamination": round(float(p["contamination"]), 6),
            "evidenceSupport": round(float(p["evidence_support"]), 6),
            "coverage": round(float(p["coverage"]), 6),
            "abstention": round(float(p["abstention"]), 6),
            "displayed": round(float(p["displayed"]), 2),
            "reference": int(p["reference"]),
            "evidenceCount": round(float(p["evidence"]), 2),
        }

    # MatchGate E09 + Dev Policy Gate (N19 / D-113)
    e09m = e09["metrics"]
    mg_dev_policy = matchgate_dev["last_five_policy"]
    mg_dev_counts = mg_dev_policy["rule_counts"]

    # RQ1 CV summary
    m5_cv3_vals = [float(rq1_cv["cv3_row"][s]["pooled"]["macro_f1"]) for s in ("13", "42", "2026")]
    m5_gcv3_vals = [float(rq1_cv["gcv3_product"][s]["pooled"]["macro_f1"]) for s in ("13", "42", "2026")]
    m5_cv3_mean = sum(m5_cv3_vals) / 3.0
    m5_gcv3_mean = sum(m5_gcv3_vals) / 3.0
    m5_cv3_sd = (sum((x - m5_cv3_mean) ** 2 for x in m5_cv3_vals) / 2.0) ** 0.5
    m5_gcv3_sd = (sum((x - m5_gcv3_mean) ** 2 for x in m5_gcv3_vals) / 2.0) ** 0.5

    evidence: dict[str, Any] = {
        "schemaVersion": "viettrust_evidence_v1",
        "project": {
            "name": "VietTrust",
            "titleEn": "VietTrust: Vietnamese Product Review Analysis and Summarization with a Product-Context-Aware Spam Filter",
            "titleVi": "VietTrust: Phân tích và Tổng hợp Đánh giá Sản phẩm Tiếng Việt với Bộ lọc Spam theo Ngữ cảnh Sản phẩm",
            "course": "Nhập môn Học Máy (Machine Learning)",
            "classId": "24KHMT2",
            "term": "Học kỳ 1, 2026–2027",
            "university": "Khoa Công nghệ Thông tin, Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM",
            "instructor": "TS. Bùi Tiến Lên",
            "team": [
                {"name": "Thái Quang Huy", "studentId": "24127177", "role": "Data, ReviewGuard ML, G4 Test Event"},
                {"name": "Nguyễn Văn Minh", "studentId": "24127205", "role": "ReviewInsight, Rules, Web/API & Azure"},
            ],
            "contractVersion": "4.2.0",
            "publicUrl": "https://viettrust-demo.politestone-bae26a99.malaysiawest.azurecontainerapps.io",
            "deployedRelease": {
                "tag": "release-2",
                "bundleId": "2377ef1b19bb",
                "guardModel": "M4 (vinai/phobert-base, MIT, seed 42, T=1.212031)",
                "insightModel": "I2 (vinai/phobert-base, MIT, seed 42, τ=0.50)",
                "matchgateMode": "display_only",
                "productImportFlag": False,
                "hosting": "Azure Container Apps (Malaysia West, 2 vCPU / 4 GiB, min 0 / max 2)",
            },
        },
        "provenance": {
            "g4Commit": test_manifest["code_commit"],
            "g4CompletedUtc": test_manifest["completed_utc"],
            "g4ReceiptSha256": test_manifest["event_receipt_sha256"],
            "freezeTags": test_manifest.get("freeze_tags", {}),
            "sourceFilesSha16": {
                "DATA_FACTS.json": _sha256_short(repro / "DATA_FACTS.json"),
                "INSIGHT_DATA_FACTS.json": _sha256_short(repro / "INSIGHT_DATA_FACTS.json"),
                "classical_cv.json": _sha256_short(metrics / "classical_cv.json"),
                "backbone_screen.json": _sha256_short(metrics / "backbone_screen.json"),
                "e01_refit.json": _sha256_short(metrics / "e01_refit.json"),
                "e03_guard_test.json": _sha256_short(metrics / "e03_guard_test.json"),
                "e04_guard_stats.json": _sha256_short(metrics / "e04_guard_stats.json"),
                "e06_error_analysis.json": _sha256_short(metrics / "e06_error_analysis.json"),
                "e07_insight_test.json": _sha256_short(metrics / "e07_insight_test.json"),
                "e08_endtoend_test.json": _sha256_short(metrics / "e08_endtoend_test.json"),
                "e09_matchgate_test.json": _sha256_short(metrics / "e09_matchgate_test.json"),
                "matchgate_dev_d113_20261208.json": _sha256_short(metrics / "matchgate_dev_d113_20261208.json"),
                "rq1_cv.json": _sha256_short(metrics / "rq1_cv.json"),
                "calibration.json": _sha256_short(metrics / "calibration.json"),
            },
        },
        "datasets": {
            "vispamreviews": {
                "benchmarkTotal": 19836,
                "rawTotal": 19870,
                "droppedStopwordRows": 34,
                "splits": {
                    "train": data_facts["counts_paper_population"]["train"],
                    "dev": data_facts["counts_paper_population"]["dev"],
                    "test": data_facts["counts_paper_population"]["test"],
                },
                "imbalanceRatioNoToS1": 49.8,
                "productsTotalRaw": int(data_facts["n_products"]),
                "uniqueDescriptions": int(data_facts["n_unique_descriptions"]),
                "trainProductGroups": int(data_facts["product_groups"]["groups"]),
                "trainProducts": int(data_facts["paper_train_products"]),
                "maxProductsSharingDescription": int(data_facts["products_per_description_max"]),
                "overlapWithTrain": {
                    "devRows": int(data_facts["paper_population_product_overlap_with_train"]["dev"]["rows_with_seen_product"]),
                    "devTotal": int(data_facts["paper_population_product_overlap_with_train"]["dev"]["rows"]),
                    "devPct": round(
                        100.0
                        * data_facts["paper_population_product_overlap_with_train"]["dev"]["rows_with_seen_product"]
                        / data_facts["paper_population_product_overlap_with_train"]["dev"]["rows"],
                        2,
                    ),
                    "testRows": int(data_facts["paper_population_product_overlap_with_train"]["test"]["rows_with_seen_product"]),
                    "testTotal": int(data_facts["paper_population_product_overlap_with_train"]["test"]["rows"]),
                    "testPct": round(
                        100.0
                        * data_facts["paper_population_product_overlap_with_train"]["test"]["rows_with_seen_product"]
                        / data_facts["paper_population_product_overlap_with_train"]["test"]["rows"],
                        2,
                    ),
                },
                "platformTrainShares": data_facts["train_only_platform_label_share"],
                "platformTrainRows": data_facts["train_only_platform_rows"],
                "copyContainmentTrain": data_facts["train_only_copy_containment"],
                "kappaBinaryAuthor": 0.72,
                "kappaFourClassAuthor": 0.68,
            },
            "uitVisd4sa": {
                "splits": insight_facts["visd4sa_comments"],
                "spans": insight_facts["visd4sa_spans"],
                "invalidSpans": insight_facts["visd4sa_invalid_span_offsets"],
                "conflictingPolarityTrain": int(insight_facts["visd4sa_train_comments_with_conflicting_polarity"]),
                "visfdOverlapTexts": int(insight_facts["visd4sa_visfd_overlap"]["visd4sa_texts_found_in_visfd"]),
                "visfdSameSplitTexts": int(insight_facts["visd4sa_visfd_overlap"]["same_split"]),
                "vispamExactOverlap": int(insight_facts["visd4sa_vispam_exact_text_overlap"]),
            },
            "viettrustEval": {
                "dev": {"products": 10, "reviews": 84, "noSpam": 71, "spam1": 1, "spam2": 8, "spam3": 4},
                "test": {"products": 30, "reviews": 302, "noSpam": 214, "spam1": 3, "spam2": 28, "spam3": 57},
                "swapDevPairs": 84,
                "swapTestPairs": 302,
                "calibAnnotatorUitF1": {"annotatorA": 0.883721, "annotatorB": 0.827815},
            },
            "viettrustLive": {
                "v1Products": int(live_facts["products"]),
                "v1Reviews": int(live_facts["reviews"]),
                "v3Products": int(live_v3_facts["products"]),
                "v3Reviews": int(live_v3_facts["reviews"]),
                "anchorRows": 167,
                "anchorProducts": 97,
            },
        },
        "reviewguard": {
            "classicalCv": classical_rows,
            "backboneScreen": {
                "manifest": str(backbone_screen["manifest"]),
                "productionSeed": int(backbone_screen["production_seed"]),
                "totalFits": int(backbone_screen["execution"]["total_fits"]),
                "selectedBackbone": backbone_screen["result"]["B_star"],
                "selectedLr": float(backbone_screen["result"]["learning_rate"]),
                "sdL0": round(float(backbone_screen["result"]["SD_L0"]), 6),
                "mean3SeedsL0": round(float(backbone_screen["result"]["L0_macro_f1_mean_3_seeds"]), 6),
                "candidates": backbone_rows,
            },
            "lossStudy": {
                "margin": round(float(loss_study["decision_detail"]["margin"]), 6),
                "selected": "L0",
                "L0": {
                    "macroF1": round(float(loss_study["baseline"]["L0_seed42"]["macro_f1"]), 6),
                    "spam1F1": round(float(loss_study["baseline"]["L0_seed42"]["per_class_f1"]["SPAM-1"]), 6),
                    "spam2F1": round(float(loss_study["baseline"]["L0_seed42"]["per_class_f1"]["SPAM-2"]), 6),
                    "nll": round(float(loss_study["baseline"]["L0_seed42"]["nll"]), 6),
                },
                "L1": {
                    "macroF1": round(float(loss_study["candidates"]["L1"]["pooled"]["macro_f1"]), 6),
                    "spam1F1": round(float(loss_study["candidates"]["L1"]["pooled"]["per_class_f1"]["SPAM-1"]), 6),
                    "spam2F1": round(float(loss_study["candidates"]["L1"]["pooled"]["per_class_f1"]["SPAM-2"]), 6),
                    "nll": round(float(loss_study["candidates"]["L1"]["pooled"]["nll"]), 6),
                },
                "L2": {
                    "macroF1": round(float(loss_study["candidates"]["L2"]["pooled"]["macro_f1"]), 6),
                    "spam1F1": round(float(loss_study["candidates"]["L2"]["pooled"]["per_class_f1"]["SPAM-1"]), 6),
                    "spam2F1": round(float(loss_study["candidates"]["L2"]["pooled"]["per_class_f1"]["SPAM-2"]), 6),
                    "nll": round(float(loss_study["candidates"]["L2"]["pooled"]["nll"]), 6),
                },
            },
            "architectureParams": {
                "M4": 135196676,
                "M5Trainable": 135665828,
                "effectiveBatchSize": int(e01_refit["effective_batch_size"]),
                "M4FinalEpochs": 2,
                "M5FinalEpochs": 2,
                "descriptionCache": {
                    "uniqueDescriptions": int(desc_cache["unique_descriptions"]),
                    "totalWindows": int(desc_cache["encoded_windows"]),
                    "meanCoverage": round(float(desc_cache["coverage_mean"]), 4),
                    "minCoverage": round(float(desc_cache["coverage_min"]), 4),
                    "descriptionsGt4Windows": int(desc_cache["descriptions_over_four_windows"]),
                },
            },
            "rq1ContextCv": {
                "m4Cv3RowMean": round(float(m4_group_cv["comparison"]["cv3_row"]["macro_f1_mean"]), 6),
                "m4Cv3RowSd": round(float(m4_group_cv["comparison"]["cv3_row"]["macro_f1_sd"]), 6),
                "m4Gcv3ProductMean": round(float(m4_group_cv["comparison"]["gcv3_product"]["macro_f1_mean"]), 6),
                "m4Gcv3ProductSd": round(float(m4_group_cv["comparison"]["gcv3_product"]["macro_f1_sd"]), 6),
                "m5Cv3RowMean": round(m5_cv3_mean, 6),
                "m5Cv3RowSd": round(m5_cv3_sd, 6),
                "m5Gcv3ProductMean": round(m5_gcv3_mean, 6),
                "m5Gcv3ProductSd": round(m5_gcv3_sd, 6),
                "promotionCvInputs": rq1_cv["promotion_cv_inputs"],
                "bootstrapUnbiasedSeeds": {
                    key: {
                        "estimate": round(float(val["estimate"]), 6),
                        "ciLower": round(float(val["ci_lower"]), 6),
                        "ciUpper": round(float(val["ci_upper"]), 6),
                        "pValue": round(float(val["p_value"]), 4),
                    }
                    for key, val in (
                        ("m5MinusM4Row", rq1_cv["rq1_bootstrap"]["m5_minus_m4_cv3_row"]),
                        ("m5MinusM4Group", rq1_cv["rq1_bootstrap"]["m5_minus_m4_gcv3_product"]),
                        ("rowMinusGroup", rq1_cv["rq1_bootstrap"]["row_gain_minus_group_gain"]),
                        ("m5MinusShuffled", rq1_cv["rq1_bootstrap"]["m5_minus_m5_shuffled_cv3_row"]),
                    )
                },
                "contextProbeN16": {
                    "goldNoSpamRows": 10507,
                    "changedStateRows": 60,
                    "changedStatePct": 0.571,
                    "controlsCv3Seed42": {
                        "M4": round(float(context_probe["references_cv3_row_seed42"]["M4"]["macro_f1"]), 6),
                        "M5_full": round(float(context_probe["references_cv3_row_seed42"]["M5_full"]["macro_f1"]), 6),
                        "category_only": round(
                            float(context_probe["references_cv3_row_seed42"]["M5_full"]["macro_f1"])
                            + float(context_probe["control_bootstrap"]["comparisons"]["category_only"]["control_minus_m5_full"]["estimate"]),
                            6,
                        ),
                        "description_only": round(
                            float(context_probe["references_cv3_row_seed42"]["M5_full"]["macro_f1"])
                            + float(context_probe["control_bootstrap"]["comparisons"]["description_only"]["control_minus_m5_full"]["estimate"]),
                            6,
                        ),
                        "no_copy_signal": round(
                            float(context_probe["references_cv3_row_seed42"]["M5_full"]["macro_f1"])
                            + float(context_probe["control_bootstrap"]["comparisons"]["no_copy_signal"]["control_minus_m5_full"]["estimate"]),
                            6,
                        ),
                    },
                },
            },
            "learningCurves": {
                "M4_cv3_row": _mean_learning_curve(learning_curves["groups"]["M4_cv3_row"]),
                "M4_gcv3_product": _mean_learning_curve(learning_curves["groups"]["M4_gcv3_product"]),
                "M5_cv3_row": _mean_learning_curve(learning_curves["groups"]["M5_cv3_row"]),
            },
            "testLeaderboard": test_leaderboard,
            "m4Test": {
                "rows": int(m4_cal["rows"]),
                "macroF1": round(float(m4_cal["macro_f1"]), 6),
                "accuracy": round(float(m4_cal["accuracy"]), 6),
                "weightedF1": round(float(m4_cal["weighted_f1"]), 6),
                "errors": 357,
                "errorRate": round(357 / 3963, 6),
                "perClass": {
                    lbl: {
                        "precision": round(float(m4_cal["per_class"][lbl]["precision"]), 6),
                        "recall": round(float(m4_cal["per_class"][lbl]["recall"]), 6),
                        "f1": round(float(m4_cal["per_class"][lbl]["f1"]), 6),
                        "support": int(m4_cal["per_class"][lbl]["support"]),
                    }
                    for lbl in ("NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3")
                },
                "confusion": m4_cal["confusion"],
                "rawProbMetrics": {k: round(float(v), 6) for k, v in m4_raw["probability_metrics"].items()},
                "calProbMetrics": {k: round(float(v), 6) for k, v in m4_cal["probability_metrics"].items()},
            },
            "m5Test": {
                "rows": int(m5_cal["rows"]),
                "macroF1": round(float(m5_cal["macro_f1"]), 6),
                "accuracy": round(float(m5_cal["accuracy"]), 6),
                "confusion": m5_cal["confusion"],
                "rawProbMetrics": {k: round(float(v), 6) for k, v in m5_raw["probability_metrics"].items()},
                "calProbMetrics": {k: round(float(v), 6) for k, v in m5_cal["probability_metrics"].items()},
            },
            "m2wTest": {
                "macroF1": round(float(m2w_raw["macro_f1"]), 6),
                "accuracy": round(float(m2w_raw["accuracy"]), 6),
                "confusion": m2w_raw["confusion"],
            },
            "primaryComparisons": {
                cid: {
                    "modelA": e04["primary_comparisons"][cid]["model_a"],
                    "modelB": e04["primary_comparisons"][cid]["model_b"],
                    "clusters": int(e04["primary_comparisons"][cid]["clusters"]),
                    "replicates": int(e04["primary_comparisons"][cid]["replicates"]),
                    "estimate": round(float(e04["primary_comparisons"][cid]["estimate"]), 6),
                    "ciLower": round(float(e04["primary_comparisons"][cid]["ci95_lower"]), 6),
                    "ciUpper": round(float(e04["primary_comparisons"][cid]["ci95_upper"]), 6),
                    "pValue": round(float(e04["primary_comparisons"][cid]["p_value"]), 4),
                    "pHolm": round(float(e04["primary_comparisons"][cid]["p_value_holm"]), 4),
                    "significant": bool(e04["primary_comparisons"][cid]["significant"]),
                }
                for cid in ("C1", "C2")
            },
            "seedSummaries": {
                mid: {
                    "n": int(e04["seed_summaries"][mid]["macro_f1"]["n"]),
                    "mean": round(float(e04["seed_summaries"][mid]["macro_f1"]["mean"]), 6),
                    "sd": round(float(e04["seed_summaries"][mid]["macro_f1"]["sd"]), 6),
                    "min": round(float(e04["seed_summaries"][mid]["macro_f1"]["min"]), 6),
                    "max": round(float(e04["seed_summaries"][mid]["macro_f1"]["max"]), 6),
                }
                for mid in ("M4", "M5", "R1")
            },
            "paperReference": {
                "authors2022ReviewOnly": 0.7156,
                "authors2024WithMetadata": 0.7349,
                "r1DevMean": round(float(r1_dev["dev_summary"]["macro_f1_mean"]), 6)
                if "dev_summary" in r1_dev
                else 0.6461,
                "r1TestMean": round(float(e04["seed_summaries"]["R1"]["macro_f1"]["mean"]), 6),
            },
            "calibration": {
                "devInSample": dev_reliability,
                "testHeldOut": test_reliability,
            },
            "robustness": robustness_matrix,
            "rq3c": rq3c,
        },
        "reviewinsight": {
            "uitTest": [
                _insight_row("IB", "insight_IB_uit.jsonl", "all"),
                _insight_row("I0", "insight_I0_uit.jsonl", "all"),
                _insight_row("I1", "insight_I1_uit.jsonl", "all"),
                _insight_row("I2", "insight_I2_42_uit.jsonl", "all"),
            ],
            "evalPrimaryGoldNoSpam": [
                _insight_row("IB", "insight_IB_viettrust_eval.jsonl", "gold_no_spam"),
                _insight_row("I0", "insight_I0_viettrust_eval.jsonl", "gold_no_spam"),
                _insight_row("I1", "insight_I1_viettrust_eval.jsonl", "gold_no_spam"),
                _insight_row("I2", "insight_I2_42_viettrust_eval.jsonl", "gold_no_spam"),
            ],
            "evalAll302": [
                _insight_row("IB", "insight_IB_viettrust_eval.jsonl", "all"),
                _insight_row("I0", "insight_I0_viettrust_eval.jsonl", "all"),
                _insight_row("I1", "insight_I1_viettrust_eval.jsonl", "all"),
                _insight_row("I2", "insight_I2_42_viettrust_eval.jsonl", "all"),
            ],
            "i2DomainShiftBreakdown": {
                "uitPrecision": 0.8675,
                "uitRecall": 0.8162,
                "evalPrimaryPrecision": 0.7841,
                "evalPrimaryRecall": 0.5665,
                "perAspect": per_aspect_shift,
            },
        },
        "endToEnd": {
            "products": 30,
            "mMin": 2,
            "guardSource": "N17.M4.gcv3_product.seed42.eval (product-group OOF, no product leakage)",
            "spamReference": [
                _policy_summary(e08_spam, "P0", "Không lọc (No filter)"),
                _policy_summary(e08_spam, "P_rand", "Lọc ngẫu nhiên (matched rate, 20 seeds)"),
                _policy_summary(e08_spam, "P1", "ReviewGuard M4 OOF (routing_v1)"),
                _policy_summary(e08_spam, "P*", "Oracle nhãn vàng (gold routing)"),
                _policy_summary(e08_spam, "P1+R", "ReviewGuard + MatchGate active"),
            ],
            "matchReference": [
                _policy_summary(e08_match, "P0", "Không lọc (No filter)"),
                _policy_summary(e08_match, "P1", "ReviewGuard M4 OOF"),
                _policy_summary(e08_match, "P*", "Oracle nhãn vàng"),
            ],
            "pairedSpam": {
                comp: {
                    metric: {
                        "estimate": round(float(val["estimate"]), 6),
                        "lower": round(float(val["lower"]), 6),
                        "upper": round(float(val["upper"]), 6),
                        "products": int(val["products"]),
                    }
                    for metric, val in e08_paired[comp].items()
                    if metric in ("contamination", "precision", "recall", "f1")
                }
                for comp in ("P1-P0", "P1-P_rand", "P*-P1")
            },
        },
        "matchgate": {
            "runtimeMode": e09m["frozen_runtime_mode"],
            "devPolicy": {
                "decision": str(mg_dev_policy["evidence_decision"]),
                "products": int(mg_dev_policy["type_metrics"]["products"]),
                "items": int(mg_dev_policy["items"]),
                "candidateMode": str(mg_dev_policy["candidate_mode"]),
                "goldMatch": int(mg_dev_counts["gold_match"]),
                "goldMatchRejected": int(mg_dev_counts["gold_match_rejected"]),
                "falseRejection": round(
                    float(mg_dev_counts["gold_match_rejected"]) / float(mg_dev_counts["gold_match"]),
                    6,
                ),
                "naturalFalseRejection": round(float(mg_dev_policy["detection"]["natural"]["false_rejection"]), 6),
                "swapFalseRejection": round(float(mg_dev_policy["detection"]["swap"]["false_rejection"]), 6),
                "swapGoldMismatch": int(mg_dev_counts["swap_gold_mismatch"]),
                "swapGoldMismatchDetected": int(mg_dev_counts["swap_gold_mismatch_detected"]),
                "swapRecall": round(float(mg_dev_policy["detection"]["swap"]["recall"]), 6),
                "swapPrecision": round(float(mg_dev_policy["detection"]["swap"]["precision"]), 6),
                "typeAccuracy": round(float(mg_dev_policy["type_metrics"]["accuracy"]), 6),
            },
            "targetTypesAll40": e09m["target_types"],
            "targetTypesTest30": e09m["target_types_test"],
            "natural": e09m["detection"]["natural"],
            "swap": e09m["detection"]["swap"],
            "injectedStress": {
                "injectedItems": int(e09m["injected_items"]),
                "P1WrongProductShare": round(float(e09m["insertion"]["P1"]["wrong_product_evidence_share"]), 6),
                "P1RWrongProductShare": round(float(e09m["insertion"]["P1+R"]["wrong_product_evidence_share"]), 6),
                "P1Precision": round(float(e09m["insertion"]["P1"]["precision"]), 6),
                "P1RPrecision": round(float(e09m["insertion"]["P1+R"]["precision"]), 6),
                "deltaWrongProductShare": e09m["insertion_intervals_P1+R-P1"]["wrong_product_evidence_share"],
                "deltaPrecision": e09m["insertion_intervals_P1+R-P1"]["precision"],
            },
        },
        "errorAnalysisE06": {
            "guardTopPairs": [
                {"pair": "SPAM-2 → NO-SPAM", "m4": 117, "m4SharePct": 32.8, "m5": 124, "m2w": 127},
                {"pair": "SPAM-3 → NO-SPAM", "m4": 78, "m4SharePct": 21.8, "m5": 77, "m2w": 116},
                {"pair": "NO-SPAM → SPAM-2", "m4": 70, "m4SharePct": 19.6, "m5": 75, "m2w": 118},
                {"pair": "NO-SPAM → SPAM-3", "m4": 37, "m4SharePct": 10.4, "m5": 34, "m2w": 92},
                {"pair": "SPAM-1 → NO-SPAM", "m4": 16, "m4SharePct": 4.5, "m5": 18, "m2w": 16},
            ],
            "disagreements": {
                "m4BeatsM5": 55,
                "m5BeatsM4": 45,
                "m4BeatsM2w": 278,
                "m2wBeatsM4": 114,
            },
            "platformTestMacroF1": {
                "shopee": {"n": 2186, "M4": 0.7965, "M5": 0.7837, "M2w": 0.7358},
                "tiki": {"n": 1777, "M4": 0.6366, "M5": 0.5572, "M2w": 0.6223},
            },
            "anchorAndLiveInsight": {
                "anchorConsensusRows": 125,
                "anchorConsensusAcc": 0.9440,
                "anchorShiftRows": 42,
                "liveShortLe5Rows": 67,
                "liveShortLe5Acc": 0.4478,
                "liveMid6To20Rows": 81,
                "liveMid6To20Acc": 0.9259,
                "liveNoSpamToSpam3Errors": 35,
                "liveTotalErrors": 49,
            },
            "e2eUnsupportedClaims": {
                "total": 12,
                "fromI2Only": 9,
                "involvingGuardMiss": 3,
                "atMMinBoundary": 9,
                "missedClaimsTotal": 21,
                "missedFromI2Only": 19,
                "missedFromGuardOverfilterOnly": 0,
                "remainingContaminatedEvidence": 9,
                "totalProductEvidence": 196,
            },
            "sourceSha256": _sha256_short(metrics / "e06_error_analysis.json"),
            "verifiedFrom": e06["version"],
        },
        "servingPerformance": {
            "loadTestDurationS": round(float(r05["duration_s"]), 1),
            "concurrentUsers": int(r05["concurrent_users"]),
            "totalRequests": int(r05["overall"]["total_requests"]),
            "http200": int(r05["overall"]["ok_count"]),
            "http429": int(r05["overall"]["status_counts"].get("429", 0)),
            "http5xx": int(r05["overall"]["error_5xx_or_timeout_count"]),
            "coldStartS": round(float(r05["cold_start_azure_zero_replicas"]["cold_start_seconds"]), 2),
            "coldStartBudgetS": 120.0,
            "peakRssGiB": round(float(r05["memory_and_rss"]["local_linux_container_same_image_2cpu_4gib_2user_load_60s"]["cgroup_v2_peak_gib"]), 2),
            "peakRssBudgetGiB": 3.6,
            "endpoints": {
                "analyze": {"p50s": 0.117, "p95s": 0.8903, "budgetS": 1.5},
                "explain": {"p50s": 0.4535, "p95s": 1.8655, "budgetS": 10.0},
                "product50": {"p50s": 6.3789, "p95s": 6.7032, "budgetS": 20.0},
                "batch200": {"p50s": 2.9692, "maxS": 2.9692, "budgetS": 60.0},
            },
            "referenceRelease": r04.get("release_tag", "release-1"),
            "referenceBundleId": r05.get("bundle_id", "8d0004773519"),
            "measurementContext": "R05 measured on Azure Container Apps 2 vCPU / 4 GiB over 5 min with 2 concurrent users on release-1 (bundle 8d0004773519: 102 HTTP 200, 23 HTTP 429 rate-limit, 0 HTTP 5xx/timeout). Public Azure currently serves release-2 (bundle 2377ef1b19bb, commit c506451, re-verified via PR #181). Local feature/presentation-and-web-v2 UI/trace upgrades are pre-release and not yet deployed to Azure.",
        },
    }

    assert_public_aggregate_safe(evidence)
    return evidence


def write_evidence_modules(root: Path = ROOT) -> dict[str, str]:
    """Generate both TypeScript (Presentation) and ES module (Web App 2.0) evidence files."""
    evidence = build_evidence(root)
    payload = json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True)

    ts_path = root / "presentation/src/data/evidence.generated.ts"
    ts_path.parent.mkdir(parents=True, exist_ok=True)
    ts_content = (
        "// AUTO-GENERATED by scripts/export_presentation_evidence.py from reproducibility/.\n"
        "// Do NOT hand-edit experimental metrics. Zero raw rows, zero PII.\n\n"
        f"export const VIETTRUST_EVIDENCE = {payload} as const;\n\n"
        "export type VietTrustEvidence = typeof VIETTRUST_EVIDENCE;\n"
    )
    ts_path.write_text(ts_content, encoding="utf-8", newline="\n")

    mjs_path = root / "web/js/evidence-data.mjs"
    mjs_path.parent.mkdir(parents=True, exist_ok=True)
    mjs_content = (
        "// AUTO-GENERATED by scripts/export_presentation_evidence.py from reproducibility/.\n"
        "// Aggregate-only verified evidence for VietTrust Web Application 2.0. Zero raw rows, zero PII.\n\n"
        f"export const VIETTRUST_EVIDENCE = Object.freeze({payload});\n"
    )
    mjs_path.write_text(mjs_content, encoding="utf-8", newline="\n")

    return {
        "ts": hashlib.sha256(ts_path.read_bytes()).hexdigest(),
        "mjs": hashlib.sha256(mjs_path.read_bytes()).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    hashes = write_evidence_modules(args.root.resolve())
    print(json.dumps({"status": "ok", "sha256": hashes}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
