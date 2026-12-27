---
name: in-ins-check-valid
description: Check whether a vehicle's insurance is valid and when it ends, using Vahan or mParivahan (insurance validity, gaadi insurance, bike insurance check).
homepage: https://iib.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔍", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["owners"],
        "evidence": "https://www.livelaw.in/top-stories/supreme-court-motor-accident-claim-compensation-cases-50-percent-vehicles-in-india-not-insured-remedial-measures-to-be-suggested-308356",
        "checked": "2026-12-19",
      },
  }
---

# Is my vehicle insured

## When to use

- "meri gaadi ka insurance kab tak hai"
- "bike insurance check"
- ""Is my bike insurance still valid?""

## What you need

The vehicle registration number, and optionally the policy PDF. If the user has the mParivahan app, they can log in there.

## Steps

1. If the user sent the policy PDF, read the policy period and the insurer name and answer from that; this is the surest source.
2. Otherwise ask the user to open the Vahan or mParivahan vehicle search in the OpenClaw browser or app and enter the number. The Vahan site is https://vahan.parivahan.gov.in.
3. Read the insurance upto date and insurer from the result. If it shows no insurance or an old date, say the record may lag the insurer, and ask the user to check the insurer's policy copy.
4. IIB (https://iib.gov.in) holds insurer data but was not confirmed as a lookup tool; tell the user to check the page.
5. If the policy is expired, switch to `in-ins-lapse`.
6. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
7. If the page is down or has changed, say so, do not guess, and give the official link for the user to open.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the vehicle number after answering. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: valid till date, or expired. Then the next action.

## Sources

https://vahan.parivahan.gov.in
https://iib.gov.in
https://www.livelaw.in/top-stories/supreme-court-motor-accident-claim-compensation-cases-50-percent-vehicles-in-india-not-insured-remedial-measures-to-be-suggested-308356
