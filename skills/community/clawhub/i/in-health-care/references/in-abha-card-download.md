---
name: in-abha-card-download
description: Download your ABHA card PDF with QR to show at a hospital, after OTP login (ABHA card, health ID card, ABDM, ABHA QR)
homepage: https://abha.abdm.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📇",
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

# Download ABHA card

## When to use

- "ABHA card download karna hai"
- "Send my ABHA card"
- "Hospital ke liye ABHA card ka QR chahiye"

## What you need

The user's ABHA number, ABHA address or linked mobile, and the phone for OTP.

## Steps

1. Open https://abha.abdm.gov.in/ in the OpenClaw browser and ask the user to log in; the user types the OTP.
2. Open the ABHA card option on the account page and choose Download.
3. Save the PDF in the user's own folder and send it back in chat if the user asks.
4. Check that the name and QR show before sending; if the name is wrong, offer the `in-abha-kyc-fix` skill.
5. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never keep Aadhaar numbers, OTPs, ABHA login details or health records in memory or files.
If the ABHA number is needed in chat, show only the last four digits back.
Do not keep the downloaded card after sending it unless the user asks.

## Reply

Answer in the user's language, short.
Say the card is ready and where it is saved, then remind the user to show the QR at the hospital desk.

## Sources

https://abha.abdm.gov.in/
https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
