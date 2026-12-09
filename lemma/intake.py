"""Customer specifications: intake, the on-chain queue, and delivery.

1. A customer submits a spec. It is validated, checked for weakness (Rust), and stored
   content-addressed: its id is the sha256 of its canonical JSON.
2. The subnet owner publishes the active queue as its on-chain commitment,
   `lemmaq1|<digest>,<digest>,...` (up to 7 entries fit the 512-byte limit). Every validator
   and miner reads the same queue from the chain.
3. While the queue is non-empty, windows draw from customer specs instead of templates.
   Each spec is fetched from the store and its hash re-checked, so a store cannot swap it.
4. When a window produces a winning proof, the validator writes the solution and its
   certificate to the delivery directory, keyed by spec digest.

The store is a directory or an HTTP base URL serving `<digest>.json`.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from lemma.protocol import Task

QUEUE_PREFIX = "lemmaq1"
MAX_QUEUE = 7
SPEC_FIELDS = ("prelude", "statement", "lang", "difficulty", "timeout_s")


def canonical(spec: dict) -> dict:
    out = {
        "prelude": spec.get("prelude", ""),
        "statement": spec["statement"],
        "lang": spec.get("lang", "lean"),
        "difficulty": float(spec.get("difficulty", 1.0)),
        "timeout_s": int(spec.get("timeout_s", 120 if spec.get("lang") == "rust" else 60)),
    }
    return out


def spec_digest(spec: dict) -> str:
    return hashlib.sha256(json.dumps(canonical(spec), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def spec_to_task(spec: dict) -> Task:
    c = canonical(spec)
    d = spec_digest(spec)
    return Task(
        task_id=f"cust_{d[:12]}", prelude=c["prelude"], statement=c["statement"],
        proof_name="impl_fn" if c["lang"] == "rust" else "spec_holds",
        difficulty=c["difficulty"], timeout_s=c["timeout_s"], lang=c["lang"],
    )


def encode_queue(digests: list[str]) -> str:
    if len(digests) > MAX_QUEUE:
        raise ValueError(f"at most {MAX_QUEUE} specs fit in one queue commitment")
    for d in digests:
        if len(d) != 64 or any(ch not in "0123456789abcdef" for ch in d):
            raise ValueError(f"not a sha256 digest: {d}")
    return f"{QUEUE_PREFIX}|{','.join(digests)}"


def decode_queue(text: str | None) -> list[str]:
    if not text or not text.startswith(QUEUE_PREFIX + "|"):
        return []
    body = text.split("|", 1)[1]
    return [d for d in body.split(",") if len(d) == 64][:MAX_QUEUE]


@dataclass
class SpecStore:
    location: str   # directory path or http(s) base URL

    def _is_http(self) -> bool:
        return self.location.startswith(("http://", "https://"))

    def put(self, spec: dict) -> str:
        if self._is_http():
            raise ValueError("cannot write to a remote store; publish the file there yourself")
        d = spec_digest(spec)
        root = Path(self.location)
        root.mkdir(parents=True, exist_ok=True)
        (root / f"{d}.json").write_text(json.dumps(canonical(spec), ensure_ascii=False, indent=2) + "\n")
        return d

    def get(self, digest: str) -> dict | None:
        try:
            if self._is_http():
                with urllib.request.urlopen(f"{self.location.rstrip('/')}/{digest}.json", timeout=10) as r:
                    spec = json.loads(r.read(200_000))
            else:
                spec = json.loads((Path(self.location) / f"{digest}.json").read_text())
        except Exception:
            return None
        return spec if spec_digest(spec) == digest else None   # the store cannot swap a spec


def queue_tasks(chain, store: SpecStore) -> list[Task]:
    """Customer tasks currently queued on chain, skipping any the store cannot serve intact."""
    digests = decode_queue(chain.commitment_of(chain.owner_hotkey()))
    tasks = []
    for d in digests:
        spec = store.get(d)
        if spec is not None:
            tasks.append(spec_to_task(spec))
    return tasks


def deliver(out_dir: str | Path, task: Task, solution: str, certificate_json: str, winner: str) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{task.task_id}.json"
    path.write_text(json.dumps({
        "task_id": task.task_id, "winner": winner, "solution": solution,
        "certificate": json.loads(certificate_json),
    }, ensure_ascii=False, indent=2) + "\n")
    return path
