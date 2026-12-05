---
name: dental-insurance-maximizer
description: Use when you have dental insurance and a treatment plan (crowns, root canals, implants, fillings), are deciding whether a plan's premium is worth it, or want to split major work across two plan years — models annual maximums, deductibles, class coinsurance (preventive 100% / basic 80% / major 50%), waiting periods, and missing-tooth clauses, then schedules each procedure into the plan year that minimizes patient out-of-pocket, typically saving $500-$1,500 on a single implant-and-crown sequence versus doing everything in one calendar year.
version: 1.0.0
author: Denis Voronin
license: MIT
tags: [dental, insurance, out-of-pocket, treatment-plan, benefits]
---

# Dental Insurance Maximizer

## Overview
Dental insurance in the US is really a **coupon with a ceiling**: $1,000–$2,000 annual maximum, a deductible, and 100/80/50 coverage classes. Yet patients routinely leave money on the table in three predictable ways: they do a $4,000 implant + crown sequence inside one calendar year (hitting the max, then paying 100% of the overflow), they schedule a cleaning in December when January's new maximum is about to reset, and they carry premiums for years without ever pricing whether the benefit beats the $30–$60/month premium.

This skill is a scheduling optimizer for dental money. It models the plan mechanics (annual max, deductible application, class coinsurance, separate ortho lifetime max, waiting periods, missing-tooth clause), then **assigns each procedure to the plan year where your share is lowest** — the "December/January split" — and prices the alternative scenarios so the savings number is explicit, not folklore from a dentist's front desk.

## When to Use
- A treatment plan arrived with 2+ non-preventive procedures totaling more than the annual max
- Year-end approaching (Oct–Dec) with unused benefits — the reset planning window
- Choosing between two employer plans at open enrollment using actual expected treatment
- Wondering whether to drop dental insurance entirely (premium audit)
- An out-of-network dentist quoted "insurance will cover most of it"

**Don't use for:** medical/Medicare billing (different machine — see medical-bill-decoder), vision plans, or orthodontia-only full treatment planning (the ortho lifetime max is modeled, but phase planning is the ortho's job).

## Quick Start
```bash
# A classic sequence: implant + crown + a couple of fillings, $1,500 annual max
python3 scripts/dental_plan_optimizer.py plan \
    --max 1500 --deductible 50 --premium 42 \
    --treatment D6010:1950:2026-12-10 D2740:1450:2026-12-20 D2391:210:2026-12-20

# Split optimally across the Dec/Jan boundary (the whole point)
python3 scripts/dental_plan_optimizer.py plan --max 1500 --deductible 50 --premium 42 \
    --treatment D6010:1950 D2740:1450 D2391:210 --split

# Is the plan worth carrying at all?
python3 scripts/dental_plan_optimizer.py premium-audit --premium 42 --cleanings 2 --fillings 1

python3 scripts/dental_plan_optimizer.py --demo
```

## The Plan Model (what gets computed)
| Mechanic | Default | Effect |
|---|---|---|
| Annual maximum | $1,500 | plan pays until exhausted; overflow is 100% yours |
| Deductible | $50 | applies to basic/major, **not** preventive |
| Class split | prev 100% / basic 80% / major 50% | the ADA-code class table drives it |
| Waiting periods | basic 6 mo, major 12 mo | new plans defer major work — flagged, not silently assumed |
| Missing-tooth clause | off | teeth extracted pre-enrollment aren't covered for replacement — flag if dentist asks |

**Split algorithm:** procedures are bucketed by patient-share (major 50% first, then basic 20%), year 1's remaining maximum is filled with the highest-plan-share items that fit; everything else moves to year 2 (with a fresh deductible). The engine compares three scenarios — *all in year 1*, *optimal split*, *all in year 2* — and reports out-of-pocket for each.

## Verdicts
- `SPLIT SAVES $X` — the December/January move, with the exact procedure-per-year assignment
- `MAX EXHAUSTED — $Y SPILLS` — how much lands on you at 100%
- `PLAN UNDERWATER` — expected annual benefit < premium × 12 (drop it or downgrade)
- `PREMIUMS WIN` — coverage genuinely beats the premium at your usage

## Common Pitfalls
1. **Calendar-year vs plan-year.** Most plans reset January 1; some employers run fiscal years. `--split-date` overrides the boundary — check the SPD.
2. **Waiting periods on "new" insurance.** A job change can restart the 12-month major-work clock; the tool flags procedures scheduled inside their waiting window rather than pretending coverage exists.
3. **UCR vs negotiated fee.** Out-of-network "80% coverage" is 80% of the insurer's *allowed amount*, not of your dentist's fee — the $1,450 crown may have a $900 UCR, leaving you both coinsurance and the balance. Model with `--ucr-discount 0.65` to see the ugly version.
4. **December rush.** Everyone tries to use benefits in December; booked-out offices miss the calendar cutoff and the split silently fails. Schedule the January-half in October.
5. **Two cleanings are usually already worth half the premium** — run the premium audit before dropping a plan you actually use.

## Verification Checklist
- [ ] Annual max, deductible, and coinsurance classes match the plan's SPD (not the dentist's estimate)
- [ ] Each ADA code landed in the right class (table in scripts, editable)
- [ ] Split scenario total = sum of scenario per-procedure patient shares (script prints the check)
- [ ] Waiting-period flags reviewed if the plan is under 12 months old

## Example
$1,500-max plan, premium $42/mo. Treatment: implant (D6010, $1,950), crown (D2740, $1,450), two fillings (D2391/D2392, $470). All in one plan year: plan pays $1,500, you pay **$2,370**. Optimal split (fillings + implant before the boundary, crown after): two maximums apply, you pay **$1,859**. **Split saves $511** — and the script names which appointment goes in which year.
