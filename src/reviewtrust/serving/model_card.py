"""Build truthful model-card payloads from verified bundle artifacts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from reviewtrust.constants import LABELS
from reviewtrust.serving.release_bundle import RELEASE_STAGE, NeuralBundle, read_json

LIMITATIONS_VI: tuple[str, ...] = (
    "M4 chỉ sử dụng nội dung review. D-116 chọn M4 trước G2 vì M5 chưa đạt ngưỡng trên CV của tập Train.",
    "Lớp SPAM-1 có số mẫu kiểm thử nhỏ (54/3.963 review trên ViSpamReviews Test), nên khoảng tin cậy rộng.",
    "Hiệu năng ReviewGuard giảm mạnh khi văn bản mất toàn bộ dấu tiếng Việt (E05: −32,31 điểm macro-F1).",
    "RQ3c ghi nhận sụt giảm trên review Tiki 2026 (VietTrust-Live) và khác biệt giữa người gán nhãn (VietTrust-Anchor); chỉ mang tính mô tả.",
    "ReviewInsight (I2) chỉ được kiểm định định lượng trên danh mục Điện Thoại - Máy Tính (UIT-ViSD4SA và VietTrust-Eval).",
    "MatchGate hoạt động ở chế độ display_only (hiển thị trạng thái, không tự loại review khỏi bảng tổng hợp sản phẩm).",
    "Giải thích theo từng từ (word_mask_occlusion_v1) đo độ nhạy xác suất mô hình khi che từng từ, không phải bằng chứng nhân quả; dấu gạch dưới tách từ của PhoBERT được hiển thị như khoảng trắng.",
    "VietTrust không tính điểm tin cậy, điểm sản phẩm hay số sao, và không kết luận người viết nói dối hay gian lận.",
)

DATASETS_METADATA: dict[str, Any] = {
    "vispamreviews": {
        "name": "ViSpamReviews",
        "splits": {"train": 14284, "dev": 1589, "test": 3963},
        "task_vi": "Phân loại 4 nhãn review (NO-SPAM, SPAM-1, SPAM-2, SPAM-3).",
    },
    "uit_visd4sa": {
        "name": "UIT-ViSD4SA",
        "splits": {"train": 7785, "dev": 1112, "test": 2225},
        "task_vi": "Trích xuất 30 cặp khía cạnh–cực tính (10 khía cạnh × 3 cực tính, miền smartphone).",
    },
    "viettrust_eval": {
        "name": "VietTrust-Eval",
        "splits": {"dev": 84, "dev_products": 10, "test": 302, "test_products": 30},
        "task_vi": "Đánh giá end-to-end báo cáo sản phẩm và MatchGate (lấy từ Train ViSpamReviews; ReviewGuard dùng dự đoán OOF theo nhóm sản phẩm N17).",
    },
    "viettrust_live": {
        "name": "VietTrust-Live & VietTrust-Anchor",
        "splits": {"live_primary_v1_rows": 178, "live_primary_v1_products": 16, "anchor_rows": 167},
        "task_vi": "Đo dịch chuyển miền thực tế (Tiki 2026) và khác biệt người gán nhãn (RQ3c, chỉ mô tả).",
    },
}

METRIC_DEFINITIONS_VI: dict[str, Any] = {
    "macro_f1": "Macro-F1 bốn lớp (trung bình đều F1 của NO-SPAM, SPAM-1, SPAM-2, SPAM-3), chỉ số chính của ReviewGuard.",
    "pair_micro_f1": "Pair Micro-F1 trên 30 nhãn ASPECT#POLARITY, chỉ số chính của ReviewInsight.",
    "calibration": "ECE-15 (lớp cao nhất và q = 1 − P(NO-SPAM)), Multiclass NLL và Multiclass Brier trước/sau hiệu chỉnh nhiệt độ trên Dev.",
    "end_to_end": "Precision, Recall, F1 nhận định sản phẩm, tỷ lệ nhiễm spam trong bằng chứng (contamination) và tỷ lệ bằng chứng khớp thực tế.",
}


def _safe_read_g4(g4_dir: Path, filename: str) -> dict[str, Any] | None:
    path = g4_dir / filename
    if not path.is_file():
        return None
    data = read_json(path)
    return data if isinstance(data, dict) else None


def _extract_guard_section(e03: dict[str, Any], e04: dict[str, Any], temperature: float) -> dict[str, Any]:
    metrics = e03["metrics"]
    registry = metrics["registry"]
    m4_entry = registry["guard-benchmark.M4.seed42.jsonl"]
    m4_cal = m4_entry["calibrated"]
    m4_raw = m4_entry["raw"]

    comparator_specs = (
        ("M0", "guard-benchmark.M0.seed42.jsonl", "raw", "Majority baseline"),
        ("M1", "guard-benchmark.M1.seed42.jsonl", "raw", "TF-IDF + LogisticRegression"),
        ("M2w", "guard-benchmark.M2w.seed42.jsonl", "raw", "TF-IDF + LinearSVC (best classical)"),
        ("M4", "guard-benchmark.M4.seed42.jsonl", "calibrated", "PhoBERT review-only (deployed)"),
        ("M5", "guard-benchmark.M5.seed42.jsonl", "calibrated", "PhoBERT + frozen description (not promoted)"),
        ("R1", "guard-benchmark.R1.seed42.jsonl", "raw", "Author protocol reference (research only)"),
    )
    comparators: list[dict[str, Any]] = []
    for model_name, key, branch, role in comparator_specs:
        entry = registry.get(key, {}).get(branch)
        if not isinstance(entry, dict):
            continue
        comparators.append({
            "model": model_name,
            "role": role,
            "macro_f1": entry["macro_f1"],
            "accuracy": entry["accuracy"],
            "rows": entry["rows"],
        })

    comparisons: dict[str, Any] = {}
    for cid in ("C1", "C2"):
        item = e04["primary_comparisons"].get(cid)
        if isinstance(item, dict):
            comparisons[cid] = {
                "model_a": item["model_a"],
                "model_b": item["model_b"],
                "estimate": item["estimate"],
                "ci95": [item["ci95_lower"], item["ci95_upper"]],
                "p_value": item["p_value"],
                "p_value_holm": item["p_value_holm"],
                "significant": item["significant"],
            }

    seed_summaries: dict[str, Any] = {}
    for model_name in ("M4", "M5", "R1"):
        summary = e04["seed_summaries"].get(model_name)
        if isinstance(summary, dict):
            seed_summaries[model_name] = {
                "n": summary["macro_f1"]["n"],
                "mean": summary["macro_f1"]["mean"],
                "sd": summary["macro_f1"]["sd"],
                "min": summary["macro_f1"]["min"],
                "max": summary["macro_f1"]["max"],
            }

    robustness: list[dict[str, Any]] = []
    rob_labels = (
        ("no_diacritics", "Bỏ toàn bộ dấu tiếng Việt"),
        ("teencode", "Viết tắt / teencode"),
        ("spacing_punctuation", "Khoảng trắng và dấu câu"),
        ("repeated_characters", "Ký tự lặp (trên NO-SPAM)"),
    )
    for key_suffix, label_vi in rob_labels:
        item = metrics["robustness"].get(f"guard-robustness-{key_suffix}.M4.seed42.jsonl")
        if isinstance(item, dict):
            robustness.append({
                "perturbation": key_suffix,
                "label_vi": label_vi,
                "metric": item["metric"],
                "benchmark": item["benchmark"],
                "perturbed": item["perturbed"],
                "delta": item["delta"],
                "rows": item["rows"],
            })

    rq3c_raw = metrics["rq3c"]
    live_primary = rq3c_raw["d_live"]["primary_v1"]
    rq3c = {
        "descriptive_only": True,
        "a_test": {"macro_f1": rq3c_raw["a_test"]["macro_f1"], "rows": rq3c_raw["a_test"]["rows"]},
        "b_anchor_corpus": {
            "macro_f1": rq3c_raw["b_anchor_corpus"]["macro_f1"],
            "rows": rq3c_raw["b_anchor_corpus"]["rows"],
        },
        "c_anchor_team": {
            "macro_f1": rq3c_raw["c_anchor_team"]["macro_f1"],
            "rows": rq3c_raw["c_anchor_team"]["rows"],
        },
        "c_minus_b": rq3c_raw["c_minus_b"]["macro_f1_delta"],
        "d_live_primary_v1": {
            "macro_f1": live_primary["macro_f1"],
            "rows": live_primary["rows"],
            "products": live_primary["products"],
            "d_minus_a": live_primary["d_minus_a"]["macro_f1_delta"],
            "d_minus_c": live_primary["d_minus_c"]["macro_f1_delta"],
        },
        "annotation_kappa": {
            "anchor": rq3c_raw["annotation_kappa"]["anchor"]["kappa"],
            "live_primary_v1": rq3c_raw["annotation_kappa"]["live_primary_v1"]["kappa"],
        },
    }

    return {
        "deployed_model": "M4",
        "seed": 42,
        "rows": m4_cal["rows"],
        "scored_rows": m4_cal["scored_rows"],
        "macro_f1": m4_cal["macro_f1"],
        "accuracy": m4_cal["accuracy"],
        "weighted_f1": m4_cal["weighted_f1"],
        "per_class": {
            label: {
                "precision": m4_cal["per_class"][label]["precision"],
                "recall": m4_cal["per_class"][label]["recall"],
                "f1": m4_cal["per_class"][label]["f1"],
                "support": m4_cal["per_class"][label]["support"],
            }
            for label in LABELS
        },
        "confusion_matrix": {"labels": list(LABELS), "matrix": m4_cal["confusion"]},
        "calibration": {
            "temperature": temperature,
            "raw": {
                "ece15_top": m4_raw["probability_metrics"]["ece15_top"],
                "ece15_q": m4_raw["probability_metrics"]["ece15_q"],
                "multiclass_nll": m4_raw["probability_metrics"]["multiclass_nll"],
                "multiclass_brier": m4_raw["probability_metrics"]["multiclass_brier"],
            },
            "calibrated": {
                "ece15_top": m4_cal["probability_metrics"]["ece15_top"],
                "ece15_q": m4_cal["probability_metrics"]["ece15_q"],
                "multiclass_nll": m4_cal["probability_metrics"]["multiclass_nll"],
                "multiclass_brier": m4_cal["probability_metrics"]["multiclass_brier"],
            },
        },
        "comparators": comparators,
        "primary_comparisons": comparisons,
        "seed_summaries": seed_summaries,
        "paper_comparison": {
            "authors_2022_phobert_macro_f1": 0.7156,
            "authors_2024_metadata_macro_f1": 0.7349,
            "viettrust_m4_seed42_macro_f1": m4_cal["macro_f1"],
            "viettrust_r1_3seed_mean_macro_f1": seed_summaries.get("R1", {}).get("mean"),
            "note_vi": (
                "Bài báo gốc dùng tiền xử lý clean_tokenized_comment, early stopping trên Dev và/hoặc metadata sản phẩm; "
                "VietTrust đánh giá M4 trên văn bản gốc đã chuẩn hóa, khóa thiết kế trước G4 và chỉ dùng một lần trên Test."
            ),
        },
        "robustness": robustness,
        "rq3c": rq3c,
    }


def _extract_insight_section(e07: dict[str, Any]) -> dict[str, Any]:
    metrics = e07["metrics"]

    def _rows(suffix: str, population: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for name, file_key in (
            ("I0", f"insight_I0_{suffix}.jsonl"),
            ("I1", f"insight_I1_{suffix}.jsonl"),
            ("I2", f"insight_I2_42_{suffix}.jsonl"),
        ):
            entry = metrics.get(file_key, {}).get(population)
            if not isinstance(entry, dict):
                continue
            rows.append({
                "model": name,
                "comments": entry["comments"],
                "pair_micro_f1": entry["pair_micro_f1"],
                "pair_macro_f1": entry["pair_macro_f1"],
                "aspect_micro_f1": entry["aspect_f1"]["micro"],
                "aspect_macro_f1": entry["aspect_f1"]["macro"],
            })
        return rows

    return {
        "deployed_model": "I2",
        "seed": 42,
        "uit_visd4sa": _rows("uit", "all"),
        "viettrust_eval_gold_no_spam": _rows("viettrust_eval", "gold_no_spam"),
        "viettrust_eval": _rows("viettrust_eval", "all"),
    }


def _extract_end_to_end_section(e08: dict[str, Any]) -> dict[str, Any]:
    metrics = e08["metrics"]
    product = metrics["references"]["spam"]["product"]
    policies: list[dict[str, Any]] = []
    policy_labels = (
        ("P0", "Không lọc ReviewGuard"),
        ("P_rand", "Lọc ngẫu nhiên cùng tỷ lệ giữ"),
        ("P1", "Có lọc ReviewGuard (M4 OOF N17)"),
        ("P1+R", "Có lọc ReviewGuard + MatchGate active"),
    )
    for code, label_vi in policy_labels:
        entry = product.get(code)
        if not isinstance(entry, dict):
            continue
        policies.append({
            "policy": code,
            "label_vi": label_vi,
            "precision": entry["precision"],
            "recall": entry["recall"],
            "f1": entry["f1"],
            "contamination": entry["contamination"],
            "evidence_support": entry["evidence_support"],
            "coverage": entry["coverage"],
            "displayed": entry["displayed"],
            "reference": entry["reference"],
        })
    paired_root = metrics.get("paired_intervals", {})
    paired = paired_root.get("spam", {}).get("product", {}) if isinstance(paired_root, dict) else {}
    if not paired and isinstance(paired_root, dict):
        paired = paired_root
    comparisons: dict[str, Any] = {}
    for key in ("P1-P0", "P1-P_rand"):
        entry = paired.get(key)
        if isinstance(entry, dict):
            comparisons[key] = {
                metric_name: {
                    "estimate": entry[metric_name]["estimate"],
                    "ci95": [entry[metric_name]["lower"], entry[metric_name]["upper"]],
                }
                for metric_name in ("contamination", "precision", "recall", "f1")
                if metric_name in entry
            }
    return {
        "guard_source": metrics.get("guard_source"),
        "guard_source_note_vi": (
            "Dự đoán ReviewGuard cho VietTrust-Eval được sinh bằng out-of-fold theo nhóm sản phẩm (N17), "
            "không dùng mô hình huấn luyện trên cùng sản phẩm (ML_SPEC §17.2). "
            "Theo giao thức C4 (ML_SPEC §12.1, §17.4), 30 sản phẩm kiểm tra chỉ báo cáo ước lượng điểm và khoảng tin cậy "
            "bootstrap 95% theo cụm sản phẩm (không kiểm định giả thuyết); khoảng tin cậy chứa 0 không phải bằng chứng tương đương. "
            "Precision ghép cặp tính trên 29 sản phẩm có ít nhất 1 nhận định ở cả hai chính sách nên khác với hiệu Precision gộp 30 sản phẩm."
        ),
        "products": metrics.get("natural_products", 30),
        "policies": policies,
        "paired_comparisons": comparisons,
    }


def _extract_matchgate_section(e09: dict[str, Any]) -> dict[str, Any]:
    metrics = e09["metrics"]
    natural = metrics["detection"]["natural"]
    swap = metrics["detection"]["swap"]
    return {
        "runtime_mode": "display_only",
        "natural": {
            "items": natural["items"],
            "coverage": natural["coverage"],
            "false_rejection": natural["false_rejection"],
            "gold_match": natural["gold_match"],
            "gold_mismatch": natural["gold_mismatch"],
        },
        "swap": {
            "items": swap["items"],
            "coverage": swap["coverage"],
            "precision": swap["precision"],
            "recall": swap["recall"],
            "different_type_recall": swap["different_type_recall"],
            "p1_outside_product": swap["p1_outside_product"],
            "p1r_outside_product": swap["p1r_outside_product"],
        },
    }


def build_neural_model_card(bundle: NeuralBundle) -> dict[str, Any]:
    """Assemble the /api/v1/model research summary from verified bundle files."""
    released = bundle.card["stage"] == RELEASE_STAGE
    card: dict[str, Any] = {
        "status": "evaluated" if released else "pending_g4",
        "datasets": DATASETS_METADATA,
        "metric_definitions_vi": METRIC_DEFINITIONS_VI,
    }
    if not released:
        return card

    g4_dir = bundle.root / "g4"
    e03 = _safe_read_g4(g4_dir, "e03_guard_test.json")
    e04 = _safe_read_g4(g4_dir, "e04_guard_stats.json")
    e07 = _safe_read_g4(g4_dir, "e07_insight_test.json")
    e08 = _safe_read_g4(g4_dir, "e08_endtoend_test.json")
    e09 = _safe_read_g4(g4_dir, "e09_matchgate_test.json")
    manifest = _safe_read_g4(g4_dir, "test_event_manifest.json")

    if manifest is not None:
        card["test_event"] = {
            "completed_utc": manifest.get("completed_utc"),
            "code_commit": manifest.get("code_commit"),
            "freeze_tags": manifest.get("freeze_tags"),
            "event_receipt_sha256": manifest.get("event_receipt_sha256"),
        }
    if e03 is not None and e04 is not None:
        temp = float(bundle.card["calibration"]["M4"]["T"])
        card["reviewguard"] = _extract_guard_section(e03, e04, temp)
    if e07 is not None:
        card["reviewinsight"] = _extract_insight_section(e07)
    if e08 is not None:
        card["end_to_end"] = _extract_end_to_end_section(e08)
    if e09 is not None:
        card["matchgate"] = _extract_matchgate_section(e09)
    return card
