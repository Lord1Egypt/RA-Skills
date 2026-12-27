---
name: in-nps-contribution-tax
description: Estimate tax saved by NPS under 80CCD(1B) and employer 80CCD(2) for old and new regime (NPS tax benefit, 80CCD, Tier 1, Form 16).
homepage: https://incometax.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🧾" },
    "india":
      {
        "area": "investments",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried"],
        "evidence": "https://www.pfrda.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# NPS tax benefit planner

## When to use

- "NPS se tax kitna bachega"
- "How much tax do I save if I put 50,000 in NPS?"
- "Mere employer ka NPS contribution tax free hai kya?"

## What you need

Which tax regime the user files under, annual taxable income or slab, own yearly NPS contribution, and employer NPS contribution with basic plus DA from the payslip or Form 16.
Ask for each missing item once.

## Steps

1. Collect the inputs above. If the user sends a payslip or Form 16, read the NPS lines and basic plus DA from it.
2. Get the current deduction limits for 80CCD(1B) and 80CCD(2) and which of them the chosen regime allows from the user's Form 16 or from https://incometax.gov.in/. Do not quote tax limits, rates or dates from memory; take them from the user's document or from the linked official page, and say to check that page if you cannot open it.
3. Work out the deductible amount for each section as the lower of what the user pays and the limit.
4. Estimate saving as deductible amount times the user's slab rate, add cess only if the user confirms it applies, and show old regime and new regime side by side.
5. State that this is an estimate from the numbers given, and that the final tax comes from the filed return or a chartered accountant.

## Privacy

Do not keep salary figures after the answer unless the user asks.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: the key number or answer. Then the assumptions used, then the next action.

## Sources

https://incometax.gov.in/
https://www.pfrda.org.in/
