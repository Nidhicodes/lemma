# Lemma: design, Bittensor integration and roadmap

**Track 1 (Build a Subnet) · live on Bittensor testnet, NetUID 695**

Lemma is a subnet where AI and human provers compete to deliver code together with a
machine-checked proof that the code meets its specification for every input. Validators check
each proof with the proof checker itself, and only the first valid proof is paid.

## 1. Proposed solution

### The problem

Software that moves money, flies planes and runs hospitals is tested, not proven. A test checks
the inputs someone thought to try; the bug is usually in an input nobody tried. Integer overflow
is the classic case. The textbook average `(a + b) / 2` overflows on large inputs, and that
exact bug sat in Java's standard binary search for years. A formal proof covers every input,
but writing one is slow, specialist work, so almost no production code gets one.

### What Lemma sells

A **verified implementation**: a function plus a proof, checked by a formal verifier, plus a
certificate the customer can re-check on their own machine.

- **Rust, checked by Verus.** The customer gives a function signature with `requires` and
  `ensures` clauses. Miners write the body and its loop invariants. The output is ordinary Rust,
  and overflow is checked as part of verification.
- **Lean 4.** For teams that already write specifications in Lean, and for reference
  implementations that other code is checked against.

Correctness is decided by the verifier. No model, human judge or reputation is involved.

### How a request flows

1. **Ask.** A customer submits a spec with `lemma submit spec.json`.
2. **Check the ask.** Lemma tries trivial bodies against the spec (constants, returning an
   argument, `None`, an empty vector, doing nothing). If any of them verifies, the spec is too
   weak and is returned with the bodies that passed.
3. **Compete.** The spec enters the on-chain queue. Miners race to produce a verified solution.
4. **Judge.** Validators run the verifier on each submission under strict rules.
5. **Pay the first.** Only the first valid proof earns the reward.
6. **Deliver.** The customer receives the code and a certificate (task digest, solution hash,
   axioms used, verifier version), then the spec is removed from the queue.

### Why only the first valid proof is paid

Paying later proofs, even at a discount, lets one operator register many hotkeys and submit
near-copies. Winner-only payment makes copying worthless. Commits in the same block are ordered
by a hash of the window's last block, which nobody knows when they commit, so ties can't be won
by grinding salts or addresses.

## 2. Technical architecture

```
 customer                          Bittensor testnet (NetUID 695)
 --------                          ------------------------------
 lemma submit spec.json            block hash at window start  -> task seed
   |  weak-spec check              owner commitment  lemmaq1|<digest>,...  -> customer queue
   v                               miner commitment  sha256(hotkey,task,solution,salt)
 spec store (content-addressed)    validator weights -> Yuma consensus -> emissions
   |                                     ^                 ^
   |              +----------------------+                 |
   v              |                                        |
 +------------------------+   reveal over HTTP   +------------------------+
 |  MINER                 | -------------------> |  VALIDATOR             |
 |  read task for window  |   after window ends  |  derive same task      |
 |  solve (LLM prover +   |                      |  read commits at end-1 |
 |   verifier feedback)   |                      |  order by tiebreak     |
 |  commit hash on chain  |                      |  verify in payout order|
 |  serve reveal later    |                      |  stop at first valid   |
 +------------------------+                      |  score, EMA, weights   |
                                                 |  certificate + dequeue |
                                                 +-----------+------------+
                                                             |
                                          +------------------+------------------+
                                          |  VERIFIER SANDBOX                   |
                                          |  static policy  ->  Lean 4 / Verus  |
                                          |  no network, scrubbed env,          |
                                          |  CPU and file-size limits           |
                                          +-------------------------------------+
```

### Components

| Component | Module | Role |
|---|---|---|
| Task generator | `lemma/tasks.py` | Instantiates tasks from templates using the window's block hash as the seed. Simple templates vary constants, integer widths, relations and names; composite templates also pick a random subset of properties. |
| Intake | `lemma/intake.py`, `lemma/speccheck.py` | Validates customer specs, rejects weak Rust specs, stores specs by sha256. |
| Chain adapter | `lemma/chain.py` | Block hashes, commitments, the owner's queue, weights, dequeue. |
| Miner | `lemma/neurons/miner.py`, `lemma/miners/llm_prover.py` | Solves the window's task with an LLM prover that retries on verifier feedback, commits the hash, serves the reveal only after the window closes. |
| Validator | `lemma/neurons/validator.py` | Derives the task, reads commits, fetches reveals, verifies in payout order with parallel workers, scores, keeps a running average (EMA, α = 0.3), sets weights, writes certificates. |
| Verifier policy | `lemma/verifier/policy.py` | Static rejection of cheats before the verifier runs. |
| Verifiers | `lemma/verifier/lean_check.py`, `verus_check.py`, `sandbox.py` | Run Lean 4 or Verus in an isolated process with limits. |
| Scoring | `lemma/scoring.py` | Winner-only payout, tier rewards, rollover for unsolved families, deterministic tiebreak. |
| Certificates | `lemma/certificate.py` | Produces the receipt a customer re-checks locally. |
| CLI | `lemma/cli.py` | `lemma tasks`, `verify`, `recheck`, `spec`, `submit`, `queue`. |

### What the validator refuses

- **Lean:** the validator restates the specification itself, and the miner's theorem must prove
  it. Static checks reject proof holes (`sorry`), new axioms, `native_decide`, notation and
  instance overrides, imports, options and check-time code execution. An axiom audit accepts
  only Lean's three standard axioms.
- **Rust:** the miner submits only the function body, which is spliced under the validator's
  own signature and spec. Static checks reject `assume`, `admit`, attributes such as
  `external_body` (only trigger annotations are allowed), `unsafe`, imports, macros, and bodies
  that close the function early to inject their own items.

