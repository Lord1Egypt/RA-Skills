---
name: in-emi-moratorium-calculator
description: Work out education loan EMI, moratorium interest and total cost from your own numbers or sanction letter (EMI calculator, moratorium, simple interest).
homepage: https://pmvidyalaxmi.co.in/
metadata:
  {
    "openclaw": { "emoji": "🧮" },
    "india":
      {
        "area": "higher-education",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["parents", "students"],
        "evidence": "https://news.careers360.com/pm-vidyalaxmi-portal-over-1-12-lakh-collateral-free-education-loans-sanctioned-worth-rs-15634-crore/amp",
        "checked": "2026-12-19",
      },
  }
---

# Education loan EMI and moratorium calculator

## When to use

- "10 lakh loan ka EMI kitna hoga?"
- "What is my EMI after a 2 year moratorium?"
- "Sanction letter se total interest nikaalo"

## What you need

The loan amount, annual interest rate, course length plus moratorium, and the repayment years. A photo of the sanction letter works. Ask for what is missing.

## Steps

1. Read the figures from the sanction letter if sent: amount, rate, fixed or floating, moratorium, processing fee.
2. During moratorium, say whether the letter charges simple interest and who pays it. If it is not stated, say so and ask the user to check with the bank.
3. Calculate EMI = P x r x (1+r)^n / ((1+r)^n - 1), r monthly rate, n months. Do the sum in your head or with a calculator, not by running shell commands built from user text.
4. If interest accrues during moratorium, add it to the principal before the EMI sum.
5. Show: EMI, interest during moratorium, total interest, total payable. Round to the rupee and show the inputs used.
6. Say the result is an estimate. The bank's schedule rules.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the loan account number.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Name the official page the answer came from.

## Sources

https://pmvidyalaxmi.co.in/
