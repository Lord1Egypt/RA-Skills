---
name: in-abha-create
description: Create an ABHA number (14-digit health ID) with Aadhaar or mobile OTP and learn what it is for (ABHA kaise banaye, health ID, ABDM)
homepage: https://abha.abdm.gov.in/abha/v3/register
metadata:
  {
    "openclaw": {
      "emoji": "🆕",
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

# Create an ABHA number

## When to use

- "ABHA kaise banate hain?"
- "Mera health ID banao"
- "Create ABHA with my mobile number"

## What you need

Aadhaar number or a mobile number, and the phone that gets the OTP.
The user enters the details; you guide.

## Steps

1. Explain in two lines: ABHA is a 14-digit health ID that links the user's health records with consent.
2. Open https://abha.abdm.gov.in/abha/v3/register in the OpenClaw browser.
3. Ask which route the user wants: Aadhaar OTP or mobile OTP.
4. The user types the Aadhaar or mobile number, accepts the consent text after reading it, and types the OTP.
5. Help the user pick an ABHA address (handle) if asked.
6. When created, offer to download the card with `in-abha-card-download`.
7. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar numbers or OTPs in memory or files.
Show only the last four digits of the ABHA number back.

## Reply

Answer in the user's language, short.
Say whether the ABHA was created, show the last four digits, and offer the card download.

## Sources

https://abha.abdm.gov.in/abha/v3/register
https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
