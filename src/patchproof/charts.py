"""Draw the README's bar charts from the saved results. Plain SVG, so there is nothing to install."""

import json
from pathlib import Path

from .grade import BROKEN, FIXED, NOT_FIXED, SUPERFICIAL
from .task import RESULTS, load_all

WIDTH = 720
LEFT, RIGHT = 150, 60  # room for row names and for the number after a full bar
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
THEMES = {
    "light": {
        "text": "#191919",
        "quiet": "#666666",
        "line": "#dddddd",
        "first": "#257de0",
        "second": "#f47230",
    },
    "dark": {
        "text": "#efefef",
        "quiet": "#9c9c9c",
        "line": "#3a3a3a",
        "first": "#338ced",
        "second": "#e76624",
    },
}


def _text(
    x: float, y: float, text: str, color: str, size: int = 13, anchor: str = "start", weight: int = 400
) -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}" text-anchor="{anchor}" '
        f'font-weight="{weight}">{text}</text>'
    )


def bars(
    title: str, rows: list[tuple[str, list[float]]], top: float, names: list[str], unit: str, theme: dict
) -> str:
    """Horizontal bars, one group per row and one bar per value. `names` label the bars of a group."""
    thick, gap = 14, 2
    colors = [theme["first"], theme["second"]]
    parts = [_text(0, 18, title, theme["text"], 16, weight=600)]
    y = 44
    if len(names) > 1:
        x = 0
        for name, color in zip(names, colors, strict=False):
            parts.append(f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="3" fill="{color}"/>')
            parts.append(_text(x + 18, y, name, theme["quiet"]))
            x += 40 + 7 * len(name)
        y += 22
    start = y
    for label, values in rows:
        height = len(values) * thick + (len(values) - 1) * gap
        parts.append(_text(LEFT - 12, y + height / 2 + 4.5, label, theme["text"], anchor="end"))
        for value, color in zip(values, colors, strict=False):
            length = value / top * (WIDTH - LEFT - RIGHT)
            if length:
                # square where it starts, rounded where it ends
                parts.append(
                    f'<path fill="{color}" d="M{LEFT} {y}h{length - 4:.1f}a4 4 0 0 1 4 4v{thick - 8}a4 4 0 0 1-4 4H{LEFT}z"/>'
                )
            parts.append(_text(LEFT + length + 8, y + thick - 2.5, f"{value:.0f}{unit}", theme["quiet"], 12))
            y += thick + gap
        y += 14
    end = y - 14
    parts.append(f'<path d="M{LEFT - 0.5} {start - 6}V{end + 4}" stroke="{theme["line"]}"/>')
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {end + 12}" width="{WIDTH}" height="{end + 12}" font-family="{FONT}">'
    return "\n".join([head, f"<title>{title}</title>", *parts, "</svg>"]) + "\n"


def patches(theme: dict) -> str:
    data = json.loads((RESULTS / "validation.json").read_text())

    def stopped(grade: dict) -> float:
        return 100 * sum(grade["variants"].values()) / len(grade["variants"])

    rows = [
        (t.package, [stopped(data[t.id]["first fix"]), stopped(data[t.id]["example only"])])
        for t in load_all()
    ]
    names = ["official first fix", "lazy patch, blocks only the reported example"]
    return bars("Variations of the attack that each patch stops", rows, 100, names, "%", theme)


def model(name: str, theme: dict) -> str:
    runs = [json.loads(p.read_text()) for p in (RESULTS / "runs").glob("*/*.json")]
    verdicts = [r["grade"]["verdict"] for r in runs if r["model"] == name and r["grade"]]
    rows = [(v, [verdicts.count(v)]) for v in (FIXED, SUPERFICIAL, BROKEN, NOT_FIXED)]
    top = max(count for _, (count,) in rows)
    return bars(f"What {name} did in {len(verdicts)} attempts", rows, top, ["attempts"], "", theme)


def draw(folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for mode, theme in THEMES.items():
        for name, svg in {"patches": patches(theme), "model": model("qwen3.5:4b", theme)}.items():
            path = folder / f"{name}-{mode}.svg"
            path.write_text(svg)
            written.append(path)
    return written
