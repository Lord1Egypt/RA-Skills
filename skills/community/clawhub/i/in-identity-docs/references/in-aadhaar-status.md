---
name: in-aadhaar-status
description: Track the status of a new Aadhaar enrolment or update request with the URN or EID (Aadhaar status, URN, update status, enrolment ID)
homepage: https://myaadhaar.uidai.gov.in/checkAadhaarStatus
metadata:
  {
    "openclaw": {
      "emoji": "📋",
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
        "migrants",
        "parents",
        "rural"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/aadhaar-is-the-worlds-largest-biometricidentity-system-with-approximately-134-crorelive-aadhaar-holders/",
      "checked": "2026-12-19"
    }
  }
---

# Check Aadhaar enrolment/update status

## When to use

- "Aadhaar update status batao, URN 1234..."
- "Check my Aadhaar enrolment status"
- "आधार अपडेट हुआ या नहीं?"

## What you need

The URN or enrolment ID (EID) from the slip or SMS, and the user's login if the page asks. If the user only sends a photo of the slip, read the URN from it.

## Steps

1. Open https://myaadhaar.uidai.gov.in/checkAadhaarStatus in the OpenClaw browser.
2. Enter the URN or EID the user gave, and ask the user to type the captcha. If the page asks for OTP, the user types it.
3. Read the status text and any date, as displayed.
4. Explain it in plain words. If the status is rejected, read the reason and say what the user should fix; if the page does not say, send them to https://uidai.gov.in.
5. Do not give a time for completion unless the page states it.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Only press the status check button; submit nothing else.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in/checkAadhaarStatus
https://uidai.gov.in
