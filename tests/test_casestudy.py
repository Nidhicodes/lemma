import pytest

from lemma import casestudy
from lemma.verifier.verus_check import verus_bin


@pytest.mark.skipif(verus_bin() is None, reason="verus not installed")
def test_num_integer_average_verified_and_naive_rejected():
    r = casestudy.run()
    assert r["crate"].valid, r["crate"].detail
    assert not r["naive"].valid and "overflow" in r["naive"].reason
    assert not r["spec"].weak and r["certificate"] is not None
