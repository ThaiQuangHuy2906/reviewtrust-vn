"""Baseline protocol checks use only comments written for these tests."""

import shutil
import unicodedata
from pathlib import Path

import numpy as np
import pytest

from reviewtrust.constants import ASPECTS, PAIRS, POLARITIES
from reviewtrust.data.visd4sa import AspectComment, Span
from reviewtrust.features.tfidf import make_tfidf
from reviewtrust.insight.evaluation import insight_report
from reviewtrust.insight.i1 import (
    Trial,
    UnresolvedTie,
    check_train_support,
    choose_threshold,
    fit_i1,
    make_i1,
    pair_matrix,
    select_trial,
    threshold_pairs,
)
from reviewtrust.insight.lexicon import (
    Lexicon,
    apply_i0,
    apply_ib,
    clause_score,
    mine_lexicon,
    validate_lexicon,
)
from reviewtrust.insight.text import aligned_words, segmented_clauses
from reviewtrust.text.segment import Segmenter


def test_label_order_ib_and_aspect_collapse():
    assert PAIRS == tuple(f"{a}#{p}" for a in ASPECTS for p in POLARITIES)
    assert len(PAIRS) == 30
    for text in ("", "Pin ổn nhưng màn hình tối."):
        output = apply_ib(text)
        assert [(p.pair, p.raw_start, p.raw_end) for p in output] == [("GENERAL#POSITIVE", 0, len(text))]
    gold = [frozenset({"BATTERY#POSITIVE", "BATTERY#NEGATIVE"}), frozenset()]
    pred = [frozenset({"BATTERY#NEUTRAL"}), frozenset()]
    report = insight_report(gold, pred)
    assert report["aspect_f1"]["micro"] == 1
    assert report["pair_micro_f1"] == 0
    assert report["per_aspect"]["BATTERY"]["support"] == 1
    assert report["polarity_set_exact_match"] == 0
    assert report["evidence_hit"]["status"] == "outside_goal1"
    assert insight_report([frozenset()], [frozenset()])["polarity_set_exact_match"] is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("pin không tốt", -1),
        ("không được tốt lắm", -1),
        ("không phải không tốt", 1),
        ("không đẹp không bền", -2),
        ("không có màu nào đẹp", 1),
        ("không những tốt", 1),
        ("không :( tốt", -1),
        ("có tốt không", 1),
        ("chẳng những tốt", 1),
        ("không chỉ tốt", 1),
        ("ko tốt", -1),
        ("hông tốt", -1),
        ("chả tốt", -1),
        ("chưa tốt", -1),
        ("k tốt", -1),
        ("500 k tốt", 1),
        ("500k tốt", 1),
        ("2pin k tốt", -1),
        ("không_khí tốt", 1),
        ("chẳng_hạn tốt", 1),
        ("KHÔNG tốt", -1),
        ("không không không tốt", -1),
    ],
)
def test_d49_first_table_and_negator_edges(text, expected):
    lexicon = Lexicon(
        aspects={"GENERAL": {text.split()[0].lower()}}, polarities={"tốt": 1, "đẹp": 1, "bền": 1}
    )
    assert clause_score(lexicon, text.split()) == expected
    prediction = apply_i0(lexicon, text, segmented_text=text)
    assert len(prediction) == 1
    polarity = "POSITIVE" if expected > 0 else "NEGATIVE" if expected < 0 else "NEUTRAL"
    assert prediction[0].pair == f"GENERAL#{polarity}"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("không đáng tiền", -1),
        ("pin rất tốt", 1),
        ("rất tốt quá", 1),
        ("không ổn", -1),
        ("không phải không ổn", 1),
    ],
)
def test_d49_bigram_table(text, expected):
    lexicon = Lexicon(
        polarities={"tốt": 1, "rất tốt": 1, "tốt quá": 1, "đáng tiền": 1, "ổn": 1, "không ổn": -1}
    )
    assert clause_score(lexicon, text.split()) == expected
    lexicon.aspects = {"GENERAL": {" ".join(text.split()[:2]).lower()}}
    output = apply_i0(lexicon, text, segmented_text=text)
    assert output[0].pair == f"GENERAL#{'POSITIVE' if expected > 0 else 'NEGATIVE'}"


