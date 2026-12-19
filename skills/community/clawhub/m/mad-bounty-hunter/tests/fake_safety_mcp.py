"""A minimal stdio MCP server that answers madb_check_bounty_safety the way the real
@mad-bounty/mcp 2.0.4 server does. Test-only: no network, no key, no chain.

Modes via env FAKE_SAFETY_MODE:
  ok         -> coreVersion 2, safe true, bounty.id = requested id
  v1         -> coreVersion 1 (the old v1-only bug) — must be refused by the hunter
  unsafe     -> coreVersion 2, safe false with a DANGER warning
  wrong_id   -> coreVersion 2, safe true, but bounty.id of another bounty
  error      -> JSON-RPC error
"""
import json
import os
import sys

MODE = os.environ.get("FAKE_SAFETY_MODE", "ok")


def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def reply(req_id, payload):
    send({"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(payload)}]}})


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                                                       "serverInfo": {"name": "madbounty-fake", "version": "test"}}})
    elif method == "tools/call":
        args = (msg.get("params") or {}).get("arguments") or {}
        bid = args.get("id")
        if MODE == "error":
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32000, "message": "boom"}})
            continue
        if MODE == "v1":
            reply(mid, {"id": str(bid), "safe": False, "coreVersion": 1, "warnings": [{"severity": "DANGER", "code": "NOT_FOUND", "message": "v1 only"}], "bounty": {"id": str(bid), "state": "None"}})
        elif MODE == "unsafe":
            reply(mid, {"id": str(bid), "safe": False, "coreVersion": 2, "warnings": [{"severity": "DANGER", "code": "NOT_OPEN", "message": "not open"}], "bounty": {"id": str(bid), "state": "Claimed"}})
        elif MODE == "wrong_id":
            reply(mid, {"id": str(bid), "safe": True, "coreVersion": 2, "warnings": [], "bounty": {"id": str(int(str(bid)) + 1), "state": "Open"}, "verifierKind": "adapter"})
        else:
            reply(mid, {"id": str(bid), "safe": True, "coreVersion": 2, "core_version": "v2", "warnings": [{"severity": "INFO", "code": "VERIFIER_EOA", "message": "info"}], "bounty": {"id": str(bid), "state": "Open", "reward": "2500000", "deposit": "250000", "feeBps": "500"}, "verifierKind": "adapter"})
    elif mid is not None:
        send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "Method not found"}})
