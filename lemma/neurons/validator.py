"""Lemma validator: each window, fetch reveals for on-chain commits, verify, score, set weights.

    python -m lemma.neurons.validator --netuid 695 --network test --wallet lemma --hotkey owner
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from lemma.certificate import Certificate, checker_version, sha256_text
from lemma.chain import BittensorChain, Chain
from lemma.intake import SpecStore, decode_queue, deliver, spec_to_task
from lemma.limits import CheckBudget
from lemma.protocol import Commit, Reveal, Task, Verdict, reveal_matches
from lemma.scoring import score_task, tiebreak
from lemma.tasks import base_id, load_pool, load_templates, task_for_seed, window_pool
from lemma.verifier.lean_check import verify

EMA_ALPHA = 0.3            # weight of the latest window in each miner's running score
ROLLOVER_STEP = 0.5        # unsolved tasks pay 50% more each window they stay unsolved
ROLLOVER_CAP = 3.0


def fetch_reveal(endpoint: str, task_id: str, timeout_s: float = 10.0) -> tuple[str, str] | None:
    try:
        with urllib.request.urlopen(f"http://{endpoint}/reveal/{task_id}", timeout=timeout_s) as r:
            data = json.loads(r.read(300_000))
        return str(data["solution"]), str(data["salt"])
    except Exception:
        return None


def window_tasks(chain, start_block, seed, fixed, templates, store):
    """Customer specs queued on chain at the window's first block take priority over templates."""
    if store is not None:
        digests = decode_queue(chain.commitment_of(chain.owner_hotkey(), start_block))
        specs = [s for s in (store.get(d) for d in digests) if s is not None]
        if specs:
            return [spec_to_task(s) for s in specs]
    return window_pool(seed, fixed, templates)


