"""Prepare private Kaggle archives from a verified source tree and built wheel."""

import hashlib
import shutil
from collections.abc import Sequence
from pathlib import Path
from typing import Any
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

from reviewtrust.data.errors import DataIntegrityError
from reviewtrust.data.fingerprints import ARCHIVES, UIT_FILES, verify_corpora
from reviewtrust.data.manifests import FOLD_HASHES, load_manifest
from reviewtrust.data.storage import json_bytes, write_once
from reviewtrust.text.segment import CachedSegmenter


def _digest(path: Path) -> str:
    """Hash file bytes without parsing or printing private contents."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare_kaggle_data(
    data: Path, *, directory: Path = Path("/kaggle/working/viettrust-data-runtime"),
) -> Path:
    """Restore source ZIPs extracted by Kaggle, retaining every corpus hash.

    Only the registered cache, manifests and UIT files are copied. Original
    archives are copied from the attachment when present or downloaded from
    the pinned author commit. No labels are parsed and no CSV is repackaged.
    Existing conflicting bytes stop preparation instead of being overwritten.
    """
    data, directory = data.resolve(), directory.resolve()
    source = data / "raw/vispamdetection/dataset"
    files = [
        *(Path("raw/UIT-ViSD4SA") / name for name in UIT_FILES),
        *(Path("manifests") / f"{name}.json" for name in FOLD_HASHES),
        Path("interim/segmented_v2.parquet"),
        Path("interim/segmented_v2.parquet.sha256"),
    ]
    if any(not (data / name).is_file() for name in files):
        raise FileNotFoundError("The attached data bundle lacks a registered input file.")
    if all((source / name).is_file() for name in ARCHIVES):
        verify_corpora(data)
        return data
    if directory == data:
        raise ValueError("Restored inputs require a separate writable directory.")
    for relative in files:
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if _digest(target) != _digest(data / relative):
                raise DataIntegrityError("An existing runtime input differs from the attachment.")
        else:
            shutil.copy2(data / relative, target)
    archives = directory / "raw/vispamdetection/dataset"
    archives.mkdir(parents=True, exist_ok=True)
    base = (
        "https://raw.githubusercontent.com/sonlam1102/vispamdetection/"
        "01a965c7dc67a1059153d2cfc26b681fc8b9cfb4/dataset/"
    )
    for name, expected in ARCHIVES.items():
        original, target = source / name, archives / name
        if original.is_file() and _digest(original) != expected:
            raise DataIntegrityError("Attached archive fingerprint does not match.")
        if not target.exists():
            if original.is_file():
                shutil.copy2(original, target)
            else:
                partial = target.with_suffix(".zip.part")
                with urlopen(base + name, timeout=60) as response, partial.open("wb") as stream:
                    shutil.copyfileobj(response, stream)
                if _digest(partial) != expected:
                    raise DataIntegrityError("Downloaded archive fingerprint does not match.")
                partial.replace(target)
        if _digest(target) != expected:
            raise DataIntegrityError("Runtime archive fingerprint does not match.")
    verify_corpora(directory)
    return directory


def prepare_kaggle(
    root: Path, *, directory: Path = Path("artifacts/week6/kaggle"),
    wheel_path: Path | None = None, code_paths: Sequence[Path] | None = None,
) -> dict[str, Any]:
    """Package code and ignored data locally; never upload or publish datasets."""
    root = root.resolve()
    directory = directory.resolve()
    if not directory.is_relative_to(root / "artifacts"):
        raise ValueError("Kaggle archives must stay in the ignored artifacts directory.")
    if directory.exists():
        raise FileExistsError("Kaggle package already exists; select a new directory.")
    data = root / "data"
    verify_corpora(data)
    for name in FOLD_HASHES:
        load_manifest(name, directory=data / "manifests")
    cache = CachedSegmenter(
        data / "interim/segmented_v2.parquet", config_path=root / "configs/text/segmenter.yaml"
    )
    if len(cache) != 23181:
        raise ValueError("Kaggle requires the complete registered segmentation cache.")
    wheel = wheel_path.resolve() if wheel_path is not None else root / "dist/reviewtrust-4.2.0-py3-none-any.whl"
    sources = {
        p.relative_to(root / "src").as_posix(): p.read_bytes()
        for p in (root / "src/reviewtrust").rglob("*.py")
    }
    with ZipFile(wheel) as zipped:
        actual = {
            name for name in zipped.namelist() if name.startswith("reviewtrust/") and name.endswith(".py")
        }
        if actual != set(sources) or any(zipped.read(name) != payload for name, payload in sources.items()):
            raise ValueError("Built wheel does not contain the current source files.")
        if any(
            name.endswith((".csv", ".jsonl", ".parquet", ".safetensors", ".npy"))
            for name in zipped.namelist()
        ):
            raise ValueError("Built wheel contains a private data/model artifact.")
    extra = list((root / "configs").rglob("*.yaml")) if code_paths is None else [root / p for p in code_paths]
    if any(not path.resolve().is_relative_to(root) for path in extra):
        raise ValueError("Code package inputs must stay within the source repository.")
    code_files = [wheel, root / "requirements-kaggle.txt", *extra]
    data_files = [
        *(data / "raw/vispamdetection/dataset" / name for name in ARCHIVES),
        *(data / "raw/UIT-ViSD4SA/data" / f"{split}.jsonl" for split in ("train", "dev", "test")),
        *(data / "manifests" / f"{name}.json" for name in FOLD_HASHES),
        data / "interim/segmented_v2.parquet",
        data / "interim/segmented_v2.parquet.sha256",
    ]
    if any(not path.is_file() for path in [*code_files, *data_files]):
        raise ValueError("A required private artifact is missing.")
    directory.mkdir(parents=True)
    hashes = {}
    for name, files in (("viettrust-code.zip", code_files), ("viettrust-data.zip", data_files)):
        path = directory / name
        with ZipFile(path, "x", compression=ZIP_DEFLATED) as zipped:
            for source in files:
                relative = (
                    source.name
                    if source == wheel
                    else source.relative_to(data if name == "viettrust-data.zip" else root).as_posix()
                )
                zipped.write(source, relative)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    report = {
        "version": "kaggle_package_v1",
        "archives": hashes,
        "cache_rows": len(cache),
        "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
        "dataset_visibility_required": "Private",
        "uploaded": False,
        "code_files": len(code_files),
        "data_files": len(data_files),
        "held_out_storage": "Private bytes only; loading labels remains gated",
        "gpu_verified": False,
    }
    write_once(directory / "manifest.json", json_bytes(report))
    return report


def restore_screen_output(archive: Path, output: Path) -> None:
    """Restore a private N03 ZIP into a new directory with checked member paths."""
    from reviewtrust.training.registry import write_matching

    if output.exists() or output.is_symlink():
        raise FileExistsError("Resume extraction requires a new output directory.")
    root = output.resolve()
    with ZipFile(archive) as zipped:
        entries = zipped.infolist()
        names = [item.filename for item in entries]
        if len(set(names)) != len(names) or "identity.json" not in names:
            raise ValueError("A resume ZIP requires unique paths and its N03 identity.")
        for item in entries:
            parts = Path(item.filename.replace("\\", "/"))
            if (parts.is_absolute() or ".." in parts.parts or ":" in item.filename or "\\" in item.filename
                    or not (root / parts).resolve().is_relative_to(root)
                    or item.external_attr >> 16 & 0o170000 == 0o120000):
                raise ValueError("Unsafe resume archive member.")
        if zipped.testzip() is not None:
            raise ValueError("Resume ZIP failed CRC validation.")
        for item in entries:
            if not item.is_dir():
                write_matching(root / item.filename, zipped.read(item))
