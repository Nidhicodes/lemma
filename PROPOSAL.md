# Lemma: a Bittensor subnet for provably correct code

**Track:** 1 (Build a Subnet)

## Problem

AI coding agents now write a large share of new code. Tests and code review only
check the cases someone thought to try, so a bug can still pass both. Formal
verification closes that gap with a machine-checked proof that the code meets its
specification for every input. Producing those proofs is expensive, slow and
specialist work. In 2026 this has drawn heavy investment: Axiom raised a $200M
Series A, Harmonic has raised $295M, and &Truth and Pramaana Labs raised $70M and
$27M seed rounds.

## Commodity

A function implementation plus a Lean 4 proof that the implementation satisfies a
formal specification the customer supplies. The Lean kernel checks every proof, so
whether a proof is correct is never a matter of opinion.

## How the subnet works

1. **Tasks.** Customers post specifications through a paid API. When demand is low,
   validators draw tasks from a hidden, rotating pool built from public verified-code
   benchmarks, so miners always have work to compete on.
2. **Commit, then reveal.** Miners first submit a hash of their solution and hotkey,
   then reveal the solution. The earliest valid commit ranks highest, so copying
   another miner's revealed proof earns nothing.
3. **Verification.** The validator keeps the specification fixed. Miners submit only
   the implementation and the proof. The validator restates the specification itself
   and requires the miner's theorem to prove it, so editing the statement gains
   nothing. Static checks reject proof holes (`sorry`), new axioms, `native_decide`,
   notation or instance overrides, imports and check-time code execution. An axiom
   audit accepts only Lean's three standard axioms. Checks run with time and memory
   limits in an isolated sandbox.
4. **Scoring.** A miner scores only with a valid proof. Valid proofs are ranked by
   commit time and weighted by task difficulty: tasks that few miners solve pay more,
   and unsolved tasks roll over with a growing bounty. A small bonus goes to proofs
   that check quickly. Copies of an earlier solution score zero.
5. **Consensus.** Proof checking gives the same answer every time, so honest
   validators always agree, and a validator whose weights differ can be caught by
   re-running the check.

## Why Bittensor

A proof is cheap to check and expensive to find. That makes it a good fit for an open
competition: anyone with a better prover model or search strategy can join as a miner
and get paid only for proofs that pass, while customers pay only for verified results.
The published cost for a frontier model on the VeriContest benchmark is about $1.20
and 3.4 minutes per proof (arXiv 2610.03994). Miners compete to beat that price and
to solve harder tasks.

## Relation to existing subnets

- SN66 (conjectures) pays bounties for Lean proofs of open mathematics problems.
  Lemma verifies customers' software and is built for volume, not one-off bounties.
- SN5 (Hone), SN62 (Ridges) and SN76 (Ormas) reward code changes that pass tests.
  Lemma's output carries a proof of correctness, not a test result.

## Revenue

- Customers pay per verified function through an API and CLI.
- Verified proofs and proof attempts are sold as training data for prover models.
- Revenue funds buybacks of the subnet token.

## Hackathon deliverables

- Validator: task pool, commit-reveal, Lean verification, scoring and weight setting.
- Reference honest miner: an LLM prover loop with Lean feedback.
- Adversarial miners that cheat in known ways (proof holes, statement edits, copied
  proofs, extra axioms, checker timeouts), all of which the validator must reject.
- Live subnet on Bittensor testnet with its NetUID.
- Customer CLI: submit a specification, receive verified code and a proof certificate.
- Benchmarks: solve rate, time and cost per proof, compared against the frontier
  baseline.

## Prior work disclosure

Lemma is a new project started for this hackathon. It may reuse open-source
components, such as SN66's hardened Lean verifier, subject to their licences, and
will credit them.
