#!/usr/bin/env python3
"""
Valuation Engine v1.0 - Free, self-contained, zero external dependencies.

Implements:
1. Three-Scenario DCF (三情景 DCF)
2. Reverse DCF (反向 DCF) - What growth does the current price imply?
3. EPV (Earnings Power Value) - Greenwald's moat test
4. EVA (Economic Value Added) - ROIC vs WACC analysis
5. Monte Carlo simulation - Probability-weighted fair value
6. PVGO decomposition - Zero-growth value vs growth option value

All calculations use pure Python stdlib. No pandas, no numpy.

Reference: Based on rollingSirius/equity-research-skill (MIT License),
rewritten for zero-dependency constraint.
"""
import json, math, random, sys, argparse
from datetime import datetime

def d(msg): raise ValueError(f"[Config Error] {msg}")

def need(dic, key, ctx):
    if key not in dic: d(f"{ctx} missing required field `{key}`")
    return dic[key]

# ============================================================
# 1. Three-Scenario DCF
# ============================================================

def scenario_fcfs(sc, g_term):
    name = sc.get('name', '?')
    if 'fcf' in sc:
        if not isinstance(sc['fcf'], list) or not sc['fcf']: d(f"Scenario {name}: fcf must be non-empty array")
        fcfs = list(sc['fcf']); rev = None
    else:
        rev_p, m = need(sc, 'revenue', f"Scenario {name}"), need(sc, 'fcf_margin', f"Scenario {name}")
        if len(rev_p) != len(m): d(f"Scenario {name}: revenue({len(rev_p)}) vs fcf_margin({len(m)}) length mismatch")
        fcfs = [r * mm for r, mm in zip(rev_p, m)]
        rev = rev_p[-1]
    fade, g0 = sc.get('fade_years', 0), sc.get('fade_g_start', g_term)
    mm_last = sc['fcf_margin'][-1] if 'fcf_margin' in sc else None
    for k in range(fade):
        gr = g0 + (g_term - g0) * (k + 1) / fade
        if rev is not None:
            rev *= (1 + gr); fcfs.append(rev * mm_last)
        else:
            fcfs.append(fcfs[-1] * (1 + gr))
    return fcfs, rev

def dcf_value(sc, wacc, g, shares, net_debt):
    if wacc <= g: d(f"WACC({wacc}) must exceed terminal growth g({g})")
    if shares <= 0: d(f"Shares must be positive (shares={shares})")
    fcfs, _ = scenario_fcfs(sc, g)
    n = len(fcfs)
    pv = sum(f / (1 + wacc) ** (i + 1) for i, f in enumerate(fcfs))
    tv = fcfs[-1] * (1 + g) / (wacc - g)
    ev = pv + tv / (1 + wacc) ** n
    explicit = len(sc.get('fcf', sc.get('revenue', [])))
    sh_end = shares * (1 + sc.get('annual_dilution', 0.0)) ** explicit
    tv_share = (tv / (1 + wacc) ** n) / ev if ev else float('nan')
    return {'ev': ev, 'equity': ev - net_debt, 'per_share': (ev - net_debt) / sh_end,
            'shares_end': sh_end, 'terminal_fcf': fcfs[-1],
            'exit_pfcf': tv / fcfs[-1] if fcfs[-1] else float('nan'),
            'tv_share': tv_share}

# ============================================================
# 2. Reverse DCF
# ============================================================

def reverse_dcf(price, shares, net_debt, wacc, g, interim_fcf, steady_margins, base_revenue):
    if wacc <= g: d(f"Reverse DCF: WACC({wacc}) must exceed g({g})")
    ev = price * shares + net_debt
    n = len(interim_fcf)
    pv_interim = sum(f / (1 + wacc) ** (i + 1) for i, f in enumerate(interim_fcf))
    tv_needed = (ev - pv_interim) * (1 + wacc) ** n
    fcf_req = tv_needed * (wacc - g)
    rows = []
    for m in steady_margins:
        if m <= 0: d(f"Reverse DCF: steady_margin must be positive ({m})")
        rev_req = fcf_req / m
        cagr = (rev_req / base_revenue) ** (1 / n) - 1 if base_revenue else None
        rows.append({'margin': m, 'revenue_required': rev_req, 'implied_cagr': cagr})
    return {'ev': ev, 'pv_interim': pv_interim, 'fcf_required': fcf_req, 'rows': rows}

