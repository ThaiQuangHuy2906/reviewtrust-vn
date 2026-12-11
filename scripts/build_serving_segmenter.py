"""Repackage pinned VnCoreNLP for serving without modifying its research JAR."""

import argparse
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from reviewtrust.serving.release_bundle import RESEARCH_JAR_SHA256, SEGMENTER_JAR, SERVING_JAVA
from reviewtrust.text.segment import sha256_file

REMOVED_NAMESPACES = (
    "org/apache/log4j/",
    "com/google/common/",
    "com/google/thirdparty/",
    "META-INF/maven/log4j/log4j/",
    "META-INF/maven/com.google.guava/guava/",
)
REPLACED = {"META-INF/MANIFEST.MF", "log4j.properties"}
LOGGING = b"""status=ERROR
appender.console.type=Console
appender.console.name=Console
appender.console.layout.type=PatternLayout
appender.console.layout.pattern=VnCoreNLP event %level%n
rootLogger.level=warn
rootLogger.appenderRef.console.ref=Console
"""


def java_manifest() -> bytes:
    """Set an explicit relative classpath and the serving artifact identity."""
    classpath = "Class-Path: " + " ".join(SERVING_JAVA)
    lines = ["Manifest-Version: 1.0", "Implementation-Version: vncorenlp-serving-v1", classpath[:70]]
    lines.extend(" " + classpath[i:i + 69] for i in range(70, len(classpath), 69))
    return ("\r\n".join(lines) + "\r\n\r\n").encode("ascii")


def classes(names: list[str]) -> set[str]:
    """List class entries, excluding module descriptors unused on the classpath."""
    return {name for name in names if name.endswith(".class") and not name.endswith("module-info.class")}


def _write_entry(archive: zipfile.ZipFile, name: str, data: bytes) -> None:
    entry = zipfile.ZipInfo(name)
    # Keep the ZIP creator field of the approved artifact on every build host.
    entry.create_system = 0
    archive.writestr(entry, data)


def build(research: Path, deps: Path, output: Path) -> str:
    """Verify source pins, reject class collisions and write deterministic JAR bytes."""
    if sha256_file(research) != RESEARCH_JAR_SHA256:
        raise ValueError("Research JAR differs from the approved source.")
    with zipfile.ZipFile(research) as source:
        names = source.namelist()
        if len(set(names)) != len(names):
            raise ValueError("Research JAR contains duplicate entries.")
        kept = [name for name in names if name not in REPLACED and not name.startswith(REMOVED_NAMESPACES)]
        seen = classes(kept)
        for name, expected in SERVING_JAVA.items():
            jar = deps / name
            if sha256_file(jar) != expected:
                raise ValueError(f"Dependency fingerprint mismatch: {name}.")
            with zipfile.ZipFile(jar) as library:
                members = library.namelist()
                incoming = classes(members)
                if seen & incoming or len(set(members)) != len(members):
                    raise ValueError(f"Duplicate class or entry in {name}.")
                seen.update(incoming)
        output.mkdir()
        with zipfile.ZipFile(output / SEGMENTER_JAR, "x") as jar:
            _write_entry(jar, "META-INF/MANIFEST.MF", java_manifest())
            _write_entry(jar, "log4j2.properties", LOGGING)
            for name in sorted(kept):
                _write_entry(jar, name, source.read(name))
    for name in SERVING_JAVA:
        shutil.copyfile(deps / name, output / name)
    return sha256_file(output / SEGMENTER_JAR)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("research_jar", type=Path)
    parser.add_argument("dependencies", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(build(args.research_jar, args.dependencies, args.output))
