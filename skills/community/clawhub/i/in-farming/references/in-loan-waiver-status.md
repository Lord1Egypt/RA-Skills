---
name: in-loan-waiver-status
description: Check whether the state has an active crop loan waiver and whether your name is on the list (karj maafi, loan waiver list, Mahaonline).
homepage: https://mahaonline.gov.in
metadata:
  {
    "openclaw": { "emoji": "📋", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "mr", "te"],
        "users": ["farmers"],
        "evidence": "https://farmer.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# State crop loan waiver check

## When to use

- "karj maafi list mein naam hai kya"
- "Is there a loan waiver in my state right now?"
- "Check my name in the farm loan waiver list"

## What you need

The state, district and village, the farmer's name as on the loan, and the bank or society name.
A Mahaonline-type portal may need the user's own login or Aadhaar number; the user types it.

## Steps

1. Ask the state. Open its farm loan waiver portal in the OpenClaw browser. Maharashtra's services are on https://mahaonline.gov.in; for other states, search the state agriculture or cooperation department site and ask the user to confirm the link before using it.
2. First find out if a waiver scheme is active: read the portal's notices. If none is listed, say so and do not claim one exists.
3. If a beneficiary list or status page exists, search by the name, bank or Aadhaar number as the page asks. The user types the Aadhaar number, OTP and captcha.
4. Read the result: listed or not, amount, and any pending action such as a bank visit or Aadhaar authentication.
5. If the portal is down, changed or has no list, say so and point the user to the bank branch, the society or the district cooperation office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the Aadhaar number or loan account number; show only the last four digits.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say first if a waiver is active and whether the name is listed, then what to do next.
Answer in the user's language.

## Sources

https://mahaonline.gov.in
https://farmer.gov.in/