# ============================================================
# 3. EPV (Greenwald Three-Element)
# ============================================================

def epv_value(e, coc, basis='NOPAT', net_debt=0.0, excess_cash=0.0):
    if coc <= 0: d("EPV: coc must be positive")
    ev = e / coc
    if basis.upper() == 'NOPAT':
        return {'ev': ev, 'equity': ev - net_debt + excess_cash}
    return {'ev': None, 'equity': ev}

def franchise_growth_value(e, coc, g, roiic, basis='NOPAT', net_debt=0.0, excess_cash=0.0):
    if roiic is None or roiic <= 0 or not (coc > g): return None
    v = e * (1 - g / roiic) / (coc - g)
    if basis.upper() == 'NOPAT':
        return {'ev': v, 'equity': v - net_debt + excess_cash}
    return {'ev': None, 'equity': v}

def moat_verdict(ratio):
    if ratio < 1.0: return 'EPV < Net Assets → Destroying value (ROIC < Cost of Capital), AVOID'
    if ratio <= 1.3: return 'EPV ≈ Net Assets → No/weak moat, commodity business'
    return 'EPV >> Net Assets → Financial evidence of moat (difference = franchise value)'

def run_epv(c):
    basis = c.get('earnings_basis', 'NOPAT')
    e, coc = need(c, 'normalized_earnings', 'epv'), need(c, 'coc', 'epv')
    nd, xc = c.get('net_debt', 0.0), c.get('excess_cash', 0.0)
    sh, av, price = need(c, 'shares', 'epv'), c.get('asset_value'), c.get('price')
    print(f"\n=== Earnings Power Value (EPV) === Basis {basis} | Normalized Earnings {e} | Cost of Capital {coc:.1%}")
    if basis.upper() != 'NOPAT':
        print("  [Note] Falling back to net income basis (coc treated as equity cost)")
    ep = epv_value(e, coc, basis, nd, xc)
    epv_ps = ep['equity'] / sh
    print(f"  EPV Equity Value: {ep['equity']:,.1f} | Per Share: {epv_ps:,.2f}")
    if av:
        ratio = ep['equity'] / av
        print(f"  Moat Test: EPV / Net Assets = {ratio:.2f}x → {moat_verdict(ratio)}")
    growth_ps = None
    g = c.get('growth')
    if g:
        gg, roiic, mode = need(g, 'g', 'epv.growth'), g.get('roiic'), g.get('mode', 'franchise')
        fg = franchise_growth_value(e, coc, gg, roiic, basis, nd, xc) if mode == 'franchise' else None
        if fg is None:
            growth_ps = ep['equity'] * (1 + gg) / sh
            print(f"  Growth Value (simplified fallback, g={gg:.1%}): {growth_ps:,.2f}/share")
        else:
            growth_ps = fg['equity'] / sh
            warn = ' ⚠ ROIIC < coc, growth destroys value' if roiic < coc else ''
            print(f"  Growth Value (franchise strict, g={gg:.1%}, ROIIC={roiic:.1%}): {growth_ps:,.2f}/share{warn}")
    if av and price:
        asset_ps = av / sh
        print(f"  Entry Ladder: Floor {asset_ps:,.2f} | EPV {epv_ps:,.2f}" + (f" | Growth-adj {growth_ps:,.2f}" if growth_ps else ""))
    return {"epv_ps": epv_ps, "growth_ps": growth_ps}

# ============================================================
# 4. EVA / Residual Income
# ============================================================

