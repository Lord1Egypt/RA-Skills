---
name: in-aadhaar-verify-number
description: Check that an Aadhaar number is valid and exists on the UIDAI verify page; it does not confirm who owns it (verify Aadhaar, Aadhaar sahi hai)
homepage: https://myaadhaar.uidai.gov.in/verifyAadhaar
metadata:
  {
    "openclaw": {
      "emoji": "✅",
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
        "employers",
        "landlords"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/uidai-records-231-crore-aadhaar-authentication-transactions-in-november-8-47-growth-over-nov-2024/",
      "checked": "2026-12-19"
    }
  }
---

# Verify an Aadhaar number is valid

## When to use

- "Is this Aadhaar number valid?"
- "Yeh aadhaar number sahi hai ya nahi, check karo"
- "आधार नंबर वैलिड है या नहीं?"

## What you need

The Aadhaar number to check, given by the user for this one use, with the other person's consent.

## Steps

1. Tell the user this only tells if the number exists; it does not prove the person in front of them is its owner.
2. Open https://myaadhaar.uidai.gov.in/verifyAadhaar in the OpenClaw browser.
3. Enter the number the user gave, and ask the user to type the captcha.
4. Read the result the page shows and report it. If the result is unclear, say so.
5. If the user wants to confirm identity, suggest the owner shares a masked e-Aadhaar or offline eKYC (`in-aadhaar-download`, `in-aadhaar-ekyc-offline-xml`).
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Only the verify button is pressed, and only after the number is shown to the user with the last four digits.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in/verifyAadhaar
https://uidai.gov.in
