#!/usr/bin/env python3
"""Dental plan optimizer: schedules treatment into plan years to minimize
patient out-of-pocket. Models annual max, deductible, 100/80/50 class
coinsurance, waiting periods, UCR allowed-amount gap, and premium audit.
Stdlib only. Educational arithmetic — verify against the plan's SPD.
"""
import argparse
import json

# ADA code -> class (editable to match a specific SPD)
CODE_CLASS = {
    "D0120": "prev", "D0150": "prev", "D0220": "prev", "D0230": "prev",
    "D0330": "prev", "D1110": "prev", "D1120": "prev", "D1206": "prev",
    "D2140": "basic", "D2150": "basic", "D2160": "basic",
    "D2391": "basic", "D2392": "basic", "D2393": "basic", "D2394": "basic",
    "D7140": "basic", "D7210": "basic", "D4341": "basic", "D4355": "basic",
    "D2740": "major", "D2750": "major", "D2751": "major", "D2710": "major",
    "D2712": "major", "D6010": "major", "D6057": "major", "D6750": "major",
    "D3310": "major", "D3320": "major", "D3330": "major", "D3240": "major",
    "D6740": "major", "D7240": "major", "D7241": "major",
    "D8080": "ortho", "D8090": "ortho",
}
DEFAULT_COINS = {"prev": 1.00, "basic": 0.80, "major": 0.50, "ortho": 0.50}
DEFAULT_WAIT_MO = {"prev": 0, "basic": 6, "major": 12, "ortho": 12}
DESCR = {
    "D1110": "adult prophylaxis", "D0120": "periodic exam", "D0220": "bitewing x-ray",
    "D0330": "panoramic x-ray", "D2391": "resin filling 1 surf", "D2392": "resin filling 2 surf",
    "D4341": "periodontal scaling/root planing per quad", "D7140": "simple extraction",
    "D2740": "crown - porcelain/ceramic", "D2751": "crown - porcelain fused to metal",
    "D6010": "surgical implant placement", "D6750": "implant abutment",
    "D3310": "root canal anterior", "D3330": "root canal molar",
    "D7240": "surgical extraction impacted tooth", "D8080": "orthodontics comprehensive",
}


class Plan:
    def __init__(self, annual_max=1500, deductible=50, coins=None, wait_mo=None,
                 ortho_lifetime=1500, premium=0.0):
        self.max = annual_max
        self.deduct = deductible
        self.coins = dict(DEFAULT_COINS, **(coins or {}))
        self.wait = dict(DEFAULT_WAIT_MO, **(wait_mo or {}))
        self.ortho_life = ortho_lifetime
        self.premium = premium


def class_of(code):
    return CODE_CLASS.get(code.upper(), "major")  # unknown codes conservatively major


def price(proc, plan, allowed_frac=1.0):
    """Return (fee, allowed, plan_pays, patient_pays) for one procedure,
    assuming fresh deductible and unlimited max (per-unit economics)."""
    fee = proc["fee"]
    allowed = fee * allowed_frac
    cls = proc["class"]
    if cls == "prev":
        plan_pays = allowed  # 100%, deductible waived
    else:
        after_ded = max(0.0, allowed - plan.deduct)
        plan_pays = after_ded * plan.coins[cls]
    patient = allowed - plan_pays
    return fee, allowed, plan_pays, patient


def run_year(procs, plan, remaining_deduct=None):
    """Simulate one plan year: consume annual max in given order.
    Returns (total_patient, total_plan_paid, detail rows)."""
    max_left = plan.max
    deduct = plan.deduct if remaining_deduct is None else remaining_deduct
    ortho_left = plan.ortho_life
    rows = []
    tot_pat = tot_plan = 0.0
    for proc in procs:
        allowed = proc["allowed"]
        cls = proc["class"]
        if cls == "prev":
            pays = min(allowed, max_left)
            pat = allowed - pays
            pool = "annual"
        elif cls == "ortho":
            pays = min(allowed * plan.coins["ortho"], ortho_left, max_left)
            pat = allowed - pays
            pool = "ortho"
        else:
            ded_applied = min(deduct, allowed)
            deduct -= ded_applied
            after_ded = allowed - ded_applied
            nominal = after_ded * plan.coins[cls]
            pays = min(nominal, max_left)
            pat = allowed - pays
            pool = "annual"
        if pool == "annual":
            max_left -= pays
        else:
            ortho_left -= pays
        tot_pat += pat
        tot_plan += pays
        rows.append({"code": proc["code"], "desc": proc.get("desc", ""),
                     "class": cls, "fee": allowed, "plan_pays": pays,
                     "patient": pat, "max_left": max_left})
    return tot_pat, tot_plan, rows