def run_eva(c, top):
    ic = need(c, 'invested_capital', 'eva')
    nopat = need(c, 'nopat', 'eva')
    wacc = c.get('wacc', top.get('wacc'))
    sh = c.get('shares', top.get('shares'))
    nd = c.get('net_debt', top.get('net_debt', 0.0))
    fade = c.get('fade_years', 10)
    growth = c.get('nopat_growth', 0.0)
    rr, roiic = c.get('reinvestment_rate'), c.get('roiic')
    if wacc is None or wacc <= 0: d("eva: valid wacc required")
    if ic <= 0: d("eva: invested_capital must be positive")
    roic = nopat / ic
    spread0 = roic - wacc
    print(f"\n=== Economic Value Added (EVA) === NOPAT {nopat} | Invested Capital {ic} | ROIC {roic:.1%} | WACC {wacc:.1%} | Spread {spread0:+.1%}")
    if rr is not None and roiic is not None:
        g_implied = rr * roiic
        print(f"  Consistency Check: g = Reinvestment Rate {rr:.0%} × ROIIC {roiic:.1%} = {g_implied:.1%}")
        print(f"  (If DCF assumes higher growth, it implies external capital or inconsistent assumptions)")
    pv_eva, ic_t, nopat_t = 0.0, ic, nopat
    for t in range(1, fade + 1):
        spread_t = spread0 * (1 - t / fade)
        nopat_t = nopat_t * (1 + growth)
        ic_t = nopat_t / (wacc + spread_t) if (wacc + spread_t) > 0 else ic_t
        eva_t = spread_t * ic_t
        pv_eva += eva_t / (1 + wacc) ** t
    value = ic + pv_eva
    equity = value - nd
    print(f"  Residual Income Value: IC {ic:,.1f} + PV(EVA, {fade}y fade) {pv_eva:,.1f} = EV {value:,.1f}")
    if sh: print(f"  Equity {equity:,.1f} | Per Share {equity/sh:,.2f}")
    if spread0 < 0:
        print("  ⚠ Current EVA is negative: Company not earning cost of capital, growth amplifies destruction")
    return {"per_share": equity / sh if sh else None}

# ============================================================
# 5. PVGO Decomposition
# ============================================================

def run_pvgo(c, top):
    e = need(c, 'earnings_ps', 'pvgo')
    r = c.get('r', top.get('wacc'))
    price = c.get('price', top.get('price'))
    if r is None or r <= 0: d("pvgo: valid discount rate r required")
    if not price: d("pvgo: price required")
    zg = e / r
    pvgo = price - zg
    pct = pvgo / price
    print(f"\n=== PVGO Decomposition === EPS {e} ÷ r {r:.1%} = Zero-Growth Value {zg:,.2f}/share")
    print(f"  Current Price {price} = Zero-Growth {zg:,.2f} + Growth Option PVGO {pvgo:,.2f} → **{pct:.0%} of current price is paying for future growth**")
    if pct > 0.5:
        print("  ⚠ PVGO > 50%: Report must answer 'Where does this growth come from, who pays for it?' (vs base rates)")
    return {"pvgo_pct": pct}

# ============================================================
# 6. Monte Carlo
# ============================================================

