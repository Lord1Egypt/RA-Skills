---
name: in-birth-cert-download
description: Download a birth certificate from CRS or DigiLocker (birth certificate download, janm praman patra, CRS login, DigiLocker)
homepage: https://crsorgi.gov.in/web/index.php/auth/login
metadata:
  {
    "openclaw": {
      "emoji": "⬇️",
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
        "parents",
        "students"
      ],
      "evidence": "https://crsorgi.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Download birth certificate

## When to use

- "Birth certificate download karna hai"
- "Download my birth certificate PDF"
- "जन्म प्रमाण पत्र डाउनलोड कैसे करें?"

## What you need

The registration number, date of birth and place, and the user's login on the portal or on DigiLocker.

## Steps

1. Open https://crsorgi.gov.in/web/index.php/auth/login in the OpenClaw browser. The user logs in themselves, and types the OTP and captcha.
2. Search with the registration number, or the details the page asks for, and open the record.
3. Download the PDF and tell the user where it is saved.
4. If the record is not found, try DigiLocker if the user has it, or ask the user to check the registration details and the issuing body.
5. Read the PDF and check the name and dates with the user. For errors, see `in-birth-cert-correction`.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

Do not forward the downloaded PDF to anyone without a yes.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://crsorgi.gov.in/web/index.php/auth/login
https://crsorgi.gov.in/
