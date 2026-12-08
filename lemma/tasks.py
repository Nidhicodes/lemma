"""Load tasks from the tasks/ directory."""
from __future__ import annotations

import json
from pathlib import Path

from lemma.protocol import Task

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"


def load_task(name: str, root: Path = TASKS_DIR) -> Task:
    data = json.loads((root / name / "task.json").read_text())
    return Task(**data)
