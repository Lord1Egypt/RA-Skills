#!/usr/bin/env python3
"""
trading-risk-rails — pre-trade risk validation with a persistent daily ledger.

Checks a proposed order (or a binance-signal-engine trade-plan JSON) against
your risk config: notional caps, % of account, leverage ceiling, venue/quote
allowlists, shorts block, per-symbol cooldown, daily order limit, and a daily
loss circuit breaker. Exit code IS the verdict: 0 = ALLOW, 1 = DENY, 2 = usage.

Design notes (suite conventions):
  * stdlib only — no network access of any kind; the "External Endpoints"
    section of SKILL.md is empty on purpose
  * RiskEngine takes (config, state, now) injected -> fully unit-testable
  * state persists in a JSON file (default ~/.trading-risk-rails/state.json)
  * future execution skills vendor THIS module and call RiskEngine.check()
    in-process (skills cannot call skills; copying is the suite's integration
    mechanism, see PROJECT-STATE.md convention D2)
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_STATE_PATH = Path.home() / ".trading-risk-rails" / "state.json"


@dataclass
class RiskConfig:
    account_balance_usd: float = 10_000.0
    max_notional_per_trade_usd: float = 1_000.0
    max_position_pct_of_account: float = 10.0
    max_leverage: float = 1.0
    max_orders_per_day: int = 20
    max_daily_loss_usd: float = 200.0
    max_open_positions: int = 5
    cooldown_hours_per_symbol: float = 4.0
    allowed_venues: list[str] = field(default_factory=lambda: ["binance", "hyperliquid", "bybit", "okx"])
    allowed_quote_assets: list[str] = field(default_factory=lambda: ["USDT", "USDC"])
    block_shorts: bool = False

    @classmethod
    def load(cls, path: str | None) -> tuple[RiskConfig, str]:
        """Returns (config, source_note). No path / missing file -> defaults."""
        if not path:
            return cls(), "built-in defaults (no --config given)"
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(f"risk config not found: {path}")
        data = json.loads(p.read_text())
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        skipped = sorted(set(data) - set(known))
        cfg = cls(**known)
        note = f"{path}" + (f" (ignored unknown keys: {', '.join(skipped)})" if skipped else "")
        return cfg, note


def _default_state(now: datetime) -> dict[str, Any]:
    return {
        "date": now.date().isoformat(),
        "orders_today": 0,
        "daily_pnl_usd": 0.0,
        "last_entry": {},
        "open_symbols": [],
    }


def load_state(path: Path, now: datetime) -> dict[str, Any]:
    try:
        state = json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return _default_state(now)
    # UTC day rollover resets counters but NOT open positions
    if state.get("date") != now.date().isoformat():
        fresh = _default_state(now)
        # cooldowns/positions are physical state, not daily counters: preserve across
        # the UTC rollover (entries age out via cooldown_hours_per_symbol anyway)
        fresh["open_symbols"] = state.get("open_symbols", [])
        fresh["last_entry"] = state.get("last_entry", {})
        return fresh
    state.setdefault("last_entry", {})
    state.setdefault("open_symbols", [])
    return state


def save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(path)  # atomic on same filesystem


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


class RiskEngine:
    def __init__(self, cfg: RiskConfig, state: dict[str, Any], now: datetime | None = None):
        self.cfg, self.state, self.now = cfg, state, now or datetime.now(tz=UTC)

    def quote_asset(self, symbol: str) -> str:
        # "BTC/USDT:USDT" -> "USDT"; best-effort, unknown if unparseable
        try:
            base, quote = symbol.split("/")[0], symbol.split("/")[1].split(":")[0]
            return quote if base else ""
        except IndexError:
            return ""

    def check(self, venue: str, symbol: str, notional_usd: float, side: str = "long") -> dict[str, Any]:
        c = self.cfg
        reasons: list[str] = []
        leverage = notional_usd / c.account_balance_usd if c.account_balance_usd > 0 else float("inf")

        if venue.lower() not in {v.lower() for v in c.allowed_venues}:
            reasons.append(f"venue '{venue}' not in allowed_venues {c.allowed_venues}")
        quote = self.quote_asset(symbol)
        if quote and quote.upper() not in {q.upper() for q in c.allowed_quote_assets}:
            reasons.append(f"quote asset '{quote}' not in allowed_quote_assets {c.allowed_quote_assets}")
        if notional_usd <= 0:
            reasons.append(f"notional must be positive (got {notional_usd})")
        else:
            if notional_usd > c.max_notional_per_trade_usd:
                reasons.append(f"notional ${notional_usd:,.2f} > cap ${c.max_notional_per_trade_usd:,.2f}")
            pct = notional_usd / c.account_balance_usd * 100 if c.account_balance_usd else 100.0
            if pct > c.max_position_pct_of_account:
                reasons.append(f"position {pct:.1f}% of account > max {c.max_position_pct_of_account}%")
            if leverage > c.max_leverage + 1e-9:
                reasons.append(f"effective leverage {leverage:.2f}x > max {c.max_leverage}x")
        if side.lower() == "short" and c.block_shorts:
            reasons.append("shorts are blocked by config (block_shorts=true)")
        if self.state.get("orders_today", 0) >= c.max_orders_per_day:
            reasons.append(f"daily order limit reached ({self.state['orders_today']}/{c.max_orders_per_day})")
        daily_pnl = self.state.get("daily_pnl_usd", 0.0)
        if daily_pnl <= -c.max_daily_loss_usd:
            reasons.append(f"CIRCUIT BREAKER: daily loss ${abs(daily_pnl):,.2f} >= limit ${c.max_daily_loss_usd:,.2f}")
        last = parse_iso(self.state.get("last_entry", {}).get(symbol))
        if last is not None:
            hours = (self.now - last).total_seconds() / 3600.0
            if 0 <= hours < c.cooldown_hours_per_symbol:
                reasons.append(f"cooldown: last entry on {symbol} {hours:.1f}h ago < {c.cooldown_hours_per_symbol}h")
        if (
            symbol not in self.state.get("open_symbols", [])
            and len(self.state.get("open_symbols", [])) >= c.max_open_positions
        ):
            reasons.append(f"open positions at limit ({len(self.state['open_symbols'])}/{c.max_open_positions})")

        return {
            "verdict": "DENY" if reasons else "ALLOW",
            "venue": venue,
            "symbol": symbol,
            "side": side,
            "notional_usd": round(notional_usd, 2),
            "effective_leverage": round(leverage, 3),
            "checked_at": self.now.isoformat(timespec="seconds"),
            "reasons": reasons,
        }


# ── binance-signal-engine plan ingestion ───────────────────────────────
def order_from_plan(plan_json: Any) -> tuple[dict[str, Any], list[str]]:
    """Extract venue/symbol/side/notional from a signal-engine report (or list of
    reports). Returns (order dict, notes)."""
    notes: list[str] = []
    report = plan_json
    if isinstance(report, list):
        report = next((r for r in report if isinstance(r, dict) and "error" not in r), None)
        notes.append("input was a list; used first non-error report")
    if not isinstance(report, dict):
        raise ValueError("plan JSON must be a signal-engine report object or list of them")
    if "error" in report:
        raise ValueError(f"report contains an error: {report['error']}")
    plan = report.get("trade_plan") or {}
    size = report.get("position_size") or {}
    notional = size.get("notional")
    if notional is None:
        raise ValueError("plan has no position_size.notional (plan not tradeable?)")
    venue = (report.get("backtest_row") or {}).get("exchange") or report.get("exchange") or "binance"
    if not report.get("exchange"):
        notes.append("no exchange field in report; assumed 'binance'")
    return {
        "venue": venue,
        "symbol": report.get("symbol"),
        "side": plan.get("side") or "long",
        "notional_usd": float(notional),
    }, notes


# ── CLI ────────────────────────────────────────────────────────────────
def _read_plan(args: argparse.Namespace) -> Any:
    raw = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text()
    return json.loads(raw)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="risk_rails.py", description="Pre-trade risk validation with daily ledger.")
    p.add_argument("cmd", choices=["check", "record", "status"])
    p.add_argument("--config", help="risk config JSON (defaults built-in)")
    p.add_argument("--state", help=f"state file (default {DEFAULT_STATE_PATH})")
    p.add_argument("--plan", help="trade-plan JSON path or '-' for stdin (binance-signal-engine report)")
    p.add_argument("--venue", default="binance")
    p.add_argument("--symbol")
    p.add_argument("--side", choices=["long", "short"], default="long")
    p.add_argument("--notional", type=float, help="proposed order notional in USD")
    p.add_argument("--balance", type=float, help="override account_balance_usd")
    p.add_argument("--pnl", type=float, help="record: realized P&L delta for today (USD)")
    p.add_argument("--open", metavar="SYMBOL", help="record: position opened")
    p.add_argument("--close", metavar="SYMBOL", help="record: position closed")
    p.add_argument("--order", action="store_true", help="record: count one executed order")
    p.add_argument(
        "--reset", action="store_true", help="record: zero daily counters only (open positions & cooldowns are KEPT)"
    )
    p.add_argument(
        "--full-reset",
        action="store_true",
        help="record: wipe the entire ledger incl. positions/cooldowns -- "
        "only after reconciling with your real positions",
    )
    p.add_argument("-o", "--output", choices=["json", "table"], default="table")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    now = datetime.now(tz=UTC)
    state_path = Path(args.state).expanduser() if args.state else DEFAULT_STATE_PATH

    try:
        cfg, cfg_note = RiskConfig.load(args.config)
    except (OSError, json.JSONDecodeError, TypeError) as exc:
        print(f"error loading config: {exc}", file=sys.stderr)
        return 2
    if args.balance is not None:
        cfg.account_balance_usd = args.balance
    state = load_state(state_path, now)

    if args.cmd == "status":
        out = {
            "config": cfg.__dict__,
            "config_source": cfg_note,
            "state": state,
            "state_path": str(state_path),
            "now": now.isoformat(timespec="seconds"),
        }
        print(
            json.dumps(out, indent=2)
            if args.output == "json"
            else f"state {state_path}\n  date={state['date']} orders_today={state['orders_today']} "
            f"daily_pnl={state['daily_pnl_usd']:+.2f}\n  open: {', '.join(state['open_symbols']) or '(none)'}\n"
            f"  config: {cfg_note} | notional cap ${cfg.max_notional_per_trade_usd:,.0f} | "
            f"lev {cfg.max_leverage}x | daily loss breaker ${cfg.max_daily_loss_usd:,.0f}"
        )
        return 0

    if args.cmd == "record":
        if args.full_reset:
            # explicit, separate operation: wiping position/cooldown history must never be
            # implicit in a daily reset (audit SDI-4). Reconcile real positions first.
            state = _default_state(now)
        elif args.reset:
            state["date"] = now.date().isoformat()
            state["orders_today"] = 0
            state["daily_pnl_usd"] = 0.0
            state.setdefault("last_entry", {})
            state.setdefault("open_symbols", [])
        if args.pnl is not None:
            state["daily_pnl_usd"] = round(state.get("daily_pnl_usd", 0.0) + args.pnl, 2)
        if args.order:
            state["orders_today"] = state.get("orders_today", 0) + 1
        if args.open:
            ops = state.setdefault("open_symbols", [])
            if args.open not in ops:
                ops.append(args.open)
            state.setdefault("last_entry", {})[args.open] = now.isoformat(timespec="seconds")
        if args.close and args.close in state.get("open_symbols", []):
            state["open_symbols"].remove(args.close)
        save_state(state_path, state)
        print(
            f"recorded. orders_today={state['orders_today']} pnl={state['daily_pnl_usd']:+.2f} "
            f"open={len(state.get('open_symbols', []))}"
        )
        return 0

    # cmd == check
    notes: list[str] = []
    if args.plan:
        try:
            order, notes = order_from_plan(_read_plan(args))
        except (ValueError, json.JSONDecodeError, OSError) as exc:
            print(f"error reading plan: {exc}", file=sys.stderr)
            return 2
        venue, symbol, side, notional = order["venue"], order["symbol"], order["side"], order["notional_usd"]
        if args.symbol:
            symbol = args.symbol
    else:
        if not args.symbol or args.notional is None:
            print("check requires --symbol and --notional, or --plan", file=sys.stderr)
            return 2
        venue, symbol, side, notional = args.venue, args.symbol, args.side, args.notional

    result = RiskEngine(cfg, state, now).check(venue, symbol, notional, side)
    result["config_source"] = cfg_note
    if notes:
        result["plan_notes"] = notes
    if args.output == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"{result['verdict']}: {side} {symbol} on {venue} for ${notional:,.2f} ({result['effective_leverage']}x)")
        for r in result["reasons"]:
            print(f"  - {r}")
    return 0 if result["verdict"] == "ALLOW" else 1


if __name__ == "__main__":
    sys.exit(main())
