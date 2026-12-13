# Lemma

A Bittensor subnet whose commodity is code with a machine-checked proof of correctness, in
Rust (checked by Verus) or Lean 4. See [docs/DESIGN.md](docs/DESIGN.md) for the design and roadmap, and [docs/MINING.md](docs/MINING.md) to run a miner. Testnet: **NetUID 695**.

## Try it

```
uv venv .venv && uv pip install -e ".[chain,dev]"
export PATH="$HOME/.elan/bin:$PATH"     # Lean 4 via elan
# Verus: unzip a release into ~/.local/verus (or set LEMMA_VERUS) and install the
# Rust toolchain it names with rustup.

python scripts/build_site.py  # builds the multi-page product site in site/ from live chain data
python -m lemma.showcase    # customer journey: spec, bug tests miss, miners, certificate
python -m lemma.demo        # one round: honest miner paid, six cheats score zero
python -m lemma.bugdemo     # a sort that passes unit tests, refuted by its spec
lemma tasks                 # demo tasks by tier and language
lemma verify --task rs_clamp --solution body.rs        # certificate
lemma recheck --task rs_clamp --solution body.rs --cert body.cert.json
lemma spec my_spec.json     # validates a customer spec; flags Rust specs trivial bodies satisfy
python -m lemma.bench       # LLM prover over the pool (needs LEMMA_LLM_* settings)
.venv/bin/pytest -q
```

## On chain

Each window (100 blocks by default) every validator derives the same task from the hash of
the window's first block, by instantiating one of the templates. A miner solves it, publishes
`lemma1|<task_id>|sha256(hotkey, task, solution, salt)` as its hotkey commitment, and serves
the solution and salt over HTTP only after the window closes. The validator fetches each
reveal, checks the hash, runs the verifier, pays the first valid commit (ties ordered by the
hash of the window's last block), and sets weights from a running average.

```
python -m lemma.neurons.validator --netuid 695 --network test --wallet lemma --hotkey owner
python -m lemma.neurons.miner --netuid 695 --network test --wallet lemma-ops --hotkey m1 --port 8901
```

Both sign with hotkeys only. Miners default to the LLM prover (`--solver reference` replays
known proofs, for demos). `--include-fixed` adds the public demo tasks to the schedule.
Reveal servers bind to 127.0.0.1 unless `--bind` says otherwise. On testnet a loopback
`ServeAxon` is accepted but stored as empty, so for a single-machine run pass each miner's
endpoint to the validator with `--reveal HOTKEY=127.0.0.1:PORT`. `python scripts/chain_smoke.py`
checks the live commitment write and read.

Verifiers run sandboxed (`LEMMA_SANDBOX`: `bwrap` on Linux, `macos`, `rlimit`, or `none`):
no network, no secrets in the environment, CPU and file-size limits.

## Layout

- `lemma/verifier/`: Lean check with axiom audit, Verus check, static policies, sandbox.
- `lemma/scoring.py`: first valid commit wins, unpredictable tie-break.
- `lemma/tasks.py`: templates, composite property sets, block-hash seeding.
- `lemma/limits.py`: per-hotkey check-time budget and cooldown after a timeout.
- `lemma/neurons/`, `lemma/chain.py`: validator, miner, bittensor v11 adapter.
- `lemma/miners/`: LLM prover and adversarial reference miners.
- `lemma/certificate.py`, `lemma/cli.py`: certificates and customer re-checking.
- `lemma/speccheck.py`: weak-spec detector (trivial bodies that satisfy a Rust spec).
- `tasks/`: public demo and benchmark tasks (Lean and Rust). `templates/`: live task templates.
- `reference/`: reference proofs used by tests and demos; not part of the miner package.
