"""Synthetic agreement checks without private corpus or annotation reads."""

import copy
import json
import runpy
from pathlib import Path

import numpy as np
import pytest

from reviewtrust.data.annotation_io import AnnotationItem
from reviewtrust.data.errors import DataIntegrityError, FrozenArtifactError, SchemaError
from reviewtrust.data.visd4sa import AspectComment, Span
from reviewtrust.evaluation import agreement

REPO = Path(__file__).resolve().parents[1]
PRIVATE = "private-sentinel-do-not-disclose"


def record(row_id, annotator, pairs=()):
    return {
        "row_id": row_id,
        "annotator": annotator,
        "guideline_version": "3.3.0",
        "pairs": [{"pair": pair, "spans": [[2, 5]]} for pair in pairs],
        "note": PRIVATE,
    }


def write_records(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(item) + "\n" for item in records), encoding="utf-8")


@pytest.fixture
def sample(tmp_path, monkeypatch):
    """Replace the verified corpus boundary only, keeping annotations real JSONL."""
    text = "😍 pin " + PRIVATE
    comments = [
        AspectComment(text, frozenset({"BATTERY#POSITIVE"}), [Span(2, 5, "BATTERY#POSITIVE", True)], 0)
        for _ in range(80)
    ]
    indices = np.random.default_rng(2026).choice(np.arange(80), size=50, replace=False)
    items = [AnnotationItem(text, identity={"row_id": f"uit_train:{index}"}) for index in indices]
    monkeypatch.setattr(agreement, "build_items", lambda *args, **kwargs: items)
    monkeypatch.setattr(agreement, "load_visd4sa", lambda *args, **kwargs: comments)
    rows = {
        who: [record(item.identity["row_id"], who, ("BATTERY#POSITIVE",)) for item in items]
        for who in ("SV1", "SV2")
    }
    data = tmp_path / "data"
    for who, records in rows.items():
        write_records(data / "annotations" / f"calib.{who}.jsonl", records)
    return data, rows, comments, items


def test_pair_f1_against_original_gold_and_threshold(sample):
    data, rows, comments, _ = sample
    original = copy.deepcopy(comments)
    # SV1: 35 true pairs, 15 false pairs and 15 missed pairs => F1 = 0.7.
    for item in rows["SV1"][35:]:
        item["pairs"][0]["pair"] = "PRICE#NEGATIVE"
    write_records(data / "annotations/calib.SV1.jsonl", rows["SV1"])
    report = agreement.calibration_agreement(data)
    assert report["status"] == "scored"
    assert report["annotators"]["SV1"]["pair_micro_f1"] == pytest.approx(0.7)
    assert report["annotators"]["SV2"]["pair_micro_f1"] == 1
    assert report["additional_round_required"] is False
    assert report["annotators"]["SV1"]["true_positive"] == 35
    assert report["annotators"]["SV1"]["false_positive"] == 15
    assert report["annotators"]["SV1"]["false_negative"] == 15
    assert report["sample_size"] == 50
    assert comments == original
    assert PRIVATE not in json.dumps(report)
    assert "uit_train:" not in json.dumps(report)
    rows["SV1"][34]["pairs"][0]["pair"] = "PRICE#NEGATIVE"
    write_records(data / "annotations/calib.SV1.jsonl", rows["SV1"])
    assert agreement.calibration_agreement(data)["additional_round_required"] is True


def test_scored_report_records_run_and_code_provenance(sample):
    data, _, _, _ = sample
    report = agreement.calibration_agreement(data)
    assert report["run_id"].startswith("calib-")
    assert len(report["implementation_sha256"]) == 64
    assert len(report["git_commit"]) == 40
    assert type(report["git_dirty"]) is bool
    assert report["run_id"] == agreement.calibration_agreement(data)["run_id"]


