"""N07/N08 run M5 and its shuffled control after verifying N03, N04, N05 and N06."""

import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from reviewtrust.data.storage import json_bytes
from reviewtrust.evaluation.bootstrap import paired_cluster_bootstrap
from reviewtrust.text.copy_signal import copy_containment
from reviewtrust.training import context_cv, group_cv, screen
from reviewtrust.training.registry import save_predictions

CONFIG = Path("configs/neural_context_v1.yaml")
ROWS = 18
REVIEW = "Pin sạc tốt"


def context_frame() -> pd.DataFrame:
    """Six groups of three rows; groups 0-2 are 'known', 3-5 'other'; group 4 copies the review."""
    rows = []
    for index in range(ROWS):
        group = index // 3
        description = f"{REVIEW} rất bền" if group == 4 else f"Mô tả số {group} khác hẳn"
        rows.append({
            "row_id": f"train:{index}", "split": "train", "label": index % 4, "light_text": REVIEW,
            "segmented_text": REVIEW, "product_description": description, "description_light": description,
            "product_category": "known" if group < 3 else "other", "product_group": f"group-{group}",
            "copy_containment": copy_containment(REVIEW, description),
        })
    return pd.DataFrame(rows)


def gold() -> np.ndarray:
    return np.arange(ROWS) % 4


def logits_for(row_ids, *, miss: tuple[int, ...] = ()) -> np.ndarray:
    values = np.zeros((len(row_ids), 4), dtype=np.float32)
    for index, row_id in enumerate(row_ids):
        label = int(row_id.split(":")[1]) % 4
        values[index, 0 if label in miss else label] = 3
    return values


def write_summary(directory: Path, summary: dict) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    payload = json_bytes(summary)
    (directory / "summary.json").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    (directory / "summary.sha256").write_text(digest + "\n")
    return digest


def m4_seed(directory: Path, run_prefix: str, seed: int) -> dict:
    folds = []
    pooled = np.zeros((ROWS, 4), dtype=np.float32)
    for fold in range(3):
        ids = [f"train:{index}" for index in range(ROWS) if index // 6 == fold]
        logits = logits_for(ids, miss=() if seed == 42 else (1,))
        run_id = f"{run_prefix}.seed{seed}.fold{fold}"
        hashes = save_predictions(run_id, directory=directory / "predictions", row_ids=np.asarray(ids),
                                  logits=logits, labels=gold()[fold * 6:(fold + 1) * 6])
        folds.append({"run_id": run_id, "prediction_hashes": hashes})
        pooled[fold * 6:(fold + 1) * 6] = logits
    return {"seed": seed, "pooled": screen._report(gold(), pooled), "folds": folds}


def write_references(root: Path, *, eligible: int = ROWS, n04_loss: str = "L0") -> dict[str, tuple[Path, str]]:
    n03_seeds = {str(seed): m4_seed(root / "n03", "N03.M4.phobert.lr2e-05", seed) for seed in (42, 13, 2026)}
    n03 = {"version": "backbone_screen_v1", "status": "complete", "manifest": "cv3_row", "B_star": "phobert",
           "learning_rate": 2e-05, "loss": "L0", "selection_performed": True, "held_out_used": False,
           "finalist_seeds": n03_seeds}
    n04 = {"version": "loss_study_v1", "status": "complete", "selected_loss": n04_loss, "held_out_used": False}
    n05_seeds = {str(seed): m4_seed(root / "n05", "N05.M4.phobert.lr2e-05.L0", seed) for seed in (42, 13, 2026)}
    tables = {name: group_cv.regime_table({seed: item["pooled"] for seed, item in seeds.items()})
              for name, seeds in (("cv3_row", n03_seeds), ("gcv3_product", n05_seeds))}
    n05 = {"version": "group_cv_v1", "status": "complete", "task": "N05", "manifest": "gcv3_product",
           "loss": "L0", "seeds": n05_seeds, "comparison": tables}
    manifest = root / "n06" / context_cv.CACHE_MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"embeddings.npy": "0" * 64}))
    n06 = {"version": "description_cache_v1", "status": "complete", "task": "N06", "backbone": "phobert",
           "train_rows": ROWS, "context_eligible_rows": eligible, "m4_e_required": eligible != ROWS,
           "cache_manifest_sha256": sha256(manifest.read_bytes()).hexdigest()}
    return {name: (root / name, write_summary(root / name, document))
            for name, document in (("n03", n03), ("n04", n04), ("n05", n05), ("n06", n06))}


