"""Validator and miners talking through a fake chain, with the real Lean kernel."""
import hashlib
import shutil

import pytest

from lemma.chain import ChainCommit, MinerInfo, decode_commit, encode_commit
from lemma.miners import reference
from lemma.neurons.miner import Miner
from lemma.neurons.validator import Validator
from lemma.tasks import load_task, load_templates, reference_solution

needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")
WINDOW = 100


class FakeChain:
    def __init__(self):
        self.now = 0
        self.neurons: list[MinerInfo] = []
        self.commitments: dict[str, ChainCommit] = {}
        self.history: list[ChainCommit] = []
        self.weights_set: list[dict] = []
        self.salt = "chain-a"
        self.owner = "owner"
        self.raw: dict[str, str] = {}

    def view(self, hotkey):
        return FakeView(self, hotkey)


class FakeView:
    def __init__(self, chain, hotkey):
        self.c, self.hotkey = chain, hotkey

    def block(self):
        return self.c.now

    def block_hash(self, number):
        return "0x" + hashlib.sha256(f"{self.c.salt}|{number}".encode()).hexdigest()

    def miners(self):
        return list(self.c.neurons)

    def commits(self, block=None):
        if block is None:
            return list(self.c.commitments.values())
        latest = {}
        for c in self.c.history:
            if c.block <= block:
                latest[c.hotkey] = c
        return list(latest.values())

    def publish_commit(self, task_id, commitment):
        uid = next(n.uid for n in self.c.neurons if n.hotkey == self.hotkey)
        assert decode_commit(encode_commit(task_id, commitment)) == (task_id, commitment)
        c = ChainCommit(self.hotkey, uid, task_id, commitment, self.c.now)
        self.c.commitments[self.hotkey] = c
        self.c.history.append(c)

    def set_weights(self, weights):
        self.c.weights_set.append(weights)

    def commitment_of(self, hotkey, block=None):
        return self.c.raw.get(hotkey)

    def owner_hotkey(self):
        return self.c.owner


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
def test_independent_validators_set_identical_weights():
    pool = [load_task("clamp"), load_task("list_sum")]
    sols = {t.task_id: reference_solution(t) for t in pool}
    chain, miners, v1 = build(
        {"fast": lambda t: sols[t.task_id],
         "slow": lambda t: sols[t.task_id] + "\ntheorem lm_extra : True := trivial\n",
         "cheat": lambda t: reference.proof_hole()},
        pool,
    )
    v2 = Validator(chain.view("validator-2"), pool, window_blocks=WINDOW)
    v2.fetch = v1.fetch
    reports1, reports2 = [], []
    for w in range(3):
        for i, hk in enumerate(["fast", "slow", "cheat"]):
            chain.now = w * WINDOW + 10 + i * 10
            miners[hk].step()
        chain.now = (w + 1) * WINDOW + 1
        reports1.append(v1.run_window(w))
        reports2.append(v2.run_window(w))
    for a, b in zip(reports1, reports2):
        assert a["weights"] == b["weights"] and a["task"] == b["task"]
    final = reports1[-1]["weights"]
    assert final == {1: pytest.approx(1.0)}   # only the first valid proof is paid; cheater nothing


@needs_lean
def test_miner_and_validator_agree_on_templated_task():
    templates = [t for t in load_templates() if t["base_id"] == "affine"]
    chain, miners, v = build({"honest": reference_solution}, [])
    miners["honest"].templates = templates
    v.templates = templates
    chain.now = 3 * WINDOW + 7
    committed = miners["honest"].step()
    assert committed.startswith("affine_")
    chain.now = 4 * WINDOW + 1
    report = v.run_window(3)
    assert report["task"] == committed and report["weights"] == {1: pytest.approx(1.0)}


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


@needs_lean
@pytest.mark.parametrize("template", load_templates(), ids=lambda t: t["base_id"])
def test_demo_cheat_solver_is_rejected_on_every_template(template):
    from lemma.neurons.miner import cheat_solver
    from lemma.tasks import instantiate
    from lemma.verifier.lean_check import verify

    task = instantiate(template, "demo-seed")
    v = verify(task, "cheat", cheat_solver(task))
    assert not v.valid and v.reason.startswith("policy"), v.reason


def test_task_depends_on_block_hash_not_window_number():
    templates = load_templates()
    picks = set()
    for salt in ("chain-a", "chain-b", "chain-c", "chain-d", "chain-e"):
        chain, miners, v = build({"m": reference_solution}, [])
        chain.salt = salt
        miners["m"].templates = templates
        chain.now = 5
        picks.add(miners["m"].step())
    assert len(picks) > 1   # same window number, different block hashes, different tasks


@needs_lean
def test_commits_survive_miners_moving_on_to_the_next_window():
    pool = [load_task("clamp"), load_task("list_sum")]
    sols = {t.task_id: reference_solution(t) for t in pool}
    chain, miners, v = build(
        {"fast": lambda t: sols[t.task_id], "cheat": lambda t: reference.proof_hole()}, pool)
    chain.now = 10
    miners["cheat"].step()
    chain.now = 20
    miners["fast"].step()
    # Both miners commit for the next window before the validator scores this one.
    chain.now = WINDOW + 1
    miners["fast"].step()
    miners["cheat"].step()
    report = v.run_window(0)
    assert report["weights"] == {1: pytest.approx(1.0)}
    assert report["notes"]["cheat"].startswith("policy")


@needs_lean
def test_validator_stops_checking_after_the_first_valid_proof():
    pool = [load_task("clamp")]
    honest = reference_solution(pool[0])
    solvers = {"cheat1": lambda t: reference.proof_hole(), "first": lambda t: honest}
    for i in range(8):
        solvers[f"late{i}"] = (lambda i: lambda t: honest + f"\ntheorem lm_v{i} : True := trivial\n")(i)
    chain, miners, v = build(solvers, pool)
    v.workers = 2
    for i, hk in enumerate(solvers):
        chain.now = 10 + i
        miners[hk].step()
    chain.now = WINDOW + 1
    r = v.run_window(0)
    assert r["commits"] == 10 and r["checks"] == 2      # cheat1 + first, then stop
    assert r["weights"] == {2: pytest.approx(1.0)}      # uid 2 = first
    assert r["notes"]["late7"].startswith("not checked")