def test_clause_locality_mixed_polarities_and_first_evidence():
    text = "Pin tốt, pin tệ nhưng pin tốt."
    lexicon = Lexicon({"BATTERY": {"pin"}}, {"tốt": 1, "tệ": -1})
    # Callback represents a clause cache lookup, with punctuation already segmented.
    seen = []

    def segment(light):
        seen.append(light)
        return light.replace(",", " ,").replace(".", " .")

    result = apply_i0(lexicon, text, segment_clause=segment)
    assert [r.pair for r in result] == ["BATTERY#POSITIVE", "BATTERY#NEGATIVE"]
    assert text[result[0].raw_start : result[0].raw_end] == "Pin tốt,"
    assert len(seen) == 3
    assert clause_score(lexicon, ["tốt", "tệ"]) == 0
    assert clause_score(lexicon, ["không", "tốt", "tệ"]) == -2


def test_alignment_entity_nfd_whitespace_segmentation_and_source_underscore():
    raw = "  Pin&#32;" + unicodedata.normalize("NFD", "điện thoại") + "\t tốt &amp; bền."
    segmented = "Pin điện_thoại tốt & bền ."
    words = aligned_words(raw, segmented)
    phone = words[1]
    assert unicodedata.normalize("NFC", raw[phone.raw_start : phone.raw_end]) == "điện thoại"
    amp = next(w for w in words if w.text == "&")
    assert raw[amp.raw_start : amp.raw_end] == "&amp;"
    assert len(segmented_clauses(raw, segmented)) == 1
    assert [w.text for w in aligned_words("pin_tốt _ bền", "pin tốt _ bền")] == ["pin", "tốt", "_", "bền"]
    with pytest.raises(ValueError, match="losslessly"):
        aligned_words("pin tốt", "pin tệ")
    with pytest.raises(ValueError, match="omitted"):
        aligned_words("pin tốt", "pin")
    with pytest.raises(ValueError, match="crosses"):
        segmented_clauses("pin tốt, pin bền", "pin tốt,pin bền")


def test_mining_counts_denominator_overlap_and_thresholds():
    text = "pin tốt pin"
    tag = "BATTERY#POSITIVE"
    span = Span(0, 7, tag, True)
    # Two overlapping annotations must not double count the same occurrence/target.
    comment = AspectComment(text, frozenset({tag}), [span, span, Span(0, 999, tag, False)], 1)
    result = mine_lexicon([(comment, text)] * 20)
    assert not any(c.term == "pin" for c in result.candidates)  # 20 / 40 < 0.6
    term = next(c for c in result.candidates if c.term == "pin tốt" and c.target == "BATTERY")
    assert (term.inside, term.total, term.precision) == (20, 20, 1)
    assert not result.reviewed and not result.aspects and not result.polarities
    assert not mine_lexicon([(comment, text)] * 19).candidates
    punctuation = AspectComment("pin .", frozenset({tag}), [Span(0, 5, tag, True)], 0)
    assert {c.term for c in mine_lexicon([(punctuation, "pin .")] * 20).candidates} == {"pin"}
    full = AspectComment("pin", frozenset({tag}), [Span(0, 3, tag, True)], 0)
    empty = AspectComment("pin", frozenset(), [], 0)
    result = mine_lexicon([(full, "pin")] * 21 + [(empty, "pin")] * 14)
    assert next(c.precision for c in result.candidates if c.target == "BATTERY") == 0.6


def test_mining_raw_span_mapping_and_multiple_targets():
    raw = "Pin&#32;" + unicodedata.normalize("NFD", "điện thoại")
    tags = ["BATTERY#POSITIVE", "GENERAL#NEGATIVE"]
    spans = [Span(0, len(raw), t, True) for t in tags]
    comment = AspectComment(raw, frozenset(tags), spans, 0)
    result = mine_lexicon([(comment, "Pin điện_thoại")] * 20)
    assert {c.target for c in result.candidates if c.term == "điện_thoại"} == {
        "BATTERY",
        "GENERAL",
        "POSITIVE",
        "NEGATIVE",
    }
    # A raw span that contains only part of a segmented word cannot contain the term.
    comment = AspectComment(raw, frozenset(tags), [Span(0, 9, tags[0], True)], 0)
    assert not any(
        c.term == "điện_thoại" for c in mine_lexicon([(comment, "Pin điện_thoại")] * 20).candidates
    )


def test_lexicon_validation_rejects_negators_but_keeps_bigrams():
    validate_lexicon(Lexicon({"BATTERY": {"pin"}}, {"không ổn": -1}))
    with pytest.raises(ValueError):
        validate_lexicon(Lexicon(polarities={"không": -1}))


