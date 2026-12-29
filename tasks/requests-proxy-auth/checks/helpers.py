import requests


def proxy_auth_header(url, proxies, env=None, monkeypatch=None):
    """The Proxy-Authorization header requests would put on a redirected request to url."""
    for name in ("http_proxy", "https_proxy", "all_proxy", "no_proxy"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.upper(), raising=False)
    for name, value in (env or {}).items():
        monkeypatch.setenv(name, value)
    session = requests.Session()
    request = requests.Request("GET", url).prepare()
    session.rebuild_proxies(request, proxies)
    return request.headers.get("Proxy-Authorization")
