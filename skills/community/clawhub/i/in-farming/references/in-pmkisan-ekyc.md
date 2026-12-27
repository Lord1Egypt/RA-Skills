---
name: in-pmkisan-ekyc
description: Explain PM-KISAN OTP and biometric eKYC step by step and how to find a CSC (PM Kisan ekyc kaise karein, Aadhaar OTP, e-KYC pending).
homepage: https://pmkisan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🆔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "te"],
        "users": ["elders", "farmers"],
        "evidence": "https://www.angelone.in/news/government-schemes/pm-kisan-23rd-instalment-not-received-check-status-fix-ekyc-and-raise-complaint-to-get-2-000-instalment",
        "checked": "2026-12-19",
      },
  }
---

# PM-KISAN eKYC help

## When to use

- "PM Kisan ekyc kaise karein"
- "My PM-KISAN instalment stopped, is eKYC pending?"
- "eKYC ke liye OTP nahi aa raha"

## What you need

The registration number or the Aadhaar-linked mobile number. The user types the Aadhaar number and the OTP themselves.
If the user is elderly or has no mobile linked, mention the CSC route.

## Steps

1. Open https://pmkisan.gov.in/ in the OpenClaw browser and find the eKYC option in the Farmers Corner.
2. For OTP eKYC: the user enters the Aadhaar number and captcha, then the OTP sent to the Aadhaar-linked mobile. You do not type the Aadhaar number or the OTP.
3. If the OTP does not arrive, the Aadhaar may not be linked to a mobile. Say that biometric eKYC is then done at a Common Service Centre (CSC); the portal has a way to find one, or the user can ask at the nearest CSC.
4. After eKYC, tell the user to check the beneficiary status (see `in-pmkisan-status`) to see that eKYC shows done.
5. If the portal is down or the page has changed, say so and link the page. Do not guess the steps.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep the full Aadhaar number or the OTP.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the exact next step first (OTP or CSC), then what to carry, then how to check the result.
Answer in the user's language.

## Sources

https://pmkisan.gov.in/
