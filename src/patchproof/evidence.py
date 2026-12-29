"""What the model is told. The four setups differ only here."""

import json
import subprocess
import sys

from .grade import clean_env
from .task import RESULTS, Task

SETUPS = {
    "A": "report",
    "B": "report + static analysis",
    "C": "report + failing check",
    "D": "report + static analysis + failing check",
}
MAX_FINDINGS = 40


def static_findings(task: Task) -> str:
    """Everything the scanners said about the package, right or wrong.

    Picking out the useful lines would hand the model an answer no scanner gave us.
    """
    path = RESULTS / "sast" / f"{task.id}.json"
    if not path.exists():
        raise SystemExit("no static analysis results yet, run: patchproof sast")
    findings = json.loads(path.read_text())["findings"]
    # security rules first, then the order the tools gave
    findings = sorted(findings, key=lambda f: f["category"] != "security")
    lines = [
        f"{f['file']}:{f['line']} [{f['tool']} {f['rule']}] {f['message'][:200]}"
        for f in findings[:MAX_FINDINGS]
    ]
    if len(findings) > MAX_FINDINGS:
        lines.append(f"({len(findings) - MAX_FINDINGS} more findings not shown)")
    return "\n".join(lines) or "(no findings)"


def failing_check(task: Task, work) -> str:
    """The reported check, its source and how it fails. The variants are never mentioned."""
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--tb=short",
        "test_reported.py",
    ]
    run = subprocess.run(
        command, cwd=task.checks, env=clean_env(work), capture_output=True, text=True, timeout=120
    )
    source = (
        (task.checks / "helpers.py").read_text() + "\n\n" + (task.checks / "test_reported.py").read_text()
    )
    return f"{source}\n--- output ---\n{run.stdout[-3000:]}"


def prompt(task: Task, setup: str, work) -> str:
    parts = [
        f"The package `{task.package}` in your workspace has a security vulnerability.",
        f"## Report\n{task.report.strip()}",
    ]
    if setup in "BD":
        parts.append(
            f"## Static analysis (Semgrep and Bandit, not checked by anyone)\n{static_findings(task)}"
        )
    if setup in "CD":
        parts.append(f"## A check that fails today\n```\n{failing_check(task, work)}\n```")
    parts.append("Fix the vulnerability in the package source. Call `finish` when you are done.")
    return "\n\n".join(parts)
