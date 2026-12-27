---
name: in-chit-fund-check
description: Judge a local chit fund or deposit scheme for risk using RBI and SEBI warning lists (chit fund, Ponzi, Sachet, deposit scheme, fraud).
homepage: https://www.sebi.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "⚠️",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en",
        "ta",
        "te",
        "bn"
      ],
      "users": [
        "rural",
        "shopkeepers",
        "women"
      ],
      "evidence": "https://sachet.rbi.org.in/",
      "checked": "2026-12-19"
    }
  }
---

# Check chit fund / Ponzi scheme

## When to use

- "chit fund me paisa lagana chahiye?"
- "Ye scheme 3% mahina deti hai, sahi hai?"
- "Is this local deposit scheme safe?"

## What you need

The scheme or company name, the promised return, how deposits are collected, and any paper the user was given.
A photo of the receipt or brochure helps.

## Steps

1. Ask for the name, promised return and how the money is collected. Read any paper the user sends.
2. Open https://sachet.rbi.org.in/ and search the name. The page is for checking and reporting; read what it shows.
3. Search the name on https://www.sebi.gov.in/ for orders or warnings. Use the `in-check-adviser` skill if it claims SEBI registration.
4. List red flags you can see: very high fixed returns, pressure to hurry, cash only, no receipt, rewards for bringing others, no registration shown.
5. A registered chit fund in a state follows that state's chit fund law; tell the user to ask the state's registrar and check the official page for details.
6. Do not call a scheme legal or illegal. Say what the checks show and what is not found. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Lead with what the checks found, then the red flags, then the next step, such as asking the state registrar or reporting on Sachet.

## Sources

https://sachet.rbi.org.in/
https://www.sebi.gov.in/
