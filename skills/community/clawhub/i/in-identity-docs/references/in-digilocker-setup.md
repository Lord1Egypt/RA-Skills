---
name: in-digilocker-setup
description: Walk through creating a DigiLocker account with an Aadhaar-linked mobile and a 6-digit PIN, and fix OTP trouble (DigiLocker kaise banaye, OTP nahi aaya).
homepage: https://digilocker.gov.in
metadata:
  {
    "openclaw": { "emoji": "🆕", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en", "bn", "ta"],
        "users": ["elders", "first-time users", "rural"],
        "evidence": "https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha",
        "checked": "2026-12-19",
      },
  }
---

# Create a DigiLocker account

## When to use

- "DigiLocker kaise banaye?"
- "डिजिलॉकर का OTP नहीं आ रहा"
- "Help me sign up for DigiLocker"

## What you need

The user's mobile number (ideally the one linked to Aadhaar) and the user nearby to read the OTP. You never see the OTP or PIN.

## Steps

1. Open https://digilocker.gov.in in the OpenClaw browser and choose sign up (or guide the user on their phone step by step).
2. The user enters their name, date of birth, mobile number and sets a 6-digit security PIN. Tell them to choose a PIN they will remember and not share it.
3. The user types the OTP sent by SMS. If it does not arrive, ask them to check network and the number, wait for the resend option on the page, and retry. If the mobile is not linked to Aadhaar, tell them to check the linking options on the Aadhaar site (UIDAI) or ask at an Aadhaar centre.
4. After sign-up, show how to find Issued Documents and Search Documents. Offer `in-digilocker-link-docs`.
5. On a captcha, outage or changed page, tell the user and give the link; ask them to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never ask for or keep the OTP or the PIN. Do not store the full Aadhaar number.

## Reply

Answer in the user's language, short, with the key fact first.
Use simple words in the user's language. First line: what step they are on. Then one next action at a time.

## Sources

https://digilocker.gov.in
