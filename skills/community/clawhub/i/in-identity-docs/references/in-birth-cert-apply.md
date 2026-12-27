---
name: in-birth-cert-apply
description: Find the right state or municipal portal and documents to apply for a birth certificate (janm praman patra, CRS, birth registration)
homepage: https://crsorgi.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🍼",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "identity-docs",
      "access": "browser_login",
      "languages": [
        "bn",
        "en",
        "hi",
        "mr",
        "ta",
        "te"
      ],
      "users": [
        "parents"
      ],
      "evidence": "https://crsorgi.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Apply for a birth certificate

## When to use

- "Birth certificate kaise banega?"
- "Apply for my child's birth certificate in Maharashtra"
- "बच्चे का जन्म प्रमाण पत्र कैसे बनेगा?"

## What you need

The state and city or town of birth, the hospital's discharge or birth record, and parents' ID. Ask for the state if missing.

## Steps

1. Ask for the state and city where the child was born. Birth registration is done by the local registrar, so the route depends on the state.
2. Open https://crsorgi.gov.in in the OpenClaw browser, the Civil Registration System portal, and check if the user's state takes applications there. Page content may not load; if it fails, say to check the page yourself.
3. Read the hospital record or other document the user sends and list the fields: child name, date, place, parents' names.
4. Tell the user the documents and any fee for their state or municipality must be taken from the portal page; do not guess them.
5. Log in only as the user and let them type any OTP or captcha. Show the filled form before submission. Registration after the normal period is a different route; see `in-birth-cert-late`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Show every field you will submit, including child and parent names.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://crsorgi.gov.in/
