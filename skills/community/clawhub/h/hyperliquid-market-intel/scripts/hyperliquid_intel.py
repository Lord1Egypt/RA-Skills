#!/usr/bin/env python3
"""
hyperliquid-market-intel — funding / open interest / movers across the
entire Hyperliquid perp universe, in one public API call.

Zero third-party dependencies: stdlib only (urllib, json, argparse). The
single endpoint is the public POST /info; no keys, nothing authenticated.

Injectable transport (`fetch`) keeps every transform unit-testable offline.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

API_URL = "https://api.hyperliquid.xyz/info"
HOURS_PER_YEAR = 24 * 365


def fnum(value: Any) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if f != f or f in (float("inf"), float("-inf")) else f


def post_info(payload: dict, timeout: float = 20.0) -> Any:
    """One public HL info request. Tests inject a fake at this seam."""
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https, fixed host)
        return json.loads(resp.read().decode())


def build_rows(meta_and_ctxs: Any) -> list[dict[str, Any]]:
    """Normalize [universe-meta, asset-ctxs] into analysis rows.

    Field shapes verified live on 2026-12-23. Tolerant throughout: unknown or
    missing fields degrade to None instead of crashing.
    """
    if not isinstance(meta_and_ctxs, list) or len(meta_and_ctxs) < 2:
        raise ValueError("unexpected metaAndAssetCtxs payload")
    meta, ctxs = meta_and_ctxs[0], meta_and_ctxs[1]
    universe = meta.get("universe") or []
    rows: list[dict[str, Any]] = []
    # strict=False: tolerate a short/mismatched universe-ctxs pairing from the API
    for m, c in zip(universe, ctxs, strict=False):
        name = m.get("name")
        if not name or not isinstance(c, dict):
            continue
        mark, mid, oracle = fnum(c.get("markPx")), fnum(c.get("midPx")), fnum(c.get("oraclePx"))
        prev = fnum(c.get("prevDayPx"))
        funding = fnum(c.get("funding"))
        oi = fnum(c.get("openInterest"))
        change = (mark / prev - 1.0) * 100.0 if mark is not None and prev else None
        rows.append(
            {
                "coin": name,
                "mark_px": mark,
                "mid_px": mid,
                "oracle_px": oracle,
                "funding_hourly_pct": None if funding is None else round(funding * 100.0, 6),
                "funding_annualized_pct": None if funding is None else round(funding * HOURS_PER_YEAR * 100.0, 3),
                "open_interest_units": oi,
                "open_interest_usd": None if oi is None or not mark else round(oi * mark, 2),
                "volume_24h_usd": fnum(c.get("dayNtlVlm")),
                "premium_pct": None if fnum(c.get("premium")) is None else round(fnum(c["premium"]) * 100.0, 4),
                "change_24h_pct": None if change is None else round(change, 3),
                "max_leverage": m.get("maxLeverage"),
            }
        )
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    oi_usd = sum(r["open_interest_usd"] or 0.0 for r in rows)
    vol_usd = sum(r["volume_24h_usd"] or 0.0 for r in rows)
    funded = [r for r in rows if r["funding_annualized_pct"] is not None]
    most_positive = max(funded, key=lambda r: r["funding_annualized_pct"], default=None)
    most_negative = min(funded, key=lambda r: r["funding_annualized_pct"], default=None)

    def _brief(r):
        return None if r is None else {"coin": r["coin"], "funding_annualized_pct": r["funding_annualized_pct"]}

    return {
        "markets": len(rows),
        "total_open_interest_usd": round(oi_usd, 2),
        "total_volume_24h_usd": round(vol_usd, 2),
        "most_positive_funding": _brief(most_positive),
        "most_negative_funding": _brief(most_negative),
    }


SORT_KEYS = {
    "funding": lambda r: -abs(r["funding_annualized_pct"] or 0.0),
    "volume": lambda r: -(r["volume_24h_usd"] or 0.0),
    "oi": lambda r: -(r["open_interest_usd"] or 0.0),
    "change": lambda r: -abs(r["change_24h_pct"] or 0.0),
}


def op_overview(rows: list[dict], top: int, sort: str) -> dict[str, Any]:
    ordered = sorted(rows, key=SORT_KEYS[sort])
    return {"summary": summarize(rows), "markets": ordered[:top]}


def op_asset(rows: list[dict], coin: str) -> dict[str, Any]:
    wanted = coin.upper()
    match = next((r for r in rows if r["coin"] == wanted), None)
    if match is None:
        near = [r["coin"] for r in rows if wanted[:3] in r["coin"].upper()][:5]
        return {"error": f"coin '{coin}' not in Hyperliquid perp universe", "candidates": near}
    return {"asset": match}


def op_movers(rows: list[dict], min_volume_usd: float) -> dict[str, Any]:
    liquid = [r for r in rows if r["change_24h_pct"] is not None and (r["volume_24h_usd"] or 0.0) >= min_volume_usd]
    by_chg = sorted(liquid, key=lambda r: r["change_24h_pct"], reverse=True)
    return {
        "filter_min_volume_usd": min_volume_usd,
        "gainers": by_chg[:10],
        "losers": list(reversed(by_chg[-10:])),
    }


def _fmt_money(v: float | None) -> str:
    if v is None:
        return "-"
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(v) >= div:
            return f"${v / div:,.2f}{suf}"
    return f"${v:,.2f}"


def _fmt(v: float | None, suffix: str = "") -> str:
    return "-" if v is None else f"{v:,.4g}{suffix}"


def render_table(payload: dict[str, Any]) -> str:
    lines: list[str] = []
    if "summary" in payload:
        s = payload["summary"]
        pos, neg = s["most_positive_funding"], s["most_negative_funding"]
        lines.append(
            f"Universe: {s['markets']} perps | OI {_fmt_money(s['total_open_interest_usd'])} | "
            f"24h vol {_fmt_money(s['total_volume_24h_usd'])}"
        )
        if pos:
            lines.append(
                f"Extremes: {pos['coin']} {pos['funding_annualized_pct']:+.2f}%/yr"
                f"  vs  {neg['coin']} {neg['funding_annualized_pct']:+.2f}%/yr"
            )
        lines.append("")
        lines.append(f"{'COIN':<14}{'MARK':>12}{'FUND/YR':>10}{'OI USD':>13}{'VOL 24H':>13}{'24H %':>9}")
        for r in payload["markets"]:
            lines.append(
                f"{r['coin']:<14}{_fmt(r['mark_px']):>12}{_fmt(r['funding_annualized_pct'], '%'):>10}"
                f"{_fmt_money(r['open_interest_usd']):>13}{_fmt_money(r['volume_24h_usd']):>13}"
                f"{_fmt(r['change_24h_pct'], '%'):>9}"
            )
    elif "asset" in payload:
        a = payload["asset"]
        lines.extend(f"{k:<24}{v}" for k, v in a.items())
    elif "gainers" in payload:
        for title, key in (("Gainers", "gainers"), ("Losers", "losers")):
            lines.append(f"-- {title} --")
            for r in payload[key]:
                lines.append(
                    f"  {r['coin']:<14}{_fmt(r['change_24h_pct'], '%'):>9}  vol {_fmt_money(r['volume_24h_usd'])}"
                )
    elif "error" in payload:
        lines.append(f"ERROR: {payload['error']}")
        if payload.get("candidates"):
            lines.append(f"did you mean: {', '.join(payload['candidates'])}")
    return "\n".join(lines)


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="hyperliquid_intel.py",
        description="Hyperliquid perp market intelligence: funding, open interest, movers.",
    )
    p.add_argument("op", choices=["overview", "asset", "movers"])
    p.add_argument("coin", nargs="?", help="required for op=asset")
    p.add_argument("--top", type=int, default=15, help="rows in overview table (1-100)")
    p.add_argument("--sort", choices=list(SORT_KEYS), default="funding", help="overview ordering (abs funding first)")
    p.add_argument("--min-volume", type=float, default=100_000.0, help="movers filter, USD 24h")
    p.add_argument("-o", "--output", choices=["json", "table"], default="table")
    return p.parse_args(argv)


def main(argv: list[str] | None = None, fetch: Callable[[dict], Any] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if not 1 <= args.top <= 100:
        print("--top must be 1-100", file=sys.stderr)
        return 2
    fetch = fetch or post_info
    stamp = datetime.now(tz=UTC).isoformat(timespec="seconds")

    try:
        rows = build_rows(fetch({"type": "metaAndAssetCtxs"}))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(
            json.dumps({"error": f"Hyperliquid info request failed: {exc}"})
            if args.output == "json"
            else f"ERROR: {exc}",
            file=sys.stderr,
        )
        return 1

    if args.op == "overview":
        payload: dict[str, Any] = {
            "meta": {"op": "overview", "sort": args.sort, "ts": stamp},
            **op_overview(rows, args.top, args.sort),
        }
    elif args.op == "movers":
        payload = {"meta": {"op": "movers", "ts": stamp}, **op_movers(rows, args.min_volume)}
    else:
        if not args.coin:
            print("op=asset requires a COIN argument", file=sys.stderr)
            return 2
        result = op_asset(rows, args.coin)
        payload = {"meta": {"op": "asset", "coin": args.coin, "ts": stamp}, **result}

    if args.output == "json":
        print(json.dumps(payload, indent=2))
    else:
        print(render_table(payload))
    return 1 if "error" in payload else 0


if __name__ == "__main__":
    sys.exit(main())
