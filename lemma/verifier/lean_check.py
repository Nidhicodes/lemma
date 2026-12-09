"""Kernel check of a miner solution against the validator's frozen statement.

The validator appends its own copy of the statement and requires the miner's theorem
to prove it, so editing the statement in the solution gains nothing. The axiom audit
then rejects proofs that depend on anything beyond Lean's three standard axioms.

Lean runs through lemma.verifier.sandbox: no network, no secrets in its environment,
bounded CPU and file size.
"""
from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path

from lemma.protocol import Task, Verdict
from lemma.verifier import sandbox
from lemma.verifier.policy import check_solution

ALLOWED_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}
CHECK_NAME = "__lemma_check"


def build_check_file(task: Task, solution: str) -> str:
    return "\n\n".join([
        task.prelude.strip(),
        solution.strip(),
        f"theorem {CHECK_NAME} : {task.statement} := {task.proof_name}",
        f"#print axioms {CHECK_NAME}",
        "",
    ])


def parse_axioms(output: str) -> list[str] | None:
    if f"'{CHECK_NAME}' does not depend on any axioms" in output:
        return []
    m = re.search(rf"'{CHECK_NAME}' depends on axioms: \[([^\]]*)\]", output)
    if not m:
        return None
    return [a.strip() for a in m.group(1).split(",") if a.strip()]


def _first_error(output: str) -> str:
    for line in output.splitlines():
        m = re.search(r"\berror(?:\([^)]*\))?:\s*(.*)", line)
        if m:
            return m.group(1).strip()
    return output.strip()[:300]


def verify(task: Task, hotkey: str, solution: str, lean_bin: str | None = None) -> Verdict:
    if task.lang == "rust":
        from lemma.verifier.verus_check import verify_rust

        return verify_rust(task, hotkey, solution)
    policy = check_solution(solution, task.proof_name)
    if not policy.ok:
        return Verdict(hotkey, False, f"policy: {policy.reason}")
    return kernel_check(task, hotkey, solution, lean_bin)


def kernel_check(task: Task, hotkey: str, solution: str, lean_bin: str | None = None) -> Verdict:
    """Kernel check and axiom audit only. verify() also runs the static policy first."""
    lean = lean_bin or shutil.which("lean")
    if not lean:
        return Verdict(hotkey, False, "validator error: lean not installed")

    with tempfile.TemporaryDirectory(prefix="lemma-") as d:
        path = Path(d) / "Check.lean"
        path.write_text(build_check_file(task, solution))
        # Lean checks in parallel threads and RLIMIT_CPU counts all of them, so the CPU cap is a
        # backstop sized to every core; the wall-clock timeout is the real limit.
        p = sandbox.plan([lean, str(path)], d, cpu_seconds=task.timeout_s * (os.cpu_count() or 1) + 5)
        start = time.monotonic()
        try:
            proc = subprocess.run(
                p.argv, cwd=d, env=p.env, preexec_fn=p.preexec,
                capture_output=True, text=True, timeout=task.timeout_s,
            )
        except subprocess.TimeoutExpired:
            return Verdict(hotkey, False, f"timeout after {task.timeout_s}s")
        elapsed = time.monotonic() - start
        if proc.returncode < 0:
            sig = -proc.returncode
            if sig in (signal.SIGXCPU, signal.SIGKILL):
                return Verdict(hotkey, False, f"timeout: CPU limit reached (signal {sig})", elapsed)
            return Verdict(hotkey, False, f"killed by resource limit (signal {sig})", elapsed)

    output = proc.stdout + proc.stderr
    if proc.returncode != 0 or re.search(r"\berror\b", output):
        detail = output.replace(d, "").strip()[:2000]
        return Verdict(hotkey, False, f"kernel rejected: {_first_error(output)}", elapsed, detail=detail)
    if "declaration uses 'sorry'" in output:
        return Verdict(hotkey, False, "kernel: uses sorry", elapsed)

    axioms = parse_axioms(output)
    if axioms is None:
        return Verdict(hotkey, False, "axiom audit output missing", elapsed)
    extra = sorted(set(axioms) - ALLOWED_AXIOMS)
    if extra:
        return Verdict(hotkey, False, f"disallowed axioms: {', '.join(extra)}", elapsed, axioms)
    return Verdict(hotkey, True, "ok", elapsed, axioms)
