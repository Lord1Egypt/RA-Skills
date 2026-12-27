#!/usr/bin/env python3
"""
market-data-unified — Cross-exchange public market data via CCXT.

Normalizes tickers, order books, OHLCV candles, and funding rates across
Binance, Bybit, OKX, and Hyperliquid into one JSON shape. No API keys;
public endpoints only, ccxt rate limiter enabled per exchange.

Design notes
------------
* EXCHANGE_CLASSES is an explicit literal map (no dynamic attribute access)
  so static scanners can see the full call surface, and users get a clear
  error for unlisted exchanges.
* MarketDataService accepts injected exchange objects; the CLI builds real
  ones. Unit tests substitute fakes without touching the network.
* Every result row carries {"error": null|str} — one dead venue never
  aborts the run.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import ccxt

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

SUPPORTED_OPS = ("ticker", "book", "ohlcv", "funding", "compare")
TIMEFRAMES = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "3d", "1w", "1M"}

EXCHANGE_CLASSES: dict[str, Callable[..., Any]] = {
    "binance": ccxt.binance,
    "bybit": ccxt.bybit,
    "okx": ccxt.okx,
    "hyperliquid": ccxt.hyperliquid,
}


def _now_iso() -> str:
    return datetime.now(tz=UTC).isoformat(timespec="seconds")


def _iso_utc(ms: Any) -> str | None:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=UTC).isoformat(timespec="seconds")
    except (TypeError, ValueError, OSError):
        return None


def fnum(value: Any) -> float | None:
    """Tolerant float coercion for exchange payloads; None on junk/NaN/inf."""
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    return f


class MarketDataService:
    """Normalizing fetch layer over injected ccxt-compatible exchange objects."""

    def __init__(self, exchanges: dict[str, Any]):
        self.exchanges = dict(exchanges)

    @staticmethod
    def _row(op: str, exchange: str, symbol: str) -> dict[str, Any]:
        return {"op": op, "exchange": exchange, "symbol": symbol, "ts": _now_iso(), "data": None, "error": None}

    def _lookup(self, row: dict[str, Any], exchange_id: str) -> Any | None:
        ex = self.exchanges.get(exchange_id)
        if ex is None:
            supported = ", ".join(sorted(EXCHANGE_CLASSES))
            row["error"] = f"unsupported exchange '{exchange_id}' (supported: {supported})"
        return ex

    # ── ops ────────────────────────────────────────────────────────────
    def ticker(self, exchange_id: str, symbol: str) -> dict[str, Any]:
        row = self._row("ticker", exchange_id, symbol)
        ex = self._lookup(row, exchange_id)
        if ex is None:
            return row
        try:
            t = ex.fetch_ticker(symbol)
            last, bid, ask = fnum(t.get("last")), fnum(t.get("bid")), fnum(t.get("ask"))
            spread_pct = None
            if bid is not None and ask is not None and (ask + bid) > 0:
                spread_pct = round((ask - bid) / ((ask + bid) / 2.0) * 100.0, 4)
            row["data"] = {
                "last": last,
                "bid": bid,
                "ask": ask,
                "spread_pct": spread_pct,
                "change_pct_24h": fnum(t.get("percentage")),
                "high_24h": fnum(t.get("high")),
                "low_24h": fnum(t.get("low")),
                "volume_base_24h": fnum(t.get("volume")),
                "volume_quote_24h": fnum(t.get("quoteVolume")),
            }
        except Exception as exc:  # one venue failing must not abort the sweep
            row["error"] = f"{type(exc).__name__}: {exc}"
        return row

    def orderbook(self, exchange_id: str, symbol: str, depth: int = 20) -> dict[str, Any]:
        row = self._row("book", exchange_id, symbol)
        ex = self._lookup(row, exchange_id)
        if ex is None:
            return row
        try:
            ob = ex.fetch_order_book(symbol, depth)
            levels = ob or {}
            bids = [[fnum(p), fnum(q)] for p, q in (levels.get("bids") or [])[:depth]]
            asks = [[fnum(p), fnum(q)] for p, q in (levels.get("asks") or [])[:depth]]
            best_bid = bids[0][0] if bids and bids[0][0] is not None else None
            best_ask = asks[0][0] if asks and asks[0][0] is not None else None
            mid = (best_bid + best_ask) / 2.0 if best_bid is not None and best_ask is not None else None
            row["data"] = {
                "depth": depth,
                "bids": bids,
                "asks": asks,
                "best_bid": best_bid,
                "best_ask": best_ask,
                "mid": mid,
            }
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        return row

    def ohlcv(self, exchange_id: str, symbol: str, timeframe: str = "1h", limit: int = 100) -> dict[str, Any]:
        row = self._row("ohlcv", exchange_id, symbol)
        ex = self._lookup(row, exchange_id)
        if ex is None:
            return row
        try:
            raw = ex.fetch_ohlcv(symbol, timeframe, limit=limit) or []
            rows = [[_iso_utc(ts), fnum(o), fnum(h), fnum(l), fnum(c), fnum(v)] for ts, o, h, l, c, v in raw]
            row["data"] = {
                "timeframe": timeframe,
                "count": len(rows),
                "last_close": rows[-1][4] if rows else None,
                "rows": rows,
            }
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        return row

    def funding(self, exchange_id: str, symbol: str) -> dict[str, Any]:
        row = self._row("funding", exchange_id, symbol)
        ex = self._lookup(row, exchange_id)
        if ex is None:
            return row
        try:
            fr = ex.fetch_funding_rate(symbol)
            rate = fnum(fr.get("fundingRate"))
            row["data"] = {
                "funding_rate": rate,
                "funding_rate_pct": round(rate * 100.0, 6) if rate is not None else None,
                "mark_price": fnum(fr.get("markPrice")),
                "next_funding_time": _iso_utc(fr.get("fundingTimestamp") or fr.get("nextFundingTime")),
            }
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        return row

    def compare_tickers(self, symbol: str, exchange_ids: list[str]) -> dict[str, Any]:
        results = [self.ticker(eid, symbol) for eid in exchange_ids]
        ok = [r for r in results if r["error"] is None and r["data"]]
        summary = None
        if ok:
            bid_rows = [r for r in ok if r["data"]["bid"] is not None]
            ask_rows = [r for r in ok if r["data"]["ask"] is not None]
            summary = {
                "tickers_ok": len(ok),
                "tickers_failed": len(results) - len(ok),
                "best_bid": None,
                "best_bid_exchange": None,
                "best_ask": None,
                "best_ask_exchange": None,
            }
            if bid_rows:
                best = max(bid_rows, key=lambda r: r["data"]["bid"])
                summary["best_bid"], summary["best_bid_exchange"] = best["data"]["bid"], best["exchange"]
            if ask_rows:
                best = min(ask_rows, key=lambda r: r["data"]["ask"])
                summary["best_ask"], summary["best_ask_exchange"] = best["data"]["ask"], best["exchange"]
        return {"op": "compare", "symbol": symbol, "ts": _now_iso(), "results": results, "summary": summary}


# ── wiring ─────────────────────────────────────────────────────────────
def build_service(market_type: str = "spot", op: str | None = None) -> MarketDataService:
    """Instantiate the real ccxt exchanges. Funding is a perpetual concept,
    so the binance client is auto-switched to its futures API for that op."""
    exchanges: dict[str, Any] = {}
    for eid, cls in EXCHANGE_CLASSES.items():
        kwargs: dict[str, Any] = {"enableRateLimit": True}
        if eid == "binance":
            futures = market_type == "futures" or op == "funding"
            kwargs["options"] = {"defaultType": "future" if futures else "spot"}
        exchanges[eid] = cls(kwargs)  # ccxt takes one positional config dict
    return MarketDataService(exchanges)


def _fmt(v: float | None) -> str:
    return "-" if v is None else f"{v:,.6g}"


def render_table(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    rows = payload["results"]
    for r in rows:
        head = f"{r['exchange']:<12} {r['symbol']:<16}"
        if r.get("error"):
            lines.append(f"{head} ERROR: {r['error']}")
            continue
        d = r["data"]
        if r["op"] == "ticker":
            lines.append(
                f"{head} last={_fmt(d['last'])} bid={_fmt(d['bid'])} ask={_fmt(d['ask'])} "
                f"spr%={_fmt(d['spread_pct'])} 24h%={_fmt(d['change_pct_24h'])}"
            )
        elif r["op"] == "book":
            lines.append(
                f"{head} bids={len(d['bids'])} asks={len(d['asks'])} "
                f"best_bid={_fmt(d['best_bid'])} best_ask={_fmt(d['best_ask'])} mid={_fmt(d['mid'])}"
            )
        elif r["op"] == "ohlcv":
            lines.append(f"{head} {d['timeframe']} candles={d['count']} last_close={_fmt(d['last_close'])}")
        elif r["op"] == "funding":
            lines.append(f"{head} rate={_fmt(d['funding_rate_pct'])}% next={d['next_funding_time'] or '-'}")
    summary = payload.get("summary")
    if summary:
        lines.append(
            f"{'-- summary --':<12} best_bid={_fmt(summary['best_bid'])} "
            f"@ {summary['best_bid_exchange'] or '-'}  |  best_ask={_fmt(summary['best_ask'])} "
            f"@ {summary['best_ask_exchange'] or '-'}"
        )
    return "\n".join(lines) if lines else "(no results)"


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="market_data.py",
        description="Unified public market data across Binance, Bybit, OKX, and Hyperliquid.",
    )
    p.add_argument("op", choices=SUPPORTED_OPS, help="what to fetch")
    p.add_argument("symbols", nargs="+", help="unified symbols, e.g. BTC/USDT (perps: BTC/USDT:USDT)")
    p.add_argument(
        "-x",
        "--exchange",
        action="append",
        dest="exchanges",
        metavar="ID",
        help=f"repeatable; default: binance (all for compare). Supported: {', '.join(EXCHANGE_CLASSES)}",
    )
    p.add_argument("-m", "--market", choices=["spot", "futures"], default="spot")
    p.add_argument("-d", "--depth", type=int, default=20, help="order book levels for book/compare")
    p.add_argument("-tf", "--timeframe", default="1h", help=f"one of: {', '.join(sorted(TIMEFRAMES))}")
    p.add_argument("-l", "--limit", type=int, default=100, help="candles for ohlcv (1-500)")
    p.add_argument("-o", "--output", choices=["json", "table"], default="table")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    exchange_ids = [
        e.lower() for e in (args.exchanges or (list(EXCHANGE_CLASSES) if args.op == "compare" else ["binance"]))
    ]
    if args.op == "compare" and len(args.symbols) != 1:
        logger.error("compare takes exactly one symbol")
        return 2
    if args.op == "ohlcv" and args.timeframe not in TIMEFRAMES:
        logger.error("unsupported timeframe '%s'", args.timeframe)
        return 2
    if not 1 <= args.depth <= 200 or not 1 <= args.limit <= 500:
        logger.error("depth must be 1-200 and limit 1-500")
        return 2

    service = build_service(args.market, args.op)
    meta = {
        "op": args.op,
        "market": args.market,
        "exchanges": exchange_ids,
        "timeframe": args.timeframe if args.op == "ohlcv" else None,
        "generated": _now_iso(),
    }

    summary = None
    results: list[dict[str, Any]] = []
    if args.op == "compare":
        comparison = service.compare_tickers(args.symbols[0], exchange_ids)
        results, summary = comparison["results"], comparison["summary"]
    else:
        runners = {
            "ticker": lambda ex, sym: service.ticker(ex, sym),
            "book": lambda ex, sym: service.orderbook(ex, sym, args.depth),
            "ohlcv": lambda ex, sym: service.ohlcv(ex, sym, args.timeframe, args.limit),
            "funding": lambda ex, sym: service.funding(ex, sym),
        }
        run = runners[args.op]
        for sym in args.symbols:
            for ex in exchange_ids:
                results.append(run(ex, sym))

    payload = {"meta": meta, "results": results, "summary": summary}
    if args.output == "json":
        print(json.dumps(payload, indent=2))
    else:
        print(render_table(payload))
    return 1 if any(r.get("error") for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
