# State model

The engine has one generic state model. You fill it per state and per year in `profile.state.years["2026"]` (and the prior year). Check the current year's rules with the state revenue department: many states changed rates for 2026.

```json
{
  "model": "brackets",              // or "none" (no income tax)
  "base": "agi",                    // "agi" (federal AGI) or "federalTaxable" (federal taxable income)
  "stdDeduction": 0,                // state standard deduction (base "agi" only)
  "stdPhaseStart": 0, "stdPhaseEnd": 0,   // linear phase-out of stdDeduction by federal AGI, if any
  "allowFederalItemized": false,    // state lets you use federal itemized (minus state income tax) instead
  "addFederalDeductions": [],       // base "federalTaxable": federal deductions the state adds back: "tips","overtime","qbi","senior","car"
  "addStateTaxIfItemizing": false,  // base "federalTaxable": add back state income tax deducted on Schedule A
  "exemptionPerPerson": 0, "exemptionCount": 0,
  "ltcgExclusionPct": 0,            // share of net long-term gain excluded (SC 0.44)
  "retirementSub": 0,               // cap on a retirement income subtraction
  "otherAdds": 0, "otherSubs": 0,   // anything else (US Treasury interest, etc.)
  "brackets": [[30000, 0.0199], [1e15, 0.0521]],   // [upTo, rate]; last upTo = 1e15
  "credits": 0, "otherTax": 0,
  "localRate": 0                    // flat local income tax on state taxable income, if any
}
```

## No income tax on wages
Alaska, Florida, Nevada, New Hampshire, South Dakota, Tennessee, Texas, Washington, Wyoming: `{"model": "none"}`. (Washington taxes large capital gains: if the user sold over about $270K of stock, mention it.)

## Worked example: South Carolina
2025 (old law): starts from federal taxable income.
```json
{"model":"brackets","base":"federalTaxable","addFederalDeductions":["tips","overtime","qbi"],"addStateTaxIfItemizing":true,
 "ltcgExclusionPct":0.44,"otherSubs":0,"brackets":[[3560,0],[17830,0.03],[1e15,0.06]],"credits":350}
```
(`credits` 350 = the two-wage-earner credit seen on one return; read the real credit from the user's return.)

2026 (Act 110 / H.4216): starts from federal AGI, no federal standard or itemized deduction, SC Income Adjusted Deduction $30,000 MFJ ($15,000 single, $22,500 HOH) phased out between federal AGI $80K-$190K MFJ ($40K-$95K single, $60K-$142.5K HOH), 1.99% to $30,000 and 5.21% above.
```json
{"model":"brackets","base":"agi","stdDeduction":30000,"stdPhaseStart":80000,"stdPhaseEnd":190000,
 "ltcgExclusionPct":0.44,"brackets":[[30000,0.0199],[1e15,0.0521]]}
```
Source: SC Revenue and Fiscal Affairs fiscal impact statement for H.4216 (Feb 24, 2026).

## Worked example: North Carolina (2026)
Flat 3.99% on federal AGI after the NC standard deduction ($12,750 single, $25,500 MFJ, $19,125 HOH). Many subtractions (Social Security, US interest) go in otherSubs.
```json
{"model":"brackets","base":"agi","stdDeduction":25500,"brackets":[[1e15,0.0399]]}
```

## Other states
Use the same fields. For a state with personal exemptions or credits instead of a deduction, put the dollar credit in `credits`. Always re-create last year's state tax line first (Step 4 of the skill): if that matches, the current-year setup is usually right too.
