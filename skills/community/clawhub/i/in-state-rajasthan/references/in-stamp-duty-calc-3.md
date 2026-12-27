---
name: in-stamp-duty-calc-3
description: Estimate Rajasthan stamp duty, registration fee and DLC rate for property sale, gift or lease (registry kharcha, e-Panjiyan, DLC rate)
homepage: https://igrs.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["home buyers", "land buyers", "women"],
        "evidence": "https://igrs.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Stamp duty and registration fee estimate

## When to use

- "Jaipur me 50 lakh ka flat registry kharcha"
- "DLC rate kaise dekhte hai"
- "How much stamp duty for a gift deed in Rajasthan?"

## What you need

The district, type of deed (sale, gift, lease), property type, sale value, and the buyer's category if the calculator asks. Ask for missing items.

## Steps

1. Open https://igrs.rajasthan.gov.in in the OpenClaw browser and find the e-Panjiyan fee calculator and the DLC rate pages. Read the page and name the link you click.
2. Enter the district, deed type, property type and value exactly as the user gave them. Add the fields the calculator asks, one at a time with the user. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the result: stamp duty, registration fee and any other charge shown. Report only the numbers on the page, and say it is an estimate.
4. For the DLC rate, open the district rate list the page publishes. Use the user's area and property type. If the list is a PDF, read the matching row.
5. If a rule on the page differs from what the user says (for example a concession for women), report what the page says and tell the user to check the page.
6. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs.

## Reply

Reply in the user's language. First line: total estimated cost, then each line item. Mark it as an estimate and give the next action.

## Sources

https://igrs.rajasthan.gov.in