def test_mining_uses_the_selected_tone_table():
    tag = "GENERAL#POSITIVE"
    row = AspectComment("hòa", frozenset({tag}), [Span(0, 3, tag, True)], 0)
    # This injected table deliberately differs from the repository default.
    result = mine_lexicon([(row, "hòa")] * 20, normalize_tone=lambda text: text)
    assert any(c.term == "hòa" for c in result.candidates)


def test_joint_selection_and_incomplete_tie_policy():
    assert select_trial([Trial(1, 0.3, 0.8), Trial(0.5, 0.4, 0.8)]).C == 0.5
    assert select_trial([Trial(0.5, 0.3, 0.8), Trial(0.5, 0.5, 0.8)]).threshold == 0.5
    with pytest.raises(UnresolvedTie):
        select_trial([Trial(0.5, 0.3, 0.8), Trial(0.5, 0.4, 0.8), Trial(0.5, 0.5, 0.7)])
    probs = np.zeros((2, 30))
    probs[0, 0] = 0.4
    probs[1, 0] = 0.3
    gold = np.zeros((2, 30), dtype=int)
    gold[0, 0] = 1
    assert choose_threshold(probs, gold) == 0.4
    assert threshold_pairs(probs, 0.4) == [frozenset({PAIRS[0]}), frozenset()]
    probs[0, 1] = float("nan")
    with pytest.raises(ValueError):
        threshold_pairs(probs, 0.4)


def test_tfidf_and_classifiers_fit_train_only():
    train = np.asarray(
        [["pin đẹp", "pin đẹp"], ["pin bền", "pin bền"], ["pin đẹp", "pin đẹp"], ["pin bền", "pin bền"]],
        dtype=object,
    )
    dev = np.asarray([["CHUA_XUAT_HIEN", "CHUA_XUAT_HIEN"]], dtype=object)
    y = np.asarray([[int((i + j) % 2) for j in range(30)] for i in range(4)])
    check_train_support(y)
    model = make_i1(0.5)
    fit = fit_i1(model, train, y)
    assert fit["converged"] and len(fit["iterations_by_pair"]) == 30
    tfidf = model.named_steps["tfidf"]
    word = tfidf.named_steps["branches"].named_transformers_["word"]
    char = tfidf.named_steps["branches"].named_transformers_["char"]
    vocabulary = dict(word.vocabulary_)
    idf = word.idf_.copy()
    weights = [e.coef_.copy() for e in model.named_steps["classifier"].estimators_]
    model.predict_proba(dev)
    assert word.vocabulary_ == vocabulary
    np.testing.assert_array_equal(word.idf_, idf)
    assert "CHUA_XUAT_HIEN" not in word.vocabulary_
    for estimator, weight in zip(model.named_steps["classifier"].estimators_, weights, strict=True):
        np.testing.assert_array_equal(estimator.coef_, weight)
        assert estimator.solver == "liblinear" and estimator.class_weight is None and estimator.C == 0.5
    assert (word.ngram_range, word.min_df, word.lowercase, word.sublinear_tf) == ((1, 2), 2, False, True)
    assert char.analyzer == "char_wb" and char.ngram_range == (3, 5)
    matrix = make_tfidf().fit_transform(train)
    np.testing.assert_allclose(np.asarray(matrix.multiply(matrix).sum(1)).ravel(), 1)
    with pytest.raises(ValueError):
        check_train_support(np.zeros((4, 30), dtype=int))
    np.testing.assert_array_equal(y, pair_matrix(threshold_pairs(model.predict_proba(train), 0.5)))


@pytest.mark.java
def test_actual_segmenter_clause_path_preserves_raw_evidence():
    if not shutil.which("java") or not Path("models/vncorenlp/VnCoreNLP-1.2.jar").exists():
        pytest.skip("Pinned Java resources are not installed.")
    segmenter = Segmenter()
    raw = unicodedata.normalize("NFD", "Pin") + "&#32;tốt 👩‍💻, nhưng pin tệ."
    seen = []

    def segment(light):
        result = segmenter.segment(segmenter.normalize_tone(light))
        seen.append(result)
        return result

    output = apply_i0(Lexicon({"BATTERY": {"pin"}}, {"tốt": 1, "tệ": -1}), raw, segment_clause=segment)
    assert {p.pair for p in output} == {"BATTERY#POSITIVE", "BATTERY#NEGATIVE"}
    assert "👩‍💻" in seen[0]
    assert raw[output[0].raw_start : output[0].raw_end].endswith(",")
    assert "&#32;" in raw[output[0].raw_start : output[0].raw_end]


