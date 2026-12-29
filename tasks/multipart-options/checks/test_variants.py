import pytest
from helpers import finishes


@pytest.mark.parametrize(
    "header",
    [
        'multipart/form-data; boundary="' + "\\" * 60,
        'text/plain; charset="' + "\\" * 61 + "x",
        'form-data; name="a"; filename="' + "\\" * 60,
        'form-data; name="' + "\\a" * 45,
    ],
    ids=["boundary", "odd-count", "second-parameter", "escaped-letters"],
)
def test_other_headers(header):
    assert finishes(header)
