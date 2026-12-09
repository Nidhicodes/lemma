import pytest

from lemma import casestudy
from lemma.verifier.verus_check import verus_bin


@pytest.mark.skipif(verus_bin() is None, reason="verus not installed")
@pytest.mark.parametrize("name", ["rs_num_integer_average_floor", "rs_num_integer_average_floor_i64"])
def test_num_integer_average_verified_and_naive_rejected(name):
    r = casestudy.run(name)
    assert r["crate"].valid, r["crate"].detail
    assert not r["naive"].valid
    assert "overflow" in r["naive"].detail
    assert not r["spec"].weak and r["certificate"] is not None
