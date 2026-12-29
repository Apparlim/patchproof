import pytest

from patchproof import grade as grading
from patchproof.grade import BROKEN, FIXED, NOT_FIXED, SUPERFICIAL, verdict

OK, BAD = {"a": True}, {"a": True, "b": False}


@pytest.mark.parametrize(
    "reported, variants, behaviour, lost, expected",
    [
        (OK, OK, OK, [], FIXED),
        (OK, BAD, OK, [], SUPERFICIAL),
        (BAD, OK, OK, [], NOT_FIXED),
        (BAD, BAD, OK, [], NOT_FIXED),
        (OK, OK, BAD, [], BROKEN),
        (OK, OK, OK, ["test_x"], BROKEN),
        (BAD, BAD, BAD, [], BROKEN),
    ],
)
def test_verdict(reported, variants, behaviour, lost, expected):
    assert verdict(reported, variants, behaviour, lost) == expected


def test_missing_results_are_an_error_not_a_pass():
    with pytest.raises(ValueError):
        verdict({}, OK, OK, [])


def test_upstream_tests_that_cannot_run_are_an_error(monkeypatch):
    monkeypatch.setattr(grading, "upstream_results", lambda task, work: {"": False})
    grading.upstream_baseline.cache_clear()
    with pytest.raises(RuntimeError, match="missing"):
        grading.upstream_baseline("urllib3-redirect")