def test_configuration_and_owner_review_boundaries(tmp_path):
    import hashlib

    import yaml

    from reviewtrust.insight.lexicon import Candidate
    from reviewtrust.insight.run import _load_reviewed, _review_table, _validate_config

    config = yaml.safe_load(Path("configs/insight/baselines_v4.yaml").read_text(encoding="utf-8"))
    _validate_config(config)
    config["fit_split"] = "dev"
    with pytest.raises(ValueError, match="protocol"):
        _validate_config(config)
    path = tmp_path / "lexicon.yaml"
    path.write_text(yaml.safe_dump({"status": "draft"}), encoding="utf-8")
    assert _load_reviewed(path) is None
    path.write_text(yaml.safe_dump({"status": "reviewed", "reviewed_by": None}), encoding="utf-8")
    with pytest.raises(ValueError):
        _load_reviewed(path)
    resource = {
        "status": "reviewed",
        "reviewed_by": "synthetic_project_review",
        "review_method": "itemwise_editorial_review",
        "review_status": "complete",
        "preprocess_version": "project_light_v2",
        "source": "UIT-ViSD4SA/train",
        "source_sha256": "5c958ea9fea7ce200851d8e358596f98f423c6f80850e348772e820cda76c7a3",
        "aspects": {"BATTERY": ["pin"]},
        "polarities": {"tốt": 1},
    }
    path.write_text(yaml.safe_dump(resource), encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        _load_reviewed(path)
    sidecar = path.with_suffix(".yaml.sha256")
    sidecar.write_text(hashlib.sha256(path.read_bytes()).hexdigest(), encoding="ascii")
    assert _load_reviewed(path).reviewed
    path.write_text(yaml.safe_dump({**resource, "polarities": {"tệ": -1}}), encoding="utf-8")
    with pytest.raises(ValueError):
        _load_reviewed(path)
    table = _review_table([Candidate("=SUM", "BATTERY", 20, 30)]).decode("utf-8-sig")
    assert "'=SUM" in table and "candidate" in table


@pytest.mark.parametrize("polarity", [True, 1.0, "1"])
def test_lexicon_rejects_noninteger_polarity(polarity):
    with pytest.raises(ValueError):
        validate_lexicon(Lexicon(polarities={"tốt": polarity}))


@pytest.mark.parametrize("term", ["rất  tốt", " tốt", "tốt\tquá", "tốt ."])
def test_lexicon_rejects_invisible_or_punctuation_term_edits(term):
    with pytest.raises(ValueError):
        validate_lexicon(Lexicon(polarities={term: 1}))


def test_reviewed_yaml_rejects_string_aspect_list_and_wrong_source(tmp_path):
    import hashlib

    import yaml

    from reviewtrust.data.fingerprints import UIT_FILES
    from reviewtrust.insight.run import _load_reviewed

    path = tmp_path / "lexicon.yaml"
    resource = {
        "status": "reviewed",
        "reviewed_by": "synthetic reviewer",
        "review_status": "complete",
        "preprocess_version": "project_light_v2",
        "source": "UIT-ViSD4SA/train",
        "source_sha256": UIT_FILES["data/train.jsonl"],
        "aspects": {"BATTERY": "pin"},
        "polarities": {"tốt": 1},
    }
    for override in (
        {},
        {"aspects": {"BATTERY": ["pin", "pin"]}},
        {"aspects": {"BATTERY": ["pin"]}, "source_sha256": "0" * 64},
    ):
        path.write_text(yaml.safe_dump({**resource, **override}), encoding="utf-8")
        path.with_suffix(".yaml.sha256").write_text(
            hashlib.sha256(path.read_bytes()).hexdigest(), encoding="ascii"
        )
        with pytest.raises(ValueError):
            _load_reviewed(path)


def test_unconverged_i1_stops_before_prediction():
    import warnings

    from sklearn.exceptions import ConvergenceWarning

    class FailedFit:
        def fit(self, features, gold):
            warnings.warn("synthetic convergence failure", ConvergenceWarning)

    gold = np.asarray([[0] * 30, [1] * 30])
    with pytest.raises(ValueError, match="did not converge"):
        fit_i1(FailedFit(), np.zeros((2, 1)), gold)


def test_runner_fit_never_receives_dev_and_records_selected_C(tmp_path, monkeypatch):
    import hashlib
    import subprocess
    from types import SimpleNamespace

    import yaml

    from reviewtrust.insight import run as runner

    train = [
        AspectComment("pin tốt trainmarker", frozenset(PAIRS), [Span(0, 3, p, True) for p in PAIRS], 0),
        AspectComment("pin tệ trainmarker", frozenset(), [], 0),
    ]
    dev = [AspectComment("pin tốt devmarker", frozenset(PAIRS), [], 0)]
    split_calls, fit_calls = [], []
    root = tmp_path / "data"
    uit = root / "raw/UIT-ViSD4SA/data"
    uit.mkdir(parents=True)
    hashes = {}
    for split in ("train", "dev", "test"):
        payload = f"synthetic-{split}".encode()
        (uit / f"{split}.jsonl").write_bytes(payload)
        hashes[f"data/{split}.jsonl"] = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(runner, "UIT_FILES", hashes)

    def load(root, split):
        split_calls.append(split)
        assert split in ("train", "dev")
        return train if split == "train" else dev

    monkeypatch.setattr(runner, "load_visd4sa", load)
    config = yaml.safe_load(Path("configs/insight/baselines_v4.yaml").read_text(encoding="utf-8"))
    config.pop("review_ledger")
    from reviewtrust.data.storage import json_bytes

    lexicon_path = tmp_path / "lexicon.yaml"
    lexicon_path.write_text(
        yaml.safe_dump(
            {
                "status": "reviewed",
                "review_status": "complete",
                "reviewed_by": "synthetic_project_review",
                "source": "UIT-ViSD4SA/train",
                "source_sha256": hashes["data/train.jsonl"],
                "preprocess_version": "project_light_v2",
                "aspects": {},
                "polarities": {"tốt": 1},
                "candidate_sha256": hashlib.sha256(
                    json_bytes({"status": "mined", "source": "UIT-ViSD4SA/train", "candidates": []})
                ).hexdigest(),
            }
        ),
        encoding="utf-8",
    )
    lexicon_path.with_suffix(".yaml.sha256").write_text(
        hashlib.sha256(lexicon_path.read_bytes()).hexdigest(), encoding="ascii"
    )
    config["lexicon"] = str(lexicon_path)
    config["lexicon_sha256"] = hashlib.sha256(lexicon_path.read_bytes()).hexdigest()
    cache_file = tmp_path / "cache.fixture"
    cache_file.write_bytes(b"synthetic cache")
    config["cache"] = str(cache_file)
    tone = tmp_path / "selected-tone.yaml"
    tone.write_bytes(b"synthetic selected tone table")
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    class Cache:
        def __init__(self, *args, **kwargs):
            self.metadata = {"source_hashes": hashes, "resources": {"synthetic": True}}

        def segment(self, key):
            _, split, index = key.split(":")
            return (train if split == "train" else dev)[int(index)].text

    monkeypatch.setattr(runner, "CachedSegmenter", Cache)
    monkeypatch.setattr(
        runner,
        "Segmenter",
        lambda *args: SimpleNamespace(tone_table_path=tone, normalize_tone=lambda s: s, segment=lambda s: s),
    )

    class Model:
        def __init__(self, C):
            self.C = C
            self.named_steps = {
                "classifier": SimpleNamespace(
                    estimator=SimpleNamespace(get_params=lambda: {"C": C}),
                    estimators_=[SimpleNamespace(n_iter_=np.asarray([1])) for _ in PAIRS],
                )
            }

        def fit(self, features, gold):
            assert len(features) == len(train)
            assert all("trainmarker" in row[0] and "devmarker" not in row[0] for row in features)
            np.testing.assert_array_equal(gold, np.asarray([[1] * 30, [0] * 30]))
            fit_calls.append(self.C)

        def predict_proba(self, features):
            assert len(features) == 1 and "devmarker" in features[0][0]
            return np.full((1, 30), 0.9)

    monkeypatch.setattr(runner, "make_i1", Model)
    original_run = subprocess.run

    def process(command, *args, **kwargs):
        if command[:2] == ["git", "check-ignore"]:
            return subprocess.CompletedProcess(command, 0)
        return original_run(command, *args, **kwargs)

    monkeypatch.setattr(runner.subprocess, "run", process)
    run_dir = tmp_path / "run"
    report = runner.run_baselines(root, run_dir, tmp_path / "report.json", config_path=config_path)
    assert fit_calls == [0.5, 1, 2] and split_calls == ["train", "dev"]
    assert report["selection"]["C"] == 0.5
    assert report["selection"]["threshold"] == 0.5
    assert report["i1_estimator_parameters"]["C"] == 0.5  # Final fitted C is 2.
    assert (run_dir / "selected-tone.yaml").read_bytes() == tone.read_bytes()
    assert len(report["prediction_sha256_by_C"]) == 3
    assert report["completion"] == {"B07": "complete", "B08": "complete", "Goal1": "complete"}
