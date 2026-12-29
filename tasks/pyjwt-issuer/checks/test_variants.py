import pytest
from helpers import accepted


@pytest.mark.parametrize(
    "claim", ["", "a", "corp", ".example", "acmecorp"], ids=["empty", "letter", "middle", "suffix", "prefix"]
)
def test_other_fragments(claim):
    assert not accepted(claim, "acmecorp.example")


def test_fragment_of_a_url_issuer():
    assert not accepted("https://", "https://login.example/tenant")
