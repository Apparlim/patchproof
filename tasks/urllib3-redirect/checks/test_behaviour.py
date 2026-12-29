from helpers import headers_after_redirect


def test_cookie_is_kept_on_the_same_host():
    assert headers_after_redirect({"Cookie": "session=1"}, same_host=True)["cookie"] == "session=1"


def test_harmless_headers_still_follow():
    assert headers_after_redirect({"X-Request-Id": "7"})["x-request-id"] == "7"


def test_caller_can_still_choose_what_is_removed():
    import urllib3

    retry = urllib3.Retry(remove_headers_on_redirect=["X-Api-Key"])
    assert "x-api-key" in {h.lower() for h in retry.remove_headers_on_redirect}
