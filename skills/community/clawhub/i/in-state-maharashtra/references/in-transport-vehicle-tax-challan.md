---
name: in-transport-vehicle-tax-challan
description: Check pending e-challans and road tax status for a Maharashtra vehicle number on the Parivahan e-challan site (MH12 challan, road tax, e-challan check).
homepage: https://parivahan.gov.in/parivahan
metadata:
  {
    "openclaw": {
      "emoji": "🔎",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-maharashtra",
      "access": "browser_login",
      "languages": [
        "mr",
        "hi",
        "en"
      ],
      "users": [
        "vehicle-owners"
      ],
      "evidence": "https://echallan.parivahan.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Check pending e-challan and road tax by vehicle number

## When to use

- "MH12 challan check"
- "Meri gaadi par koi pending challan hai kya?"
- "Road tax bharla ka?"

## What you need

The vehicle registration number, such as MH12 followed by the rest. The portal may ask for the last digits of the chassis or engine number, so ask the user for them.

## Steps

1. Open https://echallan.parivahan.gov.in in the OpenClaw browser and choose the check-challan-status option.
2. Enter the vehicle number and the extra fields the page asks for; ask the user to type the captcha.
3. List each pending challan: number, date, place, offence and amount.
4. For road tax status, use the vehicle services on https://parivahan.gov.in/parivahan and report only what the page shows.
5. Paying a challan needs a separate step: show the details and follow the Approval section.
6. If the site is down, times out, blocks the browser or looks different from these steps, stop, say so, link the official page and ask the user to check it or retry later; do not guess a field or a button.
   If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep OTPs, passwords or uploaded documents after the task; keep only the application or reference number if the user agrees.

## Reply

Reply in the user's language, short, with the key fact first (status, amount, due date or answer), then the next action.
If the official page could not be read or does not say something, state that and link it; do not fill the gap.

## Sources

https://echallan.parivahan.gov.in
https://parivahan.gov.in/parivahan
https://transport.maharashtra.gov.in
