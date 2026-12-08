"""Verify the shared local CUDA lock stays synchronized with the CPU lock."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read_lines(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def _pin_map(lines: list[str]) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in lines:
        if line.startswith("--"):
            continue
        name, sep, version = line.partition("==")
        assert sep == "==", f"Expected exact pin, got: {line}"
        pins[name.lower()] = version
    return pins


def test_cuda_lock_matches_cpu_lock_except_torch_cu132() -> None:
    cpu_lines = _read_lines(ROOT / "requirements.lock")
    cuda_lines = _read_lines(ROOT / "requirements-cuda.lock")

    assert "--extra-index-url https://download.pytorch.org/whl/cpu" in cpu_lines
    assert "--extra-index-url https://download.pytorch.org/whl/cu132" in cuda_lines
    assert "--only-binary=:all:" in cuda_lines
    assert "--no-binary=py-vncorenlp" in cuda_lines

    cpu_pins = _pin_map(cpu_lines)
    cuda_pins = _pin_map(cuda_lines)

    assert cpu_pins["torch"] == "2.15.0+cpu"
    assert cuda_pins["torch"] == "2.15.0+cu132"

    cpu_other = {name: ver for name, ver in cpu_pins.items() if name != "torch"}
    cuda_other = {name: ver for name, ver in cuda_pins.items() if name != "torch"}
    assert cuda_other == cpu_other