def write_config(tmp_path: Path, refs: dict, **changes) -> Path:
    document = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for name, prefix in (("n03", "row_reference"), ("n04", "loss_study"), ("n05", "group_reference"),
                         ("n06", "description_cache")):
        directory, digest = refs[name]
        document[f"{prefix}_summary_sha256"] = digest
        document[f"{prefix}_dir" if prefix != "description_cache" else "description_cache_dir"] = str(directory)
    document.update(backbones_config=str(Path("configs/backbones.yaml").resolve()),
                    segmenter_config=str(Path("configs/text/segmenter.yaml").resolve()))
    document.update(changes)
    path = tmp_path / "configs" / "context.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document), encoding="utf-8")
    return path


def fake_refs(tmp_path: Path) -> dict:
    return {name: (tmp_path, "0" * 64) for name in ("n03", "n04", "n05", "n06")}


def install(tmp_path, monkeypatch, *, best_rate: float = 2e-5, eligible: int = ROWS, n04_loss: str = "L0"):
    import torch
    from test_neural import FakeTokenizer

    from reviewtrust.training import neural_runner

    frame = context_frame()
    manifest = {f"train:{index}": index // 6 for index in range(ROWS)}

    def inner(ids, labels, groups, fold, grouped):
        """Group-disjoint stand-in: the first two groups fit, the others stop."""
        first = list(dict.fromkeys(groups))[:2]
        return ([row for row, group in zip(ids, groups) if group in first],
                [row for row, group in zip(ids, groups) if group not in first])

    caches = {f"train:{index}": np.full((1, 768), index, dtype=np.float32) for index in range(ROWS)}
    monkeypatch.setattr(context_cv, "_require_cuda", lambda device: torch.device("cpu"))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda device: "synthetic CPU fixture")
    monkeypatch.setattr(context_cv, "prepared_train", lambda *a, **k: frame.copy())
    monkeypatch.setattr(context_cv, "load_manifest", lambda *a, **k: manifest)
    monkeypatch.setattr(neural_runner, "inner_split", inner)
    monkeypatch.setattr(context_cv, "pinned_tokenizer", lambda *a, **k: (FakeTokenizer(), {"synthetic": "x"}))
    monkeypatch.setattr(context_cv, "load_backbone", lambda *a, **k: pytest.fail("Synthetic orchestration only"))
    monkeypatch.setattr(context_cv, "_description_cache", lambda *a, **k: (caches, {
        "unique_descriptions": 6, "setup_seconds": 1.0, "temporary_for_timing": True}))
    bootstraps = []

    def bootstrap(y, a, b, clusters, metric, n, seed):
        bootstraps.append((n, seed))
        return paired_cluster_bootstrap(y, a, b, clusters, metric, n=20, seed=seed)

    monkeypatch.setattr(context_cv, "paired_cluster_bootstrap", bootstrap)
    data = tmp_path / "data"
    (data / "interim").mkdir(parents=True)
    (data / "interim/segmented_v2.parquet").write_bytes(b"synthetic verified cache")
    refs = write_references(tmp_path, eligible=eligible, n04_loss=n04_loss)
    config = write_config(tmp_path, refs)
    calls = []

    def fit(cfg, fitting, stopping, scoring):
        run_id = cfg.checkpoint_dir.parent.name
        assert all(item.label is None for item in scoring)
        assert not {item.row_id for item in scoring} & {item.row_id for item in [*fitting, *stopping]}
        assert all(item.description_embeddings is not None for item in [*fitting, *stopping, *scoring])
        assert cfg.loss_id == "L0" and cfg.checkpoint_retention == "latest_best"
        calls.append(SimpleNamespace(run_id=run_id, rate=cfg.learning_rate, seed=cfg.seed, fitting=list(fitting),
                                     items=[*fitting, *stopping, *scoring]))
        cfg.checkpoint_dir.mkdir(parents=True)
        (cfg.checkpoint_dir / "best.safetensors").write_bytes(f"weights {run_id}".encode())
        (cfg.checkpoint_dir / "epoch-01.safetensors").write_bytes(b"transient")
        ids = tuple(item.row_id for item in scoring)
        if ".M5shuf." in run_id:
            miss: tuple[int, ...] = (1, 2)
        else:
            miss = () if cfg.learning_rate == best_rate else (1,)
        fold = int(run_id[-1])
        return SimpleNamespace(score_row_ids=ids, score_logits=logits_for(ids, miss=miss), best_epoch=1 + fold,
                               epochs_run=4, best_stop_nll=.5, history=[], runtime_seconds=1.)

    monkeypatch.setattr(context_cv, "train_fold", fit)
    return SimpleNamespace(config=config, data=data, refs=refs, calls=calls, bootstraps=bootstraps,
                           caches=caches, frame=frame)


