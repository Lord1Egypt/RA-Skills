#!/usr/bin/env python3
"""
multi-exchange-portfolio — read-only account aggregation across venues.

Balances, derivative positions, and cross-exchange USD totals for Binance,
Bybit, OKX, and Hyperliquid via ccxt. STRICTLY READ-ONLY: only fetch_balance
and fetch_positions (plus public tickers for pricing) are ever called.

Design rules (mirrors the suite README):
  * explicit literal EXCHANGE_CLASSES map — no dynamic attribute access
  * service takes injected exchange objects; CLI wires real ones from env
  * one dead/unconfigured venue yields an error row, never an aborted run
  * valuation is best-effort: unpriced assets are listed, degraded flagged
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import ccxt

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

STABLES = {"USDT", "USDC", "USD", "DAI"}

EXCHANGE_CLASSES: dict[str, Callable[..., Any]] = {
    "binance": ccxt.binance,
    "bybit": ccxt.bybit,
    "okx": ccxt.okx,
    "hyperliquid": ccxt.hyperliquid,
}

# env var names per exchange; all REQUIRED keys must be present to activate
EXCHANGE_ENV: dict[str, dict[str, str]] = {
    "binance": {"apiKey": "BINANCE_API_KEY", "secret": "BINANCE_API_SECRET"},
    "bybit": {"apiKey": "BYBIT_API_KEY", "secret": "BYBIT_API_SECRET"},
    "okx": {"apiKey": "OKX_API_KEY", "secret": "OKX_API_SECRET", "password": "OKX_API_PASSPHRASE"},
    "hyperliquid": {"privateKey": "HYPERLIQUID_PRIVATE_KEY", "walletAddress": "HYPERLIQUID_WALLET_ADDRESS"},
}
OPTIONAL_ENV = {"hyperliquid": {"walletAddress"}}


def fnum(value: Any) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if f != f or f in (float("inf"), float("-inf")) else f


def load_credentials(env: dict[str, str] | None = None) -> dict[str, dict[str, Any]]:
    """Build per-exchange ccxt configs from environment variables.

    An exchange is included only when its required credential vars are all
    present. Keys should be read-only and withdrawal-disabled — this tool
    never calls anything but balance/position endpoints, but scoping is
    defense in depth.
    """
    env = dict(os.environ if env is None else env)
    creds: dict[str, dict[str, Any]] = {}
    for eid, spec in EXCHANGE_ENV.items():
        required = {k: v for k, v in spec.items() if k not in OPTIONAL_ENV.get(eid, set())}
        if not all(env.get(v) for v in required.values()):
            continue
        cfg: dict[str, Any] = {"enableRateLimit": True, "options": {"defaultType": "spot"}}
        for cfg_key, env_key in spec.items():
            if env.get(env_key):
                cfg[cfg_key] = env[env_key]
        creds[eid] = cfg
    return creds


class PortfolioService:
    def __init__(self, exchanges: dict[str, Any], pricer: Any | None = None):
        self.exchanges = dict(exchanges)
        self.pricer = pricer  # explicit injection; build_service wires the default
        self._px_cache: dict[str, float | None] = {}

    @staticmethod
    def _row(op: str, exchange: str) -> dict[str, Any]:
        return {
            "op": op,
            "exchange": exchange,
            "ts": datetime.now(tz=UTC).isoformat(timespec="seconds"),
            "data": None,
            "error": None,
        }

    def balances(self, eid: str) -> dict[str, Any]:
        row = self._row("balances", eid)
        ex = self.exchanges.get(eid)
        if ex is None:
            row["error"] = "not configured (missing credentials)"
            return row
        try:
            raw = ex.fetch_balance() or {}
            assets = []
            for code, v in raw.items():
                if code == "timestamp" or not isinstance(v, dict):
                    continue
                free, used, total = fnum(v.get("free")), fnum(v.get("used")), fnum(v.get("total"))
                if total is None:
                    total = (free or 0.0) + (used or 0.0)
                if total == 0:
                    continue
                assets.append({"code": code, "free": free, "used": used, "total": total})
            row["data"] = {"assets": assets}
        except Exception as exc:  # isolation: a dead venue must not abort the sweep
            row["error"] = f"{type(exc).__name__}: {exc}"
        return row

    def positions(self, eid: str) -> dict[str, Any]:
        row = self._row("positions", eid)
        ex = self.exchanges.get(eid)
        if ex is None:
            row["error"] = "not configured (missing credentials)"
            return row
        try:
            raw = ex.fetch_positions() or []
            out = []
            for p in raw:
                if not isinstance(p, dict):
                    continue
                contracts = fnum(p.get("contracts"))
                if not contracts:  # None or 0 — flat
                    continue
                notional = fnum(p.get("notional"))
                if notional is None:
                    size = fnum(p.get("contractSize")) or 1.0
                    mark = fnum(p.get("markPrice"))
                    notional = contracts * size * mark if mark else None
                out.append(
                    {
                        "symbol": p.get("symbol"),
                        "side": p.get("side"),
                        "contracts": contracts,
                        "notional_usd": notional,
                        "entry_price": fnum(p.get("entryPrice")),
                        "mark_price": fnum(p.get("markPrice")),
                        "uPnl": fnum(p.get("unrealizedPnl")),
                        "leverage": fnum(p.get("leverage")),
                    }
                )
            row["data"] = out
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        return row

    def _price_usd(self, code: str) -> float | None:
        if self.pricer is None:
            return None  # no pricing source -> report everything as unpriced, never half-price
        if code in STABLES:
            return 1.0
        if code in self._px_cache:
            return self._px_cache[code]
        price = None
        if self.pricer is not None:
            try:
                price = fnum((self.pricer.fetch_ticker(f"{code}/USDT") or {}).get("last"))
            except Exception as exc:
                logger.debug("pricing %s failed: %s", code, exc)
        self._px_cache[code] = price
        return price

    def snapshot(self, eids: list[str]) -> dict[str, Any]:
        exchange_rows = []
        asset_totals: dict[str, float] = {}
        positions_all: list[dict[str, Any]] = []
        unpriced: list[str] = []
        degraded = self.pricer is None

        for eid in eids:
            b, pos = self.balances(eid), self.positions(eid)
            error = b["error"] or pos["error"]
            row: dict[str, Any] = {"exchange": eid, "error": error, "assets": 0, "positions": 0}
            if b["data"]:
                priced, failed = [], False
                for a in b["data"]["assets"]:
                    px = self._price_usd(a["code"])
                    if px is None:
                        unpriced.append(a["code"])
                        failed = True
                    priced.append(
                        {
                            "code": a["code"],
                            "amount": a["total"],
                            "price_usd": px,
                            "value_usd": None if px is None else round(a["total"] * px, 2),
                        }
                    )
                    if px is not None:
                        asset_totals[a["code"]] = asset_totals.get(a["code"], 0.0) + a["total"] * px
                row["assets"], row["asset_detail"] = len(priced), priced
                degraded = degraded or failed
            if pos["data"] is not None:
                row["positions"] = len(pos["data"])
                positions_all.extend(dict(x, exchange=eid) for x in pos["data"])
            exchange_rows.append(row)

        total = None if self.pricer is None else round(sum(asset_totals.values()), 2)
        return {
            "op": "snapshot",
            "ts": datetime.now(tz=UTC).isoformat(timespec="seconds"),
            "degraded": bool(degraded),
            "exchanges": exchange_rows,
            "summary": {
                "total_assets_usd": total,
                "asset_totals_usd": {k: round(v, 2) for k, v in asset_totals.items()},
                "positions": positions_all,
                "unpriced_assets": sorted(set(unpriced)),
            },
        }


def build_service(creds: dict[str, dict[str, Any]], no_price: bool = False) -> PortfolioService:
    exchanges = {eid: cls(creds[eid]) for eid, cls in EXCHANGE_CLASSES.items() if eid in creds}
    pricer = None if no_price else (exchanges.get("binance") or next(iter(exchanges.values()), None))
    return PortfolioService(exchanges, pricer=pricer)


def render_table(snap: dict[str, Any]) -> str:
    lines = [f"Portfolio snapshot {snap['ts']}{' [DEGRADED]' if snap['degraded'] else ''}"]
    for r in snap["exchanges"]:
        if r["error"]:
            lines.append(f"  {r['exchange']:<12} ERROR: {r['error']}")
        else:
            lines.append(f"  {r['exchange']:<12} assets={r['assets']}  positions={r['positions']}")
    s = snap["summary"]
    total = s["total_assets_usd"]
    lines.append(f"  total_assets_usd: {total if total is not None else '(unpriced)'}")
    for p in s["positions"]:
        lines.append(
            f"  position {p['exchange']:<12} {p['symbol']:<18} {p['side']} "
            f"notional={p['notional_usd']} uPnL={p['uPnl']}"
        )
    if s["unpriced_assets"]:
        lines.append(f"  unpriced: {', '.join(s['unpriced_assets'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="portfolio.py", description="Read-only cross-exchange portfolio view.")
    parser.add_argument("op", choices=["balances", "positions", "snapshot"])
    parser.add_argument("-x", "--exchange", action="append", dest="exchanges", metavar="ID")
    parser.add_argument("-o", "--output", choices=["json", "table"], default="table")
    parser.add_argument("--no-price", action="store_true", help="skip USD valuation (no ticker calls)")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    creds = load_credentials()
    if not creds:
        print("No exchange credentials found in environment. See SKILL.md env var list.", file=sys.stderr)
        return 2

    requested = [e.lower() for e in (args.exchanges or list(EXCHANGE_CLASSES))]
    unknown = [e for e in requested if e not in EXCHANGE_CLASSES]
    if unknown:
        print(f"Unknown exchange(s): {', '.join(unknown)} (supported: {', '.join(EXCHANGE_CLASSES)})", file=sys.stderr)
        return 2

    svc = build_service(creds, no_price=args.no_price)
    if args.op == "balances":
        payload: dict[str, Any] = {"results": [svc.balances(e) for e in requested]}
    elif args.op == "positions":
        payload = {"results": [svc.positions(e) for e in requested]}
    else:
        payload = {"meta": {"op": "snapshot", "exchanges": requested}, **svc.snapshot(requested)}

    if args.output == "json":
        print(json.dumps(payload, indent=2, default=str))
    elif args.op == "snapshot":
        print(render_table(payload))
    else:
        for r in payload["results"]:
            print(f"{r['exchange']} {r['op']}: {r['error'] or json.dumps(r['data'], default=str)[:200]}")
    rows = payload.get("results", []) if "results" in payload else payload["exchanges"]
    return 1 if any(r.get("error") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
