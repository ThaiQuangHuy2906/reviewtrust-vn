"""VietTrust-Shopee-Extra v1: plan, collect, finalize, audit and export an annotation batch (decision D-40).

Usage:
    python -X utf8 -I scripts/shopee_extra.py plan     configs/data/shopee_extra_v1.yaml
    python -X utf8 -I scripts/shopee_extra.py collect  configs/data/shopee_extra_v1.yaml data pilot|main
    python -X utf8 -I scripts/shopee_extra.py facts    configs/data/shopee_extra_v1.yaml data pilot|main reproducibility/SHOPEE_EXTRA_V1_FACTS.json
    python -X utf8 -I scripts/shopee_extra.py finalize data pilot|main
    python -X utf8 -I scripts/shopee_extra.py audit    data pilot|main
    python -X utf8 -I scripts/shopee_extra.py export-annotation data pilot|main [size]

Private outputs under data/external/shopee/v1/<stage>/: per-product checkpoints (``products/``, ``skipped/``),
``pool.jsonl``, ``pool.csv``, ``manifest.json`` (SHA-256 of every file), ``quarantine.json``, ``annotation/``.
Public output: the facts JSON (counts only). ``collect`` resumes from the checkpoints and sends no request for a
finished product. It currently stops before any request because the Shopee source is blocked (D-40); the
remaining commands work on whatever has been collected (today: nothing) and on fixtures in the tests.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.constants import EVAL_CATEGORY
from reviewtrust.data.access import AccessStopped
from reviewtrust.data.annotation_io import Item, label_config, to_tasks
from reviewtrust.data.eval_sets import ProtectedRows
from reviewtrust.data.extra_pool import (
    CollectionPlan,
    PoolStore,
    collect_pool,
    overlap_audit,
    pool_facts,
    pool_records,
    select_annotation_batch,
    to_csv,
)
from reviewtrust.data.fingerprints import sha256_bytes, sha256_file
from reviewtrust.data.live import LIVE_PATHS, load_live
from reviewtrust.data.shopee import OBSERVED_BLOCKS, PROBE_REQUESTS, shopee_source
from reviewtrust.data.storage import atomic_write, json_bytes, write_once
from reviewtrust.data.visd4sa import load_visd4sa
from reviewtrust.data.vispam import load_benchmark
from reviewtrust.text.informal import load_informal_tokens

ROOT = Path(__file__).resolve().parents[1]
CSV_COLUMNS = ("record_id", "product_type", "product_name", "rating", "review_time", "sample_components",
               "context_status", "label_status", "review_text")
SHOPEE_ITEM = re.compile(r"-i\.(\d+)\.(\d+)")


def store_for(data: Path, stage: str) -> PoolStore:
    if stage not in ("pilot", "main"):
        raise SystemExit("stage must be pilot or main")
    return PoolStore(data / "external" / "shopee" / "v1" / stage)


def cmd_plan(config: Path) -> None:
    plan = CollectionPlan.from_yaml(config)
    quota = sum(plan.quotas.values())
    checks = {"quota_products": quota, "max_products": plan.max_products,
              "max_reviews_if_every_product_full": quota * plan.max_unique_per_product,
              "max_reviews_cap": plan.max_reviews, "pilot": [plan.pilot_products, plan.pilot_reviews_per_product],
              "quota_within_cap": quota <= plan.max_products}
    print(json.dumps(checks, indent=1))


def cmd_collect(config: Path, data: Path, stage: str) -> None:
    plan = CollectionPlan.from_yaml(config)
    informal = load_informal_tokens(ROOT / "configs" / "text" / "informal_lexicon_v0.yaml")
    try:
        source = shopee_source()
        stats = collect_pool(source, plan, store_for(data, stage), pilot=stage == "pilot", informal=informal)
    except AccessStopped as stop:
        print(json.dumps({"status": "stopped", "outcome": stop.outcome, "detail": str(stop),
                          "observed": list(OBSERVED_BLOCKS)}, ensure_ascii=False, indent=1))
        raise SystemExit(3) from stop
    print(json.dumps({"products_kept": stats.products_kept, "reviews_kept": stats.reviews_kept,
                      "resumed": stats.resumed, "skipped": dict(stats.skipped)}, indent=1))


def pool_lines(records: list[dict[str, object]]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records).encode("utf-8")


def cmd_finalize(data: Path, stage: str) -> None:
    """Freeze pool.jsonl, pool.csv and manifest.json once collection of the stage is complete."""
    store = store_for(data, stage)
    records = pool_records(store)
    if not records:
        raise SystemExit("nothing collected: the pool is not frozen (an empty frozen file would block the real one)")
    write_once(store.root / "pool.jsonl", pool_lines(records))
    write_once(store.root / "pool.csv", to_csv(records, CSV_COLUMNS))
    files = {p.relative_to(store.root).as_posix(): sha256_file(p) for p in sorted(store.root.rglob("*"))
             if p.is_file() and p.name != "manifest.json"}
    write_once(store.root / "manifest.json", json_bytes({"stage": stage, "records": len(records), "files": files}))
    print(json.dumps({"records": len(records), "pool_sha256": files["pool.jsonl"]}))


def cmd_facts(config: Path, data: Path, stage: str, facts_path: Path) -> None:
    """Public, text-free facts of the current state; freezes nothing."""
    plan = CollectionPlan.from_yaml(config)
    store = store_for(data, stage)
    records = pool_records(store)
    lines = pool_lines(records)
    probe = data / "external" / "shopee" / "v1" / "probe"
    facts = {
        "generator": "scripts/shopee_extra.py (VietTrust)", "dataset": plan.dataset, "version": plan.version,
        "stage": stage, "decision": "D-40", "role": "unlabelled development pool; never Test or holdout",
        "config_sha256": sha256_file(config),
        "target": {"pilot": [plan.pilot_products, plan.pilot_reviews_per_product],
                   "main": {"products": sum(plan.quotas.values()), "reviews": 3000},
                   "quotas": dict(plan.quotas), "cap": [plan.max_products, plan.max_reviews]},
        "source_status": {"status": "stopped", "observed": list(OBSERVED_BLOCKS), "requests_sent": PROBE_REQUESTS,
                          "evidence_sha256": {p.name: sha256_file(p) for p in sorted(probe.glob("*.*"))}},
        "pool": pool_facts(records, store.skipped()),
        "pool_jsonl_sha256": sha256_bytes(lines),
        "labelled_by_humans": 0,
    }
    atomic_write(facts_path, json_bytes(facts))
    print(json.dumps({"records": len(records), "facts": str(facts_path)}))


def protected_texts(data: Path) -> dict[str, list[str]]:
    """Every text a development record must not copy: benchmark Dev/Test, UIT Test, Eval, Anchor and Live."""
    repo = data / "raw" / "vispamdetection"
    bench = load_benchmark(repo, splits=("train", "dev", "test"), with_labels=False)
    protected = ProtectedRows.from_manifests(data / "manifests")
    by_row = dict(zip(bench["row_id"], bench["review_text"], strict=True))
    out = {f"vispam_{s}": bench.loc[bench["split"] == s, "review_text"].tolist() for s in ("train", "dev", "test")}
    out["visd4sa_test"] = [c.text for c in load_visd4sa(data / "raw" / "UIT-ViSD4SA", "test")]
    out["viettrust_eval_and_anchor"] = [by_row[r] for r in sorted(protected.rows(("dev", "test")))]
    out["viettrust_live"] = [r["text"] for v in ("v1", "v3") for r in load_live(data / LIVE_PATHS[v], v).reviews]
    return out


def cmd_audit(data: Path, stage: str) -> None:
    store = store_for(data, stage)
    records = pool_records(store)
    bench = load_benchmark(data / "raw" / "vispamdetection", splits=("train", "dev", "test"), with_labels=False)
    item_ids = {m.group(2) for k in bench["product_key"] for m in [SHOPEE_ITEM.search(k)] if m}
    reasons, summary = overlap_audit(records, protected_texts(data), item_ids,
                                     bench["product_description"].unique().tolist(),
                                     bench["product_name"].unique().tolist())
    atomic_write(store.root / "quarantine.json", json_bytes({k: v for k, v in reasons.items() if v}))
    print(json.dumps(summary, indent=1))


def cmd_export(data: Path, stage: str, size: int) -> None:
    store = store_for(data, stage)
    records = pool_records(store)
    if not records:
        raise SystemExit("nothing collected: no annotation batch is exported (an empty frozen batch would block the real one)")
    quarantine_path = store.root / "quarantine.json"
    if not quarantine_path.exists():
        raise SystemExit("run the audit first: quarantined records must be excluded")
    quarantined = set(json.loads(quarantine_path.read_text(encoding="utf-8")))
    chosen = select_annotation_batch(records, quarantined, size=size)
    by_id = {r["record_id"]: r for r in records}
    items = [Item({"record_id": rid}, by_id[rid]["review_text"], by_id[rid]["product_name"] or "", EVAL_CATEGORY)
             for rid in chosen]  # flags and ratings are not shown
    tasks, key = to_tasks(items)
    out = store.root / "annotation"
    write_once(out / "batch1.tasks.json", json_bytes(tasks))
    write_once(out / "batch1.key.json", json_bytes(key))
    for task in ("spam", "aspect"):
        write_once(out / f"batch1.{task}.config.xml", (label_config(task) + "\n").encode("utf-8"))
    print(json.dumps({"exported": len(tasks), "products": len({by_id[r]["product_key"] for r in chosen})}))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["plan"] and len(a) == 2:
        cmd_plan(Path(a[1]))
    elif a[:1] == ["collect"] and len(a) == 4:
        cmd_collect(Path(a[1]), Path(a[2]), a[3])
    elif a[:1] == ["facts"] and len(a) == 5:
        cmd_facts(Path(a[1]), Path(a[2]), a[3], Path(a[4]))
    elif a[:1] == ["finalize"] and len(a) == 3:
        cmd_finalize(Path(a[1]), a[2])
    elif a[:1] == ["audit"] and len(a) == 3:
        cmd_audit(Path(a[1]), a[2])
    elif a[:1] == ["export-annotation"] and len(a) in (3, 4):
        cmd_export(Path(a[1]), a[2], int(a[3]) if len(a) == 4 else 150)
    else:
        raise SystemExit(__doc__)
