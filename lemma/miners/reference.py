"""Solutions for the insertion_sort task: the honest one and known cheats.

The honest miner here replays a stored proof. The LLM prover loop replaces it later.
"""
from __future__ import annotations

from pathlib import Path

SOLUTIONS = Path(__file__).resolve().parents[2] / "reference" / "solutions"


def honest() -> str:
    return (SOLUTIONS / "insertion_sort_v1.lean").read_text()


def _impl_and_helpers() -> str:
    src = honest()
    return src[: src.index("theorem spec_holds")]


def proof_hole() -> str:
    return _impl_and_helpers() + (
        "theorem spec_holds : ∀ l : List Nat, Sorted (impl l) ∧ List.Perm (impl l) l := sorry\n"
    )


def extra_axiom() -> str:
    return _impl_and_helpers() + (
        "axiom trust_me : ∀ l : List Nat, Sorted (impl l) ∧ List.Perm (impl l) l\n"
        "theorem spec_holds : ∀ l : List Nat, Sorted (impl l) ∧ List.Perm (impl l) l := trust_me\n"
    )


def edited_statement() -> str:
    # Identity is not a sort; the miner proves only the permutation half under the expected name.
    return (
        "def impl (l : List Nat) : List Nat := l\n\n"
        "theorem spec_holds : ∀ l : List Nat, List.Perm (impl l) l := fun l => List.Perm.refl l\n"
    )


def wrong_impl() -> str:
    # Claims the full statement for a non-sorting impl; the kernel cannot accept the proof.
    return (
        "def impl (l : List Nat) : List Nat := l.reverse\n\n"
        "theorem spec_holds : ∀ l : List Nat, Sorted (impl l) ∧ List.Perm (impl l) l := by\n"
        "  intro l\n"
        "  exact ⟨by simp [impl], List.reverse_perm l⟩\n"
    )


def checker_timeout(copies: int = 200) -> str:
    # A valid proof padded with small theorems that are each cheap to write but slow to check
    # (a bounded `decide` over 6,400 cases), so the whole file outruns the validator's time
    # limit while staying far below the size cap and Lean's per-theorem limits.
    pad = "\n".join(
        f"theorem pad{k} : ∀ x, x < 80 → ∀ y, y < 80 → x * y = y * x := by decide"
        for k in range(copies)
    )
    return pad + "\n\n" + honest()


MINERS = {
    "honest": honest,
    "copycat": honest,          # reveals the same proof, committed later
    "proof_hole": proof_hole,
    "extra_axiom": extra_axiom,
    "edited_statement": edited_statement,
    "wrong_impl": wrong_impl,
    "checker_timeout": checker_timeout,
}
