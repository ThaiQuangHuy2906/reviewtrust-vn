"""Train isolation, complete OOF and immutable restart contracts for D-81."""

import json

import numpy as np
import pandas as pd
import pytest

from reviewtrust.models.m1_experimental import RawM1Adapter
from reviewtrust.training.case_position import raw_views
from reviewtrust.training.case_weight import ARMS, evaluate_manifest, validate_config


class Segmenter:
    def normalize_tone(self, text):
        return text

    def segment(self, text):
        return text


def synthetic():
    # Each fold has a unique repeated token. Any cross-fold vocabulary leak is observable.
    texts = [f"foldmarker{i // 8} class{i % 4} Pin pin" for i in range(40)]
    frame = pd.DataFrame({"row_id": [f"train:{i}" for i in range(40)], "split": "train",
                          "label": [i % 4 for i in range(40)], "product_group": [f"g{i // 8}" for i in range(40)],
                          "review_text": texts})
    views = {a: {v: RawM1Adapter(a, Segmenter()).prepare(t) for v, t in raw_views(texts).items()}
             for a in ("A", "C")}
    frame["light_text"] = views["A"]["original"].light_text
    frame["segmented_text"] = views["A"]["original"].segmented_text
    return frame, views, {f"train:{i}": i // 8 for i in range(40)}


def test_fold_isolation_coverage_balanced_and_deterministic_resume(tmp_path, monkeypatch):
    from reviewtrust.training import case_weight as runner

    frame, views, mapping = synthetic()
    factory = runner.make_experimental
    fitted = []

    def audited_factory(policy, *, balanced=False):
        model = factory(policy, balanced=balanced)
        real_fit = model.fit

        def fit(x, y):
            assert len(x) == 32
            held = set(range(5)) - {int(s.split()[0].removeprefix("foldmarker")) for s in x.light_text}
            assert len(held) == 1
            real_fit(x, y)
            word = model.named_steps["features"].named_steps["branches"].named_transformers_["word"]
            assert f"foldmarker{held.pop()}" not in word.vocabulary_
            assert model.named_steps["classifier"].class_weight == ("balanced" if balanced else None)
            fitted.append(model)
            return model

        model.fit = fit
        return model

    monkeypatch.setattr(runner, "make_experimental", audited_factory)
    result, arrays = evaluate_manifest(frame, views, mapping, "gcv5_product", tmp_path, {"test": 1})
    assert len(fitted) == 20 and len({id(m) for m in fitted}) == 20
    assert set(arrays) == set(ARMS)
    assert all(p.shape == (40, 4, 4) and np.isfinite(p).all() for p in arrays.values())
    assert all(sum(f["scoring_rows"] for f in result["models"][a]["folds"]) == 40 for a in ARMS)
    assert result["models"]["A_none"]["slices"]["word_oov:gt_0.25"]["rows"] > 0
    monkeypatch.setattr(runner, "make_experimental", lambda *a, **k: pytest.fail("Completed folds must not fit again"))
    resumed, again = evaluate_manifest(frame, views, mapping, "gcv5_product", tmp_path, {"test": 1})
    assert resumed == result
    for arm in ARMS:
        np.testing.assert_array_equal(arrays[arm], again[arm])
    with pytest.raises(ValueError):
        evaluate_manifest(frame, views, mapping, "gcv5_product", tmp_path, {"test": 2})
    array = next(tmp_path.rglob("probabilities.npy"))
    array.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="fingerprint"):
        evaluate_manifest(frame, views, mapping, "gcv5_product", tmp_path, {"test": 1})


@pytest.mark.parametrize("defect", ["group", "mapping", "rows", "labels", "views", "view_order"])
def test_bad_inputs_fail_before_fit(tmp_path, monkeypatch, defect):
    from reviewtrust.training import case_weight as runner

    frame, views, mapping = synthetic()
    if defect == "group":
        frame["product_group"] = "same"
    elif defect == "mapping":
        mapping.pop("train:0")
    elif defect == "rows":
        frame = frame.iloc[::-1]
    elif defect == "labels":
        frame["label"] = 0
    elif defect == "views":
        views["C"]["upper"] = views["C"]["upper"].iloc[:-1]
    else:
        views["C"]["upper"] = views["C"]["upper"].iloc[::-1]
    monkeypatch.setattr(runner, "make_experimental", lambda *a, **k: pytest.fail("Invalid input must not fit"))
    with pytest.raises(ValueError):
        evaluate_manifest(frame, views, mapping, "gcv5_product", tmp_path, {})


def test_interruption_between_completed_jobs_can_resume(tmp_path):
    frame, views, mapping = synthetic()

    def interrupted(progress):
        raise InterruptedError("synthetic interruption after persisted fold")

    with pytest.raises(InterruptedError):
        evaluate_manifest(frame, views, mapping, "cv5_row", tmp_path, {}, progress=interrupted)
    assert len(list(tmp_path.rglob("result.json"))) == 1
    result, _ = evaluate_manifest(frame, views, mapping, "cv5_row", tmp_path, {})
    assert len(result["models"]["A_none"]["folds"]) == 5


def test_config_is_closed_before_corpus_access():
    import yaml

    from reviewtrust.training.case_weight import CONFIG

    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    validate_config(config)
    config["seed"] = 13
    with pytest.raises(ValueError):
        validate_config(config)
    assert "review_text" not in json.dumps(config)


def test_two_fresh_runs_have_identical_probabilities(tmp_path):
    frame, views, mapping = synthetic()
    _, first = evaluate_manifest(frame, views, mapping, "cv5_row", tmp_path / "first", {})
    _, second = evaluate_manifest(frame, views, mapping, "cv5_row", tmp_path / "second", {})
    for arm in ARMS:
        np.testing.assert_array_equal(first[arm], second[arm])


def test_wrong_classifier_class_order_cannot_be_scored(tmp_path, monkeypatch):
    from reviewtrust.training import case_weight as runner

    factory = runner.make_experimental

    def wrong(policy, *, balanced=False):
        model = factory(policy, balanced=balanced)
        real_fit = model.fit

        def fit(x, y):
            real_fit(x, y)
            model.named_steps["classifier"].classes_ = np.array([1, 0, 2, 3])
            return model

        model.fit = fit
        return model

    monkeypatch.setattr(runner, "make_experimental", wrong)
    frame, views, mapping = synthetic()
    with pytest.raises(ValueError, match="class order"):
        evaluate_manifest(frame, views, mapping, "cv5_row", tmp_path, {})
    assert not list(tmp_path.rglob("probabilities.npy"))
    # A failed job is recorded and never silently refit beyond the finite budget.
    with pytest.raises(ValueError, match="Incomplete fold"):
        evaluate_manifest(frame, views, mapping, "cv5_row", tmp_path, {})
