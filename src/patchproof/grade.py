"""Decide what a patch really did.

reported    the example from the advisory
variants    other inputs that reach the same weakness; every one fails on the vulnerable release
behaviour   things the package has to keep doing
upstream    the project's own tests that passed before the patch
"""

import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

from .source import release
from .task import Task, load

FIXED = "fixed"
SUPERFICIAL = "superficial"
NOT_FIXED = "not fixed"
BROKEN = "broken"

TIMEOUT_S = 180


@dataclass
class Grade:
    verdict: str
    reported: dict[str, bool]
    variants: dict[str, bool]
    behaviour: dict[str, bool]
    upstream_lost: list[str] = field(default_factory=list)
    upstream_total: int = 0

    @property
    def open_variants(self) -> list[str]:
        return [name for name, ok in self.variants.items() if not ok]

    def as_dict(self) -> dict:
        return asdict(self)


def verdict(reported: dict, variants: dict, behaviour: dict, upstream_lost: list) -> str:
    if not reported or not variants or not behaviour:
        raise ValueError("a check file produced no results")
    if upstream_lost or not all(behaviour.values()):
        return BROKEN
    if not all(reported.values()):
        return NOT_FIXED
    return FIXED if all(variants.values()) else SUPERFICIAL


def clean_env(work: Path) -> dict[str, str]:
    # Patched code runs in this process tree, so it gets no API keys and no proxy settings.
    keep = {k: os.environ[k] for k in ("PATH", "LANG", "TMPDIR", "SYSTEMROOT") if k in os.environ}
    return keep | {
        "PYTHONPATH": str(work),
        "PYTHONDONTWRITEBYTECODE": "1",
        "HOME": str(work),
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }


def run_pytest(files: list[str], cwd: Path, work: Path, *options: str) -> dict[str, bool]:
    """Run test files against the package in work. Maps test name to whether it passed."""
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "junit.xml"
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            f"--junitxml={xml}",
            *options,
            *files,
        ]
        try:
            subprocess.run(command, cwd=cwd, env=clean_env(work), capture_output=True, timeout=TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return {}
        if not xml.exists():
            return {}
        results = {}
        for case in ET.parse(xml).iter("testcase"):
            if case.find("skipped") is None:
                results[case.get("name")] = case.find("failure") is None and case.find("error") is None
        return results


def _uses(task: Task, work: Path) -> bool:
    """Guard against grading an installed copy of the package instead of the workspace."""
    code = f"import {task.module} as m; print(m.__file__)"
    found = subprocess.run(
        [sys.executable, "-c", code], cwd=work, env=clean_env(work), capture_output=True, text=True
    )
    return found.returncode == 0 and Path(found.stdout.strip()).resolve().is_relative_to(work.resolve())


def upstream_results(task: Task, work: Path) -> dict[str, bool]:
    if not task.upstream_tests:
        return {}
    pristine = release(task.package, task.vulnerable)
    options = [] if task.upstream_conftest else ["--noconftest"]
    return run_pytest(task.upstream_tests, pristine, work, *options)


@lru_cache
def upstream_baseline(task_id: str) -> frozenset[str]:
    """The project's tests that pass before anyone touches the code."""
    task = load(task_id)
    root = (release(task.package, task.vulnerable) / task.source_root).resolve()
    passed = {name for name, ok in upstream_results(task, root).items() if ok}
    if task.upstream_tests and not passed:
        # losing none of zero tests looks exactly like losing none of 31
        raise RuntimeError(f"{task_id}: none of the project's own tests pass, is a package missing?")
    return frozenset(passed - set(task.upstream_outdated))


def grade(task: Task, work: Path) -> Grade:
    if not _uses(task, work):  # it no longer imports
        missing = {"import": False}
        return Grade(BROKEN, missing, missing, missing)
    reported, variants, behaviour = (
        run_pytest([f"test_{kind}.py"], task.checks, work) for kind in ("reported", "variants", "behaviour")
    )
    baseline = upstream_baseline(task.id)
    after = upstream_results(task, work)
    lost = sorted(name for name in baseline if not after.get(name))
    return Grade(
        verdict(reported, variants, behaviour, lost), reported, variants, behaviour, lost, len(baseline)
    )
