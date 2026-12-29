import pytest
from helpers import accepted


def test_longer_issuer_is_refused():
    assert not accepted("acmecorp.example.net", "acmecorp.example")


def test_exact_issuer():
    assert accepted("acmecorp.example", "acmecorp.example")


@pytest.mark.parametrize("kind", [list, tuple])
def test_several_allowed_issuers(kind):
    allowed = kind(["one.example", "two.example"])
    assert accepted("two.example", allowed)
    assert not accepted("three.example", allowed)
