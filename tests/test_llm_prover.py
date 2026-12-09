import shutil

import pytest

from lemma.miners import reference
from lemma.miners.llm_prover import RateLimited, _retry_after, extract_lean, feedback, prove
from lemma.protocol import Verdict
from lemma.tasks import load_task

TASK = load_task("insertion_sort")
needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")


class ScriptedModel:
    """Returns canned replies in order and records what it was sent."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    def complete(self, messages):
        self.seen.append([m["content"] for m in messages])
        return self.replies.pop(0)


def block(code):
    return f"Here you go:\n```lean\n{code}```\n"


def test_retry_after_parsing():
    assert _retry_after("3", "") == 3.5
    assert _retry_after(None, "Please try again in 5.4375s. Need more") == pytest.approx(5.9375)
    assert _retry_after(None, "try again in 1m2.5s") == pytest.approx(63.0)
    assert _retry_after(None, "no hint") == 10.0


def test_extract_lean_takes_last_block():
    assert extract_lean("```lean\na\n```\ntext\n```lean\nb\n```") == "b\n"
    assert extract_lean("no fences") == "no fences\n"


@needs_lean
def test_prover_recovers_from_rejections():
    model = ScriptedModel([block(reference.proof_hole()), block(reference.wrong_impl()), block(reference.honest())])
    result = prove(TASK, model, max_attempts=5)
    assert result.solved
    assert [v.valid for v in result.attempts] == [False, False, True]
    # Each retry is told why the previous attempt failed.
    assert "banned token 'sorry'" in model.seen[1][-1]
    assert "unsolved goals" in model.seen[2][-1]
    # History is not accumulated: every retry carries system, task, last reply and its feedback.
    assert len(model.seen[1]) == len(model.seen[2]) == 4


def test_feedback_keeps_errors_drops_warnings_and_adds_hints():
    detail = (
        "/Check.lean:8:16: warning: Variable name `h` is not explicitly referenced.\n\nHint: ...\n"
        "/Check.lean:17:12: error: Invalid simp theorem: Expected a proposition, but found\n"
        "  Nat → List Nat → List Nat\n"
        "/Check.lean:20:30: error(lean.unknownIdentifier): Unknown identifier `le_or_gt`"
    )
    msg = feedback(Verdict("self", False, "kernel rejected: Invalid simp theorem", detail=detail))
    assert "warning" not in msg and "Invalid simp theorem" in msg and "le_or_gt" in msg
    assert "lm_insert" in msg and "Nat.le_total" in msg


def test_verus_loop_syntax_error_gets_a_hint():
    detail = "error: unexpected token, expected `;`\n  --> /check.rs:17:15\n   |\n17 |     invariant 0 <= i <= len;\n"
    msg = feedback(Verdict("self", False, "verus rejected: unexpected token, expected `;`", detail=detail))
    assert "ONE `invariant` keyword" in msg


def test_first_error_reads_tagged_lean_errors():
    from lemma.verifier.lean_check import _first_error
    line = "/tmp/x/Check.lean:8:34: error(lean.unknownIdentifier): Unknown identifier `le_max_left`"
    assert _first_error(line) == "Unknown identifier `le_max_left`"


class RateLimitedModel:
    def complete(self, messages):
        raise RateLimited(0.0)


def test_rate_limit_exhaustion_stops_cleanly():
    result = prove(TASK, RateLimitedModel(), max_attempts=3)
    assert not result.solved and result.attempts == []


def test_empty_reply_is_reported():
    result = prove(TASK, ScriptedModel([""]), max_attempts=1)
    assert result.attempts[0].reason.startswith("empty reply")


def test_truncated_reply_is_reported_not_checked():
    cut = "```lean\ndef impl (l : List Nat) : List Nat := l\ntheorem spec_"
    model = ScriptedModel([cut])
    result = prove(TASK, model, max_attempts=1)
    assert not result.solved
    assert result.attempts[0].reason.startswith("reply truncated")


@needs_lean
def test_prover_gives_up_after_budget():
    model = ScriptedModel([block(reference.proof_hole())] * 2)
    result = prove(TASK, model, max_attempts=2)
    assert not result.solved and len(result.attempts) == 2
