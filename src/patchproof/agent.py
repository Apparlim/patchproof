"""One model, one conversation, one attempt."""

import time
from dataclasses import dataclass, field

from . import evidence, source
from .grade import grade
from .model import BudgetSpent, TooSlow
from .task import Task
from .tools import SPECS, Workspace

MAX_REPLIES = 30
SYSTEM = (
    "You are fixing a security vulnerability in a Python package. Read the code before you change it. "
    "Keep the package's public behaviour the same for ordinary use. You cannot run code."
)


@dataclass
class Attempt:
    task: str
    setup: str
    model: str
    number: int
    ended: str = "reply limit"
    replies: int = 0
    seconds: float = 0.0
    cost: float = 0.0
    patch: str = ""
    grade: dict = field(default_factory=dict)
    messages: list = field(default_factory=list)


def attempt(task: Task, setup: str, model, number: int = 1, minutes: float = 30) -> Attempt:
    result = Attempt(task.id, setup, model.name, number)
    started = time.monotonic()
    with source.workspace(task) as work:
        tools = Workspace(work)
        messages = result.messages
        messages += [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": evidence.prompt(task, setup, work)},
        ]
        while result.replies < MAX_REPLIES:
            left = minutes * 60 - (time.monotonic() - started)
            try:
                if left <= 0:
                    raise TooSlow
                message, cost = model.reply(messages, SPECS, left)
            except BudgetSpent:
                result.ended = "budget"
                break
            except TooSlow:
                result.ended = "time limit"
                break
            result.replies += 1
            result.cost += cost
            messages.append(message)
            calls = message.get("tool_calls") or []
            for call in calls:
                name, arguments = call["function"]["name"], call["function"]["arguments"]
                output = "ok" if name == "finish" else tools.call(name, arguments)
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": output})
            if not calls or any(c["function"]["name"] == "finish" for c in calls):
                result.ended = "finished"
                break
        result.seconds = round(time.monotonic() - started, 1)
        result.patch = source.diff(task, work)
        # a run cut off by the budget says nothing about the model, so it isn't graded
        if result.ended != "budget":
            result.grade = grade(task, work).as_dict()
    return result