def run_montecarlo(c, top):
    n = c.get('n', 2000)
    rng = random.Random(c.get('seed', 42))
    years = c.get('years', 5)
    rev0 = need(c, 'base_revenue', 'montecarlo')
    gm, gs = need(c, 'growth_mean', 'montecarlo'), need(c, 'growth_std', 'montecarlo')
    ml, mm, mh = need(c, 'margin_low', 'montecarlo'), need(c, 'margin_mode', 'montecarlo'), need(c, 'margin_high', 'montecarlo')
    wl, wh = c.get('wacc_low', top['wacc'] - 0.01), c.get('wacc_high', top['wacc'] + 0.01)
    g = c.get('terminal_g', top.get('terminal_g', 0.03))
    fade = c.get('fade_years', 5)
    shares, nd, price = top.get('shares'), top.get('net_debt', 0.0), top.get('price')
    if not shares: d("montecarlo: top-level shares required")
    vals = []
    for _ in range(n):
        gr = max(min(rng.gauss(gm, gs), gm + 3 * gs), gm - 3 * gs)
        mg = rng.triangular(ml, mh, mm)
        wc = rng.uniform(wl, wh)
        if wc <= g: wc = g + 0.005
        rev, fcfs = rev0, []
        for _t in range(years):
            rev *= (1 + gr); fcfs.append(rev * mg)
        for k in range(fade):
            gr_f = gr + (g - gr) * (k + 1) / fade
            rev *= (1 + gr_f); fcfs.append(rev * mg)
        pv = sum(f / (1 + wc) ** (i + 1) for i, f in enumerate(fcfs))
        tv = fcfs[-1] * (1 + g) / (wc - g)
        ev = pv + tv / (1 + wc) ** len(fcfs)
        vals.append((ev - nd) / shares)
    vals.sort()
    q = lambda p: vals[min(int(p * n), n - 1)]
    mean = sum(vals) / n
    print(f"\n=== Monte Carlo (n={n}) === Fair Value Distribution (per share)")
    print(f"  P10 {q(.10):,.1f} | P25 {q(.25):,.1f} | P50 {q(.50):,.1f} | P75 {q(.75):,.1f} | P90 {q(.90):,.1f} | Mean {mean:,.1f}")
    out = {"p50": q(.50), "mean": mean}
    if price:
        p_loss = sum(1 for v in vals if v < price) / n
        out["p_loss"] = p_loss
        print(f"  P(Intrinsic Value < Current Price {price}) = {p_loss:.0%} ← Model probability that buying at current price is a mistake")
    return out

# ============================================================
# 7. Position Sizing (Kelly-lite)
# ============================================================

def run_position(results, cfg):
    price = cfg.get('price')
    scs = cfg.get('scenarios') or []
    if not price or not results or not scs: return
    pairs = [(sc.get('prob', 0.0), results[sc['name']]['per_share']) for sc in scs if sc['name'] in results]
    if not pairs: return
    ev_ret = sum(p * (v / price - 1) for p, v in pairs)
    ups = [(p, v / price - 1) for p, v in pairs if v > price]
    downs = [(p, 1 - v / price) for p, v in pairs if v <= price]
    up_mag = max((v for _, v in ups), default=0.0)
    down_mag = max((v for _, v in downs), default=0.0)
    asym = up_mag / down_mag if down_mag > 0 else float('inf')
    print(f"\n=== Position Sizing === Probability-Weighted Expected Return {ev_ret:+.0%}")
    print(f"  Upside (Bull) {up_mag:+.0%} | Downside (Bear) {-down_mag:.0%} | Asymmetry Ratio {asym:.1f}" + (" (<1.5: Odds don't support heavy position)" if asym < 1.5 else ""))
    p_up = sum(p for p, _ in ups); p_dn = sum(p for p, _ in downs)
    b = sum(p * v for p, v in ups) / p_up if p_up else 0.0
    a = sum(p * v for p, v in downs) / p_dn if p_dn else 0.0
    if a > 0 and b > 0:
        kelly = (p_up * b - p_dn * a) / (a * b)
        lite = max(0.0, min(kelly / 4, 0.15))
        size = "Standard" if lite >= 0.08 else ("Medium" if lite >= 0.04 else ("Small" if lite > 0 else "Zero"))
        print(f"  Kelly-lite (¼Kelly, cap 15%) ≈ {lite:.0%} → This structure supports **{size} position** (magnitude reference, not allocation advice)")

# ============================================================
# Human-Readable Summary Generator
# ============================================================