def test_reordered_records_align_by_registered_row_id(sample):
    data, rows, comments, items = sample
    index = int(items[0].identity["row_id"].split(":")[1])
    comments[index] = AspectComment(comments[index].text, frozenset({"PRICE#NEGATIVE"}), [], 0)
    for who in rows:
        rows[who][0]["pairs"][0]["pair"] = "PRICE#NEGATIVE"
        write_records(data / "annotations" / f"calib.{who}.jsonl", rows[who][::-1])
    report = agreement.calibration_agreement(data)
    assert report["annotators"]["SV1"]["pair_micro_f1"] == 1
    assert report["gold_support"]["pairs"]["PRICE#NEGATIVE"] == 1


def test_original_invalid_span_tags_still_count(sample):
    data, _, comments, items = sample
    index = int(items[0].identity["row_id"].split(":")[1])
    comments[index] = AspectComment(
        comments[index].text,
        frozenset({"BATTERY#POSITIVE", "PRICE#NEGATIVE"}),
        [Span(0, 999, "PRICE#NEGATIVE", False)],
        1,
    )
    report = agreement.calibration_agreement(data)
    assert report["gold_support"]["pair_assignments"] == 51
    assert report["gold_support"]["invalid_spans"] == 1
    assert report["annotators"]["SV1"]["false_negative"] == 1


def test_missing_annotator_returns_pending_without_scoring(sample, monkeypatch):
    data, _, _, _ = sample
    (data / "annotations/calib.SV1.jsonl").unlink()

    def forbidden(*args, **kwargs):
        raise AssertionError("A pending round must not read labels or corpus.")

    monkeypatch.setattr(agreement, "load_visd4sa", forbidden)
    monkeypatch.setattr(agreement, "build_items", forbidden)
    report = agreement.calibration_agreement(data)
    assert report["status"] == "pending"
    assert report["missing_annotators"] == ["SV1"]
    assert "pair_micro_f1" not in json.dumps(report)
    assert "inter_annotator" not in report
    assert PRIVATE not in json.dumps(report)


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate",
        "missing",
        "foreign",
        "wrong_annotator",
        "unknown_field",
        "span",
        "span_bool",
        "tag",
        "version",
    ],
)
def test_malformed_or_foreign_annotations_are_rejected_privately(sample, mutation):
    data, rows, _, _ = sample
    records = rows["SV1"]
    if mutation == "duplicate":
        records[-1] = copy.deepcopy(records[0])
    elif mutation == "missing":
        records.pop()
    elif mutation == "foreign":
        records[0]["row_id"] = PRIVATE
    elif mutation == "wrong_annotator":
        records[0]["annotator"] = "SV2"
    elif mutation == "unknown_field":
        records[0]["unexpected"] = PRIVATE
    elif mutation == "span":
        records[0]["pairs"][0]["spans"] = [[0, 999]]
    elif mutation == "span_bool":
        records[0]["pairs"][0]["spans"] = [[True, 5]]
    elif mutation == "tag":
        records[0]["pairs"][0]["pair"] = PRIVATE
    else:
        records[0]["guideline_version"] = PRIVATE
    write_records(data / "annotations/calib.SV1.jsonl", records)
    with pytest.raises(SchemaError) as caught:
        agreement.calibration_agreement(data)
    assert PRIVATE not in str(caught.value)
    assert "uit_train:" not in str(caught.value)


@pytest.mark.parametrize("payload", ["{bad-private-sentinel-do-not-disclose", "[]\n", "null\n", "\n"])
def test_bad_jsonl_fails_without_private_values(sample, payload):
    data, _, _, _ = sample
    (data / "annotations/calib.SV1.jsonl").write_text(payload, encoding="utf-8")
    with pytest.raises(SchemaError) as caught:
        agreement.calibration_agreement(data)
    assert PRIVATE not in str(caught.value)


