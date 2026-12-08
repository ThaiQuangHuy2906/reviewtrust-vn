"""Static checks for the VietTrust specification package (repository reviewtrust-vn).

Usage:
    python -I scripts/validate_docs.py . [--course-pdf PATH_TO_ORIGINAL_BRIEF] [--write OUTPUT.json]

Checks Markdown structure, local links and anchors, JSON examples, version strings, stale
terms, consistency between docs and reproducibility/{DATA_FACTS,INSIGHT_DATA_FACTS}.json, the decision,
MatchGate and aggregation fixtures, and the arithmetic used in the specification.
It does not replace tests of the implemented software.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(sys.argv[1]).resolve()
ARGS = sys.argv[2:]
COURSE_PDF = Path(ARGS[ARGS.index("--course-pdf") + 1]) if "--course-pdf" in ARGS else None
WRITE = ARGS[ARGS.index("--write") + 1] if "--write" in ARGS else None
VERSION = "4.2.0"
CORE = [
    "README.md",
    "AGENTS.md",
    "docs/PROJECT_SPEC.md",
    "docs/DATA_SPEC.md",
    "docs/ML_SPEC.md",
    "docs/SYSTEM_SPEC.md",
    "docs/DELIVERABLES.md",
    "docs/REFERENCES.md",
    "docs/PROJECT_GUIDE_VI.md",
    "docs/ROADMAP.md",
    "docs/IMPLEMENTATION_PLAN.md",
]
results: list[dict] = []


def check(name: str, ok: bool, details=None) -> None:
    results.append({"check": name, "passed": bool(ok), "details": details})


def slug(heading: str) -> str:
    """GitHub-style anchor: lowercase, drop punctuation except hyphen/space, spaces to hyphens."""
    h = heading.strip().lower()
    h = re.sub(r"[`*_~]", "", h)
    h = "".join(ch for ch in h if ch.isalnum() or ch in " -" or unicodedata.category(ch).startswith("M"))
    return h.replace(" ", "-")


ignored_directories = {
    ".git",
    ".cache",
    ".venv",
    ".venv-gpu",
    ".venv-ls",
    "venv",
    "node_modules",
    "tmp",
    "artifacts",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "__pycache__",
    "build",
    "dist",
}


def is_ignored_dir(name: str) -> bool:
    """Ignore virtual environments, caches, build trees and private artifact folders."""
    return name in ignored_directories or name.startswith(".venv")


_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def parse_fences(text: str) -> tuple[bool, str]:
    """Strip CommonMark fenced code blocks line-by-line and report whether all fences close."""
    outside: list[str] = []
    open_fence: tuple[str, int] | None = None
    for line in text.splitlines(keepends=True):
        match = _FENCE_RE.match(line)
        if match:
            marker, rest = match.group(1), match.group(2)
            char, length = marker[0], len(marker)
            if open_fence is None:
                if char != "`" or "`" not in rest:
                    open_fence = (char, length)
                    continue
            elif open_fence[0] == char and length >= open_fence[1] and not rest.strip():
                open_fence = None
                continue
        if open_fence is None:
            outside.append(line)
    return open_fence is None, "".join(outside)


md_files = []
for folder, directories, filenames in os.walk(ROOT):
    current = Path(folder)
    directories[:] = [name for name in directories if not is_ignored_dir(name)]
    if current in (ROOT / "data", ROOT / "models"):
        directories.clear()
        filenames = [name for name in filenames if name == "README.md"]
    md_files.extend(current / name for name in filenames if name.endswith(".md"))
md_files.sort()
anchors: dict[Path, set[str]] = {}
stripped_bodies: dict[Path, str] = {}
for p in md_files:
    text = p.read_text(encoding="utf-8")
    rel = p.relative_to(ROOT).as_posix()
    check(f"utf8_no_replacement:{rel}", "�" not in text)
    balanced, body = parse_fences(text)
    check(f"balanced_fences:{rel}", balanced)
    stripped_bodies[p] = body
    anchors[p] = {slug(m.group(2)) for m in re.finditer(r"^(#{1,6})\s+(.*)$", body, flags=re.MULTILINE)}

for p in md_files:
    text = stripped_bodies[p]
    rel = p.relative_to(ROOT).as_posix()
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        path_part, _, anchor = target.partition("#")
        dest = (p.parent / path_part).resolve() if path_part else p
        ok = dest.exists()
        if ok and anchor and dest.suffix == ".md":
            ok = anchor in anchors.get(dest, set())
        check(f"local_link:{rel}->{target}", ok)

# Required repository files
for rel in [
    "README.md",
    "AGENTS.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    ".gitignore",
    "docs/PROJECT_GUIDE_VI.md",
    "docs/ROADMAP.md",
    "docs/IMPLEMENTATION_PLAN.md",
    "reproducibility/decisions.md",
    "reproducibility/DATA_FACTS.json",
    "reproducibility/INSIGHT_DATA_FACTS.json",
    "scripts/data_facts.py",
    "scripts/insight_data_facts.py",
    "reproducibility/LIVE_FACTS.json",
    "scripts/collect_live.py",
    "docs/annotation/HUONG_DAN_GAN_NHAN.md",
    "docs/history/MERGE_v3.0.0_VI.md",
    "docs/proposal/main.tex",
    "docs/proposal/main_en.tex",
    "docs/proposal/VietTrust_Proposal.pdf",
    "docs/proposal/VietTrust_Proposal_EN.pdf",
    "docs/course/course_requirements.pdf",
]:
    check(f"required_file:{rel}", (ROOT / rel).exists())

# Section cross-references such as "ML_SPEC §7.4" must point to an existing numbered heading
SPEC_DOCS = ["PROJECT_SPEC", "DATA_SPEC", "ML_SPEC", "SYSTEM_SPEC", "DELIVERABLES"]
sections = {
    n: set(
        re.findall(
            r"^#{2,3} (\d+(?:\.\d+)?)\.? ",
            (ROOT / "docs" / f"{n}.md").read_text(encoding="utf-8"),
            flags=re.MULTILINE,
        )
    )
    for n in SPEC_DOCS
}
xref_pattern = re.compile(
    r"(PROJECT_SPEC|DATA_SPEC|ML_SPEC|SYSTEM_SPEC|DELIVERABLES)\]?(?:\([^)]*\))?\s?§\s?(\d+(?:\.\d+)?)((?:,\s?§?\d+(?:\.\d+)?)*)"
)
bad_refs = []
for p in md_files:
    for m in xref_pattern.finditer(p.read_text(encoding="utf-8")):
        for n in [m.group(2)] + re.findall(r"\d+(?:\.\d+)?", m.group(3)):
            if n not in sections[m.group(1)]:
                bad_refs.append(f"{p.relative_to(ROOT).as_posix()}: {m.group(1)} §{n}")
check("cross_references_resolve", not bad_refs, bad_refs or None)

# JSON examples
for rel in ["docs/SYSTEM_SPEC.md"]:
    text = (ROOT / rel).read_text(encoding="utf-8")
    for i, block in enumerate(re.findall(r"```json\n(.*?)```", text, flags=re.DOTALL)):
        try:
            json.loads(block)
            check(f"json_example:{rel}:{i}", True)
        except json.JSONDecodeError as e:
            check(f"json_example:{rel}:{i}", False, str(e))

# Version strings
for rel in CORE:
    text = (ROOT / rel).read_text(encoding="utf-8")
    check(f"version_present:{rel}", VERSION in text)

# Stale v1.3.0 terms must not appear as live requirements
allowed_stale = {
    "CHANGELOG.md",
    "docs/history/REVIEW_v2.0.0_VI.md",
    "docs/history/MERGE_v3.0.0_VI.md",
    "docs/history/ADDENDUM_v3.1.0_VI.md",
}
stale_patterns = {
    "CLEAR_NO_SPAM": r"CLEAR_NO_SPAM|CLEAR_SPAM_TYPE",
    "expected_bundle_sha256": r"expected_bundle_sha256",
    "job_token": r"job_token",
    "10,490 Train count used as fact": r"\|\s*NO-SPAM\s*\|\s*10,490",
    "product_relevant flag (replaced by match in 3.1.0)": r"`product_relevant`",
    "eight research questions": r"RQ1[–-]RQ8\b",
    "four aggregation fixtures": r"A1[–-]A4\b",
    "retired research questions RQ6-RQ9 (merged into RQ1-RQ5 in 3.2.0)": r"\bRQ[6-9]\b",
    "nine research questions": r"RQ1[–-]RQ9\b",
}
for name, pat in stale_patterns.items():
    hits = [
        p.relative_to(ROOT).as_posix()
        for p in md_files
        if re.search(pat, p.read_text(encoding="utf-8"))
        and p.relative_to(ROOT).as_posix() not in allowed_stale
    ]
    check(f"no_stale_term:{name}", not hits, hits or None)

# DATA_FACTS consistency
facts = json.loads((ROOT / "reproducibility/DATA_FACTS.json").read_text(encoding="utf-8"))
data_spec = (ROOT / "docs/DATA_SPEC.md").read_text(encoding="utf-8")
for name, digest in facts["archives"].items():
    check(f"archive_hash_in_DATA_SPEC:{name}", digest in data_spec)
for name, digest in facts["files"].items():
    if "preprocessed" in name:
        check(f"benchmark_file_hash_in_DATA_SPEC:{name}", digest in data_spec)
bench = facts["counts_paper_population"]
for split in ["train", "dev", "test"]:
    for label, n in bench[split].items():
        check(f"bench_count_listed:{split}:{label}", f"{n:,}" in data_spec)
totals = {
    lab: sum(bench[s][lab] for s in bench) for lab in ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3", "total"]
}
check(
    "bench_totals",
    totals == {"NO-SPAM": 14600, "SPAM-1": 282, "SPAM-2": 1532, "SPAM-3": 3422, "total": 19836},
    totals,
)
raw = facts["counts_raw"]
check("raw_totals", sum(raw[s]["total"] for s in raw) == 19870)
drop = facts["rows_absent_from_paper_population"]
check("dropped_rows_34", sum(drop[s]["n"] for s in drop) == 34)
ov = facts["paper_population_product_overlap_with_train"]["test"]
check("test_product_overlap_99_3", round(100 * ov["rows_with_seen_product"] / ov["rows"], 1) == 99.3, ov)
check("platform_rows", facts["platform_rows"] == {"shopee": 10843, "tiki": 9027})
check("products_1716", facts["n_products"] == 1716 and facts["n_unique_descriptions"] == 1669)
pg = facts["product_groups"]
check(
    "product_groups_listed",
    pg["groups"] == 1637
    and pg["max_products_per_group"] == 19
    and all(
        f"{pg[k]:,}" in data_spec
        for k in [
            "groups",
            "multi_product_groups",
            "products_in_multi_product_groups",
            "rows_in_multi_product_groups",
            "max_rows_per_group",
        ]
    ),
    pg,
)
cc = facts["train_only_copy_containment"]
check("copy_signal_spam1_10_4pct", round(100 * cc["SPAM-1"]["share_gt_0_8"], 1) == 10.4, cc["SPAM-1"])
for k, folds in facts["group_fold_support"].items():
    check(f"group_folds_have_all_classes:{k}", all(min(f) > 0 for f in folds), folds)

# Arithmetic used in the docs
t = bench["test"]
acc0 = t["NO-SPAM"] / t["total"]
f1_no = 2 * acc0 / (acc0 + 1)
check("m0_accuracy_73_45", f"{100 * acc0:.2f}" == "73.45")
check("m0_macro_f1_21_17", f"{100 * f1_no / 4:.2f}" == "21.17")
check("spam1_recall_step_test", f"{100 / t['SPAM-1']:.2f}" == "1.85")
tr = bench["train"]
check("imbalance_ratio_49_8", f"{tr['NO-SPAM'] / tr['SPAM-1']:.1f}" == "49.8")
check("spam1_share_1_48", f"{100 * tr['SPAM-1'] / tr['total']:.2f}" == "1.48")
spam_share = (totals["total"] - totals["NO-SPAM"]) / totals["total"]
check("spam_share_26_4", f"{100 * spam_share:.1f}" == "26.4")
# Authors' notebook outputs: mean per-class F1 vs harmonic of macro P/R
ro = {"p": 0.7185, "r": 0.7142, "f": [0.9237, 0.5586, 0.5207, 0.8596]}
de = {"p": 0.7492, "r": 0.7241, "f": [0.9265, 0.6000, 0.5521, 0.8610]}
for name, d, pub in [("review_only", ro, 0.7156), ("description", de, 0.7349)]:
    mean_f1 = sum(d["f"]) / 4
    harm = 2 * d["p"] * d["r"] / (d["p"] + d["r"])
    check(
        f"paper_metric_is_mean_per_class_f1:{name}",
        abs(mean_f1 - pub) < 6e-5 and abs(harm - pub) > 5e-4,
        {"mean_f1": round(mean_f1, 5), "harmonic": round(harm, 5)},
    )


def state(p):
    c = max(range(4), key=lambda i: (p[i], -i))
    q = 1 - p[0]
    if c != 0:
        return c, q, "SPAM_TOP"
    return c, q, "MIXED_EVIDENCE" if q > 0.5 else "NO_SPAM_TOP"


sysspec = (ROOT / "docs/SYSTEM_SPEC.md").read_text(encoding="utf-8")
rows = re.findall(
    r"^\| \[([0-9., ]+)\] \| ([A-Z0-9-]+)[^|]*\| ([0-9.]+) \| `([A-Z_]+)` \|$", sysspec, flags=re.MULTILINE
)
check("decision_fixtures_found", len(rows) == 6, len(rows))
names = ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3"]
for vec, lab, q_txt, st in rows:
    p = [float(x) for x in vec.split(",")]
    c, q, s = state(p)
    check(
        f"decision_fixture:{vec}",
        abs(sum(p) - 1) < 1e-9 and names[c] == lab and abs(q - float(q_txt)) < 1e-9 and s == st,
        {"label": names[c], "q": round(q, 4), "state": s},
    )


def windows(J, K):
    if J <= K:
        return list(range(J))
    if K == 1:
        return [0]
    return [math.floor(t * (J - 1) / (K - 1) + 0.5) for t in range(K)]


check("window_policy_J6_K3", windows(6, 3) == [0, 3, 5])
check("window_policy_K1", windows(9, 1) == [0])
check("window_policy_J3_K4", windows(3, 4) == [0, 1, 2])
check(
    "window_policy_strictly_increasing",
    all(windows(J, K) == sorted(set(windows(J, K))) for J in range(1, 40) for K in range(1, 5)),
)
check("cloud_run_hours", 180000 / 2 / 3600 == 25.0 and 360000 / 4 / 3600 == 25.0)
check("mixed_evidence_lower_bound", state([0.25, 0.25, 0.25, 0.25])[2] == "MIXED_EVIDENCE")
# Run budget: recompute the Target total from the rows of the ML_SPEC §7.5 table itself
budget_rows = re.findall(
    r"^\| (M4|M5|Final)[^|]*\| (\d+) \|$",
    (ROOT / "docs/ML_SPEC.md").read_text(encoding="utf-8"),
    flags=re.MULTILINE,
)
budget = sum(int(n) for _, n in budget_rows)
mlspec = (ROOT / "docs/ML_SPEC.md").read_text(encoding="utf-8")
check("neural_budget_rows_found", len(budget_rows) == 10, len(budget_rows))
check("neural_budget_86", budget == 86 and "**86**" in mlspec, budget)
# Minimum tier = every row except the loss study
check("minimum_budget_80", budget - 6 == 80 and "except the loss study: 80 fits" in mlspec)
insight = 3 * 3 + 2  # I2 backbone screen (3 backbones x 3 rates, seed 42) + 2 extra seeds
check(
    "insight_budget_11_total_97",
    insight == 11 and "**11**" in mlspec and budget + insight == 97 and "**97**" in mlspec,
)

# ReviewInsight data facts (reproducibility/INSIGHT_DATA_FACTS.json) must match DATA_SPEC §13-§14
ins = json.loads((ROOT / "reproducibility/INSIGHT_DATA_FACTS.json").read_text(encoding="utf-8"))
for name, digest in ins["visd4sa_files"].items():
    check(f"visd4sa_hash_in_DATA_SPEC:{name}", digest in data_spec)
c = ins["visd4sa_comments"]
check("visd4sa_counts", c == {"train": 7785, "dev": 1112, "test": 2225, "total": 11122}, c)
check("visd4sa_counts_listed", all(f"{c[k]:,}" in data_spec for k in c))
check("visd4sa_spans_35396", ins["visd4sa_spans"]["total"] == 35396 and "35,396" in data_spec)
inv = ins["visd4sa_invalid_span_offsets"]
check(
    "visd4sa_invalid_offsets_listed",
    f"| {inv['train']} | {inv['dev']} | {inv['test']} | {sum(inv.values())} |" in data_spec,
    inv,
)
check("visd4sa_no_unknown_tags", ins["visd4sa_unknown_tags"] == [])
for a, pol in ins["visd4sa_train_comment_pairs"].items():
    row = f"| {a} | {pol['POSITIVE']:,} | {pol['NEUTRAL']:,} | {pol['NEGATIVE']:,} |"
    check(f"visd4sa_pair_row_listed:{a}", row in data_spec, row)
check(
    "visd4sa_conflicting_515",
    ins["visd4sa_train_comments_with_conflicting_polarity"] == 515 and "515" in data_spec,
)
ov2 = ins["visd4sa_visfd_overlap"]
check(
    "visfd_overlap_listed",
    all(
        f"{ov2[k]:,}" in data_spec
        for k in ["visd4sa_texts_found_in_visfd", "same_split", "same_comment_label_set"]
    ),
    ov2,
)
check("visd4sa_vispam_no_overlap", ins["visd4sa_vispam_exact_text_overlap"] == 0)
ev = ins["viettrust_eval_sample"]
for sub in ["dev", "test"]:
    e = ev[sub]
    row = f"| {sub} | {e['products']} | {e['total']} | {e['NO-SPAM']} | {e['SPAM-1']} | {e['SPAM-2']} | {e['SPAM-3']} | {ins['viettrust_eval_sample_products_with_any_spam'][sub]} |"
    check(f"viettrust_eval_row_listed:{sub}", row in data_spec, row)
check("viettrust_eval_total_386", ev["dev"]["total"] + ev["test"]["total"] == 386)
check("viettrust_eval_manifest_hash_listed", ins["viettrust_eval_manifest_sha256"] in data_spec)
pool = ins["viettrust_eval_pool"]
sw = ins["viettrust_swap_pairs"]
for sub in ["dev", "test"]:
    w = sw[sub]
    row = f"| {sub} | {w['pairs']} | {w['received_per_product_min']} / {w['received_per_product_median']} / {w['received_per_product_max']} |"
    check(f"viettrust_swap_row_listed:{sub}", row in data_spec and w["pairs"] == ev[sub]["total"], row)
check("viettrust_swap_manifest_hash_listed", ins["viettrust_swap_manifest_sha256"] in data_spec)
check(
    "viettrust_swap_seed_2027",
    ins["viettrust_swap_design"]["seed"] == 2027 and "default_rng(2027)" in data_spec,
)
# Annotation time (DATA_SPEC §14.3): 30 s per review, 10 s per swap pair, 50 calibration comments at 30 s
hours = lambda n_rev, n_match, calib=0: (45 * (n_rev + calib) + 10 * n_match) / 3600
check(
    "annotation_hours",
    (
        f"{hours(386, 772):.1f}",
        f"{hours(386, 772, 50):.1f}",
        f"{hours(302, 604):.1f}",
        f"{300 * 15 / 3600:.2f}",
    )
    == ("7.0", "7.6", "5.5", "1.25")
    and "≈ 7.0 hours (≈ 7.6 hours" in data_spec
    and "≈ 5.5 hours" in data_spec
    and "≈ 1.25 hours" in data_spec,
)
check(
    "viettrust_eval_pool_listed",
    all(
        f"{pool[k]:,}" in data_spec
        for k in ["rows", "products", "eligible_products", "rows_in_eligible_products"]
    ),
    pool,
)
# VietTrust-Anchor (DATA_SPEC §16, D-31): pool and sample rows, platform split, hash, seed and annotation time
ap, asm = ins["viettrust_anchor_pool"], ins["viettrust_anchor_sample"]
for name, d, products in [("Pool", ap["labels"], ap["products"]), ("Sample", asm, asm["products"])]:
    row = f"| {name} | {products:,} | {d['total']:,} | {d['NO-SPAM']:,} | {d['SPAM-1']:,} | {d['SPAM-2']:,} | {d['SPAM-3']:,} |"
    check(f"viettrust_anchor_row_listed:{name}", row in data_spec, row)
check(
    "viettrust_anchor_pool_excludes_eval",
    ap["rows"] == pool["rows"] - 386 and ap["products"] == pool["products"] - 40,
    ap,
)
check(
    "viettrust_anchor_quota",
    all(
        asm[k] == min(q, ap["labels"][k])
        for k, q in ins["viettrust_anchor_design"]["quota_per_label"].items()
    ),
    asm,
)
byp = ins["viettrust_anchor_sample_by_platform"]
check(
    "viettrust_anchor_platforms_sum",
    all(
        byp["shopee"][k] + byp["tiki"][k] == asm[k]
        for k in ["NO-SPAM", "SPAM-1", "SPAM-2", "SPAM-3", "total"]
    ),
    byp,
)
for plat, label in [("shopee", "Shopee"), ("tiki", "Tiki")]:
    d = byp[plat]
    row = f"| Sample, {label} | — | {d['total']} | {d['NO-SPAM']} | {d['SPAM-1']} | {d['SPAM-2']} | {d['SPAM-3']} |"
    check(f"viettrust_anchor_platform_row_listed:{plat}", row in data_spec, row)
check("viettrust_anchor_manifest_hash_listed", ins["viettrust_anchor_manifest_sha256"] in data_spec)
check(
    "viettrust_anchor_seed_2028",
    ins["viettrust_anchor_design"]["seed"] == 2028 and "default_rng(2028)" in data_spec,
)
check(
    "anchor_annotation_time",
    (f"{asm['total'] * 15 / 60:.0f}", f"{(300 + asm['total']) * 15 / 3600:.2f}") == ("42", "1.95")
    and "≈ 42 minutes" in data_spec
    and "≈ 1.95 hours" in data_spec,
)
# VietTrust-Live (DATA_SPEC §15.6, ROADMAP D11): the collected set described in the spec matches LIVE_FACTS.json
live = json.loads((ROOT / "reproducibility/LIVE_FACTS.json").read_text(encoding="utf-8"))
for c in live["categories"]:
    row = f"| {c['tiki_category']} | {c['tiki_category_id']} | {c['quota']} | {c['listed']} | {c['selected']} | {c['shortfall']} |"
    check(f"live_category_row_listed:{c['tiki_category_id']}", row in data_spec, row)
check(
    "live_totals",
    sum(c["selected"] for c in live["categories"]) == live["products"]
    and sum(c["quota"] for c in live["categories"]) == 20
    and live["reviews"] <= 300
    and f"{live['products']} products and {live['reviews']} reviews" in data_spec,
    live["reviews"],
)
check("live_hash_listed", live["dataset_sha256"] in data_spec)
check(
    "live_pass_time",
    f"{(live['reviews'] + asm['total']) * 15 / 3600:.2f}" == "1.44" and "≈ 1.44 hours" in data_spec,
)

# Aggregation fixtures (aggregate_v1, PROJECT_SPEC §6.3) recomputed from their definition
M_MIN = 2


def aggregate(reviews):
    prod = [r for r in reviews if r["bucket"] == "product"]
    svc_pool = [r for r in reviews if r["bucket"] in ("product", "service")]

    def count(pool, pair):
        return sum(pair in r["pairs"] for r in pool)

    def support(pool, aspect):
        return sum(any(p.split("#")[0] == aspect for p in r["pairs"]) for r in pool)

    order = [
        "SCREEN",
        "CAMERA",
        "FEATURES",
        "BATTERY",
        "PERFORMANCE",
        "STORAGE",
        "DESIGN",
        "PRICE",
        "GENERAL",
    ]

    def claims(pol):  # display order: count descending, then the fixed aspect order (PROJECT_SPEC §6.3)
        found = [
            (-count(prod, f"{a}#{pol}"), i, a)
            for i, a in enumerate(order)
            if count(prod, f"{a}#{pol}") >= M_MIN
        ]
        return [a for _, _, a in sorted(found)]

    strengths, weaknesses = claims("POSITIVE"), claims("NEGATIVE")
    service = [
        f"SER&ACC#{pol}" for pol in ("POSITIVE", "NEGATIVE") if count(svc_pool, f"SER&ACC#{pol}") >= M_MIN
    ]
    low = [f"{a}#POSITIVE" for a in strengths if support(prod, a) < 5] + [
        f"{a}#NEGATIVE" for a in weaknesses if support(prod, a) < 5
    ]
    low += [p for p in service if support(svc_pool, "SER&ACC") < 5]
    warnings = []
    if len(prod) < 5:
        warnings.append("FEW_USABLE_REVIEWS")
    if sum(r["bucket"] in ("flagged", "uncertain", "context_mismatch") for r in reviews) > len(reviews) / 2:
        warnings.append("HIGH_FILTER_SHARE")
    if not strengths and not weaknesses:
        warnings.append("NO_CLAIMS")
    mixed = sorted(set(strengths) & set(weaknesses)) + (["SER&ACC"] if len(service) == 2 else [])
    return {
        "strengths": strengths,
        "weaknesses": weaknesses,
        "mixed": mixed,
        "service": service,
        "low_support": low,
        "warnings": warnings,
    }


fixture_blocks = [
    json.loads(b)
    for b in re.findall(r"```json\n(.*?)```", sysspec, flags=re.DOTALL)
    if "aggregation_fixtures" in b
]
fixtures = fixture_blocks[0]["aggregation_fixtures"] if fixture_blocks else []
check("aggregation_fixtures_found", len(fixtures) == 5, len(fixtures))
for fx in fixtures:
    got = aggregate(fx["reviews"])
    exp = fx["expected"]
    ordered = ("strengths", "weaknesses", "service")  # display order matters; the rest are sets
    same = all((got[k] == exp[k]) if k in ordered else (sorted(got[k]) == sorted(exp[k])) for k in exp)
    check(f"aggregation_fixture:{fx['id']}", same and set(got) == set(exp), got)


# MatchGate fixtures (relevance_v1, PROJECT_SPEC §6.2) recomputed from the rule
def strip_marks(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower()).replace("đ", "d").replace("\u0111", "d")
    return unicodedata.normalize(
        "NFC", "".join(ch for ch in t if not unicodedata.category(ch).startswith("M"))
    )


def has_marks(text: str) -> bool:
    return strip_marks(text) != unicodedata.normalize("NFC", text.lower())


def term_positions(text, types):
    """Earliest whole-word position of each type's terms; diacritic-free matching only for diacritic-free text
    and terms of two or more syllables (PROJECT_SPEC §6.2)."""
    if not text:
        return {}
    low = unicodedata.normalize("NFC", text.lower())
    bare_ok = not has_marks(text)
    found = {}
    for k, v in types.items():
        for term in v["terms"]:
            pats = [(term.lower(), low)]
            if bare_ok and " " in term.strip():
                pats.append((strip_marks(term), strip_marks(text)))
            for t, hay in pats:
                m = re.search(rf"(?<!\w){re.escape(t)}(?!\w)", hay)
                if m and (k not in found or m.start() < found[k]):
                    found[k] = m.start()
    return found


def target_type(case, types):
    for field in ("product_name", "description"):
        text = case.get(field)
        if not text:
            continue
        text = re.split(r"(?<!\w)(?:tặng|kèm|quà)(?!\w)|\+", text.lower())[0]
        pos = term_positions(text, types)
        if pos:
            return min(pos, key=lambda k: (pos[k], k))
    return None


def gate(case, types):
    tau = target_type(case, types)
    if tau is None:
        return ["NOT_CHECKED", "PRODUCT_TYPE_UNKNOWN"]
    allowed = {tau} | set(types[tau]["may_name"])
    aspects_ok = set(types[tau]["aspects"])
    M = set(term_positions(case["review"], types))
    if tau in M:
        return ["MATCH", "TYPE_MENTIONED"]
    if M - allowed:
        return ["MISMATCH", "OTHER_PRODUCT_TYPE"]
    if any(x["lexicon_term"] and x["aspect"] not in aspects_ok for x in case["aspects"]):
        return ["MISMATCH", "INCOMPATIBLE_ASPECT"]
    if any(x["aspect"] in aspects_ok - {"GENERAL", "PRICE", "DESIGN", "SER&ACC"} for x in case["aspects"]):
        return ["MATCH", "COMPATIBLE_ASPECT"]
    return ["UNCERTAIN", "NO_SIGNAL"]


rel_blocks = [
    json.loads(b)["relevance_fixtures"]
    for b in re.findall(r"```json\n(.*?)```", sysspec, flags=re.DOTALL)
    if "relevance_fixtures" in b
]
rel = rel_blocks[0] if rel_blocks else {"types": {}, "cases": []}
check("relevance_fixtures_found", len(rel["cases"]) == 14, len(rel["cases"]))
always = {"GENERAL", "PRICE", "DESIGN", "SER&ACC"}
check(
    "relevance_types_include_always_aspects", all(always <= set(v["aspects"]) for v in rel["types"].values())
)
for case in rel["cases"]:
    got = gate(case, rel["types"])
    check(f"relevance_fixture:{case['id']}", got == case["expected"], got)

# Implementation plan (docs/IMPLEMENTATION_PLAN.md) stays aligned with the ROADMAP and the faculty calendar
roadmap_text = (ROOT / "docs/ROADMAP.md").read_text(encoding="utf-8")
plan_text = (ROOT / "docs/IMPLEMENTATION_PLAN.md").read_text(encoding="utf-8")
roadmap_ids = re.findall(r"^\| ([A-Z]\d{2}) \|", roadmap_text, flags=re.MULTILINE)
check(
    "roadmap_task_ids_unique",
    len(roadmap_ids) == len(set(roadmap_ids)),
    sorted({i for i in roadmap_ids if roadmap_ids.count(i) > 1}) or None,
)
index_part = plan_text.split("### 9.2 Chỉ mục việc theo tuần", 1)[-1]
index_ids = re.findall(r"\b([A-Z]\d{2})\b", index_part.split("\n\nT00", 1)[0])
check(
    "plan_index_covers_roadmap",
    set(roadmap_ids) - {"T00"} == set(index_ids),
    {
        "missing": sorted(set(roadmap_ids) - {"T00"} - set(index_ids)),
        "unknown": sorted(set(index_ids) - set(roadmap_ids)),
    },
)
plan_headings = set(re.findall(r"^#### ([A-Z]\d{2})\b", plan_text, flags=re.MULTILINE))
plan_headings |= {
    i
    for h in re.findall(r"^#### ((?:[A-Z]\d{2}, )+[A-Z]\d{2})\b", plan_text, flags=re.MULTILINE)
    for i in h.split(", ")
}
check(
    "plan_has_section_per_task",
    set(roadmap_ids) - {"T00"} <= plan_headings,
    sorted(set(roadmap_ids) - {"T00"} - plan_headings) or None,
)
import datetime as _dt

_week1 = _dt.date(2026, 9, 28)
bad_weeks = []
for wk, d1, d2, m in re.findall(
    r"^### Tuần (\d+) \((\d{2})–(\d{2})/(\d{2})\)", plan_text, flags=re.MULTILINE
):
    start = _week1 + _dt.timedelta(weeks=int(wk) - 1)
    end = start + _dt.timedelta(days=5)
    if (start.day, end.day, end.month) != (int(d1), int(d2), int(m)):
        bad_weeks.append(wk)
check("plan_week_dates_match_calendar", not bad_weeks, bad_weeks or None)

if COURSE_PDF:
    a = hashlib.sha256((ROOT / "docs/course/course_requirements.pdf").read_bytes()).hexdigest()
    b = hashlib.sha256(COURSE_PDF.read_bytes()).hexdigest()
    check("course_pdf_identical_to_upload", a == b)

passed = sum(r["passed"] for r in results)
failed = [r for r in results if not r["passed"]]
report = {
    "artifact": f"VietTrust {VERSION} specification package (reviewtrust-vn)",
    "scope": "Static documentation, link/anchor, JSON, consistency-with-DATA_FACTS and arithmetic checks. "
    "No application, training, integration or deployment tests are executed by this validator.",
    "passed": passed,
    "failed": len(failed),
    "checks": results,
}
print(json.dumps({"passed": passed, "failed": len(failed), "failures": failed}, ensure_ascii=False, indent=1))
if WRITE:
    (ROOT / WRITE).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
sys.exit(1 if failed else 0)
