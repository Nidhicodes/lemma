"""Task pool and the schedule every validator follows.

Live tasks come from templates instantiated with a seed that nobody knows in advance: the
hash of the block that opens the window. Simple templates vary constants and names.
Composite templates also pick a random subset of properties from a library, so the
statement a miner must prove is a new combination each window.

Fixed tasks under tasks/ are a public benchmark and demo set. Their reference proofs live
in reference/, outside the package, and fixed tasks are excluded from the live schedule.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from lemma.protocol import Task

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"
TEMPLATES_DIR = ROOT / "templates"
REFERENCE_DIR = ROOT / "reference"
_instance_solutions: dict[str, str] = {}


def load_task(name: str, root: Path = TASKS_DIR) -> Task:
    data = json.loads((root / name / "task.json").read_text())
    return Task(**data)


def load_pool(root: Path = TASKS_DIR) -> list[Task]:
    return sorted((load_task(p.parent.name, root) for p in root.glob("*/task.json")), key=lambda t: t.task_id)


def load_templates(*roots: Path) -> list[dict]:
    roots = roots or (TEMPLATES_DIR,)
    out = []
    for root in roots:
        out += [json.loads(p.read_text()) for p in sorted(Path(root).glob("*/template.json"))]
    return out


def tier(task: Task) -> str:
    if task.difficulty >= 1.0:
        return "hard"
    return "medium" if task.difficulty >= 0.5 else "easy"


def base_id(task_id: str) -> str:
    if task_id.startswith("cust_"):
        return task_id   # each customer spec is its own family
    return task_id.rsplit("_", 1)[0]


def _h(*parts: object) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest(), 16)


def _fill(text: str, values: dict[str, str]) -> str:
    for k, v in values.items():
        text = text.replace(f"@{k}@", v)
    return text


def _pick(keys: list[str], n: int, *seed: object) -> list[str]:
    return sorted(sorted(keys, key=lambda k: _h(*seed, k))[:n])


def instantiate(template: dict, seed: str) -> Task:
    """Concrete task from a template. Same template and seed give the same task everywhere."""
    bid = template["base_id"]
    values = {}
    for name, spec in sorted(template.get("params", {}).items()):
        h = _h(bid, seed, name)
        if "range" in spec:
            lo, hi = spec["range"]
            values[name] = str(lo + h % (hi - lo + 1))
        else:
            values[name] = spec["choice"][h % len(spec["choice"])]

    chosen: list[str] = []
    if template.get("kind") == "composite":
        chosen = _pick(list(template["properties"]), template["pick"], bid, seed, "props")
        statement = " ∧ ".join(f"({template['properties'][k]})" for k in chosen)
    else:
        statement = template["statement"]
    statement = _fill(statement, values)

    tag = hashlib.sha256(json.dumps([values, chosen], sort_keys=True).encode()).hexdigest()[:8]
    task = Task(
        task_id=f"{bid}_{tag}", prelude=_fill(template["prelude"], values), statement=statement,
        difficulty=template["difficulty"], timeout_s=template.get("timeout_s", 60),
        proof_name="impl_fn" if template.get("lang") == "rust" else "spec_holds",
        lang=template.get("lang", "lean"),
    )
    ref = REFERENCE_DIR / "templates" / f"{bid}.json"
    if ref.exists():
        _instance_solutions[task.task_id] = _reference_for(template, json.loads(ref.read_text()), values, chosen)
    return task


def _reference_for(template: dict, ref: dict, values: dict[str, str], chosen: list[str]) -> str:
    if template.get("kind") != "composite":
        return _fill(ref["solution"], values)
    parts = [ref["impl"]]
    for k in chosen:
        parts.append(f"theorem lm_{k} : {template['properties'][k]} := {ref['proofs'][k]}")
    stmt = " ∧ ".join(f"({template['properties'][k]})" for k in chosen)
    parts.append(f"theorem spec_holds : {stmt} :=\n  ⟨{', '.join(f'lm_{k}' for k in chosen)}⟩")
    return _fill("\n\n".join(parts) + "\n", values)


def window_pool(seed: str, fixed: list[Task] | None = None, templates: list[dict] | None = None) -> list[Task]:
    """`fixed` plus one instance of every template for this seed. Live use passes fixed=[]."""
    fixed = load_pool() if fixed is None else fixed
    templates = load_templates() if templates is None else templates
    return fixed + [instantiate(t, seed) for t in templates]


def task_for_seed(pool: list[Task], seed: str) -> Task:
    if not pool:
        raise ValueError("empty task pool")
    return pool[_h("lemma-task", seed) % len(pool)]


def reference_solution(task: Task) -> str | None:
    if task.task_id in _instance_solutions:
        return _instance_solutions[task.task_id]
    ext = "rs" if task.lang == "rust" else "lean"
    path = REFERENCE_DIR / "solutions" / f"{task.task_id}.{ext}"
    return path.read_text() if path.exists() else None
