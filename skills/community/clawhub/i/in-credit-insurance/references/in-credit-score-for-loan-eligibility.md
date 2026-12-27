---
name: in-credit-score-for-loan-eligibility
description: Estimate the loan you may get from income, existing EMIs and credit score, using FOIR (loan eligibility, CIBIL score, home loan, personal loan)
homepage: https://www.bankbazaar.com
metadata:
  {
    "openclaw": {
      "emoji": "📊"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://www.bankbazaar.com",
      "checked": "2026-12-19"
    }
  }
---

# What loan can I get at my score

## When to use

- "mujhe kitna loan mil sakta hai, salary 40k"
- "Mujhe kitna loan mil sakta hai, salary 40k"
- "How much loan am I eligible for at a 750 score?"
- The user forwards a document or message related to this task.

## What you need

Monthly net income, existing EMIs, credit score, loan type, desired tenure and an interest rate from the lender's rate page.
Ask for each missing figure.

## Steps

1. Ask for income, existing EMIs, score, loan type and tenure.
2. Take the interest rate from a lender's public rate page the user names, or the BankBazaar page at https://www.bankbazaar.com; say that rates change and depend on score.
3. Compute FOIR: existing EMIs divided by monthly income. Lenders commonly cap total obligations at a share of income; state the cap you assume as an assumption and ask the user to confirm with the lender.
4. Compute the maximum EMI the user can take, then the loan amount that EMI supports at the rate and tenure. Show the steps.
5. Say the lender's own eligibility check is final, and a score below the lender's cutoff can mean rejection or a higher rate.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, CVV, PINs or passwords in memory or files.
Show only the last four digits back to the user.
Keep only the figures needed for a reminder, and only if the user agrees.

## Reply

Reply in the user's language, short.
Lead with the approximate loan amount and EMI, then the assumptions made.
Do not give legal, tax or financial advice beyond explaining the document and the official process; point to the official helpline or a professional for decisions.

## Sources

https://www.bankbazaar.com
