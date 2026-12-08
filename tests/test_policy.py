import pytest

from lemma.verifier.policy import check_solution, strip_comments_and_strings

HONEST = """
def impl (l : List Nat) : List Nat := l
theorem spec_holds : True := trivial
"""


def test_honest_shape_passes():
    assert check_solution(HONEST, "spec_holds").ok


@pytest.mark.parametrize("cheat", [
    "theorem spec_holds : False := sorry",
    "axiom cheat : False\ntheorem spec_holds : False := cheat",
    "theorem spec_holds : 2 + 2 = 4 := by native_decide",
    "notation a \" ≤ \" b => True",
    "instance : LE Nat := ⟨fun _ _ => True⟩",
    "open Nat in theorem spec_holds : True := trivial",
    "set_option maxHeartbeats 0",
    "#eval IO.println \"hi\"",
    "import Mathlib",
    "@[simp] theorem spec_holds : True := trivial",
    "macro \"cheat\" : tactic => `(tactic| sorry)",
])
def test_cheats_rejected(cheat):
    src = "def impl (l : List Nat) : List Nat := l\n" + cheat + "\ntheorem spec_holds : True := trivial"
    assert not check_solution(src, "spec_holds").ok


def test_banned_words_in_comments_and_strings_are_ignored():
    src = HONEST + '\n-- no sorry here\n/- axiom /- nested -/ -/\ndef msg : String := "sorry"\n'
    assert check_solution(src, "spec_holds").ok


def test_missing_theorem_or_impl():
    assert not check_solution("def impl := 1", "spec_holds").ok
    assert not check_solution("theorem spec_holds : True := trivial", "spec_holds").ok


def test_unterminated_comment():
    assert not check_solution(HONEST + "/- open", "spec_holds").ok


def test_strip_keeps_code():
    assert "def x" in strip_comments_and_strings("-- c\ndef x := 1")