@dataclass
class Validator:
    chain: Chain
    pool: list[Task]          # fixed tasks to include; empty in live use
    window_blocks: int = 100
    reveal_endpoints: dict[str, str] = field(default_factory=dict)   # hotkey -> ip:port override
    templates: list[dict] = field(default_factory=list)
    budget: CheckBudget = field(default_factory=CheckBudget)
    ema: dict[int, float] = field(default_factory=dict)
    unsolved_streak: dict[str, int] = field(default_factory=dict)
    spec_store: SpecStore | None = None   # customer specs; queue is read from the owner's commitment
    deliveries: str | None = None         # where winning solutions and certificates are written
    reports: str | None = None            # append each window report here as one JSON line
    workers: int = max(1, (os.cpu_count() or 2) // 2)   # parallel verifier processes
    fetch=staticmethod(fetch_reveal)

    def window_of(self, block: int) -> int:
        return block // self.window_blocks

    def run_window(self, window: int) -> dict:
        """Score the task of `window` from commits made inside it. Call after the window closes."""
        start, end = window * self.window_blocks, (window + 1) * self.window_blocks
        seed = self.chain.block_hash(start)
        task = task_for_seed(window_tasks(self.chain, start, seed, self.pool, self.templates, self.spec_store), seed)
        self.budget.start_window(window)
        miners = {m.hotkey: m for m in self.chain.miners()}
        commits = [
            # Read as of the window's last block: by the time it is scored, fast miners have
            # already overwritten their commitment with one for the next window.
            c for c in self.chain.commits(end - 1)
            if c.task_id == task.task_id and start <= c.block < end and c.hotkey in miners
        ]
        # A customer spec is paid once. If it is still queued after delivery, nobody earns it again.
        already = bool(task.task_id.startswith("cust_") and self.deliveries
                       and (Path(self.deliveries) / f"{task.task_id}.json").exists())
        if already:
            commits = []
        rollover = min(1 + ROLLOVER_STEP * self.unsolved_streak.get(base_id(task.task_id), 0), ROLLOVER_CAP)
        paid_task = Task(**{**task.__dict__, "difficulty": task.difficulty * rollover})

        tie_seed = self.chain.block_hash(end - 1)
        # Only the first valid proof is paid, so check commits in payout order, `workers` at a time,
        # and stop at the first batch holding a valid one. Checking cost then scales with the
        # invalid commits ahead of the winner, not with the number of miners.
        commits.sort(key=lambda c: (c.block, tiebreak(tie_seed, c.commitment)))
        p_commits = [Commit(c.hotkey, task.task_id, c.commitment, float(c.block)) for c in commits]
        p_reveals, verdicts, notes = [], {}, {}
        ready: list[tuple[str, str]] = []
        for c, pc in zip(commits, p_commits):
            endpoint = self.reveal_endpoints.get(c.hotkey) or miners[c.hotkey].endpoint
            ok, why = self.budget.allowed(c.hotkey, task.timeout_s)
            if not ok:
                notes[c.hotkey] = why
                continue
            got = self.fetch(endpoint, task.task_id) if endpoint else None
            if got is None:
                notes[c.hotkey] = "no reveal"
                continue
            reveal = Reveal(c.hotkey, task.task_id, got[0], got[1], float(end))
            if not reveal_matches(pc, reveal):
                notes[c.hotkey] = "reveal does not match commitment"
                continue
            p_reveals.append(reveal)
            ready.append((c.hotkey, got[0]))

        checks = 0
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            for i in range(0, len(ready), self.workers):
                batch = ready[i:i + self.workers]
                results = list(pool.map(lambda hs: verify(task, hs[0], hs[1]), batch))
                checks += len(batch)
                for (hk, _), v in zip(batch, results):
                    self.budget.record(hk, v.check_seconds or task.timeout_s, v.reason.startswith("timeout"))
                    verdicts[hk], notes[hk] = v, v.reason
                if any(v.valid for v in results):
                    for hk, _ in ready[i + self.workers:]:
                        notes[hk] = "not checked: an earlier valid proof already won"
                    break

        scores = score_task(paid_task, p_commits, p_reveals, verdicts, float(end), tie_seed)
        solved = any(v.valid for v in verdicts.values())
        key = base_id(task.task_id)
        self.unsolved_streak[key] = 0 if solved else self.unsolved_streak.get(key, 0) + 1

        delivered = None
        winner = next((hk for hk, s in scores.items() if s > 0), None)
        if winner and task.task_id.startswith("cust_") and self.deliveries:
            sol = next(r.solution for r in p_reveals if r.hotkey == winner)
            v = verdicts[winner]
            cert = Certificate(task.task_id, task.digest(), task.statement, sha256_text(sol), v.axioms,
                               checker_version(task), round(v.check_seconds, 2), int(time.time()), "lemma-validator")
            delivered = str(deliver(self.deliveries, task, sol, cert.to_json(), winner))
        dequeued = False
        if (delivered or already) and hasattr(self.chain, "dequeue_spec"):
            try:
                dequeued = self.chain.dequeue_spec(task.task_id)
            except Exception as e:   # a failed dequeue only costs a repeat window; payment is already blocked
                notes["_dequeue"] = f"failed: {type(e).__name__}"

        uid_of = {m.hotkey: m.uid for m in miners.values()}
        for hk, m in miners.items():
            s = scores.get(hk, 0.0)
            self.ema[m.uid] = (1 - EMA_ALPHA) * self.ema.get(m.uid, 0.0) + EMA_ALPHA * s
        total = sum(self.ema.values())
        weights = {uid: v / total for uid, v in self.ema.items() if v > 0} if total > 0 else {}
        report = {
            "window": window, "task": task.task_id, "rollover": rollover,
            "scores": {uid_of[hk]: s for hk, s in scores.items()}, "notes": notes, "weights": weights,
            "delivered": delivered, "already_delivered": already, "dequeued": dequeued,
            "lang": task.lang, "difficulty": task.difficulty, "at": int(time.time()),
            "commits": len(commits), "checks": checks,
        }
        if self.reports:
            Path(self.reports).parent.mkdir(parents=True, exist_ok=True)
            with open(self.reports, "a") as f:
                f.write(json.dumps(report) + "\n")
        return report

    def loop(self, poll_s: float = 12.0) -> None:
        last_done = self.window_of(self.chain.block()) - 1
        pending: dict[int, float] | None = None
        while True:
            try:
                current = self.window_of(self.chain.block())
                if current > last_done + 1:
                    report = self.run_window(current - 1)
                    print(json.dumps(report), flush=True)
                    pending = report["weights"] or pending
                    last_done = current - 1
                if pending:
                    self.chain.set_weights(pending)
                    print(json.dumps({"weights_set": pending}), flush=True)
                    pending = None
            except Exception as e:   # rate limit, RPC drop: keep the weights and retry next poll
                print(json.dumps({"retry": type(e).__name__, "detail": str(e)[:200]}), flush=True)
            time.sleep(poll_s)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netuid", type=int, required=True)
    ap.add_argument("--network", default="test")
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--hotkey", required=True)
    ap.add_argument("--window-blocks", type=int, default=100)
    ap.add_argument("--include-fixed", action="store_true", help="also schedule the public demo tasks")
    ap.add_argument("--spec-store", help="directory or URL of customer specs")
    ap.add_argument("--deliveries", default="work/deliveries", help="where to write solved customer specs")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--reports", default="work/reports.jsonl", help="append window reports here")
    ap.add_argument("--reveal", action="append", default=[], help="hotkey=ip:port override, repeatable")
    a = ap.parse_args()
    overrides = dict(r.split("=", 1) for r in a.reveal)
    fixed = load_pool() if a.include_fixed else []
    v = Validator(BittensorChain(a.netuid, a.network, a.wallet, a.hotkey), fixed,
                  window_blocks=a.window_blocks, reveal_endpoints=overrides,
                  templates=load_templates(),
                  spec_store=SpecStore(a.spec_store) if a.spec_store else None, deliveries=a.deliveries,
                  reports=a.reports, workers=a.workers)
    v.loop()


if __name__ == "__main__":
    main()
