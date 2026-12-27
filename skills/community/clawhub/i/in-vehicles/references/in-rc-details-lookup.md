---
name: in-rc-details-lookup
description: Look up make, model, fuel, registration, insurance and PUC validity for a vehicle number (vehicle number search, RC status, mParivahan)
homepage: https://vahan.parivahan.gov.in/nrservices/
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["buyers", "everyone"],
        "evidence": "https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml",
        "checked": "2026-12-19",
      },
  }
---

# Look up vehicle details by number

## When to use

- "MH12AB1234 ki details batao"
- "vehicle number se owner kaun hai"

## What you need

The vehicle registration number (for example MH12AB1234). For full owner details, the owner's phone must be reachable for an SMS.
If something is missing, ask for it before starting.

## Steps

1. Read the number back to the user and confirm it. Note the state code (first two letters).
2. Open the Vahan service page https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml. The nrservices page https://vahan.parivahan.gov.in/nrservices/ gave HTTP 503 when checked, so try it and tell the user if it is still down.
3. Enter the number and the captcha the user types. Read these from the result: make, model, fuel, registration date, insurance validity, PUC validity.
4. Full owner details are sent by SMS to the registered owner. Do not try to get them any other way. mParivahan 'Search vehicle' works the same way, with a captcha.
5. If the page is down, ask the user to try mParivahan on their phone.
6. If the page asks for a captcha, stop and ask the user to type it. Never solve it yourself.
7. If an OTP is sent to the Aadhaar-linked or registered mobile, ask the user to type it in the browser or send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not store the vehicle number or owner details after the answer unless the user asks you to track it.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://vahan.parivahan.gov.in/vahanservice/vahan/ui/statevalidation/homepage.xhtml
https://vahan.parivahan.gov.in/nrservices/
