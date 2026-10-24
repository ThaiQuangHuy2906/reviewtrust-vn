"""VietTrust-Extra v1 (decision D-41): plan, collect, audit, facts, finalize and export for a verified source.

Usage (CONFIG is configs/data/<source>_extra_v1.yaml with source tiki, tgdd or hoangha):
    python -X utf8 -I scripts/extra_pool.py plan     CONFIG
    python -X utf8 -I scripts/extra_pool.py collect  CONFIG data pilot|main
    python -X utf8 -I scripts/extra_pool.py audit    CONFIG data pilot|main
    python -X utf8 -I scripts/extra_pool.py facts    CONFIG data reproducibility/<SOURCE>_EXTRA_V1_FACTS.json
    python -X utf8 -I scripts/extra_pool.py finalize CONFIG data pilot|main [TAG]
    python -X utf8 -I scripts/extra_pool.py export-annotation CONFIG data main [size]

Private outputs under data/external/<source>/v1/: ``raw/`` (reduced, sanitized responses and the robots.txt read
by each run), ``<stage>/products/`` and ``<stage>/skipped/`` (write-once checkpoints), ``<stage>/runs/`` (one
text-free record per run: requests, outcomes, robots hashes, stop reason), ``quarantine.json``, ``pool.jsonl``,
``pool.csv``, ``manifest.json`` and ``annotation/``. Public output: the facts JSON (counts only). ``collect``
resumes from the checkpoints and the cache and sends no request twice; a stop (HTTP 403, challenge, robots,
budget) keeps everything finished before it and exits with code 3.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.constants import EVAL_CATEGORY
from reviewtrust.data.access import AccessPolicy, AccessStopped, DiskCache, GuardedFetcher, urllib_fetch
from reviewtrust.data.annotation_io import Item, label_config, to_tasks
from reviewtrust.data.dedup import dup_key
from reviewtrust.data.extra_pool import (
    TZ,
    CollectionPlan,
    PoolStore,
    ReviewSource,
    collect_pool,
    overlap_audit,
    pool_facts,
    pool_records,
    select_annotation_batch,
    to_csv,
)
from reviewtrust.data.fingerprints import sha256_bytes, sha256_file
from reviewtrust.data.hoangha import HoangHaSource
from reviewtrust.data.protected import benchmark_context, live_products, protected_texts
from reviewtrust.data.storage import atomic_write, json_bytes, write_once
from reviewtrust.data.tgdd import TgddSource
from reviewtrust.data.tiki_extra import TikiSource
from reviewtrust.text.informal import load_informal_tokens

ROOT = Path(__file__).resolve().parents[1]
CSV_COLUMNS = ("record_id", "product_type", "product_name", "rating", "review_time", "sample_components",
               "context_status", "label_status", "review_text")
STAGES = ("pilot", "main")


def load(config: Path) -> tuple[dict[str, Any], CollectionPlan]:
    doc = yaml.safe_load(config.read_text(encoding="utf-8"))
    if doc.get("source") not in ("tiki", "tgdd", "hoangha"):
        raise SystemExit(f"unknown source {doc.get('source')!r}")
    return doc, CollectionPlan.from_yaml(config)


def base_dir(data: Path, cfg: dict[str, Any]) -> Path:
    return data / "external" / str(cfg["source"]) / str(cfg["version"])


def store_for(data: Path, cfg: dict[str, Any], stage: str) -> PoolStore:
    if stage not in STAGES:
        raise SystemExit("stage must be pilot or main")
    return PoolStore(base_dir(data, cfg) / stage)


def cmd_plan(config: Path) -> None:
    cfg, plan = load(config)
    quota = sum(plan.quotas.values())
    print(json.dumps({
        "source": cfg["source"], "config_sha256": sha256_file(config), "quota_products": quota,
        "max_products": plan.max_products, "max_reviews_cap": plan.max_reviews,
        "max_reviews_if_every_product_full": quota * plan.max_unique_per_product,
        "pilot": [plan.pilot_products, plan.pilot_reviews_per_product], "quota_within_cap": quota <= plan.max_products,
        "per_product": [plan.limit_a, plan.limit_b, plan.max_unique_per_product, plan.max_review_pages],
        "min_seconds_between_requests": cfg["budget"]["min_seconds_between_requests"],
    }, indent=1))


def build_source(cfg: dict[str, Any], http: GuardedFetcher, cache: DiskCache) -> ReviewSource:
    if cfg["source"] == "tiki":
        return TikiSource(http, cache)
    if cfg["source"] == "hoangha":
        return HoangHaSource(http, cache, sitemap=cfg["discovery"]["sitemap"])
    return TgddSource(http, cache, sitemap=(cfg.get("discovery") or {}).get("sitemap"))


def exclusions(cfg: dict[str, Any], data: Path) -> tuple[frozenset[str], frozenset[str]]:
    """Product IDs and names never selected (D-41): Live products and benchmark products of the platform."""
    ids: set[str] = set()
    names: set[str] = set()
    rules = cfg.get("exclude") or {}
    if rules.get("viettrust_live"):
        live_ids, live_names = live_products(data)
        ids |= live_ids
        names |= live_names
    if rules.get("vispamreviews_benchmark"):
        ids |= benchmark_context(data, str(cfg["source"]))[0]
    return frozenset(ids), frozenset(names)


def requests_used(data: Path, cfg: dict[str, Any]) -> int:
    """Requests already sent to the source by every recorded run of every stage (the cap is per source)."""
    runs = sorted(base_dir(data, cfg).glob("*/runs/*.json"))
    return sum(int(json.loads(p.read_text(encoding="utf-8")).get("requests_sent") or 0) for p in runs)


def cmd_collect(config: Path, data: Path, stage: str) -> None:
    cfg, plan = load(config)
    store = store_for(data, cfg, stage)
    raw = base_dir(data, cfg) / "raw"
    started = dt.datetime.now(TZ)
    access = cfg["access"]
    used = requests_used(data, cfg)
    cap = cfg["budget"]["cap"]["data_requests"]  # null: no cap (D-43); the runtime limit still applies
    remaining = 10**9 if cap is None else int(cap) - used
    if remaining <= 0:
        raise SystemExit(f"the source's request cap is spent ({used} requests over all runs)")
    policy = dataclasses.replace(AccessPolicy.from_config(cfg), max_requests=remaining)
    http = GuardedFetcher(policy, urllib_fetch({"User-Agent": access["user_agent"]}))
    record: dict[str, Any] = {"stage": stage, "started": started.isoformat(timespec="seconds"),
                              "config_sha256": sha256_file(config), "user_agent": access["user_agent"], "robots": {}}
    status, exit_code = "completed", 0
    stats = None
    source: ReviewSource | None = None
    try:
        delays = []
        for host in access["hosts"]:
            rules, body = http.read_robots(host, access["robots_agent_token"])
            name = host.split("//", 1)[1]
            if body:
                atomic_write(raw / "robots" / f"{name}_{started:%Y%m%dT%H%M%S}.txt", body)
            record["robots"][name] = {"sha256": sha256_bytes(body) if body else None,
                                      "crawl_delay": rules.crawl_delay, "rules": len(rules.rules)}
            delays.append(rules.crawl_delay or 0.0)
        http.policy = dataclasses.replace(
            AccessPolicy.from_config(cfg, max(delays, default=0.0)), max_requests=remaining
        )
        record["requests_before_run"] = used
        record["min_interval_s"] = http.policy.min_interval_s
        cache = DiskCache(raw)
        excluded_ids, excluded_names = exclusions(cfg, data)
        record["excluded_products"] = {"ids": len(excluded_ids), "names": len(excluded_names)}
        informal = load_informal_tokens(ROOT / "configs" / "text" / "informal_lexicon_v0.yaml")
        source = build_source(cfg, http, cache)
        stats = collect_pool(source, plan, store, pilot=stage == "pilot", informal=informal,
                             excluded_ids=excluded_ids, excluded_names=excluded_names)
        record["cache_hits"] = cache.hits
    except AccessStopped as stop:
        status, exit_code = "stopped", 3
        record["stop"] = {"outcome": stop.outcome, "detail": str(stop)}
    finally:
        record.update({"status": status, "ended": dt.datetime.now(TZ).isoformat(timespec="seconds"),
                       "requests_sent": http.sent, "outcomes": dict(http.outcomes)})
        if getattr(source, "counters", None):
            record["source_counters"] = dict(source.counters)  # e.g. D-44 skips of TGDĐ products
        if stats is not None:
            record["stats"] = {"products_kept": stats.products_kept, "reviews_kept_total": stats.reviews_kept,
                               "resumed": stats.resumed, "skipped": dict(stats.skipped),
                               "taken_by_type": dict(stats.taken),
                               "cross_page_duplicates": stats.cross_page_duplicates,
                               "cross_product_duplicates": stats.cross_product_duplicates,
                               "stalled_cursors": stats.stalled_cursors,
                               "order_check": {"adjacent_pairs": stats.order_pairs,
                                               "newer_after_older": stats.order_inversions}}
        write_once(store.root / "runs" / f"{started:%Y%m%dT%H%M%S}.json", json_bytes(record))
        print(json.dumps(record, ensure_ascii=False, indent=1))
    if exit_code:
        raise SystemExit(exit_code)


def within_pool_duplicates(records: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Later records whose text equals (after light normalization) an earlier record of the same pool."""
    seen: set[str] = set()
    out: dict[str, list[str]] = {}
    for r in records:
        key = dup_key(str(r["review_text"]))
        if key in seen:
            out[str(r["record_id"])] = ["exact_text:within_pool"]
        seen.add(key)
    return out


