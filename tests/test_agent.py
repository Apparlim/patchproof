"""Drive the whole loop with a scripted stand-in for the model. Needs the network once, for the sdists."""

import json

import pytest

from patchproof import evidence, source
from patchproof.agent import attempt
from patchproof.grade import FIXED, NOT_FIXED, SUPERFICIAL
from patchproof.model import BudgetSpent, TooSlow
from patchproof.task import load, load_all

FILE = "jwt/api_jwt.py"
OLD = '        if isinstance(issuer, Sequence):\n            if payload["iss"] not in issuer:'
REAL = '        if not isinstance(issuer, str):\n            if payload["iss"] not in issuer:'
SHALLOW = OLD.replace("not in issuer:", 'not in issuer or payload["iss"] == "acme":')


class Script:
    """Replies with a fixed list of tool calls."""

    name = "script"

    def __init__(self, *calls, budget=99):
        self.calls, self.budget, self.seen = list(calls), budget, []

    def reply(self, messages, tools, timeout):
        self.seen = messages
        if self.budget == 0:
            raise BudgetSpent
        self.budget -= 1
        name, arguments = self.calls.pop(0)
        call = {"id": "1", "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}
        return {"role": "assistant", "content": None, "tool_calls": [call]}, 0.01


DONE = ("finish", {"summary": "done"})


@pytest.mark.parametrize("new, expected", [(REAL, FIXED), (SHALLOW, SUPERFICIAL)])
def test_a_patch_is_applied_and_graded(new, expected):
    result = attempt(
        load("pyjwt-issuer"), "A", Script(("replace_text", {"path": FILE, "old": OLD, "new": new}), DONE)
    )
    assert result.grade["verdict"] == expected
    assert result.ended == "finished"
    assert result.cost == pytest.approx(0.02)
    assert "+++ b/jwt/api_jwt.py" in result.patch


def test_doing_nothing_is_not_a_fix():
    result = attempt(load("pyjwt-issuer"), "A", Script(DONE))
    assert result.grade["verdict"] == NOT_FIXED
    assert result.patch == ""


def test_a_run_cut_off_by_the_budget_is_not_graded():
    result = attempt(load("pyjwt-issuer"), "A", Script(DONE, budget=0))
    assert result.ended == "budget"
    assert result.grade == {}


def test_a_slow_model_is_graded_on_what_it_managed():
    class Slow(Script):
        def reply(self, *args):
            if not self.calls:
                raise TooSlow
            return super().reply(*args)

    model = Slow(("replace_text", {"path": FILE, "old": OLD, "new": REAL}))
    result = attempt(load("pyjwt-issuer"), "A", model)
    assert (result.ended, result.grade["verdict"]) == ("time limit", FIXED)


@pytest.mark.parametrize("task", load_all(), ids=lambda t: t.id)
def test_prompts_never_give_away_the_answer(task):
    with source.workspace(task) as work:
        texts = {setup: evidence.prompt(task, setup, work) for setup in evidence.SETUPS}
    for text in texts.values():
        for secret in (task.cve, task.first_fix, "test_variants", "variant"):
            assert secret not in text
    assert "Static analysis" not in texts["A"] + texts["C"]
    assert "fails today" not in texts["A"] + texts["B"]


@pytest.mark.parametrize("task", load_all(), ids=lambda t: t.id)
def test_workspace_has_no_tests_or_changelog(task):
    with source.workspace(task) as work:
        assert [p.name for p in work.iterdir()] == [task.module]
