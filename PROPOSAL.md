# Lemma: a Bittensor subnet for provably correct code

**Track:** 1 (Build a Subnet) · **Testnet:** NetUID 695

**One line:** a customer posts a specification for a function, miners compete to return code
that a formal verifier proves meets it for every input, and only the first proof the verifier
accepts is paid.

## Problem

AI coding agents now write a large share of new code. Tests and review check only the cases
someone thought of, so bugs still ship. A machine-checked proof covers every input, but
producing one is slow, specialist work. Investors are backing this shift: in 2026 Axiom raised
a $200M Series A, Harmonic has raised $295M, and &Truth ($70M) and Pramaana Labs ($27M) raised
seed rounds.

## Commodity

A verified implementation of a customer's specification, in one of two languages:

- **Rust, checked by Verus.** The customer supplies a Rust function signature with
  `requires`/`ensures` clauses; miners supply the body, with loop invariants. The result is
  ordinary Rust the customer can ship. Overflow is checked as part of verification.
- **Lean 4.** For teams that already specify in Lean, and for verified reference
  implementations that other code is ported from or tested against.

Correctness is decided by the verifier, not by a model or a human judge.

Example tasks: an overflow-safe balance transfer, saturating integer arithmetic at 8 to 64
bits, search in a sorted vector, the maximum of a slice, an order state machine with terminal
states, bounds-checked reads. The hard tier needs ghost reasoning and loop invariants over
sequences: in-place reversal, deduplicating a sorted vector, merging two sorted vectors, and
overflow-safe prefix sums.

## Incentive mechanism

1. **Unpredictable tasks.** Each window, every validator derives the task from the hash of
   the block that opens the window, which nobody knows in advance. Tasks are instantiated
   from templates: simple templates vary constants, integer widths, relations and names;
   composite templates also pick a random subset of properties from a library, so the
   statement is a new combination each window. Customer specifications take priority over
   generated tasks: `lemma submit` validates a spec (rejecting weak Rust specs) and stores it
   content-addressed by its sha256; the subnet owner publishes the active queue as its
   on-chain commitment (`lemmaq1|<digest>,...`, up to 7). Validators and miners read the queue
   as of each window's first block, fetch each spec from the store and re-check its hash, so
   everyone works on the same task and a store cannot swap a spec. The winning solution and
   its certificate are written to a delivery directory keyed by the spec. Reference proofs exist only for testing and live outside the miner
   package; the public demo tasks are excluded from the live schedule.
2. **Commit, then reveal, on chain.** A miner publishes `sha256(hotkey, task, solution, salt)`
   as its on-chain commitment. The chain records the block, so every validator sees the same
   order. The miner reveals the solution only after the window closes, so nobody can copy it
   in time.
3. **Verification.** The validator owns the specification. For Lean, the miner submits an
   implementation and proof; the validator restates the specification itself and requires the
   miner's theorem to prove it. Static checks reject proof holes, new axioms, `native_decide`,
   notation and instance overrides, imports, options and check-time code execution, and an
   axiom audit accepts only Lean's three standard axioms. For Rust, the miner submits only the
   function body, spliced under the validator's signature and spec; static checks reject
   `assume`, `admit`, attributes such as `external_body`, `unsafe`, imports, macros, and bodies
   that close the function early to inject their own items.
4. **Winner takes the task.** Only the first valid proof is paid. Paying later proofs, even at
   a discount, would let one operator farm reward with several hotkeys submitting near-copies.
   Commits in the same block are ordered by a hash keyed on the hash of the window's last
   block, unknown when committing, so ties cannot be won by grinding salts or addresses.
   Harder tiers pay more (easy 0.25, medium 0.5, hard 1.0), a template family nobody solves
   pays 50% more each window up to 3×, and weights follow a running average of window results.
5. **Bounding validator cost.** Registration burns TAO per hotkey. Each hotkey gets a fixed
   check-time budget per window, and a submission that runs past the time limit puts its
   hotkey on cooldown for three windows. Solutions are size-capped.
6. **Validator agreement.** Validators pin verifier versions and limits, read the same blocks
   and score only on machine-independent inputs, so honest validators produce identical
   weights. A test runs two independent validators over the same windows and requires their
   weights to match exactly.
7. **Isolation.** Verifiers run with no network, a scrubbed environment (no API keys or
   wallet paths) and CPU and file-size limits; under bubblewrap on Linux validators.

8. **Weak specifications are rejected before miners see them.** A proof is only as good as
   its specification. On intake, the validator tries trivial function bodies against a
   customer's Rust spec: constants, returning an argument unchanged, `None`, an empty or
   copied vector, doing nothing. If Verus accepts any of them, the spec is returned with the
   bodies that passed. A search spec that omits "None means the key is absent" is flagged
   because `None` verifies; a reverse spec that only fixes the length is flagged because an
   empty body verifies. This catches missing clauses, not missing efficiency: a linear scan
   is a correct answer to a search spec, and no functional spec can require logarithmic time.

### Known limit

A public generator lets a miner write a solver specialised to it. That is real proof
engineering, but it is not new value. Two sources keep the work honest: customer
specifications, and validator-held template sets loaded from a private directory that are
not published until retired. The public templates in the repository are examples.

