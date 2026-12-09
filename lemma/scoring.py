"""Turn one task's commits, reveals and verdicts into per-miner scores."""
from __future__ import annotations

from lemma.protocol import Commit, Reveal, Task, Verdict, reveal_matches

RANK_DECAY = 0.5          # 1st valid commit gets 1.0, 2nd 0.5, 3rd 0.25, ...
SIZE_BONUS = 0.1          # up to +10% for the shortest proof
# The bonus uses proof size, not measured check time: every validator computes the same size,
# while wall-clock time differs by machine and would make honest validators disagree.


def _normalise(src: str) -> str:
    return " ".join(src.split())


def score_task(
    task: Task,
    commits: list[Commit],
    reveals: list[Reveal],
    verdicts: dict[str, Verdict],
    reveal_deadline: float,
) -> dict[str, float]:
    """Return a score per hotkey for this task. Hotkeys that earn nothing get 0.0."""
    commit_by_key = {c.hotkey: c for c in commits if c.task_id == task.task_id}
    scores = {hk: 0.0 for hk in commit_by_key}

    eligible: list[tuple[Commit, Reveal]] = []
    for r in reveals:
        c = commit_by_key.get(r.hotkey)
        if c is None or r.revealed_at > reveal_deadline or not reveal_matches(c, r):
            continue
        v = verdicts.get(r.hotkey)
        if v is None or not v.valid:
            continue
        eligible.append((c, r))

    eligible.sort(key=lambda cr: (cr[0].committed_at, cr[0].hotkey))

    # A copied solution earns nothing: only the earliest commit of each solution counts.
    seen: set[str] = set()
    ranked: list[tuple[Commit, Reveal]] = []
    for c, r in eligible:
        key = _normalise(r.solution)
        if key in seen:
            continue
        seen.add(key)
        ranked.append((c, r))

    if not ranked:
        return scores

    shortest = min(len(_normalise(r.solution)) for _, r in ranked) or 1
    for rank, (c, r) in enumerate(ranked):
        size = len(_normalise(r.solution)) or 1
        scores[c.hotkey] = task.difficulty * (RANK_DECAY ** rank) * (1 + SIZE_BONUS * shortest / size)
    return scores


def to_weights(scores: dict[str, float]) -> dict[str, float]:
    total = sum(scores.values())
    if total <= 0:
        return {hk: 0.0 for hk in scores}
    return {hk: s / total for hk, s in scores.items()}
