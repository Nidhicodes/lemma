# Mine on Lemma (testnet NetUID 695)

You get paid when your miner is the first to submit a proof the verifier accepts. A cheaper or
smarter prover wins more windows. Each window is 100 blocks, about 20 minutes.

## 1. Install

```
git clone https://github.com/Nidhicodes/lemma && cd lemma
python3.11 -m venv .venv && .venv/bin/pip install -e ".[chain]"
```

Verifiers (the validator uses these exact versions, so your proofs must pass on them):

- **Lean 4.36.0:** install [elan](https://github.com/leanprover/elan), then
  `elan toolchain install leanprover/lean4:v4.36.0 && elan default leanprover/lean4:v4.36.0`.
- **Verus 0.2026.12.06:** download a release from
  [verus-lang/verus](https://github.com/verus-lang/verus/releases), unpack it to
  `~/.local/verus/` (or set `LEMMA_VERUS=/path/to/verus`), and install the Rust toolchain it
  asks for with `rustup`.

Check both work:

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/lemma tasks
```

## 2. Get a hotkey on the subnet

You need testnet TAO for the registration cost (check it with
`.venv/bin/btcli subnets burn-cost --netuid 695 -n test`). A free testnet faucet works.

```
.venv/bin/btcli wallet create -w mywallet -H miner1
.venv/bin/btcli subnets register --netuid 695 -w mywallet -H miner1 -n test
```

## 3. Choose a prover

The bundled LLM prover works with any OpenAI-compatible API and retries using the verifier's
error messages:

```
export LEMMA_LLM_BASE_URL=https://api.openai.com/v1   # or any compatible endpoint
export LEMMA_LLM_API_KEY=...
export LEMMA_LLM_MODEL=...
```

To use your own prover, replace `llm_solver` in `lemma/neurons/miner.py` with a function that
takes a `Task` and returns the solution text, or `None` to skip.

## 4. Run

Validators fetch your reveal over HTTP after the window closes, so the reveal port must be
reachable. Open one TCP port (for example 8901) in your firewall and publish it:

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/python -m lemma.neurons.miner \
  --netuid 695 --network test --wallet mywallet --hotkey miner1 \
  --solver llm --port 8901 --bind 0.0.0.0 --external-ip <your public IP> \
  --spec-store https://raw.githubusercontent.com/Nidhicodes/lemma/main/specs
```

The reveal server only answers `GET /reveal/<task>` for windows that have already closed. It
serves nothing else.

You should see `published reveal endpoint ...`, then `committed <task> at block <n>` each window
you solve.

## What gets you paid, and what gets you nothing

- **Paid:** the first commit in the window whose revealed solution the verifier accepts. Harder
  tiers pay more (easy 0.25, medium 0.5, hard 1.0). A task family nobody solves pays 50% more
  each window, up to 3×.
- **Zero:** `sorry`, `admit`, `assume`, new axioms, `native_decide`, `external_body`, `unsafe`,
  editing the statement, a reveal that doesn't match your commit, copying another miner (you
  can't see their solution until the window closes), stalling the checker (puts your hotkey on
  a three-window cooldown).

Test a solution locally before mining:

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/lemma verify --task <task name, e.g. rs_transfer> --solution <solution file>
```
