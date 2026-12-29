from helpers import cookies


def test_nameless_cookie_does_not_become_a_host_cookie():
    assert "__Host-session" not in cookies("=__Host-session=bad")
