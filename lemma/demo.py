"""Run one local round: commit, reveal, verify and score every reference miner.

    python -m lemma.demo
"""
from __future__ import annotations

import secrets

from lemma.miners.reference import MINERS
from lemma.protocol import Commit, Reveal, make_commitment
from lemma.scoring import score_task, to_weights
from lemma.tasks import load_task
from lemma.verifier.lean_check import verify

# Commit order for the demo: the honest miner commits first, the copycat after seeing its reveal.
COMMIT_ORDER = [
    "honest", "proof_hole", "extra_axiom", "edited_statement", "wrong_impl", "checker_timeout", "copycat",
]


def run_round(task_name: str = "insertion_sort", order: list[str] = COMMIT_ORDER):
    task = load_task(task_name)
    commits, reveals, verdicts = [], [], {}
    for t, hotkey in enumerate(order):
        solution = MINERS[hotkey]()
        salt = secrets.token_hex(16)
        commits.append(Commit(hotkey, task.task_id, make_commitment(hotkey, task.task_id, solution, salt), float(t)))
        reveals.append(Reveal(hotkey, task.task_id, solution, salt, 100.0))
        verdicts[hotkey] = verify(task, hotkey, solution)
    scores = score_task(task, commits, reveals, verdicts, reveal_deadline=200.0)
    return verdicts, scores, to_weights(scores)


def main() -> None:
    verdicts, scores, weights = run_round()
    print(f"{'miner':<18}{'valid':<7}{'weight':>8}  reason")
    for hk in COMMIT_ORDER:
        v = verdicts[hk]
        print(f"{hk:<18}{str(v.valid):<7}{weights[hk]:>8.3f}  {v.reason[:70]}")


if __name__ == "__main__":
    main()
