"""Pinned Java segmentation and strict, private Parquet cache access."""

import hashlib
import importlib.metadata
import json
import os
import re
import tempfile
import threading
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.request import urlopen

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from reviewtrust.data.errors import FrozenArtifactError
from reviewtrust.data.fingerprints import verify_digest
from reviewtrust.data.storage import write_once
from reviewtrust.text.normalize import PREPROCESS_VERSION, tone_normalize

_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG = _ROOT / "configs/text/segmenter.yaml"
_LOCK = threading.Lock()
_MODEL: Any = None
_MODEL_ID: str | None = None
_METADATA_KEY = b"viettrust.segmented_v2"
_RESOURCE_NAMES = frozenset(
    {
        "VnCoreNLP-1.2.jar",
        "models/wordsegmenter/vi-vocab",
        "models/wordsegmenter/wordsegmenter.rdr",
    }
)
_TRANSFORM_ORDER = [
    "html_unescape_once",
    "NFC",
    "unicode_whitespace",
    "remove_C0_C1",
    "tone_v1",
    "RDRSegmenter",
]


class _Utf8JavaStrings:
    """Use Java's byte constructor to preserve supplementary Unicode code points."""

    def __init__(self, java_string: Any) -> None:
        self._java_string = java_string

    def __call__(self, text: str) -> Any:
        return self._java_string(bytearray(text.encode("utf-8")), "UTF-8")


