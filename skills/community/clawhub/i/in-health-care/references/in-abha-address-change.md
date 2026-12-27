---
name: in-abha-address-change
description: Change your ABHA address (handle), mobile or email on the ABHA profile with OTP (ABHA address, health ID, ABDM, ABHA profile)
homepage: https://abha.abdm.gov.in/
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
      "area": "health-care",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "students",
        "urban"
      ],
      "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
      "checked": "2026-12-19"
    }
  }
---

# Update ABHA profile

## When to use

- "Mera ABHA address change karna hai"
- "Change the mobile number on my ABHA"
- "ABHA profile me email update karo"

## What you need

The user's ABHA number or ABHA address, and the phone linked to it for OTP.
Ask which item to change: ABHA address, mobile or email.

## Steps

1. Open https://abha.abdm.gov.in/ in the OpenClaw browser and ask the user to log in with ABHA number, address or mobile.
2. The user types the OTP themselves.
3. Open the profile section and find the field the user chose: ABHA address, mobile or email.
4. For a new ABHA address, enter the handle the user picked; if it is taken, offer similar options and ask again.
5. For mobile or email, enter the new value; the portal sends an OTP to it and the user types that OTP.
6. Read the new value back from the profile page to confirm it saved.
7. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar numbers, OTPs, ABHA login details or health records in memory or files.
If the ABHA number is needed in chat, show only the last four digits back.

## Reply

Answer in the user's language, short.
Confirm what changed (field and new value) first, then say the old mobile may no longer receive OTPs.

## Sources

https://abha.abdm.gov.in/
https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
