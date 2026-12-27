---
name: in-aadhaar-auth-history
description: Show where your Aadhaar was used in the last 6 months to spot misuse (Aadhaar authentication history, UIDAI, kahan use hua, fraud)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🔍",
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
        "everyone"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/uidai-records-231-crore-aadhaar-authentication-transactions-in-november-8-47-growth-over-nov-2024/",
      "checked": "2026-12-19"
    }
  }
---

# Check where Aadhaar was used

## When to use

- "Mere aadhaar ka kahan use hua, dikhao"
- "Check my Aadhaar authentication history for misuse"
- "मेरे आधार का इस्तेमाल किसने किया?"

## What you need

The user's own login on myAadhaar (Aadhaar number or VID, captcha, OTP on the registered mobile). Ask for the period they want, up to 6 months.

## Steps

1. Open https://myaadhaar.uidai.gov.in in the OpenClaw browser. If the user is not logged in, ask them to log in themselves: they enter their Aadhaar number or VID, type the captcha, and type the OTP sent to their registered mobile. Never ask for the number or OTP in chat unless the user offers it for this one use. Open Authentication History.
2. Choose the date range and the authentication types, then load the list.
3. Read each row: date and time, the agency or service that asked, the type (OTP, biometric, demographic) and whether it succeeded.
4. Mark rows the user may not recognise: unknown agency, odd hour, many failures. Do not accuse; ask the user if they did it.
5. If something looks wrong, suggest `in-aadhaar-lock-biometrics`, and reporting at https://cybercrime.gov.in or the UIDAI helpline 1947 listed on https://uidai.gov.in.
6. If the page is down, shows maintenance, or looks different from these steps, do not guess. Tell the user, give the official link and ask them to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

This skill only reads; if the page shows any submit button, do not press it.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, OTPs, or downloaded documents in memory or files. Show only the last four digits back.

## Reply

Reply in the user's language. First line: how many records and whether any looks unfamiliar. Then list only the unfamiliar ones, then the next action.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
https://cybercrime.gov.in
