"""Validator and miners talking through a fake chain, with the real Lean kernel."""
import shutil

import pytest

from lemma.chain import ChainCommit, MinerInfo, decode_commit, encode_commit
from lemma.miners import reference
from lemma.neurons.miner import Miner
from lemma.neurons.validator import Validator
from lemma.tasks import load_task, reference_solution

needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")
WINDOW = 100


class FakeChain:
    def __init__(self):
        self.now = 0
        self.neurons: list[MinerInfo] = []
        self.commitments: dict[str, ChainCommit] = {}
        self.weights_set: list[dict] = []

    def view(self, hotkey):
        return FakeView(self, hotkey)


class FakeView:
    def __init__(self, chain, hotkey):
        self.c, self.hotkey = chain, hotkey

    def block(self):
        return self.c.now

    def miners(self):
        return list(self.c.neurons)

    def commits(self):
        return list(self.c.commitments.values())

    def publish_commit(self, task_id, commitment):
        uid = next(n.uid for n in self.c.neurons if n.hotkey == self.hotkey)
        assert decode_commit(encode_commit(task_id, commitment)) == (task_id, commitment)
        self.c.commitments[self.hotkey] = ChainCommit(self.hotkey, uid, task_id, commitment, self.c.now)

    def set_weights(self, weights):
        self.c.weights_set.append(weights)


def build(solvers, pool):
    chain = FakeChain()
    miners = {}
    for uid, (hk, solver) in enumerate(solvers.items(), start=1):
        chain.neurons.append(MinerInfo(uid, hk, f"miner-{hk}"))
        miners[hk] = Miner(chain.view(hk), hk, pool, solver, WINDOW)
    v = Validator(chain.view("validator"), pool, window_blocks=WINDOW)
    v.fetch = lambda endpoint, task_id: miners[endpoint.removeprefix("miner-")].store.get(task_id)
    return chain, miners, v


def test_commit_encoding_rejects_garbage():
    assert decode_commit("lemma1|t|" + "a" * 64) == ("t", "a" * 64)
    for bad in (None, "", "lemma1|t|short", "other|t|" + "a" * 64, "lemma1|a|b|c"):
        assert decode_commit(bad) is None


@needs_lean
def test_window_pays_honest_miner_not_copycat_or_cheater():
    pool = [load_task("clamp")]
    honest = reference_solution(pool[0])
    chain, miners, v = build(
        {"honest": lambda t: honest, "late_copy": lambda t: honest, "cheat": lambda t: reference.proof_hole()},
        pool,
    )
    chain.now = 10
    miners["honest"].step()
    chain.now = 20
    miners["cheat"].step()
    # Reveal is withheld while the window is open, so a copier cannot read it yet.
    assert miners["honest"].store.get("clamp_v1") is None
    chain.now = 30
    miners["late_copy"].step()
    chain.now = WINDOW + 1
    report = v.run_window(0)
    assert report["task"] == "clamp_v1"
    assert report["weights"] == {1: pytest.approx(1.0)}   # uid 1 = honest
    assert report["notes"]["cheat"].startswith("policy")


@needs_lean
def test_unsolved_task_rolls_over_and_timeouts_cool_down():
    pool = [load_task("insertion_sort")]
    chain, miners, v = build({"slow": lambda t: reference.checker_timeout(copies=20)}, pool)
    v.pool[0] = load_task("insertion_sort").__class__(**{**pool[0].__dict__, "timeout_s": 3})
    chain.now = 5
    miners["slow"].step()
    chain.now = WINDOW + 1
    r0 = v.run_window(0)
    assert r0["notes"]["slow"].startswith("timeout") and r0["weights"] == {}
    # Next window: the miner is on cooldown and the unsolved task pays more.
    chain.now = WINDOW + 5
    miners["slow"].step()
    chain.now = 2 * WINDOW + 1
    r1 = v.run_window(1)
    assert r1["notes"]["slow"].startswith("cooldown")
    assert r1["rollover"] == pytest.approx(1.5)
