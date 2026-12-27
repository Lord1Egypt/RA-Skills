---
name: in-uwin-certificate
description: Download a child's QR vaccination certificate from U-WIN with the user's own OTP login (U-WIN, vaccination certificate, teeka certificate).
homepage: https://uwin.mohfw.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📲",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "family-elders",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "parents"
      ],
      "evidence": "https://theprint.in/india/14-8-crore-pregnant-women-children-registered-on-u-win-portal-till-feb-3-nadda/2850986",
      "checked": "2026-12-19"
    }
  }
---

# Download U-WIN vaccination certificate

## When to use

- "bachche ka vaccination certificate chahiye"
- "Download my baby's immunisation certificate"
- "Vaccine ka QR certificate kaise nikale"

## What you need

The mobile number registered on U-WIN. The user types the OTP themselves.

## Steps

1. Open https://uwin.mohfw.gov.in/ in the OpenClaw browser and choose the sign in or citizen option.
2. Ask the user for the registered mobile number and to type the OTP when it arrives. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
3. Select the child and open the vaccination or certificate section, then download the certificate.
4. Read the certificate and list the vaccines and dates it shows. Do not alter anything.
5. If the child is not listed, tell the user to register (use the U-WIN register skill) or to ask at the vaccination centre.
6. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep the child's details or the downloaded file after the answer.

## Reply

Answer in the user's language. First line: whether the certificate is ready. Then the vaccines listed with dates.

## Sources

https://uwin.mohfw.gov.in/
https://theprint.in/india/14-8-crore-pregnant-women-children-registered-on-u-win-portal-till-feb-3-nadda/2850986
