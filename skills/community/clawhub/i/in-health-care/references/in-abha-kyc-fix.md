---
name: in-abha-kyc-fix
description: Fix a name or date of birth mismatch between ABHA and Aadhaar that blocks linking (ABHA name galat, ABHA KYC, Aadhaar mismatch)
homepage: https://abha.abdm.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🛠️",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "health-care",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
      "checked": "2026-12-19"
    }
  }
---

# Fix ABHA profile mismatch

## When to use

- "ABHA me naam galat aa raha hai"
- "My ABHA DOB does not match Aadhaar"
- "ABHA link nahi ho raha, naam alag hai"

## What you need

A photo or text of the ABHA profile and of the Aadhaar details, with the mismatch the user sees.

## Steps

1. Compare the two sources field by field: name spelling, date of birth, gender.
2. Decide which side is wrong. Ask the user what the official record such as the birth certificate shows.
3. If the ABHA side is wrong, open https://abha.abdm.gov.in/ in the OpenClaw browser, log in (the user types the OTP) and open the profile edit section; change only what the page allows.
4. If the Aadhaar side is wrong, send the user to https://myaadhaar.uidai.gov.in for the update; do not try to update Aadhaar yourself.
5. After the fix, ask the user to try the linking again.
6. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar numbers, OTPs, ABHA login details or health records in memory or files.
If the ABHA number is needed in chat, show only the last four digits back.

## Reply

Answer in the user's language, short.
Name the mismatching field first, say which side to fix, then the next action.

## Sources

https://abha.abdm.gov.in/
https://myaadhaar.uidai.gov.in
https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