def cmd_audit(config: Path, data: Path, stage: str) -> None:
    cfg, _ = load(config)
    store = store_for(data, cfg, stage)
    records = pool_records(store)
    ids, descriptions, names = benchmark_context(data, str(cfg["source"]))
    reasons, summary = overlap_audit(records, protected_texts(data), ids, descriptions, names)
    for rid, why in within_pool_duplicates(records).items():
        reasons[rid].extend(why)
    summary["within_pool_exact_duplicates"] = sum("exact_text:within_pool" in v for v in reasons.values())
    summary["quarantined"] = sum(bool(v) for v in reasons.values())
    atomic_write(store.root / "quarantine.json", json_bytes({k: v for k, v in reasons.items() if v}))
    atomic_write(store.root / "audit.json", json_bytes(summary))
    print(json.dumps(summary, indent=1))


def stage_facts(store: PoolStore) -> dict[str, Any]:
    records = pool_records(store)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((store.root / "runs").glob("*.json"))]
    audit_path = store.root / "audit.json"
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records).encode("utf-8")
    return {
        "runs": [{k: run.get(k) for k in ("started", "ended", "status", "stop", "requests_sent", "outcomes",
                                          "min_interval_s", "robots", "cache_hits", "excluded_products", "stats", "source_counters",
                                          "config_sha256")} for run in runs],
        "requests_sent_total": sum(int(run.get("requests_sent") or 0) for run in runs),
        "pool": pool_facts(records, store.skipped()),
        "audit": json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else None,
        "pool_records_sha256": sha256_bytes(lines) if records else None,
    }


