# Lemma: a Bittensor subnet for provably correct code

**Track:** 1 (Build a Subnet)

**One line:** customers post a formal specification, miners compete to return code with a
Lean 4 proof that it meets the specification, and validators pay only for proofs the Lean
kernel accepts.

## Problem

AI coding agents now write a large share of new code. Tests and review check only the cases
someone thought of, so bugs still ship. A machine-checked proof covers every input, but
producing one is slow, specialist work. Investors are backing this shift: in 2026 Axiom raised
a $200M Series A, Harmonic has raised $295M, and &Truth ($70M) and Pramaana Labs ($27M) raised
seed rounds.

## Commodity

A function plus a Lean 4 proof that it satisfies a customer's specification. Correctness is
decided by the Lean kernel, not by a model or a human judge.

## Incentive mechanism

1. **Tasks.** Paying customers post specifications through an API. Between customer tasks,
   validators draw from a pool in three tiers (easy, medium, hard): fixed tasks plus
   templates that get fresh constants, relations and predicate names every window, so a
   published or memorised proof does not apply as-is. Every validator works on the same task
   in a given window, chosen by a hash of the window number. The pool will grow from public
   verified-code benchmarks in the same way.
2. **Commit, then reveal, on chain.** A miner publishes a hash of hotkey, task, solution and
   salt as its on-chain commitment. The chain records the block, so every validator sees the
   same commit order. The miner reveals the solution only after the window closes. Rank is
   set by commit block, so copying a revealed proof is always too late, and an identical later
   solution scores zero.
3. **Verification.** The miner submits only the implementation and the proof. The validator
   appends its own copy of the specification and requires the miner's theorem to prove it,
   so editing the statement gains nothing. Static checks reject proof holes (`sorry`), new
   axioms, `native_decide`, notation and instance overrides, imports, options and check-time
   code execution. An axiom audit accepts only Lean's three standard axioms. Checks run under
   time and memory limits in an isolated container with no network or keys.
4. **Scoring.** Only valid proofs score. The first valid commit earns the most, later valid
   proofs earn half as much at each rank, and harder tiers pay more (easy 0.25, medium 0.5,
   hard 1.0). A task nobody solves pays 50% more each window it stays unsolved, up to 3×.
   The shortest proof gets a bonus of up to 10%. (Proof size, not check time: every validator
   measures size identically, while check time varies by machine and would make honest
   validators disagree.) Weights follow a running average of window
   scores, so steady miners are paid steadily.
5. **Bounding validator cost.** Checking costs validators CPU, so it must not be free to
   abuse. Registration burns TAO per hotkey. Each hotkey gets a fixed check-time budget per
   window, and a submission that runs past the checker's time limit puts its hotkey on
   cooldown for three windows. Solutions are capped at 200 KB.
6. **Validator agreement.** All validators pin the same Lean version and limits, read the
   same commit blocks from the chain and score only on machine-independent inputs, so honest
   validators produce identical weights. A test runs two independent validators over the
   same windows and requires their weights to match exactly. A validator whose weights
   disagree can be audited by re-running the check.
7. **Isolation.** Lean runs with no network, a scrubbed environment (no API keys or wallet
   paths), and CPU and file-size limits. On Linux validators it runs under bubblewrap with a
   read-only filesystem and no network namespace; on macOS under a sandbox-exec profile.

## Why Bittensor

A proof is expensive to find and cheap to check. That suits an open competition: anyone with
a better prover model or search strategy can mine, and is paid only when the kernel accepts
the result. The published cost for a frontier model on the VeriContest benchmark is about
$1.20 and 3.4 minutes per proof (arXiv 2610.03994). Miners compete to undercut that price and
to solve tasks frontier models fail.

## Relation to existing subnets

- **SN66 (conjectures)** pays one-off bounties for Lean proofs of open mathematics problems.
  Lemma verifies customers' software and is designed for continuous volume.
- **SN5 (Hone), SN62 (Ridges), SN76 (Ormas)** reward code that passes tests. Lemma's output
  carries a proof of correctness.

## Customers and revenue

- **First customers:** teams that already write specifications, such as smart-contract and
  protocol teams and safety-critical Rust projects. Specification templates cover common
  properties (sortedness, bounds, invariants) for everyone else.
- **Revenue:** pay per verified function through an API and CLI; verified proofs and failed
  attempts sold as training data for prover models; revenue funds buybacks of the subnet token.
- **Trust without trusting us:** each verified result comes with a certificate (task digest,
  solution hash, axioms used, Lean version). A customer re-checks it with their own Lean in
  one command, so they never have to trust the subnet's validators.

## Why a proof beats a test suite

The demo includes an insertion sort that silently drops duplicate values. It passes five
typical unit tests. Lean proves the specification false for it, with the counterexample
`[1, 1]` sorting to `[1]`.

## Hackathon deliverables and success criteria

| Deliverable | Success criterion |
|---|---|
| Validator (tasks, on-chain commit-reveal, Lean check, scoring, weights) | Runs on testnet subnet 695 and sets weights every window |
| Honest reference miner (LLM prover loop with Lean feedback) | Solve rate per tier reported, with cost per proof |
| Six cheating miners: proof hole, extra axiom, edited statement, wrong implementation, checker timeout, copied proof | All six score zero |
| Live testnet subnet | NetUID 695 |
| Customer CLI | Verify a solution, receive a certificate, re-check it locally |
| Benchmark report | Solve rate, time and cost per proof against the frontier baseline |

## Prior work disclosure

Lemma is a new project started for this hackathon. Where open-source components are reused
(for example SN66's hardened Lean verifier, subject to its licence), they will be credited.
