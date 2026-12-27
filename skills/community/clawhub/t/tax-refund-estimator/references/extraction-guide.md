# Reading a return into the profile (2025 Form 1040)

Read the forms, not summary pages. Tax software packets often start with a comparison page; use it to check totals.

## Form 1040
| Field | Where |
|---|---|
| filingStatus | top of page 1 |
| ages | page 1 "born before January 2, 1961" boxes (65+), or ask |
| w2[].box1 | each W-2 box 1 (1040 line 1a total must match) |
| interest | line 2b · taxExemptInterest line 2a |
| ordDiv / qualDiv | line 3b / 3a |
| iraTaxable / pensionTaxable | line 4b / 5b (a rollover shows 4a with 0 on 4b) |
| ssBenefits | line 6a (total), not 6b |
| ltcg | Schedule D line 15 (plus short-term on line 7 → stcg). If line 7a has a gain from Form 4797, it is in Schedule D line 11; include it in ltcg |
| deduction check | line 12e |
| QBI check | line 13a · Schedule 1-A check line 13b |
| taxableIncome (filed) | line 15 |
| fedTotalTax (filed) | line 24 |
| fed withholding | line 25a = sum of W-2 box 2; 25b + 25c → payments.fedOtherWithheld |
| fedEstimates | line 26 |
| fedRefund (filed) | line 34 (or minus line 37 if they owed) |

## Schedules
- **Schedule 1:** line 3 business (from Schedule C), line 5 rental/K-1 → rentalNet or k1Net (split using Schedule E pages 1 and 2), line 7 unemployment, line 8 other. Part II adjustments → adjustments.* (HSA line 13, half SE tax is computed by the engine, don't enter it).
- **Schedule 1-A (new for 2025):** line 4c qualified tips → tips; line 14c overtime → overtimePremium; line 22-23 car loan interest → carLoanInterest; line 36 seniors (engine computes from ages).
- **Schedule A:** 1 medical (before floor), 5a state income tax (leave stateIncomeTax null if it equals withholding + estimates; otherwise enter it), 5b real estate, 5c personal property, 8a-8e mortgage interest, 9 investment interest, 11 cash charity, 12 non-cash, 16 other.
- **Schedule B:** check interest/dividend totals; US Treasury interest matters for many states.
- **Schedule C:** line 1 revenue; line 28 total expenses → expenses (minus anything you enter as miles); line 30 home office: simplified method shows square footage → homeOfficeSqft. Net = line 31.
- **Schedule D:** line 19 unrecaptured 1250 gain → unrec1250. Line 21 capital loss limit.
- **Schedule E:** rental net per property; passive losses over $150K AGI are usually suspended (the Schedule 1 line already reflects that).
- **Schedule 2:** line 4 SE tax (engine computes), line 11 0.9% Medicare (computes), line 12 NIIT (computes). Anything else (household employment, early-withdrawal 10% penalty, etc.) → otherFederalTaxes.
- **Schedule 3:** line 1 foreign tax credit → credits.foreignTax; other nonrefundable credits (child care, education, energy) → credits.otherNonrefundable; refundable credits → credits.refundable.
- **Form 8959:** line 1 Medicare wages (sum of box 5); line 24 extra Medicare withheld (part of 1040 line 25c).
- **Form 8960:** line 8 investment income; line 9b state tax allocated (engine approximates).
- **Form 8995:** line 6 REIT/PTP dividends → reitDividends.
- **Form 8889:** line 9 employer HSA contributions (already excluded from W-2 box 1); line 13 deduction → adjustments.hsa. Unused room = line 3 or 6 limit minus lines 9 + 13.
- **W-2:** box 1, 3, 5, 2, 17. Box 12 code D/E = 401(k)/403(b) deferrals (box 5 minus box 1 is a good estimate if box 12 is missing). Code W = HSA through payroll. Box 7 = tips.
- **CTC:** Schedule 8812 or the dependents section → ctcChildren (under 17 with SSN) and otherDependents.

## State return
Read: starting point (federal AGI or federal taxable income), additions, subtractions, deductions/exemptions, tax, credits, withholding, refund. Fill state.years[priorYear] so the engine reproduces the state tax line exactly. Lump small subtractions you can't model into otherSubs (and additions into otherAdds), noting what they are.

## When it doesn't match
Work top-down: AGI first, then deductions, then taxable income, then tax.
1. **AGI off:** a missed income line (4797 gain, K-1, 1099-R, unemployment), HSA/IRA adjustment, or a Schedule C home-office amount.
2. **Deduction off:** Schedule A line 5a vs withholding (state refund from the prior year paid later?), charity floor (2026+), SALT cap phase-down over $500K MAGI.
3. **Taxable income off:** Schedule 1-A (tips/overtime/senior/car), QBI (REIT dividends, small side businesses with a home office).
4. **Tax off with taxable income right:** capital gains stacking: qualified dividends, unrecaptured 1250 gain at 25%, 28% collectibles (not modeled; enter the difference in otherFederalTaxes). Off by $1 is rounding (the IRS tax table rounds).
5. **Total tax off with tax right:** Schedule 2 items (SE tax under $400 net isn't owed; 0.9% Medicare uses Medicare wages; NIIT uses investment income minus allocated state tax), Schedule 3 credits.
6. **Refund off with total tax right:** withholding lines 25b/25c, estimates, refundable credits.
Never change filed numbers to force a match.