### Rewards

- Tier rewards: easy 0.25, medium 0.5, hard 1.0.
- A template family nobody solves pays 50% more each window, up to 3×.
- Weights follow a running average of window results.

### Keeping validators honest and cheap

- **Agreement.** Validators pin verifier versions and limits, read the same blocks and score
  only on machine-independent inputs (no timing). A test runs two independent validators over
  the same windows and requires identical weights.
- **Cost.** The validator checks commits in payout order and stops at the first batch with a
  valid proof, so checking cost does not grow with the number of miners. Each hotkey gets a
  fixed check-time budget per window; a submission that runs past the limit puts its hotkey on
  cooldown for three windows; solutions are size-capped.
- **Isolation.** Verifiers run with no network, no API keys or wallet paths in the environment,
  and CPU and file-size limits, using bubblewrap on Linux validators.

## 3. Bittensor integration plan

### What is on chain today

| Mechanism | How Lemma uses it | Status |
|---|---|---|
| Subnet registration | Testnet NetUID 695, owner hotkey as uid 0 | Live |
| Block hash | The hash of the block that opens each 100-block window seeds that window's task, so nobody can prepare in advance | Live |
| Miner commitments | `lemma1|<task>|sha256(hotkey, task, solution, salt)`; the chain records the block, so every validator sees the same order | Live |
| Owner commitment | `lemmaq1|<digest>,...` (up to 7) is the customer queue; the owner validator removes a spec once delivered | Live |
| Commit-reveal | Miners reveal over HTTP only after the window closes; validators read commits at the window's second-to-last block, so a fast miner overwriting its slot can't hide an earlier commit | Live |
| Weights | Set every window within the subnet's 100-block rate limit, through timelocked commit-reveal | Live |
| Registration burn | Raises the price of fake hotkeys | Live (network default) |
| Emissions | Yuma consensus turns validator weights into miner incentive | Live: m1 incentive 1.0 at block 8,650,850 |

### Evidence from the live network

| Round | Task | Result |
|---|---|---|
| 86501 | `saturating_add` (Lean) | m1 (LLM prover) verified and paid |
| 86502 | Customer spec: overflow-safe transfer (Rust) | m2 (cheater) rejected for `assume`; m1 verified; certificate delivered; spec dequeued |
| 86504 | `capped_sum` (Lean) | m2 rejected for `sorry`; m1 verified and paid |
| 86505–86509 | Five more template tasks (one Rust, four Lean) | m1 verified and paid every round; m2 rejected every round |

Each round set weights `{m1: 1.0}`. At the payout after those weights were stored, the chain
gave the honest miner the whole incentive and the cheater nothing (block 8,650,850):

| UID | Neuron | Incentive | Dividends |
|---|---|---|---|
| 0 | validator (owner) | 0.0 | 1.0 |
| 1 | m1, honest LLM prover | 1.0 | 0.0 |
| 2 | m2, cheater | 0.0 | 0.0 |
| 3 | m3, standby | 0.0 | 0.0 |

### Integration steps after the hackathon

1. **A second validator** on testnet, so emissions follow more than one validator's weights.
2. **Reveal endpoints from the metagraph.** The chain adapter already publishes a miner's
   reveal address with `ServeAxon`, and the validator reads endpoints from the metagraph. The
   live demo used local overrides (`--reveal hotkey=127.0.0.1:port`) because every neuron ran
   on one machine. Next, miners run on separate hosts and are found through the metagraph.
3. **Private template sets.** Validators load held-back templates from a private directory and
   publish them only after they are retired, so a public generator can't be over-fitted.
4. **Mainnet registration** once outside miners and a second validator have run on testnet.
5. **Customer API.** An HTTP front end over `lemma submit` that writes to the owner's queue and
   returns the certificate on delivery.

## 4. Initial roadmap

| Phase | Goal | Work |
|---|---|---|
| **Done (hackathon)** | A working subnet | Validator, honest LLM miner and cheating miners; Lean 4 and Verus; unpredictable tasks; on-chain commit-reveal; customer queue and certificates; weak-spec detector; winner-only scoring; two-validator agreement test; 160 automated tests; num-integer case study; live rounds on NetUID 695 |
| **Next: open the network** | Outside participants | Outside miners; serve reveal endpoints through the metagraph; miner and validator guides; a second independent validator; private template sets; Linux bubblewrap sandbox tested end to end |
| **Then: first customers** | Real specs, real payment | Free proofs for small, critical functions in popular Rust crates, offered to maintainers as pull requests; paid pilots with wallet, bridge, exchange and audit teams; a CI step that fails a build when proven code changes without a new proof |
| **Later: compounding** | Revenue beyond per-proof fees | Re-verification subscriptions; accepted and failed proofs, labelled by the verifier, sold as training data for prover models; revenue used to buy back the subnet token |

### Success measures

- Solve rate per tier and language, with time and cost per proof.
- Number of outside miners earning, and number of validators agreeing.
- Customer specs delivered, and specs rejected as too weak before any miner worked on them.

## Evidence so far

- **Real code.** num-integer (about 940 million downloads on crates.io) averages two integers as
  `(a & b) + ((a ^ b) >> 1)`. Lemma's Verus check proves it equals ⌊(a + b) / 2⌋ for every
  pair of u64 and i64 inputs, and rejects `(a + b) / 2`.
- **Free AI covers the easy work.** gpt-oss-120b solved Lean easy 2/2, medium 1/2, hard 0/1,
  and Rust easy 2/2, medium 3/3, hard 0/4. The hard tier is where skilled provers earn.
- **Tests miss what proofs catch.** The demo includes an insertion sort that passes five unit
  tests and silently drops duplicates; Lean proves the specification false for it.
