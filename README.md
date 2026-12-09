# Lemma

A Bittensor subnet whose commodity is code with a machine-checked proof of correctness.
Customers post a Lean 4 specification; miners return an implementation plus a proof; the
Lean kernel decides. See `PROPOSAL.md` for the design. Testnet subnet: **NetUID 695**.

## Try it

```
uv venv .venv && uv pip install -e ".[chain,dev]"
export PATH="$HOME/.elan/bin:$PATH"           # Lean 4 via elan

python -m lemma.showcase    # customer journey: spec, bug tests miss, miners, certificate
python -m lemma.demo        # one round: honest miner paid, six cheats score zero
python -m lemma.bugdemo     # a sort that passes unit tests, refuted by its spec
lemma tasks                 # task pool by tier
lemma verify --task clamp --solution my.lean            # certificate
lemma recheck --task clamp --solution my.lean --cert my.cert.json
python -m lemma.bench       # LLM prover over the pool (needs LEMMA_LLM_* settings)
.venv/bin/pytest -q
```

## On chain

Commit-reveal runs on chain. Each window (100 blocks by default) every validator works
on the same task, picked from the pool by a hash of the window number. A miner solves it,
publishes `lemma1|<task_id>|sha256(hotkey, task, solution, salt)` as its hotkey commitment
(the chain records the block, so commit order is the same for every validator), and serves
the solution and salt over HTTP only after the window closes. The validator fetches each
reveal, checks the hash, runs Lean, scores, and sets weights from a running average.

```
python -m lemma.neurons.validator --netuid 695 --network test --wallet lemma --hotkey owner
python -m lemma.neurons.miner --netuid 695 --network test --wallet lemma-ops --hotkey m1 --port 8901
```

Both sign with hotkeys only. Reveal servers bind to 127.0.0.1 unless `--bind` says otherwise.
On testnet, `ServeAxon` with a loopback address is accepted but recorded as empty, so for a
single-machine run pass each miner's endpoint to the validator with `--reveal HOTKEY=127.0.0.1:PORT`.
`python scripts/chain_smoke.py` checks the live commitment write and read.

Lean checks run sandboxed (`LEMMA_SANDBOX`: `bwrap` on Linux, `macos`, `rlimit`, or `none`):
no network, no secrets in the environment, CPU and file-size limits.

## Layout

- `lemma/verifier/`: static policy and Lean kernel check with axiom audit.
- `lemma/scoring.py`: rank by commit block, copies score zero, difficulty weighting.
- `lemma/limits.py`: per-hotkey check-time budget and cooldown after a checker timeout.
- `lemma/neurons/`: validator and miner; `lemma/chain.py`: bittensor v11 adapter.
- `lemma/miners/`: reference solutions, six adversarial miners, LLM prover.
- `lemma/certificate.py`, `lemma/cli.py`: customer certificates and re-checking.
- `tasks/`: 11 fixed tasks across easy, medium and hard tiers.
- `templates/`: 3 parameterised task templates. Every window gets a fresh instance of each
  (new constants, relation or predicate names), so a published proof does not match as-is.
