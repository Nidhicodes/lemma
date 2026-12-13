"""The chain operations Lemma needs, behind a small interface.

On-chain commit-reveal: a miner publishes `lemma1|<task_id>|<commitment>` as its hotkey
commitment. The chain records the block, so every validator sees the same commit order.
The miner then serves the solution and salt over HTTP for validators to fetch.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

PREFIX = "lemma1"


@dataclass(frozen=True)
class ChainCommit:
    hotkey: str
    uid: int
    task_id: str
    commitment: str
    block: int


@dataclass(frozen=True)
class MinerInfo:
    uid: int
    hotkey: str
    endpoint: str | None   # "ip:port" from the metagraph, if served


def encode_commit(task_id: str, commitment: str) -> str:
    return f"{PREFIX}|{task_id}|{commitment}"


def decode_commit(text: str | None) -> tuple[str, str] | None:
    if not text:
        return None
    parts = text.split("|")
    if len(parts) != 3 or parts[0] != PREFIX or len(parts[2]) != 64:
        return None
    return parts[1], parts[2]


class Chain(Protocol):
    def block(self) -> int: ...
    def block_hash(self, number: int) -> str: ...
    def miners(self) -> list[MinerInfo]: ...
    def commits(self, block: int | None = None) -> list[ChainCommit]: ...
    def publish_commit(self, task_id: str, commitment: str) -> None: ...
    def set_weights(self, weights: dict[int, float]) -> None: ...
    def commitment_of(self, hotkey: str, block: int | None = None) -> str | None: ...
    def owner_hotkey(self) -> str: ...


class BittensorChain:
    """Chain adapter on the bittensor v11 SDK. Hotkey-signed calls only: no coldkey password needed."""

    def __init__(self, netuid: int, network: str, wallet: str, hotkey: str):
        import bittensor as bt

        self.bt = bt
        self.netuid = netuid
        self.network = network
        self.wallet = bt.Wallet(wallet, hotkey)
        self.wallet_name = wallet
        self.hotkey_name = hotkey
        self.sub = bt.Subtensor(network)

    def block(self) -> int:
        return self.sub.block

    def block_hash(self, number: int) -> str:
        return self.sub.block_info(number).hash

    def miners(self) -> list[MinerInfo]:
        m = self.sub.subnets.metagraph(self.netuid, commitments=False)
        return [MinerInfo(n.uid, n.hotkey, n.axon) for n in m.neurons]

    def commits(self, block: int | None = None) -> list[ChainCommit]:
        """Each hotkey's commitment as of `block` (latest if None)."""
        out = []
        for row in self.sub.identity.commitments(self.netuid, block=block):
            decoded = decode_commit(row.get("commitment"))
            if decoded is None or row.get("uid") is None:
                continue
            out.append(ChainCommit(row["hotkey"], row["uid"], decoded[0], decoded[1], int(row["block"])))
        return out

    def publish_commit(self, task_id: str, commitment: str) -> None:
        self.publish_raw(encode_commit(task_id, commitment))

    def publish_raw(self, text: str) -> None:
        from bittensor.intents.commitments import commitment_info

        info, _ = commitment_info(text)
        call = self.bt.calls.Commitments.set_commitment(self.netuid, info)
        self.sub.submit_call(call, self.wallet, signer="hotkey")

    def commitment_of(self, hotkey: str, block: int | None = None) -> str | None:
        for row in self.sub.identity.commitments(self.netuid, block=block):
            if row.get("hotkey") == hotkey:
                return row.get("commitment")
        return None

    def owner_hotkey(self) -> str:
        return self.sub.subnets.metagraph(self.netuid, commitments=False).owner_hotkey

    def dequeue_spec(self, task_id: str) -> bool:
        """Drop a solved customer spec from the on-chain queue. Only the owner hotkey can."""
        from lemma.intake import decode_queue, encode_queue

        owner = self.owner_hotkey()
        if self.wallet.hotkeypub.ss58_address != owner:
            return False
        queue = decode_queue(self.commitment_of(owner))
        kept = [d for d in queue if not task_id.startswith(f"cust_{d[:12]}")]
        if kept == queue:
            return False
        self.publish_raw(encode_queue(kept))
        return True

    def serve_endpoint(self, ip: str, port: int) -> None:
        self.sub.execute(self.bt.ServeAxon(netuid=self.netuid, ip=ip, port=port), self.wallet)

    def set_weights(self, weights: dict[int, float]) -> None:
        self.bt.set_weights(
            self.netuid, weights, wallet=self.wallet_name, hotkey=self.hotkey_name, network=self.network,
        )
