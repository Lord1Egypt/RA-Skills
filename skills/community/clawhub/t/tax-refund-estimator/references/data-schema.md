# household.json

One file drives the check script and the page. All amounts are yearly dollars (numbers, no strings). Leave out anything that is zero.

```json
{
  "meta": {
    "title": "2026 Tax Refund Estimator",
    "household": "Sam & Alex",            // optional label shown under the title
    "priorYear": 2025, "taxYear": 2026,
    "builtOn": "Jan 5, 2027",
    "notes": ["Plain-language notes shown on the page: what changed, one-offs removed, what isn't modeled."],
    "reconNote": "Only if last year didn't match: say why.",
    "assumeNote": "Optional override for the text above the editable assumptions."
  },
  "prior":   { "profile": { /* last year's profile */ },
               "filed": { "agi": 0, "taxableIncome": 0, "fedTotalTax": 0, "fedRefund": 0,
                          "stateTax": 0, "stateRefund": 0, "totalRefund": 0 } },
  "current": { "profile": { /* this year's profile */ } },
  "levers":  { "defaults": { "extra401k": 0 },     // starting slider positions
               "hints":    { "extraHSA": "Personal hint text" },
               "labels":   { "bizExtra": "Extra equipment spending" },
               "show":     ["bizExtra", "extra401k"] }   // optional; default = the levers that apply
}
```

`fedRefund`/`stateRefund` are negative when they owed. `stateTax` is the state's total tax after credits.

## Profile

```json
{
  "filingStatus": "mfj",                 // single | mfj | mfs | hoh | qss
  "primary": { "label": "You", "age": 44, "blind": false },
  "spouse":  { "label": "Spouse", "age": 44 },      // mfj/qss only. Age as of Dec 31 of the year
  "dependents": { "ctcChildren": 2, "otherDependents": 0 },   // children under 17 with SSN; other dependents ($500 credit)
  "income": {
    "w2": [ { "who": "primary", "label": "Main job",
              "box1": 0, "box3": 0, "box5": 0,             // wages, Social Security wages, Medicare wages
              "fedWithheld": 0, "stateWithheld": 0 } ],      // box 2, box 17
    "tips": 0,                 // qualified tips (Schedule 1-A line 4c / W-2 box 7 for 2026)
    "overtimePremium": 0,      // qualified overtime premium (Schedule 1-A line 14c)
    "interest": 0, "taxExemptInterest": 0,
    "ordDiv": 0, "qualDiv": 0,
    "reitDividends": 0,        // section 199A dividends (Form 8995 line 6), for the QBI deduction
    "ltcg": 0, "stcg": 0,      // net long-term and short-term gain/loss, INCLUDING Form 4797 section 1231 gains
    "unrec1250": 0,            // unrecaptured section 1250 gain (Schedule D line 19)
    "iraTaxable": 0, "pensionTaxable": 0, "ssBenefits": 0,   // ssBenefits = total benefits (box 5 of SSA-1099)
    "rentalNet": 0, "k1Net": 0,             // Schedule E rental / partnership-S corp lines as they hit Schedule 1
    "passiveIncome": 0,        // positive passive income subject to the 3.8% NIIT (rental profit etc.)
    "unemployment": 0, "otherIncome": 0,
    "schedC": [ { "name": "Business", "who": "primary", "revenue": 0,
                  "expenses": 0,          // all expenses except home office and mileage
                  "homeOfficeSqft": 0,    // simplified method ($5/sq ft, max 300)
                  "miles": 0, "mileRate": 0.70,   // omit mileRate to use the year's IRS rate
                  "lever": true } ],      // the business the "extra business spending" slider adds to
    "otherSEIncome": 0, "otherQBI": 0
  },
  "adjustments": { "hsa": 0, "ira": 0, "studentLoan": 0, "seHealth": 0, "seRetirement": 0, "other": 0 },
  "itemized": {
    "medical": 0,                 // total medical; the engine applies the 7.5% floor
    "stateIncomeTax": null,       // leave null to use state withholding + estimates (normal case)
    "salesTax": 0, "realEstateTax": 0, "personalPropertyTax": 0,
    "mortgageInterest": 0, "investmentInterest": 0,
    "charityCash": 0, "charityNonCash": 0, "other": 0
  },
  "forceItemize": null,           // true/false to override the automatic choice
  "carLoanInterest": 0,           // new US-assembled car loan interest (Schedule 1-A Part IV)
  "payments": { "fedOtherWithheld": 0, "fedEstimates": 0, "stateOtherWithheld": 0, "stateEstimates": 0 },
  "credits":  { "foreignTax": 0, "otherNonrefundable": 0, "refundable": 0 },
  "otherFederalTaxes": 0,         // anything on Schedule 2 the engine doesn't compute (not SE/NIIT/0.9% Medicare)
  "state": { "code": "SC", "years": { "2025": { /* see state-guide.md */ }, "2026": { } } }
}
```

`fedOtherWithheld` = 1040 line 25b + 25c (1099 withholding, and the extra Medicare withholding from Form 8959 line 24).

## Levers (keys)
`bizExtra`, `milesExtra`, `extra401k`, `extraHSA`, `iraDeductible`, `rothConversion`, `extraGains` (negative = harvest a loss), `extraCharity`, `wageChange`. `extra401k` and `wageChange` apply to the first W-2; payroll withholding moves with them at that W-2's average rate unless the page toggle is off.
