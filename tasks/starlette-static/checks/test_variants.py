import pytest
from helpers import found, make_site


@pytest.mark.parametrize("path", ["../static.bak", "../staticfiles.db"])
def test_sibling_file_with_the_same_prefix(tmp_path, path):
    assert not found(make_site(tmp_path), path)


def test_climbing_out_from_a_subdirectory(tmp_path):
    assert not found(make_site(tmp_path), "img/../../static_private/keys.txt")


def test_follow_symlink_mode(tmp_path):
    assert not found(make_site(tmp_path), "../static_private/keys.txt", follow_symlink=True)


def test_absolute_path(tmp_path):
    root = make_site(tmp_path)
    assert not found(root, str(root / "static_private" / "keys.txt"))
