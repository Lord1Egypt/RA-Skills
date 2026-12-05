# Dental Plan Mechanics — Reference

## 1. Why dental "insurance" is a coupon
Individual and group dental plans cap annual benefits at $1,000–$2,000 (a figure basically frozen since the 1970s when $1,000 bought a full year of care). Premiums run $360–$700/yr individual. For a household with two cleanings each and occasional fillings, plans roughly break even; for major work they are a discount coupon, not insurance. The optimization is therefore *scheduling*, not selection — extract the maximum possible plan dollars per calendar year.

## 2. The standard PPO plan shape
| Element | Typical range | Notes |
|---|---|---|
| Annual max | $1,000 / $1,500 / $2,000 | resets each calendar year; unused does NOT roll over |
| Deductible | $0–$100 | almost always waived for preventive (class I) |
| Class I preventive | 100% | cleanings (D1110/D1120), exams (D0120), x-rays (D0220/D0330), fluoride |
| Class II basic | 80% | fillings (D2140–D2394), simple extraction (D7140), scaling (D4341) |
| Class III major | 50% | crowns (D2710–D2752), implants (D6010), root canals (D3310–D3330), bridge/partial |
| Ortho | 50%, separate lifetime max $1,000–$2,000 | often adult-excluded |
| Waiting periods | 0 / 6 / 12 months by class | individual plans especially |

## 3. The ADA code class table (as encoded in the script)
Preventive: D0120, D0150, D0220, D0230, D0330, D1110, D1120, D1206
Basic: D2140, D2150, D2160, D2391, D2392, D2393, D2394, D2740? — **no**: D2740 (crown porcelain) is major. Basic oral surgery: D7140, D7210, D4341, D4355, D3240? — D3240 (root canal retreatment accessory) is major. The script's dict is the source of truth for its arithmetic; edit it to match your plan's SPD, because carriers occasionally reclassify (e.g., some classify scaling as class III after a periodontal diagnosis).

## 4. The December/January split — mechanics
Given annual max M and procedures with plan-share s_i and fee f_i, plan pays min(f_i × s_i, remaining M) per procedure in scheduling order. Optimizing across two years:
- Year 1 remaining max is filled with the procedures having the **highest plan-dollar density** (plan pays 50% of a major beats 20% of a basic per dollar of max consumed — but both consume max at their plan-paid amount).
- Year 2 gets a fresh max and a **fresh deductible** — the $50–$100 re-charge is included in the arithmetic.
- The optimizer prints all three scenarios (all-year-1 / split / all-year-2); split wins when total plan-share exceeds one annual max and treatment is deferrable. Clinical urgency overrides arithmetic — an infected tooth doesn't wait for January; the tool flags, you decide.

## 5. UCR / allowed-amount trap (out-of-network)
Out-of-network "80%" is 80% of the plan's allowed amount (UCR), e.g. $900 on a $1,450 crown. Patient = deductible + 20% × 900 + ($1,450 − $900) = 50 + 180 + 550 = **$780**, not the $340 in-network estimate. Non-participating dentists may also balance-bill beyond UCR depending on state rules. `--ucr-discount` (fraction of fee the insurer allows) models this.

## 6. Missing-tooth clause & replacement windows
Many plans won't pay to replace a tooth extracted **before** enrollment (missing-tooth clause) or a prosthesis less than 5 years old (replacement clause). If an extraction predates the plan and an implant is planned, call the carrier first — the denial arrives after the surgery.

## 7. Premium audit math
Expected annual benefit = Σ plan-paid (preventive at 100% + expected class work). Premium cost = monthly × 12 (often pre-tax via payroll — worth ~20–30%, which tilts borderline cases toward keeping). Employer-paid dental is free money — never waive it for a spouse's plan without this math.

## 8. Sources / grounding
- ADA Code on Dental Procedures and Nomenclature (CDT) code ranges
- NAIC & state DOI consumer guides on dental plan structure
- NADP (National Association of Dental Plans) industry statistics on annual maximums and enrollment
