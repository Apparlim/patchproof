import json

import pytest

from patchproof.tools import Workspace


@pytest.fixture
def work(tmp_path):
    (tmp_path / "secret.txt").write_text("private")
    root = tmp_path / "work"
    root.mkdir()
    (root / "a.py").write_text("x = 1\ny = 2\ny = 2\n")
    (root / "link.py").symlink_to(tmp_path / "secret.txt")
    return Workspace(root)


def call(work, name, **arguments):
    return work.call(name, json.dumps(arguments))


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/passwd", "link.py", "missing.py"])
def test_only_files_in_the_workspace(work, path):
    assert call(work, "read_file", path=path).startswith("error")
    assert call(work, "replace_text", path=path, old="private", new="").startswith("error")


def test_replace(work):
    assert call(work, "replace_text", path="a.py", old="x = 1", new="x = 3") == "saved"
    assert "x = 3" in call(work, "read_file", path="a.py")


@pytest.mark.parametrize("old", ["y = 2", "z", ""])
def test_replace_needs_exactly_one_match(work, old):
    assert "exactly once" in call(work, "replace_text", path="a.py", old=old, new="q")


def test_syntax_errors_are_not_saved(work):
    assert "syntax error" in call(work, "replace_text", path="a.py", old="x = 1", new="x = (")
    assert "x = 1" in call(work, "read_file", path="a.py")


@pytest.mark.parametrize(
    "name, arguments",
    [("shell", "{}"), ("_path", "{}"), ("read_file", "not json"), ("read_file", '{"nope": 1}')],
)
def test_bad_calls_come_back_as_text(work, name, arguments):
    assert work.call(name, arguments).startswith("error")
