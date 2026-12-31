#!/usr/bin/env python3
"""
hyperliquid-vault-scout — public due-diligence on any Hyperliquid wallet,
vault, or HIP-3 builder dex.

Paste an address you found on the HL leaderboard/explorer and get the
copy-trading due-diligence picture: open positions & leverage, spot holdings,
30-day trade activity, account role (is it a vault? an agent-managed
sub-account?), and raw vault metadata. `dexs` maps the builder-deployed
(HIP-3) ecosystem instead.

Notes from live reconnaissance (2026-12-29):
  * HL has NO working public vault-discovery endpoint (`vaultSummaries`
    returns [] despite existing) — this skill is deliberately address-first.
  * All requests are public POST /info types: no keys, no signatures.
  * stdlib only; injectable `fetch` for hermetic tests (suite convention).
  * Addresses are strictly validated (^0x + 40 hex) before any request.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

API_URL = "https://api.hyperliquid.xyz/info"
ADDR_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")
ACTIVITY_WINDOW_DAYS = 30


def fnum(value: Any) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if f != f or f in (float("inf"), float("-inf")) else f


def post_info(payload: dict, timeout: float = 20.0) -> Any:
    req = urllib.request.Request(
        API_URL, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https host)
        return json.loads(resp.read().decode())


def _iso(ms: Any) -> str | None:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=UTC).isoformat(timespec="seconds")
    except (TypeError, ValueError, OSError):
        return None


def fetch_public(f: Callable[[dict], Any], payload: dict) -> tuple[Any, str | None]:
    """Per-request isolation: returns (data, error)."""
    try:
        return f(payload), None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"


# ── wallet profiling ───────────────────────────────────────────────────
def profile_wallet(f: Callable[[dict], Any], address: str, now: datetime) -> dict[str, Any]:
    out: dict[str, Any] = {"address": address, "errors": {}}

    ch, err = fetch_public(f, {"type": "clearinghouseState", "user": address})
    if err:
        out["errors"]["clearinghouseState"] = err
        ch = {}
    ch = ch or {}
    positions = []
    total_notional = 0.0
    for ap in ch.get("assetPositions") or []:
        p = ap.get("position") or {}
        szi = fnum(p.get("szi"))
        if not szi:
            continue
        notional = fnum(p.get("positionValue"))
        if notional is None and szi is not None:
            notional = abs(szi) * (fnum(p.get("markPx")) or 0.0)
        total_notional += abs(notional or 0.0)
        positions.append(
            {
                "coin": p.get("coin"),
                "side": "long" if szi > 0 else "short",
                "size": szi,
                "notional_usd": None if notional is None else round(notional, 2),
                "entry_px": fnum(p.get("entryPx")),
                "uPnl": fnum(p.get("unrealizedPnl")),
                "leverage": (p.get("leverage") or {}).get("value"),
                "liq_px": fnum(p.get("liquidationPx")),
            }
        )
    margin = ch.get("marginSummary") or {}
    out["perps"] = {
        "account_value_usd": fnum(margin.get("accountValue")),
        "total_margin_used_usd": fnum(margin.get("totalMarginUsed")),
        "withdrawable_usd": fnum(ch.get("withdrawable")),
        "n_positions": len(positions),
        "gross_notional_usd": round(total_notional, 2),
        "positions": sorted(positions, key=lambda x: -abs(x["notional_usd"] or 0.0)),
    }

    spot, err = fetch_public(f, {"type": "spotClearinghouseState", "user": address})
    if err:
        out["errors"]["spotClearinghouseState"] = err
    balances = (
        [
            {"coin": b.get("coin"), "total": fnum(b.get("total")), "hold": fnum(b.get("hold"))}
            for b in (spot or {}).get("balances") or []
            if fnum(b.get("total"))
        ]
        if isinstance(spot, dict)
        else []
    )
    out["spot"] = {"n_balances": len(balances), "balances": balances}

    fills, err = fetch_public(f, {"type": "userFills", "user": address, "aggregateByTime": True})
    if err:
        out["errors"]["userFills"] = err
    fills = fills if isinstance(fills, list) else []
    cutoff = now - timedelta(days=ACTIVITY_WINDOW_DAYS)
    recent = []
    for fill in fills:
        ts = fill.get("time")
        try:
            when = datetime.fromtimestamp(int(ts) / 1000, tz=UTC)
        except (TypeError, ValueError, OSError):
            continue
        if when >= cutoff:
            recent.append(fill)
    out["activity"] = {
        "window_days": ACTIVITY_WINDOW_DAYS,
        "n_trades": len(recent),
        "unique_coins": sorted({r.get("coin") for r in recent if r.get("coin")}),
        "last_fill": _iso(fills[0]["time"]) if fills and fills[0].get("time") else None,
        "recent_fills": [
            {
                "time": _iso(r.get("time")),
                "coin": r.get("coin"),
                "side": "buy" if r.get("side") == "B" else "sell",
                "px": fnum(r.get("px")),
                "sz": fnum(r.get("sz")),
                "dir": r.get("dir"),
            }
            for r in fills[:10]
        ],
    }

    role, err = fetch_public(f, {"type": "userRole", "user": address})
    if err:
        out["errors"]["userRole"] = err
    role = role or {}
    out["identity"] = {
        # HL answers {} for plain wallets; only None when the lookup itself failed
        "user_type": role.get("userType") or ("default" if not err else None),
        "is_vault": role.get("userType") == "vault",
        "n_sub_accounts": len(role.get("subAccounts") or []),
        "n_extra_agents": len(role.get("extraAgents") or []),
    }
    return out


def scout_vault(f: Callable[[dict], Any], address: str, now: datetime) -> dict[str, Any]:
    details, err = fetch_public(f, {"type": "vaultDetails", "user": address})
    if err and "422" in err:
        # live-probed 2026-12-29: HL answers 422 (not {}) for non-vault addresses —
        # that is an ordinary "not a vault" result, not a transport failure
        details, err = {}, None
    profile = profile_wallet(f, address, now)
    if err:
        profile["errors"]["vaultDetails"] = err
    if not details or (isinstance(details, dict) and not details):
        profile["vault"] = None
        profile["verdict_hint"] = "no vault metadata — this address is not (or no longer) a public vault"
    else:
        profile["vault"] = details
        profile["verdict_hint"] = "vault account: profile reflects the VAULT positions (depositor funds)"
    return profile


def map_dexs(f: Callable[[dict], Any]) -> dict[str, Any]:
    data, err = fetch_public(f, {"type": "perpDexs"})
    if err:
        return {"error": err, "dexs": []}
    dexs = []
    for d in data or []:  # response starts with a null slot
        if not isinstance(d, dict):
            continue
        caps = d.get("assetToStreamingOiCap") or []
        dexs.append(
            {
                "name": d.get("name"),
                "full_name": d.get("fullName"),
                "deployer": d.get("deployer"),
                "fee_recipient": d.get("feeRecipient"),
                "n_assets": len(caps),
                "total_oi_cap_usd": round(sum(fnum(v) or 0.0 for _, v in caps), 2),
            }
        )
    return {"dexs": dexs}


# ── CLI ────────────────────────────────────────────────────────────────
def _fmt(v: float | None, suffix: str = "") -> str:
    return "-" if v is None else f"{v:,.4g}{suffix}"


def render_profile(prof: dict[str, Any]) -> str:
    ident, perps = prof["identity"], prof["perps"]
    lines = [
        f"Wallet {prof['address'][:10]}…  [{ident['user_type'] or 'unknown'}]"
        + ("  VAULT" if ident["is_vault"] else ""),
        f"  value=${_fmt(perps['account_value_usd'])}  positions={perps['n_positions']}  "
        f"gross notional=${_fmt(perps['gross_notional_usd'])}  agents={ident['n_extra_agents']}",
    ]
    for p in perps["positions"][:8]:
        lines.append(
            f"    {p['coin']:<16}{p['side']:<6} ${_fmt(p['notional_usd']):>10}  "
            f"lev={_fmt(p['leverage'], 'x')}  uPnL={_fmt(p['uPnl'])}"
        )
    act = prof["activity"]
    lines.append(
        f"  {act['window_days']}d activity: {act['n_trades']} trades across "
        f"{len(act['unique_coins'])} coins; last fill {act['last_fill'] or 'never/older'}"
    )
    spot = prof["spot"]
    if spot["n_balances"]:
        top = ", ".join(f"{b['coin']}:{_fmt(b['total'])}" for b in spot["balances"][:5])
        lines.append(f"  spot: {spot['n_balances']} balances ({top})")
    if prof["errors"]:
        lines.append(f"  partial: {'; '.join(prof['errors'])}")
    if prof.get("verdict_hint"):
        lines.append(f"  note: {prof['verdict_hint']}")
    return "\n".join(lines)


def render_dexs(data: dict[str, Any]) -> str:
    if data.get("error"):
        return f"ERROR: {data['error']}"
    lines = [f"HIP-3 builder dexes: {len(data['dexs'])}"]
    for d in data["dexs"]:
        lines.append(
            f"  {d['name']:<10} {d['full_name'] or '':<16} assets={d['n_assets']:>3}  "
            f"OI cap ${_fmt(d['total_oi_cap_usd'])}  deployer {str(d['deployer'])[:10]}…"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None, fetch: Callable[[dict], Any] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="vault_scout.py",
        description="Due-diligence scout for Hyperliquid wallets, vaults, and HIP-3 builder dexes (public, keyless).",
    )
    parser.add_argument("cmd", choices=["wallet", "vault", "dexs"])
    parser.add_argument("address", nargs="?", help="0x address for wallet/vault")
    parser.add_argument("-o", "--output", choices=["json", "table"], default="table")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    fetch = fetch or post_info
    now = datetime.now(tz=UTC)

    if args.cmd != "dexs":
        if not args.address or not ADDR_RE.match(args.address):
            print("wallet/vault require a valid 0x… Hyperliquid address", file=sys.stderr)
            return 2
        prof = (
            scout_vault(fetch, args.address, now) if args.cmd == "vault" else profile_wallet(fetch, args.address, now)
        )
        payload = {"meta": {"cmd": args.cmd, "ts": now.isoformat(timespec="seconds")}, **prof}
        code = 1 if payload.get("errors") and not payload.get("perps", {}).get("account_value_usd") else 0
    else:
        payload = {"meta": {"cmd": "dexs", "ts": now.isoformat(timespec="seconds")}, **map_dexs(fetch)}
        code = 1 if payload.get("error") else 0

    if args.output == "json":
        print(json.dumps(payload, indent=2))
    elif args.cmd == "dexs":
        print(render_dexs(payload))
    else:
        print(render_profile(payload))
    return code


if __name__ == "__main__":
    sys.exit(main())
