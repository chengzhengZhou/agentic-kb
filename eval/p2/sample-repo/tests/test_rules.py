from app import rules

import pytest


def test_apply_within_limit():
    rules.check_apply_within_limit(7)


def test_apply_beyond_limit():
    with pytest.raises(rules.SampleRejected):
        rules.check_apply_within_limit(8)
