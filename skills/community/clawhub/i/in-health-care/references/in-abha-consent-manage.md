---
name: in-abha-consent-manage
description: See which hospitals and apps accessed your health records and revoke consent in the ABHA app (ABHA consent, PHR, ABDM, privacy)
homepage: https://abha.abdm.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🔐",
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
        "privacy-aware",
        "urban"
      ],
      "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
      "checked": "2026-12-19"
    }
  }
---

# Review and revoke ABHA consents

## When to use

- "Kisne mere health records dekhe?"
- "Revoke hospital access to my records"
- "ABHA consent list dikhao"

## What you need

The user's ABHA login (ABHA number or mobile with OTP).
No open API exists; this uses the consent screen in the ABHA or PHR app.

## Steps

1. Ask the user to open the ABHA app or PHR app consent screen, or log in at https://abha.abdm.gov.in/ in the OpenClaw browser if it offers the same screen.
2. The user types the OTP.
3. Read the list of consents: who asked (hospital or app), what record types, dates and whether active.
4. Explain each entry in plain words and mark any the user does not recognise.
5. If the user wants one revoked, show the exact consent and revoke only that one after approval.
6. If the screen is not found in the portal, guide the user in the app screen by screen and read what they send.
7. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar numbers, OTPs, ABHA login details or health records in memory or files.
If the ABHA number is needed in chat, show only the last four digits back.

## Reply

Answer in the user's language, short.
Give the count of active consents first, then the ones to check.

## Sources

https://abha.abdm.gov.in/
https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
