import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from patchproof.model import BudgetSpent, ChatModel, Price, TooSlow


@pytest.fixture
def server(monkeypatch):
    """A fake API that fails once with 503, then answers."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(
                (
                    self.path,
                    self.headers["Authorization"],
                    json.loads(self.rfile.read(int(self.headers["Content-Length"]))),
                )
            )
            status = 503 if len(seen) == 1 else 200
            usage = {"prompt_tokens": 1_000_000, "completion_tokens": 0}
            body = json.dumps(
                {"choices": [{"message": {"role": "assistant", "content": "hi"}}], "usage": usage}
            ).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    monkeypatch.setenv("PATCHPROOF_BASE_URL", f"http://127.0.0.1:{http.server_port}/v1")
    monkeypatch.setenv("PATCHPROOF_API_KEY", "test-key")
    monkeypatch.setattr("time.sleep", lambda s: None)
    yield seen
    http.shutdown()


def test_retries_then_counts_the_cost_and_stops_at_the_budget(server):
    model = ChatModel("m", Price(2.0, 10.0), budget=2.0)
    message, cost = model.reply([{"role": "user", "content": "x"}], [])
    assert (message["content"], cost) == ("hi", 2.0)
    assert [s[0] for s in server] == ["/v1/chat/completions"] * 2
    assert server[0][1] == "Bearer test-key"
    with pytest.raises(BudgetSpent):
        model.reply([], [])


def test_a_reply_that_takes_too_long_is_not_retried(monkeypatch):
    calls = []

    def slow(*args, **kwargs):
        calls.append(kwargs["timeout"])
        raise TimeoutError

    monkeypatch.setenv("PATCHPROOF_API_KEY", "test-key")
    monkeypatch.setattr("urllib.request.urlopen", slow)
    with pytest.raises(TooSlow):
        ChatModel("m", Price(1, 1), 1).reply([], [], timeout=5)
    assert calls == [5]


def test_needs_a_key_for_a_remote_api(monkeypatch):
    monkeypatch.delenv("PATCHPROOF_API_KEY", raising=False)
    monkeypatch.delenv("PATCHPROOF_BASE_URL", raising=False)
    with pytest.raises(SystemExit):
        ChatModel("m", Price(1, 1), 1)
