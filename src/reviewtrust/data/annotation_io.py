"""Blind Label Studio tasks and strict, write-once annotation imports."""

import hashlib
import json
import subprocess
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast
from xml.sax.saxutils import quoteattr

import numpy as np
import yaml

from reviewtrust.constants import PAIRS, PRODUCT_TYPES
from reviewtrust.data.annotation_ui import guided_aspect_config
from reviewtrust.data.annotations import GUIDELINE_VERSION, MATCH_LABELS, checked_span, validate_annotation
from reviewtrust.data.errors import FrozenArtifactError, SchemaError
from reviewtrust.data.eval_sets import (
    annotation_train,
    load_anchor_manifest,
    load_eval_manifest,
    load_swap_manifest,
    sample_product_order,
)
from reviewtrust.data.fingerprints import verify_corpora, verify_digest
from reviewtrust.data.manifests import canonical_sha256
from reviewtrust.data.storage import json_bytes, write_once


@dataclass(frozen=True)
class AnnotationItem:
    """A private item; its identity never enters the annotator's task data."""

    text: str = field(repr=False)
    product_name: str = field(default="", repr=False)
    category: str = field(default="", repr=False)
    identity: dict[str, Any] = field(default_factory=dict, repr=False)


def to_tasks(items: list[AnnotationItem]) -> list[dict[str, Any]]:
    """Make opaque task IDs and only the three visible product/review fields."""
    return [
        {
            "data": {
                "item_id": index + 1,
                "review": item.text,
                "product_name": item.product_name,
                "category": item.category,
            }
        }
        for index, item in enumerate(items)
    ]


def label_config(task: str, *, aspect_interface: str = "pairs_v1") -> str:
    """Build a Label Studio interface with no label, source or pairing metadata."""
    if aspect_interface not in ("pairs_v1", "guided_v2") or (
        task != "aspect" and aspect_interface != "pairs_v1"
    ):
        raise SchemaError("Unknown or incompatible annotation interface.")
    if task == "aspect" and aspect_interface == "guided_v2":
        return guided_aspect_config()
    header = (
        '<View><Header value="Sản phẩm"/><Text name="product" value="$product_name"/>'
        '<Text name="category" value="$category"/>'
        '<Text name="text" value="$review" granularity="symbol"/>'
    )
    if task == "aspect":
        control = '<Labels name="pairs" toName="text">'
        control += "".join(f"<Label value={quoteattr(pair)}/>" for pair in PAIRS) + "</Labels>"
    else:
        options = {"match": MATCH_LABELS, "type": PRODUCT_TYPES, "spam": tuple(str(i) for i in range(4))}
        if task not in options:
            raise SchemaError("Unknown annotation task.")
        control = f'<Choices name="{task}" toName="text" choice="single" required="true">'
        control += "".join(f"<Choice value={quoteattr(value)}/>" for value in options[task]) + "</Choices>"
    note = '<TextArea name="note" toName="text" placeholder="Ghi chú khi phân vân" rows="2"/>'
    return header + control + note + "</View>\n"


