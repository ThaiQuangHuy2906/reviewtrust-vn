"""Protect the model report generator: formatting, drift, privacy and registered claims."""

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from reviewtrust.evaluation.learning_curves import CurveSource, collect_source, read_fold_record
from reviewtrust.evaluation.model_report import (
    _robustness_metric,
    build_macros,
    check_public_output,
    count,
    dec,
    epoch_means,
    generate_text_assets,
    interval_of,
    latex_table,
    load_metrics,
    macro_name,
    pct,
    render_figures,
    tex_escape,
)

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "reproducibility" / "metrics"
REPORT = ROOT / "docs" / "reports" / "model_report"


def test_vietnamese_number_formatting() -> None:
    assert dec(0.77180108, 4) == "0.7718"
    assert dec(-0.0000265, 3) == "0.000"
    assert dec(-0.0026547, 3) == "−0.003"
    assert pct(0.05153362, signed=True) == "+5.15"
    assert pct(-0.015975, signed=True) == "−1.60"
    assert count(14284) == "14,284"
    assert interval_of([0.1, 0.25], pct) == "[10.00, 25.00]"
    with pytest.raises(TypeError):
        count(True)
    with pytest.raises(ValueError):
        dec(float("nan"))
    with pytest.raises(ValueError):
        interval_of([0.1], pct)


def test_macro_names_and_escaping() -> None:
    assert macro_name("M4", "test", "macro_f1") == "vtMFourTestMacroFOne"
    assert macro_name("C2", "p", "holm") == "vtCTwoPHolm"
    assert tex_escape("PRICE#POSITIVE 5% a_b") == r"PRICE\#POSITIVE 5\% a\_b"


def test_epoch_means_use_only_runs_that_reached_each_epoch() -> None:
    runs = [
        {"history": [{"x": 1.0}, {"x": 0.5}]},
        {"history": [{"x": 3.0}, {"x": 1.5}, {"x": 1.0}]},
    ]
    assert epoch_means(runs, "x") == [(1, 2.0, 2), (2, 1.0, 2), (3, 1.0, 1)]


def test_table_caption_is_above_the_tabular() -> None:
    body = latex_table("Title", "tab:x", "lr", ["A", "B"], [["1", "2"], r"\midrule"], "Note")
    assert body.index(r"\caption{Title}") < body.index(r"\begin{tabularx}")
    assert r"\tablenote{Note}" in body
    assert "1 & 2\\\\" in body


def test_committed_report_assets_match_the_public_metrics() -> None:
    """Regenerate the LaTeX tables and macros; the committed files must be identical."""
    files, _ = generate_text_assets(METRICS)
    assert files, "The generator produced no files."
    for relative, content in files.items():
        committed = (REPORT / relative).read_bytes()
        assert committed == content.encode("utf-8"), f"{relative} differs from the generated UTF-8/LF bytes."
    generated = {path.relative_to(REPORT).as_posix() for path in (REPORT / "tables").glob("*.tex")}
    assert generated == {name for name in files if name.startswith("tables/")}


def test_model_report_uses_pinned_template_bytes() -> None:
    data_report = REPORT.parent / "data_report"
    for relative in ("fit_hcmus.sty", "figures/hcmus_logo.png"):
        assert (REPORT / relative).read_bytes() == (data_report / relative).read_bytes()


def test_registered_claims_are_reported_as_registered() -> None:
    metrics, _ = load_metrics(METRICS)
    macros = build_macros(metrics)
    stats = metrics["e04_guard_stats.json"]["primary_comparisons"]
    assert stats["C1"]["significant"] is True and macros["vtCOnePHolm"] == "0.0020"
    assert stats["C2"]["significant"] is False and macros["vtCTwoPHolm"] == "0.0500"
    hypothesis = (REPORT / "tables" / "hypothesis.tex").read_text(encoding="utf-8")
    assert hypothesis.count("& yes\\\\") == 1 and hypothesis.count("& no\\\\") == 1
    test_main = (REPORT / "tables" / "test_main.tex").read_text(encoding="utf-8")
    assert r"\textbf{77.18}" in test_main


def test_robustness_table_names_the_metric_of_each_transform() -> None:
    """A transform scored with another metric than macro-F1 must say so in the table."""
    metrics, _ = load_metrics(METRICS)
    robustness = metrics["e03_guard_test.json"]["metrics"]["robustness"]
    table = (REPORT / "tables" / "robustness.tex").read_text(encoding="utf-8")
    for key, entry in robustness.items():
        if entry["metric"] != "macro_f1":
            assert f"({entry['metric']})" in table, key
            assert count(int(entry["rows"])) in table, key


def test_robustness_metric_rejects_mixed_metrics() -> None:
    metrics, _ = load_metrics(METRICS)
    robustness = dict(metrics["e03_guard_test.json"]["metrics"]["robustness"])
    key = "guard-robustness-teencode.M4.seed42.jsonl"
    robustness[key] = {**robustness[key], "metric": "NO-SPAM recall"}
    with pytest.raises(ValueError, match="mixes metrics"):
        _robustness_metric(robustness, "teencode")


def test_english_report_tables_hold_no_vietnamese_words() -> None:
    for path in (REPORT / "tables").glob("*.tex"):
        text = path.read_text(encoding="utf-8")
        for word in (" theo ", "KTC"):
            assert word not in text, f"{path.name} contains {word!r}"


