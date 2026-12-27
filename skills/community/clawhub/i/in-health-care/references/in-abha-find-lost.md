---
name: in-abha-find-lost
description: Recover a forgotten ABHA number or address using mobile or Aadhaar OTP (ABHA number bhool gaya, health ID, ABDM)
homepage: https://abha.abdm.gov.in/abha/v3/login
metadata:
  {
    "openclaw": {
      "emoji": "🔎",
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
        "elders",
        "everyone",
        "rural"
      ],
      "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
      "checked": "2026-12-19"
    }
  }
---

# Recover a forgotten ABHA number

## When to use

- "Mera ABHA number bhool gaya"
- "ABHA ID recover karo"
- "Find my ABHA number from my mobile"

## What you need

The mobile linked to the ABHA, or the Aadhaar linked to it, and access to the OTP.

## Steps

1. Open https://abha.abdm.gov.in/abha/v3/login in the OpenClaw browser.
2. Choose the forgot ABHA option.
3. Choose mobile OTP or Aadhaar OTP; the user types the number and then the OTP.
4. Read the ABHA number or address shown.
5. If no account is found, tell the user to try the other route (mobile or Aadhaar), or create one with `in-abha-create`.
6. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar numbers or OTPs in memory or files.
Show back only the last four digits of the ABHA number, unless the user asks for the full number in chat.

## Reply

Answer in the user's language, short.
Give the last four digits and address first, then offer to download the card.

## Sources

https://abha.abdm.gov.in/abha/v3/login
https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
