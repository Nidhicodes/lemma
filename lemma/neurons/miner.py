"""Lemma miner: solve the window's task, commit its hash on chain, serve the reveal over HTTP.

    python -m lemma.neurons.miner --netuid 695 --network test --wallet lemma-ops --hotkey m1 --port 8901
    python -m lemma.neurons.miner ... --solver llm      # LLM prover instead of reference proofs

The reveal server binds to 127.0.0.1 by default. Serving validators on other machines
needs an explicit --bind and a firewall rule, which is the operator's decision.
"""
from __future__ import annotations

import argparse
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from lemma.chain import BittensorChain, Chain
from lemma.intake import SpecStore
from lemma.protocol import Task, make_commitment
from lemma.tasks import load_pool, load_templates, reference_solution, task_for_seed, window_pool

Solver = Callable[[Task], "str | None"]


class RevealStore:
    """Solutions by task and window. A reveal is served only once its window has closed, and the
    newest closed window wins, so committing the same task again in the next window does not
    replace the reveal a validator is still scoring."""

    def __init__(self, window_blocks: int, chain_block: Callable[[], int]):
        self._data: dict[str, dict[int, tuple[str, str]]] = {}
        self._lock = threading.Lock()
        self._window_blocks = window_blocks
        self._block = chain_block

    def put(self, task_id: str, window: int, solution: str, salt: str) -> None:
        with self._lock:
            self._data.setdefault(task_id, {})[window] = (solution, salt)

    def get(self, task_id: str) -> tuple[str, str] | None:
        now = self._block()
        with self._lock:
            closed = [w for w in self._data.get(task_id, {}) if (w + 1) * self._window_blocks <= now]
            return self._data[task_id][max(closed)] if closed else None


def make_server(store: RevealStore, bind: str, port: int) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parts = self.path.strip("/").split("/")
            item = store.get(parts[1]) if len(parts) == 2 and parts[0] == "reveal" else None
            if item is None:
                self.send_response(404)
                self.end_headers()
                return
            body = json.dumps({"solution": item[0], "salt": item[1]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((bind, port), Handler)


class Miner:
    def __init__(self, chain: Chain, hotkey: str, pool: list[Task], solver: Solver, window_blocks: int = 100,
                 templates: list[dict] | None = None):
        self.chain, self.hotkey, self.pool, self.solver = chain, hotkey, pool, solver
        self.templates = templates or []
        self.spec_store: SpecStore | None = None
        self.window_blocks = window_blocks
        self.window_of_task: dict[str, int] = {}
        self.store = RevealStore(window_blocks, chain.block)

    def step(self) -> str | None:
        """Work on the current window's task once. Returns the task_id committed, if any."""
        window = self.chain.block() // self.window_blocks
        from lemma.neurons.validator import window_tasks

        start = window * self.window_blocks
        seed = self.chain.block_hash(start)
        task = task_for_seed(window_tasks(self.chain, start, seed, self.pool, self.templates, self.spec_store), seed)
        if self.window_of_task.get(task.task_id) == window:
            return None
        solution = self.solver(task)
        if solution is None:
            return None
        salt = secrets.token_hex(16)
        self.window_of_task[task.task_id] = window
        self.store.put(task.task_id, window, solution, salt)
        self.chain.publish_commit(task.task_id, make_commitment(self.hotkey, task.task_id, solution, salt))
        return task.task_id


def cheat_solver(task: Task) -> str | None:
    """Demo adversary: a known-good proof with a skipped step added, which validators must reject."""
    ref = reference_solution(task) or ""
    if task.lang == "rust":
        return "proof { assume(false); }\n" + ref
    return ref + "\ntheorem lm_shortcut : False := sorry\n"


def llm_solver(task: Task) -> str | None:
    from lemma.miners.llm_prover import OpenAICompatible, prove

    return prove(task, OpenAICompatible.from_env()).solution


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netuid", type=int, required=True)
    ap.add_argument("--network", default="test")
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--hotkey", required=True)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--window-blocks", type=int, default=100)
    ap.add_argument("--solver", choices=["reference", "llm", "cheat"], default="llm")
    ap.add_argument("--include-fixed", action="store_true", help="also schedule the public demo tasks")
    ap.add_argument("--spec-store", help="directory or URL of customer specs")
    ap.add_argument("--external-ip", help="publish ip:--port on chain so validators can reach the reveal server "
                                          "(requires --bind 0.0.0.0 and an open port)")
    a = ap.parse_args()

    chain = BittensorChain(a.netuid, a.network, a.wallet, a.hotkey)
    if a.external_ip:
        chain.serve_endpoint(a.external_ip, a.port)
        print(f"published reveal endpoint {a.external_ip}:{a.port} on chain", flush=True)
    solver = {"reference": reference_solution, "llm": llm_solver, "cheat": cheat_solver}[a.solver]
    fixed = load_pool() if a.include_fixed else []
    miner = Miner(chain, chain.wallet.hotkeypub.ss58_address, fixed, solver, a.window_blocks, load_templates())
    miner.spec_store = SpecStore(a.spec_store) if a.spec_store else None
    server = make_server(miner.store, a.bind, a.port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"reveal server on {a.bind}:{a.port}", flush=True)
    while True:
        try:
            committed = miner.step()
            if committed:
                print(f"committed {committed} at block {chain.block()}", flush=True)
        except Exception as e:   # RPC drop or rate limit: try again next poll
            print(f"retry after {type(e).__name__}: {str(e)[:200]}", flush=True)
        time.sleep(12)


if __name__ == "__main__":
    main()
