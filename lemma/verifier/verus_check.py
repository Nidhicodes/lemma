"""Rust tasks checked with Verus.

The validator owns the whole function signature and its `requires`/`ensures` spec; the
miner submits only the function body. The body is spliced into the validator's file, so a
miner cannot weaken the spec. Static checks reject every way Verus has to trust code
without proving it (assume, admit, external_body and other attributes, unsafe), and a body
that closes the function early to inject items of its own.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from lemma.protocol import Task, Verdict
from lemma.verifier import sandbox

BANNED = {
    "assume": "assumes a fact instead of proving it",
    "admit": "skips a proof",
    "assume_specification": "trusts an unverified specification",
    "external_body": "trusts an unverified body",
    "external": "excludes code from verification",
    "external_fn_specification": "trusts an unverified specification",
    "unsafe": "bypasses the type system",
    "extern": "links unverified code",
    "verus": "nested verus! block",
    "include": "includes external source",
    "include_str": "includes external source",
    "env": "reads the environment at compile time",
    "macro_rules": "defines a macro",
    "mod": "declares a module",
    "use": "only the validator chooses imports",
    "spinoff_prover": "changes prover configuration",
}
_TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
VERUS_DEFAULT = Path.home() / ".local" / "verus" / "verus"


def verus_bin() -> str | None:
    env = os.environ.get("LEMMA_VERUS")
    if env:
        return env
    if VERUS_DEFAULT.exists():
        return str(VERUS_DEFAULT)
    return shutil.which("verus")


def _strip_rust(src: str) -> str:
    src = re.sub(r"//[^\n]*", "", src)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.DOTALL)
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', src)


def check_body(body: str, max_bytes: int = 100_000) -> str | None:
    """Return a rejection reason, or None if the body may be checked."""
    if len(body.encode()) > max_bytes:
        return f"body larger than {max_bytes} bytes"
    code = _strip_rust(body)
    # Quantifier triggers only guide the SMT solver's instantiation; they cannot make an
    # invalid proof pass, so they are the one attribute form allowed.
    code = re.sub(r"#\[\s*trigger\s*\]|#!\[\s*trigger\b[^\]]*\]|#!\[\s*auto\s*\]", "", code)
    if "#[" in code or "#!" in code:
        return "attributes are not allowed (only #[trigger], #![trigger ...] and #![auto])"
    for tok in _TOKEN.findall(code):
        if tok in BANNED:
            return f"banned token '{tok}': {BANNED[tok]}"
    depth = 0
    for ch in code:
        depth += {"{": 1, "}": -1}.get(ch, 0)
        if depth < 0:
            return "body closes the function early"
    if depth != 0:
        return "unbalanced braces in body"
    return None


def build_file(task: Task, body: str) -> str:
    return (
        "use vstd::prelude::*;\n\nverus! {\n\n"
        f"{task.prelude.strip()}\n\n"
        f"{task.statement.strip()}\n{{\n{body.strip()}\n}}\n\n"
        "fn main() {}\n\n} // verus!\n"
    )


def verify_rust(task: Task, hotkey: str, body: str, verus: str | None = None) -> Verdict:
    why = check_body(body)
    if why:
        return Verdict(hotkey, False, f"policy: {why}")
    verus = verus or verus_bin()
    if not verus:
        return Verdict(hotkey, False, "validator error: verus not installed")
    with tempfile.TemporaryDirectory(prefix="lemma-rs-") as d:
        path = Path(d) / "check.rs"
        path.write_text(build_file(task, body))
        p = sandbox.plan([verus, str(path)], d, cpu_seconds=task.timeout_s * (os.cpu_count() or 1) + 5)
        env = {**p.env, "RUSTUP_HOME": os.environ.get("RUSTUP_HOME", str(Path.home() / ".rustup")),
               "CARGO_HOME": os.environ.get("CARGO_HOME", str(Path.home() / ".cargo"))}
        env["PATH"] = f"{env['CARGO_HOME']}/bin:{env['PATH']}"
        start = time.monotonic()
        try:
            proc = subprocess.run(p.argv, cwd=d, env=env, preexec_fn=p.preexec,
                                  capture_output=True, text=True, timeout=task.timeout_s)
        except subprocess.TimeoutExpired:
            return Verdict(hotkey, False, f"timeout after {task.timeout_s}s")
        elapsed = time.monotonic() - start
        output = (proc.stdout + proc.stderr).replace(d, "")
    m = re.search(r"verification results::\s*(\d+) verified,\s*(\d+) errors", output)
    if proc.returncode == 0 and m and int(m.group(2)) == 0 and int(m.group(1)) > 0:
        return Verdict(hotkey, True, "ok", elapsed)
    first = next((l.strip() for l in output.splitlines() if l.strip().startswith("error")), output.strip()[:200])
    return Verdict(hotkey, False, f"verus rejected: {first.removeprefix('error: ')}", elapsed, detail=output[:2000])


def verus_version(verus: str | None = None) -> str:
    verus = verus or verus_bin()
    if not verus:
        return "unknown"
    r = subprocess.run([verus, "--version"], capture_output=True, text=True)
    m = re.search(r"Version:\s*(\S+)", r.stdout)
    return f"Verus {m.group(1)}" if m else "Verus (unknown version)"
