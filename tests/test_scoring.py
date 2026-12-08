from lemma.protocol import Commit, Reveal, Task, Verdict, make_commitment
from lemma.scoring import score_task, to_weights

TASK = Task("t1", prelude="", statement="True")


def submit(hk, sol, t_commit, t_reveal=10.0, salt="s"):
    c = Commit(hk, "t1", make_commitment(hk, "t1", sol, salt), t_commit)
    r = Reveal(hk, "t1", sol, salt, t_reveal)
    return c, r


def run(entries, verdicts, deadline=100.0):
    commits = [c for c, _ in entries]
    reveals = [r for _, r in entries]
    return score_task(TASK, commits, reveals, verdicts, deadline)


def ok(hk, secs=1.0):
    return Verdict(hk, True, "ok", secs)


def test_first_valid_commit_ranks_highest():
    e = [submit("a", "proof A", 2.0), submit("b", "proof B", 1.0)]
    s = run(e, {"a": ok("a"), "b": ok("b")})
    assert s["b"] > s["a"] > 0


def test_invalid_proof_scores_zero():
    e = [submit("a", "proof A", 1.0), submit("cheat", "sorry", 0.5)]
    s = run(e, {"a": ok("a"), "cheat": Verdict("cheat", False, "policy")})
    assert s["cheat"] == 0.0 and s["a"] > 0


def test_copycat_scores_zero():
    e = [submit("orig", "proof X", 1.0), submit("copy", "proof   X", 2.0)]
    s = run(e, {"orig": ok("orig"), "copy": ok("copy")})
    assert s["copy"] == 0.0 and s["orig"] > 0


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