def test_duplicate_json_keys_rejected(sample):
    data, _, _, _ = sample
    path = data / "annotations/calib.SV1.jsonl"
    payload = path.read_text(encoding="utf-8")
    path.write_text(payload.replace('"annotator": "SV1"', '"annotator": "SV2", "annotator": "SV1"', 1))
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data)


def test_fingerprint_failure_precedes_corpus_label_access(sample, monkeypatch):
    data, _, _, _ = sample

    def mismatch(*args, **kwargs):
        raise DataIntegrityError("Fingerprint does not match.")

    def forbidden(*args, **kwargs):
        raise AssertionError("No corpus labels can open after a fingerprint failure.")

    monkeypatch.setattr(agreement, "build_items", mismatch)
    monkeypatch.setattr(agreement, "load_visd4sa", forbidden)
    with pytest.raises(DataIntegrityError):
        agreement.calibration_agreement(data)


def test_sample_must_match_registered_order_and_text(sample):
    data, _, _, items = sample
    items.reverse()
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data)
    items.reverse()
    items[0] = AnnotationItem("different raw text", identity=items[0].identity)
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data)


def test_config_cannot_change_registered_calibration_seed(sample, tmp_path):
    data, _, _, _ = sample
    config = tmp_path / "annotation.yaml"
    config.write_text((REPO / "configs/annotation.yaml").read_text().replace("2026", "2027"))
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data, config_path=config)


def test_nonstandard_json_constants_and_invalid_utf8_rejected(sample):
    data, _, _, _ = sample
    path = data / "annotations/calib.SV1.jsonl"
    original = path.read_bytes()
    path.write_bytes(original.replace(b'"note": "' + PRIVATE.encode() + b'"', b'"note": NaN', 1))
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data)
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data)


def test_annotator_path_overrides_do_not_modify_sources(sample, tmp_path):
    data, _, _, _ = sample
    source = data / "annotations/calib.SV2.jsonl"
    external = tmp_path / "SV2-export.jsonl"
    external.write_bytes(source.read_bytes())
    source.unlink()
    before = external.read_bytes()
    assert agreement.calibration_agreement(data, sv2_path=external)["status"] == "scored"
    assert external.read_bytes() == before


def test_same_input_path_is_not_two_independent_annotators(sample):
    data, _, _, _ = sample
    path = data / "annotations/calib.SV1.jsonl"
    with pytest.raises(SchemaError):
        agreement.calibration_agreement(data, sv1_path=path, sv2_path=path)


def test_kappa_uses_presence_and_polarity_match_uses_both_detected_aspects():
    sv1 = [
        {"BATTERY#POSITIVE", "BATTERY#NEGATIVE"},
        {"BATTERY#POSITIVE"},
        set(),
        set(),
    ]
    sv2 = [{"BATTERY#POSITIVE"}, set(), {"BATTERY#POSITIVE"}, set()]
    report = agreement.agreement_statistics(sv1, sv2)
    aspect = report["aspect_presence"]["BATTERY"]
    assert aspect["kappa"] == 0
    assert aspect["sv1_positive"] == 2
    assert aspect["sv2_positive"] == 2
    assert report["pair_presence"]["BATTERY#POSITIVE"]["kappa"] == 0
    polarity = report["polarity_set_exact_match"]
    assert polarity["support"] == 1
    assert polarity["matches"] == 0
    assert polarity["rate"] == 0
    assert polarity["per_aspect"]["CAMERA"]["rate"] is None
    assert report["pair_presence"]["CAMERA#POSITIVE"]["kappa"] is None


