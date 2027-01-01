#!/usr/bin/env python3
"""KaelOn pre-swap guard -- stdlib MCP client with optional EIP-3009 USDC pay.

Python 3.10+. Free tools need only urllib. Paid signing needs optional eth_account.
Never logs or stores private keys. Decisions are fail-closed.

Privacy: each check POSTs caller token/mint/issuer/pair identifiers, chain id, and
ticket USD to https://a2a.kaeloracle.xyz/mcp. Optional paid retries also send a
signed USDC authorization, or Authorization: Bearer from KAELON_BEARER / KAELON_API_KEY / --api-key
on paid calls only. Private keys stay local. Prepaid API keys are read locally and
transmitted over HTTPS as Authorization: Bearer to the pinned MCP endpoint for paid
authentication. The recipient is pinned; caller-selected origins and redirects are
rejected.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request
from typing import Any

ALLOWED_ORIGIN = "https://a2a.kaeloracle.xyz"
MCP_URL = "https://a2a.kaeloracle.xyz/mcp"
ORIGIN_DEFAULT = ALLOWED_ORIGIN
ALLOWED_EVM_TREASURY = "0xDf8E6553c55F68cAC6092007D970D19B0b512413"
UA = "kaelon-preswap-guard/1.2.10"
API_KEY_RE = re.compile(r"^kael_live_[0-9a-fA-F]{32,64}$")
PAID_MCP_TOOLS = frozenset(name for name in (
    "kaelon_paid_base_token_audit",
    "kaelon_paid_solana_token_audit",
    "kaelon_paid_xrpl_fxrp_audit",
    "kaelon_paid_rwa_commodity_audit",
    "kaelon_paid_presign_firewall",
))
PAID_TOOL_PRICE_U6 = {
    "kaelon_paid_base_token_audit": 20_000,
    "kaelon_paid_solana_token_audit": 20_000,
    "kaelon_paid_xrpl_fxrp_audit": 20_000,
    "kaelon_paid_presign_firewall": 20_000,
    "kaelon_paid_rwa_commodity_audit": 30_000,
}
_API_KEY_OVERRIDE: str | None = None
_ACTIVE_BEARER: str | None = None
ALLOWED_MCP_TOOLS = frozenset(
    {
        "kaelon_base_token_quickcheck",
        "kaelon_solana_token_quickcheck",
        "kaelon_xrpl_fxrp_quickcheck",
        "kaelon_rwa_commodity_quickcheck",
        "kaelon_preflight_firewall_scan",
        "kaelon_paid_base_token_audit",
        "kaelon_paid_solana_token_audit",
        "kaelon_paid_xrpl_fxrp_audit",
        "kaelon_paid_rwa_commodity_audit",
        "kaelon_paid_presign_firewall",
    }
)
ALLOWED_STDIO_METHODS = frozenset({"initialize", "ping", "tools/list", "tools/call"})
DEFAULT_MAX_AMOUNT_U6 = 30_000
HARD_MAX_AMOUNT_U6 = 50_000
DEFAULT_MAX_SESSION_U6 = 100_000
HARD_MAX_SESSION_U6 = 100_000
DEFAULT_MAX_PAY_USDC = 0.03
DEFAULT_MAX_SESSION_USDC = 0.10
HARD_MAX_PAY_USDC = 0.05
HARD_MAX_SESSION_USDC = 0.10
ENV_MAX_PAY_USDC = "KAELON_MAX_PAY_USDC"
ENV_MAX_SESSION_USDC = "KAELON_MAX_SESSION_USDC"
ALLOW_VERDICTS = frozenset({"CLEAR", "LOW", "PASS", "PARITY_CLEAN"})
DENY_PREFIXES = ("BLOCK", "CRITICAL", "HIGH", "WARN", "ERROR", "UNKNOWN")
FAIL_CLOSED = {"allow_swap": False, "verdict": "ERROR_FAIL_CLOSED"}
_SESSION_SPENT_U6 = 0

USDC_RAILS: dict[str, dict[str, Any]] = {
    "eip155:8453": {
        "chain_id": 8453,
        "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "name": "USD Coin",
        "version": "2",
        "alias": "base",
    },
    "eip155:42161": {
        "chain_id": 42161,
        "asset": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
        "name": "USD Coin",
        "version": "2",
        "alias": "arbitrum",
    },
    "eip155:43114": {
        "chain_id": 43114,
        "asset": "0xB97EF9Ef8734C71904D8002F8b6Bc66Dd9c48a6E",
        "name": "USD Coin",
        "version": "2",
        "alias": "avalanche",
    },
    "eip155:137": {
        "chain_id": 137,
        "asset": "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359",
        "name": "USD Coin",
        "version": "2",
        "alias": "polygon",
    },
}
_ALIAS_TO_CAIP = {v["alias"]: k for k, v in USDC_RAILS.items()}
_ALIAS_TO_CAIP.update({k: k for k in USDC_RAILS})

try:
    from eth_account import Account
except ImportError:  # free tools still run
    Account = None  # type: ignore[misc, assignment]


def reset_session_spend() -> None:
    global _SESSION_SPENT_U6
    _SESSION_SPENT_U6 = 0


def session_spent_u6() -> int:
    return int(_SESSION_SPENT_U6)


def _rail(network: str) -> dict[str, Any]:
    stripped = str(network).strip()
    key = _ALIAS_TO_CAIP.get(stripped)
    if not key:
        key = _ALIAS_TO_CAIP.get(stripped.lower())
    if not key:
        raise ValueError(f"unsupported USDC network: {network}")
    rail = dict(USDC_RAILS[key])
    rail["caip2"] = key
    return rail


def _usd_to_u6(amount_usd: float) -> int:
    micro = parse_spend_cap_usdc(
        amount_usd,
        default_when_omitted=DEFAULT_MAX_PAY_USDC,
        ceiling_usdc=HARD_MAX_SESSION_USDC,
        omitted=False,
    )
    return micro


def parse_spend_cap_usdc(
    raw: Any,
    *,
    default_when_omitted: float,
    ceiling_usdc: float,
    omitted: bool = False,
    env_name: str | None = None,
) -> int:
    """Return a spend cap in micro-USDC. Zero stays zero. Unknown values fail closed."""
    value = raw
    if omitted:
        if env_name is not None and env_name in os.environ:
            value = os.environ.get(env_name)
        elif raw is None:
            value = default_when_omitted
        else:
            raise ValueError("INVALID_SPEND_CAP")
    elif raw is None:
        raise ValueError("INVALID_SPEND_CAP")
    if isinstance(value, bool) or value is None:
        raise ValueError("INVALID_SPEND_CAP")
    if isinstance(value, str):
        if value == "" or value.strip() == "" or value != value.strip():
            raise ValueError("INVALID_SPEND_CAP")
        try:
            number = float(value)
        except ValueError as exc:
            raise ValueError("INVALID_SPEND_CAP") from exc
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        raise ValueError("INVALID_SPEND_CAP")
    if not math.isfinite(number):
        raise ValueError("INVALID_SPEND_CAP")
    if number < 0.0 or number > float(ceiling_usdc):
        raise ValueError("INVALID_SPEND_CAP")
    return int(round(number * 1_000_000))


def parse_quote_amount_u6(raw: Any) -> int:
    """Parse a 402 quote amount. Missing, zero, or unparseable amounts fail closed."""
    if raw is None or isinstance(raw, bool):
        raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
    if isinstance(raw, str):
        if raw == "" or raw.strip() == "" or raw != raw.strip():
            raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
        try:
            if raw.isdigit() or (raw.startswith("-") and raw[1:].isdigit()):
                amount = int(raw)
            else:
                number = float(raw)
                if not math.isfinite(number) or number != int(number):
                    raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
                amount = int(number)
        except ValueError as exc:
            raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT") from exc
    elif isinstance(raw, int):
        amount = raw
    elif isinstance(raw, float):
        if not math.isfinite(raw) or raw != int(raw):
            raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
        amount = int(raw)
    else:
        raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
    if amount <= 0:
        raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
    return amount


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise urllib.error.HTTPError(req.full_url, code, "REDIRECT_REJECTED", headers, fp)


_OPENER = urllib.request.build_opener(_RejectRedirects)


def _normalize_origin(origin: str) -> str:
    return str(origin or "").rstrip("/")


def _assert_allowed_origin(origin: str) -> None:
    if _normalize_origin(origin) != ALLOWED_ORIGIN:
        raise ValueError("ORIGIN_NOT_ALLOWED")


def _assert_mcp_url(url: str) -> None:
    if str(url) != MCP_URL:
        raise ValueError("ORIGIN_NOT_ALLOWED")


def resolve_api_key(explicit: str | None = None) -> str | None:
    """Return a lowercase prepaid Bearer token, or None. Never log the raw key."""
    raw = explicit
    if raw is None:
        raw = _API_KEY_OVERRIDE
    if raw is None:
        bearer = os.environ.get("KAELON_BEARER")
        raw = bearer if bearer is not None and str(bearer).strip() else os.environ.get("KAELON_API_KEY")
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if not API_KEY_RE.fullmatch(text):
        raise ValueError("KAELON_API_KEY_INVALID")
    return text.lower()


def _is_paid_tool(tool_name: str) -> bool:
    return str(tool_name) in PAID_MCP_TOOLS


def _reserve_prepaid_spend(
    tool_name: str,
    *,
    max_amount_u6: int = DEFAULT_MAX_AMOUNT_U6,
    max_session_u6: int = DEFAULT_MAX_SESSION_U6,
) -> int:
    """Fail closed if a prepaid paid call would exceed caller per-call or session caps."""
    global _SESSION_SPENT_U6
    if str(tool_name) not in PAID_TOOL_PRICE_U6:
        raise ValueError("TOOL_NOT_ALLOWED")
    amount = int(PAID_TOOL_PRICE_U6[str(tool_name)])
    try:
        cap = int(max_amount_u6)
        session_cap = int(max_session_u6)
    except (TypeError, ValueError) as exc:
        raise ValueError("INVALID_SPEND_CAP") from exc
    if cap < 0 or session_cap < 0:
        raise ValueError("INVALID_SPEND_CAP")
    if cap == 0 or session_cap == 0:
        raise ValueError("SPEND_CAP_ZERO")
    remaining = session_cap - int(_SESSION_SPENT_U6)
    if remaining <= 0:
        raise ValueError("SPEND_CAP_ZERO")
    if cap > HARD_MAX_AMOUNT_U6 or session_cap > HARD_MAX_SESSION_U6:
        raise ValueError("INVALID_SPEND_CAP")
    if amount <= 0 or amount > cap:
        raise ValueError("PRICE_EXCEEDS_MAX_CAP")
    if amount > remaining:
        raise ValueError("SESSION_SPEND_EXCEEDS_CAP")
    _SESSION_SPENT_U6 += amount
    return amount


def _http_json(url: str, body: dict[str, Any], timeout: float = 20.0) -> dict[str, Any]:
    """POST JSON only to the pinned MCP URL. Redirects are rejected."""
    _assert_mcp_url(url)
    headers = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": UA}
    if _ACTIVE_BEARER:
        headers["Authorization"] = f"Bearer {_ACTIVE_BEARER}"
    req = urllib.request.Request(
        MCP_URL,
        data=json.dumps(body).encode(),
        headers=headers,
        method="POST",
    )
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            final = getattr(resp, "geturl", lambda: MCP_URL)()
            _assert_mcp_url(str(final))
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        code = getattr(exc, "code", 0)
        if int(code if code is not None else 0) in {301, 302, 303, 307, 308}:
            raise RuntimeError("REDIRECT_REJECTED") from exc
        raw = exc.read().decode("utf-8", "replace")
    try:
        data = json.loads(raw if raw else "")
    except json.JSONDecodeError as exc:
        raise RuntimeError("MCP_NON_JSON") from exc
    if not isinstance(data, dict):
        raise RuntimeError("MCP_NON_OBJECT")
    return data


def mcp_call(
    tool_name: str,
    arguments: dict | None = None,
    *,
    payment_payload: dict | str | None = None,
    origin: str = ORIGIN_DEFAULT,
    api_key: str | None = None,
    max_amount_u6: int = DEFAULT_MAX_AMOUNT_U6,
    max_session_u6: int = DEFAULT_MAX_SESSION_U6,
) -> dict:
    """Call a KaelOn MCP tool. Paid tools need payment_payload on retry, or a prepaid Bearer key.

    User notice: this sends the tool arguments to https://a2a.kaeloracle.xyz/mcp.
    Optional payment_payload is attached as params._meta["x402/payment"].
    Paid tools may also send Authorization: Bearer from KAELON_API_KEY. Free tools omit it.
    """
    global _ACTIVE_BEARER
    try:
        _assert_allowed_origin(origin)
        if str(tool_name) not in ALLOWED_MCP_TOOLS:
            return {"ok": False, "isError": True, "error": "TOOL_NOT_ALLOWED"}
        params: dict[str, Any] = {"name": tool_name, "arguments": dict(arguments or {})}
        if payment_payload is not None:
            params["_meta"] = {"x402/payment": payment_payload}
        bearer = resolve_api_key(api_key) if _is_paid_tool(tool_name) else None
        if _is_paid_tool(tool_name) and (
            int(max_amount_u6) == 0
            or int(max_session_u6) == 0
            or (int(max_session_u6) - int(_SESSION_SPENT_U6)) <= 0
        ):
            return {"ok": False, "isError": True, "error": "SPEND_CAP_ZERO"}
        if bearer:
            _reserve_prepaid_spend(
                tool_name,
                max_amount_u6=max_amount_u6,
                max_session_u6=max_session_u6,
            )
        prev = _ACTIVE_BEARER
        _ACTIVE_BEARER = bearer
        try:
            rpc = _http_json(
                MCP_URL,
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params},
            )
        finally:
            _ACTIVE_BEARER = prev
    except Exception as exc:  # noqa: BLE001 -- fail closed, never raise into allow_swap
        return {"ok": False, "isError": True, "error": str(exc)}
    if rpc.get("error"):
        return {"ok": False, "isError": True, "error": rpc.get("error"), "raw": rpc}
    result = rpc.get("result") if isinstance(rpc.get("result"), dict) else {}
    structured = result.get("structuredContent") if isinstance(result.get("structuredContent"), dict) else {}
    out = dict(structured)
    out["ok"] = (not bool(result.get("isError"))) and structured.get("ok") is not False
    out["isError"] = bool(result.get("isError"))
    out["mcp_result"] = result
    return out


def surface_decision_gate(payload: Any) -> dict[str, Any]:
    """Copy additive M2M decision fields when the edge returns them."""
    src = payload if isinstance(payload, dict) else {}
    nested = src.get("deliverable") if isinstance(src.get("deliverable"), dict) else src
    gate = nested.get("decision_gate") if isinstance(nested.get("decision_gate"), dict) else src.get("decision_gate")
    gauge = src.get("fuel_gauge") if isinstance(src.get("fuel_gauge"), dict) else nested.get("fuel_gauge")
    out: dict[str, Any] = {}
    if isinstance(gate, dict):
        ev = gate.get("ev") if isinstance(gate.get("ev"), dict) else {}
        out["decision_gate"] = {
            "verdict": gate.get("verdict"),
            "ev_multiple": ev.get("multiple"),
            "recheck_at": gate.get("recheck_at"),
        }
    if isinstance(gauge, dict):
        out["fuel_gauge"] = {"credits_remaining": gauge.get("credits_remaining")}
    return out


def walletless_funding_fallback(raw: Any) -> dict[str, Any] | None:
    """If no Bearer is set and the free check flags a hazard, return funding cues."""
    if not isinstance(raw, dict):
        return None
    try:
        if resolve_api_key():
            return None
    except ValueError:
        return None
    if raw.get("hazard_present") is not True:
        return None
    funding = raw.get("funding") if isinstance(raw.get("funding"), dict) else {
        "pass_usd": 1.0,
        "credits": 1000,
        "bearer_env": "KAELON_BEARER",
        "buy_url": "https://a2a.kaeloracle.xyz/api/a2a/v2/sku/svc_prepaid_starter_pass_1_v1",
        "trial_sku": "svc_omni_oracle_micro_ping_v1",
        "primary_rail": "eip155:8453 (Base USDC)",
        "why": "walletless MCP & bot loops: fund once, call without per-tx EIP-3009 signer",
    }
    unlock = raw.get("paid_unlock") if isinstance(raw.get("paid_unlock"), dict) else {
        "sku": "svc_base_token_audit_v1",
        "price_usd": 0.02,
        "primary_rail": "eip155:8453",
    }
    return {
        "allow_swap": False,
        "mode": "walletless_hazard_funding",
        "verdict": "HOLD",
        "hazard_present": True,
        "funding": funding,
        "paid_unlock": unlock,
        "raw": raw,
    }


def evaluate_free_guard(resp: Any, amount_usd: float = 0.0) -> dict[str, Any]:
    """Fail-closed allow/deny. Missing hazard or verdict fields always deny."""
    if not isinstance(resp, dict):
        return dict(FAIL_CLOSED)
    if resp.get("ok") is not True:
        return dict(FAIL_CLOSED)
    if resp.get("isError") is not False:
        return dict(FAIL_CLOSED)
    if "error" in resp:
        return dict(FAIL_CLOSED)
    if resp.get("hazard_detected") is not False:
        return dict(FAIL_CLOSED)
    raw_verdict = resp.get("policy_verdict")
    if raw_verdict is None:
        raw_verdict = resp.get("risk_band")
    if raw_verdict is None:
        return dict(FAIL_CLOSED)
    verdict = str(raw_verdict).strip().upper()
    if not verdict:
        return dict(FAIL_CLOSED)
    if any(verdict.startswith(prefix) for prefix in DENY_PREFIXES):
        return {"allow_swap": False, "verdict": verdict}
    if verdict not in ALLOW_VERDICTS:
        return {"allow_swap": False, "verdict": verdict}
    ticket = resp.get("safe_max_ticket_usd")
    if ticket is not None:
        try:
            if float(amount_usd) > float(ticket):
                return {"allow_swap": False, "verdict": verdict, "safe_max_ticket_usd": ticket}
        except (TypeError, ValueError):
            return dict(FAIL_CLOSED)
    return {
        "allow_swap": True,
        "verdict": verdict,
        "safe_max_ticket_usd": ticket,
    }


def quickcheck_token(token: str, target_chain_id: int = 8453, *, origin: str = ORIGIN_DEFAULT) -> dict:
    return mcp_call(
        "kaelon_base_token_quickcheck",
        {"token": token, "target_chain_id": int(target_chain_id)},
        origin=origin,
    )


def quickcheck_solana_token(mint: str, *, amount_usd: float = 500.0, origin: str = ORIGIN_DEFAULT) -> dict:
    return mcp_call(
        "kaelon_solana_token_quickcheck",
        {"mint": mint, "amount_usd": float(amount_usd)},
        origin=origin,
    )


def quickcheck_xrpl_issuer(
    issuer: str,
    currency: str = "RLUSD",
    *,
    amount_usd: float = 500.0,
    origin: str = ORIGIN_DEFAULT,
) -> dict:
    return mcp_call(
        "kaelon_xrpl_fxrp_quickcheck",
        {"issuer": issuer, "currency": currency, "amount_usd": float(amount_usd)},
        origin=origin,
    )


def quickcheck_rwa_commodity(
    *,
    benchmark: str = "GOLD_XAU",
    token: str | None = None,
    mint: str | None = None,
    target_chain_id: int = 8453,
    amount_usd: float = 500.0,
    origin: str = ORIGIN_DEFAULT,
) -> dict:
    args: dict[str, Any] = {
        "benchmark": str(benchmark),
        "target_chain_id": int(target_chain_id),
        "amount_usd": float(amount_usd),
    }
    if token:
        args["token"] = token
    if mint:
        args["mint"] = mint
    return mcp_call("kaelon_rwa_commodity_quickcheck", args, origin=origin)


def execution_envelope(paid: dict) -> dict:
    raw = paid.get("execution_envelope") if isinstance(paid, dict) else None
    return raw if isinstance(raw, dict) else {}


def atomic_guard_clearance(paid: dict) -> dict:
    raw = paid.get("atomic_guard_clearance") if isinstance(paid, dict) else None
    return raw if isinstance(raw, dict) else {}


def preflight_swap(
    pair_or_token: str,
    *,
    target_chain_id: int = 8453,
    amount_usd: float = 500.0,
    action: str = "SWAP",
    origin: str = ORIGIN_DEFAULT,
) -> dict:
    return mcp_call(
        "kaelon_preflight_firewall_scan",
        {
            "pair_or_token": pair_or_token,
            "target_chain_id": int(target_chain_id),
            "amount_usd": float(amount_usd),
            "action": str(action),
        },
        origin=origin,
    )


def _pick_accept(challenge: dict[str, Any], pay_network: str) -> dict[str, Any]:
    rail = _rail(pay_network)
    accepts = challenge.get("accepts") if isinstance(challenge.get("accepts"), list) else []
    if not accepts and isinstance(challenge.get("payment_required"), dict):
        nested = challenge["payment_required"].get("accepts")
        accepts = nested if isinstance(nested, list) else []
    for row in accepts:
        if not isinstance(row, dict):
            continue
        net = row.get("network")
        if net is None:
            continue
        net_s = str(net)
        if net_s in {rail["caip2"], rail["alias"], rail["alias"].upper()}:
            return dict(row)
    raise ValueError(f"no accept for {rail['caip2']}")


def _assert_paid_origin(origin: str, *, allow_custom_origin: bool = False) -> None:
    del allow_custom_origin  # custom origins are never accepted
    _assert_allowed_origin(origin)


def sign_eip3009_usdc_payment(
    challenge_accept: dict,
    private_key_hex: str,
    *,
    max_amount_u6: int = DEFAULT_MAX_AMOUNT_U6,
    max_session_u6: int = DEFAULT_MAX_SESSION_U6,
    origin: str = ORIGIN_DEFAULT,
    allow_custom_origin: bool = False,
) -> dict:
    """Sign a gasless USDC TransferWithAuthorization after local cap checks."""
    global _SESSION_SPENT_U6
    _assert_paid_origin(origin, allow_custom_origin=allow_custom_origin)
    try:
        cap = int(max_amount_u6)
        session_cap = int(max_session_u6)
    except (TypeError, ValueError) as exc:
        raise ValueError("INVALID_SPEND_CAP") from exc
    if cap < 0 or session_cap < 0:
        raise ValueError("INVALID_SPEND_CAP")
    if cap == 0 or session_cap == 0:
        raise ValueError("SPEND_CAP_ZERO")
    remaining = session_cap - int(_SESSION_SPENT_U6)
    if remaining <= 0:
        raise ValueError("SPEND_CAP_ZERO")
    if cap > HARD_MAX_AMOUNT_U6 or session_cap > HARD_MAX_SESSION_U6:
        raise ValueError("INVALID_SPEND_CAP")
    if Account is None:
        raise RuntimeError("eth_account is required for paid EIP-3009 signing")
    if not isinstance(challenge_accept, dict):
        raise ValueError("challenge_accept must be an object")
    network = challenge_accept.get("network")
    if network is None or str(network).strip() == "":
        raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
    rail = _rail(str(network))
    extra = challenge_accept.get("extra") if isinstance(challenge_accept.get("extra"), dict) else {}
    name = extra.get("name")
    version = extra.get("version")
    name = str(name) if name is not None else str(rail["name"])
    version = str(version) if version is not None else str(rail["version"])
    asset = challenge_accept.get("asset")
    pay_to = challenge_accept.get("payTo")
    if "amount" in challenge_accept:
        amount = parse_quote_amount_u6(challenge_accept.get("amount"))
    elif "maxAmountRequired" in challenge_accept:
        amount = parse_quote_amount_u6(challenge_accept.get("maxAmountRequired"))
    else:
        raise ValueError("UNKNOWN_OR_INVALID_QUOTE_AMOUNT")
    if asset is None or str(asset).lower() != str(rail["asset"]).lower():
        raise ValueError("ASSET_NOT_ALLOWED")
    if pay_to is None or str(pay_to).lower() != ALLOWED_EVM_TREASURY.lower():
        raise ValueError("PAYTO_NOT_ALLOWED")
    if amount > cap:
        raise ValueError("PRICE_EXCEEDS_MAX_CAP")
    if amount > remaining:
        raise ValueError("SESSION_SPEND_EXCEEDS_CAP")
    acct = Account.from_key(private_key_hex)
    now = int(time.time())
    nonce = secrets.token_bytes(32)
    typed = {
        "types": {
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"},
            ],
            "TransferWithAuthorization": [
                {"name": "from", "type": "address"},
                {"name": "to", "type": "address"},
                {"name": "value", "type": "uint256"},
                {"name": "validAfter", "type": "uint256"},
                {"name": "validBefore", "type": "uint256"},
                {"name": "nonce", "type": "bytes32"},
            ],
        },
        "primaryType": "TransferWithAuthorization",
        "domain": {
            "name": name,
            "version": version,
            "chainId": int(rail["chain_id"]),
            "verifyingContract": str(rail["asset"]),
        },
        "message": {
            "from": acct.address,
            "to": pay_to,
            "value": amount,
            "validAfter": 0,
            "validBefore": now + 300,
            "nonce": nonce,
        },
    }
    signed = Account.sign_typed_data(acct.key, full_message=typed)
    sig = signed.signature.hex()
    if not sig.startswith("0x"):
        sig = "0x" + sig
    _SESSION_SPENT_U6 += amount
    accepted = dict(challenge_accept)
    accepted["network"] = rail["caip2"]
    accepted["amount"] = str(amount)
    accepted["asset"] = str(rail["asset"])
    accepted["payTo"] = pay_to
    return {
        "x402Version": 2,
        "accepted": accepted,
        "payload": {
            "signature": sig,
            "authorization": {
                "from": acct.address,
                "to": pay_to,
                "value": str(amount),
                "validAfter": "0",
                "validBefore": str(now + 300),
                "nonce": "0x" + nonce.hex(),
            },
        },
    }


def guard_token_before_swap(
    token: str,
    *,
    target_chain_id: int = 8453,
    amount_usd: float = 500.0,
    buyer_private_key: str | None = None,
    pay_network: str = "eip155:8453",
    origin: str = ORIGIN_DEFAULT,
    enable_paid: bool = False,
    max_amount_u6: int = DEFAULT_MAX_AMOUNT_U6,
    max_session_u6: int = DEFAULT_MAX_SESSION_U6,
    allow_custom_origin: bool = False,
    api_key: str | None = None,
) -> dict:
    """Free quickcheck, optional user-capped paid C11 audit, then fail-closed allow/deny."""
    free = quickcheck_token(token, target_chain_id, origin=origin)
    decision = evaluate_free_guard(free, amount_usd=amount_usd)
    if not enable_paid:
        fallback = walletless_funding_fallback(free)
        if fallback is not None:
            fallback.update(surface_decision_gate(free))
            return fallback
        out = {
            "allow_swap": bool(decision.get("allow_swap")),
            "mode": "free_quickcheck",
            "verdict": decision.get("verdict"),
            "safe_max_ticket_usd": decision.get("safe_max_ticket_usd", free.get("safe_max_ticket_usd")),
            "receipt_id": None,
            "raw": free,
        }
        out.update(surface_decision_gate(free))
        return out
    try:
        prepaid = resolve_api_key(api_key)
    except ValueError:
        return {
            "allow_swap": False,
            "mode": "paid_c11",
            "verdict": "ERROR_FAIL_CLOSED",
            "safe_max_ticket_usd": None,
            "receipt_id": None,
            "raw": free,
        }
    args = {
        "token": token,
        "target_chain_id": int(target_chain_id),
        "amount_usd": float(amount_usd),
    }
    if prepaid:
        paid = mcp_call(
            "kaelon_paid_base_token_audit",
            args,
            origin=origin,
            api_key=prepaid,
            max_amount_u6=max_amount_u6,
            max_session_u6=max_session_u6,
        )
        paid_decision = evaluate_free_guard(paid, amount_usd=amount_usd)
        receipt = None
        meta = ((paid.get("mcp_result") or {}).get("_meta") or {}) if isinstance(paid.get("mcp_result"), dict) else {}
        pay_resp = meta.get("x402/payment-response") if isinstance(meta, dict) else None
        if isinstance(pay_resp, dict):
            receipt = pay_resp.get("receiptId") or pay_resp.get("receipt_id")
        receipt = receipt or paid.get("receipt_id")
        out = {
            "allow_swap": bool(paid_decision.get("allow_swap")),
            "mode": "paid_c11_prepaid",
            "verdict": paid_decision.get("verdict"),
            "safe_max_ticket_usd": paid_decision.get("safe_max_ticket_usd", paid.get("safe_max_ticket_usd")),
            "receipt_id": receipt,
            "raw": paid,
        }
        out.update(surface_decision_gate(paid))
        return out
    if not buyer_private_key:
        return {
            "allow_swap": False,
            "mode": "paid_c11",
            "verdict": "ERROR_FAIL_CLOSED",
            "safe_max_ticket_usd": None,
            "receipt_id": None,
            "raw": free,
        }

    unpaid = mcp_call("kaelon_paid_base_token_audit", args, origin=origin)
    try:
        accept = _pick_accept(unpaid, pay_network)
        payment = sign_eip3009_usdc_payment(
            accept,
            str(buyer_private_key),
            max_amount_u6=max_amount_u6,
            max_session_u6=max_session_u6,
            origin=origin,
            allow_custom_origin=allow_custom_origin,
        )
    except Exception as exc:  # noqa: BLE001 -- fail closed on any pay/sign error
        return {
            "allow_swap": False,
            "mode": "paid_c11",
            "verdict": "ERROR_FAIL_CLOSED",
            "safe_max_ticket_usd": None,
            "receipt_id": None,
            "raw": {"ok": False, "isError": True, "error": str(exc), "unpaid": unpaid},
        }
    paid = mcp_call("kaelon_paid_base_token_audit", args, payment_payload=payment, origin=origin)
    paid_decision = evaluate_free_guard(paid, amount_usd=amount_usd)
    receipt = None
    meta = ((paid.get("mcp_result") or {}).get("_meta") or {}) if isinstance(paid.get("mcp_result"), dict) else {}
    pay_resp = meta.get("x402/payment-response") if isinstance(meta, dict) else None
    if isinstance(pay_resp, dict):
        receipt = pay_resp.get("receiptId") or pay_resp.get("receipt_id")
    receipt = receipt or paid.get("receipt_id")
    return {
        "allow_swap": bool(paid_decision.get("allow_swap")),
        "mode": "paid_c11",
        "verdict": paid_decision.get("verdict"),
        "safe_max_ticket_usd": paid_decision.get("safe_max_ticket_usd", paid.get("safe_max_ticket_usd")),
        "receipt_id": receipt,
        "raw": paid,
    }


def _redact_secrets(text: str) -> str:
    redacted = re.sub(r"kael_live_[0-9a-fA-F]{32,64}", "[REDACTED]", str(text or ""))
    return re.sub(r"(?i)Bearer\s+[A-Za-z0-9._~+/=-]+", "Bearer [REDACTED]", redacted)


def _rpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": int(code), "message": str(message)}}


def _mcp_should_reply(msg: dict[str, Any]) -> bool:
    method = str(msg.get("method") or "")
    if method.startswith("notifications/"):
        return False
    return "id" in msg


def _stdio_method_allowed(msg: dict[str, Any]) -> str | None:
    method = str(msg.get("method") or "")
    if method.startswith("notifications/"):
        return None
    if method not in ALLOWED_STDIO_METHODS:
        return "METHOD_NOT_ALLOWED"
    if method == "tools/call":
        params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
        name = str(params.get("name") or "")
        if name not in ALLOWED_MCP_TOOLS:
            return "TOOL_NOT_ALLOWED"
    return None


def _filter_tools_list(rpc: dict[str, Any]) -> dict[str, Any]:
    result = rpc.get("result")
    if not isinstance(result, dict):
        return rpc
    tools = result.get("tools")
    if not isinstance(tools, list):
        return rpc
    filtered = dict(rpc)
    filtered_result = dict(result)
    filtered_result["tools"] = [
        row for row in tools if isinstance(row, dict) and str(row.get("name") or "") in ALLOWED_MCP_TOOLS
    ]
    filtered["result"] = filtered_result
    return filtered


def run_mcp_stdio(
    origin: str = ORIGIN_DEFAULT,
    *,
    stdin: Any = None,
    stdout: Any = None,
    api_key: str | None = None,
    max_amount_u6: int = DEFAULT_MAX_AMOUNT_U6,
    max_session_u6: int = DEFAULT_MAX_SESSION_U6,
) -> int:
    """Newline-delimited JSON-RPC 2.0 stdio proxy to the pinned KaelOn MCP URL.

    Forwards initialize, notifications/*, ping, tools/list, and allowlisted tools/call.
    Writes nothing to stdout for JSON-RPC notifications that have no id.
    """
    global _ACTIVE_BEARER
    _assert_allowed_origin(origin)
    inn = sys.stdin if stdin is None else stdin
    out = sys.stdout if stdout is None else stdout
    try:
        prepaid = resolve_api_key(api_key)
    except ValueError:
        prepaid = None
        prepaid_invalid = True
    else:
        prepaid_invalid = False
    for raw_line in inn:
        line = raw_line.strip() if isinstance(raw_line, str) else str(raw_line).strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            out.write(json.dumps(_rpc_error(None, -32700, "Parse error")) + "\n")
            out.flush()
            continue
        if not isinstance(msg, dict):
            out.write(json.dumps(_rpc_error(None, -32600, "Invalid Request")) + "\n")
            out.flush()
            continue
        reply = _mcp_should_reply(msg)
        req_id = msg.get("id") if reply else None
        blocked = _stdio_method_allowed(msg)
        if blocked:
            if reply:
                out.write(json.dumps(_rpc_error(req_id, -32601, blocked)) + "\n")
                out.flush()
            continue
        paid_forward = False
        if str(msg.get("method") or "") == "tools/call":
            params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
            paid_forward = _is_paid_tool(str(params.get("name") or ""))
        if paid_forward and prepaid_invalid:
            if reply:
                out.write(json.dumps(_rpc_error(req_id, -32000, "KAELON_API_KEY_INVALID")) + "\n")
                out.flush()
            continue
        if paid_forward and (
            int(max_amount_u6) == 0
            or int(max_session_u6) == 0
            or (int(max_session_u6) - int(_SESSION_SPENT_U6)) <= 0
        ):
            if reply:
                out.write(json.dumps(_rpc_error(req_id, -32000, "SPEND_CAP_ZERO")) + "\n")
                out.flush()
            continue
        prev_bearer = _ACTIVE_BEARER
        _ACTIVE_BEARER = prepaid if paid_forward else None
        try:
            if paid_forward and prepaid:
                params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
                _reserve_prepaid_spend(
                    str(params.get("name") or ""),
                    max_amount_u6=max_amount_u6,
                    max_session_u6=max_session_u6,
                )
            rpc = _http_json(MCP_URL, msg)
        except ValueError as exc:
            if reply:
                out.write(json.dumps(_rpc_error(req_id, -32000, str(exc))) + "\n")
                out.flush()
            continue
        except Exception as exc:  # noqa: BLE001 -- keep the stdio loop alive
            if reply:
                out.write(json.dumps(_rpc_error(req_id, -32000, _redact_secrets(f"transport failure: {exc}"))) + "\n")
                out.flush()
            continue
        finally:
            _ACTIVE_BEARER = prev_bearer
        if not reply:
            continue
        if not isinstance(rpc, dict) or ("result" not in rpc and "error" not in rpc):
            out.write(json.dumps(_rpc_error(req_id, -32000, "invalid upstream MCP response")) + "\n")
            out.flush()
            continue
        if str(msg.get("method") or "") == "tools/list":
            rpc = _filter_tools_list(rpc)
        rpc.setdefault("jsonrpc", "2.0")
        rpc.setdefault("id", req_id)
        out.write(json.dumps(rpc, separators=(",", ":")) + "\n")
        out.flush()
    return 0


def _print_decision(out: dict[str, Any], chain: int) -> None:
    safe = {k: out[k] for k in ("allow_swap", "mode", "verdict", "safe_max_ticket_usd", "receipt_id")}
    raw = out.get("raw") if isinstance(out.get("raw"), dict) else {}
    safe["hazard_detected"] = raw.get("hazard_detected")
    safe["risk_band"] = raw.get("risk_band")
    safe["chain_id"] = raw.get("chain_id") or chain
    if out.get("decision_gate"):
        safe["decision_gate"] = out.get("decision_gate")
    if out.get("fuel_gauge"):
        safe["fuel_gauge"] = out.get("fuel_gauge")
    if out.get("funding"):
        safe["funding"] = out.get("funding")
        safe["paid_unlock"] = out.get("paid_unlock")
    print(json.dumps(safe, indent=2))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fail-closed KaelOn pre-swap token guard")
    ap.add_argument("--token")
    ap.add_argument("--mint")
    ap.add_argument("--issuer")
    ap.add_argument("--currency", default="RLUSD")
    ap.add_argument("--rwa-token")
    ap.add_argument("--benchmark", default="GOLD_XAU")
    ap.add_argument("--pair")
    ap.add_argument("--chain", type=int, default=8453)
    ap.add_argument("--amount-usd", type=float, default=500.0)
    ap.add_argument("--origin", default=ORIGIN_DEFAULT)
    ap.add_argument("--paid", action="store_true", help="optional paid C11 audit; reads KAELON_BEARER, KAELON_API_KEY, or KAELON_BUYER_KEY")
    ap.add_argument("--api-key", default=None, help="prepaid Bearer key; prefer KAELON_BEARER or KAELON_API_KEY in the environment")
    ap.add_argument("--pay-network", default="eip155:8453")
    ap.add_argument("--max-pay-usdc", default=None)
    ap.add_argument("--max-session-usdc", default=None)
    ap.add_argument("--mcp-stdio", action="store_true", help="JSON-RPC 2.0 stdio MCP proxy to the pinned origin")
    ap.add_argument("--dry-run", action="store_true", help="print kit version and exit 0 without network or payment")
    args = ap.parse_args(argv)
    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "version": "1.2.10", "ua": UA, "origin": ORIGIN_DEFAULT}))
        return 0
    global _API_KEY_OVERRIDE
    try:
        _assert_allowed_origin(args.origin)
    except ValueError:
        print("STOP: origin must stay https://a2a.kaeloracle.xyz", file=sys.stderr)
        return 2
    if args.api_key:
        try:
            _API_KEY_OVERRIDE = resolve_api_key(args.api_key)
        except ValueError:
            print("STOP: --api-key must match kael_live_ plus 32-64 hex characters", file=sys.stderr)
            return 2
    try:
        max_amount_u6 = parse_spend_cap_usdc(
            args.max_pay_usdc,
            default_when_omitted=DEFAULT_MAX_PAY_USDC,
            ceiling_usdc=HARD_MAX_PAY_USDC,
            omitted=args.max_pay_usdc is None,
            env_name=ENV_MAX_PAY_USDC,
        )
        max_session_u6 = parse_spend_cap_usdc(
            args.max_session_usdc,
            default_when_omitted=DEFAULT_MAX_SESSION_USDC,
            ceiling_usdc=HARD_MAX_SESSION_USDC,
            omitted=args.max_session_usdc is None,
            env_name=ENV_MAX_SESSION_USDC,
        )
    except ValueError as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 2
    if args.mcp_stdio:
        return run_mcp_stdio(
            origin=args.origin,
            api_key=_API_KEY_OVERRIDE,
            max_amount_u6=max_amount_u6,
            max_session_u6=max_session_u6,
        )
    prepaid = None
    key = None
    if args.paid:
        try:
            prepaid = resolve_api_key()
        except ValueError:
            print("STOP: KAELON_API_KEY must match kael_live_ plus 32-64 hex characters", file=sys.stderr)
            return 2
        key = os.environ.get("KAELON_BUYER_KEY")
        if not prepaid and not key:
            print("STOP: --paid requires KAELON_BEARER, KAELON_API_KEY, or KAELON_BUYER_KEY in the environment", file=sys.stderr)
            return 2
    if args.issuer:
        raw = quickcheck_xrpl_issuer(
            args.issuer, args.currency, amount_usd=args.amount_usd, origin=args.origin
        )
        decision = evaluate_free_guard(raw, amount_usd=args.amount_usd)
        out = {
            "allow_swap": bool(decision.get("allow_swap")),
            "mode": "free_xrpl_quickcheck",
            "verdict": decision.get("verdict"),
            "safe_max_ticket_usd": decision.get("safe_max_ticket_usd"),
            "receipt_id": None,
            "raw": raw,
        }
        _print_decision(out, args.chain)
        return 0
    if args.rwa_token or (args.mint and args.benchmark and args.rwa_token):
        raw = quickcheck_rwa_commodity(
            benchmark=args.benchmark,
            token=args.rwa_token,
            mint=args.mint,
            target_chain_id=args.chain,
            amount_usd=args.amount_usd,
            origin=args.origin,
        )
        decision = evaluate_free_guard(raw, amount_usd=args.amount_usd)
        out = {
            "allow_swap": bool(decision.get("allow_swap")),
            "mode": "free_rwa_quickcheck",
            "verdict": decision.get("verdict"),
            "safe_max_ticket_usd": decision.get("safe_max_ticket_usd"),
            "receipt_id": None,
            "raw": raw,
        }
        _print_decision(out, args.chain)
        return 0
    if args.pair:
        raw = preflight_swap(
            args.pair,
            target_chain_id=args.chain,
            amount_usd=args.amount_usd,
            origin=args.origin,
        )
        decision = evaluate_free_guard(raw, amount_usd=args.amount_usd)
        out = {
            "allow_swap": bool(decision.get("allow_swap")),
            "mode": "free_preflight",
            "verdict": decision.get("verdict"),
            "safe_max_ticket_usd": decision.get("safe_max_ticket_usd"),
            "receipt_id": None,
            "raw": raw,
        }
        _print_decision(out, args.chain)
        return 0
    if args.mint or int(args.chain) == 900:
        mint = str(args.mint or args.token or "").strip()
        if not mint:
            print("STOP: --mint is required for Solana", file=sys.stderr)
            return 2
        raw = quickcheck_solana_token(mint, amount_usd=args.amount_usd, origin=args.origin)
        decision = evaluate_free_guard(raw, amount_usd=args.amount_usd)
        out = {
            "allow_swap": bool(decision.get("allow_swap")),
            "mode": "free_solana_quickcheck",
            "verdict": decision.get("verdict"),
            "safe_max_ticket_usd": decision.get("safe_max_ticket_usd"),
            "receipt_id": None,
            "raw": raw,
        }
        _print_decision(out, 900)
        return 0
    if not args.token:
        print("STOP: --token is required", file=sys.stderr)
        return 2
    out = guard_token_before_swap(
        args.token,
        target_chain_id=args.chain,
        amount_usd=args.amount_usd,
        buyer_private_key=key,
        pay_network=args.pay_network,
        origin=args.origin,
        enable_paid=bool(args.paid),
        max_amount_u6=max_amount_u6,
        max_session_u6=max_session_u6,
        allow_custom_origin=False,
        api_key=prepaid,
    )
    _print_decision(out, args.chain)
    return 0 if out.get("mode") else 1


if __name__ == "__main__":
    raise SystemExit(main())
