---
name: in-emi-calculator
description: Calculate the EMI, total interest and an amortisation schedule for any loan from amount, rate and tenure (EMI calculator, home loan, car loan, personal loan)
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": {
      "emoji": "🔢"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://www.rbi.org.in",
      "checked": "2026-12-19"
    }
  }
---

# EMI and total interest calculator

## When to use

- "10 lakh ka loan 9% pe 5 saal EMI?"
- "Calculate the EMI for a 25 lakh loan at 8.5% for 20 years"
- The user forwards a document or message related to this task.

## What you need

Loan amount, annual interest rate and tenure in years or months.
Ask for any missing figure. Ask for processing fee if the user wants the total cost.

## Steps

1. Convert the rate to a monthly rate r (annual rate divided by 12 and 100) and tenure to n months.
2. Compute EMI = P*r*(1+r)^n/((1+r)^n-1). Round to the nearest rupee.
3. Compute total paid = EMI*n and total interest = total paid minus P.
4. If asked, show the first 3 months and the last month: interest part, principal part and balance.
5. Show the effect of a prepayment or a shorter tenure if the user asks.
6. Say the lender's schedule is final; fees and rate changes on floating loans will alter it.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with the EMI, then total interest and total paid.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.rbi.org.in
