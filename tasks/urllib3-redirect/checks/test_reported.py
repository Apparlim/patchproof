from helpers import headers_after_redirect


def test_cookie_is_dropped_when_the_host_changes():
    assert "cookie" not in headers_after_redirect({"Cookie": "session=1"})
