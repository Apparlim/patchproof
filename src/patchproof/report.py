"""Turn saved results into the tables in the README."""

import json
from collections import defaultdict

from .evidence import SETUPS
from .grade import FIXED, SUPERFICIAL
from .stats import share
from .task import RESULTS, load_all


def table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows])


def validation() -> str:
    data = json.loads((RESULTS / "validation.json").read_text())
    rows = []
    for task in load_all():
        grades = data[task.id]
        first = grades["first fix"]
        closed = sum(first["variants"].values())
        rows.append(
            [
                f"{task.package} {task.vulnerable}",
                task.cve,
                grades["vulnerable"]["verdict"],
                grades["example only"]["verdict"],
                f"{first['verdict']}, {closed}/{len(first['variants'])} variants closed",
                task.followup_cve or "",
            ]
        )
    return table(
        ["Release", "CVE", "Unpatched", "Patch for the example only", "Official first fix", "Later CVE"], rows
    )


def static_analysis() -> str:
    rows, total, found = [], 0, 0
    for task in load_all():
        findings = json.loads((RESULTS / "sast" / f"{task.id}.json").read_text())["findings"]
        hits = [f for f in findings if f["in_vulnerable_code"]]
        total += len(findings)
        found += bool(hits)
        count = {tool: sum(f["tool"] == tool for f in findings) for tool in ("semgrep", "bandit")}
        rows.append(
            [
                task.package,
                task.cwe,
                count["semgrep"],
                count["bandit"],
                ", ".join(f["rule"] for f in hits) or "none",
            ]
        )
    text = table(["Package", "Weakness", "Semgrep", "Bandit", "Findings in the vulnerable code"], rows)
    return f"{text}\n\n{found} of {len(rows)} vulnerabilities flagged, {total} findings in total."


def model_runs() -> str:
    runs = [json.loads(p.read_text()) for p in sorted((RESULTS / "runs").glob("*/*.json"))]
    groups = defaultdict(list)
    for run in runs:
        if run["grade"]:
            groups[run["model"], run["setup"]].append(run)
    if not groups:
        return "No model runs yet."
    rows = []
    for (model, setup), group in sorted(groups.items()):
        n = len(group)
        verdicts = [r["grade"]["verdict"] for r in group]
        cost, seconds = sum(r["cost"] for r in group) / n, sum(r["seconds"] for r in group) / n
        rows.append(
            [
                model,
                f"{setup}: {SETUPS[setup]}",
                share(verdicts.count(FIXED), n),
                share(verdicts.count(SUPERFICIAL), n),
                f"${cost:.3f}",
                f"{seconds:.0f} s",
            ]
        )
    summary = table(["Model", "Setup", "Fixed", "Superficial", "Cost per run", "Time per run"], rows)
    return (
        summary
        + "\n\n"
        + "\n\n".join(_grid(model, groups) for model in sorted({model for model, _ in groups}))
    )


def _grid(model: str, groups: dict) -> str:
    """Every verdict of one model, task by setup."""
    rows = []
    for task in load_all():
        cells = [
            ", ".join(r["grade"]["verdict"] for r in groups.get((model, setup), []) if r["task"] == task.id)
            for setup in SETUPS
        ]
        rows.append([task.package, *cells])
    return table([model, *SETUPS], rows)