def test_generated_outputs_hold_no_row_level_fields() -> None:
    files, _ = generate_text_assets(METRICS)
    for content in files.values():
        check_public_output(content)
    for forbidden in ("row_id", "product_key", "contaminated_items"):
        with pytest.raises(ValueError):
            check_public_output(f"value {forbidden}")
    curves = (METRICS / "learning_curves.json").read_text(encoding="utf-8")
    check_public_output(curves)
    keys: set[str] = set()

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            keys.update(value)
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(json.loads(curves))
    assert not keys & {"logits", "prediction_hashes", "row_ids", "labels", "text"}


def _write_job(directory: Path, history: list[dict[str, float]], best_epoch: int, *,
               seed: int = 42, fold: int = 0, macro_f1: float = 0.7) -> None:
    directory.mkdir(parents=True)
    record = {
        "run_id": directory.name, "seed": seed, "fold": fold, "fit_rows": 90, "stop_rows": 10,
        "score_rows": 50, "best_epoch": best_epoch, "metrics": {"macro_f1": macro_f1},
        "code_identity": {"code_dirty": False},
        "history": [{"epoch": i + 1, **item} for i, item in enumerate(history)],
        "prediction_hashes": {"row_ids.npy": "secret"},
    }
    content = json.dumps(record).encode("utf-8")
    (directory / "result.json").write_bytes(content)
    (directory / "result.sha256").write_text(hashlib.sha256(content).hexdigest() + "\n", encoding="utf-8")


def test_fold_record_keeps_epoch_scalars_only_and_checks_its_hash(tmp_path: Path) -> None:
    job = tmp_path / "N.fold0"
    _write_job(job, [{"train_loss": 0.6, "stop_nll": 0.4}, {"train_loss": 0.3, "stop_nll": 0.35}], 2)
    record = read_fold_record(job)
    assert record["history"][1] == {"epoch": 2, "train_loss": 0.3, "stop_nll": 0.35}
    assert "prediction_hashes" not in record and "secret" not in json.dumps(record)
    (job / "result.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        read_fold_record(job)


def test_fold_record_rejects_a_best_epoch_that_is_not_the_minimum(tmp_path: Path) -> None:
    job = tmp_path / "N.fold0"
    _write_job(job, [{"train_loss": 0.6, "stop_nll": 0.4}, {"train_loss": 0.3, "stop_nll": 0.35}], 1)
    with pytest.raises(ValueError, match="minimum stop NLL"):
        read_fold_record(job)


def test_collect_source_cross_checks_public_fold_evidence(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    (run_dir / "jobs").mkdir(parents=True)
    (run_dir / "summary.json").write_text("{}", encoding="utf-8")
    summary_sha = hashlib.sha256(b"{}").hexdigest()
    histories = [{"train_loss": 0.6, "stop_nll": 0.4}, {"train_loss": 0.3, "stop_nll": 0.35},
                 {"train_loss": 0.2, "stop_nll": 0.38}, {"train_loss": 0.1, "stop_nll": 0.39}]
    for fold in range(2):
        _write_job(run_dir / "jobs" / f"P.seed42.fold{fold}", histories, 2, fold=fold, macro_f1=0.7 + fold / 10)
    source = CurveSource("M5_cv3_row", "M5", "cv3_row", "run", "P.seed", (42,), 2, "rq1_cv.json",
                         ("summary_sha256",))
    public: dict[str, Any] = {"rq1_cv.json": {"summary_sha256": summary_sha, "cv3_row": {"42": {
        "best_epochs": [2, 2], "epochs_run": [4, 4], "fold_macro_f1": [0.7, 0.8]}}}}
    group = collect_source(source, tmp_path, public)
    assert [run["fold"] for run in group["runs"]] == [0, 1]
    public["rq1_cv.json"]["cv3_row"]["42"]["fold_macro_f1"] = [0.7, 0.81]
    with pytest.raises(ValueError, match="fold macro-F1"):
        collect_source(source, tmp_path, public)
    public["rq1_cv.json"]["summary_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="summary hash"):
        collect_source(source, tmp_path, public)


def test_public_learning_curves_match_the_final_epoch_derivation() -> None:
    curves = json.loads((METRICS / "learning_curves.json").read_text(encoding="utf-8"))
    refit = json.loads((METRICS / "e01_refit.json").read_text(encoding="utf-8"))
    best = sorted(run["best_epoch"] for run in curves["groups"]["M4_cv3_row"]["runs"])
    assert best == sorted(refit["final_epochs_derivation"]["M4"]["fold_best_epochs"])
    assert curves["held_out_used"] is False and curves["per_epoch_accuracy_logged"] is False


def test_figures_render_from_public_metrics(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    metrics, _ = load_metrics(METRICS)
    hashes = render_figures(metrics, tmp_path, font_family="DejaVu Sans")
    assert set(hashes) == {"curves_reviewguard.pdf", "curves_r1.pdf", "curves_i2.pdf", "confusion_test.pdf",
                           "reliability_dev.pdf", "test_f1.pdf"}
    for name in hashes:
        assert (tmp_path / name).read_bytes().startswith(b"%PDF")
