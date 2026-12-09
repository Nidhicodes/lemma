"""Register miner hotkeys on a subnet once the registration price falls below a cap.

    python scripts/register_when_cheap.py --netuid 695 --wallet lemma-ops --hotkeys m1,m2,m3 --max-tao 0.01

Registers each hotkey that is not yet registered, one at a time, re-reading the price before
each and stopping as soon as it is above the cap or the balance would not cover it.
Exit codes: 0 all registered, 3 waiting for a lower price, 1 error.
"""
from __future__ import annotations

import argparse
import sys

import bittensor as bt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netuid", type=int, required=True)
    ap.add_argument("--network", default="test")
    ap.add_argument("--wallet", required=True)
    ap.add_argument("--hotkeys", required=True)
    ap.add_argument("--max-tao", type=float, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    s = bt.Subtensor(a.network)
    registered = {n.hotkey for n in s.subnets.metagraph(a.netuid, commitments=False).neurons}
    pending = []
    for name in a.hotkeys.split(","):
        w = bt.Wallet(a.wallet, name)
        ss58 = w.hotkeypub.ss58_address
        if ss58 in registered:
            print(f"{name} already registered")
        else:
            pending.append((name, w, ss58))
    for name, w, ss58 in pending:
        price = float(s.subnets.burn(a.netuid).tao)
        balance = float(s.balances.balance(w.coldkeypub.ss58_address).tao)
        if price > a.max_tao:
            print(f"waiting: price {price:.6f} TAO above cap {a.max_tao}; {name} not registered")
            return 3
        if balance < price + 0.001:
            print(f"error: balance {balance:.6f} TAO cannot cover {price:.6f}")
            return 1
        if a.dry_run:
            print(f"dry run: would register {name} ({ss58}) at {price:.6f} TAO")
            continue
        r = s.execute(bt.BurnedRegister(netuid=a.netuid, hotkey_ss58=ss58), w)
        print(f"registered {name} ({ss58}) at ~{price:.6f} TAO: {r.message} {r.extrinsic_id}")
    uids = {n.hotkey: n.uid for n in s.subnets.metagraph(a.netuid, commitments=False).neurons}
    print("uids:", {name: uids.get(bt.Wallet(a.wallet, name).hotkeypub.ss58_address) for name in a.hotkeys.split(",")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
