---
name: in-motor-insurance-valid
description: Check whether a vehicle's insurance is valid from its registration number on the VAHAN public lookup (gaadi ka insurance, insurance upto, RC, vahan)
homepage: https://vahan.parivahan.gov.in/nrservices
metadata:
  {
    "openclaw": { "emoji": "🛵", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["shopkeepers", "vehicle owners"],
        "evidence": "https://parivahan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Is my vehicle insured

## When to use

- "gaadi ka insurance valid hai?"
- "Is the insurance on MH12AB1234 still valid?"
- "Truck ka insurance kab tak hai?"

## What you need

The vehicle registration number. Ask for it if missing.
The user must be present to solve the captcha.

## Steps

1. Open https://vahan.parivahan.gov.in/nrservices in the OpenClaw browser (public lookup, no login).
2. Enter the registration number in the vehicle search field and ask the user to type the captcha. Do not guess the captcha.
3. Read the result: the "insurance upto" date, insurer name and policy number if shown. Use only what the page shows.
4. Compare the date with today and say valid or expired, and how many days remain.
5. If the page returns 503, is down or has changed, say so; the source notes say VAHAN returned 503 during checking. Try https://parivahan.gov.in and the mParivahan app, or ask for the policy PDF and read the dates from it.
6. If the date is missing or old, say the record may not be updated and ask the user to check the policy PDF or call the insurer.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Show only the last four characters of the policy number.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://vahan.parivahan.gov.in/nrservices
https://parivahan.gov.in
