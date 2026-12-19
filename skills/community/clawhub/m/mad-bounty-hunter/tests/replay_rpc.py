#!/usr/bin/env python3
"""Replay RPC: serves the captured Base fixtures over HTTP so the CLI can be exercised
end to end without touching mainnet.

This is a TEST FIXTURE, not a node. It answers only the calls the hunter makes, and only
for bounty 43 at block 69375006 (state Open) — the block the fixtures were read at.
Run:  python3 tests/replay_rpc.py 8545
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
FX = os.path.join(HERE, "fixtures")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import hunter  # noqa: E402

META = json.load(open(os.path.join(FX, "chain_meta.json")))
GET_BOUNTY = open(os.path.join(FX, "getbounty43_open.hex")).read().strip()
POSTED = json.load(open(os.path.join(FX, "posted_log.json")))
SIGNERS = open(os.path.join(FX, "panel43_signers.hex")).read().strip()
PANEL_CONFIG = open(os.path.join(FX, "panel43_config.hex")).read().strip()
VAULT = "0xaf54d6c67e3a7cba78e1b3b706ecee23c3f8bdb8"
PANEL = "0xab132ed224dea155959a9b057fae88d658f02493"
HEAD = META["open_block"]
TS = META["open_block_ts"]
GAS_PRICE = META["open_block_gas_price"]
ETH_USD = META["open_block_eth_usd"]
USDC = hunter.USDC_LC
CORE = hunter.CORE_V2_LC
ADAPTERS = {PANEL: True, "0xc1eff85c6b05a8d7ed77333ff9cca75831f1c69f": False, "0xf736f27742389ecfe219a46009680394cfc5e2a1": False}

def word(n: int) -> str:
    return format(n, "x").rjust(64, "0")

def addr_word(a: str) -> str:
    return a.lower().replace("0x", "").rjust(64, "0")

def eth_call(to: str, data: str):
    to = to.lower()
    s = data[:10]
    arg = data[10:]
    if to == CORE:
        if s == hunter.sel("getBounty(uint256)"): return GET_BOUNTY
        if s == hunter.sel("usdc()"): return "0x" + addr_word(USDC)
        if s == hunter.sel("feeBpsOf(uint256)"): return "0x" + word(500)
        if s == hunter.sel("mad()"): return "0x" + addr_word(hunter.MAD)
    if to == USDC and s == hunter.sel("balanceOf(address)"):
        holder = "0x" + arg[24:64].lower()
        return "0x" + word(2_500_000 if holder == VAULT else 10_000_000)
    if to in ADAPTERS:
        if s == hunter.sel("core()"): return "0x" + addr_word(CORE)
        if s == hunter.sel("isConfigured(uint256)"): return "0x" + word(1 if ADAPTERS[to] else 0)
        if s == hunter.sel("threshold(uint256)") and to == PANEL: return "0x" + word(1)
        if s == hunter.sel("signersOf(uint256)") and to == PANEL: return SIGNERS
        if s == hunter.sel("config(uint256)") and to == PANEL: return PANEL_CONFIG
    if to == hunter.ETH_USD_FEED.lower() and s == hunter.sel("latestRoundData()"):
        return "0x" + word(1) + word(ETH_USD) + word(TS - 102) + word(TS - 102) + word(1)
    return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
        method, params = body["method"], body.get("params", [])
        res, err = None, None
        try:
            if method == "eth_chainId": res = hex(8453)
            elif method == "eth_blockNumber": res = hex(HEAD)
            elif method == "eth_getBlockByNumber": res = {"number": hex(HEAD), "timestamp": hex(TS)}
            elif method == "eth_gasPrice": res = hex(GAS_PRICE)
            elif method == "eth_call": res = eth_call(params[0]["to"], params[0]["data"])
            elif method == "eth_getCode": res = "0x" + "60" * 100 if params[0].lower() in ADAPTERS else "0x"
            elif method == "eth_getLogs":
                f, t = int(params[0]["fromBlock"], 16), int(params[0]["toBlock"], 16)
                bid = int(params[0]["topics"][1], 16)
                res = [POSTED] if bid == 43 and f <= int(POSTED["blockNumber"], 16) <= t else []
            else: err = {"code": -32601, "message": f"replay: {method} not served"}
        except Exception as e:  # noqa: BLE001
            err = {"code": -32000, "message": str(e)}
        if err is None and res is None:
            err = {"code": -32000, "message": "replay: no fixture for this call"}
        out = {"jsonrpc": "2.0", "id": body.get("id")}
        out["error" if err else "result"] = err or res
        raw = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8545
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
