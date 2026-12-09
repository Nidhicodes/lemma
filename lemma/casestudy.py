"""Case study: num-integer's overflow-safe average, verified with Verus.

    python -m lemma.casestudy

num-integer (rust-num) computes the floor average of two integers without overflow:

    fn average_floor(&self, other: &I) -> I {
        (self & other) + ((self ^ other) >> 1)
    }

Source: https://github.com/rust-num/num-integer/blob/master/src/average.rs
This run checks, for u64 and i64 (where `>>` is an arithmetic shift, so the result rounds
toward negative infinity):
1. The crate's exact expression meets the spec r == floor((a + b) / 2) for every input.
2. The obvious `(a + b) / 2` is rejected. For u64 it can overflow. For i64 it can overflow and,
   because Rust's `/` rounds toward zero, it is also wrong for odd negative sums.
3. The spec is not weak: no trivial body (0, 1, MAX, a, b) satisfies it.
"""
from __future__ import annotations

from lemma.certificate import issue
from lemma.speccheck import check_spec
from lemma.tasks import load_task, reference_solution
from lemma.verifier.lean_check import verify

CRATE_EXPR = "(a & b) + ((a ^ b) >> 1)"
NAIVE = "(a + b) / 2"


def run(name: str = "rs_num_integer_average_floor") -> dict:
    task = load_task(name)
    crate_body = reference_solution(task)
    assert CRATE_EXPR in crate_body
    crate = verify(task, "case-study", crate_body)
    naive = verify(task, "case-study", NAIVE)
    spec = check_spec(task)
    cert = issue(task, crate_body, checked_by="lemma-casestudy") if crate.valid else None
    return {"task": task, "crate": crate, "naive": naive, "spec": spec, "certificate": cert}


def main() -> None:
    for name, label in (("rs_num_integer_average_floor", "u64"), ("rs_num_integer_average_floor_i64", "i64")):
        report(run(name), label)


def report(r: dict, label: str) -> None:
    print(f"\nnum-integer average_floor, {label} instantiation")
    print(f"spec       : {' '.join(r['task'].statement.split())}")
    print(f"crate code : {CRATE_EXPR:<28} {'VERIFIED for all inputs' if r['crate'].valid else 'REJECTED: ' + r['crate'].reason}")
    print(f"naive code : {NAIVE:<28} {'verified' if r['naive'].valid else 'REJECTED: ' + r['naive'].reason}")
    print(f"spec check : {'WEAK' if r['spec'].weak else 'not weak'} ({r['spec'].tried} trivial bodies tried)")
    if r["certificate"]:
        c = r["certificate"]
        print(f"certificate: task {c.task_digest[:16]}…, solution {c.solution_sha256[:16]}…, {c.lean_version}")


if __name__ == "__main__":
    main()
