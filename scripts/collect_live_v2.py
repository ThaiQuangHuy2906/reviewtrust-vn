"""Collect VietTrust-Live v2 under its pre-registered rule (decision D-33, ``configs/live/live_v2.yaml``).

Usage:
    python -X utf8 -I scripts/collect_live_v2.py configs/live/live_v2.yaml data reproducibility/LIVE_V2_FACTS.json
    python -X utf8 -I scripts/collect_live_v2.py configs/live/live_v2.yaml data --plan    # no request: cap check

Before any request the script checks the cap against the earlier frozen versions (hash-checked) and refuses to run
if the quota could exceed it. A rerun after an interruption reuses the cached responses in ``data/live/v2/raw`` and
sends no data request twice. If the dataset file already exists the script only validates it. It prints counts
only, so nobody reads a review before the blind labelling pass (ROADMAP A06).
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.data.errors import CollectionStopped
from reviewtrust.data.live import LIVE_PATHS, load_live, validate_live
from reviewtrust.data.storage import atomic_write, json_bytes
from reviewtrust.data.tiki import (
    TZ,
    CachedApi,
    PoliteClient,
    Rule,
    check_robots,
    collect,
    facts,
    norm_name,
    write_dataset,
)


def main(rule_path: Path, data: Path, facts_path: Path | None) -> None:
    rule = Rule.from_yaml(rule_path)
    earlier = [load_live(data / LIVE_PATHS[v], v) for v in rule.exclude_versions]
    used_products = sum(len(e.products) for e in earlier)
    used_reviews = sum(len(e.reviews) for e in earlier)
    quota = sum(c.quota for c in rule.categories)
    plan = {
        "rule_sha256": rule.sha256,
        "earlier_products": used_products,
        "earlier_reviews": used_reviews,
        "quota_products": quota,
        "max_new_reviews": quota * rule.max_reviews_per_product,
        "cap": {"products": rule.max_total_products, "reviews": rule.max_total_reviews},
    }
    if (
        used_products + quota > rule.max_total_products
        or used_reviews + quota * rule.max_reviews_per_product > rule.max_total_reviews
    ):
        raise SystemExit(f"rule exceeds the cap: {plan}")
    if facts_path is None:
        print(json.dumps(plan, indent=1))
        return
    out_dir = data / "live" / rule.version
    target = out_dir / f"viettrust_live_{rule.version}.json"
    if target.exists():
        ds = load_live(target, rule.version, verify=False)
        print(
            json.dumps(
                validate_live(
                    ds,
                    since=rule.reviews_since.isoformat(),
                    min_reviews=rule.min_text_reviews,
                    max_reviews=rule.max_reviews_per_product,
                ),
                ensure_ascii=False,
                indent=1,
            )
        )
        return
    client = PoliteClient(rule)
    api = CachedApi(client, out_dir / "raw")
    collected_on = dt.datetime.now(TZ).date().isoformat()
    try:
        robots = check_robots(client, rule)
        result = collect(
            api,
            rule,
            {int(p["product_id"]) for e in earlier for p in e.products},
            {norm_name(str(p["name"])) for e in earlier for p in e.products},
        )
    except CollectionStopped as stop:
        raise SystemExit(f"stopped by rule after {client.sent} requests: {stop}") from stop
    path, digest = write_dataset(out_dir, rule, result, collected_on)
    summary = facts(rule, result, client, api, robots, digest, collected_on)
    validation = validate_live(
        load_live(path, rule.version, verify=False),
        since=rule.reviews_since.isoformat(),
        min_reviews=rule.min_text_reviews,
        max_reviews=rule.max_reviews_per_product,
    )
    summary["validation"] = {k: validation[k] for k in ("placeholders", "same_text_repeated_within_product")}
    atomic_write(facts_path, json_bytes(summary))
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "requests_sent",
                    "retries",
                    "cache_hits",
                    "products",
                    "reviews",
                    "categories",
                    "ratings",
                    "review_years",
                    "order_check",
                    "cross_page_duplicates_dropped",
                    "dataset_sha256",
                )
            },
            ensure_ascii=False,
            indent=1,
        )
    )


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 3 and args[2] == "--plan":
        main(Path(args[0]), Path(args[1]), None)
    elif len(args) == 3:
        main(Path(args[0]), Path(args[1]), Path(args[2]))
    else:
        raise SystemExit(__doc__)