## Why Bittensor

A proof is expensive to find and cheap to check. That suits an open competition: anyone with
a better prover model or search strategy can mine, and is paid only when the verifier accepts
the result. The published cost for a frontier model on the VeriContest benchmark (Rust and
Verus) is about $1.20 and 3.4 minutes per proof (arXiv 2610.03994). Miners compete to undercut
that price and to solve tasks frontier models fail.

## Relation to existing subnets

- **SN66 (conjectures)** pays one-off bounties for Lean proofs of open mathematics problems.
  Lemma verifies customers' software, mostly in Rust, and is built for continuous volume.
- **SN5 (Hone), SN62 (Ridges), SN76 (Ormas)** reward code that passes tests. Lemma's output
  carries a proof of correctness.

## Customers and revenue

- **First customers:** teams shipping Rust where a bug is expensive (protocol, wallet and
  smart-contract infrastructure, storage and systems code), and teams already writing Lean
  specifications.
- **Revenue:** pay per verified function through an API and CLI; verified proofs and failed
  attempts sold as training data for prover models; revenue funds buybacks of the subnet token.
- **Trust without trusting us:** each verified result comes with a certificate (task digest,
  solution hash, axioms, verifier version). A customer re-checks it with their own verifier in
  one command.

## Case study: code people already ship

`num-integer` (rust-num; about 940 million downloads on crates.io) computes the average of two
integers without overflow as `(a & b) + ((a ^ b) >> 1)`. Lemma's Verus check proves that exact
expression equals ⌊(a + b) / 2⌋ for every pair of u64 inputs and every pair of i64 inputs. It
rejects the obvious `(a + b) / 2`: for u64 it can overflow, the bug behind many broken binary
searches; for i64 it can overflow and also rounds the wrong way for odd negative sums, because
Rust's `/` rounds toward zero. Both specs pass the weak-spec check, and each result ships with a
certificate. Scope: the u64 and i64 instantiations of the crate's generic code; other widths
and the ceiling variant are not yet included. (`python -m lemma.casestudy`)

## Go-to-market

1. **Wedge: widely used open-source crates.** Verify small, critical functions in popular Rust
   libraries (arithmetic, bounds, parsing), starting with num-integer, and offer each maintainer
   the spec, the proof and a certificate as a free pull request. Every accepted one is a public
   reference and puts Lemma in front of the projects that depend on that crate.
2. **First paying customers: teams where a bug costs money.** Wallet, bridge, exchange and
   smart-contract infrastructure teams shipping Rust, and security-audit firms that can resell
   verified functions as a premium line item in an audit.
3. **Pricing.** Per verified function, scaled by tier (easy, medium, hard), billed only when a
   proof is delivered. A subscription covers re-verification whenever the code changes.
4. **Distribution.** `lemma submit` as a CLI and a CI step that fails a build when a verified
   function's certificate no longer matches its code.
5. **Data line.** Accepted proofs and failed attempts, labelled by the verifier, are sold as
   training data to teams building prover models.

## Scaling the network

- **Checking cost does not grow with miners.** The validator checks commits in payout order,
  several in parallel, and stops at the first batch that contains a valid proof. A window with
  ten commits and an early valid proof costs two checks (tested).
- **Customer specs are paid once.** A delivered spec is never paid again, and the owner
  validator removes it from the on-chain queue automatically.
- **Abuse is bounded per hotkey.** Check-time budgets, cooldowns after a timeout, and the
  registration burn stop a miner from making validators do unpaid work.

## Why a proof beats a test suite

The demo includes an insertion sort that silently drops duplicate values. It passes five
typical unit tests; Lean proves the specification false for it (`[1, 1]` sorts to `[1]`). In
Rust, the natural saturating add `a + b` passes ordinary tests and is rejected by Verus for
possible overflow.

## Evidence so far

- On-chain writes run live on NetUID 695: weights set through timelocked commit-reveal, a
  `lemma1|…` miner commitment published and read back, and a customer spec queued by the owner
  hotkey and picked up by the validator's task selection.
- A free model (gpt-oss-120b) solved 3 of 5 Lean benchmark tasks, and every easy and medium
  Rust task, mostly first try at under 1,000 tokens each. Easy and medium work is cheap to
  mine; the hard tier is what separates strong provers, and is where the subnet earns its fee.
- Six cheating miners score zero, the hotkey-farming attack earns nothing, and two independent
  validators produce identical weights in tests.

## Hackathon deliverables and success criteria

| Deliverable | Success criterion |
|---|---|
| Validator (unpredictable tasks, on-chain commit-reveal, Lean and Verus checks, scoring, weights) | Runs on 695 and sets weights every window |
| Honest miner (LLM prover with verifier feedback) | Solve rate per tier and language, with tokens and cost per proof |
| Cheating miners: proof hole, extra axiom, edited statement, wrong implementation, checker timeout, copied proof, hotkey farming, Rust `assume` and injected items | All score zero |
| Customer CLI | Verify a solution, receive a certificate, re-check it locally |
| Benchmark report | Solve rate, time and cost per proof against the frontier baseline |

## Prior work disclosure

Lemma is a new project started for this hackathon. Where open-source components are reused
they will be credited.
