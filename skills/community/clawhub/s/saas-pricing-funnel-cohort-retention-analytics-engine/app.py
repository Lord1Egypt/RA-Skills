#!/usr/bin/env python3
"""
SaaS Pricing, Funnel & Cohort Retention Analytics Engine
Zero-dependency, 100% offline SaaS unit economics, cohort retention, funnel,
and pricing elasticity CLI using exact Decimal arithmetic.
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple


TWO_DP = Decimal("0.01")


def _d(val: Any) -> Decimal:
    return Decimal(str(val).strip())


def _q2(val: Decimal) -> float:
    return float(val.quantize(TWO_DP, rounding=ROUND_HALF_UP))


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to read symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _load_subscriptions(csv_path: pathlib.Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            rows.append(
                {
                    "customer_id": r["customer_id"].strip(),
                    "cohort_month": r["cohort_month"].strip(),
                    "plan": r.get("plan", "Standard").strip(),
                    "start_mrr": _d(r["start_mrr"]),
                    "current_mrr": _d(r["current_mrr"]),
                    "months_active": int(r.get("months_active", 1)),
                    "status": r["status"].strip().lower(),  # active | churned
                }
            )
    return rows


def _load_funnel(csv_path: pathlib.Path) -> List[Dict[str, Any]]:
    stages: List[Dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            stages.append(
                {
                    "stage": r["stage"].strip(),
                    "users": int(r["users"]),
                }
            )
    return stages


def compute_saas_analytics(
    subs: List[Dict[str, Any]],
    funnel: Optional[List[Dict[str, Any]]] = None,
    economics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    econ = economics or {}
    cac = _d(econ.get("cac_usd", "450"))
    gross_margin = _d(econ.get("gross_margin_pct", "80")) / Decimal("100")

    total_customers = len(subs)
    active_subs = [s for s in subs if s["status"] == "active"]
    churned_subs = [s for s in subs if s["status"] != "active"]

    starting_mrr = sum((s["start_mrr"] for s in subs), Decimal("0"))
    current_mrr = sum((s["current_mrr"] for s in active_subs), Decimal("0"))
    arr = current_mrr * Decimal("12")

    churned_mrr = sum((s["start_mrr"] for s in churned_subs), Decimal("0"))
    expansion_mrr = sum(
        (max(Decimal("0"), s["current_mrr"] - s["start_mrr"]) for s in active_subs),
        Decimal("0"),
    )
    contraction_mrr = sum(
        (max(Decimal("0"), s["start_mrr"] - s["current_mrr"]) for s in active_subs),
        Decimal("0"),
    )

    arpa = (current_mrr / Decimal(len(active_subs))) if active_subs else Decimal("0")
    logo_churn_rate = (Decimal(len(churned_subs)) / Decimal(total_customers)) if total_customers else Decimal("0")
    logo_churn_pct = logo_churn_rate * Decimal("100")

    if starting_mrr > 0:
        grr_pct = min(
            Decimal("100"),
            ((starting_mrr - churned_mrr - contraction_mrr) / starting_mrr) * Decimal("100"),
        )
        nrr_pct = (
            (starting_mrr + expansion_mrr - contraction_mrr - churned_mrr) / starting_mrr
        ) * Decimal("100")
    else:
        grr_pct = Decimal("0")
        nrr_pct = Decimal("0")

    # Effective monthly churn floor of 0.5% for finite LTV when zero churn in sample
    eff_churn = max(logo_churn_rate, Decimal("0.005"))
    ltv = (arpa * gross_margin) / eff_churn if arpa > 0 else Decimal("0")
    ltv_cac_ratio = (ltv / cac) if cac > 0 else Decimal("0")
    cac_payback_months = (cac / (arpa * gross_margin)) if (arpa * gross_margin) > 0 else Decimal("0")

    # Cohort retention matrix (M0..M3)
    cohort_groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for s in subs:
        cohort_groups[s["cohort_month"]].append(s)

    cohorts: List[Dict[str, Any]] = []
    for c_month in sorted(cohort_groups.keys()):
        members = cohort_groups[c_month]
        size = len(members)
        m_rates = {}
        for m in (0, 1, 2, 3):
            retained = sum(1 for x in members if x["months_active"] >= m and (m == 0 or x["status"] == "active" or x["months_active"] > m))
            m_rates[f"M{m}"] = _q2((Decimal(retained) / Decimal(size)) * Decimal("100")) if size else 0.0
        cohorts.append({"cohort": c_month, "size": size, "retention_pct": m_rates})

    # Funnel conversion diagnostics
    funnel_analysis: List[Dict[str, Any]] = []
    worst_bottleneck: Optional[Dict[str, Any]] = None
    if funnel and len(funnel) >= 2:
        top_users = funnel[0]["users"]
        max_drop = -1.0
        for idx, st in enumerate(funnel):
            prev_users = funnel[idx - 1]["users"] if idx > 0 else st["users"]
            step_conv = round((st["users"] / prev_users) * 100.0, 2) if prev_users else 0.0
            overall_conv = round((st["users"] / top_users) * 100.0, 2) if top_users else 0.0
            drop_pct = round(100.0 - step_conv, 2) if idx > 0 else 0.0
            entry = {
                "stage": st["stage"],
                "users": st["users"],
                "step_conversion_pct": step_conv,
                "overall_conversion_pct": overall_conv,
                "drop_off_pct": drop_pct,
            }
            funnel_analysis.append(entry)
            if idx > 0 and drop_pct > max_drop:
                max_drop = drop_pct
                worst_bottleneck = {
                    "from_stage": funnel[idx - 1]["stage"],
                    "to_stage": st["stage"],
                    "drop_off_pct": drop_pct,
                }

    # Deterministic 0-100 SaaS Growth Health Score
    score = 0
    # NRR (max 30 pts)
    if nrr_pct >= 110:
        score += 30
    elif nrr_pct >= 100:
        score += 24
    elif nrr_pct >= 90:
        score += 15
    else:
        score += 5

    # GRR (max 20 pts)
    if grr_pct >= 90:
        score += 20
    elif grr_pct >= 80:
        score += 12
    else:
        score += 4

    # LTV:CAC (max 25 pts)
    if ltv_cac_ratio >= 3:
        score += 25
    elif ltv_cac_ratio >= 2:
        score += 15
    else:
        score += 5

    # CAC Payback (max 15 pts)
    if 0 < cac_payback_months <= 12:
        score += 15
    elif cac_payback_months <= 18:
        score += 9
    else:
        score += 3

    # Logo churn (max 10 pts)
    if logo_churn_pct <= 5:
        score += 10
    elif logo_churn_pct <= 12:
        score += 6
    else:
        score += 2

    if score >= 80:
        verdict = "ELITE_SAAS"
    elif score >= 60:
        verdict = "HEALTHY_GROWTH"
    else:
        verdict = "CHURN_RISK"

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_customers": total_customers,
            "active_customers": len(active_subs),
            "churned_customers": len(churned_subs),
            "current_mrr_usd": _q2(current_mrr),
            "arr_usd": _q2(arr),
            "arpa_usd": _q2(arpa),
            "expansion_mrr_usd": _q2(expansion_mrr),
            "churned_mrr_usd": _q2(churned_mrr),
            "grr_pct": _q2(grr_pct),
            "nrr_pct": _q2(nrr_pct),
            "logo_churn_pct": _q2(logo_churn_pct),
            "cac_usd": _q2(cac),
            "ltv_usd": _q2(ltv),
            "ltv_cac_ratio": _q2(ltv_cac_ratio),
            "cac_payback_months": _q2(cac_payback_months),
            "health_score": score,
            "verdict": verdict,
        },
        "cohorts": cohorts,
        "funnel": funnel_analysis,
        "funnel_bottleneck": worst_bottleneck,
    }


def simulate_pricing_change(
    subs: List[Dict[str, Any]],
    price_change_pct: float,
    expected_churn_pct: float,
) -> Dict[str, Any]:
    active_subs = [s for s in subs if s["status"] == "active"]
    base_mrr = sum((s["current_mrr"] for s in active_subs), Decimal("0"))
    price_mult = Decimal("1") + (_d(price_change_pct) / Decimal("100"))
    retention_mult = max(Decimal("0"), Decimal("1") - (_d(expected_churn_pct) / Decimal("100")))
    projected_mrr = base_mrr * price_mult * retention_mult
    mrr_delta = projected_mrr - base_mrr
    arr_delta = mrr_delta * Decimal("12")
    net_lift_pct = ((mrr_delta / base_mrr) * Decimal("100")) if base_mrr > 0 else Decimal("0")
    return {
        "active_customers": len(active_subs),
        "price_change_pct": price_change_pct,
        "expected_churn_pct": expected_churn_pct,
        "baseline_mrr_usd": _q2(base_mrr),
        "projected_mrr_usd": _q2(projected_mrr),
        "mrr_delta_usd": _q2(mrr_delta),
        "arr_delta_usd": _q2(arr_delta),
        "net_lift_pct": _q2(net_lift_pct),
        "recommendation": "PROCEED_WITH_PRICE_INCREASE" if mrr_delta > 0 else "HOLD_PRICING_CHURN_TOO_HIGH",
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# SaaS Unit Economics, Cohort & Funnel Report",
        "",
        f"- **SaaS Health Score:** **{s['health_score']} / 100** (`{s['verdict']}`)",
        f"- **MRR / ARR:** **${s['current_mrr_usd']:,.2f} / mo** (**${s['arr_usd']:,.2f} ARR**)",
        f"- **Active / Churned Customers:** {s['active_customers']} active / {s['churned_customers']} churned (ARPA: `${s['arpa_usd']:,.2f}`)",
        f"- **GRR / NRR:** `{s['grr_pct']}%` GRR | `{s['nrr_pct']}%` NRR",
        f"- **LTV:CAC / Payback:** `{s['ltv_cac_ratio']}x` (`LTV ${s['ltv_usd']:,.2f}` vs `CAC ${s['cac_usd']:,.2f}`) | `{s['cac_payback_months']} mo` payback",
        "",
        "## Monthly Cohort Retention (%)",
        "",
        "| Cohort | Size | M0 | M1 | M2 | M3 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for c in report["cohorts"]:
        r = c["retention_pct"]
        lines.append(f"| `{c['cohort']}` | {c['size']} | {r['M0']}% | {r['M1']}% | {r['M2']}% | {r['M3']}% |")

    if report["funnel"]:
        lines.extend([
            "",
            "## Acquisition & Activation Funnel",
            "",
            "| Stage | Users | Step Conv. | Overall Conv. | Drop-Off |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ])
        for f in report["funnel"]:
            lines.append(
                f"| {f['stage']} | {f['users']:,} | {f['step_conversion_pct']}% | {f['overall_conversion_pct']}% | {f['drop_off_pct']}% |"
            )
        if report["funnel_bottleneck"]:
            b = report["funnel_bottleneck"]
            lines.append(f"\n> **Primary Funnel Bottleneck:** `{b['from_stage']} -> {b['to_stage']}` ({b['drop_off_pct']}% drop-off)")

    return "\n".join(lines) + "\n"


def scaffold_demo(out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    subs_path = out_dir / "subscriptions.csv"
    funnel_path = out_dir / "funnel_events.csv"
    econ_path = out_dir / "unit_economics.json"

    subs_csv = """customer_id,cohort_month,plan,start_mrr,current_mrr,months_active,status
