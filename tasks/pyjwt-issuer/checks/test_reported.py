from helpers import accepted


def test_part_of_the_issuer_is_not_enough():
    assert not accepted("acme", "acmecorp.example")
