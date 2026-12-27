---
name: in-puc-find-center
description: Show a vehicle's PUC validity and how to find a nearby test centre on the official PUC and state transport pages (PUC kahan banta hai, PUC expire).
homepage: https://transport.delhi.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌫️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["delivery-riders", "owners"],
        "evidence": "https://puc.parivahan.gov.in/puc/",
        "checked": "2026-12-19",
      },
  }
---

# Find PUC centre and validity

## When to use

- "PUC kaha banta hai"
- "PUC expire hua?"
- ""PUC expire hua kya?""

## What you need

The vehicle number and the last five digits of the chassis or engine number if the portal asks. The state, to find a centre.

## Steps

1. Open https://puc.parivahan.gov.in/puc/ in the user's browser and use the search for PUC status; enter the vehicle number and the digits the page asks for.
2. Read the PUC valid-up-to date and the test result. If no record, say the record may be missing and ask for the PUC slip.
3. For a centre, use the page's state or centre search where it exists; for Delhi, point to https://transport.delhi.gov.in. Do not name a centre that the page does not show.
4. Remind the user that a vehicle with an expired PUC can be fined; tell them to check the amount with the transport department.
5. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
6. If the page is down or has changed, say so, do not guess, and give the official link for the user to open.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the vehicle number. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: PUC valid till date or expired. Then centres or next action.

## Sources

https://puc.parivahan.gov.in/puc/
https://transport.delhi.gov.in
