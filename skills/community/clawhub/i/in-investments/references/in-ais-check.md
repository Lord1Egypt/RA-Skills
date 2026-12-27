---
name: in-ais-check
description: Read your AIS and TIS on the Income Tax portal for dividends, interest and share sales before filing (AIS, TIS, 26AS, income tax notice, ITR).
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": {
      "emoji": "🧾",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "salaried"
      ],
      "evidence": "https://www.incometax.gov.in/iec/foportal/",
      "checked": "2026-12-19"
    }
  }
---

# Check AIS for investment income

## When to use

- "AIS me kya dikh raha hai"
- "Mere AIS me dividend aur interest sahi hai ya nahi?"
- "Check my AIS before I file ITR"

## What you need

The user's own login on the Income Tax portal (PAN or user ID, password, and the OTP sent to the registered mobile).
Or a downloaded AIS or TIS file (JSON or PDF) the user sends; then no login is needed.
Ask which financial year to check.

## Steps

1. Ask the user to log in themselves at https://www.incometax.gov.in/iec/foportal/ in the OpenClaw browser. The user types the password, captcha and OTP.
2. Open the AIS section from the portal's services menu. The label can change, so read the menu rather than guess. Choose the financial year.
3. Read the TIS summary first, then the AIS detail for: dividend, interest from savings and deposits, securities and mutual fund sales, and any other investment income.
4. List each line with source (bank, company, AMC), amount and date. Flag anything that looks double-counted or that the user does not recognise.
5. Tell the user they can give feedback on a wrong line inside the AIS pages themselves. Do not submit feedback for them without an explicit yes.
6. If the user sent a JSON or PDF file instead, read the same fields from it.
7. On captcha or OTP, wait for the user. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop. If the page looks different from these steps, describe what you see and ask the user before clicking anything unclear.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Say whether the investment income lines look complete, then list the lines to check. Do not say whether tax is due; point to a chartered accountant or the portal's help for that.

## Sources

https://www.incometax.gov.in/iec/foportal/
