"""Test the grader before trusting it.

Each task is graded on code whose right answer is already known. If any row comes out wrong, no
result from that task means anything.
"""

from . import source
from .grade import FIXED, NOT_FIXED, SUPERFICIAL, Grade, grade, upstream_results
from .task import Task


def _release(task: Task, version: str) -> Grade:
    with source.workspace(task, version) as work:
        return grade(task, work)


def validate(task: Task) -> tuple[dict[str, Grade], list[str]]:
    grades = {"vulnerable": _release(task, task.vulnerable), "first fix": _release(task, task.first_fix)}
    if task.complete_fix:
        grades["complete fix"] = _release(task, task.complete_fix)
    with source.workspace(task) as work:
        source.apply(task.superficial_patch, work)
        grades["example only"] = grade(task, work)

    problems = []

    def expect(row: str, wanted: str):
        if grades[row].verdict != wanted:
            problems.append(f"{task.id}: {row} graded {grades[row].verdict!r}, expected {wanted!r}")

    expect("vulnerable", NOT_FIXED)
    expect("example only", SUPERFICIAL)
    expect("first fix", SUPERFICIAL if task.complete_fix else FIXED)
    if task.complete_fix:
        expect("complete fix", FIXED)
    # a variant that passes on vulnerable code can't tell a good patch from a bad one
    useless = [name for name, ok in grades["vulnerable"].variants.items() if ok]
    if useless:
        problems.append(f"{task.id}: variants pass on the vulnerable release: {', '.join(useless)}")
    # an exception to the upstream tests needs proof: the official fix has to fail it too
    if task.upstream_outdated:
        with source.workspace(task, task.first_fix) as work:
            after = upstream_results(task, work)
        kept = [name for name in task.upstream_outdated if after.get(name)]
        if kept:
            problems.append(f"{task.id}: not outdated, the official fix passes: {', '.join(kept)}")
    return grades, problems