def git_gate(repository: Path, tag: str) -> bool:
    """Require the freeze tag to resolve to an ancestor of the current checkout."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repository), "merge-base", "--is-ancestor", f"refs/tags/{tag}", "HEAD"],
            capture_output=True,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0


def require_gate(task: str, subset: str, has_gate: Callable[[str], bool]) -> None:
    """Reject a locked subset before its input text is opened."""
    valid = {
        "aspect": {"calib", "dev", "test"},
        "match": {"dev", "test"},
        "type": {"dev", "test"},
        "spam": {"live"},
    }
    if task not in valid or subset not in valid[task]:
        raise SchemaError("Invalid task and subset combination.")
    tag = "design-freeze" if task == "spam" else "insight-freeze" if subset == "test" else None
    if tag is not None and has_gate(tag) is not True:
        raise SchemaError(f"Subset is locked until {tag}.")


def load_annotation_config(path: Path) -> dict[str, Any]:
    """Read versioned seeds without accepting booleans as integer seeds."""
    config: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or config.get("guideline_version") != GUIDELINE_VERSION:
        raise SchemaError("Invalid annotation configuration.")
    for section, key in (("calibration", "seed"), ("match", "shuffle_seed"), ("live", "shuffle_seed")):
        if not isinstance(config.get(section), dict) or type(config[section].get(key)) is not int:
            raise SchemaError("Invalid annotation seed.")
    if config["calibration"].get("size") != 50:
        raise SchemaError("Calibration size must be 50.")
    if config["calibration"]["seed"] != 2026:
        raise SchemaError("Calibration seed must remain 2026.")
    completed = config.get("completed", {})
    if not isinstance(completed, dict) or any(type(value) is not bool for value in completed.values()):
        raise SchemaError("Annotation completion states must be booleans.")
    return cast(dict[str, Any], config)


def build_items(task: str, subset: str, data_dir: Path, config: dict[str, Any]) -> list[AnnotationItem]:
    """Read only Train annotation fields; gold labels are never returned."""
    require_gate(task, subset, lambda tag: git_gate(Path(__file__).resolve().parents[3], tag))
    verify_corpora(data_dir)
    if task == "aspect" and subset == "calib":
        source = data_dir / "raw/UIT-ViSD4SA/data/train.jsonl"
        comments = [
            json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()
        ]
        indices = np.random.default_rng(config["calibration"]["seed"]).choice(
            np.arange(len(comments)),
            size=50,
            replace=False,
        )
        return [
            AnnotationItem(text=comments[int(index)]["text"], identity={"row_id": f"uit_train:{index}"})
            for index in indices
        ]
    if task == "spam":
        return _live_items(data_dir, config)
    train = annotation_train(data_dir).set_index("row_id", drop=False)
    evaluation = [entry for entry in load_eval_manifest(data_dir) if entry["subset"] == subset]
    products = sample_product_order(data_dir)
    selected_products = products[:10] if subset == "dev" else products[10:]
    if task == "type":
        return [
            AnnotationItem(
                text="",
                product_name=str(train.loc[train["product_key"] == key].iloc[0]["product_name"]),
                category="Điện Thoai - Máy Tính",
                identity={"product_index": products.index(key)},
            )
            for key in selected_products
        ]
    items: list[AnnotationItem] = []
    for entry in evaluation:
        row = train.loc[entry["row_id"]]
        identity = {"row_id": entry["row_id"]}
        if task == "match":
            identity["pairing"] = "own"
        items.append(
            AnnotationItem(str(row["comment"]), str(row["product_name"]), str(row["category"]), identity)
        )
    if task == "match":
        for entry in load_swap_manifest(data_dir):
            if entry["subset"] != subset:
                continue
            target = train.loc[train["product_key"] == entry["target_product_key"]]
            if target.empty or entry["target_product_key"] not in selected_products:
                raise SchemaError("Swap target is not in the selected subset.")
            row = train.loc[entry["row_id"]]
            items.append(
                AnnotationItem(
                    str(row["comment"]),
                    str(target.iloc[0]["product_name"]),
                    str(target.iloc[0]["category"]),
                    {"row_id": entry["row_id"], "pairing": "swap"},
                )
            )
        order = np.random.default_rng(config["match"]["shuffle_seed"]).permutation(len(items))
        items = [items[int(index)] for index in order]
    return items


def smoke_items() -> list[AnnotationItem]:
    """Return five team-independent sentences for the tool round trip only."""
    texts = [
        "Pin 😍 trâu.",
        unicodedata.normalize("NFD", "Màn hình đẹp."),
        "Pin bền, giá cao.",
        "Máy không nóng.",
        "...",
    ]
    return [
        AnnotationItem(text, "Sản phẩm tự viết", "Điện Thoai - Máy Tính", {"row_id": f"synthetic:{index}"})
        for index, text in enumerate(texts)
    ]


def _live_items(data_dir: Path, config: dict[str, Any]) -> list[AnnotationItem]:
    """Read the frozen v1/v3 sets only when the caller has passed G2."""
    repository = Path(__file__).resolve().parents[3]
    sources = [
        ("LIVE_FACTS.json", data_dir / "live/viettrust_live.json"),
        ("LIVE_V3_FACTS.json", data_dir / "live/v3/viettrust_live_v3.json"),
    ]
    items: list[AnnotationItem] = []
    for facts_name, path in sources:
        facts = json.loads((repository / "reproducibility" / facts_name).read_text(encoding="utf-8"))
        raw = path.read_bytes()
        verify_digest(raw, facts["dataset_sha256"])
        live = json.loads(raw)
        products = {product["product_index"]: product for product in live["products"]}
        for review in live["reviews"]:
            product = products[review["product_index"]]
            items.append(
                AnnotationItem(
                    review["text"],
                    product["name"],
                    product["model_category"],
                    {"source": facts_name, "live_id": review["live_id"]},
                )
            )
    train = annotation_train(data_dir).set_index("row_id")
    for entry in load_anchor_manifest(data_dir):
        row = train.loc[entry["row_id"]]
        items.append(
            AnnotationItem(
                str(row["comment"]),
                str(row["product_name"]),
                str(row["category"]),
                {"row_id": entry["row_id"]},
            )
        )
    order = np.random.default_rng(config["live"]["shuffle_seed"]).permutation(len(items))
    return [items[int(index)] for index in order]


def export_bundle(
    items: list[AnnotationItem],
    task: str,
    subset: str,
    annotator: str,
    output: Path,
    config: dict[str, Any],
    *,
    aspect_interface: str = "pairs_v1",
) -> None:
    """Write a blind task file plus a private identity sidecar, exactly once."""
    if annotator not in ("SV1", "SV2"):
        raise SchemaError("Annotator must be SV1 or SV2.")
    if not items:
        raise SchemaError("An annotation export needs at least one item.")
    paths = [output / name for name in ("tasks.json", "items.json", "label_config.xml")]
    if any(path.exists() for path in paths):
        raise FrozenArtifactError("Annotation export already exists.")
    tasks = to_tasks(items)
    xml = label_config(task, aspect_interface=aspect_interface)
    sidecar = {
        "task": task,
        "subset": subset,
        "annotator": annotator,
        "guideline_version": GUIDELINE_VERSION,
        "config_sha256": canonical_sha256(config),
        "tasks_sha256": canonical_sha256(tasks),
        "xml_sha256": hashlib.sha256(xml.encode("utf-8")).hexdigest(),
        "items": {str(index + 1): item.identity for index, item in enumerate(items)},
        "synthetic": all(str(item.identity.get("row_id", "")).startswith("synthetic:") for item in items),
    }
    if task == "aspect":
        sidecar["aspect_interface"] = aspect_interface
    for path, content in zip(
        paths, (json_bytes(tasks), json_bytes(sidecar), xml.encode("utf-8")), strict=True
    ):
        write_once(path, content)


def _guided_aspect_results(
    results: list[dict[str, Any]], text: str, *, offset_unit: str
) -> list[dict[str, Any]]:
    """Join per-region taxonomy paths to checked spans without guessing pairs."""
    spans: dict[str, tuple[int, int]] = {}
    selections: dict[str, list[str]] = {}
    selection_spans: dict[str, tuple[int, int]] = {}
    for result in results:
        region_id = result.get("id")
        value = result.get("value")
        if (
            not isinstance(region_id, str)
            or not region_id
            or result.get("to_name") != "text"
            or not isinstance(value, dict)
        ):
            raise SchemaError("Invalid guided region identity.")
        if result.get("from_name") == "evidence" and result.get("type") == "labels":
            if region_id in spans or value.get("labels") != ["OPINION"]:
                raise SchemaError("Invalid or duplicate guided span.")
            start, end = value.get("start"), value.get("end")
            if type(start) is not int or type(end) is not int or not isinstance(value.get("text"), str):
                raise SchemaError("Missing selected span text.")
            spans[region_id] = checked_span(text, start, end, value["text"], offset_unit=offset_unit)
        elif result.get("from_name") == "pairs" and result.get("type") == "taxonomy":
            paths = value.get("taxonomy")
            if region_id in selections or not isinstance(paths, list) or not paths:
                raise SchemaError("Missing or duplicate guided pair selection.")
            selected = []
            for path in paths:
                if (
                    not isinstance(path, list)
                    or len(path) != 2
                    or not all(isinstance(part, str) for part in path)
                ):
                    raise SchemaError("Incomplete guided aspect path.")
                tag = f"{path[0]}#{path[1]}"
                if tag not in PAIRS or tag in selected:
                    raise SchemaError("Unknown or duplicate guided pair.")
                selected.append(tag)
            selections[region_id] = selected
            if any(key in value for key in ("start", "end", "text")):
                start, end = value.get("start"), value.get("end")
                if type(start) is not int or type(end) is not int or not isinstance(value.get("text"), str):
                    raise SchemaError("Incomplete taxonomy span metadata.")
                selection_spans[region_id] = checked_span(
                    text, start, end, value["text"], offset_unit=offset_unit
                )
        else:
            raise SchemaError("Unexpected guided aspect control.")
    if spans.keys() != selections.keys():
        raise SchemaError("Each guided span needs exactly one taxonomy result.")
    if any(span != spans[region_id] for region_id, span in selection_spans.items()):
        raise SchemaError("Taxonomy span metadata does not match its evidence.")
    pairs: dict[str, list[list[int]]] = {}
    for region_id, span in spans.items():
        for tag in selections[region_id]:
            if list(span) in pairs.setdefault(tag, []):
                raise SchemaError("Duplicate annotation span.")
            pairs[tag].append(list(span))
    return [{"pair": tag, "spans": sorted(pairs[tag])} for tag in PAIRS if tag in pairs]


def _aspect_results(
    results: list[dict[str, Any]], text: str, *, offset_unit: str, interface: str = "pairs_v1"
) -> list[dict[str, Any]]:
    if interface == "guided_v2":
        return _guided_aspect_results(results, text, offset_unit=offset_unit)
    if interface != "pairs_v1":
        raise SchemaError("Unknown aspect interface.")
    pairs: dict[str, list[list[int]]] = {}
    for result in results:
        if (
            result.get("from_name") != "pairs"
            or result.get("to_name") != "text"
            or result.get("type") != "labels"
        ):
            raise SchemaError("Unexpected aspect control.")
        value = result.get("value", {})
        labels = value.get("labels")
        if not isinstance(labels, list) or not labels or any(tag not in PAIRS for tag in labels):
            raise SchemaError("Unknown aspect label.")
        if not isinstance(value.get("text"), str):
            raise SchemaError("Missing selected span text.")
        start, end = checked_span(
            text, value.get("start"), value.get("end"), value["text"], offset_unit=offset_unit
        )
        for tag in labels:
            span = [start, end]
            if span in pairs.setdefault(tag, []):
                raise SchemaError("Duplicate annotation span.")
            pairs[tag].append(span)
    return [{"pair": tag, "spans": sorted(pairs[tag])} for tag in PAIRS if tag in pairs]


def import_annotations(
    exported: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    sidecar: dict[str, Any],
    config: dict[str, Any],
    *,
    offset_unit: str = "utf16",
) -> list[dict[str, Any]]:
    """Validate task identity and text before converting a Label Studio export."""
    if offset_unit not in ("utf16", "codepoint"):
        raise SchemaError("Unknown source offset unit.")
    if canonical_sha256(config) != sidecar.get("config_sha256"):
        raise SchemaError("Annotation configuration changed after export.")
    if canonical_sha256(tasks) != sidecar.get("tasks_sha256"):
        raise SchemaError("Original annotation tasks changed after export.")
    expected = {str(task["data"]["item_id"]): task["data"] for task in tasks}
    if len(expected) != len(tasks) or set(expected) != set(sidecar["items"]):
        raise SchemaError("Task identity map is inconsistent.")
    seen: set[str] = set()
    records = []
    task_kind = sidecar["task"]
    for task in exported:
        data = task.get("data", {})
        key = str(data.get("item_id"))
        if key not in expected or key in seen or data != expected[key]:
            raise SchemaError("Unknown, duplicate or modified annotation task.")
        seen.add(key)
        annotations = task.get("annotations")
        if not isinstance(annotations, list) or len(annotations) != 1:
            raise SchemaError("Each task needs exactly one independent annotation.")
        annotation = annotations[0]
        if annotation.get("was_cancelled") or annotation.get("skipped"):
            raise SchemaError("An annotation is incomplete.")
        results = annotation.get("result")
        if not isinstance(results, list) or not all(isinstance(result, dict) for result in results):
            raise SchemaError("Invalid annotation results.")
        notes = [result for result in results if result.get("from_name") == "note"]
        note = ""
        if notes:
            if len(notes) != 1:
                raise SchemaError("Duplicate annotation note.")
            control = notes[0]
            values = control.get("value", {}).get("text")
            if (
                control.get("type") != "textarea"
                or control.get("to_name") != "text"
                or not isinstance(values, list)
                or len(values) != 1
                or not isinstance(values[0], str)
            ):
                raise SchemaError("Invalid annotation note.")
            note = values[0]
        results = [result for result in results if result.get("from_name") != "note"]
        identity = sidecar["items"][key]
        record: dict[str, Any] = {
            "annotator": sidecar["annotator"],
            "guideline_version": GUIDELINE_VERSION,
            "note": note,
        }
        if task_kind == "aspect":
            record.update(
                row_id=identity["row_id"],
                pairs=_aspect_results(
                    results,
                    data["review"],
                    offset_unit=offset_unit,
                    interface=sidecar.get("aspect_interface", "pairs_v1"),
                ),
            )
        else:
            if len(results) != 1:
                raise SchemaError("A choice task needs exactly one result.")
            result = results[0]
            choices = result.get("value", {}).get("choices")
            if (
                result.get("from_name") != task_kind
                or result.get("to_name") != "text"
                or result.get("type") != "choices"
                or not isinstance(choices, list)
                or len(choices) != 1
            ):
                raise SchemaError("Invalid choice control.")
            if task_kind == "match":
                record.update(
                    item_id=int(key), row_id=identity["row_id"], pairing=identity["pairing"], match=choices[0]
                )
            elif task_kind == "type":
                record.update(product_index=identity["product_index"], type=choices[0])
            else:
                if choices[0] not in ("0", "1", "2", "3"):
                    raise SchemaError("Invalid spam choice.")
                record.update(item_id=int(key), spam_label=int(choices[0]))
        validate_annotation(record, data["review"], task_kind)
        records.append((int(key), record))
    if seen != set(expected):
        raise SchemaError("The export does not contain every expected task.")
    return [record for _, record in sorted(records)]


def private_path(data_dir: Path, path: Path) -> Path:
    """Keep all generated task, identity and label files inside private data storage."""
    resolved = path.resolve()
    if not resolved.is_relative_to(data_dir.resolve()) or resolved == data_dir.resolve():
        raise SchemaError("Annotation output must stay inside the private data directory.")
    return resolved
