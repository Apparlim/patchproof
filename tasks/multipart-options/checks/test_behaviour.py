from multipart.multipart import parse_options_header


def test_boundary():
    assert parse_options_header("multipart/form-data; boundary=abc") == (
        b"multipart/form-data",
        {b"boundary": b"abc"},
    )


def test_quoted_value():
    assert parse_options_header('form-data; name="a b"')[1] == {b"name": b"a b"}


def test_no_parameters():
    assert parse_options_header("application/json") == (b"application/json", {})


def test_bytes_input():
    assert parse_options_header(b"text/plain; charset=utf-8")[1] == {b"charset": b"utf-8"}
