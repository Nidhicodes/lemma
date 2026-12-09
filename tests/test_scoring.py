from lemma.protocol import Commit, Reveal, Task, Verdict, make_commitment
from lemma.scoring import score_task, to_weights

TASK = Task("t1", prelude="", statement="True")


def submit(hk, sol, t_commit, t_reveal=10.0, salt="s"):
    c = Commit(hk, "t1", make_commitment(hk, "t1", sol, salt), t_commit)
    r = Reveal(hk, "t1", sol, salt, t_reveal)
    return c, r


def run(entries, verdicts, deadline=100.0, seed="seed"):
    commits = [c for c, _ in entries]
    reveals = [r for _, r in entries]
    return score_task(TASK, commits, reveals, verdicts, deadline, seed)


def ok(hk, secs=1.0):
    return Verdict(hk, True, "ok", secs)


def test_only_first_valid_commit_is_paid():
    e = [submit("a", "proof A", 2.0), submit("b", "proof B", 1.0)]
    s = run(e, {"a": ok("a"), "b": ok("b")})
    assert s["b"] == TASK.difficulty and s["a"] == 0.0


def test_invalid_earlier_commit_does_not_block_later_valid_one():
    e = [submit("a", "proof A", 1.0), submit("cheat", "sorry", 0.5)]
    s = run(e, {"a": ok("a"), "cheat": Verdict("cheat", False, "policy")})
    assert s["cheat"] == 0.0 and s["a"] > 0


def test_sybil_hotkeys_cannot_earn_more_than_one_winner():
    # One operator, five hotkeys, five near-copies of the same proof, all valid.
    e = [submit(f"sybil{i}", f"proof X -- variant {i}", 5.0 + i) for i in range(5)]
    e.append(submit("honest", "proof Y", 1.0))
    verdicts = {hk: ok(hk) for hk in [f"sybil{i}" for i in range(5)] + ["honest"]}
    s = run(e, verdicts)
    assert s["honest"] == TASK.difficulty
    assert sum(v for k, v in s.items() if k.startswith("sybil")) == 0.0


def test_same_block_tie_is_decided_by_unknown_seed():
    e = [submit("a", "proof A", 1.0), submit("b", "proof B", 1.0)]
    winners = {max(run(e, {"a": ok("a"), "b": ok("b")}, seed=f"block-hash-{i}").items(),
                   key=lambda kv: kv[1])[0] for i in range(20)}
    assert winners == {"a", "b"}   # neither hotkey wins every tie


def test_reveal_not_matching_commit_scores_zero():
    c, _ = submit("a", "proof A", 1.0)
    forged = Reveal("a", "t1", "different proof", "s", 10.0)
    s = score_task(TASK, [c], [forged], {"a": ok("a")}, 100.0)
    assert s["a"] == 0.0


def test_late_reveal_scores_zero():
    e = [submit("a", "proof A", 1.0, t_reveal=200.0)]
    assert run(e, {"a": ok("a")}, deadline=100.0)["a"] == 0.0


def test_weights_normalise():
    w = to_weights({"a": 3.0, "b": 1.0, "c": 0.0})
    assert abs(sum(w.values()) - 1.0) < 1e-9 and w["c"] == 0.0
    assert to_weights({"a": 0.0}) == {"a": 0.0}
