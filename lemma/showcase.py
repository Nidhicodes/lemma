"""The customer journey, end to end, for the demo video.

    python -m lemma.showcase

1. A customer brings a specification and their current implementation.
2. Their implementation passes its unit tests, and Lean proves the specification false for it.
3. Miners compete on the specification; cheaters score zero.
4. The customer receives verified code and a certificate, and re-checks it with their own Lean.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from lemma import bugdemo
from lemma.certificate import issue, recheck
from lemma.cli import validate_spec
from lemma.demo import run_round
from lemma.miners.reference import MINERS
from lemma.tasks import load_task


def step(n: int, title: str) -> None:
    print(f"\n[{n}] {title}\n" + "-" * (len(title) + 4))


def main() -> None:
    task = load_task("insertion_sort")

    step(1, "Customer posts a specification")
    print(f"statement : {task.statement}")
    problems = validate_spec({"task_id": task.task_id, "prelude": task.prelude, "statement": task.statement})
    print("spec check: " + ("OK" if not problems else "; ".join(problems)))

    step(2, "Their current code passes its unit tests, but is wrong")
    r = bugdemo.run()
    n = len(bugdemo.UNIT_TESTS)
    print(f"unit tests: {n} of {n} pass" if r["unit_tests_pass"] else "unit tests: some FAILED")
    print(f"Lean      : specification proved FALSE for this code" if r["spec_refuted"] else "Lean: (refutation failed)")
    print(f"           impl {bugdemo.COUNTEREXAMPLE} = {r['counterexample_output']}, a value is lost")

    step(3, "Miners compete on the specification")
    order = ["honest", "proof_hole", "extra_axiom", "edited_statement", "wrong_impl", "copycat"]
    verdicts, _, weights = run_round(order=order)
    for hk in order:
        v = verdicts[hk]
        print(f"  {hk:<17} {'valid' if v.valid else 'REJECTED':<9} paid {weights[hk]:>4.0%}   {v.reason[:55]}")

    step(4, "Customer receives code and a certificate, and re-checks it")
    solution = MINERS["honest"]()
    cert = issue(task, solution, checked_by="lemma-validator")
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "solution.lean").write_text(solution)
        (Path(d) / "solution.cert.json").write_text(cert.to_json())
        ok, msg = recheck(cert, task, (Path(d) / "solution.lean").read_text())
    print(f"certificate: task digest {cert.task_digest[:16]}…, solution sha256 {cert.solution_sha256[:16]}…")
    print(f"             axioms {cert.axioms}, {cert.lean_version}")
    print(f"re-check   : {'OK' if ok else 'FAILED'}, {msg}")
    tampered_ok, tampered_msg = recheck(cert, task, solution.replace("x ≤ y", "x < y", 1))
    print(f"tampered   : {'OK' if tampered_ok else 'rejected'}, {tampered_msg}")


if __name__ == "__main__":
    main()
