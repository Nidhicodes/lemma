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


def task_for_window(pool: list[Task], window: int) -> Task:
    """Same task for every validator in a window; order is a hash of the window, not round-robin."""
    if not pool:
        raise ValueError("empty task pool")
    h = int(hashlib.sha256(f"lemma-window-{window}".encode()).hexdigest(), 16)
    return pool[h % len(pool)]


def reference_solution(task: Task) -> str | None:
    path = SOLUTIONS_DIR / f"{task.task_id}.lean"
    return path.read_text() if path.exists() else None
