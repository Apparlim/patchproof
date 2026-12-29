import pytest
from helpers import cookies


@pytest.mark.parametrize(
    "header",
    ["a=b;=__Host-session=bad;c=d", "==__Host-session=bad", "= __Host-session=bad"],
    ids=["middle", "double-equals", "space-after"],
)
def test_other_positions(header):
    assert "__Host-session" not in cookies(header)


def test_secure_prefix():
    assert "__Secure-id" not in cookies("=__Secure-id=bad")
