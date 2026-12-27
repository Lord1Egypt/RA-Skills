---
name: in-property-tax-bengaluru
description: Check and pay Bengaluru BBMP property tax by PID and explain self-assessment and rebate dates (BBMP property tax, aasthi tax, PID, GBA).
homepage: https://bbmptax.karnataka.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🏠",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-karnataka",
      "access": "browser_login",
      "languages": [
        "kn",
        "en"
      ],
      "users": [
        "owners"
      ],
      "evidence": "https://bbmptax.karnataka.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Bengaluru property tax check and payment

## When to use

- "BBMP property tax pay"
- "aasthi tax bakki"
- "BBMP property tax pay maadabeku, aasthi tax bakki ideya?"

## What you need

The Property Identification Number (PID), or the owner name, ward and address. The user pays themselves.

## Steps

1. Open https://bbmptax.karnataka.gov.in and use the property lookup by PID. If the page is down or changed, say so and ask the user to retry later.
2. Enter the PID the user gave. Show it back and wait for the user to confirm before searching.
3. If a captcha or OTP appears, stop and let the user type it.
4. Read the result: owner name, assessment year, tax due, arrears and any rebate or interest shown. Explain self-assessment and rebate in plain words as the page states them. Do not quote dates or percentages from memory.
5. If the user wants to pay, take them to the payment page, show the amount and wait for yes. Payment needs user approval; never enter a payment PIN or UPI PIN.
6. After payment, read the receipt number and tell the user to download it themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep PID tied to a name, or phone numbers, after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Kannada, Hindi or English as the user writes. First line: tax due or paid and the year, then the rebate date shown on the page and the next action.

## Sources

https://bbmptax.karnataka.gov.in/