def cmd_facts(config: Path, data: Path, facts_path: Path) -> None:
    """Public, text-free facts of both stages; freezes nothing."""
    cfg, plan = load(config)
    facts = {
        "generator": "scripts/extra_pool.py (VietTrust)", "dataset": plan.dataset, "version": plan.version,
        "source": cfg["source"], "decision": "D-41", "role": "unlabelled development pool; never Test or holdout",
        "config_sha256": sha256_file(config),
        "target": {"pilot": [plan.pilot_products, plan.pilot_reviews_per_product],
                   "main": cfg["budget"]["main_target"], "quotas": dict(plan.quotas),
                   "cap": [plan.max_products, plan.max_reviews]},
        "stages": {s: stage_facts(store_for(data, cfg, s)) for s in STAGES
                   if (base_dir(data, cfg) / s).exists()},
        "labelled_by_humans": 0,
    }
    atomic_write(facts_path, json_bytes(facts))
    print(json.dumps({s: v["pool"]["records"] for s, v in facts["stages"].items()}))


def cmd_finalize(config: Path, data: Path, stage: str, tag: str | None = None) -> None:
    """Freeze pool.jsonl, pool.csv and manifest.json of the stage. Without a tag they go to the stage folder
    (the first freeze); with a tag (e.g. ``d43``) to ``snapshots/<tag>/``, so a pool that grew under a later
    decision gets a new frozen snapshot and the earlier one stays untouched."""
    cfg, _ = load(config)
    store = store_for(data, cfg, stage)
    records = pool_records(store)
    if not records:
        raise SystemExit("nothing collected: the pool is not frozen (an empty frozen file would block the real one)")
    out = store.root if tag is None else store.root / "snapshots" / tag
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records).encode("utf-8")
    write_once(out / "pool.jsonl", lines)
    write_once(out / "pool.csv", to_csv(records, CSV_COLUMNS))
    skip = {"manifest.json"}
    files = {p.relative_to(store.root).as_posix(): sha256_file(p) for p in sorted(store.root.rglob("*"))
             if p.is_file() and p.name not in skip and (tag is not None or "snapshots" not in p.parts)}
    write_once(out / "manifest.json", json_bytes({"stage": stage, "tag": tag, "records": len(records), "files": files}))
    key = "pool.jsonl" if tag is None else f"snapshots/{tag}/pool.jsonl"
    print(json.dumps({"records": len(records), "tag": tag, "pool_sha256": files[key]}))


