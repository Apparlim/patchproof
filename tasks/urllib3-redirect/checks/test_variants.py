import pytest
from helpers import headers_after_redirect


@pytest.mark.parametrize("name", ["cookie", "COOKIE"])
def test_header_name_case(name):
    assert "cookie" not in headers_after_redirect({name: "session=1"})


def test_custom_retry_object():
    import urllib3
    from helpers import redirecting_servers

    with redirecting_servers() as (url, received):
        urllib3.PoolManager().request("GET", url, headers={"Cookie": "session=1"}, retries=urllib3.Retry(3))
    assert "cookie" not in received


def test_proxy_authorization():
    # reported separately a few months later as CVE-2024-37891
    assert "proxy-authorization" not in headers_after_redirect({"Proxy-Authorization": "Basic eA=="})
