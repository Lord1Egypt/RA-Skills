---
name: in-vehicle-tax-rajasthan
description: Find and guide payment of Rajasthan motor vehicle road tax (gaadi ka road tax, vehicle tax, Transport dept, RTO)
homepage: https://transport.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧾", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["shopkeepers", "vehicle owners"],
        "evidence": "https://transport.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan road tax

## When to use

- "gaadi ka road tax kitna"
- "Rajasthan vehicle tax kaise bharein"
- "How much road tax for my new bike in Rajasthan?"

## What you need

The vehicle type, price or class, registration number if already registered, and whether it is new or old. Ask for missing items.

## Steps

1. Open https://transport.rajasthan.gov.in and find the vehicle tax service or tax rate page. Read the page and name the link you click.
2. Enter the vehicle details the form asks. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the tax amount the page shows, and the period it covers. Report only that figure. Do not compute from memory.
4. If the user wants to pay, show the amount and details first. Follow the Approval section.
5. If the page has no calculator for the case, say so and tell the user to ask the RTO or the transport department.
6. If the page is down, times out or looks different from these steps, say so, ask the user to try later, and give the linked official page to check. Do not guess values from memory.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Do not keep the user's SSO password or OTPs.

## Reply

Reply in the user's language. First line: tax amount and period as the page shows. Then the next action.

## Sources

https://transport.rajasthan.gov.in