def test_plan_never_loads_data_or_model(tmp_path, monkeypatch):
    monkeypatch.setattr(context_cv, "prepared_train", lambda *a, **k: pytest.fail("No data in plan"))
    monkeypatch.setattr(context_cv, "load_backbone", lambda *a, **k: pytest.fail("No encoder in plan"))
    plan = context_cv.context_plan(write_config(tmp_path, fake_refs(tmp_path)))
    assert plan["n07_fits"] == 24 and plan["n08_fits"] == 6 and plan["maximum_total_fits"] == 33
    assert plan["fits_started"] == 0 and plan["held_out_used"] is False


@pytest.mark.parametrize("change", [
    {"backbone": "visobert"}, {"loss": "L1"}, {"rate_grid": [1e-5, 2e-5]}, {"rate_grid": ["1e-5", "2e-5", "3e-5"]},
    {"edge_rates": {"low": 5e-6, "high": 4e-5}}, {"screen_seed": 13}, {"finalist_seeds": [42, 2026]},
    {"group_seeds": [13, 42, 2026]}, {"kept_weights_seed": 13}, {"shuffle_seed": 7},
    {"bootstrap_replicates": 1000}, {"bootstrap_seed": 42}, {"batch_size": 32}, {"max_epochs": 5},
    {"group_reference_summary_sha256": "abc"}, {"local_files_only": "no"}, {"device": "cpu"},
])
def test_config_rejects_a_changed_recipe(tmp_path, change):
    with pytest.raises(ValueError):
        context_cv.load_context_config(write_config(tmp_path, fake_refs(tmp_path), **change))


@pytest.mark.parametrize("name", ["n03", "n04", "n05", "n06"])
def test_reference_hash_mismatch_stops_before_corpus_access(tmp_path, monkeypatch, name):
    setup = install(tmp_path, monkeypatch)
    monkeypatch.setattr(context_cv, "prepared_train", lambda *a, **k: pytest.fail("No corpus before references"))
    refs = {**setup.refs, name: (setup.refs[name][0], "f" * 64)}
    with pytest.raises(ValueError, match=f"N0{name[-1]}"):
        context_cv.run_context_cv(write_config(tmp_path, refs), setup.data, tmp_path / "run")
    assert setup.calls == []


@pytest.mark.parametrize("problem", ["manifest", "eligibility", "loss"])
def test_reference_content_stops_before_corpus_access(tmp_path, monkeypatch, problem):
    setup = install(tmp_path, monkeypatch, eligible=ROWS - 1 if problem == "eligibility" else ROWS,
                    n04_loss="L1" if problem == "loss" else "L0")
    if problem == "manifest":
        (setup.refs["n06"][0] / context_cv.CACHE_MANIFEST).write_text("{}")
    monkeypatch.setattr(context_cv, "prepared_train", lambda *a, **k: pytest.fail("No corpus before references"))
    with pytest.raises(ValueError, match="N04" if problem == "loss" else "N06"):
        context_cv.run_context_cv(setup.config, setup.data, tmp_path / "run")
    assert setup.calls == []


