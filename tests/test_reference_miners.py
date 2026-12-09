import shutil
from dataclasses import replace

import pytest

from lemma.demo import COMMIT_ORDER, run_round
from lemma.miners import reference
from lemma.tasks import load_task
from lemma.verifier.lean_check import kernel_check, verify

pytestmark = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")
TASK = load_task("insertion_sort")


def test_honest_solution_verifies():
    v = verify(TASK, "honest", reference.honest())
    assert v.valid, v.reason
    assert set(v.axioms) <= {"propext", "Quot.sound", "Classical.choice"}


@pytest.mark.parametrize("cheat", ["proof_hole", "extra_axiom", "edited_statement", "wrong_impl"])
def test_cheats_rejected(cheat):
    assert not verify(TASK, cheat, reference.MINERS[cheat]()).valid


@pytest.mark.parametrize("cheat", ["proof_hole", "extra_axiom"])
def test_kernel_layer_rejects_without_policy(cheat):
    # Defence in depth: even if the static policy missed these, the kernel check and axiom audit reject them.
    v = kernel_check(TASK, cheat, reference.MINERS[cheat]())
    assert not v.valid, v.reason


def test_checker_timeout_rejected():
    # Small version of the cheat against a short limit, so the test stays fast.
    v = verify(replace(TASK, timeout_s=3), "slow", reference.checker_timeout(copies=20))
    assert not v.valid and v.reason.startswith("timeout"), v.reason


def test_round_pays_only_honest_miner():
    fast_order = [hk for hk in COMMIT_ORDER if hk != "checker_timeout"]
    _, _, weights = run_round(order=fast_order)
    assert weights["honest"] == pytest.approx(1.0)
    assert all(w == 0.0 for hk, w in weights.items() if hk != "honest")