def scenario(name, y1, y2, plan):
    p1, pl1, r1 = run_year(y1, plan)
    p2, pl2, r2 = run_year(y2, plan)  # fresh deductible+max in year 2
    total_pat = p1 + p2
    print(f"\n--- {name} ---")
    for label, rows, pp in (("Year 1", r1, pl1), ("Year 2", r2, pl2)):
        for r in rows:
            flag = " ← MAX EXHAUSTED, spilling at 100%" if r["max_left"] <= 0 and r["plan_pays"] < r["fee"] * plan.coins.get(r["class"], 1) * 0.999 and r["class"] != "prev" else ""
            print(f"  {label} {r['code']} {r['desc']:<38} {r['class']:<6} "
                  f"fee ${r['fee']:>7,.0f}  plan ${r['plan_pays']:>6,.0f}  you ${r['patient']:>6,.0f}{flag}")
        if rows:
            print(f"  {label} subtotal: plan ${pp:,.0f}")
    print(f"  PATIENT TOTAL ({name}): ${total_pat:,.0f}   (plan paid ${pl1 + pl2:,.0f})")
    return total_pat


def cmd_plan(args):
    plan = Plan(args.max, args.deductible, premium=args.premium)
    procs = []
    for t in args.treatment:
        bits = t.split(":")
        code, fee = bits[0].upper(), float(bits[1])
        if len(bits) > 2:
            mo_yr = bits[2]
            # date tag ignored by optimizer beyond identification
        procs.append({"code": code, "fee": fee, "desc": DESCR.get(code, "see CDT"),
                      "class": class_of(code)})
    af = args.ucr_discount
    for p in procs:
        p["allowed"] = p["fee"] * (af if p["class"] != "prev" else min(1.0, af))
        wp = plan.wait[p["class"]]
        if wp and args.plan_age_mo < wp:
            print(f"WARNING: {p['code']} ({p['class']}) inside {wp}-month waiting period "
                  f"(plan age {args.plan_age_mo} mo) — carrier may deny. Flagged, still modeled.")

    print(f"Plan: max ${plan.max:,}/yr, deductible ${plan.deduct}, "
          f"coins prev/basic/major 100/80/50, premium ${args.premium or 0}/mo, "
          f"allowed-amount fraction {af:.2f}")
    print(f"Treatment total (fees): ${sum(p['fee'] for p in procs):,.0f}")

    # Scenario A: everything year 1
    a = scenario("A: all in one plan year", procs, [], plan)

    if not args.split:
        print("\n(run with --split for the Dec/Jan optimization)")
        return

    # Scenario B: greedy split — fill year-1 max with highest plan-paid items
    order = sorted(procs, key=lambda p: (price(p, plan)[2] / p["allowed"] if p["allowed"] else 0,
                                         -price(p, plan)[2]), reverse=True)
    y1, y2 = [], []
    max_left = plan.max
    for p in order:  # consume max with best plan-dollar items first
        pays = price(p, plan)[2]
        if pays <= max_left + 1e-9:
            y1.append(p)
            max_left -= pays
        else:
            y2.append(p)
    y2.sort(key=lambda p: -price(p, plan)[2])
    b = scenario("B: split across two plan years", y1, y2, plan)

    c = scenario("C: all in year 2", [], procs, plan)
    best = min((a, "A"), (b, "B"), (c, "C"))
    print(f"\n*** VERDICT: {best[1]} minimizes patient cost — saves "
          f"${a - best[0]:,.0f} vs doing everything in one year")
    if b < a - 1:
        names1 = ", ".join(p["code"] for p in y1) or "(nothing)"
        names2 = ", ".join(p["code"] for p in y2) or "(nothing)"
        print(f"    SPLIT SAVES ${a - b:,.0f}: schedule [{names1}] before the plan-year "
              f"boundary, [{names2}] after it (fresh max + fresh deductible)")
        print("    Book the after-boundary half EARLY — December slots vanish.")


