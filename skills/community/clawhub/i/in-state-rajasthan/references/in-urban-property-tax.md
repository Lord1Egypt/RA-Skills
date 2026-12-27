---
name: in-urban-property-tax
description: Check Rajasthan urban property tax, dues and building plan info on UDH and city portals (property tax Jaipur, house tax, nagar nigam)
homepage: https://jaipurmc.org
metadata:
  {
    "openclaw": { "emoji": "🏘️", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["households", "shopkeepers"],
        "evidence": "https://udhonline.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Urban property tax in Rajasthan

## When to use

- "property tax Jaipur"
- "ghar ka house tax kitna baaki hai"
- "Where do I pay municipal tax online?"

## What you need

The city and the property ID or the details the page asks for, and the user's login if the portal needs one. Ask the user which city's corporation applies.

## Steps

1. Open https://udhonline.rajasthan.gov.in in the OpenClaw browser. For Jaipur, also use https://jaipurmc.org. Find the property tax service for the user's city.
2. Search with the property ID or the fields the page offers. Ask the user to sign in if the page asks. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the amount due, year, last payment and any rebate or penalty the page shows. Report only those figures.
4. If the user wants to pay, show the amount and gateway first. Follow the Approval section. Never enter a payment PIN.
5. If the property is not found, check the ID with the user and try the city's own portal once.
6. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs.

## Reply

Reply in the user's language. First line: amount due and year. Then the payment link and next action.

## Sources

https://udhonline.rajasthan.gov.in
https://jaipurmc.org
