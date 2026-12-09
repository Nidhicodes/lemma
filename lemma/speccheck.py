"""Weak-spec detector for Rust tasks.

A proof is only as good as the specification it proves. Before a customer spec is accepted,
the validator tries a set of trivial function bodies (constants, returning an argument
unchanged, `None`, an empty vector, doing nothing). If Verus accepts any of them, the spec
does not pin down the behaviour the customer wants, and it is returned for revision.

This catches missing clauses, not missing efficiency: a linear scan is a correct
implementation of a search spec, and no functional spec can require logarithmic time.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace

from lemma.protocol import Task
from lemma.verifier.verus_check import verify_rust

INT_TYPES = {"u8", "u16", "u32", "u64", "u128", "usize", "i8", "i16", "i32", "i64", "i128", "isize"}


@dataclass(frozen=True)
class SpecReport:
    weak: bool
    passing_trivial_bodies: list[str]
    tried: int


def _split_top(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch in "<([":
            depth += 1
        elif ch in ">)]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse_signature(statement: str) -> tuple[list[tuple[str, str]], str | None]:
    """Return ([(param, type)], return type or None) for `fn impl_fn(...) -> (r: T)`."""
    m = re.search(r"fn\s+impl_fn\s*\((.*?)\)\s*(->\s*\((\w+)\s*:\s*(.*?)\))?\s*(requires|ensures|$)",
                  statement, re.DOTALL)
    if not m:
        raise ValueError("not an impl_fn signature")
    params = []
    for p in _split_top(m.group(1)):
        name, _, ty = p.partition(":")
        params.append((name.strip(), ty.strip()))
    ret = m.group(4).strip() if m.group(4) else None
    return params, ret


def _values(ty: str, params: list[tuple[str, str]], depth: int = 0) -> list[str]:
    ty = ty.strip()
    same = [n for n, t in params if t.strip() == ty]
    if ty in INT_TYPES:
        firsts = [f"{n}[0]" for n, t in params if re.fullmatch(rf"&?\s*(mut\s+)?Vec<{ty}>", t.strip())]
        return ["0", "1", f"{ty}::MAX", *same, *firsts]
    if ty == "bool":
        return ["true", "false", *same]
    m = re.fullmatch(r"Option<(.*)>", ty)
    if m:
        inner = _values(m.group(1), params, depth + 1)[:3] if depth < 2 else []
        return ["None", *[f"Some({v})" for v in inner]]
    m = re.fullmatch(r"Vec<(.*)>", ty)
    if m:
        clones = [f"{n}.clone()" for n, t in params if t.strip().lstrip("&").strip() == ty]
        return ["Vec::new()", *clones]
    m = re.fullmatch(r"\((.*)\)", ty)
    if m and depth < 2:
        parts = _split_top(m.group(1))
        firsts = [_values(p, params, depth + 1)[0] for p in parts]
        same_order = [n for n, _ in params[: len(parts)]]
        out = [f"({', '.join(firsts)})"]
        if len(same_order) == len(parts):
            out.append(f"({', '.join(same_order)})")
        return out
    return []


def trivial_bodies(statement: str) -> list[str]:
    params, ret = parse_signature(statement)
    if ret is None:
        return [""]   # do nothing
    return list(dict.fromkeys(_values(ret, params)))


def check_spec(task: Task) -> SpecReport:
    if task.lang != "rust":
        raise ValueError("weak-spec detection is implemented for Rust tasks")
    bodies = trivial_bodies(task.statement)
    quick = replace(task, timeout_s=min(task.timeout_s, 60))
    passing = [b for b in bodies if verify_rust(quick, "speccheck", b).valid]
    return SpecReport(bool(passing), passing, len(bodies))