def human_summary(results, cfg):
    """Generate plain-language explanation for non-professional investors."""
    price = cfg.get('price')
    if not price or not results:
        return
    
    print("\n" + "="*60)
    print("  PLAIN-LANGUAGE SUMMARY (普通投资者解读)")
    print("="*60)
    
    # Weighted fair value
    weighted = sum(sc.get('prob', 0) * results[sc['name']]['per_share'] for sc in cfg.get('scenarios', []))
    upside = (weighted / price - 1) * 100 if price else 0
    
    print(f"\n📊 WHAT THIS MEANS:")
    print(f"   Our model says the stock is worth about ${weighted:.2f}")
    print(f"   The current price is ${price:.2f}")
    
    if upside > 20:
        print(f"   → POTENTIAL UPSIDE: {upside:.0f}% (significantly undervalued)")
        print(f"   💡 Think of it like buying a $100 bill for ${100/(1+upside/100):.0f}")
    elif upside > 5:
        print(f"   → MODERATE UPSIDE: {upside:.0f}% (somewhat undervalued)")
        print(f"   💡 A reasonable buy if you believe the assumptions")
    elif upside > -5:
        print(f"   → FAIRLY VALUED: {upside:.0f}% (priced about right)")
        print(f"   💡 Neither cheap nor expensive; hold or wait for a dip")
    elif upside > -20:
        print(f"   → OVERVALUED: {upside:.0f}% (priced above fair value)")
        print(f"   ⚠️  You're paying more than it's worth; risk of correction")
    else:
        print(f"   → SIGNIFICANTLY OVERVALUED: {upside:.0f}% (bubble territory?)")
        print(f"   🚨 Strong sell signal; price assumes unrealistic growth")
    
    # Scenario analysis
    if cfg.get('scenarios'):
        print(f"\n🎲 SCENARIO ANALYSIS:")
        for sc in cfg['scenarios']:
            r = results.get(sc['name'])
            if r:
                sc_upside = (r['per_share'] / price - 1) * 100
                emoji = "🐂" if sc['name'].lower() in ['bull', 'optimistic'] else "🐻" if sc['name'].lower() in ['bear', 'pessimistic'] else "⚖️"
                print(f"   {emoji} {sc['name'].upper()}: {sc.get('prob',0):.0%} chance → ${r['per_share']:.2f} ({sc_upside:+.0f}%)")
    
    # Terminal value warning
    avg_tv = sum(r['tv_share'] for r in results.values()) / len(results) if results else 0
    if avg_tv > 0.7:
        print(f"\n⚠️  CAUTION: {avg_tv:.0%} of the value comes from 'terminal value' (years 10+)")
        print(f"   This means the stock's worth depends heavily on distant future assumptions.")
        print(f"   If those assumptions are wrong, the real value could be much lower.")
    
    # Reverse DCF insight
    if cfg.get('reverse') and price:
        rev = reverse_dcf(price, cfg['shares'], cfg.get('net_debt', 0), cfg['wacc'], cfg['terminal_g'],
                         cfg['reverse']['interim_fcf'], cfg['reverse']['steady_margins'], cfg['reverse'].get('base_revenue'))
        print(f"\n🔍 WHAT THE MARKET EXPECTS (Reverse DCF):")
        implied_growth = [r['implied_cagr'] for r in rev['rows'] if r['implied_cagr'] is not None]
        if implied_growth:
            avg_g = sum(implied_growth) / len(implied_growth)
            print(f"   To justify the current price, the company needs to grow revenue at {avg_g:.1%}/year for {len(cfg['reverse']['interim_fcf'])} years")
            if avg_g > 0.15:
                print(f"   → HIGH EXPECTATIONS: {avg_g:.0%} annual growth is very ambitious (top 5% of companies)")
            elif avg_g > 0.08:
                print(f"   → REASONABLE EXPECTATIONS: {avg_g:.0%} growth is achievable for a good company")
            else:
                print(f"   → LOW EXPECTATIONS: {avg_g:.0%} growth is conservative; market may be too pessimistic")
    
    print(f"\n✅ WHO THIS SUITS:")
    if upside > 15:
        print(f"   • Long-term investors (1-3 year horizon)")
        print(f"   • Value-oriented buyers looking for a margin of safety")
        print(f"   • People comfortable with volatility (price may drop before rising)")
    elif upside < -10:
        print(f"   • Short sellers (betting on price decline)")
        print(f"   • Current holders considering taking profits")
        print(f"   • NOT for new buyers at current price")
    else:
        print(f"   • Existing holders (hold, don't add)")
        print(f"   • Wait for a better entry point or new information")
    
    print(f"\n📅 NEXT STEPS:")
    print(f"   1. Verify the assumptions (revenue growth, margins, WACC)")
    print(f"   2. Check next earnings date: if results miss, re-run this analysis")
    print(f"   3. Set a price alert: buy below ${weighted * 0.85:.2f} (15% margin of safety)")

