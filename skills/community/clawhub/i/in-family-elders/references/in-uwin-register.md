---
name: in-uwin-register
description: Register a child or pregnant mother on U-WIN with the mother's mobile OTP and ID details (U-WIN register, baby registration, teeka).
homepage: https://uwin.mohfw.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📝",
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
        "en"
      ],
      "users": [
        "parents",
        "pregnant"
      ],
      "evidence": "https://theprint.in/india/14-8-crore-pregnant-women-children-registered-on-u-win-portal-till-feb-3-nadda/2850986",
      "checked": "2026-12-19"
    }
  }
---

# Register child on U-WIN

## When to use

- "U-WIN pe baby register karna hai"
- "How do I register my pregnancy on U-WIN?"
- "Bachche ka U-WIN mein naam daalna hai"

## What you need

The mother's mobile number for OTP, the child's or mother's name and date of birth, and the ID the portal asks for. The user types the OTP.

## Steps

1. Open https://uwin.mohfw.gov.in/ in the OpenClaw browser and find the registration option.
2. Ask the user to enter the mother's mobile and the OTP themselves. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
3. Fill each field the user confirms: names, date of birth, gender, address and ID. Read the fields from the page; do not guess any.
4. Show a summary of everything entered and stop for the Approval step below.
5. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep the child's or mother's details after the answer.

## Reply

Answer in the user's language. First line: registered or not yet. Then the next action, such as taking the card to the vaccination centre.

## Sources

https://uwin.mohfw.gov.in/
https://theprint.in/india/14-8-crore-pregnant-women-children-registered-on-u-win-portal-till-feb-3-nadda/2850986