def cmd_premium_audit(args):
    plan = Plan(premium=args.premium)
    # expected usage
    clean = 140.0
    filling = 220.0
    used_prev = args.cleanings * clean
    used_basic = args.fillings * filling * plan.coins["basic"]
    benefit = used_prev + used_basic
    cost = args.premium * 12
    print(f"Assumptions: cleaning+exam/xrays ≈ ${clean:.0f}/visit, "
          f"filling ${filling:.0f} at 80%")
    print(f"Expected annual plan benefit: ${benefit:,.0f} "
          f"(preventive ${used_prev:,.0f} + basic share ${used_basic:,.0f})")
    print(f"Annual premium cost: ${cost:,.0f}")
    if benefit < cost * 0.9:
        print("VERDICT: PLAN UNDERWATER at this usage — benefits < premiums. "
              "Keep only if pre-tax payroll (effective ~25% discount) or expecting major work.")
    elif benefit < cost:
        print(f"VERDICT: BREAK-EVEN BAND — benefit ${benefit:,.0f} vs premium ${cost:,.0f} "
              f"(−${cost - benefit:,.0f}/yr). Pre-tax payroll or one major procedure flips this to KEEP.")
    else:
        print(f"VERDICT: PREMIUMS WIN — coverage beats premium by ${benefit - cost:,.0f}/yr "
              f"at this usage level")
    print("Note: one crown changes everything — a single major procedure usually "
          "extracts more than a year of premiums.")


def cmd_demo(_args):
    print("=== DEMO 1: implant+crown+fillings on a $1,500-max plan, split across years ===")
    ns = argparse.Namespace(max=1500, deductible=50, premium=42, plan_age_mo=24,
                            ucr_discount=1.0,
                            treatment=["D6010:1950", "D2740:1450", "D2391:210", "D2392:260"],
                            split=True)
    cmd_plan(ns)
    print("\n=== DEMO 2: same plan, out-of-network UCR at 0.65 of fees ===")
    ns2 = argparse.Namespace(max=1500, deductible=50, premium=42, plan_age_mo=24,
                             ucr_discount=0.65,
                             treatment=["D2740:1450", "D2391:210"], split=False)
    cmd_plan(ns2)
    print("\n=== DEMO 3: premium audit, 2 cleanings + 1 filling / yr ===")
    cmd_premium_audit(argparse.Namespace(premium=42, cleanings=2, fillings=1))


def main():
    import sys
    argv = sys.argv[1:]
    if argv and argv[0] == "--demo":
        cmd_demo(None)
        return
    p = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("plan", help="price + optimize a treatment list")
    sp.add_argument("--max", type=float, default=1500, help="annual maximum $")
    sp.add_argument("--deductible", type=float, default=50)
    sp.add_argument("--premium", type=float, default=0, help="monthly premium (for context)")
    sp.add_argument("--treatment", nargs="+", required=True,
                    help="CODE:FEE[:DATE] entries, e.g. D2740:1450:2026-12-20")
    sp.add_argument("--split", action="store_true", help="optimize across two plan years")
    sp.add_argument("--ucr-discount", type=float, default=1.0,
                    help="allowed-amount fraction of fee (out-of-network <1)")
    sp.add_argument("--plan-age-mo", type=int, default=24,
                    help="months since enrollment (waiting-period check)")
    sp.set_defaults(func=cmd_plan)

    sa = sub.add_parser("premium-audit", help="is the plan worth carrying?")
    sa.add_argument("--premium", type=float, required=True, help="$/month")
    sa.add_argument("--cleanings", type=int, default=2)
    sa.add_argument("--fillings", type=int, default=1)
    sa.set_defaults(func=cmd_premium_audit)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