def _is_digest(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def sha256_file(path: Path) -> str:
    """Calculate a file fingerprint without displaying its content."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_segmenter_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    """Read the versioned configuration and reject unsupported runtime changes."""
    config: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    if (
        not isinstance(config, dict)
        or config.get("version") != "segmenter_v2"
        or config.get("bridge_version") != "utf8_java_string_v1"
        or config.get("preprocess_version") != PREPROCESS_VERSION
        or config.get("package") != "py_vncorenlp"
        or config.get("package_version") != "0.1.4"
        or config.get("jar_version") != "1.2"
        or config.get("annotators") != ["wseg"]
        or config.get("source") != "https://github.com/vncorenlp/VnCoreNLP"
        or not isinstance(config.get("commit"), str)
        or re.fullmatch(r"[0-9a-f]{40}", config["commit"]) is None
        or config.get("transform_order") != _TRANSFORM_ORDER
        or not isinstance(config.get("resource_dir"), str)
        or not config["resource_dir"]
        or not isinstance(config.get("max_heap_size"), str)
        or re.fullmatch(r"-Xmx[1-9][0-9]*[kKmMgG]", config["max_heap_size"]) is None
        or not isinstance(config.get("files"), dict)
        or set(config["files"]) != _RESOURCE_NAMES
        or not all(_is_digest(value) for value in config["files"].values())
        or not isinstance(config.get("tone"), dict)
        or config["tone"].get("version") != "tone_v1"
        or not isinstance(config["tone"].get("path"), str)
        or not config["tone"]["path"]
        or not _is_digest(config["tone"].get("sha256"))
        or not isinstance(config.get("cache"), dict)
        or config.get("cache", {}).get("version") != "segmented_v2"
        or (config["cache"].get("sha256") is not None and not _is_digest(config["cache"]["sha256"]))
    ):
        raise ValueError("Unsupported segmenter configuration.")
    return dict(config)


def resource_metadata(config: dict[str, Any]) -> dict[str, Any]:
    """Return portable preprocessing identity, without cache-dependent hashes."""
    return {
        key: config[key]
        for key in (
            "version",
            "bridge_version",
            "preprocess_version",
            "package",
            "package_version",
            "jar_version",
            "source",
            "commit",
            "annotators",
            "files",
            "tone",
            "transform_order",
        )
    }


def _resource_path(root: Path, name: str) -> Path:
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Resource path leaves its configured directory.")
    return path


def _artifact_root(config_path: Path) -> Path:
    """Honor a relocated configs/text tree independently of the installed wheel."""
    parent = config_path.resolve().parent
    return parent.parent.parent if parent.name == "text" and parent.parent.name == "configs" else _ROOT


def _jvm_resource_directory(source: Path, files: dict[str, str]) -> Path:
    """Stage pinned public resources only when the JVM path is not URL-safe ASCII.

    pyjnius encodes Windows JVM options differently from Java's native code
    page, and VnCoreNLP 1.2 does not decode escaped URLs in its model paths.
    A deterministic resource copy avoids both issues without changing bytes
    or preprocessing identity. The JVM locks its JAR, so this reusable model
    staging directory is not deleted during process teardown.
    """
    safe_path = re.compile(r"[A-Za-z0-9_./:\\-]+")
    source = source.resolve()
    if safe_path.fullmatch(source.as_posix()):
        return source
    base = Path(tempfile.gettempdir()).resolve()
    if not safe_path.fullmatch(base.as_posix()):
        raise RuntimeError("Java model staging requires an ASCII temporary directory without spaces; set TMP.")
    identity = hashlib.sha256(json.dumps(files, sort_keys=True).encode("ascii")).hexdigest()
    staged = base / "viettrust-vncorenlp" / identity
    for name, expected in files.items():
        target = _resource_path(staged, name)
        if not target.exists():
            payload = _resource_path(source, name).read_bytes()
            verify_digest(payload, expected)
            try:
                write_once(target, payload)
            except FrozenArtifactError:
                # Another process may have staged the same immutable resource.
                pass
        verify_digest(target.read_bytes(), expected)
    return staged


def download_resources(config_path: Path = DEFAULT_CONFIG, *, root: Path | None = None) -> None:
    """Fetch only the pinned wseg files, verifying bytes before write-once storage."""
    config = load_segmenter_config(config_path)
    target = (root or _artifact_root(config_path) / config["resource_dir"]).resolve()
    for name, expected in config["files"].items():
        path = _resource_path(target, name)
        if path.exists():
            verify_digest(path.read_bytes(), expected)
            continue
        url = f"https://raw.githubusercontent.com/vncorenlp/VnCoreNLP/{config['commit']}/{name}"
        with urlopen(url, timeout=60) as response:
            payload = response.read()
        verify_digest(payload, expected)
        write_once(path, payload)


class Segmenter:
    """Consume tone-normalized step-3 text through one locked wseg-only JVM."""

    def __init__(self, config_path: Path = DEFAULT_CONFIG, *, resource_dir: Path | None = None) -> None:
        global _MODEL, _MODEL_ID
        self.config = load_segmenter_config(config_path)
        artifact_root = _artifact_root(config_path)
        self.resource_dir = (resource_dir or artifact_root / self.config["resource_dir"]).resolve()
        for name, expected in self.config["files"].items():
            verify_digest(_resource_path(self.resource_dir, name).read_bytes(), expected)
        self.tone_table_path = (artifact_root / self.config["tone"]["path"]).resolve()
        verify_digest(self.tone_table_path.read_bytes(), self.config["tone"]["sha256"])
        if importlib.metadata.version("py_vncorenlp") != self.config["package_version"]:
            raise RuntimeError("The installed segmenter version does not match its pin.")
        identity = json.dumps(resource_metadata(self.config), sort_keys=True)
        with _LOCK:
            if _MODEL is not None:
                if _MODEL_ID != identity:
                    raise RuntimeError("A different segmenter already owns this process JVM.")
                self._model = _MODEL
                return
            from py_vncorenlp import VnCoreNLP

            java_resources = _jvm_resource_directory(self.resource_dir, self.config["files"])
            previous = Path.cwd()
            try:
                model = VnCoreNLP(
                    annotators=["wseg"],
                    save_dir=java_resources.as_posix(),
                    max_heap_size=self.config["max_heap_size"],
                )
                model.javaclass_String = _Utf8JavaStrings(model.javaclass_String)
            except Exception:  # noqa: BLE001 -- Java failures can contain private input.
                raise RuntimeError("Segmenter initialization failed.") from None
            finally:
                os.chdir(previous)
            _MODEL, _MODEL_ID = model, identity
            self._model = model

    def normalize_tone(self, text: str) -> str:
        """Normalize step-3 text with the table whose fingerprint this run records."""
        return tone_normalize(
            text, table_path=self.tone_table_path, expected_sha256=self.config["tone"]["sha256"]
        )

    def segment(self, text: str) -> str:
        """Return words joined by spaces, without normalization or text logging."""
        if not text.strip():
            return ""
        with _LOCK:
            try:
                sentences = self._model.word_segment(text)
            except Exception:  # noqa: BLE001 -- Do not disclose input through Java exceptions.
                raise RuntimeError("Word segmentation failed.") from None
        if not isinstance(sentences, list) or not all(isinstance(s, str) for s in sentences):
            raise RuntimeError("Invalid segmenter output.")
        return " ".join(" ".join(sentences).split())


@dataclass(frozen=True)
class SegmentedRow:
    """One official row's segmented fields; this record stays private."""

    row_id: str
    review_segmented: str
    description_segmented: str | None = None


def write_segmented_cache(
    path: Path,
    rows: Iterable[SegmentedRow],
    source_hashes: dict[str, str],
    *,
    config_path: Path = DEFAULT_CONFIG,
) -> str:
    """Write cache v2 and its SHA-256 sidecar once, without corpus labels."""
    config = load_segmenter_config(config_path)
    values = [asdict(row) for row in rows]
    if not values or len({row["row_id"] for row in values}) != len(values):
        raise ValueError("Cache rows must be nonempty with unique keys.")
    metadata = {
        "cache_version": "segmented_v2",
        "resources": resource_metadata(config),
        "source_hashes": source_hashes,
        "rows": len(values),
    }
    schema = pa.schema(
        [
            ("row_id", pa.string()),
            ("review_segmented", pa.string()),
            ("description_segmented", pa.string()),
        ],
        metadata={_METADATA_KEY: json.dumps(metadata, sort_keys=True).encode("utf-8")},
    )
    table = pa.Table.from_pylist(values, schema=schema)
    sink = pa.BufferOutputStream()
    pq.write_table(table, sink, compression="zstd")
    payload = sink.getvalue().to_pybytes()
    digest = hashlib.sha256(payload).hexdigest()
    if path.with_suffix(path.suffix + ".sha256").exists():
        raise FileExistsError("Cache sidecar already exists.")
    write_once(path, payload)
    write_once(path.with_suffix(path.suffix + ".sha256"), (digest + "\n").encode("ascii"))
    return digest


class CachedSegmenter:
    """Read verified cache rows. A miss is an error, never a Java fallback."""

    def __init__(
        self, path: Path | str, *, expected_sha256: str | None = None, config_path: Path = DEFAULT_CONFIG
    ) -> None:
        path = Path(path)
        config = load_segmenter_config(config_path)
        expected = expected_sha256 or config["cache"].get("sha256")
        if not expected:
            raise ValueError("An expected cache SHA-256 is required.")
        payload = path.read_bytes()
        verify_digest(payload, expected)
        table = pq.read_table(pa.BufferReader(payload))
        metadata = (table.schema.metadata or {}).get(_METADATA_KEY)
        if metadata is None:
            raise ValueError("Cache v2 metadata is missing.")
        self.metadata = json.loads(metadata)
        if (
            self.metadata.get("cache_version") != "segmented_v2"
            or self.metadata.get("resources") != resource_metadata(config)
            or table.column_names != ["row_id", "review_segmented", "description_segmented"]
            or self.metadata.get("rows") != table.num_rows
        ):
            raise ValueError("Cache schema or preprocessing identity does not match.")
        self._rows: dict[str, dict[str, str | None]] = {}
        for row in table.to_pylist():
            if (
                not isinstance(row["row_id"], str)
                or row["row_id"] in self._rows
                or not isinstance(row["review_segmented"], str)
                or not (row["description_segmented"] is None or isinstance(row["description_segmented"], str))
            ):
                raise ValueError("Invalid or duplicate cache row.")
            self._rows[row["row_id"]] = row

    def segment(self, row_id: str, field: str = "review") -> str:
        """Look up a row key and review/description field, never raw text."""
        if field not in {"review", "description"}:
            raise ValueError("Unknown cache field.")
        row = self._rows.get(row_id)
        if row is None or row[field + "_segmented"] is None:
            raise KeyError("Required segmented cache key or field is missing.")
        value = row[field + "_segmented"]
        assert isinstance(value, str)
        return value

    def __len__(self) -> int:
        """Return the number of official rows stored in this cache."""
        return len(self._rows)
