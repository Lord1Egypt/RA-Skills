---
name: in-doc-nmc-verify
description: Check whether a doctor is on the National Medical Register by name or registration number (doctor asli hai, NMC, Indian Medical Register)
homepage: https://nhpr.abdm.gov.in/nhpr/v4
metadata:
  {
    "openclaw": {
      "emoji": "✅",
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
      "evidence": "https://www.nmc.org.in/information-desk/indian-medical-register/",
      "checked": "2026-12-19"
    }
  }
---

# Verify doctor registration

## When to use

- "Kya ye doctor asli hai?"
- "Verify Dr registration"
- "NMC register me Dr Sharma ka naam check karo"

## What you need

The doctor's full name, state of registration and registration number if known.

## Steps

1. Open https://www.nmc.org.in/information-desk/indian-medical-register/ in the OpenClaw browser.
2. Search by name, state or registration number as the page allows.
3. If a captcha appears, ask the user to type it.
4. Read the match: name, registration number, council, year, as shown.
5. Optionally check https://nhpr.abdm.gov.in/nhpr/v4 for the ABDM provider registry.
6. If nothing is found, say the name may be spelt differently or in another register, and ask for the registration number; do not accuse the doctor.
7. If the portal is down, the page differs from these steps, or a captcha appears, stop, tell the user, and point them to the official page below; the user types any captcha themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the doctor's or the user's personal details after the answer.

## Reply

Answer in the user's language, short.
Say found or not found first, with the registration shown, then what to check next.

## Sources

https://www.nmc.org.in/information-desk/indian-medical-register/
https://nhpr.abdm.gov.in/nhpr/v4
