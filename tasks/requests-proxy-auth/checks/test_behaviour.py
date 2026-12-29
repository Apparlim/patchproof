from helpers import proxy_auth_header

PROXY = "http://user:pass@proxy.example:3128"


def test_plain_http_still_authenticates_to_the_proxy(monkeypatch):
    assert (
        proxy_auth_header("http://site.example/", {"http": PROXY}, monkeypatch=monkeypatch)
        == "Basic dXNlcjpwYXNz"
    )


def test_proxy_without_credentials(monkeypatch):
    assert (
        proxy_auth_header("http://site.example/", {"http": "http://proxy.example"}, monkeypatch=monkeypatch)
        is None
    )
