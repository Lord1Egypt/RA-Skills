---
name: in-aadhaar-retrieve-lost-number
description: Retrieve a forgotten Aadhaar number (UID) or enrolment ID (EID) with an OTP on your registered mobile or email (lost Aadhaar, Aadhaar bhool gaya)
homepage: https://uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🆔",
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
        "hi",
        "en"
      ],
      "users": [
        "all adults"
      ],
      "evidence": "https://myaadhaar.uidai.gov.in/retrieve-eid-uid",
      "checked": "2026-12-19"
    }
  }
---

# Retrieve a lost Aadhaar number or enrolment ID

## When to use

- "Mera aadhaar number bhool gaya"
- "Find my lost Aadhaar number"
- "आधार नंबर खो गया है, कैसे निकालें?"

## What you need

The user's full name as on Aadhaar, and the registered mobile or email that will get the OTP. The user must have access to it.

## Steps

1. Open https://myaadhaar.uidai.gov.in/retrieve-eid-uid in the OpenClaw browser. It is a JavaScript page; wait for it to load.
2. Choose whether to retrieve the Aadhaar number (UID) or the enrolment ID (EID).
3. Ask the user to type their name, mobile or email and the captcha on the page themselves.
4. Ask the user to type the OTP sent to the registered mobile or email. If no OTP arrives, the mobile or email may not be registered; point to `in-aadhaar-mobile-link`.
5. Tell the user the number is sent to the mobile or email shown on the page; do not read it into memory.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Only the user sees and types the OTP and the result.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in/retrieve-eid-uid
https://uidai.gov.in