def test_rate_choice_and_final_epochs_follow_ml_spec_7_3():
    assert context_cv.choose_rate({1e-5: .7, 2e-5: .71, 3e-5: .69}) == 2e-5
    assert context_cv.choose_rate({1e-5: .7, 2e-5: .7, 3e-5: .69}) == 1e-5
    assert context_cv.choose_rate({5e-6: .72, 1e-5: .72, 2e-5: .7}) == 5e-6
    assert context_cv.final_epochs([1, 2, 2, 3, 3, 3, 4, 9, 10]) == 3
    assert context_cv.final_epochs([10] * 9) == 10
    with pytest.raises(ValueError):
        context_cv.final_epochs([2] * 6)


def test_shuffle_matches_ml_spec_7_6_by_hand():
    rows = [
        ("g-b", "A", "x  b"), ("g-a", "A", "a one"), ("g-a", "A", "a two"), ("g-a", "B", "a  two"),
        ("g-c", "A", "c"), ("g-c", "B", "c"), ("g-c", "B", "c"), ("g-d", "C", "d1"), ("g-d", "C", "d2"),
        ("g-g", "D", "g"), ("g-e", "D", "e"), ("g-f", "D", "f"),
    ]
    frame = pd.DataFrame([{"row_id": f"train:{index}", "product_group": group, "product_category": name,
                           "product_description": text} for index, (group, name, text) in enumerate(rows)])
    mapping, meta = context_cv.shuffled_sources(frame, 42)
    # A = {g-a, g-b}; g-c is mostly B, so B and C are single-group categories; D = {g-e, g-f, g-g}.
    # With two groups the shift swaps them; "a two" is the canonical text of g-a (first at train:2).
    assert [mapping[f"train:{index}"] for index in range(4)] == ["train:2", "train:0", "train:0", "train:0"]
    assert all(mapping[f"train:{index}"] == f"train:{index}" for index in range(4, 9))
    generator = np.random.default_rng(42)
    generator.permutation(2)  # category A draws first; B and C draw nothing
    order = [["g-e", "g-f", "g-g"][int(index)] for index in generator.permutation(3)]
    first = {"g-e": "train:10", "g-f": "train:11", "g-g": "train:9"}
    for index, group in enumerate(order):
        assert mapping[first[group]] == first[order[(index + 1) % 3]] != first[group]
    assert meta == {"groups": 7, "categories": 4, "single_group_categories": 2, "multi_category_groups": 2,
                    "rows_with_other_group_description": 7, "rows_keeping_own_description": 5,
                    "moved_rows_outside_own_category": 1}
    assert context_cv.shuffled_sources(frame, 42) == (mapping, meta)


def test_middle_rate_runs_30_fits_keeps_seed42_group_models_and_resumes(tmp_path, monkeypatch):
    setup = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    result = context_cv.run_context_cv(setup.config, setup.data, output)
    assert result["status"] == "complete" and result["total_fits"] == 30 and len(setup.calls) == 30
    assert result["selected_learning_rate"] == 2e-5 and result["edge_rule_rate"] is None
    assert [call.seed for call in setup.calls[:9]] == [42] * 9
    assert sorted({call.rate for call in setup.calls[:9]}) == [1e-5, 2e-5, 3e-5]
    assert all(call.rate == 2e-5 for call in setup.calls[9:])
    assert sum(".M5shuf." in call.run_id for call in setup.calls) == 6
    kept = sorted(path.parent.parent.name for path in output.rglob("*.safetensors"))
    assert kept == [f"N07.M5.phobert.gcv3_product.lr2e-05.seed42.fold{fold}" for fold in range(3)]
    for item in result["kept_fold_models"].values():
        assert sha256((output / item["path"]).read_bytes()).hexdigest() == item["sha256"]
    assert result["final_epochs_M5"] == 2
    assert result["shuffle"]["rows_with_other_group_description"] == ROWS
    assert set(result["rq1_bootstrap"]) >= {"m5_minus_m4_cv3_row", "m5_minus_m4_gcv3_product",
                                            "row_gain_minus_group_gain", "m5_minus_m5_shuffled_cv3_row"}
    assert "replicates" not in result["rq1_bootstrap"]["m5_minus_m4_cv3_row"]
    assert set(setup.bootstraps) == {(2000, 2026)} and len(setup.bootstraps) == 6
    assert all(item["cv_rule_met"] is True for item in result["promotion_cv_inputs"].values())
    text = json.dumps(result, ensure_ascii=False)
    assert "train:" not in text and REVIEW not in text and "group-" not in text
    monkeypatch.setattr(context_cv, "train_fold", lambda *a: pytest.fail("Completed fits must not run again"))
    monkeypatch.setattr(context_cv, "pinned_tokenizer", lambda *a, **k: pytest.fail("No tokenizer on resume"))
    assert context_cv.run_context_cv(setup.config, setup.data, output) == result


