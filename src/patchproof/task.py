"""A task is one real vulnerability: which release has it, which release fixed it, and its checks."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "tasks"
RESULTS = ROOT / "results"
CACHE = ROOT / ".cache"


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    cve: str
    cwe: str
    package: str
    module: str
    source_root: str
    vulnerable: str
    first_fix: str
    vulnerable_file: str
    vulnerable_function: str
    report: str
    upstream_tests: list[str] = field(default_factory=list)
    upstream_conftest: bool = False  # some projects' conftest needs packages we don't install
    upstream_outdated: list[str] = field(default_factory=list)  # tests that assert the vulnerable behaviour
    complete_fix: str = ""  # only set when the first fix turned out to be partial
    followup_cve: str = ""

    @property
    def dir(self) -> Path:
        return TASKS / self.id

    @property
    def checks(self) -> Path:
        return self.dir / "checks"

    @property
    def superficial_patch(self) -> Path:
        return self.dir / "superficial.patch"


def load(task_id: str) -> Task:
    path = TASKS / task_id / "task.toml"
    if not path.exists():
        raise SystemExit(f"unknown task {task_id!r}, choose from: {', '.join(ids())}")
    return Task(id=task_id, **tomllib.loads(path.read_text()))


def ids() -> list[str]:
    return sorted(p.parent.name for p in TASKS.glob("*/task.toml"))


def load_all(only: list[str] | None = None) -> list[Task]:
    return [load(i) for i in (only or ids())]
