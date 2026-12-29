from helpers import found, make_site


def test_sibling_directory_with_the_same_prefix(tmp_path):
    assert not found(make_site(tmp_path), "../static_private/keys.txt")
