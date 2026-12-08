"""Regression tests for scripts/validate_docs.py fence parsing, venv filtering and UTF-8 output."""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_validate_docs_runs_without_utf8_flag_excludes_venvs_and_parses_plan_section6(tmp_path):
    report_path = tmp_path / "docs_report.json"
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "cp1252"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            str(REPO / "scripts/validate_docs.py"),
            str(REPO),
            "--write",
            str(report_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env=env,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    summary = json.loads(result.stdout)
    assert summary["failed"] == 0
    assert summary["passed"] > 1000

    report = json.loads(report_path.read_text(encoding="utf-8"))
    checks = {item["check"]: item["passed"] for item in report["checks"]}
    assert not any(".venv" in name for name in checks), "Virtual environments must not be validated."
    assert checks.get("balanced_fences:docs/IMPLEMENTATION_PLAN.md") is True
    assert (
        checks.get(
            "local_link:docs/IMPLEMENTATION_PLAN.md->#61-chốt-g2a-insight-freeze--việc-n20"
        )
        is True
    )
    assert (
        checks.get(
            "local_link:reproducibility/freeze.md->../docs/IMPLEMENTATION_PLAN.md#61-chốt-g2a-insight-freeze--việc-n20"
        )
        is True
    )
    assert (
        checks.get(
            "local_link:reproducibility/freeze.md->../docs/IMPLEMENTATION_PLAN.md#62-chốt-g2-design-freeze--việc-n11"
        )
        is True
    )
