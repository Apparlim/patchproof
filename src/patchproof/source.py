"""Fetch releases from PyPI and make scratch copies of them.

Vulnerable code is never stored in this repository. It is downloaded on first use, checked against
the hash PyPI publishes and pinned in sources.lock, and kept in .cache.
"""

import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from .task import CACHE, ROOT, Task

LOCK = ROOT / "sources.lock"


def _lock() -> dict:
    return json.loads(LOCK.read_text()) if LOCK.exists() else {}


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def release(package: str, version: str) -> Path:
    """The unpacked sdist of one release. Treat it as read-only."""
    name = f"{package}-{version}"
    done = CACHE / "src" / name
    if done.exists():
        return done

    info = json.loads(_get(f"https://pypi.org/pypi/{package}/{version}/json"))
    sdist = next(f for f in info["urls"] if f["packagetype"] == "sdist")
    data = _get(sdist["url"])
    digest = hashlib.sha256(data).hexdigest()
    lock = _lock()
    if digest != lock.setdefault(name, digest):
        raise SystemExit(f"{name}: sdist hash {digest} does not match sources.lock")
    LOCK.write_text(json.dumps(dict(sorted(lock.items())), indent=2) + "\n")

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "sdist.tar.gz"
        archive.write_bytes(data)
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter="data")
        (root,) = [p for p in Path(tmp).iterdir() if p.is_dir()]
        done.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(root, done)
    return done


@contextmanager
def workspace(task: Task, version: str | None = None):
    """A throwaway copy of just the package, without its tests or changelog.

    A patch author who can read the changelog of a later release has been told the answer.
    """
    root = release(task.package, version or task.vulnerable) / task.source_root
    with tempfile.TemporaryDirectory(prefix=f"{task.id}-") as tmp:
        copy = Path(tmp) / "work"
        shutil.copytree(root / task.module, copy / task.module, ignore=shutil.ignore_patterns("__pycache__"))
        yield copy


def diff(task: Task, work: Path) -> str:
    """What changed in the workspace, as a patch."""
    original = release(task.package, task.vulnerable) / task.source_root
    result = subprocess.run(
        ["diff", "-ruN", "-x", "__pycache__", str(original / task.module), str(work / task.module)],
        capture_output=True,
        text=True,
    )
    text = result.stdout.replace(str(original), "a").replace(str(work), "b")
    # drop diff's own command lines and timestamps, they only add noise
    lines = [line.split("\t")[0] if line.startswith(("--- ", "+++ ")) else line for line in text.splitlines()]
    return "\n".join(line for line in lines if not line.startswith("diff ")) + "\n" if lines else ""


def apply(patch: Path, work: Path) -> None:
    subprocess.run(["patch", "-p1", "--quiet", "-i", str(patch)], cwd=work, check=True)
