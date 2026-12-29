/*
 * Tax refund estimator engine. US federal + one state, individual returns.
 * Tax years 2025 (to re-create last year's return) and 2026 (the forecast).
 * Sources: IRS Rev. Proc. 2024-40 (2025), Rev. Proc. 2025-32 (2026, incl. OBBBA changes),
 * IRS mileage notices. State rules are supplied per user in data.state.years[year].
 * Pure functions, no network. Works in a browser (window.TaxEngine) and in Node (require).
 * This is a planning estimate, not tax advice.
 */
(function (root) {
  'use strict';
  const INF = Infinity;
  // Filing status keys: single, mfj, mfs, hoh, qss (qualifying surviving spouse uses mfj tables)
  const LAW = {
    2025: {
      brackets: {
        single: [[11925, .10], [48475, .12], [103350, .22], [197300, .24], [250525, .32], [626350, .35], [INF, .37]],
        mfj: [[23850, .10], [96950, .12], [206700, .22], [394600, .24], [501050, .32], [751600, .35], [INF, .37]],
        mfs: [[11925, .10], [48475, .12], [103350, .22], [197300, .24], [250525, .32], [375800, .35], [INF, .37]],
        hoh: [[17000, .10], [64850, .12], [103350, .22], [197300, .24], [250500, .32], [626350, .35], [INF, .37]],
      },
      cg0: { single: 48350, mfj: 96700, mfs: 48350, hoh: 64750 },
      cg15: { single: 533400, mfj: 600050, mfs: 300000, hoh: 566700 },
      std: { single: 15750, mfj: 31500, mfs: 15750, hoh: 23625 },
      addlStd: { married: 1600, unmarried: 2000 },
      saltCap: { normal: 40000, mfs: 20000 }, saltPhase: { normal: 500000, mfs: 250000 }, saltFloor: { normal: 10000, mfs: 5000 },
      charityFloorPct: 0, nonItemizerCharity: { normal: 0, mfj: 0 },
      qbiThreshold: { normal: 197300, mfj: 394600 }, qbiRange: { normal: 50000, mfj: 100000 },
      amtExempt: { single: 88100, mfj: 137000, mfs: 68500, hoh: 88100 }, amtPhase: { single: 626350, mfj: 1252700, mfs: 626350, hoh: 626350 }, amt28: { normal: 239100, mfs: 119550 },
      ssWageBase: 176100, ctc: 2200, ctcRefundable: 1700, mileRate: 0.70,
      limits: { k401: 23500, catchup50: 7500, catchup6063: 11250, hsaSelf: 4300, hsaFamily: 8550, hsaCatchup: 1000, ira: 7000, iraCatchup: 1000 },
    },
    2026: {
      brackets: {
        single: [[12400, .10], [50400, .12], [105700, .22], [201775, .24], [256225, .32], [640600, .35], [INF, .37]],
        mfj: [[24800, .10], [100800, .12], [211400, .22], [403550, .24], [512450, .32], [768700, .35], [INF, .37]],
        mfs: [[12400, .10], [50400, .12], [105700, .22], [201775, .24], [256225, .32], [384350, .35], [INF, .37]],
        hoh: [[17700, .10], [67450, .12], [105700, .22], [201750, .24], [256200, .32], [640600, .35], [INF, .37]],
      },
      cg0: { single: 49450, mfj: 98900, mfs: 49450, hoh: 66200 },
      cg15: { single: 545500, mfj: 613700, mfs: 306850, hoh: 579600 },
      std: { single: 16100, mfj: 32200, mfs: 16100, hoh: 24150 },
      addlStd: { married: 1650, unmarried: 2050 },
      saltCap: { normal: 40400, mfs: 20200 }, saltPhase: { normal: 505000, mfs: 252500 }, saltFloor: { normal: 10000, mfs: 5000 },
      charityFloorPct: 0.005, nonItemizerCharity: { normal: 1000, mfj: 2000 },
      qbiThreshold: { normal: 201750, mfj: 403500, mfs: 201775 }, qbiRange: { normal: 75000, mfj: 150000 },
      amtExempt: { single: 90100, mfj: 140200, mfs: 70100, hoh: 90100 }, amtPhase: { single: 500000, mfj: 1000000, mfs: 500000, hoh: 500000 }, amt28: { normal: 244500, mfs: 122250 },
      ssWageBase: 184500, ctc: 2200, ctcRefundable: 1700, mileRate: 0.7425, // 72.5c Jan-Jun, 76c Jul-Dec (even split)
      limits: { k401: 24500, catchup50: 8000, catchup6063: 11250, hsaSelf: 4400, hsaFamily: 8750, hsaCatchup: 1000, ira: 7500, iraCatchup: 1100 },
    },
  };
  const tbl = (status) => (status === 'qss' ? 'mfj' : status);
  const joint = (s) => s === 'mfj' || s === 'qss';
  const n = (v) => (typeof v === 'number' && isFinite(v) ? v : 0);
  const sum = (arr, f) => (arr || []).reduce((a, x) => a + n(f(x)), 0);

  function ordinaryTax(ti, br) {
    let tax = 0, lo = 0;
    for (const [hi, r] of br) { if (ti > lo) tax += (Math.min(ti, hi) - lo) * r; lo = hi; }
    return tax;
  }
  function bracketOf(ti, br) {
    let lo = 0;
    for (let i = 0; i < br.length; i++) { if (ti <= br[i][0]) return { i, rate: br[i][1], floor: lo, ceil: br[i][0] }; lo = br[i][0]; }
  }
  // Qualified Dividends and Capital Gain Tax Worksheet / Schedule D Tax Worksheet (incl. 25% unrecaptured 1250 gain)
  function capGainTax(ti, pref, unrec, br, cg0, cg15) {
    pref = Math.max(0, Math.min(ti, pref));
    if (pref <= 0) return ordinaryTax(ti, br);
    const u = Math.max(0, Math.min(unrec, pref));
    const ord = ti - pref, rest = pref - u;
    let tax = ordinaryTax(ord, br);
    tax += Math.min(ordinaryTax(ord + u, br) - ordinaryTax(ord, br), u * 0.25);
    const base = ord + u;
    const in0 = Math.max(0, Math.min(rest, cg0 - base));
    const in15 = Math.max(0, Math.min(rest - in0, cg15 - Math.max(base, cg0)));
    tax += in15 * 0.15 + (rest - in0 - in15) * 0.20;
    return Math.min(tax, ordinaryTax(ti, br));
  }
  const phase100 = (amt, magi, start) => (magi <= start ? amt : Math.max(0, amt - 100 * Math.floor((magi - start) / 1000)));

  function taxableSS(ss, otherIncome, taxExempt, status) {
    if (ss <= 0) return 0;
    const prov = otherIncome + taxExempt + ss / 2;
    const [b1, b2] = joint(status) ? [32000, 44000] : status === 'mfs' ? [0, 0] : [25000, 34000];
    if (prov <= b1) return 0;
    if (prov <= b2) return Math.min(0.5 * ss, 0.5 * (prov - b1));
    return Math.min(0.85 * ss, 0.85 * (prov - b2) + Math.min(0.5 * ss, 0.5 * (b2 - b1)));
  }

  /**
   * compute(data, year, levers) -> result
   * data: the household profile (see references/data-schema.md)
   * levers: { bizExtra, extra401k, extraHSA, iraDeductible, rothConversion, extraGains, extraCharity, wageChange, milesExtra }
   */
  function compute(data, year, levers) {
    const L = LAW[year];
    if (!L) throw new Error('No tax law table for ' + year);
    const lv = Object.assign({ bizExtra: 0, extra401k: 0, extraHSA: 0, iraDeductible: 0, rothConversion: 0, extraGains: 0, extraCharity: 0, wageChange: 0, milesExtra: 0 }, levers || {});
    const st = data.filingStatus, T = tbl(st), J = joint(st);
    const inc = data.income || {}, adj = data.adjustments || {}, itm = data.itemized || {}, pay = data.payments || {}, cr = data.credits || {};
    const r = { year, filingStatus: st, warnings: [] };

    // ---------- Wages (W-2 box 1). wageChange and extra401k apply to the first W-2 (the main job).
    // When pay or pre-tax 401(k) changes, payroll withholding moves with it at the W-2's own average rate
    // (levers.withholdFollowsPay, default true). Set it false for money already withheld in a past year.
    const follow = lv.withholdFollowsPay !== false;
    const w2 = (inc.w2 || []).map((w, i) => Object.assign({}, w, i === 0 ? {
      fedWithheld: n(w.fedWithheld) + (follow && n(w.box1) > 0 ? (lv.wageChange - lv.extra401k) * n(w.fedWithheld) / n(w.box1) : 0),
      stateWithheld: n(w.stateWithheld) + (follow && n(w.box1) > 0 ? (lv.wageChange - lv.extra401k) * n(w.stateWithheld) / n(w.box1) : 0),
      box1: n(w.box1) + lv.wageChange - lv.extra401k,
      box3: Math.min(L.ssWageBase, n(w.box3) + lv.wageChange),
      box5: n(w.box5) + lv.wageChange,
    } : {}));
    const wages = sum(w2, (w) => w.box1);
    const ssWagesBy = (who) => sum(w2.filter((w) => (w.who || 'primary') === who), (w) => w.box3);
    const medWages = sum(w2, (w) => w.box5);

    // ---------- Schedule C businesses
    const biz = (inc.schedC || []).map((b, i) => {
      const isLever = i === (inc.schedC || []).findIndex((x) => x.lever) || ((inc.schedC || []).every((x) => !x.lever) && i === 0);
      const miles = n(b.miles) + (isLever ? lv.milesExtra : 0);
      const homeOffice = Math.min(300, n(b.homeOfficeSqft)) * 5;
      const expenses = n(b.expenses) + (isLever ? lv.bizExtra : 0) + homeOffice + miles * n(b.mileRate || L.mileRate);
      const net = n(b.revenue) - expenses;
      return { name: b.name || 'Business', who: b.who || 'primary', revenue: n(b.revenue), expenses, net, isLever, sstb: !!b.sstb };
    });
    const bizNet = sum(biz, (b) => b.net);
    // SE tax per person
    let seTax = 0;
    for (const who of ['primary', 'spouse']) {
      const net = sum(biz.filter((b) => b.who === who), (b) => b.net) + (who === 'primary' ? n(inc.otherSEIncome) : 0);
      const e = Math.max(0, net) * 0.9235;
      if (e >= 400) seTax += 0.124 * Math.max(0, Math.min(e, L.ssWageBase - ssWagesBy(who))) + 0.029 * e;
    }
    r.seTax = Math.round(seTax);
    const halfSE = seTax / 2;
    r.bizNet = Math.round(bizNet); r.businesses = biz;

    // ---------- Capital gains (net loss limited to 3,000 / 1,500 MFS)
    const ltcg = n(inc.ltcg) + lv.extraGains, stcg = n(inc.stcg);
    const netCG = ltcg + stcg;
    const lossLimit = st === 'mfs' ? 1500 : 3000;
    const cgIncluded = netCG < 0 ? Math.max(netCG, -lossLimit) : netCG;
    const prefGain = Math.max(0, Math.min(ltcg, netCG)); // net LTCG eligible for 0/15/20
    if (netCG < -lossLimit) r.warnings.push('Capital loss above $' + lossLimit.toLocaleString() + ' carries forward to next year.');

    // ---------- Total income & AGI
    const otherInc = n(inc.interest) + n(inc.ordDiv) + cgIncluded + n(inc.iraTaxable) + lv.rothConversion + n(inc.pensionTaxable) +
      bizNet + n(inc.otherSEIncome) + n(inc.rentalNet) + n(inc.k1Net) + n(inc.unemployment) + n(inc.otherIncome) + n(inc.otherGains4797);
    const aboveLine = halfSE + n(adj.hsa) + lv.extraHSA + n(adj.ira) + lv.iraDeductible + n(adj.studentLoan) + n(adj.seHealth) + n(adj.seRetirement) + n(adj.other);
    const ssTaxable = taxableSS(n(inc.ssBenefits), wages + otherInc - aboveLine, n(inc.taxExemptInterest), st);
    r.ssTaxable = Math.round(ssTaxable);
    r.totalIncome = Math.round(wages + otherInc + ssTaxable);
    r.agi = Math.round(r.totalIncome - aboveLine);
    const agi = r.agi, magi = agi;

    // ---------- Deductions
    const people = [data.primary || {}, J ? (data.spouse || {}) : null].filter(Boolean);
    const addlCount = people.reduce((a, p) => a + (p.age >= 65 ? 1 : 0) + (p.blind ? 1 : 0), 0);
    r.std = L.std[T] + addlCount * ((st === 'single' || st === 'hoh') ? L.addlStd.unmarried : L.addlStd.married);
    const capKey = st === 'mfs' ? 'mfs' : 'normal';
    let saltCap = L.saltCap[capKey];
    if (magi > L.saltPhase[capKey]) saltCap = Math.max(L.saltFloor[capKey], saltCap - 0.30 * (magi - L.saltPhase[capKey]));
    const stateIncomeTaxPaid = itm.stateIncomeTax != null ? n(itm.stateIncomeTax) : sum(w2, (w) => w.stateWithheld) + n(pay.stateOtherWithheld) + n(pay.stateEstimates) + n(itm.priorStateBalancePaid);
    const saltRaw = Math.max(stateIncomeTaxPaid, n(itm.salesTax)) + n(itm.realEstateTax) + n(itm.personalPropertyTax);
    r.salt = Math.min(saltRaw, saltCap);
    const medical = Math.max(0, n(itm.medical) - 0.075 * agi);
    const charityTotal = n(itm.charityCash) + n(itm.charityNonCash) + lv.extraCharity;
    const charityItem = Math.max(0, charityTotal - L.charityFloorPct * agi);
    r.itemized = Math.round(medical + r.salt + n(itm.mortgageInterest) + n(itm.investmentInterest) + charityItem + n(itm.other));
    r.useItemized = data.forceItemize === true || (data.forceItemize !== false && r.itemized > r.std);
    if (st === 'mfs' && data.spouseItemizes) r.useItemized = true;
    r.deduction = r.useItemized ? r.itemized : r.std;
    const nonItemCharity = r.useItemized ? 0 : Math.min(n(itm.charityCash) + lv.extraCharity, J ? L.nonItemizerCharity.mfj : L.nonItemizerCharity.normal);

    // Schedule 1-A (OBBBA, 2025-2028): tips, overtime, car loan interest, seniors. Not allowed MFS (except car loan).
    const phStart = J ? 300000 : 150000;
    r.tipsDed = st === 'mfs' ? 0 : phase100(Math.min(n(inc.tips), 25000), magi, phStart);
    r.otDed = st === 'mfs' ? 0 : phase100(Math.min(n(inc.overtimePremium), J ? 25000 : 12500), magi, phStart);
    const carStart = J ? 200000 : 100000;
    const carRaw = Math.min(n(data.carLoanInterest), 10000);
    r.carDed = magi <= carStart ? carRaw : Math.max(0, carRaw - 200 * Math.ceil((magi - carStart) / 1000));
    const seniors = st === 'mfs' ? 0 : people.filter((p) => p.age >= 65).length;
    r.seniorDed = Math.round(seniors * Math.max(0, 6000 - 0.06 * Math.max(0, magi - (J ? 150000 : 75000))));
    r.sched1A = Math.round(r.tipsDed + r.otDed + r.carDed + r.seniorDed);

    // ---------- QBI (section 199A). Simplified; above the threshold assumes no W-2 wages/property (conservative).
    const tiBeforeQBI = Math.max(0, agi - r.deduction - nonItemCharity - r.sched1A);
    const qbiKey = J ? 'mfj' : st === 'mfs' && L.qbiThreshold.mfs ? 'mfs' : 'normal';
    const thr = L.qbiThreshold[qbiKey], range = L.qbiRange[J ? 'mfj' : 'normal'];
    const qbiBase = bizNet + n(inc.otherQBI) - halfSE * (bizNet > 0 ? 1 : 0) - n(adj.seHealth) - n(adj.seRetirement);
    let qbiComp = Math.max(0, qbiBase) * 0.20;
    if (tiBeforeQBI > thr) {
      const f = Math.min(1, (tiBeforeQBI - thr) / range);
      qbiComp *= (1 - f);
      if (qbiBase > 0) r.warnings.push('Income is above the QBI threshold. The business deduction is figured conservatively (as if the business has no employees or equipment). Ask your preparer.');
    }
    const reitComp = n(inc.reitDividends) * 0.20;
    const netCapForQBI = n(inc.qualDiv) + prefGain;
    r.qbiDed = Math.round(Math.min(qbiComp + reitComp, 0.20 * Math.max(0, tiBeforeQBI - netCapForQBI)));

    r.taxableIncome = Math.max(0, Math.round(tiBeforeQBI - r.qbiDed));
    const ti = r.taxableIncome;
    const br = L.brackets[T];
    const pref = n(inc.qualDiv) + prefGain;
    r.regTax = Math.round(capGainTax(ti, pref, n(inc.unrec1250), br, L.cg0[T], L.cg15[T]));
    r.prefIncome = Math.round(Math.max(0, Math.min(ti, pref)));
    r.ordinaryTI = ti - r.prefIncome;
    r.bracket = bracketOf(r.ordinaryTI, br);

    // ---------- AMT (simplified: adds back SALT or the standard deduction; uses the same capital gain rates)
    const amti = ti + (r.useItemized ? r.salt : 0) + (r.useItemized ? 0 : r.std);
    let ex = L.amtExempt[T] - 0.5 * Math.max(0, amti - L.amtPhase[T]);
    ex = Math.max(0, ex);
    const amtBase = Math.max(0, amti - ex);
    const a28 = L.amt28[st === 'mfs' ? 'mfs' : 'normal'];
    const amtPref = Math.min(amtBase, r.prefIncome);
    const amtOrd = amtBase - amtPref;
    const tmtOrd = amtOrd <= a28 ? amtOrd * 0.26 : a28 * 0.26 + (amtOrd - a28) * 0.28;
    const in0 = Math.max(0, Math.min(amtPref, L.cg0[T] - amtOrd));
    const in15 = Math.max(0, Math.min(amtPref - in0, L.cg15[T] - Math.max(amtOrd, L.cg0[T])));
    const tmt = tmtOrd + in15 * 0.15 + (amtPref - in0 - in15) * 0.20;
    r.amt = Math.max(0, Math.round(tmt - r.regTax));
    if (r.amt > 0) r.warnings.push('Alternative minimum tax may apply (about $' + r.amt.toLocaleString() + '). This estimate includes it, but your preparer should confirm.');

    // ---------- Credits
    const kids = n(data.dependents && data.dependents.ctcChildren), others = n(data.dependents && data.dependents.otherDependents);
    const ctcStart = J ? 400000 : 200000;
    let ctcTotal = kids * L.ctc + others * 500;
    ctcTotal = Math.max(0, ctcTotal - 50 * Math.ceil(Math.max(0, magi - ctcStart) / 1000));
    const taxBeforeCredits = r.regTax + r.amt;
    const nonref = Math.min(taxBeforeCredits, n(cr.foreignTax) + n(cr.otherNonrefundable));
    const afterOther = taxBeforeCredits - nonref;
    const ctcUsed = Math.min(afterOther, ctcTotal);
    const earned = wages + Math.max(0, bizNet - halfSE);
    const actc = Math.min(Math.max(0, ctcTotal - ctcUsed), kids * L.ctcRefundable, Math.max(0, 0.15 * (earned - 2500)));
    r.ctc = Math.round(ctcUsed); r.actc = Math.round(actc);
    r.credits = Math.round(nonref + ctcUsed);
    if (kids > 0 && earned < 70000) r.warnings.push('With children and this income you may qualify for the Earned Income Credit, which this estimate does not include. Your refund could be higher.');

    // ---------- Other taxes
    const seEarn0 = Math.max(0, bizNet + n(inc.otherSEIncome)) * 0.9235; const seEarn = seEarn0 >= 400 ? seEarn0 : 0;
    const medThr = J ? 250000 : st === 'mfs' ? 125000 : 200000;
    r.addlMedicare = Math.round(0.009 * Math.max(0, medWages - medThr) + 0.009 * Math.max(0, seEarn - Math.max(0, medThr - medWages)));
    const nii0 = n(inc.interest) + n(inc.ordDiv) + Math.max(0, cgIncluded) + Math.max(0, n(inc.passiveIncome)) + n(inc.niiOther);
    const stateAlloc = r.useItemized && agi > 0 ? Math.min(stateIncomeTaxPaid, r.salt) * Math.min(1, nii0 / agi) : 0;
    r.niit = Math.round(0.038 * Math.max(0, Math.min(nii0 - stateAlloc, magi - medThr)));
    r.otherTaxes = Math.round(n(data.otherFederalTaxes));
    r.fedTotalTax = Math.max(0, taxBeforeCredits - r.credits) + r.seTax + r.addlMedicare + r.niit + r.otherTaxes;
    r.fedPayments = Math.round(sum(w2, (w) => w.fedWithheld) + n(pay.fedOtherWithheld) + n(pay.fedEstimates) + actc + n(cr.refundable));
    r.fedRefund = r.fedPayments - r.fedTotalTax;

    // ---------- State
    r.state = computeState(data, year, { agi, ti, r, ltcg: prefGain, stateIncomeTaxPaid, w2, lv });
    r.totalTax = r.fedTotalTax + r.state.total;
    r.totalRefund = r.fedRefund + r.state.refund;
    r.effectiveRate = agi > 0 ? r.totalTax / agi : 0;
    return r;
  }

  /*
   * Generic state model, filled per user in data.state.years[year]:
   * { model:'none'|'brackets', base:'agi'|'federalTaxable', addFederalDeductions:['tips','overtime','qbi','senior','car'],
   *   addStateTaxIfItemizing:bool, stdDeduction, stdPhaseStart, stdPhaseEnd, allowFederalItemized:bool,
   *   exemptionPerPerson, exemptionCount, ltcgExclusionPct, otherAdds, otherSubs, retirementSub,
   *   brackets:[[upTo, rate],...], credits, otherTax, localRate, conformsToBizDeduction(default true) }
   */
  function computeState(data, year, ctx) {
    const s = (data.state && data.state.years && data.state.years[year]) || null;
    const pay = data.payments || {};
    const withheld = sum(ctx.w2, (w) => w.stateWithheld) + n(pay.stateOtherWithheld) + n(pay.stateEstimates);
    const out = { code: data.state && data.state.code, model: s ? s.model : 'none', taxable: 0, tax: 0, total: 0, withheld: Math.round(withheld), refund: 0, marginal: 0 };
    if (!s || s.model === 'none') { out.refund = Math.round(withheld); return out; }
    const r = ctx.r;
    let base;
    if (s.base === 'federalTaxable') {
      base = ctx.ti;
      const add = new Set(s.addFederalDeductions || []);
      if (add.has('tips')) base += r.tipsDed; if (add.has('overtime')) base += r.otDed;
      if (add.has('qbi')) base += r.qbiDed; if (add.has('senior')) base += r.seniorDed; if (add.has('car')) base += r.carDed;
      if (s.addStateTaxIfItemizing && r.useItemized) base += Math.min(ctx.stateIncomeTaxPaid, r.salt);
    } else {
      base = ctx.agi;
      let ded = n(s.stdDeduction);
      if (s.stdPhaseEnd > s.stdPhaseStart) {
        if (ctx.agi >= s.stdPhaseEnd) ded = 0;
        else if (ctx.agi > s.stdPhaseStart) ded = ded * (s.stdPhaseEnd - ctx.agi) / (s.stdPhaseEnd - s.stdPhaseStart);
      }
      if (s.allowFederalItemized && r.useItemized) ded = Math.max(ded, r.itemized - Math.min(ctx.stateIncomeTaxPaid, r.salt));
      base -= ded;
      out.deduction = Math.round(ded);
    }
    base += n(s.otherAdds);
    base -= n(s.exemptionPerPerson) * n(s.exemptionCount);
    base -= Math.round(n(s.ltcgExclusionPct) * Math.max(0, ctx.ltcg));
    base -= n(s.otherSubs);
    base -= Math.min(n(s.retirementSub), n(ctx.lv.rothConversion) + n((data.income || {}).iraTaxable) + n((data.income || {}).pensionTaxable));
    out.taxable = Math.max(0, Math.round(base));
    const br = s.brackets || [];
    out.tax = Math.round(ordinaryTax(out.taxable, br));
    const b = bracketOf(out.taxable, br); out.marginal = b ? b.rate : 0;
    out.total = Math.max(0, out.tax + n(s.otherTax) - n(s.credits)) + Math.round(n(s.localRate) * out.taxable);
    out.refund = Math.round(withheld - out.total);
    return out;
  }

  // Extra lever amount needed to drop one federal bracket (binary search), or null.
  function dropPoint(data, year, levers, leverName, maxExtra) {
    const r0 = compute(data, year, levers);
    if (r0.bracket.i === 0) return null;
    const at = (x) => compute(data, year, Object.assign({}, levers, { [leverName]: n(levers[leverName]) + x }));
    if (at(maxExtra).bracket.i >= r0.bracket.i) return null;
    let lo = 0, hi = maxExtra;
    while (hi - lo > 1) { const m = Math.floor((lo + hi) / 2); if (at(m).bracket.i < r0.bracket.i) hi = m; else lo = m; }
    const r1 = at(hi);
    return { extra: hi, fromRate: r0.bracket.rate, toRate: r1.bracket.rate, saved: r1.totalRefund - r0.totalRefund };
  }

  const api = { LAW, compute, computeState, bracketOf, ordinaryTax, capGainTax, taxableSS, dropPoint };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.TaxEngine = api;
})(typeof window !== 'undefined' ? window : globalThis);
