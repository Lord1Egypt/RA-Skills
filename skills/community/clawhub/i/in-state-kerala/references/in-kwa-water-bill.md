---
name: in-kwa-water-bill
description: Check a Kerala Water Authority bill, pay it and report no water or a pipe leak (KWA water bill, consumer number, leakage complaint).
homepage: https://epay.kwa.kerala.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🚰",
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
        "households",
        "shopkeepers"
      ],
      "evidence": "https://kwa.kerala.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Kerala Water Authority bill and complaint

## When to use

- "Vellam bill ethra?"
- "Pipe leakage complaint KWA"
- "വാട്ടർ ബിൽ എത്രയാണെന്ന് നോക്കാമോ"
- "Paani ka bill aur leakage complaint KWA me kaise karein"

## What you need

The KWA consumer number, and for a complaint the location and the problem (no water, leak).
The user logs in themselves; there is no API.

## Steps

1. For the bill, open https://epay.kwa.kerala.gov.in in the OpenClaw browser and enter the consumer number the user gave. Ask them to type any captcha or OTP.
2. Read out the amount due, due date and the billing period shown.
3. For payment, give the page to the user and stop at the payment screen. The user pays; you never enter a PIN.
4. For a complaint, open https://kwa.kerala.gov.in, find the complaint option, and fill the type, location and description from what the user said. Show it and wait for approval before submitting.
5. Read out the complaint number. For an emergency such as a burst main, say to also tell the local KWA office; do not make up a number, link https://kwa.kerala.gov.in.
6. If the site is down or has changed, say so and suggest trying later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the consumer number or address; show only the last four digits back. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short.
First line: amount and due date, or the complaint number. Then the next action.

## Sources

https://kwa.kerala.gov.in
https://epay.kwa.kerala.gov.in
