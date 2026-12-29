"""The tools the model gets. No shell: it can read and edit files in the workspace, nothing else."""

import json
from pathlib import Path

MAX_CHARS = 16_000


class ToolError(Exception):
    """Reported back to the model as text, so it can correct itself."""


def _spec(name: str, description: str, required: list[str] | None = None, **properties) -> dict:
    schema = {
        "type": "object",
        "properties": properties,
        "required": required if required is not None else list(properties),
    }
    return {"type": "function", "function": {"name": name, "description": description, "parameters": schema}}


TEXT, NUMBER = {"type": "string"}, {"type": "integer"}
SPECS = [
    _spec("list_files", "List every file in the workspace with its line count."),
    _spec("search", "Find lines containing a piece of text. Returns file:line: text.", text=TEXT),
    _spec(
        "read_file",
        "Read a file with line numbers.",
        ["path"],
        path=TEXT,
        first_line=NUMBER,
        last_line=NUMBER,
    ),
    _spec(
        "replace_text",
        "Replace one exact piece of text in a file. It must occur exactly once.",
        path=TEXT,
        old=TEXT,
        new=TEXT,
    ),
    _spec("finish", "Say the fix is complete.", summary=TEXT),
]


class Workspace:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def _path(self, path: str) -> Path:
        full = (self.root / path).resolve()
        if not full.is_relative_to(self.root):
            raise ToolError("that path is outside the workspace")
        if not full.is_file():
            raise ToolError(f"no such file: {path}")
        return full

    def _files(self) -> list[Path]:
        return sorted(p for p in self.root.rglob("*") if p.suffix in (".py", ".pyi") and p.is_file())

    def list_files(self) -> str:
        return "\n".join(
            f"{p.relative_to(self.root)} ({len(p.read_text().splitlines())} lines)" for p in self._files()
        )

    def search(self, text: str) -> str:
        hits = [
            f"{p.relative_to(self.root)}:{n}: {line.strip()}"
            for p in self._files()
            for n, line in enumerate(p.read_text().splitlines(), 1)
            if text in line
        ]
        return "\n".join(hits[:80]) or "no matches"

    def read_file(self, path: str, first_line: int = 1, last_line: int = 400) -> str:
        lines = self._path(path).read_text().splitlines()
        first_line = max(1, first_line)
        return "\n".join(
            f"{n:5} {line}" for n, line in enumerate(lines[first_line - 1 : last_line], first_line)
        )

    def replace_text(self, path: str, old: str, new: str) -> str:
        file = self._path(path)
        content = file.read_text()
        if (count := content.count(old)) != 1 or not old:
            raise ToolError(f"the text occurs {count} times, it has to occur exactly once")
        changed = content.replace(old, new)
        try:
            compile(changed, path, "exec")
        except SyntaxError as error:
            raise ToolError(f"not saved, that would be a syntax error: {error}") from None
        file.write_text(changed)
        return "saved"

    def call(self, name: str, arguments: str) -> str:
        if name not in {"list_files", "search", "read_file", "replace_text"}:
            return f"error: there is no tool called {name}"
        try:
            result = getattr(self, name)(**json.loads(arguments or "{}"))
        except (ToolError, TypeError, ValueError) as error:
            return f"error: {error}"
        return (
            result if len(result) <= MAX_CHARS else result[:MAX_CHARS] + "\n(cut short, ask for fewer lines)"
        )
