from helpers import cookies


def test_ordinary_cookies():
    assert cookies("a=b; c=d") == {"a": "b", "c": "d"}


def test_equals_inside_a_value():
    assert cookies("token=YWJj==") == {"token": "YWJj=="}


def test_host_cookie_sent_properly():
    assert cookies("__Host-session=good") == {"__Host-session": "good"}


def test_empty_value():
    assert cookies("a=; b=c") == {"a": "", "b": "c"}
