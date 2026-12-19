"""Test double for BaseReader that replays the captured real chain fixtures.

Fixtures were read from Base mainnet (chain 8453) via https://base-rpc.publicnode.com on
2026-12-18 and describe bounty id 43 at block 69375006 (state Open). See
tests/fixtures/README.md for the exact calls. Nothing here talks to the network.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
FX = os.path.join(HERE, "fixtures")

import hunter  # noqa: E402
from hunter import BaseReader  # noqa: E402

META = json.load(open(os.path.join(FX, "chain_meta.json")))
GET_BOUNTY_OPEN = open(os.path.join(FX, "getbounty43_open.hex")).read().strip()
POSTED_LOG = json.load(open(os.path.join(FX, "posted_log.json")))
SIGNERS = open(os.path.join(FX, "panel43_signers.hex")).read().strip()
PANEL_CONFIG = open(os.path.join(FX, "panel43_config.hex")).read().strip()
VAULT = "0xaf54d6c67e3a7cba78e1b3b706ecee23c3f8bdb8"
PANEL = "0xab132ed224dea155959a9b057fae88d658f02493"


class FakeReader(BaseReader):
    """Same public methods as BaseReader; every answer comes from a fixture or an override."""

    def __init__(self, *, chain_id: int = 8453, head_block: int = 69375006, head_ts: int = 1797065376,
                 vault_balance: int = 2_500_000, fee_bps: int = 500, gas_price: int = 6_000_000,
                 eth_usd: float = 1459.3485, eth_usd_updated: int = 1797064274,
                 verifier_kind: str | None = None, verifier_configured: bool = True,
                 threshold: int | None = 1, worker_balance: int = 10_000_000,
                 state_hex: str | None = None, posted_hash: str | None = None,
                 usdc: str = hunter.USDC_LC):
        super().__init__("http://fake.invalid")
        self._chain_id = chain_id
        self._head = {"number": head_block, "timestamp": head_ts}
        self._vault_balance = vault_balance
        self._fee_bps = fee_bps
        self._gas_price = gas_price
        self._eth_usd = eth_usd
        self._eth_usd_updated = eth_usd_updated
        self._verifier_kind = verifier_kind
        self._verifier_configured = verifier_configured
        self._threshold = threshold
        self._worker_balance = worker_balance
        self._state_hex = state_hex or GET_BOUNTY_OPEN
        self._posted_hash = posted_hash
        self._usdc = usdc

    def chain_id(self) -> int:
        return self._chain_id

    def head_block(self) -> dict:
        return dict(self._head)

    def get_bounty(self, bid: int, block: str = "latest") -> dict:
        return hunter.decode_get_bounty(self._state_hex)

    def token_balance(self, token: str, holder: str) -> int:
        if holder.lower() == VAULT:
            return self._vault_balance
        return self._worker_balance

    def fee_bps_of(self, bid: int) -> int:
        return self._fee_bps

    def usdc(self) -> str:
        return self._usdc

    def eth_usd(self) -> dict:
        return {"usd_per_eth": self._eth_usd, "updated_at": self._eth_usd_updated}

    def gas_price_wei(self) -> int:
        return self._gas_price

    def posted_log(self, bid: int, from_block: int, to_block: int, chunk: int = 50_000) -> dict:
        lg = dict(POSTED_LOG)
        out = hunter.decode_posted_log(lg)
        if self._posted_hash:
            out["specHash"] = self._posted_hash
        return out

    def verifier_config(self, verifier: str, bid: int) -> dict:
        if self._verifier_kind is not None:
            return {"kind": self._verifier_kind, "configured": self._verifier_configured,
                    "signers": None, "threshold": self._threshold}
        if verifier.lower() != PANEL:
            return {"kind": "eoa", "configured": True, "signers": None, "threshold": None}
        return {"kind": "adapter", "configured": self._verifier_configured,
                "signers": hunter.decode_address_array(SIGNERS), "threshold": self._threshold}


def load_feed(name: str) -> dict:
    with open(os.path.join(FX, name), "r", encoding="utf-8") as f:
        return json.load(f)
