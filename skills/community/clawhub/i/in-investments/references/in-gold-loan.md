---
name: in-gold-loan
description: Compare gold loan interest rates, loan-to-value and auction risk across banks and lenders (gold loan, sone par loan, LTV, Muthoot).
homepage: https://www.rbi.org.in/
metadata:
  {
    "openclaw": { "emoji": "🏅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "shopkeepers", "women"],
        "evidence": "https://www.rbi.org.in/",
        "checked": "2026-12-19",
      },
  }
---

# Gold loan comparison

## When to use

- "sone par loan kahan sasta"
- "Compare gold loan rates for 1 lakh in SBI and Muthoot"
- "What happens if I miss my gold loan payment?"

## What you need

Loan amount, gold weight and purity, loan period, and the lenders to compare.
If the user already has a loan, ask for the loan agreement or the latest SMS.

## Steps

1. Open each lender's official gold loan page in the OpenClaw browser; there is no official API. The pages are public. Use RBI at https://www.rbi.org.in/ for the rules and do not use third-party aggregators as the source.
2. Read for each lender: interest rate range, processing fee, loan-to-value shown, minimum and maximum tenor, and how interest is charged (monthly or at the end).
3. If a page asks for an OTP, a mobile number or a captcha, ask the user to type it themselves; prefer to stay on the public page. If a page is down or changed, give its link.
4. Show the monthly or total interest on the user's amount for each lender as a rough estimate.
5. Explain auction risk: if the loan is not paid or renewed by the due date, the lender can auction the gold after notice. Tell the user to read the notice and auction terms in the agreement, and the RBI page for the rules on the lender's duties.
6. Do not share gold weights or locker details with any site.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's mobile number, address or loan account number. Show only the last four digits of any loan account.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the cheapest lender found by total interest for the user's amount and period. Then each lender in one line, then a warning about the auction clause and the next action.

## Sources

https://www.rbi.org.in/
