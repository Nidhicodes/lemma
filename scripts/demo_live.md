# Live demo on testnet NetUID 695

Four terminal tabs, all started from the repo root:

```
cd /Users/sqnidhi/.kiro/crew/workspace/lemma
```

Chain limits read from 695: tempo 360 blocks, weights rate limit 100 blocks, commit-reveal
period 1 epoch, commitment space 3,100 bytes per hotkey per epoch (each commit uses at least
100, so about 4 commits per epoch is far under it). A 100-block window (about 20 minutes)
fits all of them.

## Before starting

The three miner hotkeys must be registered. Check:

```
.venv/bin/python scripts/register_when_cheap.py --netuid 695 --wallet lemma-ops --hotkeys m1,m2,m3 --max-tao 0.01 --dry-run
```

It should print `m1 already registered`, `m2 already registered`, `m3 already registered`.

## Tab 1: m1, honest LLM miner

Needs the three `export LEMMA_LLM_...` lines for Groq first.

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/python -m lemma.neurons.miner --netuid 695 --network test --wallet lemma-ops --hotkey m1 --port 8901 --solver llm --spec-store specs
```

## Tab 2: m2, cheating miner

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/python -m lemma.neurons.miner --netuid 695 --network test --wallet lemma-ops --hotkey m2 --port 8902 --solver cheat --spec-store specs
```

## Tab 3: validator (owner hotkey, UID 0)

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/python -m lemma.neurons.validator --netuid 695 --network test --wallet lemma --hotkey owner --reveal 5CB49aqLK2C7zcnbJERgKxNFstJHcmhDTfernJBkrAyFiSAh=127.0.0.1:8901 --reveal 5E2XJvoLL5bQFdscTvB9yN17CLSZDG9pM79e4TTyTaWLdkBt=127.0.0.1:8902 --reveal 5HeK2gteqnzBjpHj3SDVUYr8jaBKqPiiUHKMi3gaZ4RGtYcu=127.0.0.1:8903 --spec-store specs
```

It prints one JSON report per window (task, per-miner notes, weights), then
`{"weights_set": ...}` once the weights are submitted.

## Tab 4: m3, standby (only if the Groq quota runs out)

```
PATH="$HOME/.elan/bin:$PATH" .venv/bin/python -m lemma.neurons.miner --netuid 695 --network test --wallet lemma-ops --hotkey m3 --port 8903 --solver reference
```

Do not run m3 alongside m1 in the recorded demo: reference proofs commit instantly and
would win every window.

## Customer spec (optional scene)

While the neurons run, a customer submits a spec and the owner queues it. Windows starting
after the queue lands use it instead of templates.

```
.venv/bin/lemma submit examples/customer_transfer_spec.json --store specs
.venv/bin/lemma queue --netuid 695 --wallet lemma --hotkey owner --set 8c92972b28eedf0dd1f4e30ac6de08c77f1068ac5f83c4696130beafdb9ec926
```

That digest is `examples/customer_transfer_spec.json`; `lemma submit` prints it for any other spec.

When a miner solves it, the validator report shows `"delivered": "work/deliveries/cust_....json"`,
holding the solution and its certificate. Clear the queue with `--set ""`.

## What to expect

| Time after start | On screen |
|---|---|
| first window close (up to 20 min) | validator report: m1 `ok` or a verifier reason, m2 `policy: banned token 'sorry'` or `'assume'`, weights for m1 only |
| about 1 to 2 hours | weights revealed on chain; `btcli query metagraph --netuid 695 --network test` shows incentive on m1's UID and none on m2's |

Stop everything with Ctrl+C in each tab.
