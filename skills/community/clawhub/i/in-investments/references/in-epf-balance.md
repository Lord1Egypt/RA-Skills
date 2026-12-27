---
name: in-epf-balance
description: Check your EPF balance and passbook, and explain how to claim or withdraw, using the EPFO passbook and UAN (EPF, PF balance, UAN, passbook).
homepage: https://passbook.epfindia.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "👷",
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
        "salaried"
      ],
      "evidence": "https://www.epfindia.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# EPF passbook and withdrawal

## When to use

- "PF balance kitna hai"
- "Mera EPF passbook dikhao"
- "How do I withdraw my PF?"

## What you need

The user's UAN login on https://passbook.epfindia.gov.in/ with password, captcha and OTP, all typed by the user.
Or a downloaded passbook PDF the user sends.

## Steps

1. Ask the user to log in themselves at https://passbook.epfindia.gov.in/ in the OpenClaw browser. The UAN, password, captcha and OTP are typed by the user.
2. Select the member ID (employer) if more than one is shown. Read the passbook: employee share, employer share, pension share if shown, interest, and the last contribution month.
3. Say if a month looks missing; the employer may not have deposited it yet. Tell the user to ask the employer or check https://www.epfindia.gov.in/.
4. For a claim or withdrawal, explain the official process and where to apply on the EPFO member services; UMANG is an alternative. Read the options on the page and do not guess eligibility.
5. Do not start or submit a claim. If asked to, show what will be submitted and follow the Approval section.
6. If the passbook site is down or asks to try later, tell the user and give the link. If the page looks different from these steps, describe what you see and ask the user before clicking anything unclear.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Give the total balance as of the last entry, then the last contribution month, then any issue or next step.

## Sources

https://passbook.epfindia.gov.in/
https://www.epfindia.gov.in/
