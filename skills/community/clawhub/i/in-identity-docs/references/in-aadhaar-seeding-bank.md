---
name: in-aadhaar-seeding-bank
description: Check if your bank account is seeded with Aadhaar for DBT and which bank gets subsidy (Aadhaar seeding, DBT, NPCI mapper, bank link status)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🏦",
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
        "beneficiaries",
        "farmers",
        "women"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/uidai-records-231-crore-aadhaar-authentication-transactions-in-november-8-47-growth-over-nov-2024/",
      "checked": "2026-12-19"
    }
  }
---

# Check Aadhaar-bank (DBT) seeding

## When to use

- "Mere account me DBT seed hai?"
- "Which bank is linked to my Aadhaar for subsidy?"
- "आधार बैंक से लिंक है या नहीं?"

## What you need

The user's login on myAadhaar (Aadhaar number or VID, captcha, OTP on the registered mobile).

## Steps

1. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. Open Bank Seeding Status.
2. Read the result: whether seeding is on, the bank name, and the date of the last update as the page shows it.
3. Show the bank name and only the last four digits of any account number to the user.
4. If not seeded, explain that the user asks their bank branch to link the account; this skill cannot do it. Do not promise subsidy timing.
5. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

This skill only reads; do not press any button that changes seeding.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language, short. First line: the result or what is done, or what is blocked. Then the next action.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
