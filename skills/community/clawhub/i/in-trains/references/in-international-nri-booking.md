---
name: in-international-nri-booking
description: Explain foreign tourist and NRI train booking on IRCTC, the quota and payment options (NRI booking, foreign tourist quota, international card)
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🌍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["nris", "tourists"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2133796",
        "checked": "2026-12-19",
      },
  }
---

# NRI and foreign tourist train booking

## When to use

- "NRI hu, train book kaise"
- "How can a foreign tourist book a train in India?"
- "Foreign card se IRCTC pe payment hoga?"

## What you need

Whether the user is an NRI or a foreign tourist, passport or ID details, the journey and whether they have an Indian mobile number.

## Steps

1. Ask if the user is an NRI or a foreign tourist, and whether they have an IRCTC account.
2. Open https://www.irctc.co.in in the OpenClaw browser. Find the registration page and any option for foreign nationals. Read what is asked: mobile number, email, ID.
3. Explain the foreign tourist quota and payment options from the IRCTC page only. Do not state eligibility, validity or card types from memory; read the page and quote it.
4. Guide the user through registration step by step. The user types any OTP; if a foreign number cannot get an OTP, tell the user to read the IRCTC help on the page for the other route.
5. For the actual booking use `in-book-ticket`. Warn that fares and quota rules are on the IRCTC page.
6. If the site is down or the layout is different, stop and say so.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep passenger names, ages, phone numbers or ID numbers after the task is done.
Keep only the PNR, train and date, and only if the user agrees.
Never keep passport numbers, visa details or international card numbers.

## Reply

First line: the route to book (quota or normal) and whether it fits their case. Then the steps and what to prepare.

## Sources

https://www.irctc.co.in
https://pib.gov.in/PressReleasePage.aspx?PRID=2133796
