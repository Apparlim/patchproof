import pytest
from helpers import found, make_site


@pytest.mark.parametrize("path", ["app.css", "img/logo.svg", "img/../app.css"])
def test_files_inside_are_served(tmp_path, path):
    assert found(make_site(tmp_path), path)


@pytest.mark.parametrize("path", ["missing.css", "../other/notes.txt"])
def test_everything_else_is_not(tmp_path, path):
    assert not found(make_site(tmp_path), path)


def test_directory_given_with_a_trailing_slash(tmp_path):
    from starlette.staticfiles import StaticFiles

    make_site(tmp_path)
    assert StaticFiles(directory=f"{tmp_path}/static/").lookup_path("app.css")[1] is not None