# ============================================================
# Main Runner
# ============================================================

def run(cfg):
    shares = need(cfg, 'shares', 'top')
    nd = cfg.get('net_debt', 0.0)
    wacc, g = need(cfg, 'wacc', 'top'), need(cfg, 'terminal_g', 'top')
    price = cfg.get('price')
    if shares <= 0: d('shares must be positive')
    if not (0 < wacc < 0.5): d(f'wacc={wacc} out of range (0, 0.5)')

    print(f"=== INPUTS === Shares: {shares} | Net Debt: {nd} | WACC: {wacc:.1%} | Terminal g: {g:.1%}" + (f" | Price: {price}" if price else ""))

    weighted, probs, results = 0.0, 0.0, {}
    if cfg.get('scenarios'):
        print("\n=== SCENARIO DCF ===")
        for sc in cfg['scenarios']:
            r = dcf_value(sc, wacc, g, shares, nd)
            results[sc['name']] = r
            p = sc.get('prob', 0.0); probs += p; weighted += p * r['per_share']
            tv_warn = " ⚠TV>80%" if r['tv_share'] > 0.80 else ""
            print(f"  {sc['name']:<8} p={p:.0%}  EV {r['ev']:>9,.0f} | Per Share {r['per_share']:>7,.1f} | Exit P/FCF {r['exit_pfcf']:.1f}x | TV% {r['tv_share']:.0%}{tv_warn}")
        if abs(probs - 1.0) > 1e-6:
            print(f"  [WARNING] Probabilities sum to {probs:.2f} ≠ 1")
        else:
            print(f"  ── Probability-Weighted Fair Value: {weighted:,.1f}/share" + (f" ({weighted/price-1:+.0%} vs current)" if price else ""))

    if cfg.get('sensitivity') and cfg.get('scenarios'):
        sens = cfg['sensitivity']
        sc = next((s for s in cfg['scenarios'] if s['name'] == sens['scenario']), None)
        if sc is None: d(f"sensitivity.scenario `{sens['scenario']}` not in scenarios")
        print(f"\n=== SENSITIVITY ({sens['scenario']}, per share) ===")
        print("            " + "".join(f"g={gg:.1%}  " for gg in sens['g']))
        for w in sens['wacc']:
            cells = "".join(f"{dcf_value(sc, w, gg, shares, nd)['per_share']:>7,.1f} " for gg in sens['g'])
            print(f"  WACC {w:.1%} {cells}")

    if cfg.get('reverse') and price:
        r = reverse_dcf(price, shares, nd, wacc, g, need(cfg['reverse'], 'interim_fcf', 'reverse'),
                        need(cfg['reverse'], 'steady_margins', 'reverse'), cfg['reverse'].get('base_revenue'))
        print(f"\n=== REVERSE DCF === EV {r['ev']:,.0f} | PV(Interim FCF) {r['pv_interim']:,.0f}")
        print(f"  Current price implies steady-state FCF: {r['fcf_required']:,.0f}/year")
        for row in r['rows']:
            cagr = f", Implied Revenue CAGR {row['implied_cagr']:.0%}" if row['implied_cagr'] is not None else ""
            print(f"    @FCF Margin {row['margin']:.0%} → Revenue Required {row['revenue_required']:,.0f}{cagr}")

    if cfg.get('pvgo'): run_pvgo(cfg['pvgo'], cfg)
    if cfg.get('epv'): run_epv(cfg['epv'])
    if cfg.get('eva'): run_eva(cfg['eva'], cfg)
    if cfg.get('montecarlo'): run_montecarlo(cfg['montecarlo'], cfg)
    run_position(results, cfg)
    human_summary(results, cfg)

    if price and cfg.get('range_low') and cfg.get('range_high'):
        lo, hi = cfg['range_low'], cfg['range_high']
        label = calibrate(price, lo, hi)
        print(f"\n=== CALIBRATION === Range [{lo}, {hi}] × Price {price} → **{label}**")
    
    return results

