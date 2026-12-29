from helpers import finishes


def test_backslashes_in_an_unclosed_quote():
    assert finishes('application/x-www-form-urlencoded; !="' + "\\" * 60)