C001,2026-01,Pro,199,299,4,active
C002,2026-01,Pro,199,249,4,active
C003,2026-01,Team,499,699,4,active
C004,2026-01,Starter,99,99,2,churned
C005,2026-02,Pro,199,299,3,active
C006,2026-02,Team,499,599,3,active
C007,2026-02,Pro,199,199,3,active
C008,2026-03,Team,499,549,2,active
C009,2026-03,Pro,199,199,2,active
C010,2026-03,Pro,199,199,2,active
"""
    funnel_csv = """stage,users
Website Visit,10000
Signup,1200
Activated,420
Trial Started,300
Paid Customer,90
"""
    econ_json = {"cac_usd": 480, "gross_margin_pct": 82}

    subs_path.write_text(subs_csv, encoding="utf-8")
    funnel_path.write_text(funnel_csv, encoding="utf-8")
    econ_path.write_text(json.dumps(econ_json, indent=2), encoding="utf-8")
    return subs_path, funnel_path, econ_path


def run_self_test() -> int:
    print("[-] Running SaaS Pricing, Funnel & Cohort Analytics Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Elite SaaS Dataset (init-demo -> analyze)
        subs_p, funnel_p, econ_p = scaffold_demo(tmp_dir / "demo")
        subs = _load_subscriptions(subs_p)
        funnel = _load_funnel(funnel_p)
        econ = json.loads(econ_p.read_text(encoding="utf-8"))
        rep = compute_saas_analytics(subs, funnel, econ)
        assert rep["summary"]["verdict"] == "ELITE_SAAS", f"Unexpected verdict: {rep['summary']}"
        assert rep["summary"]["nrr_pct"] > 110.0
        assert rep["summary"]["ltv_cac_ratio"] >= 3.0
        print(
            f"  [1] Elite SaaS Unit Economics  : PASS (Score: {rep['summary']['health_score']}, NRR: {rep['summary']['nrr_pct']}%, ARR: ${rep['summary']['arr_usd']:,.2f})"
        )

        # Test 2: High-Churn Distressed SaaS -> CHURN_RISK
        distressed = [
            {"customer_id": f"D{i}", "cohort_month": "2026-01", "plan": "Starter", "start_mrr": Decimal("50"), "current_mrr": Decimal("50"), "months_active": 1, "status": "churned" if i < 6 else "active"}
            for i in range(10)
        ]
        bad_rep = compute_saas_analytics(distressed, None, {"cac_usd": 900, "gross_margin_pct": 70})
        assert bad_rep["summary"]["verdict"] == "CHURN_RISK"
        assert bad_rep["summary"]["grr_pct"] < 50.0
        print(f"  [2] Distressed Churn Risk Gate : PASS (Score: {bad_rep['summary']['health_score']}, Verdict: {bad_rep['summary']['verdict']})")

        # Test 3: Cohort Retention Matrix & Funnel Bottleneck
        assert len(rep["cohorts"]) == 3
        assert rep["funnel_bottleneck"]["to_stage"] == "Signup"
        print(f"  [3] Cohort & Funnel Bottleneck : PASS ({len(rep['cohorts'])} cohorts, Top Drop: {rep['funnel_bottleneck']['drop_off_pct']}%)")

        # Test 4: Pricing Elasticity Simulator (+15% price / 4% churn -> positive lift)
        sim = simulate_pricing_change(subs, price_change_pct=15.0, expected_churn_pct=4.0)
        assert sim["recommendation"] == "PROCEED_WITH_PRICE_INCREASE"
        assert sim["arr_delta_usd"] > 3000.0
        print(f"  [4] Pricing Elasticity Sim     : PASS (Net Lift: +{sim['net_lift_pct']}%, ARR Delta: +${sim['arr_delta_usd']:,.2f})")

        # Test 5: Markdown Report & Safe Path Verification
        md = render_markdown(rep)
        assert "Monthly Cohort Retention" in md and "Primary Funnel Bottleneck" in md
        assert _ensure_safe_file(subs_p).name == "subscriptions.csv"
        print(f"  [5] Markdown & Path Safety     : PASS ({len(md.splitlines())} lines, zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="saas-analytics-engine",
        description="Zero-dependency offline SaaS Pricing, Funnel & Cohort Retention Analytics Engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("init-demo", help="Scaffold realistic demo subscriptions.csv, funnel_events.csv, and unit_economics.json")
    p_demo.add_argument("--out", required=True, help="Output directory")

    p_an = sub.add_parser("analyze", help="Compute SaaS unit economics, cohort retention, and funnel diagnostics")
    p_an.add_argument("--subs", required=True, help="Path to subscriptions.csv")
    p_an.add_argument("--funnel", help="Optional path to funnel_events.csv")
    p_an.add_argument("--economics", help="Optional path to unit_economics.json")
    p_an.add_argument("--out", help="Optional JSON report output path")
    p_an.add_argument("--md", help="Optional Markdown report output path")

    p_sim = sub.add_parser("simulate-pricing", help="Simulate pricing increase vs expected churn elasticity")
    p_sim.add_argument("--subs", required=True, help="Path to subscriptions.csv")
    p_sim.add_argument("--price-change-pct", type=float, required=True, help="Planned price change percent (e.g. 15)")
    p_sim.add_argument("--expected-churn-pct", type=float, required=True, help="Expected customer churn percent (e.g. 4)")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        s_p, f_p, e_p = scaffold_demo(pathlib.Path(args.out).resolve())
        print(f"[+] Created demo files: {s_p}, {f_p}, {e_p}")
        return 0

    if args.command == "analyze":
        subs = _load_subscriptions(_ensure_safe_file(pathlib.Path(args.subs)))
        funnel = _load_funnel(_ensure_safe_file(pathlib.Path(args.funnel))) if args.funnel else None
        econ = json.loads(_ensure_safe_file(pathlib.Path(args.economics)).read_text(encoding="utf-8")) if args.economics else None
        report = compute_saas_analytics(subs, funnel, econ)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(report), encoding="utf-8")
        print(json.dumps(report["summary"], indent=2))
        return 0

    if args.command == "simulate-pricing":
        subs = _load_subscriptions(_ensure_safe_file(pathlib.Path(args.subs)))
        sim = simulate_pricing_change(subs, args.price_change_pct, args.expected_churn_pct)
        print(json.dumps(sim, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
