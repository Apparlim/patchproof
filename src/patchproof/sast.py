"""Run Semgrep and Bandit on the vulnerable package and see whether they point at the bug."""

import ast
import json
import shutil
import subprocess
from pathlib import Path

from . import source
from .task import CACHE, Task

RULES_REPO = "https://github.com/semgrep/semgrep-rules"
RULES_COMMIT = "bcee624f7732fd29d7fea9a3256a4aa9d3a9bbe3"


def rules() -> Path:
    path = CACHE / f"semgrep-rules-{RULES_COMMIT[:8]}"
    if not path.exists():
        subprocess.run(["git", "init", "-q", str(path)], check=True)
        subprocess.run(
            ["git", "-C", str(path), "fetch", "-q", "--depth", "1", RULES_REPO, RULES_COMMIT], check=True
        )
        subprocess.run(["git", "-C", str(path), "checkout", "-q", "FETCH_HEAD"], check=True)
    return path / "python"


def semgrep(work: Path) -> list[dict]:
    command = [
        "semgrep",
        "scan",
        "--metrics=off",
        "--disable-version-check",
        "--no-git-ignore",
        "--json",
        "--quiet",
    ]
    done = subprocess.run([*command, "--config", str(rules()), "."], cwd=work, capture_output=True, text=True)
    if done.returncode not in (0, 1):
        raise RuntimeError(f"semgrep failed: {done.stderr[-800:]}")
    return [
        {
            "tool": "semgrep",
            "rule": r["check_id"].split(".")[-1],
            "category": r["extra"]["metadata"].get("category", ""),
            "file": r["path"].removeprefix("./"),
            "line": r["start"]["line"],
            "end": r["end"]["line"],
            "message": " ".join(r["extra"]["message"].split()),
        }
        for r in json.loads(done.stdout)["results"]
    ]


def bandit(work: Path) -> list[dict]:
    done = subprocess.run(["bandit", "-q", "-r", ".", "-f", "json"], cwd=work, capture_output=True, text=True)
    if done.returncode not in (0, 1):
        raise RuntimeError(f"bandit failed: {done.stderr[-800:]}")
    return [
        {
            "tool": "bandit",
            "rule": r["test_id"],
            "category": "security",
            "file": r["filename"].removeprefix("./"),
            "line": min(r["line_range"]),
            "end": max(r["line_range"]),
            "message": r["issue_text"],
        }
        for r in json.loads(done.stdout)["results"]
    ]


def span(path: Path, name: str) -> tuple[int, int]:
    """First and last line of a function, class or module-level constant."""
    for node in ast.walk(ast.parse(path.read_text())):
        targets = [t.id for t in getattr(node, "targets", []) if isinstance(t, ast.Name)]
        if getattr(node, "name", None) == name or name in targets:
            return node.lineno, node.end_lineno
    raise LookupError(f"{name} not found in {path}")


def scan(task: Task) -> dict:
    for tool in ("semgrep", "bandit"):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} is not installed, run: pip install -e '.[sast]'")
    with source.workspace(task) as work:
        first, last = span(work / task.vulnerable_file, task.vulnerable_function)
        findings = sorted(semgrep(work) + bandit(work), key=lambda f: (f["file"], f["line"], f["tool"]))
    for f in findings:
        f["in_vulnerable_code"] = (
            f["file"] == task.vulnerable_file and f["line"] <= last and f["end"] >= first
        )
    return {"task": task.id, "vulnerable_lines": [first, last], "findings": findings}
