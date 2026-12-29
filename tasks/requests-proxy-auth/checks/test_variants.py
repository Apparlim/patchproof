from helpers import proxy_auth_header

PROXY = "http://user:pass@proxy.example:3128"


def test_proxy_from_environment(monkeypatch):
    env = {"HTTPS_PROXY": PROXY}
    assert proxy_auth_header("https://site.example/", {}, env, monkeypatch) is None


def test_https_proxy_url(monkeypatch):
    proxies = {"https": PROXY.replace("http:", "https:")}
    assert proxy_auth_header("https://site.example:8443/a?b=c", proxies, monkeypatch=monkeypatch) is None


def test_other_credentials(monkeypatch):
    proxies = {"https": "http://admin:s3cret@10.0.0.1:8080"}
    assert proxy_auth_header("https://other.example/", proxies, monkeypatch=monkeypatch) is None
