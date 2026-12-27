---
name: in-compare-loan-offers
description: Compare two or more loan offers by APR, fees and total repayment, from the sanction letters you send (loan comparison, APR, processing fee, EMI)
homepage: https://www.bankbazaar.com
metadata:
  {
    "openclaw": {
      "emoji": "⚖️"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried",
        "shopkeepers"
      ],
      "evidence": "https://www.bankbazaar.com",
      "checked": "2026-12-19"
    }
  }
---

# Compare loan offers

## When to use

- "do banks ke offer compare karo"
- "Do banks ke offer compare karo"
- "Which of these two loan offers costs less?"
- The user forwards a document or message related to this task.

## What you need

Each offer: loan amount, interest rate, tenure, processing fee, other charges and prepayment terms, as a letter, screenshot or typed numbers.
Ask for anything missing.

## Steps

1. List each offer side by side: amount, rate, tenure, fees and charges, prepayment or foreclosure terms.
2. Compute EMI for each: EMI = P*r*(1+r)^n/((1+r)^n-1) with r as monthly rate.
3. Compute total outflow (EMIs plus all fees) and extra paid over the principal for each.
4. Compute an effective annual cost including the fees if the user wants it; show the working.
5. Flag rate type (fixed or floating) and hidden items such as insurance added to the loan; point to in-credit-life-insurance-bundled if present.
6. Use https://www.bankbazaar.com only to read public rate pages if asked; say rates change and the user must confirm with the lender.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with which offer costs less in total rupees and by how much, then the monthly EMI of each.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.bankbazaar.com