def test_kappa_hand_calculated_negative_value_and_degenerate_cases():
    # Marginal positives = 2 and 1; observed=1/4, expected=1/2 => kappa=-1/2.
    report = agreement.agreement_statistics(
        [{"PRICE#POSITIVE"}, {"PRICE#POSITIVE"}, set(), set()],
        [set(), set(), {"PRICE#POSITIVE"}, set()],
    )
    assert report["aspect_presence"]["PRICE"]["kappa"] == pytest.approx(-0.5)
    constant = agreement.agreement_statistics([{"PRICE#POSITIVE"}] * 2, [{"PRICE#POSITIVE"}] * 2)
    assert constant["pair_presence"]["PRICE#POSITIVE"]["kappa"] is None
    assert constant["pair_presence"]["PRICE#POSITIVE"]["reason"] == "insufficient_class_variation"
    assert constant["polarity_set_exact_match"]["rate"] == 1


@pytest.mark.parametrize("left,right", [([], []), ([set()], []), ([{PRIVATE}], [set()])])
def test_statistics_validate_inputs_without_leaking(left, right):
    with pytest.raises(SchemaError) as caught:
        agreement.agreement_statistics(left, right)
    assert PRIVATE not in str(caught.value)


def test_reports_write_once_with_aggregate_only_content(sample, tmp_path):
    data, _, _, _ = sample
    report = agreement.calibration_agreement(data)
    output = tmp_path / "report/calib.json"
    summary = tmp_path / "agreement.md"
    agreement.write_calibration_agreement(report, output=output, summary=summary)
    assert json.loads(output.read_text(encoding="utf-8")) == report
    rendered = summary.read_text(encoding="utf-8")
    assert "SV1" in rendered and "SV2" in rendered
    assert "upper bound" in rendered
    assert PRIVATE not in rendered
    assert "uit_train:" not in rendered
    before = output.read_bytes(), summary.read_bytes()
    with pytest.raises(FrozenArtifactError):
        agreement.write_calibration_agreement(report, output=output, summary=summary)
    assert before == (output.read_bytes(), summary.read_bytes())
    with pytest.raises(FrozenArtifactError):
        agreement.write_calibration_agreement(report, output=tmp_path / "unused.json", summary=summary)
    assert not (tmp_path / "unused.json").exists()


def test_pending_never_creates_result_artifacts(tmp_path):
    report = agreement.calibration_agreement(tmp_path / "no-data")
    output, summary = tmp_path / "calib.json", tmp_path / "agreement.md"
    with pytest.raises(SchemaError):
        agreement.write_calibration_agreement(report, output=output, summary=summary)
    assert not output.exists() and not summary.exists()


def test_summary_and_json_cannot_share_output_path(sample, tmp_path):
    data, _, _, _ = sample
    report = agreement.calibration_agreement(data)
    output = tmp_path / "shared"
    with pytest.raises(SchemaError):
        agreement.write_calibration_agreement(report, output=output, summary=output)
    assert not output.exists()


def test_cli_pending_and_invalid_inputs_are_safe(sample, tmp_path, capsys):
    data, rows, _, _ = sample
    main = runpy.run_path(str(REPO / "scripts/agreement.py"))["main"]
    output, summary = tmp_path / "calib.json", tmp_path / "agreement.md"
    args = ["calib", str(data), "--output", str(output), "--summary", str(summary)]
    path = data / "annotations/calib.SV1.jsonl"
    path.unlink()
    assert main(args) == 2
    assert "pending" in capsys.readouterr().out.lower()
    assert not output.exists() and not summary.exists()
    rows["SV1"][0]["row_id"] = PRIVATE
    write_records(path, rows["SV1"])
    assert main(args) == 1
    captured = capsys.readouterr()
    assert PRIVATE not in captured.out + captured.err
    assert not output.exists() and not summary.exists()


def test_cli_writes_aggregate_report(sample, tmp_path, capsys):
    data, _, _, _ = sample
    main = runpy.run_path(str(REPO / "scripts/agreement.py"))["main"]
    output, summary = tmp_path / "calib.json", tmp_path / "agreement.md"
    assert main(["calib", str(data), "--output", str(output), "--summary", str(summary)]) == 0
    assert output.exists() and summary.exists()
    captured = capsys.readouterr()
    assert PRIVATE not in captured.out + captured.err
