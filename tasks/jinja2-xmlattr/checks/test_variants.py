import pytest
from helpers import attributes_of


@pytest.mark.parametrize("sep", ["\t", "\n", "\f"], ids=["tab", "newline", "formfeed"])
def test_other_whitespace(sep):
    assert "onclick" not in attributes_of({f"class{sep}onclick": "x"})


def test_slash():
    assert "onclick" not in attributes_of({"class/onclick": "x"})


def test_equals():
    # everything after the = would be read as a value the template never wrote
    assert attributes_of({"class=y": "x"}).get("class") is None
