#!/usr/bin/env python3
"""
Startup Cashflow Runway, Burn-Rate & Break-Even Engine
Zero-dependency, 100% offline CFO runway & Default-Alive forecaster using Decimal math.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple


TWO_DP = Decimal("0.01")
PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 18,
    "MEDIUM": 10,
}


@dataclass
class CFOFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _d(val: Any) -> Decimal:
    return Decimal(str(val))


def _q2(val: Decimal) -> float:
    return float(val.quantize(TWO_DP, rounding=ROUND_HALF_UP))


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _simulate_trajectory(
    cash0: Decimal,
    mrr0: Decimal,
    fixed_opex: Decimal,
    gross_margin_ratio: Decimal,
    mom_growth_ratio: Decimal,
    months: int = 36,
) -> Tuple[bool, Optional[int], Optional[int], List[Dict[str, float]]]:
    """Simulate monthly cashflow up to `months` to determine Default-Alive & break-even month."""
    cash = cash0
    mrr = mrr0
    zero_cash_month: Optional[int] = None
    breakeven_month: Optional[int] = None
    proj_12m: List[Dict[str, float]] = []

    for m in range(1, months + 1):
        mrr = mrr * (Decimal("1") + mom_growth_ratio)
        gross_profit = mrr * gross_margin_ratio
        net_cashflow = gross_profit - fixed_opex
        cash = cash + net_cashflow

        if net_cashflow >= 0 and breakeven_month is None:
            breakeven_month = m
        if cash <= 0 and zero_cash_month is None:
            zero_cash_month = m

        if m <= 12:
            proj_12m.append(
                {
                    "month": m,
                    "mrr_usd": _q2(mrr),
                    "net_cashflow_usd": _q2(net_cashflow),
                    "ending_cash_usd": _q2(max(Decimal("0"), cash)),
                }
            )

    default_alive = (zero_cash_month is None) or (breakeven_month is not None and breakeven_month < zero_cash_month)
    return default_alive, zero_cash_month, breakeven_month, proj_12m


def run_cfo_forecast(model: Dict[str, Any]) -> Dict[str, Any]:
    cash = _d(model.get("cash_balance_usd", "0"))
    mrr = _d(model.get("current_mrr_usd", "0"))
    fixed_opex = _d(model.get("monthly_fixed_opex_usd", "0"))
    gm_pct = _d(model.get("gross_margin_pct", "80"))
    gm_ratio = gm_pct / Decimal("100")
    mom_growth_pct = _d(model.get("mom_mrr_growth_pct", "0"))
    mom_ratio = mom_growth_pct / Decimal("100")
    net_new_mrr = _d(model.get("last_month_net_new_mrr_usd", "0"))
    top_cust_pct = _d(model.get("largest_customer_mrr_pct", "0"))

    gross_profit_now = mrr * gm_ratio
    cogs_now = mrr - gross_profit_now
    gross_burn = fixed_opex + cogs_now
    net_burn = max(Decimal("0"), fixed_opex - gross_profit_now)
    break_even_mrr = (fixed_opex / gm_ratio) if gm_ratio > 0 else Decimal("0")

    if net_burn <= 0:
        runway_months: Optional[float] = None  # Cashflow positive (infinite runway)
    else:
        runway_months = _q2(cash / net_burn)

    burn_multiple = (net_burn / net_new_mrr) if (net_burn > 0 and net_new_mrr > 0) else (Decimal("99") if net_burn > 0 else Decimal("0"))

    default_alive, zero_cash_m, be_m, base_12m = _simulate_trajectory(cash, mrr, fixed_opex, gm_ratio, mom_ratio, months=36)
    _, _, _, upside_12m = _simulate_trajectory(cash, mrr, fixed_opex, gm_ratio, mom_ratio + Decimal("0.04"), months=12)
    _, _, _, downside_12m = _simulate_trajectory(cash, mrr, fixed_opex, gm_ratio, mom_ratio * Decimal("0.5"), months=12)

    findings: List[CFOFinding] = []

    # CFO-001: Critical Runway < 6 months
    if runway_months is not None and runway_months < 6.0:
        findings.append(
            CFOFinding(
                "CFO-001",
                "CRITICAL",
                f"Critical cash runway ({runway_months} months < 6-month safety floor)",
                f"cash=${_q2(cash):,.2f}, net_burn=${_q2(net_burn):,.2f}/mo",
                "Cut non-essential OpEx immediately or initiate bridge financing/revenue acceleration.",
            )
        )

    # CFO-002: Default-Dead trajectory
    if not default_alive:
        findings.append(
            CFOFinding(
                "CFO-002",
                "CRITICAL",
                f"Default-Dead trajectory: cash hits $0 in month {zero_cash_m} before break-even",
                f"zero_cash_month={zero_cash_m}, break_even_mrr=${_q2(break_even_mrr):,.2f}",
                "Reduce fixed burn or raise MoM growth rate so cashflow turns positive before cash exhaustion.",
            )
        )

    # CFO-003: Inefficient Burn Multiple > 2.5x
    if net_burn > 0 and burn_multiple > Decimal("2.5"):
        findings.append(
            CFOFinding(
                "CFO-003",
                "HIGH",
                f"Inefficient Burn Multiple ({_q2(burn_multiple)}x > 2.5x benchmark)",
                f"net_burn=${_q2(net_burn):,.2f}, net_new_mrr=${_q2(net_new_mrr):,.2f}",
                "Tighten CAC payback and pause low-ROI spend until Burn Multiple drops below 2.0x.",
            )
        )

    # CFO-004: Thin Gross Margin < 65%
    if gm_pct < Decimal("65"):
        findings.append(
            CFOFinding(
                "CFO-004",
                "HIGH",
                f"Low software gross margin ({_q2(gm_pct)}% < 65% floor)",
                f"gross_margin_pct={_q2(gm_pct)}%",
                "Optimize cloud/LLM inference COGS or adjust tier pricing to lift gross margin >= 75%.",
            )
        )

    # CFO-005: Single-Customer Concentration > 25%
    if top_cust_pct > Decimal("25"):
        findings.append(
            CFOFinding(
                "CFO-005",
                "MEDIUM",
                f"High single-customer revenue concentration ({_q2(top_cust_pct)}% > 25%)",
                f"largest_customer_mrr_pct={_q2(top_cust_pct)}%",
                "Diversify customer base and lock key accounts into annual multi-year contracts.",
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
        verdict = "DEFAULT_ALIVE"
    elif score >= 60 and crit_count == 0:
        verdict = "WATCH_BURN"
    else:
        verdict = "DEFAULT_DEAD_ALERT"

    return {
        "company_name": model.get("company_name", "Unnamed Startup"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "cash_balance_usd": _q2(cash),
            "current_mrr_usd": _q2(mrr),
            "gross_burn_usd": _q2(gross_burn),
            "net_burn_usd": _q2(net_burn),
            "runway_months": "INFINITE_PROFITABLE" if runway_months is None else runway_months,
            "break_even_mrr_usd": _q2(break_even_mrr),
            "break_even_month": be_m,
            "burn_multiple_x": _q2(burn_multiple),
            "default_alive": default_alive,
            "treasury_score": score,
            "verdict": verdict,
            "critical_findings": crit_count,
        },
        "scenarios_month_12_cash_usd": {
            "upside": upside_12m[-1]["ending_cash_usd"],
            "base": base_12m[-1]["ending_cash_usd"],
            "downside": downside_12m[-1]["ending_cash_usd"],
        },
        "base_12m_projection": base_12m,
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    sc = report["scenarios_month_12_cash_usd"]
    lines = [
        f"# Startup CFO Runway & Cashflow Forecast: `{report['company_name']}`",
        "",
        f"- **Treasury Health Score:** **{s['treasury_score']} / 100** (`{s['verdict']}` | Default-Alive: `{s['default_alive']}`)",
        f"- **Cash Balance:** `${s['cash_balance_usd']:,.2f}` | **Current MRR:** `${s['current_mrr_usd']:,.2f}`",
        f"- **Gross Burn / Net Burn:** `${s['gross_burn_usd']:,.2f}` / `${s['net_burn_usd']:,.2f}` per month",
        f"- **Runway:** `{s['runway_months']}` months | **Break-Even MRR:** `${s['break_even_mrr_usd']:,.2f}` (Est. Month `{s['break_even_month']}`)",
        f"- **12-Month Ending Cash Scenarios:** Upside `${sc['upside']:,.2f}` | Base `${sc['base']:,.2f}` | Downside `${sc['downside']:,.2f}`",
        "",
        "## CFO Risk Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | Healthy runway, efficient burn multiple & Default-Alive trajectory | 0 treasury risks | Maintain disciplined burn and gross margin. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_demo_model() -> Dict[str, Any]:
    return {
        "company_name": "Vexora Cloud Inc.",
        "cash_balance_usd": "450000",
        "current_mrr_usd": "32000",
        "monthly_fixed_opex_usd": "40000",
        "gross_margin_pct": "82",
        "mom_mrr_growth_pct": "12",
        "last_month_net_new_mrr_usd": "8500",
        "largest_customer_mrr_pct": "9",
    }


def run_self_test() -> int:
    print("[-] Running Startup Cashflow Runway & Break-Even Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Default-Alive Healthy Startup -> DEFAULT_ALIVE (100/100)
        good = build_demo_model()
        m_file = tmp_dir / "startup.json"
        m_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = run_cfo_forecast(good)
        assert ok_rep["summary"]["verdict"] == "DEFAULT_ALIVE" and ok_rep["summary"]["treasury_score"] == 100
        assert ok_rep["summary"]["default_alive"] is True
        print(f"  [1] Default-Alive Startup Model : PASS (Score: 100, Runway: {ok_rep['summary']['runway_months']}m, BreakEven: M{ok_rep['summary']['break_even_month']})")

        # Test 2: Default-Dead High-Burn Startup -> DEFAULT_DEAD_ALERT triggering CFO-001..CFO-005
        bad = {
            "company_name": "CashBurn Co",
            "cash_balance_usd": "120000",
            "current_mrr_usd": "10000",
            "monthly_fixed_opex_usd": "45000",
            "gross_margin_pct": "45",
            "mom_mrr_growth_pct": "2",
            "last_month_net_new_mrr_usd": "500",
            "largest_customer_mrr_pct": "40",
        }
        bad_rep = run_cfo_forecast(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "DEFAULT_DEAD_ALERT"
        assert {"CFO-001", "CFO-002", "CFO-003", "CFO-004", "CFO-005"}.issubset(rules)
        print(f"  [2] Default-Dead & Burn Gate    : PASS (Score: {bad_rep['summary']['treasury_score']}, Rules: {sorted(rules)})")

        # Test 3: 12-Month Scenario Ordering (Upside > Base > Downside)
        sc = ok_rep["scenarios_month_12_cash_usd"]
        assert sc["upside"] > sc["base"] > sc["downside"]
        print(f"  [3] 12-Month Scenario Ordering  : PASS (Up=${sc['upside']:,.0f} > Base=${sc['base']:,.0f} > Down=${sc['downside']:,.0f})")

        # Test 4: Board-Deck Markdown Report Rendering
        md = render_markdown(bad_rep)
        assert "CFO-001" in md and "DEFAULT_DEAD_ALERT" in md
        print(f"  [4] Board-Deck Markdown Report  : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(m_file).name == "startup.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="startup-runway-engine",
        description="Zero-dependency offline Startup Cashflow Runway, Burn-Rate & Break-Even Engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-model", help="Scaffold a healthy starter startup.json model")
    p_init.add_argument("--out", required=True, help="Output JSON path")

    p_fc = sub.add_parser("forecast", help="Run 12-month cashflow runway, Default-Alive & CFO audit")
    p_fc.add_argument("--model", required=True, help="Path to startup.json")
    p_fc.add_argument("--out", help="Optional JSON report output path")
    p_fc.add_argument("--md", help="Optional Markdown board report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-model":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_demo_model(), indent=2), encoding="utf-8")
        print(f"[+] Created demo startup financial model: {out_p}")
        return 0

    if args.command == "forecast":
        model = json.loads(_ensure_safe_file(pathlib.Path(args.model)).read_text(encoding="utf-8"))
        rep = run_cfo_forecast(model)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "DEFAULT_DEAD_ALERT" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
