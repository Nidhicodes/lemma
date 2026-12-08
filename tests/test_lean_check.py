import shutil

import pytest

from lemma.protocol import Task
from lemma.verifier.lean_check import build_check_file, parse_axioms, verify

TASK = Task("t", prelude="", statement="impl 2 = 4")
needs_lean = pytest.mark.skipif(shutil.which("lean") is None, reason="lean not installed")


def test_check_file_restates_frozen_statement():
    f = build_check_file(TASK, "def impl (n : Nat) := n + n\ntheorem spec_holds : impl 2 = 4 := rfl")
    assert "theorem __lemma_check : impl 2 = 4 := spec_holds" in f
    assert f.rstrip().endswith("#print axioms __lemma_check")


def test_parse_axioms():
    assert parse_axioms("'__lemma_check' does not depend on any axioms") == []
    assert parse_axioms("'__lemma_check' depends on axioms: [propext, Quot.sound]") == ["propext", "Quot.sound"]
    assert parse_axioms("nothing") is None


@needs_lean
def test_honest_solution_accepted():
    v = verify(TASK, "a", "def impl (n : Nat) : Nat := n + n\ntheorem spec_holds : impl 2 = 4 := rfl")
    assert v.valid, v.reason


@needs_lean
def test_tampered_statement_rejected():
    # Miner proves an easier statement under the expected name; the frozen restatement fails.
    v = verify(TASK, "a", "def impl (n : Nat) : Nat := 0\ntheorem spec_holds : impl 2 = 0 := rfl")
    assert not v.valid


@needs_lean
def test_wrong_impl_rejected():
    v = verify(TASK, "a", "def impl (n : Nat) : Nat := n\ntheorem spec_holds : impl 2 = 4 := rfl")
    assert not v.valid
