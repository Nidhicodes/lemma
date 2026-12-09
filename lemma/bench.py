"""Run the LLM prover over the task pool and report solve rate, tokens and cost by tier.

    python -m lemma.bench

Uses the LEMMA_LLM_* settings. For a dollar figure, set the model's list prices in USD per
million tokens: LEMMA_LLM_PRICE_IN and LEMMA_LLM_PRICE_OUT. Writes work/bench_<model>_<time>.json.
"""
from __future__ import annotations

import json
import os
import time

from lemma.miners.llm_prover import LOG_DIR, OpenAICompatible, prove
from lemma.tasks import tier, window_pool


def _price(name: str) -> float | None:
    v = os.environ.get(name)
    return float(v) if v else None


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["lean", "rust"], help="only tasks in this language")
    ap.add_argument("--tier", choices=["easy", "medium", "hard"], help="only tasks in this tier")
    args = ap.parse_args()
    model = OpenAICompatible.from_env()
    price_in, price_out = _price("LEMMA_LLM_PRICE_IN"), _price("LEMMA_LLM_PRICE_OUT")
    stamp = int(time.time())
    log = LOG_DIR / f"prover_bench_{model.model.replace('/', '_')}_{stamp}.jsonl"
    rows = []
    pool = [t for t in window_pool(str(stamp))
            if (args.lang is None or t.lang == args.lang) and (args.tier is None or tier(t) == args.tier)]
    for task in sorted(pool, key=lambda t: (t.difficulty, t.task_id)):
        p0, c0, start = model.prompt_tokens, model.completion_tokens, time.monotonic()
        r = prove(task, model, log_path=log)
        row = {
            "task": task.task_id, "tier": tier(task), "solved": r.solved, "attempts": len(r.attempts),
            "seconds": round(time.monotonic() - start, 1),
            "prompt_tokens": model.prompt_tokens - p0, "completion_tokens": model.completion_tokens - c0,
        }
        if price_in is not None and price_out is not None:
            row["usd"] = round((row["prompt_tokens"] * price_in + row["completion_tokens"] * price_out) / 1e6, 4)
        rows.append(row)
        if r.rate_limited:
            print("stopping the benchmark: the model's rate-limit quota is used up", flush=True)
            break
        cost = f"  ${row['usd']}" if "usd" in row else ""
        print(f"{row['tier']:<7}{task.task_id:<22}{'SOLVED' if r.solved else 'failed':<8}"
              f"{row['attempts']} attempt(s)  {row['seconds']}s  "
              f"{row['prompt_tokens'] + row['completion_tokens']} tokens{cost}", flush=True)

    print(f"\n{model.model}")
    for t in ("easy", "medium", "hard"):
        sub = [r for r in rows if r["tier"] == t]
        if sub:
            print(f"  {t:<7} solved {sum(r['solved'] for r in sub)} of {len(sub)}")
    solved = [r for r in rows if r["solved"]]
    if solved:
        tok = sum(r["prompt_tokens"] + r["completion_tokens"] for r in rows) / len(solved)
        line = f"  tokens per solved task (all attempts, all tasks): {tok:,.0f}"
        if all("usd" in r for r in rows):
            line += f"; cost per solved task ${sum(r['usd'] for r in rows) / len(solved):.4f}"
        print(line)
    out = LOG_DIR / f"bench_{model.model.replace('/', '_')}_{stamp}.json"
    out.write_text(json.dumps({"model": model.model, "results": rows}, indent=2))
    print(f"results: {out}\nlog: {log}")


if __name__ == "__main__":
    main()
