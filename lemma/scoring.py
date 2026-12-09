"""Turn one task's commits, reveals and verdicts into per-miner scores.

Only the first valid proof for a task is paid. Paying later proofs too (even at a
discount) lets one operator farm extra reward by registering several hotkeys and
submitting near-copies of the same proof. Commits in the same block are ordered by a
hash keyed on a seed nobody knows when committing (the hash of the window's last block),
so a miner cannot grind salts or hotkey addresses to win ties.
"""
from __future__ import annotations

import hashlib

from lemma.protocol import Commit, Reveal, Task, Verdict, reveal_matches


def tiebreak(seed: str, commitment: str) -> str:
    return hashlib.sha256(f"{seed}|{commitment}".encode()).hexdigest()


def score_task(
    task: Task,
    commits: list[Commit],
    reveals: list[Reveal],
    verdicts: dict[str, Verdict],
    reveal_deadline: float,
    seed: str = "",
) -> dict[str, float]:
    """Return a score per hotkey for this task: the task's difficulty for the winner, 0 for the rest."""
    commit_by_key = {c.hotkey: c for c in commits if c.task_id == task.task_id}
    scores = {hk: 0.0 for hk in commit_by_key}

    eligible: list[Commit] = []
    for r in reveals:
        c = commit_by_key.get(r.hotkey)
        if c is None or r.revealed_at > reveal_deadline or not reveal_matches(c, r):
            continue
        v = verdicts.get(r.hotkey)
        if v is not None and v.valid:
            eligible.append(c)

    if eligible:
        winner = min(eligible, key=lambda c: (c.committed_at, tiebreak(seed, c.commitment)))
        scores[winner.hotkey] = task.difficulty
    return scores


def to_weights(scores: dict[str, float]) -> dict[str, float]:
    total = sum(scores.values())
    if total <= 0:
        return {hk: 0.0 for hk in scores}
    return {hk: s / total for hk, s in scores.items()}
