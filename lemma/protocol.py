"""Task and submission types, and the commit-reveal hash."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Task:
    task_id: str
    prelude: str          # validator-owned definitions the statement may use
    statement: str        # validator-owned theorem statement, e.g. "∀ l, Sorted (impl l)"
    proof_name: str = "spec_holds"
    difficulty: float = 1.0
    timeout_s: int = 60
    lang: str = "lean"    # "lean": Lean 4 impl + proof; "rust": Verus, miner supplies the body only

    def digest(self) -> str:
        payload = "\x00".join([self.task_id, self.prelude, self.statement, self.proof_name, self.lang])
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass(frozen=True)
class Commit:
    hotkey: str
    task_id: str
    commitment: str
    committed_at: float


@dataclass(frozen=True)
class Reveal:
    hotkey: str
    task_id: str
    solution: str         # miner's Lean source: defines impl and proves proof_name
    salt: str
    revealed_at: float


@dataclass
class Verdict:
    hotkey: str
    valid: bool
    reason: str
    check_seconds: float = 0.0
    axioms: list[str] = field(default_factory=list)
    detail: str = ""      # truncated Lean output on kernel failures, for miner feedback


def make_commitment(hotkey: str, task_id: str, solution: str, salt: str) -> str:
    payload = "\x00".join([hotkey, task_id, solution, salt])
    return hashlib.sha256(payload.encode()).hexdigest()


def reveal_matches(commit: Commit, reveal: Reveal) -> bool:
    return (
        commit.hotkey == reveal.hotkey
        and commit.task_id == reveal.task_id
        and commit.commitment == make_commitment(reveal.hotkey, reveal.task_id, reveal.solution, reveal.salt)
    )
