#!/usr/bin/env python3
"""
Options Greeks, Covered-Call & Spread Payoff Risk Engine
Zero-dependency, 100% offline Black-Scholes-Merton pricing, Greeks & multi-leg risk CLI.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


SQRT_2PI = math.sqrt(2.0 * math.pi)
SQRT_2 = math.sqrt(2.0)

PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 20,
    "MEDIUM": 10,
    "LOW": 5,
}


@dataclass
class RiskFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / SQRT_2))


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x * x) / SQRT_2PI


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def price_bsm(
    option_type: str,
    spot: float,
    strike: float,
    dte: float,
    iv: float,
    rate: float = 0.045,
) -> Dict[str, float]:
    """Black-Scholes-Merton theoretical option price and Greeks (per share)."""
    opt = option_type.strip().lower()
    if opt not in {"call", "put"}:
        raise ValueError("option_type must be 'call' or 'put'")
    t = max(1e-6, float(dte) / 365.0)
    s = max(1e-6, float(spot))
    k = max(1e-6, float(strike))
    sigma = max(1e-4, float(iv))
    r = float(rate)

    sqrt_t = math.sqrt(t)
    d1 = (math.log(s / k) + (r + 0.5 * sigma * sigma) * t) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t

    pdf_d1 = _norm_pdf(d1)
    disc_k = k * math.exp(-r * t)

    if opt == "call":
        price = s * _norm_cdf(d1) - disc_k * _norm_cdf(d2)
        delta = _norm_cdf(d1)
        theta_annual = -(s * pdf_d1 * sigma) / (2.0 * sqrt_t) - r * disc_k * _norm_cdf(d2)
        rho = disc_k * t * _norm_cdf(d2) / 100.0
    else:
        price = disc_k * _norm_cdf(-d2) - s * _norm_cdf(-d1)
        delta = _norm_cdf(d1) - 1.0
        theta_annual = -(s * pdf_d1 * sigma) / (2.0 * sqrt_t) + r * disc_k * _norm_cdf(-d2)
        rho = -disc_k * t * _norm_cdf(-d2) / 100.0

    gamma = pdf_d1 / (s * sigma * sqrt_t)
    vega = (s * pdf_d1 * sqrt_t) / 100.0  # per 1% IV move
    theta_daily = theta_annual / 365.0

    return {
        "option_type": opt,
        "spot": round(s, 4),
        "strike": round(k, 4),
        "dte": round(float(dte), 2),
        "iv": round(sigma, 4),
        "theoretical_price": round(max(0.0, price), 4),
        "delta": round(delta, 4),
        "gamma": round(gamma, 5),
        "theta_daily": round(theta_daily, 4),
        "vega_1pct": round(vega, 4),
        "rho_1pct": round(rho, 4),
    }


def _expiration_payoff(strategy: Dict[str, Any], price_at_exp: float) -> float:
    spot0 = float(strategy["spot"])
    shares = int(strategy.get("underlying_shares", 0))
    pnl = shares * (price_at_exp - spot0)

    for leg in strategy.get("legs", []) or []:
        qty = int(leg.get("contracts", 1))  # positive=long, negative=short
        mult = int(leg.get("multiplier", 100))
        k = float(leg["strike"])
        prem = float(leg["premium"])
        opt = str(leg["type"]).lower()
        intrinsic = max(0.0, price_at_exp - k) if opt == "call" else max(0.0, k - price_at_exp)
        pnl += qty * mult * (intrinsic - prem)
    return pnl


def analyze_strategy(strategy: Dict[str, Any]) -> Dict[str, Any]:
    spot = float(strategy["spot"])
    rate = float(strategy.get("risk_free_rate", 0.045))
    equity = float(strategy.get("account_equity_usd", 25000.0))
    max_risk_pct = float(strategy.get("max_risk_pct", 2.0))
    shares = int(strategy.get("underlying_shares", 0))
    legs = strategy.get("legs", []) or []

    # Aggregate net Greeks & net premium debit/credit
    net_delta = float(shares)
    net_gamma = 0.0
    net_theta = 0.0
    net_vega = 0.0
    net_cashflow = 0.0  # negative = debit paid, positive = credit received
    short_call_shares = 0
    long_call_shares = 0
    min_short_dte: Optional[float] = None

    leg_details: List[Dict[str, Any]] = []
    strikes: List[float] = [spot]

    for leg in legs:
        qty = int(leg.get("contracts", 1))
        mult = int(leg.get("multiplier", 100))
        k = float(leg["strike"])
        dte = float(leg.get("dte", 30))
        iv = float(leg.get("iv", 0.30))
        prem = float(leg["premium"])
        opt = str(leg["type"]).lower()
        strikes.append(k)

        g = price_bsm(opt, spot, k, dte, iv, rate)
        net_delta += qty * mult * g["delta"]
        net_gamma += qty * mult * g["gamma"]
        net_theta += qty * mult * g["theta_daily"]
        net_vega += qty * mult * g["vega_1pct"]
        net_cashflow += -qty * mult * prem

        if opt == "call":
            if qty < 0:
                short_call_shares += abs(qty) * mult
            elif qty > 0:
                long_call_shares += qty * mult

        if qty < 0:
            min_short_dte = dte if min_short_dte is None else min(min_short_dte, dte)

        leg_details.append({**leg, "bsm_fair_value": g["theoretical_price"], "delta": g["delta"], "theta_daily": g["theta_daily"]})

    # Sample payoff curve across [0.01, max(3*spot, 2*max_strike)]
    hi = max(spot * 3.0, max(strikes) * 2.0)
    grid = [round((hi * i) / 600.0, 2) for i in range(1, 601)]
    grid = sorted(set(grid + strikes + [0.01]))
    payoffs = [_expiration_payoff(strategy, px) for px in grid]

    # Check undefined upside risk (naked short calls)
    has_unlimited_upside_loss = short_call_shares > (max(0, shares) + long_call_shares)

    max_profit = round(max(payoffs), 2)
    min_payoff = round(min(payoffs), 2)
    max_loss = None if has_unlimited_upside_loss else round(max(0.0, -min_payoff), 2)

    # Approximate breakeven prices where payoff crosses 0
    breakevens: List[float] = []
    for i in range(len(grid) - 1):
        y1, y2 = payoffs[i], payoffs[i + 1]
        if y1 == 0:
            breakevens.append(round(grid[i], 2))
        elif (y1 < 0 < y2) or (y1 > 0 > y2):
            frac = abs(y1) / (abs(y1) + abs(y2))
            be = grid[i] + frac * (grid[i + 1] - grid[i])
            breakevens.append(round(be, 2))
    breakevens = sorted(set(breakevens))

    findings: List[RiskFinding] = []

    # OPT-001: Undefined / unlimited naked short call risk
    if has_unlimited_upside_loss:
        findings.append(
            RiskFinding(
                "OPT-001",
                "CRITICAL",
                "Undefined / unlimited upside loss from unhedged short call(s)",
                f"short_call_shares={short_call_shares} > covered_shares+long_calls={max(0, shares) + long_call_shares}",
                "Convert naked short call into a defined-risk vertical call spread or cover with underlying shares.",
            )
        )

    # OPT-002: Account risk ceiling breach
    max_allowed_loss = round(equity * (max_risk_pct / 100.0), 2)
    if max_loss is not None and max_loss > max_allowed_loss:
        findings.append(
            RiskFinding(
                "OPT-002",
                "CRITICAL",
                f"Strategy max loss (${max_loss:,.2f}) exceeds {max_risk_pct}% account risk cap (${max_allowed_loss:,.2f})",
                f"max_loss_usd={max_loss}, cap={max_allowed_loss}",
                "Reduce contract quantity or tighten spread width so max loss stays <= 2% of account equity.",
            )
        )

    # OPT-003: Gamma / pin risk near expiration (DTE <= 7)
    if min_short_dte is not None and min_short_dte <= 7.0:
        findings.append(
            RiskFinding(
                "OPT-003",
                "HIGH",
                f"Short option leg within 7-day gamma/pin-risk window (DTE={min_short_dte})",
                f"min_short_dte={min_short_dte}",
                "Close or roll short options before 7 DTE to avoid sharp gamma spikes and assignment pin risk.",
            )
        )

    # OPT-004: Unfavorable risk-reward skew (> 4:1)
    if max_loss is not None and max_profit > 0 and (max_loss / max_profit) > 4.0:
        rr = round(max_loss / max_profit, 2)
        findings.append(
            RiskFinding(
                "OPT-004",
                "MEDIUM",
                f"Steep risk-to-reward asymmetry ({rr}:1 loss-to-profit ratio)",
                f"max_loss=${max_loss}, max_profit=${max_profit}",
                "Widen reward potential or move short strikes closer to improve expectancy.",
            )
        )

    # OPT-005: Heavy negative daily Theta drag (> 0.15% equity/day)
    if net_theta < -(equity * 0.0015):
        findings.append(
            RiskFinding(
                "OPT-005",
                "LOW",
                f"High negative daily Theta decay (${net_theta:.2f}/day)",
                f"net_theta_daily=${net_theta:.2f}",
                "Offset time decay by selling an OTM leg (vertical/calendar spread) or using longer DTE.",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "RISK_APPROVED"
    elif score >= 60 and crit_count == 0:
        verdict = "SIZE_CAUTION"
    else:
        verdict = "RISK_LIMIT_BREACHED"

    return {
        "strategy_name": strategy.get("strategy_name", "Unnamed Options Strategy"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "spot": spot,
            "net_cashflow_usd": round(net_cashflow, 2),
            "max_profit_usd": max_profit,
            "max_loss_usd": "UNLIMITED" if max_loss is None else max_loss,
            "breakeven_prices": breakevens,
            "risk_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "net_greeks": {
            "delta_shares": round(net_delta, 2),
            "gamma": round(net_gamma, 4),
            "theta_daily_usd": round(net_theta, 2),
            "vega_1pct_usd": round(net_vega, 2),
        },
        "legs": leg_details,
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    g = report["net_greeks"]
    ml_str = f"${s['max_loss_usd']:,.2f}" if isinstance(s["max_loss_usd"], (int, float)) else str(s["max_loss_usd"])
    lines = [
        f"# Options Payoff, Greeks & Risk Report: `{report['strategy_name']}`",
        "",
        f"- **Risk Score:** **{s['risk_score']} / 100** (`{s['verdict']}`)",
        f"- **Spot:** `${s['spot']:,.2f}` | **Net Entry Cashflow:** `${s['net_cashflow_usd']:+,.2f}`",
        f"- **Max Profit:** `${s['max_profit_usd']:,.2f}` | **Max Loss:** `{ml_str}` | **Breakevens:** `{s['breakeven_prices']}`",
        f"- **Net Portfolio Greeks:** Delta `{g['delta_shares']}` | Gamma `{g['gamma']}` | Theta `${g['theta_daily_usd']:+.2f}/day` | Vega `${g['vega_1pct_usd']:+.2f}/1% IV`",
        "",
        "## Risk Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | Defined-risk position within all equity & gamma guardrails | 0 breaches | Risk-approved for sizing discipline. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_demo_strategy() -> Dict[str, Any]:
    return {
        "strategy_name": "AAPL Bull Call Debit Spread (35 DTE)",
        "spot": 200.0,
        "risk_free_rate": 0.045,
        "account_equity_usd": 25000.0,
        "max_risk_pct": 2.0,
        "underlying_shares": 0,
        "legs": [
            {"type": "call", "strike": 200.0, "contracts": 1, "premium": 6.20, "dte": 35, "iv": 0.28, "multiplier": 100},
            {"type": "call", "strike": 210.0, "contracts": -1, "premium": 2.40, "dte": 35, "iv": 0.26, "multiplier": 100},
        ],
    }


def run_self_test() -> int:
    print("[-] Running Options Greeks & Spread Payoff Risk Engine Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Black-Scholes-Merton Pricing & Put-Call Parity Check
        c = price_bsm("call", spot=100, strike=100, dte=30, iv=0.30, rate=0.05)
        p = price_bsm("put", spot=100, strike=100, dte=30, iv=0.30, rate=0.05)
        parity_diff = abs((c["theoretical_price"] - p["theoretical_price"]) - (100.0 - 100.0 * math.exp(-0.05 * 30 / 365.0)))
        assert parity_diff < 0.01 and 0.50 < c["delta"] < 0.56
        print(f"  [1] BSM Put-Call Parity & Greeks: PASS (Call=${c['theoretical_price']}, Delta={c['delta']}, ParityErr={parity_diff:.5f})")

        # Test 2: Defined-Risk Bull Call Spread -> RISK_APPROVED (100/100)
        good = build_demo_strategy()
        s_file = tmp_dir / "strategy.json"
        s_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = analyze_strategy(good)
        assert ok_rep["summary"]["verdict"] == "RISK_APPROVED" and ok_rep["summary"]["risk_score"] == 100
        assert ok_rep["summary"]["max_loss_usd"] == 380.0 and ok_rep["summary"]["max_profit_usd"] == 620.0
        print(f"  [2] Defined-Risk Spread Audit   : PASS (Score: 100, MaxLoss=$380, MaxProfit=$620)")

        # Test 3: Naked Short Call + 3 DTE Gamma Pin Risk -> RISK_LIMIT_BREACHED
        naked = {
            "strategy_name": "Naked Short Call 3 DTE",
            "spot": 200.0,
            "account_equity_usd": 10000.0,
            "max_risk_pct": 2.0,
            "legs": [
                {"type": "call", "strike": 205.0, "contracts": -2, "premium": 1.10, "dte": 3, "iv": 0.40, "multiplier": 100},
            ],
        }
        bad_rep = analyze_strategy(naked)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "RISK_LIMIT_BREACHED"
        assert bad_rep["summary"]["max_loss_usd"] == "UNLIMITED"
        assert {"OPT-001", "OPT-003"}.issubset(rules)
        print(f"  [3] Naked Short & Gamma Gate    : PASS (MaxLoss=UNLIMITED, Rules: {sorted(rules)})")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(ok_rep)
        assert "Net Portfolio Greeks" in md and "RISK_APPROVED" in md
        print(f"  [4] Markdown Payoff Report      : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(s_file).name == "strategy.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="options-greeks-engine",
        description="Zero-dependency offline Options Greeks, Covered-Call & Spread Payoff Risk Engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a defined-risk Bull Call Spread strategy.json")
    p_init.add_argument("--out", required=True, help="Output JSON path")

    p_opt = sub.add_parser("price-option", help="Compute Black-Scholes-Merton price and all 5 Greeks")
    p_opt.add_argument("--type", required=True, choices=["call", "put"], help="Option type")
    p_opt.add_argument("--spot", type=float, required=True, help="Underlying spot price")
    p_opt.add_argument("--strike", type=float, required=True, help="Option strike price")
    p_opt.add_argument("--dte", type=float, required=True, help="Days to expiration")
    p_opt.add_argument("--iv", type=float, required=True, help="Implied volatility (e.g. 0.30 for 30%)")
    p_opt.add_argument("--rate", type=float, default=0.045, help="Risk-free interest rate (default 0.045)")

    p_an = sub.add_parser("analyze-strategy", help="Analyze multi-leg payoff, net Greeks & risk guardrails")
    p_an.add_argument("--strategy", required=True, help="Path to strategy.json")
    p_an.add_argument("--out", help="Optional JSON report output path")
    p_an.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_demo_strategy(), indent=2), encoding="utf-8")
        print(f"[+] Created demo options strategy: {out_p}")
        return 0

    if args.command == "price-option":
        print(json.dumps(price_bsm(args.type, args.spot, args.strike, args.dte, args.iv, args.rate), indent=2))
        return 0

    if args.command == "analyze-strategy":
        strat = json.loads(_ensure_safe_file(pathlib.Path(args.strategy)).read_text(encoding="utf-8"))
        rep = analyze_strategy(strat)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "RISK_LIMIT_BREACHED" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
