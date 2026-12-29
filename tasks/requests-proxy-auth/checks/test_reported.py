from helpers import proxy_auth_header

PROXY = "http://user:pass@proxy.example:3128"


def test_credentials_stay_off_https_requests(monkeypatch):
    assert proxy_auth_header("https://site.example/", {"https": PROXY}, monkeypatch=monkeypatch) is None
