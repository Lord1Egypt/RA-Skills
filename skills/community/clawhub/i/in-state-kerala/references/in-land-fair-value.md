---
name: in-land-fair-value
description: Look up land fair value in Kerala for stamp duty and registration estimates (fair value, guideline value, stamp duty, registration).
homepage: https://keralaregistration.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🏞️",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-kerala",
      "access": "browser_login",
      "languages": [
        "ml",
        "en"
      ],
      "users": [
        "buyers",
        "nris"
      ],
      "evidence": "https://keralaregistration.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Kerala land fair value lookup

## When to use

- "Fair value Kerala land"
- "stamp duty estimate"
- "ഭൂമിയുടെ ന്യായവില എത്രയാണ്"
- "Kerala me zameen ka fair value aur stamp duty kitna lagega"

## What you need

District, taluk, village and survey number, and the type of land.
The fair value lookup was unverified and the site had an expired TLS certificate when checked on 2026-12-19.

## Steps

1. Open https://keralaregistration.gov.in in the OpenClaw browser. If the browser warns about the certificate, stop and tell the user. Do not click through a security warning; ask the user to decide and try later.
2. If it loads, find the fair value option and enter district, taluk, village and survey number from what the user gave.
3. Read the value and the unit shown, such as per are or cent. Report the unit exactly.
4. For a stamp duty estimate, use only the rates and fees on the official page. If the page does not show them, say to check the page or ask the sub-registrar office.
5. Make clear that fair value is only a reference and the user should confirm before any registration.
6. If the lookup cannot be found, say so.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short.
Give the value and its unit first, then what it covers and the caution to confirm with the sub-registrar office.

## Sources

https://keralaregistration.gov.in
