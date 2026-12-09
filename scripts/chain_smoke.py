"""Live check of the chain writes Lemma relies on, signed by a registered hotkey.

    python scripts/chain_smoke.py --netuid 695 --wallet lemma --hotkey owner

Publishes a throwaway `lemma1|chain_smoke_test|...` commitment and reads it back.
"""
from __future__ import annotations

import argparse
import time

from lemma.chain import BittensorChain


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netuid", type=int, required=True)
    ap.add_argument("--network", default="test")
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--hotkey", required=True)
    a = ap.parse_args()
    c = BittensorChain(a.netuid, a.network, a.wallet, a.hotkey)
    try:
        c.publish_commit("chain_smoke_test", "ab" * 32)
        print("publish OK at block", c.block(), flush=True)
    except Exception as e:
        print("publish FAILED", type(e).__name__, str(e)[:900])
        return
    for _ in range(8):
        got = [x for x in c.commits() if x.task_id == "chain_smoke_test"]
        if got:
            print("read back:", got)
            return
        time.sleep(12)
    print("not visible after ~96 s")


if __name__ == "__main__":
    main()
