---
name: in-dividend-tracker
description: Find upcoming dividends, splits, bonus issues and record dates for your shares on the NSE corporate actions page (dividend date, record date, ex-date).
homepage: https://www.nseindia.com/companies-listing/corporate-filings-actions
metadata:
  {
    "openclaw": {
      "emoji": "💰",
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
        "investors"
      ],
      "evidence": "https://www.nseindia.com/",
      "checked": "2026-12-19"
    }
  }
---

# Dividends and corporate actions

## When to use

- "dividend kab milega"
- "Mere shares me kaunsa bonus ya split aa raha hai?"
- "When is the record date for my dividend?"

## What you need

The share names or symbols the user holds. A demat statement or CAS can supply them.

## Steps

1. Get the list of held shares, from the user or by reading a statement they send.
2. Open https://www.nseindia.com/companies-listing/corporate-filings-actions. This is a public page; no login is needed.
3. Search each symbol and read the corporate actions shown: purpose, ex-date, record date and amount or ratio.
4. Tell the user the plain meaning: to receive a dividend, the share must be held before the ex-date. Read the dates from the page and do not guess.
5. Offer to set a reminder a day before each ex-date, only after the user says yes.
6. If the NSE page blocks automated reading, shows a captcha, is down or has changed, ask the user to open it and send a screenshot, and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
List each share with the action, the ex-date and the record date, soonest first.

## Sources

https://www.nseindia.com/companies-listing/corporate-filings-actions
