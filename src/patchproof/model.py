"""A small client for any API that speaks the OpenAI chat completions format."""

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


class BudgetSpent(Exception):
    pass


class TooSlow(Exception):
    pass


@dataclass
class Price:
    """US dollars per million tokens."""

    input: float
    output: float
    cached: float | None = None

    def cost(self, usage: dict) -> float:
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        rate = self.input if self.cached is None else self.cached
        fresh = usage.get("prompt_tokens", 0) - cached
        return (fresh * self.input + cached * rate + usage.get("completion_tokens", 0) * self.output) / 1e6


RETRY = {408, 409, 429, 500, 502, 503, 504, 529}


class ChatModel:
    def __init__(self, name: str, price: Price, budget: float):
        self.name, self.price, self.budget = name, price, budget
        self.spent = 0.0
        self.url = (
            os.environ.get("PATCHPROOF_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            + "/chat/completions"
        )
        self.key = os.environ.get("PATCHPROOF_API_KEY", "")
        if not self.key and "localhost" not in self.url and "127.0.0.1" not in self.url:
            raise SystemExit("set PATCHPROOF_API_KEY, or point PATCHPROOF_BASE_URL at a local server")

    def reply(self, messages: list[dict], tools: list[dict], timeout: float = 600) -> tuple[dict, float]:
        """One assistant message and what it cost."""
        if self.spent >= self.budget:
            raise BudgetSpent(f"${self.spent:.2f} of ${self.budget:.2f}")
        body = json.dumps({"model": self.name, "messages": messages, "tools": tools}).encode()
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"}
        for attempt in range(6):
            try:
                request = urllib.request.Request(self.url, body, headers)
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    data = json.load(response)
                break
            except urllib.error.HTTPError as error:
                if error.code not in RETRY or attempt == 5:
                    raise RuntimeError(
                        f"API error {error.code}: {error.read()[:400].decode(errors='replace')}"
                    ) from None
            except TimeoutError:
                # asking again would only take as long again
                raise TooSlow from None
            except urllib.error.URLError:
                if attempt == 5:
                    raise
            time.sleep(2**attempt)
        cost = self.price.cost(data.get("usage") or {})
        self.spent += cost
        return data["choices"][0]["message"], cost
