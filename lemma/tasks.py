"""Task pool and the deterministic schedule every validator follows."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from lemma.protocol import Task

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
SOLUTIONS_DIR = Path(__file__).resolve().parent / "miners" / "solutions"


def load_task(name: str, root: Path = TASKS_DIR) -> Task:
    data = json.loads((root / name / "task.json").read_text())
    return Task(**data)


def load_pool(root: Path = TASKS_DIR) -> list[Task]:
    return sorted((load_task(p.parent.name, root) for p in root.glob("*/task.json")), key=lambda t: t.task_id)


def tier(task: Task) -> str:
    if task.difficulty >= 1.0:
        return "hard"
    return "medium" if task.difficulty >= 0.5 else "easy"


TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
_instance_solutions: dict[str, str] = {}


def load_templates(root: Path = TEMPLATES_DIR) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(root.glob("*/template.json"))]


def _fill(text: str, values: dict[str, str]) -> str:
    for k, v in values.items():
        text = text.replace(f"@{k}@", v)
    return text


def instantiate(template: dict, seed: int) -> Task:
    """Concrete task from a template. Same template and seed give the same task everywhere."""
    values = {}
    for name, spec in sorted(template["params"].items()):
        h = int(hashlib.sha256(f"{template['base_id']}|{seed}|{name}".encode()).hexdigest(), 16)
        if "range" in spec:
            lo, hi = spec["range"]
            values[name] = str(lo + h % (hi - lo + 1))
        else:
            values[name] = spec["choice"][h % len(spec["choice"])]
    tag = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:8]
    task = Task(
        task_id=f"{template['base_id']}_{tag}", prelude=_fill(template["prelude"], values),
        statement=_fill(template["statement"], values), difficulty=template["difficulty"],
        timeout_s=template.get("timeout_s", 60),
    )
    _instance_solutions[task.task_id] = _fill(template["solution"], values)
    return task


def window_pool(window: int, fixed: list[Task] | None = None, templates: list[dict] | None = None) -> list[Task]:
    """Fixed tasks plus one fresh instance of every template for this window."""
    fixed = load_pool() if fixed is None else fixed
    templates = load_templates() if templates is None else templates
    return fixed + [instantiate(t, window) for t in templates]


def task_for_window(pool: list[Task], window: int) -> Task:
    """Same task for every validator in a window; order is a hash of the window, not round-robin."""
    if not pool:
        raise ValueError("empty task pool")
    h = int(hashlib.sha256(f"lemma-window-{window}".encode()).hexdigest(), 16)
    return pool[h % len(pool)]


def reference_solution(task: Task) -> str | None:
    if task.task_id in _instance_solutions:
        return _instance_solutions[task.task_id]
    path = SOLUTIONS_DIR / f"{task.task_id}.lean"
    return path.read_text() if path.exists() else None
