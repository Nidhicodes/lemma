"""Run the LLM prover over the whole task pool and report solve rate by tier.

    python -m lemma.bench            # uses LEMMA_LLM_* settings, writes work/bench_<model>_<time>.json
"""
from __future__ import annotations

import json
import time

from lemma.miners.llm_prover import LOG_DIR, OpenAICompatible, prove
from lemma.tasks import load_pool, tier


def main() -> None:
    model = OpenAICompatible.from_env()
    stamp = int(time.time())
    log = LOG_DIR / f"prover_bench_{model.model.replace('/', '_')}_{stamp}.jsonl"
    rows = []
    for task in sorted(load_pool(), key=lambda t: t.difficulty):
        start = time.monotonic()
        r = prove(task, model, log_path=log)
        rows.append({
            "task": task.task_id, "tier": tier(task), "solved": r.solved,
            "attempts": len(r.attempts), "seconds": round(time.monotonic() - start, 1),
        })
        print(f"{tier(task):<7}{task.task_id:<20}{'SOLVED' if r.solved else 'failed':<8}"
              f"{len(r.attempts)} attempt(s)  {rows[-1]['seconds']}s", flush=True)
    solved = sum(r["solved"] for r in rows)
    print(f"\n{model.model}: solved {solved} of {len(rows)} tasks")
    out = LOG_DIR / f"bench_{model.model.replace('/', '_')}_{stamp}.json"
    out.write_text(json.dumps({"model": model.model, "results": rows}, indent=2))
    print(f"results: {out}\nlog: {log}")


if __name__ == "__main__":
    main()
