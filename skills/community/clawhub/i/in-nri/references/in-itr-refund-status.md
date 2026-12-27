---
name: in-itr-refund-status
description: Check the status of an income-tax refund on the e-filing portal (ITR refund status, refund kab milega, 143(1), refund reissue)
homepage: https://www.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["elders", "nris", "salaried"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Income-tax refund status

## When to use

- "Where is my ITR refund?"
- "Refund kab milega?"
- "Mera ITR refund abhi tak nahi aaya, status batao"

## What you need

The user's PAN and assessment year. The user must log in to the e-filing portal themselves. If the user only has an intimation order or refund email, read that first.

## Steps

1. Open https://www.incometax.gov.in/iec/foportal/ in the OpenClaw browser and ask the user to log in with PAN and password. Do not type the password yourself.
2. If a captcha or OTP appears, stop and ask the user to enter it. Never guess it.
3. Open the e-Filing dashboard, then the filed returns or refund status section for the assessment year. Read: acknowledgement number, filing date, processing status, refund status and any refund amount shown.
4. If the portal shows the return as processed with a refund, note the date and mode shown. If it shows a refund failure or a pending action, tell the user what the page says and that the page's own steps (for example bank account validation) are the next action.
5. If the portal is down or the page layout has changed, do not guess menu names. Tell the user to check the linked official page and try later.
6. Do not give tax advice. Explain only what the status text means.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the user's PAN, bank account number or login details; show only the last four digits of any account number.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://www.incometax.gov.in
https://www.incometax.gov.in/iec/foportal/
