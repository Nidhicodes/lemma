"""Customer CLI.

    lemma tasks                                   list the task pool by tier
    lemma verify --task clamp --solution s.lean   check a solution, write a certificate
    lemma recheck --task clamp --solution s.lean --cert s.cert.json
                                                  re-check a certificate with your own Lean
    lemma spec new.json                           validate a customer specification file
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from lemma.certificate import Certificate, issue, recheck
from lemma.protocol import Task
from lemma.tasks import load_pool, load_task, tier
from lemma.verifier.policy import strip_comments_and_strings

SPEC_FIELDS = {"task_id", "prelude", "statement"}


def cmd_tasks(_: argparse.Namespace) -> int:
    for t in load_pool():
        stmt = " ".join(t.statement.split())
        print(f"{tier(t):<7}{t.lang:<5}{t.task_id:<22} {stmt[:90]}")
    return 0


def cmd_verify(a: argparse.Namespace) -> int:
    task = load_task(a.task)
    solution = Path(a.solution).read_text()
    cert = issue(task, solution, checked_by="lemma-cli")
    if cert is None:
        print("NOT VERIFIED")
        return 1
    out = Path(a.out or (Path(a.solution).with_suffix(".cert.json")))
    out.write_text(cert.to_json())
    print(f"VERIFIED  task={cert.task_id}  axioms={cert.axioms}  certificate={out}")
    return 0


def cmd_recheck(a: argparse.Namespace) -> int:
    ok, msg = recheck(Certificate.from_json(Path(a.cert).read_text()), load_task(a.task), Path(a.solution).read_text())
    print(("OK  " if ok else "FAIL  ") + msg)
    return 0 if ok else 1


def validate_spec(data: dict) -> list[str]:
    problems = [f"missing field '{f}'" for f in sorted(SPEC_FIELDS - data.keys())]
    if problems:
        return problems
    if data.get("lang", "lean") == "rust":
        if not data["statement"].lstrip().startswith("fn impl_fn("):
            problems.append("a Rust spec must be the signature of fn impl_fn with requires/ensures")
        if "ensures" not in data["statement"]:
            problems.append("a Rust spec needs an ensures clause")
    elif "impl" not in strip_comments_and_strings(data["statement"]):
        problems.append("statement must mention 'impl', the function miners implement")
    if "sorry" in data["prelude"] or "axiom" in data["prelude"]:
        problems.append("prelude must not contain sorry or axiom")
    return problems


def cmd_spec(a: argparse.Namespace) -> int:
    data = json.loads(Path(a.file).read_text())
    problems = validate_spec(data)
    if problems:
        print("\n".join(f"- {p}" for p in problems))
        return 1
    task = Task(**{k: data[k] for k in Task.__dataclass_fields__ if k in data})
    if task.lang == "rust":
        from lemma.speccheck import check_spec

        report = check_spec(task)
        if report.weak:
            print(f"WEAK SPEC  {len(report.passing_trivial_bodies)} of {report.tried} trivial bodies satisfy it:")
            for b in report.passing_trivial_bodies:
                print(f"  - {b or '(empty body)'}")
            print("Add the missing ensures clauses so that only the behaviour you want can be proved.")
            return 2
        print(f"spec check: none of {report.tried} trivial bodies satisfy it")
    print(f"OK  task_id={task.task_id}  digest={task.digest()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lemma")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("tasks").set_defaults(fn=cmd_tasks)
    v = sub.add_parser("verify")
    v.add_argument("--task", required=True)
    v.add_argument("--solution", required=True)
    v.add_argument("--out")
    v.set_defaults(fn=cmd_verify)
    r = sub.add_parser("recheck")
    r.add_argument("--task", required=True)
    r.add_argument("--solution", required=True)
    r.add_argument("--cert", required=True)
    r.set_defaults(fn=cmd_recheck)
    s = sub.add_parser("spec")
    s.add_argument("file")
    s.set_defaults(fn=cmd_spec)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