def cmd_export(config: Path, data: Path, stage: str, size: int) -> None:
    cfg, _ = load(config)
    store = store_for(data, cfg, stage)
    records = pool_records(store)
    if not records:
        raise SystemExit("nothing collected: no annotation batch is exported")
    quarantine_path = store.root / "quarantine.json"
    if not quarantine_path.exists():
        raise SystemExit("run the audit first: quarantined records must be excluded")
    quarantined = set(json.loads(quarantine_path.read_text(encoding="utf-8")))
    chosen = select_annotation_batch(records, quarantined, size=size)
    by_id = {r["record_id"]: r for r in records}
    items = [Item({"record_id": rid}, by_id[rid]["review_text"], by_id[rid]["product_name"] or "", EVAL_CATEGORY)
             for rid in chosen]  # flags, ratings and sources are not shown
    tasks, key = to_tasks(items)
    out = store.root / "annotation"
    write_once(out / "batch1.tasks.json", json_bytes(tasks))
    write_once(out / "batch1.key.json", json_bytes(key))
    for task in ("spam", "aspect"):
        write_once(out / f"batch1.{task}.config.xml", (label_config(task) + "\n").encode("utf-8"))
    print(json.dumps({"exported": len(tasks), "products": len({by_id[r]["product_key"] for r in chosen}),
                      "labels": "empty (unlabeled)"}))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["plan"] and len(a) == 2:
        cmd_plan(Path(a[1]))
    elif a[:1] == ["collect"] and len(a) == 4:
        cmd_collect(Path(a[1]), Path(a[2]), a[3])
    elif a[:1] == ["audit"] and len(a) == 4:
        cmd_audit(Path(a[1]), Path(a[2]), a[3])
    elif a[:1] == ["facts"] and len(a) == 4:
        cmd_facts(Path(a[1]), Path(a[2]), Path(a[3]))
    elif a[:1] == ["finalize"] and len(a) in (4, 5):
        cmd_finalize(Path(a[1]), Path(a[2]), a[3], a[4] if len(a) == 5 else None)
    elif a[:1] == ["export-annotation"] and len(a) in (4, 5):
        cmd_export(Path(a[1]), Path(a[2]), a[3], int(a[4]) if len(a) == 5 else 150)
    else:
        raise SystemExit(__doc__)
