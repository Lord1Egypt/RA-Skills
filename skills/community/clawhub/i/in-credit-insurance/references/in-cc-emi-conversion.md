---
name: in-cc-emi-conversion
description: Work out the true cost of converting a credit card purchase or bill to EMI, with processing fee, interest and GST (card EMI, no cost EMI, EMI conversion)
homepage: https://www.rbi.org.in
metadata:
  {
    "openclaw": {
      "emoji": "🧮"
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
        "students"
      ],
      "evidence": "https://www.rbi.org.in",
      "checked": "2026-12-19"
    }
  }
---

# Is a card EMI conversion worth it

## When to use

- "laptop ko EMI me convert karu to kitna extra dega?"
- "Laptop ko EMI me convert karu to kitna extra dega?"
- "What is the real cost of this card EMI offer?"
- The user forwards a document or message related to this task.

## What you need

The offer SMS or statement text: amount, tenure, interest rate, processing fee.
Ask for any missing figure. This skill only does arithmetic.

## Steps

1. Read the offer and list: principal, rate per year, tenure in months, processing fee and whether GST is stated.
2. Compute EMI = P*r*(1+r)^n/((1+r)^n-1) with r as monthly rate. Show total paid, total interest and fees.
3. Add GST on interest and fee only if the offer text states GST; otherwise say it may be extra and to check the offer terms.
4. For a no-cost EMI, check if a discount is lost or a fee is added; ask for the price with and without EMI.
5. Compare against paying the full bill on the due date. State the extra rupee cost clearly.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with the extra rupees paid over the purchase price, then the monthly EMI and the comparison.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.rbi.org.in
