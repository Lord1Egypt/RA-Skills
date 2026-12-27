---
name: in-pm-kisan-raitha-siri
description: Check PM-Kisan and Karnataka farmer scheme status and why DBT payment is stuck (PM Kisan, Raitha Siri, Krishi Bhagya, DBT, instalment).
homepage: https://pmkisan.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🚜",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-karnataka",
      "access": "browser_login",
      "languages": [
        "kn",
        "en"
      ],
      "users": [
        "farmers"
      ],
      "evidence": "https://raitamitra.karnataka.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# PM-Kisan and Karnataka farmer scheme status

## When to use

- "PM Kisan hana bandilla"
- "Raitha Siri arji"
- "PM Kisan hana bandilla, yaake?"
- "Kisan ki kist nahi aayi"

## What you need

Aadhaar-linked mobile or registration number for the PM-Kisan lookup, and the district and village. The user types any OTP or captcha themselves.

## Steps

1. Open https://pmkisan.gov.in and use the beneficiary status lookup form. For state schemes open https://raitamitra.karnataka.gov.in.
2. Ask the user for the registration number or mobile. Show what you will enter and wait for the user to confirm.
3. If a captcha or OTP appears, stop and let the user type it. Never ask for an Aadhaar OTP unless the user offers it for this one use.
4. Read the status: last instalment, date, and any flag such as e-KYC pending, Aadhaar not seeded or land record mismatch.
5. Explain each flag in plain words and the fix: e-KYC at a CSC or on the portal, Aadhaar seeding at the bank, land record correction at the taluk office.
6. If the page is down or changed, say so and ask the user to retry or contact the local agriculture office.
7. Do not file applications for crop loan waivers; explain and point to the Raita page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar or bank numbers; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Kannada, Hindi or English as the user writes. First line: last instalment and date, then the reason payment is stuck and the fix.

## Sources

https://pmkisan.gov.in
https://raitamitra.karnataka.gov.in/
