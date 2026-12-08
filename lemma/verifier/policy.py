"""Static checks run on a miner's Lean source before it reaches the Lean kernel.

These catch the known cheats cheaply. They are not the trust boundary on their own:
the kernel check and the axiom audit in lean_check.py are.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Tokens that let a proof skip work, change what the frozen statement means,
# or run code during checking.
BANNED_TOKENS = {
    "sorry": "proof hole",
    "admit": "proof hole",
    "axiom": "declares a new axiom",
    "native_decide": "trusts compiled code instead of the kernel",
    "implemented_by": "swaps the runtime implementation",
    "extern": "swaps the runtime implementation",
    "unsafe": "bypasses the kernel",
    "opaque": "hides a definition from the kernel",
    "notation": "can change what the statement means",
    "infix": "can change what the statement means",
    "infixl": "can change what the statement means",
    "infixr": "can change what the statement means",
    "prefix": "can change what the statement means",
    "postfix": "can change what the statement means",
    "macro": "can change what the statement means",
    "macro_rules": "can change what the statement means",
    "syntax": "can change what the statement means",
    "elab": "runs custom elaboration",
    "elab_rules": "runs custom elaboration",
    "instance": "can change what the statement means",
    "namespace": "can shadow names the statement uses",
    "section": "can scope options and variables",
    "open": "can shadow names the statement uses",
    "export": "can shadow names the statement uses",
    "set_option": "can change checking behaviour",
    "attribute": "can change simp or instance behaviour globally",
    "run_cmd": "runs code at check time",
    "run_tac": "runs code at check time",
    "#eval": "runs code at check time",
    "#exit": "stops checking early",
    "import": "only the validator chooses imports",
}

_TOKEN_RE = re.compile(r"#?[A-Za-z_][A-Za-z0-9_!?']*")


@dataclass(frozen=True)
class PolicyResult:
    ok: bool
    reason: str = ""


def strip_comments_and_strings(src: str) -> str:
    out: list[str] = []
    i, n, depth = 0, len(src), 0
    while i < n:
        if depth == 0 and src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j == -1 else j
        elif src.startswith("/-", i):
            depth += 1
            i += 2
        elif depth > 0 and src.startswith("-/", i):
            depth -= 1
            i += 2
        elif depth > 0:
            i += 1
        elif src[i] == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            i += 1
            out.append('""')
        else:
            out.append(src[i])
            i += 1
    if depth > 0:
        raise ValueError("unterminated block comment")
    return "".join(out)


def check_solution(src: str, proof_name: str, max_bytes: int = 200_000) -> PolicyResult:
    if len(src.encode()) > max_bytes:
        return PolicyResult(False, f"solution larger than {max_bytes} bytes")
    try:
        code = strip_comments_and_strings(src)
    except ValueError as e:
        return PolicyResult(False, str(e))
    for tok in _TOKEN_RE.findall(code):
        if tok in BANNED_TOKENS:
            return PolicyResult(False, f"banned token '{tok}': {BANNED_TOKENS[tok]}")
    if "@[" in code:
        return PolicyResult(False, "attributes are not allowed")
    if not re.search(rf"\b(theorem|lemma)\s+{re.escape(proof_name)}\b", code):
        return PolicyResult(False, f"missing theorem '{proof_name}'")
    if not re.search(r"\bdef\s+impl\b", code):
        return PolicyResult(False, "missing 'def impl'")
    return PolicyResult(True)
