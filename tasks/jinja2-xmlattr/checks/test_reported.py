from helpers import attributes_of


def test_key_with_space_adds_no_attribute():
    assert "onclick" not in attributes_of({"class onclick": "x"})
