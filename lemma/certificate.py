"""Proof certificates customers receive, and independent re-checking of them."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass

from lemma.protocol import Task
from lemma.verifier.lean_check import verify


def lean_version(lean_bin: str | None = None) -> str:
    lean = lean_bin or shutil.which("lean")
    if not lean:
        return "unknown"
    return subprocess.run([lean, "--version"], capture_output=True, text=True).stdout.strip()


@dataclass(frozen=True)
class Certificate:
    task_id: str
    task_digest: str
    statement: str
    solution_sha256: str
    axioms: list[str]
    lean_version: str
    check_seconds: float
    checked_at: int
    checked_by: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)

    @classmethod
    def from_json(cls, text: str) -> "Certificate":
        return cls(**json.loads(text))


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def checker_version(task: Task, lean_bin: str | None = None) -> str:
    if task.lang == "rust":
        from lemma.verifier.verus_check import verus_version

        return verus_version()
    return lean_version(lean_bin)


def issue(task: Task, solution: str, checked_by: str, lean_bin: str | None = None,
          reasons: list[str] | None = None) -> Certificate | None:
    """Check the solution and return a certificate, or None if it does not verify.
    Pass a list as `reasons` to receive the rejection reason."""
    v = verify(task, checked_by, solution, lean_bin)
    if not v.valid:
        if reasons is not None:
            reasons.append(v.reason)
        return None
    return Certificate(
        task_id=task.task_id, task_digest=task.digest(), statement=task.statement,
        solution_sha256=sha256_text(solution), axioms=v.axioms, lean_version=checker_version(task, lean_bin),
        check_seconds=round(v.check_seconds, 2), checked_at=int(time.time()), checked_by=checked_by,
    )


def recheck(cert: Certificate, task: Task, solution: str, lean_bin: str | None = None) -> tuple[bool, str]:
    """A customer's own check: same task, same solution bytes, and their own Lean accepts it."""
    if cert.task_digest != task.digest():
        return False, "certificate is for a different task specification"
    if cert.solution_sha256 != sha256_text(solution):
        return False, "solution does not match the certificate"
    v = verify(task, "customer", solution, lean_bin)
    checker = "Verus" if task.lang == "rust" else "Lean"
    return (True, f"verified by your local {checker}") if v.valid else (False, f"local {checker} rejected it: {v.reason}")