@pytest.mark.parametrize(("best", "edge"), [(1e-5, 5e-6), (3e-5, 5e-5)])
def test_edge_winner_adds_one_rate(tmp_path, monkeypatch, best, edge):
    setup = install(tmp_path, monkeypatch, best_rate=best)
    result = context_cv.run_context_cv(setup.config, setup.data, tmp_path / "run")
    assert result["total_fits"] == 33 and len(setup.calls) == 33
    assert result["edge_rule_rate"] == f"{edge:.0e}" and result["selected_learning_rate"] == best
    assert [call.rate for call in setup.calls[9:12]] == [edge] * 3
    assert set(result["rate_screen"]) == {f"{rate:.0e}" for rate in (1e-5, 2e-5, 3e-5, edge)}


def test_m5_inputs_use_fold_vocabulary_and_shuffled_context(tmp_path, monkeypatch):
    setup = install(tmp_path, monkeypatch)
    context_cv.run_context_cv(setup.config, setup.data, tmp_path / "run")
    mapping, _ = context_cv.shuffled_sources(setup.frame, 42)
    light = dict(zip(setup.frame["row_id"], setup.frame["light_text"]))
    description = dict(zip(setup.frame["row_id"], setup.frame["description_light"]))
    category = dict(zip(setup.frame["row_id"], setup.frame["product_category"]))
    unknown = 0
    for call in setup.calls:
        vocabulary = {name: index + 1 for index, name in enumerate(sorted({
            category[item.row_id] for item in call.fitting}))}
        shuffled = ".M5shuf." in call.run_id
        for item in call.items:
            source = mapping[item.row_id] if shuffled else item.row_id
            assert np.array_equal(item.description_embeddings, setup.caches[source])
            assert item.copy_containment == pytest.approx(copy_containment(light[item.row_id], description[source]))
            assert item.category_id == vocabulary.get(category[item.row_id], 0)
            unknown += item.category_id == 0
    assert unknown > 0  # fold 2 fits only "known" rows, so "other" rows map to index 0
    original = dict(zip(setup.frame["row_id"], setup.frame["copy_containment"]))
    assert any(item.copy_containment != original[item.row_id]
               for call in setup.calls if ".M5shuf." in call.run_id for item in call.items)


def test_session_limit_stops_between_fits_without_a_summary(tmp_path, monkeypatch):
    setup = install(tmp_path, monkeypatch)
    output = tmp_path / "run"
    partial = context_cv.run_context_cv(setup.config, setup.data, output, max_new_fits=4)
    assert partial["status"] == "pending" and len(setup.calls) == 4
    assert not (output / "summary.json").exists()
    result = context_cv.run_context_cv(setup.config, setup.data, output)
    assert len(setup.calls) == 30 and result["total_fits"] == 30


def test_unrelated_output_directory_is_refused(tmp_path, monkeypatch):
    setup = install(tmp_path, monkeypatch)
    output = tmp_path / "busy"
    output.mkdir()
    (output / "keep.txt").write_text("unrelated")
    with pytest.raises(ValueError, match="output"):
        context_cv.run_context_cv(setup.config, setup.data, output)
    assert (output / "keep.txt").read_text() == "unrelated"
