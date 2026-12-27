---
name: in-home-loan-emi-property
description: Compute home loan EMI, eligibility and prepayment effect, with tax benefits under 80C and 24(b) (home loan EMI, interest rate, prepayment).
homepage: https://www.incometax.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧮" },
    "india":
      {
        "area": "housing-property",
        "access": "document",
        "languages": ["en", "hi"],
        "users": ["first-time-buyers", "salaried"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Home loan EMI and eligibility

## When to use

- "50 lakh ka loan 20 saal EMI kitni"
- "What EMI for a 40 lakh loan at 8.5 percent for 15 years?"
- "Prepayment karne se kitna fayda hoga?"

## What you need

Loan amount, annual interest rate and term, monthly income and existing EMIs for eligibility, and any prepayment amount and month. If the rate is unknown, ask the user to read it from their bank's page.

## Steps

1. Use the formula EMI = P x r x (1+r)^n / ((1+r)^n - 1), where r is the monthly rate (annual rate / 12 / 100) and n is months. Show EMI, total interest and total paid.
2. For eligibility, show the EMI as a share of monthly income; many banks look at this share, but ask the user's bank for its limit.
3. For prepayment, recompute with the reduced principal from that month and show interest saved or months saved.
4. For tax, mention that sections 80C (principal) and 24(b) (interest) exist and have limits that change; check the current limits on https://www.incometax.gov.in before stating them.
5. Say this is an estimate; the bank's schedule is final.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: EMI per month. Then total interest, the prepayment effect and the tax note with the link.

## Sources

https://www.incometax.gov.in
