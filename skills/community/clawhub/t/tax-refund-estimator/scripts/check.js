#!/usr/bin/env node
// Check a household file before building the page.
// Usage: node scripts/check.js household.json
// 1) Re-runs last year's profile under last year's law and compares it with the filed return.
// 2) Prints this year's forecast, the bracket, and what it takes to drop one bracket.
const path = require('path');
const E = require(path.join(__dirname, '..', 'assets', 'engine.js'));
const D = require(path.resolve(process.argv[2]));
const M = D.meta || {}, Y = M.taxYear || 2026, PY = M.priorYear || Y - 1;
const $ = (v) => (v < 0 ? '-' : '') + '$' + Math.abs(Math.round(v)).toLocaleString('en-US');
let worst = 0;
if (D.prior && D.prior.profile && D.prior.filed) {
  const R = E.compute(D.prior.profile, PY), F = D.prior.filed;
  console.log(`RECONCILE ${PY} (engine vs filed return)`);
  const rows = [['agi', R.agi, F.agi], ['taxableIncome', R.taxableIncome, F.taxableIncome], ['fedTotalTax', R.fedTotalTax, F.fedTotalTax], ['fedRefund', R.fedRefund, F.fedRefund], ['stateTax', R.state.total, F.stateTax], ['stateRefund', R.state.refund, F.stateRefund]];
  for (const [k, a, b] of rows) {
    if (b == null) continue;
    const gap = a - b; worst = Math.max(worst, Math.abs(gap));
    console.log(`  ${Math.abs(gap) <= 5 ? 'ok ' : 'GAP'} ${k.padEnd(14)} engine ${$(a).padStart(10)}  return ${$(b).padStart(10)}  diff ${$(gap)}`);
  }
  console.log(`  detail: deduction ${$(R.deduction)} (${R.useItemized ? 'itemized' : 'standard'}), sched1A ${$(R.sched1A)}, QBI ${$(R.qbiDed)}, regTax ${$(R.regTax)}, SE ${$(R.seTax)}, addlMed ${$(R.addlMedicare)}, NIIT ${$(R.niit)}, AMT ${$(R.amt)}, credits ${$(R.credits)}`);
  console.log(worst <= 50 ? `  RESULT: matches within ${$(worst)}` : `  RESULT: gap ${$(worst)}. Find the cause before showing the page (see references/extraction-guide.md, "When it doesn't match").`);
} else console.log('No prior profile/filed block: skipped reconciliation.');
const lv = (D.levers && D.levers.defaults) || {};
const r = E.compute(D.current.profile, Y, lv);
console.log(`\nFORECAST ${Y}`);
console.log(`  AGI ${$(r.agi)}  taxable ${$(r.taxableIncome)}  bracket ${Math.round(r.bracket.rate * 100)}%  federal tax ${$(r.fedTotalTax)}  state tax ${$(r.state.total)}`);
console.log(`  refund: federal ${$(r.fedRefund)}  state ${$(r.state.refund)}  total ${$(r.totalRefund)}`);
const key = (D.current.profile.income && (D.current.profile.income.schedC || []).length) ? 'bizExtra' : 'extra401k';
const dp = E.dropPoint(D.current.profile, Y, lv, key, 600000);
if (dp) console.log(`  drop ${Math.round(dp.fromRate * 100)}% -> ${Math.round(dp.toRate * 100)}%: ${$(dp.extra)} more ${key}, saves ${$(dp.saved)}`);
const r1 = E.compute(D.current.profile, Y, Object.assign({}, lv, { [key]: (lv[key] || 0) + 1000 }));
console.log(`  each extra $1,000 of ${key} saves ${$(r1.totalRefund - r.totalRefund)}`);
if (r.warnings.length) console.log('  warnings:\n   - ' + r.warnings.join('\n   - '));
process.exit(worst > 50 ? 2 : 0);
