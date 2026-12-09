"""A bug that unit tests miss and the specification catches.

The buggy insertion sort drops an element when it meets an equal one. Typical unit tests
use distinct values, so they pass. Lean then proves the specification is false for this
implementation, with the counterexample [1, 1].

    python -m lemma.bugdemo
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from lemma.tasks import load_task

BUGGY_IMPL = """def insertSorted (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: ys => if x < y then x :: y :: ys else if x = y then y :: ys else y :: insertSorted x ys

def impl : List Nat → List Nat
  | [] => []
  | x :: xs => insertSorted x (impl xs)
"""

UNIT_TESTS = [
    ([3, 1, 2], [1, 2, 3]),
    ([5, 4, 3, 2, 1], [1, 2, 3, 4, 5]),
    ([], []),
    ([42], [42]),
    ([10, 30, 20], [10, 20, 30]),
]

COUNTEREXAMPLE = [1, 1]


def _lean_list(xs: list[int]) -> str:
    return "[" + ", ".join(map(str, xs)) + "]"


def run(lean_bin: str | None = None) -> dict:
    lean = lean_bin or shutil.which("lean")
    if not lean:
        raise SystemExit("lean not installed")
    task = load_task("insertion_sort")
    tests = "\n".join(
        f"example : impl {_lean_list(i)} = {_lean_list(o)} := by decide" for i, o in UNIT_TESTS
    )
    ce = _lean_list(COUNTEREXAMPLE)
    refutation = (
        f"theorem spec_is_false : ¬ ({task.statement}) := by\n"
        f"  intro h\n"
        f"  have hp := (h {ce}).2\n"
        f"  have hlen := hp.length_eq\n"
        f"  revert hlen\n"
        f"  decide\n"
    )
    src = "\n\n".join([task.prelude, BUGGY_IMPL, tests, refutation, f"#eval impl {ce}"])
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "Bug.lean"
        path.write_text(src)
        proc = subprocess.run([lean, str(path)], capture_output=True, text=True, timeout=120)
    out = proc.stdout + proc.stderr
    return {
        "unit_tests_pass": proc.returncode == 0,
        "spec_refuted": proc.returncode == 0 and "error" not in out,
        "counterexample_output": out.strip().splitlines()[-1] if out.strip() else "",
        "lean_output": out,
    }


def main() -> None:
    r = run()
    print(f"{len(UNIT_TESTS)} unit tests on the buggy sort: {'all pass' if r['unit_tests_pass'] else 'FAILED'}")
    print(f"Lean proves the specification false for it: {r['spec_refuted']}")
    print(f"impl {COUNTEREXAMPLE} = {r['counterexample_output']}   (expected {COUNTEREXAMPLE})")
    if not r["spec_refuted"]:
        print(r["lean_output"][:1500])


if __name__ == "__main__":
    main()