def calibrate(price, lo, hi):
    if lo > hi: d(f"calibrate: range_low({lo}) > range_high({hi})")
    if price < lo * 0.50: return "Significantly Undervalued"
    if price < lo * 0.85: return "Undervalued"
    if price <= hi * 1.15: return "Fairly Valued"
    if price <= hi * 1.50: return "Overvalued"
    return "Significantly Overvalued"

DEMO = {
    'price': 100.0, 'shares': 1.0, 'net_debt': 5.0, 'wacc': 0.09, 'terminal_g': 0.03,
    'scenarios': [
        {'name': 'bear', 'prob': 0.3, 'revenue': [10, 11, 12, 13, 14], 'fcf_margin': [0.10, 0.12, 0.14, 0.15, 0.16], 'fade_years': 3, 'fade_g_start': 0.05, 'annual_dilution': 0.01},
        {'name': 'base', 'prob': 0.5, 'revenue': [10, 12, 14, 17, 20], 'fcf_margin': [0.12, 0.15, 0.18, 0.20, 0.22], 'fade_years': 5, 'fade_g_start': 0.10, 'annual_dilution': 0.01},
        {'name': 'bull', 'prob': 0.2, 'revenue': [10, 13, 17, 22, 28], 'fcf_margin': [0.14, 0.18, 0.22, 0.25, 0.28], 'fade_years': 5, 'fade_g_start': 0.14, 'annual_dilution': 0.02}],
    'sensitivity': {'scenario': 'base', 'wacc': [0.08, 0.09, 0.10], 'g': [0.02, 0.03, 0.04]},
    'reverse': {'interim_fcf': [1.2, 1.8, 2.5, 3.4, 4.4], 'steady_margins': [0.20, 0.25], 'base_revenue': 10},
    'range_low': 45, 'range_high': 75,
    'pvgo': {'earnings_ps': 5.5},
    'epv': {'earnings_basis': 'NOPAT', 'normalized_earnings': 6.0, 'coc': 0.09, 'net_debt': 5.0, 'shares': 1.0, 'asset_value': 30.0, 'price': 100.0, 'growth': {'g': 0.04, 'roiic': 0.20, 'mode': 'franchise'}, 'asset_series': [['FY-2', 4.5, 26], ['FY-1', 5.2, 28], ['Latest', 6.0, 30]]},
    'eva': {'invested_capital': 40.0, 'nopat': 6.0, 'fade_years': 10, 'reinvestment_rate': 0.4, 'roiic': 0.20},
    'montecarlo': {'n': 2000, 'base_revenue': 10, 'years': 5, 'growth_mean': 0.14, 'growth_std': 0.06, 'margin_low': 0.10, 'margin_mode': 0.18, 'margin_high': 0.26},
}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', help='JSON assumptions file')
    ap.add_argument('--demo', action='store_true')
    a = ap.parse_args()
    try:
        if a.demo:
            run(DEMO)
        elif a.config:
            with open(a.config) as f:
                run(json.load(f))
        else:
            ap.print_help(); sys.exit(1)
    except ValueError as e:
        print(str(e), file=sys.stderr); sys.exit(2)
