---
name: in-doorstep-banking-lc
description: Help a bedridden pensioner book India Post Payments Bank doorstep life certificate (jeevan pramaan, postman, IPPB, life certificate at home)
homepage: https://ippbonline.com/
metadata:
  {
    "openclaw": {
      "emoji": "📮",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "family-elders",
      "access": "browser_login",
      "languages": [
        "hi",
        "en",
        "bn",
        "te"
      ],
      "users": [
        "elders",
        "pensioners"
      ],
      "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2275162",
      "checked": "2026-12-19"
    }
  }
---

# Doorstep life certificate (post office)

## When to use

- "Papa chal nahi sakte, ghar pe life certificate kaise"
- "postman se jeevan pramaan"
- "Papa chal nahi sakte, ghar pe life certificate kaise?"

## What you need

The pensioner's pension type, name, and mobile number, and the address for the visit. The user does the booking login.

## Steps

1. Explain that IPPB offers a doorstep service where a postman helps submit the digital life certificate (Jeevan Pramaan). Check on https://ippbonline.com/ whether it is available for the user's pension and pin code.
2. The site could not be checked when this skill was written. Open it in the OpenClaw browser; if it does not load, say so and tell the user to ask at the nearest post office.
3. Find the doorstep service option and fill the pensioner's name, mobile number and address as the user gives them. Show the form first.
4. Tell the user to keep the Aadhaar and the pension details ready for the visit, as the postman captures the fingerprint on a device.
5. After booking, note the request details and tell the user what to expect.
6. If the site is down, shows an error or no longer matches these steps, stop, tell the user, and point them to the linked official page to try later or ask at a help desk.
7. If a captcha or OTP appears, ask the user to type it themselves; do not guess or bypass it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or pension numbers; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://ippbonline.com/
https://pib.gov.in/PressReleasePage.aspx?PRID=2275162
