---
name: in-property-tax-due
description: Find property tax dues for a property ID on the municipal portal and explain the amount (property tax due, sampatti kar, MCD, BBMP, GHMC)
homepage: https://mcdonline.nic.in
metadata:
  {
    "openclaw": { "emoji": "🧾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en", "mr", "kn", "te"],
        "users": ["homeowners", "shopkeepers"],
        "evidence": "https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/",
        "checked": "2026-12-19",
      },
  }
---

# Check property tax due

## When to use

- "Mera property tax kitna baaki hai"
- "Sampatti kar ka bakaya dekho"
- "Check my BBMP property tax due for my PID"

## What you need

The city, and the property ID, assessment number or the details the city's portal asks for (found on an old bill or receipt).

## Steps

1. Pick the city's portal. Examples: https://mcdonline.nic.in (Delhi MCD), https://ptax.mcgm.gov.in (Mumbai BMC), https://bbmptax.karnataka.gov.in (Bengaluru), https://ptax.ghmc.gov.in (Hyderabad). Each portal is different and there is no common API. For other cities, ask the user for the portal named on their bill.
2. Open it in the OpenClaw browser and go to the pay or search property tax option. Enter the property ID or the fields the page asks.
3. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
4. Read the owner name, years due, the tax, any penalty or interest, rebate and the total. Check the owner name matches the user.
5. If several years are due, list each year and the total.
6. If the amount looks wrong, point to `in-property-tax-reassess-appeal`. To pay, use `in-property-tax-pay`.
7. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep property IDs after the chat. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: the total due and the due date or years. Then the next action.

## Sources

https://mcdonline.nic.in
https://ptax.mcgm.gov.in
https://bbmptax.karnataka.gov.in
https://ptax.ghmc.gov.in
https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/
