import argparse
import json
import tempfile
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from . import report, source
from .evidence import SETUPS
from .task import RESULTS, load, load_all


def _save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def validate(args) -> int:
    from .validate import validate as check

    results, problems = {}, []
    for task in load_all(args.task):
        grades, found = check(task)
        results[task.id] = {row: g.as_dict() for row, g in grades.items()}
        problems += found
        print(f"{task.id:22}", ", ".join(f"{row}: {g.verdict}" for row, g in grades.items()), flush=True)
    if not args.task:
        _save(RESULTS / "validation.json", results)
    print("\n".join(["", *problems]) if problems else "\nThe grader gave the known answer every time.")
    return 1 if problems else 0


def sast(args) -> int:
    from .sast import scan

    for task in load_all(args.task):
        result = scan(task)
        _save(RESULTS / "sast" / f"{task.id}.json", result)
        hits = sum(f["in_vulnerable_code"] for f in result["findings"])
        print(f"{task.id:22} {len(result['findings']):3} findings, {hits} in the vulnerable code", flush=True)
    return 0


def grade(args) -> int:
    from .grade import FIXED
    from .grade import grade as grade_work

    task = load(args.task_id)
    with source.workspace(task) as work:
        source.apply(args.patch.resolve(), work)
        result = grade_work(task, work)
    print(result.verdict)
    for name in [n for n, ok in result.reported.items() if not ok]:
        print(f"  still open: {name}")
    for name in result.open_variants:
        print(f"  variant still open: {name}")
    for name in [n for n, ok in result.behaviour.items() if not ok] + result.upstream_lost:
        print(f"  no longer works: {name}")
    return 0 if result.verdict == FIXED else 1


def run(args) -> int:
    from .agent import attempt
    from .model import ChatModel, Price

    model = ChatModel(args.model, Price(args.price_in, args.price_out, args.price_cached), args.budget)
    folder = RESULTS / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S")
    # go round every task and setup before repeating, so a spent budget leaves a balanced set
    for number in range(1, args.repeat + 1):
        for task in load_all(args.task):
            for setup in args.setup:
                result = attempt(task, setup, model, number, args.minutes)
                _save(folder / f"{task.id}-{setup}-{number}.json", asdict(result))
                outcome = result.grade.get("verdict", "not graded")
                print(
                    f"{task.id:22} {setup}  {outcome:12} ${result.cost:.3f}  {result.seconds:.0f} s",
                    flush=True,
                )
                if result.ended == "budget":
                    print(f"Stopped: spent ${model.spent:.2f} of ${args.budget:.2f}.")
                    return 0
    return 0


def regrade(args) -> int:
    from .grade import grade as grade_work

    for path in sorted((RESULTS / "runs").glob("*/*.json")):
        saved = json.loads(path.read_text())
        if not saved["grade"]:
            continue
        task = load(saved["task"])
        with source.workspace(task) as work, tempfile.TemporaryDirectory() as tmp:
            if saved["patch"].strip():
                patch = Path(tmp) / "saved.patch"
                patch.write_text(saved["patch"])
                source.apply(patch, work)
            grade = grade_work(task, work).as_dict()
        change = "" if grade["verdict"] == saved["grade"]["verdict"] else f"  was {saved['grade']['verdict']}"
        print(f"{path.parent.name}/{path.stem:26} {grade['verdict']}{change}", flush=True)
        _save(path, saved | {"grade": grade})
    return 0


def charts(args) -> int:
    from .charts import draw

    for path in draw(RESULTS / "charts"):
        print(path)
    return 0


def show(args) -> int:
    print(
        "## Grader\n",
        report.validation(),
        "\n## Static analysis\n",
        report.static_analysis(),
        "\n## Models\n",
        report.model_runs(),
        sep="\n",
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="patchproof", description="Does a security patch close the hole, or only the example?"
    )
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, function, text, tasks=True):
        sub = commands.add_parser(name, help=text)
        sub.set_defaults(function=function)
        if tasks:
            sub.add_argument("--task", action="append", help="only this task, can be repeated")
        return sub

    command("validate", validate, "check the grader against patches whose answer is known")
    command("sast", sast, "scan the vulnerable releases with Semgrep and Bandit")
    command("regrade", regrade, "grade the saved patches of earlier model runs again", tasks=False)
    command("charts", charts, "draw the bar charts from the saved results", tasks=False)
    command("report", show, "print the result tables", tasks=False)

    sub = command("grade", grade, "grade a patch file", tasks=False)
    sub.add_argument("task_id")
    sub.add_argument("patch", type=Path)

    sub = command("run", run, "let a model attempt the tasks")
    sub.add_argument("--model", required=True)
    sub.add_argument("--setup", nargs="+", choices=list(SETUPS), default=list(SETUPS))
    sub.add_argument("--repeat", type=int, default=1)
    sub.add_argument("--budget", type=float, default=5.0, help="stop after this many dollars (default 5)")
    sub.add_argument("--minutes", type=float, default=30, help="time limit for one attempt (default 30)")
    sub.add_argument("--price-in", type=float, required=True, help="dollars per million input tokens")
    sub.add_argument("--price-out", type=float, required=True, help="dollars per million output tokens")
    sub.add_argument("--price-cached", type=float, help="dollars per million cached input tokens")

    args = parser.parse_args(argv)
    return args.function(args)
