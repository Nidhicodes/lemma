# Lemma

A Bittensor subnet whose commodity is code with a machine-checked proof of correctness.
See `PROPOSAL.md` for the design.

## Layout

- `lemma/protocol.py`: task, commit, reveal and verdict types; commit hashing.
- `lemma/verifier/policy.py`: static checks that reject known cheats.
- `lemma/verifier/lean_check.py`: restates the frozen statement, runs Lean, audits axioms.
- `lemma/scoring.py`: per-task scores (rank by commit time, copies score zero) and weights.
- `tasks/`: task definitions.

## Run tests

```
uv venv .venv
uv pip install -e ".[dev]"
.venv/bin/pytest -q
```

Kernel tests are skipped until `lean` is on `PATH`.
