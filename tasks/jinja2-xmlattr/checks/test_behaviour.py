from helpers import attributes_of, render


def test_ordinary_attributes_still_render():
    assert attributes_of({"class": "a b", "data-id": "7"}) == {"class": "a b", "data-id": "7"}


def test_none_is_still_skipped():
    assert attributes_of({"id": None, "title": "t"}) == {"title": "t"}


def test_values_are_still_escaped():
    assert render({"title": '"><i>'}) == '<p title="&#34;&gt;&lt;i&gt;">text</p>'


def test_non_ascii_names_still_work():
    assert attributes_of({"data-नाम": "x"}) == {"data-नाम": "x"}
