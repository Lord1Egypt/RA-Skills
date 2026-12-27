---
name: in-digilocker-child-docs
description: Fetch a child's marksheet, birth and vaccination certificates from DigiLocker (DigiLocker, Aadhaar, issued documents, marksheet)
homepage: https://www.digilocker.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🗂️",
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
        "parents",
        "students"
      ],
      "evidence": "https://www.cbse.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Child's documents in DigiLocker

## When to use

- "DigiLocker se marksheet nikalo"
- "Bachche ki marksheet DigiLocker se nikalo."

## What you need

The child's mobile number or the parent's DigiLocker account, and which document is needed. The user logs in themselves.

## Steps

1. Open https://www.digilocker.gov.in/ in the OpenClaw browser and ask the user to sign in with mobile number, OTP and security PIN, typing them themselves.
2. Go to the issued documents or search for the issuer, such as the education board. Ask the user to enter the roll number or ID the issuer asks for.
3. Fetch the document and tell the user what it is, its issuer and its date. Offer to download it for them.
4. If the document is not listed, the issuer may not be on DigiLocker for that year; say so and name the issuer's own site if the user knows it.
5. If the site is down or changed, stop and point to the linked page.
6. If the site is down, shows an error or no longer matches these steps, stop, tell the user, and point them to the linked official page to try later or ask at a help desk.
7. If a captcha or OTP appears, ask the user to type it themselves; do not guess or bypass it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar numbers; show only the last four digits back. Do not keep OTPs, PINs or downloaded documents unless the user asks.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.digilocker.gov.in/
