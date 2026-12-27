#!/usr/bin/env python3
"""
Backtest & Portfolio Risk-Engine for Trading Strategies
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Standard Library Python 3.10+ ($0.00)
Educational & quantitative research tool only — NOT financial advice.
"""

import argparse
import csv
import json
import math
import os
import sys
import tempfile
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from typing import Any, Dict, List, Optional

D = Decimal


def _q2(val: Decimal) -> Decimal:
    return val.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def _q4(val: Decimal) -> Decimal:
    return val.quantize(D("0.0001"), rounding=ROUND_HALF_UP)


def load_ohlcv_csv(csv_path: str) -> List[Dict[str, Any]]:
    """Load OHLCV rows from a CSV file (date, open, high, low, close, volume)."""
    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    bars: List[Dict[str, Any]] = []
    with open(csv_path, "r", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            norm = {k.strip().lower(): (v.strip() if v is not None else "") for k, v in row.items() if k}
            close_s = norm.get("close") or norm.get("adj close")
            if not close_s:
                continue
            open_s = norm.get("open") or close_s
            bars.append({
                "date": norm.get("date") or norm.get("timestamp") or str(len(bars) + 1),
                "open": D(open_s),
                "close": D(close_s),
            })
    if len(bars) < 20:
        raise ValueError(f"Need at least 20 OHLCV bars to backtest, found {len(bars)}.")
    return bars


def _compute_sma(closes: List[Decimal], period: int) -> List[Optional[Decimal]]:
    out: List[Optional[Decimal]] = [None] * len(closes)
    running = D("0")
    for i, px in enumerate(closes):
        running += px
        if i >= period:
            running -= closes[i - period]
        if i >= period - 1:
            out[i] = running / D(period)
    return out


def _compute_rsi(closes: List[Decimal], period: int = 14) -> List[Optional[Decimal]]:
    out: List[Optional[Decimal]] = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains: List[Decimal] = []
    losses: List[Decimal] = []
    for i in range(1, len(closes)):
        delta = closes[i] - closes[i - 1]
        gains.append(delta if delta > 0 else D("0"))
        losses.append(-delta if delta < 0 else D("0"))
        if i >= period:
            avg_gain = sum(gains[i - period : i], D("0")) / D(period)
            avg_loss = sum(losses[i - period : i], D("0")) / D(period)
            if avg_loss == 0:
                out[i] = D("100")
            else:
                rs = avg_gain / avg_loss
                out[i] = D("100") - (D("100") / (D("1") + rs))
    return out


def run_backtest(
    csv_path: str,
    strategy: str = "sma_cross",
    initial_capital: Decimal = D("10000"),
    fee_bps: Decimal = D("10"),
    slippage_bps: Decimal = D("5"),
) -> Dict[str, Any]:
    """Run a look-ahead-free OHLCV backtest using exact Decimal equity & trade PnL."""
    bars = load_ohlcv_csv(csv_path)
    closes = [b["close"] for b in bars]
    friction_rate = (fee_bps + slippage_bps) / D("10000")

    signals: List[int] = [0] * len(bars)  # 1 = want long, 0 = want flat
    if strategy == "rsi_reversion":
        rsi = _compute_rsi(closes, 14)
        in_pos = 0
        for i in range(len(bars)):
            if rsi[i] is not None:
                if rsi[i] < D("35"):
                    in_pos = 1
                elif rsi[i] > D("65"):
                    in_pos = 0
            signals[i] = in_pos
    else:
        fast = _compute_sma(closes, 5)
        slow = _compute_sma(closes, 15)
        for i in range(len(bars)):
            if fast[i] is not None and slow[i] is not None:
                signals[i] = 1 if fast[i] > slow[i] else 0

    cash = initial_capital
    shares = D("0")
    entry_cost = D("0")
    equity_curve: List[Decimal] = [initial_capital]
    trade_pnls: List[Decimal] = []

    # Look-ahead-free execution: signal from bar (i - 1) executes at bar i open
    for i in range(1, len(bars)):
        desired = signals[i - 1]
        exec_px = bars[i]["open"]

        if desired == 1 and shares == 0:
            buy_px = exec_px * (D("1") + friction_rate)
            if buy_px > 0:
                shares = (cash / buy_px).quantize(D("0.0001"), rounding=ROUND_DOWN)
                cost = shares * buy_px
                cash -= cost
                entry_cost = cost
        elif desired == 0 and shares > 0:
            sell_px = exec_px * (D("1") - friction_rate)
            proceeds = shares * sell_px
            cash += proceeds
            trade_pnls.append(proceeds - entry_cost)
            shares = D("0")
            entry_cost = D("0")

        mtm_equity = cash + (shares * bars[i]["close"])
        equity_curve.append(mtm_equity)

    # Mark final open position at last bar close
    if shares > 0:
        sell_px = bars[-1]["close"] * (D("1") - friction_rate)
        proceeds = shares * sell_px
        cash += proceeds
        trade_pnls.append(proceeds - entry_cost)
        shares = D("0")
        equity_curve[-1] = cash

    final_equity = equity_curve[-1]
    total_return_pct = ((final_equity - initial_capital) / initial_capital) * D("100")

    # Max Drawdown %
    peak = equity_curve[0]
    max_dd_pct = D("0")
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        if peak > 0:
            dd = ((peak - eq) / peak) * D("100")
            if dd > max_dd_pct:
                max_dd_pct = dd

    # Bar returns for Sharpe / Sortino
    bar_returns: List[float] = []
    for i in range(1, len(equity_curve)):
        prev = float(equity_curve[i - 1])
        cur = float(equity_curve[i])
        if prev > 0:
            bar_returns.append((cur - prev) / prev)

    mean_r = sum(bar_returns) / len(bar_returns) if bar_returns else 0.0
    var_r = sum((r - mean_r) ** 2 for r in bar_returns) / max(1, len(bar_returns) - 1)
    std_r = math.sqrt(var_r)
    sharpe = (mean_r / std_r) * math.sqrt(252) if std_r > 1e-12 else 0.0

    downside = [r for r in bar_returns if r < 0]
    down_var = sum(r ** 2 for r in downside) / max(1, len(bar_returns))
    down_std = math.sqrt(down_var)
    sortino = (mean_r / down_std) * math.sqrt(252) if down_std > 1e-12 else 0.0

    wins = [p for p in trade_pnls if p > 0]
    losses = [p for p in trade_pnls if p <= 0]
    win_rate_pct = (D(len(wins)) / D(len(trade_pnls)) * D("100")) if trade_pnls else D("0")
    gross_profit = sum(wins, D("0"))
    gross_loss = abs(sum(losses, D("0")))
    profit_factor = float(gross_profit / gross_loss) if gross_loss > 0 else (99.99 if gross_profit > 0 else 0.0)

    return {
        "strategy": strategy,
        "bars_evaluated": len(bars),
        "initial_capital": str(_q2(initial_capital)),
        "final_equity": str(_q2(final_equity)),
        "total_return_pct": str(_q2(total_return_pct)),
        "max_drawdown_pct": str(_q2(max_dd_pct)),
        "sharpe_ratio": round(sharpe, 3),
        "sortino_ratio": round(sortino, 3),
        "closed_trades": len(trade_pnls),
        "win_rate_pct": str(_q2(win_rate_pct)),
        "profit_factor": round(profit_factor, 3),
        "fee_bps": str(fee_bps),
        "slippage_bps": str(slippage_bps),
        "disclaimer": "Educational and quantitative research output only — NOT financial advice.",
    }


def calculate_position_size(
    capital: Decimal,
    risk_pct: Decimal,
    entry: Decimal,
    stop: Decimal,
    win_rate: Decimal = D("0.55"),
    reward_risk: Decimal = D("2.0"),
) -> Dict[str, Any]:
    """Compute exact Decimal Fixed-Fractional and Half-Kelly position sizing."""
    if capital <= 0 or risk_pct <= 0 or entry <= 0 or stop <= 0 or entry == stop:
        raise ValueError("Capital, risk_pct, entry, and stop must be positive and entry != stop.")

    risk_dollars = _q2(capital * (risk_pct / D("100")))
    stop_distance = abs(entry - stop)
    units = (risk_dollars / stop_distance).quantize(D("0.0001"), rounding=ROUND_DOWN)
    notional = _q2(units * entry)

    # Full Kelly: f* = W - (1 - W) / R ; cap at Half-Kelly in [0%, 25%]
    full_kelly = win_rate - ((D("1") - win_rate) / reward_risk)
    half_kelly = max(D("0"), min(D("0.25"), full_kelly / D("2")))
    half_kelly_dollars = _q2(capital * half_kelly)

    return {
        "capital": str(_q2(capital)),
        "risk_pct": str(_q2(risk_pct)),
        "risk_dollars": str(risk_dollars),
        "entry_price": str(_q4(entry)),
        "stop_price": str(_q4(stop)),
        "stop_distance": str(_q4(stop_distance)),
        "recommended_units": str(units),
        "notional_exposure": str(notional),
        "half_kelly_pct": str(_q2(half_kelly * D("100"))),
        "half_kelly_cap_dollars": str(half_kelly_dollars),
        "disclaimer": "Educational quantitative sizing calculation only — NOT financial advice.",
    }


def format_tearsheet_markdown(result: Dict[str, Any]) -> str:
    return (
        f"# Quantitative Backtest Tear Sheet — `{result['strategy']}`\n\n"
        f"> **Disclaimer:** {result['disclaimer']}\n\n"
        f"| Metric | Value |\n"
        f"| :--- | ---: |\n"
        f"| Bars Evaluated | {result['bars_evaluated']} |\n"
        f"| Initial Capital | ${result['initial_capital']} |\n"
        f"| Final Equity | ${result['final_equity']} |\n"
        f"| Total Return | {result['total_return_pct']}% |\n"
        f"| Max Drawdown | {result['max_drawdown_pct']}% |\n"
        f"| Sharpe Ratio | {result['sharpe_ratio']} |\n"
        f"| Sortino Ratio | {result['sortino_ratio']} |\n"
        f"| Closed Trades | {result['closed_trades']} |\n"
        f"| Win Rate | {result['win_rate_pct']}% |\n"
        f"| Profit Factor | {result['profit_factor']} |\n"
        f"| Fee / Slippage (bps) | {result['fee_bps']} / {result['slippage_bps']} |\n"
    )


def run_self_tests() -> bool:
    """Run 5 deterministic isolated tests inside tempfile.TemporaryDirectory()."""
    print("[-] Running Backtest & Portfolio Risk-Engine Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory(prefix="vexora_quant_test_") as tmpdir:
        # Synthetic trending OHLCV CSV (40 bars)
        trend_csv = os.path.join(tmpdir, "trend.csv")
        with open(trend_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume"])
            px = D("100.00")
            for i in range(40):
                step = D("-0.50") if i < 12 else D("1.25")
                op = px
                cl = px + step
                w.writerow([f"2026-01-{i+1:02d}", str(op), str(max(op, cl)), str(min(op, cl)), str(cl), "1000"])
                px = cl

        # Synthetic mean-reverting OHLCV CSV (45 bars: dip -> rebound -> dip)
        osc_csv = os.path.join(tmpdir, "osc.csv")
        with open(osc_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["date", "open", "high", "low", "close", "volume"])
            val = D("120.00")
            for i in range(45):
                if i < 16:
                    val -= D("2.50")
                elif i < 32:
                    val += D("3.00")
                else:
                    val -= D("1.50")
                w.writerow([f"2026-02-{i+1:02d}", str(val), str(val), str(val), str(val), "1000"])

        # Test 1: SMA Crossover backtest
        r1 = run_backtest(trend_csv, strategy="sma_cross", initial_capital=D("10000"), fee_bps=D("10"), slippage_bps=D("5"))
        t1 = r1["bars_evaluated"] == 40 and D(r1["final_equity"]) > D("10000")
        print(f"  [1] SMA Crossover Backtest   : {'PASS' if t1 else 'FAIL'} (Return: {r1['total_return_pct']}%, Sharpe: {r1['sharpe_ratio']})")

        # Test 2: RSI Mean-Reversion backtest
        r2 = run_backtest(osc_csv, strategy="rsi_reversion", initial_capital=D("10000"))
        t2 = r2["bars_evaluated"] == 45 and r2["closed_trades"] >= 1
        print(f"  [2] RSI Mean-Reversion Test  : {'PASS' if t2 else 'FAIL'} (Trades: {r2['closed_trades']}, Return: {r2['total_return_pct']}%)")

        # Test 3: Exact Decimal Fixed-Fractional & Half-Kelly Position Sizing
        ps = calculate_position_size(D("10000"), D("1.0"), D("100.00"), D("95.00"), D("0.55"), D("2.0"))
        t3 = ps["risk_dollars"] == "100.00" and ps["recommended_units"] == "20.0000" and ps["half_kelly_pct"] == "16.25"
        print(f"  [3] Decimal Position Sizing  : {'PASS' if t3 else 'FAIL'} (Units: {ps['recommended_units']}, Half-Kelly: {ps['half_kelly_pct']}%)")

        # Test 4: Fee/Slippage Friction Impact
        r_low = run_backtest(trend_csv, strategy="sma_cross", fee_bps=D("0"), slippage_bps=D("0"))
        r_high = run_backtest(trend_csv, strategy="sma_cross", fee_bps=D("50"), slippage_bps=D("50"))
        t4 = D(r_low["final_equity"]) > D(r_high["final_equity"])
        print(f"  [4] Fee & Slippage Friction  : {'PASS' if t4 else 'FAIL'} (0bps={r_low['final_equity']} > 100bps={r_high['final_equity']})")

        # Test 5: Markdown Tear Sheet Export
        ts_path = os.path.join(tmpdir, "tearsheet.md")
        md = format_tearsheet_markdown(r1)
        with open(ts_path, "w", encoding="utf-8") as f:
            f.write(md)
        t5 = os.path.isfile(ts_path) and "Sharpe Ratio" in md and "NOT financial advice" in md
        print(f"  [5] Tear Sheet MD Export     : {'PASS' if t5 else 'FAIL'} ({len(md)} chars)")

        return all([t1, t2, t3, t4, t5])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Backtest & Portfolio Risk-Engine for Trading Strategies (Vexora AI)",
        prog="app.py",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    p_bt = subparsers.add_parser("backtest", help="Run a look-ahead-free OHLCV CSV backtest")
    p_bt.add_argument("csv_path", help="Path to OHLCV CSV file")
    p_bt.add_argument("--strategy", choices=["sma_cross", "rsi_reversion"], default="sma_cross")
    p_bt.add_argument("--capital", default="10000", help="Initial capital (Decimal)")
    p_bt.add_argument("--fee-bps", default="10", help="Commission in basis points")
    p_bt.add_argument("--slippage-bps", default="5", help="Slippage in basis points")
    p_bt.add_argument("--report", type=str, help="Optional Markdown tear sheet output path")
    p_bt.add_argument("--json", action="store_true", help="Output structured JSON")

    p_ps = subparsers.add_parser("position-size", help="Calculate Fixed-Fractional & Half-Kelly position sizing")
    p_ps.add_argument("--capital", required=True, help="Account capital")
    p_ps.add_argument("--risk-pct", required=True, help="Risk per trade in percent (e.g. 1.0)")
    p_ps.add_argument("--entry", required=True, help="Planned entry price")
    p_ps.add_argument("--stop", required=True, help="Stop-loss price")
    p_ps.add_argument("--win-rate", default="0.55", help="Estimated win probability (0-1)")
    p_ps.add_argument("--rr", default="2.0", help="Reward-to-risk ratio")
    p_ps.add_argument("--json", action="store_true", help="Output structured JSON")

    subparsers.add_parser("self-test", help="Run built-in 5-case isolated self-test suite")

    args = parser.parse_args()

    if args.command == "backtest":
        res = run_backtest(
            args.csv_path,
            strategy=args.strategy,
            initial_capital=D(args.capital),
            fee_bps=D(args.fee_bps),
            slippage_bps=D(args.slippage_bps),
        )
        if args.report:
            with open(args.report, "w", encoding="utf-8") as f:
                f.write(format_tearsheet_markdown(res))
        print(json.dumps(res, indent=2) if args.json else format_tearsheet_markdown(res))
        sys.exit(0)

    elif args.command == "position-size":
        res = calculate_position_size(
            capital=D(args.capital),
            risk_pct=D(args.risk_pct),
            entry=D(args.entry),
            stop=D(args.stop),
            win_rate=D(args.win_rate),
            reward_risk=D(args.rr),
        )
        print(json.dumps(res, indent=2) if args.json else f"Units: {res['recommended_units']} | Risk: ${res['risk_dollars']} | Notional: ${res['notional_exposure']} | Half-Kelly Cap: ${res['half_kelly_cap_dollars']}")
        sys.exit(0)

    elif args.command == "self-test":
        ok = run_self_tests()
        if ok:
            print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
            sys.exit(0)
        print("\n[-] One or more self-tests failed! EXIT CODE 1.")
        sys.exit(1)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
