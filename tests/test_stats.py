import pytest

from patchproof.model import Price
from patchproof.stats import share, wilson


def test_wilson_matches_published_values():
    # Newcombe 1998, table I: 81/263 and 0/20
    assert wilson(81, 263) == pytest.approx((0.2553, 0.3662), abs=5e-4)
    assert wilson(0, 20) == pytest.approx((0.0, 0.1611), abs=5e-4)


def test_no_runs():
    assert share(0, 0) == "no runs"


def test_cached_tokens_are_billed_at_their_own_rate():
    usage = {
        "prompt_tokens": 1_000_000,
        "completion_tokens": 100_000,
        "prompt_tokens_details": {"cached_tokens": 900_000},
    }
    assert Price(2.0, 10.0, 0.1).cost(usage) == pytest.approx(0.2 + 0.09 + 1.0)
    assert Price(2.0, 10.0).cost(usage) == pytest.approx(3.0)
